"""The capture tag's activation, and what an ordinary rebuild may do after it.

The upgrade is the only historical writer: it completes the predecessor's own replay, freezes every text written
before the tag as one input capture (certified where its retained prompt proves it, labelled incomplete elsewhere,
the original row kept), then runs the idempotent projection. No model is called. From the tag on an ordinary
rebuild reproduces what live recorded and appends no provenance: a missing capture is an integrity failure that
doctor reports and only a live repair replaces.
"""

from __future__ import annotations

import json
import sqlite3
from typing import Any

import pytest

from learnloop.algorithm_versions import (
    DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION as TAG,
    REVISED_PROBE_READING_ALGORITHM_VERSION as OLD,
)
from learnloop.clock import FrozenClock
from learnloop.db.copies import copy_tree_with_databases
from learnloop.db.repositories import Repository
from learnloop.db.stores import input_captures
from learnloop.db.stores.legacy_captures import reconstruct_legacy
from learnloop.db.stores.write_provenance import CaptureIntegrityError, Inputs, WriteRecord, record_text_write
from learnloop.db.table_roles import TableRole, tables_for_role
from learnloop.learner_context import HELD_BACK, ContextLimits, learning_context
from learnloop.ops.doctor import run_doctor
from learnloop.ops.upgrades import upgrade
from learnloop.substrate.rebuild_orchestrator import rebuild_all_derived_state
from learnloop.vault.loader import load_vault
from tests.diagnosis_input_provenance_helpers import (
    SVD_RIGHT,
    SVD_WRONG,
    ProvenanceFake,
    _f2_belief_from_a_renamed_topic,
    _f3_summary_over_a_c4_history_regraded_before_the_freeze,
    _solve_pi_own,
    _trace,
)
from tests.helpers import MIGRATION_HEAD_FIXTURE, NOW, _set_algorithm_version_at, set_algorithm_version
from tests.mcp_world import build_world, hold_att_held, no_model_calls
from tests.split_live_helpers import at, drain_jobs, split_vault, submit

CLOCK = FrozenClock(NOW)
RAW = tuple(sorted(set(tables_for_role(TableRole.RAW_LEDGER)) | set(tables_for_role(TableRole.RECEIPT))
                   - {"derived_state_rebuilds"}))
DERIVED = tuple(sorted(tables_for_role(TableRole.DERIVED)))
#: The raw rows a model input or a model-written text adds: what no ordinary rebuild may append from the tag on.
PROVENANCE = ("attempt_diagnoses", "causal_hypotheses", "diagnosis_input_captures", "learner_text_gaps",
              "misconception_candidates", "text_write_provenance")


def _rows(path, tables) -> dict[str, list[tuple[Any, ...]]]:
    with sqlite3.connect(path) as connection:
        present = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        return {table: sorted(map(tuple, connection.execute(f'SELECT * FROM "{table}"')), key=repr)
                for table in tables if table in present}


def _no_model(monkeypatch) -> None:
    from learnloop.ai import execution

    def refuse(*args, **kwargs):
        raise AssertionError("the activation called a model")

    monkeypatch.setattr(execution, "model_call", refuse)


def _read(root, repository) -> dict[str, Any]:
    return learning_context(load_vault(root), repository, limits=ContextLimits(traces=40))


def test_live_history_is_certified_from_its_retained_prompt_once_and_released_at_the_tag(tmp_path, monkeypatch):
    paths, vault, repository = split_vault(tmp_path, seed=False, version=OLD)
    client = ProvenanceFake()
    wrong = submit(vault, repository, client, answer=SVD_WRONG, when=at(1))
    drain_jobs(vault, repository, client)
    submit(vault, repository, client, answer=SVD_RIGHT, when=at(2))
    kept = ("text_write_provenance", "attempt_diagnoses", "causal_hypotheses", "model_call_receipts")
    before = _rows(paths.sqlite_path, kept)
    _no_model(monkeypatch)
    assert upgrade(paths.root, to=TAG, clock=CLOCK).upgraded
    repository = Repository(paths.sqlite_path)
    # Nothing written before the tag is rewritten, and the predecessor had already materialized what it owed.
    assert _rows(paths.sqlite_path, kept) == before
    with repository.connection() as connection:
        rows = connection.execute("SELECT id, kind FROM text_write_provenance").fetchall()
        frozen = {row_id: input_captures.legacy_for_write(connection, row_id) for row_id, _kind in rows}
        assert all(capture is not None and capture.basis == "legacy_reconstructed" for capture in frozen.values())
        (diagnosis,) = [frozen[row_id] for row_id, kind in rows if kind == "diagnosis"]
        node = json.loads(diagnosis.dependencies_json)["nodes"][0]
        assert diagnosis.record.complete and node["certification"]["proof"] == "retained_payload"
        assert json.loads(diagnosis.rendering_json)["request"]["payload_state"] == "exact"
        # Twice-run is a no-op: everything is frozen already.
        assert reconstruct_legacy(connection, algorithm_version=TAG, recorded_at="again") == 0
    trace = _trace(_read(paths.root, repository), wrong.attempt_id)
    assert trace["diagnosis"]["summary"] == "The learner keeps the last factor untransposed."


def _world_at_old(tmp_path, monkeypatch):
    no_model_calls(monkeypatch)
    hold_att_held(monkeypatch)
    world = build_world(tmp_path / "w")
    set_algorithm_version(world.paths, OLD)
    return world


def test_f2_and_f3_history_released_by_the_old_switch_is_withheld_after_the_upgrade(tmp_path, monkeypatch):
    """Q1: the two reopened histories were released below the tag with the switch on (the known defect). The
    activation cannot prove what either was shown, so both are frozen incomplete, their rows kept, and withheld."""

    world = _world_at_old(tmp_path, monkeypatch)
    candidate_id = _f2_belief_from_a_renamed_topic(world)
    _f3_summary_over_a_c4_history_regraded_before_the_freeze(world)
    _solve_pi_own(world)
    config = world.root / "learnloop.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n[diagnosis]\nchat_shows_recorded_text = true\n",
                      encoding="utf-8")
    released = _read(world.root, world.repository)
    assert _trace(released, "att_own")["diagnosis"]["summary"] is not None
    before = _rows(world.paths.sqlite_path, ("text_write_provenance",))["text_write_provenance"]
    _no_model(monkeypatch)
    assert upgrade(world.root, to=TAG, clock=CLOCK).upgraded
    repository = Repository(world.paths.sqlite_path)
    # Every row is kept verbatim; the predecessor's replay may append what it owed (hypotheses of these diagnoses).
    assert set(before) <= set(_rows(world.paths.sqlite_path, ("text_write_provenance",))["text_write_provenance"])
    context = _read(world.root, repository)
    assert _trace(context, "att_own")["diagnosis"]["summary_note"] == HELD_BACK
    entry = next(entry for entry in context["misconception_candidates"] if entry["candidate_id"] == candidate_id)
    assert entry["statement"] is None
    with repository.connection() as connection:
        (row_id,) = connection.execute("SELECT id FROM text_write_provenance WHERE kind = 'diagnosis' "
                                       "AND record_id = 'dg_f3'").fetchone()
        frozen = input_captures.legacy_for_write(connection, row_id)
    assert not frozen.record.complete
    assert any(reason.startswith("legacy_dependency_revision_unknown:c4:") for reason in frozen.record.missing)
    assert json.loads(frozen.dependencies_json)["nodes"][0]["original_evidence"]["complete"] == 1


def _head(tmp_path, tag):
    root = tmp_path / "head"
    copy_tree_with_databases(MIGRATION_HEAD_FIXTURE, root)
    _set_algorithm_version_at(root, tag)
    return root


def test_the_head_fixture_upgraded_to_the_tag_rebuilds_deterministically_and_writes_no_raw_rows(tmp_path,
                                                                                                 monkeypatch):
    root = _head(tmp_path, OLD)
    _no_model(monkeypatch)
    assert upgrade(root, to=TAG, clock=CLOCK).upgraded
    repository = Repository(root / "state.sqlite")
    raw = _rows(root / "state.sqlite", RAW)
    assert raw["diagnosis_input_captures"]
    rebuild_all_derived_state(load_vault(root), repository, clock=CLOCK)
    first = _rows(root / "state.sqlite", RAW + DERIVED)
    # The first replay under the tag writes no provenance and no other raw row; it only relabels each attempt's
    # replay trace with the tag it replayed under (as after every tag activated by its projection alone).
    relabelled = {key: [tuple(value.replace(OLD, TAG) if isinstance(value, str) else value for value in row)
                        for row in rows] if key == "attempt_debug_payloads" else rows for key, rows in raw.items()}
    assert {key: first[key] for key in RAW if key in first} == relabelled
    rebuild_all_derived_state(load_vault(root), repository, clock=CLOCK)
    assert _rows(root / "state.sqlite", RAW + DERIVED) == first


def test_a_vault_at_the_tag_without_its_activation_is_refused_rather_than_backfilled(tmp_path):
    """The head fixture holds diagnoses whose hypotheses the predecessor's replay would still append. Put at the
    tag without the activation that appends and freezes them, a rebuild refuses (nothing it began is kept) instead
    of recording provenance from today's rows."""

    root = _head(tmp_path, TAG)
    raw = _rows(root / "state.sqlite", RAW)
    with pytest.raises(CaptureIntegrityError, match="live repair"):
        rebuild_all_derived_state(load_vault(root), Repository(root / "state.sqlite"), clock=CLOCK)
    assert _rows(root / "state.sqlite", RAW) == raw


def test_a_missing_mandatory_capture_is_reported_and_never_reconstructed(tmp_path, caplog):
    paths, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    client = ProvenanceFake()
    submit(vault, repository, client, answer=SVD_WRONG, when=at(1))
    drain_jobs(vault, repository, client)
    assert not [issue for issue in run_doctor(paths.root).issues if issue.code == "input_captures:integrity"]
    # A diagnosis published at the tag by a path that skipped its capture (only an inline record).
    with repository.atomic(), repository.connection() as connection:
        record_text_write(connection, kind="diagnosis", record_id="dg_uncaptured", text="An unseen summary.",
                          writer="diagnoser", record=WriteRecord(Inputs.of(topics=["lo_svd_definition"])))
    issues = [issue for issue in run_doctor(paths.root).issues if issue.code == "input_captures:integrity"]
    assert len(issues) == 1 and "dg_uncaptured" in issues[0].message and issues[0].severity == "error"
    raw = _rows(paths.sqlite_path, PROVENANCE)
    rebuild_all_derived_state(load_vault(paths.root), repository, clock=CLOCK)
    assert _rows(paths.sqlite_path, PROVENANCE) == raw
    assert any("dg_uncaptured" in record.getMessage() for record in caplog.records)
