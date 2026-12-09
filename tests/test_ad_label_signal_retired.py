"""Adaptive difficulty reads no difficulty label (the AD label retirement, mvp-0.83; since the second version floor
there is no other path): the serve records ``z_llm`` as unavailable ("retired"), replay neither reconstructs it for a
historical item nor reads it from a serve-input row frozen before the retirement (the row stays as written), and the
banks hold no weight for it (``ad_priors_v2``). The predecessor's tests (the label as a signal, the upgrade across the
tag) left with the code."""

from __future__ import annotations

import json
from contextlib import closing

import pytest

from learnloop.adaptive_difficulty import priors as P
from learnloop.adaptive_difficulty import replay as RP
from learnloop.algorithm_versions import (
    AD_LABEL_SIGNAL_RETIRED_ALGORITHM_VERSION as TAG,
    DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION as BEFORE,
    LATEST_ALGORITHM_VERSION,
    SUCCESSOR_CHAIN,
)
from learnloop.db.connection import connect
from learnloop.db.repositories import Repository
from learnloop.vault.loader import load_vault
from learnloop.vault.paths import VaultPaths

from tests.difficulty_replay_helpers import HISTORY, LLM_LABELLED, build_vault


def _signals_json(sqlite_path) -> dict[str, dict]:
    with closing(connect(sqlite_path, read_only=True)) as connection:
        rows = connection.execute("SELECT practice_item_id, signals_json FROM item_serve_inputs").fetchall()
    return {str(item): json.loads(signals) for item, signals in rows}


def _threshold_receipts(sqlite_path) -> list[dict]:
    with closing(connect(sqlite_path, read_only=True)) as connection:
        rows = connection.execute(
            "SELECT practice_item_id, forecaster_version, inputs_json FROM forecast_receipts "
            "WHERE forecaster = 'ad_threshold@subject'").fetchall()
    return [{"item": str(r[0]), "version": str(r[1]), "inputs": json.loads(r[2])} for r in rows]


def _replayed(root):
    vault = load_vault(root)
    repository = Repository(VaultPaths(vault.root, vault.config).sqlite_path)
    settings = RP.ReplaySettings.from_config(vault.config)
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        events = RP.load_events(connection, vault, repository, settings=settings)
    return settings, events, RP.run(events, settings, trace=False)


@pytest.fixture(scope="module")
def served(tmp_path_factory):
    return build_vault(tmp_path_factory.mktemp("ad-label") / "vault", served=True, version=LATEST_ALGORITHM_VERSION)


def test_the_tag_follows_the_capture_tag():
    assert SUCCESSOR_CHAIN[SUCCESSOR_CHAIN.index(TAG) - 1] == BEFORE


def test_a_serve_records_the_label_signal_as_retired_and_the_receipts_name_the_label_free_priors(served):
    signals = _signals_json(served.sqlite_path)
    for item in LLM_LABELLED:  # items an LLM labelled: the label is still no signal
        assert signals[item]["z_llm"] == {"value": None, "available": False, "why": "retired"}
    receipts = _threshold_receipts(served.sqlite_path)
    assert receipts
    for receipt in receipts:
        assert receipt["version"].split(":")[1] == P.LABEL_FREE_PRIORS_VERSION
        assert P.LABEL_SIGNAL not in receipt["inputs"]["signals"]


def test_the_replay_reads_no_label_and_its_banks_hold_no_weight_for_it(served):
    settings, events, snapshot = _replayed(served.root)
    assert settings.priors_version == P.LABEL_FREE_PRIORS_VERSION
    assert json.loads(settings.key())["label_signal"] is False
    assert len(events.attempts) == len(HISTORY)
    assert not any(e.spec is not None and P.LABEL_SIGNAL in e.spec.signals for e in events.attempts)
    assert not snapshot.subject.bank.has(f"alpha:{P.LABEL_SIGNAL}")
    assert all(not view.bank.has(f"alpha:{P.LABEL_SIGNAL}") for view in snapshot.los.values())


def test_a_serve_input_row_frozen_before_the_retirement_keeps_its_label_and_replay_skips_it():
    # The shape the serve wrote below mvp-0.83: the label's signal available with a value, beside the others.
    frozen = {"signals_json": json.dumps({
        P.LABEL_SIGNAL: {"value": 1.25, "available": True, "source": "item.difficulty"},
        "z_panel": {"value": -0.4, "available": True},
        "z_origin": {"value": 1.0, "available": True},
        "z_v1": {"value": None, "available": False},
    })}
    assert RP._frozen_signals(frozen) == {"z_panel": -0.4, "z_origin": 1.0}


def test_a_historical_item_carries_no_label_signal():
    item = type("Item", (), {"difficulty_source": "llm_estimate", "difficulty": 0.9, "canonical_exercise": None})()
    assert RP._historical_signals(item) == {"z_origin": 1.0}
