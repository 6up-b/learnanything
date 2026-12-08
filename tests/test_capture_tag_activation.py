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
    NOT_RIGHT_NOW_ALGORITHM_VERSION as OLD,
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
from tests.below_floor_upgrades import below_floor_upgrades  # noqa: F401  (the fixture, used by name)

#: The rows the second floor removed, for the upgrades across them below (tests/below_floor_upgrades.py).
pytestmark = pytest.mark.usefixtures("below_floor_upgrades")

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


def test_live_history_naming_authored_topics_is_frozen_incomplete_once_and_withheld_at_the_tag(tmp_path, monkeypatch):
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
        (node,) = [node for node in json.loads(diagnosis.dependencies_json)["nodes"]
                   if node["kind"] == "text_write_provenance"]
        # Its one producing call is bound and its prompt shows the graded revision whole (question, key, rubric),
        # but which title each authored topic in its neighbourhood had then is in no retained record.
        assert node["certification"]["proof"] == "retained_payload" and not diagnosis.record.complete
        unproven = {label for label in diagnosis.record.missing if label.startswith("legacy_")}
        assert unproven == {"legacy_shown_names_unknown", "legacy_dependency_revision_unknown"} | {
            f"legacy_shown_name_unproven:{topic}" for topic in diagnosis.record.inputs.topics}
        assert json.loads(diagnosis.rendering_json)["request"]["payload_state"] == "missing"
        # Twice-run is a no-op: everything is frozen already.
        assert reconstruct_legacy(connection, algorithm_version=TAG, recorded_at="again") == 0
    trace = _trace(_read(paths.root, repository), wrong.attempt_id)
    assert trace["diagnosis"]["summary"] is None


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


def _retained_call(connection, call_id, *, owner_id, purpose, prompt, output):
    """A root call the predecessor's gap pipeline kept (its owner is the learner text it read)."""

    connection.execute(
        "INSERT INTO model_call_receipts(id, owner_kind, owner_id, purpose, input_text, output_text, status, "
        "started_at) VALUES (?, 'learner_text_gap', ?, ?, ?, ?, 'completed', '2026-09-19T08:00:00Z')",
        (call_id, owner_id, purpose, prompt, json.dumps(output)))


def test_a_renamed_topic_s_original_title_quoted_in_the_learner_s_words_certifies_nothing(tmp_path, monkeypatch):
    """F2 with every call kept: the generated topic's drafter kept its prompt and wrote the safe title; a writer
    that recorded nothing renamed it; the gap reader was shown the new title and the learner's own words quote the
    original one. The reader's prompt never showed the topic under the title its record certifies, so the
    activation leaves the belief incomplete and chat withholds it (the earlier certifier found the quoted title
    among the prompt's strings and released it)."""

    from learnloop.diagnosis.text_gaps.contract import LearnerText
    from learnloop.diagnosis.text_gaps.judges import draft_prompt, reader_prompt
    from tests.diagnosis_input_provenance_helpers import RENAMED
    from tests.mcp_world import LO, PINNED_STEM

    world = _world_at_old(tmp_path, monkeypatch)
    candidate_id = _f2_belief_from_a_renamed_topic(world)
    safe_title = "Permutation parity basics"
    statement = f"Thinks {RENAMED} needs no sign rule"
    words = f"I thought '{safe_title}' meant swapping rows is free"
    with world.repository.connection() as connection:
        (safe,) = connection.execute("SELECT created_learning_object_id FROM learner_text_gaps "
                                     "WHERE id = 'gap_gen_safe'").fetchone()
        about = {"surface": "stuck_answer", "item_prompt": PINNED_STEM, "learning_objects": [LO]}
        _retained_call(connection, "call_draft_safe", owner_id="stuck_answer:att_own",
                       purpose="learner_gap_prerequisite_draft",
                       prompt=draft_prompt({"about": about, "learner_text": "stuck", "asking_learning_objective": None}),
                       output={"learning_object_title": safe_title, "concept_title": safe_title})
        connection.execute(
            "INSERT INTO learner_text_gaps(id, source_kind, source_id, attempt_id, practice_item_id, "
            "anchor_learning_object_id, learner_text, chooser, context_judge, kind, action, target_kind, target_id, "
            "algorithm_version, pipeline_version, created_at) VALUES ('gap_f2_belief', 'stuck_answer', "
            "'att_own_reread', 'att_own', 'pi_own', ?, ?, 'decider', 'gap_reader', 'misconception', "
            "'belief_candidate', 'candidate', ?, 'test', 'test', '2026-09-19T09:00:00Z')", (safe, words, candidate_id))
        text = LearnerText(source_kind="stuck_answer", source_id="att_own_reread", text=words,
                           context_judge="gap_reader", created_at="2026-09-19T09:00:00Z",
                           anchor_learning_object_ids=(safe,), practice_item_id="pi_own", attempt_id="att_own",
                           context={"surface": "stuck_answer", "item_prompt": PINNED_STEM,
                                    "learning_objects": [RENAMED]})
        _retained_call(connection, "call_read_f2", owner_id="stuck_answer:att_own_reread",
                       purpose="learner_gap_reading", prompt=reader_prompt(text),
                       output={"belief_statement": statement, "kind": "misconception"})
        connection.commit()
    _no_model(monkeypatch)
    assert upgrade(world.root, to=TAG, clock=CLOCK).upgraded
    repository = Repository(world.paths.sqlite_path)
    entry = next(entry for entry in _read(world.root, repository)["misconception_candidates"]
                 if entry["candidate_id"] == candidate_id)
    assert entry["statement"] is None
    with repository.connection() as connection:
        (row_id,) = connection.execute("SELECT id FROM text_write_provenance WHERE kind = 'candidate' "
                                       "AND record_id = ?", (candidate_id,)).fetchone()
        frozen = input_captures.legacy_for_write(connection, row_id)
    assert not frozen.record.complete
    # Its own call was found and read: what fails is the name, not a missing payload.
    assert f"legacy_shown_name_unproven:{safe}" in frozen.record.missing
    assert "legacy_payload_missing" not in frozen.record.missing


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
    with repository.connection() as connection:
        writes = [row_id for (row_id,) in connection.execute("SELECT id FROM text_write_provenance")]
        certified = [row_id for row_id in writes if input_captures.legacy_for_write(connection, row_id).record.complete]
        (inventory,) = connection.execute("SELECT count(*) FROM diagnosis_input_captures "
                                          "WHERE owner_kind = 'legacy_attempt'").fetchone()
    # The fixture's history is the hypotheses the predecessor's replay appends, whose graders were never recorded:
    # nothing in it is proven, so every write is frozen incomplete.
    assert (len(certified), len(writes) - len(certified), inventory) == (0, 71, 6)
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
