"""From the AD label retirement's tag adaptive difficulty reads no difficulty label: the serve records ``z_llm`` as
unavailable ("retired"), replay neither reconstructs it for a historical item nor reads it from a serve-input row
frozen before the tag (the row stays as written), and the banks hold no weight for it (``ad_priors_v2``). Below the
tag the predecessor runs unchanged: its state is pinned at the values the code before this tag produced."""

from __future__ import annotations

import json
from contextlib import closing

import pytest

from learnloop.adaptive_difficulty import priors as P
from learnloop.adaptive_difficulty import replay as RP
from learnloop.algorithm_versions import (
    AD_LABEL_SIGNAL_RETIRED_ALGORITHM_VERSION as TAG,
    DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION as BEFORE,
    SUCCESSOR_CHAIN,
)
from learnloop.db.connection import connect
from learnloop.db.copies import copy_tree_with_databases
from learnloop.db.repositories import Repository
from learnloop.ops.upgrades import upgrade
from learnloop.vault.loader import load_vault
from learnloop.vault.paths import VaultPaths

from tests.helpers import allow_below_floor
from tests.difficulty_replay_helpers import HISTORY, LLM_LABELLED, build_vault
from tests.below_floor_upgrades import below_floor_upgrades  # noqa: F401  (the fixture, used by name)

#: The rows the second floor removed, for the upgrades across them below (tests/below_floor_upgrades.py).
pytestmark = pytest.mark.usefixtures("below_floor_upgrades")

#: The predecessor's subject-view and LO-view state over the served synthetic vault at the tag before, as the code
#: before this tag computed it (``Snapshot.state_hash``): below the tag the replay must reproduce it exactly.
PREDECESSOR_STATE_HASH = "046dccf970eb0c9ddf4ffdf82acde3fec00653ae9dbb0eee4d224feb006d3065"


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


def _sqlite(root):
    vault = load_vault(root)
    return VaultPaths(vault.root, vault.config).sqlite_path


def _replayed(root):
    vault = load_vault(root)
    repository = Repository(VaultPaths(vault.root, vault.config).sqlite_path)
    settings = RP.ReplaySettings.from_config(vault.config)
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        events = RP.load_events(connection, vault, repository, settings=settings)
    return settings, events, RP.run(events, settings, trace=False)


def _carrying_label(events) -> set[str]:
    return {e.practice_item_id for e in events.attempts if e.spec is not None and P.LABEL_SIGNAL in e.spec.signals}


@pytest.fixture(scope="module")
def before(tmp_path_factory):
    return build_vault(tmp_path_factory.mktemp("ad-label-before") / "vault", served=True, version=BEFORE)


@pytest.fixture(scope="module")
def at_tag(tmp_path_factory):
    return build_vault(tmp_path_factory.mktemp("ad-label-at") / "vault", served=True, version=TAG)


def test_the_tag_follows_the_capture_tag():
    assert SUCCESSOR_CHAIN[SUCCESSOR_CHAIN.index(TAG) - 1] == BEFORE


def test_a_serve_records_the_label_signal_below_the_tag_and_retired_at_it(before, at_tag):
    below, at = _signals_json(before.sqlite_path), _signals_json(at_tag.sqlite_path)
    for item in LLM_LABELLED:
        assert below[item]["z_llm"]["available"] is True and below[item]["z_llm"]["value"] is not None
        assert at[item]["z_llm"] == {"value": None, "available": False, "why": "retired"}
    # Every other signal is recorded as before (z_panel is a measurement, not the label).
    for item in at:
        assert {key: value for key, value in at[item].items() if key != "z_llm"} == {
            key: value for key, value in below[item].items() if key != "z_llm"}
    for receipt in _threshold_receipts(before.sqlite_path):
        assert receipt["version"].split(":")[1] == P.PRIORS_VERSION
    labelled = [r for r in _threshold_receipts(before.sqlite_path) if r["item"] in LLM_LABELLED]
    assert labelled and all(P.LABEL_SIGNAL in r["inputs"]["signals"] for r in labelled)
    for receipt in _threshold_receipts(at_tag.sqlite_path):
        assert receipt["version"].split(":")[1] == P.LABEL_FREE_PRIORS_VERSION
        assert P.LABEL_SIGNAL not in receipt["inputs"]["signals"]


def test_below_the_tag_the_replay_reads_the_label_and_reproduces_the_predecessor(before):
    settings, events, snapshot = _replayed(before.root)
    assert settings.label_signal and "label_signal" not in json.loads(settings.key())
    # The frozen rows (first serves) and the historical path (pi_eig_hard's repeat) both carry the signal.
    assert _carrying_label(events) == set(LLM_LABELLED)
    assert snapshot.subject.bank.has("alpha:z_llm")
    assert snapshot.state_hash() == PREDECESSOR_STATE_HASH


def test_from_the_tag_the_replay_reads_no_label_and_the_recorded_rows_stand(before, tmp_path):
    root = tmp_path / "upgraded"
    copy_tree_with_databases(before.root, root)
    allow_below_floor(root)  # a copy of the module's vault, at mvp-0.82: below the second floor
    recorded = _signals_json(before.sqlite_path)
    result = upgrade(root, to=TAG)
    assert result.upgraded, result.problems
    settings, events, snapshot = _replayed(root)
    assert not settings.label_signal and settings.priors_version == P.LABEL_FREE_PRIORS_VERSION
    assert _carrying_label(events) == set()
    assert not snapshot.subject.bank.has("alpha:z_llm")
    assert all(not view.bank.has("alpha:z_llm") for view in snapshot.los.values())
    assert snapshot.state_hash() != PREDECESSOR_STATE_HASH
    # The serve-input rows frozen before the tag are not rewritten: they still hold the label as served.
    assert _signals_json(_sqlite(root)) == recorded
    # AD's derived state was re-derived under the label-free priors by the upgrade's rebuild.
    with closing(connect(_sqlite(root), read_only=True)) as connection:
        versions = {json.loads(row[0])["priors"] for row in connection.execute("SELECT versions_json FROM ad_state")}
    assert versions == {P.LABEL_FREE_PRIORS_VERSION}


def _predictions(settings, events) -> list[dict]:
    """Each update's prediction row (the mixture before the answer, per point), in replay order, without its attempt
    id (the two vaults mint their own ids)."""
    return [{key: value for key, value in row.items() if key != "attempt_id"}
            for row in RP.run(events, settings, trace=True).trace]


def test_a_vault_born_at_the_tag_replays_as_an_upgraded_one(before, at_tag, tmp_path):
    settings, events, snapshot = _replayed(at_tag.root)
    assert not settings.label_signal and json.loads(settings.key())["label_signal"] is False
    assert _carrying_label(events) == set()
    assert len(events.attempts) == len(HISTORY)
    assert not snapshot.subject.bank.has("alpha:z_llm")
    # The same history served below the tag and upgraded replays to the same state and the same per-attempt
    # predictions: its frozen rows still hold the label as served, and the replay skips it. The receipts each vault
    # recorded at its serves stand as recorded and are not compared.
    root = tmp_path / "upgraded"
    copy_tree_with_databases(before.root, root)
    allow_below_floor(root)  # a copy of the module's vault, at mvp-0.82: below the second floor
    assert upgrade(root, to=TAG).upgraded
    upgraded_settings, upgraded_events, upgraded = _replayed(root)
    assert upgraded_settings.key() == settings.key()
    assert upgraded.state_hash() == snapshot.state_hash()
    fresh = _predictions(settings, events)
    assert fresh and _predictions(upgraded_settings, upgraded_events) == fresh


def _event_readers(root) -> tuple[set[str], list, list]:
    from learnloop.adaptive_difficulty import history_resolve, scoring

    vault = load_vault(root)
    repository = Repository(VaultPaths(vault.root, vault.config).sqlite_path)
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        carrying = _carrying_label(RP.load_events(connection, vault, repository))
        scores = scoring.score_rows(connection, vault, repository)
        resolved = history_resolve.resolve(connection, vault, repository, now="2027-01-01T00:00:00Z")
    return carrying, scores, resolved


def test_a_reader_of_the_events_without_settings_takes_the_vaults_label_flag(before, at_tag, monkeypatch):
    """The scoring pass, the history resolver and the report's dry run read the events without settings. From the
    tag they rebuild no label signal and read no frozen ``z_llm``; below it the predecessor's. What they return
    does not move: no forecast or state of theirs ever read the signal (same rows with it read, as before)."""

    below, at = _event_readers(before.root), _event_readers(at_tag.root)
    assert below[0] == set(LLM_LABELLED) and at[0] == set()
    assert at[1], "the vault's forecast receipts are scored"
    original = RP.load_events

    def label_read(*args, settings=None, **kwargs):
        return original(*args, settings=settings or RP.ReplaySettings(), **kwargs)

    monkeypatch.setattr(RP, "load_events", label_read)
    before_fix = _event_readers(at_tag.root)
    # The call as it was: the historical path rebuilt the label for pi_eig_hard's repeat (no frozen row of a vault
    # served at the tag holds a value), and the readers discarded it.
    assert before_fix[0] == {"pi_eig_hard"}
    assert before_fix[1:] == at[1:]
