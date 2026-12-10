"""Reader RW3b's migration 215 (spec_reader_workbench_v1 §6.3, §11): ``passage_links`` and ``reader_cue_impressions``.

The 213 -> 215 upgrade (AD2+AD3 holds 214 on its own branch; the runner has
no contiguity rule) adds the two tables with every column §6.3 names, their
indexes and triggers, and alters nothing else. ``passage_links`` is WORKFLOW
(paid outputs, never re-run on rebuild), append-only; ``reader_cue_impressions``
is RECEIPT, append-only but for the learner's first response, written once.
Foreign keys hold (a link cites its judgment_ledger verdict; an impression its
link). The durability lane runs the upgrade with production pragmas.
"""

from __future__ import annotations

from tests.input_capture_migration_helpers import INPUT_CAPTURE_ADDED_OBJECTS, INPUT_CAPTURE_ALTERED_TABLES
from tests.lesson_partial_receipts_migration_helpers import PARTIAL_RECEIPTS_ADDED_OBJECTS
from tests.boundary_debts_migration_helpers import DEBTS_AND_OUTCOMES_ADDED_OBJECTS
from tests.evidence_order_migration_helpers import EVIDENCE_ORDER_ADDED_OBJECTS, EVIDENCE_ORDER_ALTERED_TABLES
from tests.lesson_inputs_migration_helpers import LESSON_INPUTS_ADDED_OBJECTS
from tests.reveal_verdicts_migration_helpers import REVEAL_VERDICTS_ADDED_OBJECTS

import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from learnloop.db.connection import connect
from learnloop.db.migrate import (
    UPGRADE_TEST_HELPER,
    applied_versions,
    apply_migrations,
    discover_migrations,
    upgrade_allowance,
)
from learnloop.db.table_roles import TableRole, role_for_table
from tests.te3a_migration_helpers import TE3A_ALTERED_TABLES
from tests.figures_migration_helpers import RW5A_ADDED_OBJECTS
from tests.reader_rw7a_migration_helpers import RW7A_ADDED_OBJECTS
from tests.t1_batch_origin_migration_helpers import T1_ALTERED_TABLES
from tests.rw2d_receipts_migration_helpers import RW2D_ADDED_OBJECTS, RW2D_ALTERED_TABLES
from tests.retrieval_spaces_migration_helpers import P1_ADDED_OBJECTS
from tests.learner_claim_application_migration_helpers import CLAIM_POINT_ALTERED_TABLES
from tests.section_coverage_migration_helpers import C0A_ADDED_OBJECTS
from tests.figure_requests_migration_helpers import RW5D_ADDED_OBJECTS
from tests.session_ownership_migration_helpers import PR4_ADDED_OBJECTS, PR4_ALTERED_TABLES
from tests.learner_note_source_kind_migration_helpers import C5_ALTERED_TABLES
from tests.learner_gap_unlinked_migration_helpers import UNLINKED_ALTERED_TABLES
from tests.help_assist_work_md_migration_helpers import DR2_ALTERED_TABLES
from tests.help_assist_figures_migration_helpers import P3_ADDED_OBJECTS, P3_ALTERED_TABLES
from tests.reader_session_digests_migration_helpers import RW6B_ADDED_OBJECTS
from tests.deliverable_curriculum_migration_helpers import C0B_ADDED_OBJECTS
from tests.learner_notes_migration_helpers import C2_ADDED_OBJECTS
# TE1's 234 and TE1b's 236 follow on the way to head (composed in tests/test_teacher_te1b_migration.py).
from tests.teacher_te1b_migration_helpers import TE1_AND_TE1B_ADDED_OBJECTS as TE1_ADDED_OBJECTS
from tests.teacher_te1b_migration_helpers import TE1_AND_TE1B_ALTERED_TABLES as TE1_ALTERED_TABLES
from tests.figure_prefetch_migration_helpers import P5_ADDED_OBJECTS
from tests.data_capture_migration_helpers import DATA_CAPTURE_ADDED_OBJECTS
from tests.followup_migration_helpers import FOLLOWUP_ADDED_OBJECTS
from tests.hypothesis_marks_migration_helpers import MARKS_ADDED_OBJECTS
from tests.router_objective_migration_helpers import RO0_ADDED_OBJECTS
from tests.ro2_history_migration_helpers import RO2_ADDED_OBJECTS
from tests.ro4_traces_migration_helpers import RO4_ADDED_OBJECTS
from tests.teacher_te2log_migration_helpers import TE2LOG_ADDED_OBJECTS
from tests.ih3_migration_helpers import IH3_ADDED_OBJECTS
from tests.decision_records_migration_helpers import B1_ADDED_OBJECTS, B1_ALTERED_TABLES
from tests.reader_seen_spans_migration_helpers import SEEN_SPANS_ADDED_OBJECTS
from tests.reader_topic_question_work_migration_helpers import TOPIC_WORK_ADDED_OBJECTS
from tests.ingest_job_progress_migration_helpers import JOB_PROGRESS_ADDED_OBJECTS
from tests.attempt_application_order_migration_helpers import APPLICATION_ORDER_ADDED_OBJECTS
from tests.attempt_lifecycle_inputs_migration_helpers import LIFECYCLE_INPUTS_ADDED_OBJECTS
from tests.reader_rd0_migration_helpers import RD0_ADDED_OBJECTS
from tests.reader_rd0_guards_migration_helpers import RD0_GUARDS_ADDED_OBJECTS
from tests.mastery_seed_inputs_migration_helpers import MASTERY_SEED_ADDED_OBJECTS
from tests.reader_rd4_migration_helpers import RD4_ADDED_OBJECTS
from tests.reader_rd8a_migration_helpers import RD8A_ADDED_OBJECTS
from tests.grade_curves_migration_helpers import GRADE_CURVE_OBJECTS
from tests.teacher_te6_migration_helpers import TE6_ADDED_OBJECTS
from tests.writer_fence_migration_helpers import WRITER_FENCE_OBJECTS
from tests.wb3_migration_helpers import WB3_ADDED_OBJECTS, WB3_PRE_RD0_ALTERED_TABLES
from tests.reader_rd10_migration_helpers import RD10_ADDED_OBJECTS
from tests.reader_rd7a_migration_helpers import RD7A_ADDED_OBJECTS
from tests.apply_intents_conflicted_migration_helpers import K35_ALTERED_TABLES
from tests.reader_section_completion_migration_helpers import SECTION_END_ALTERED_TABLES
from tests.probe_router_stop_migration_helpers import ROUTER_STOP_ALTERED_TABLES
from tests.mobile_jobs_migration_helpers import M2A_ADDED_OBJECTS
from tests.rw5c_migration_helpers import RW5C_ADDED_OBJECTS
from tests.helpers import MIGRATION_HEAD_FIXTURE, migrations_from
from tests.reader_rw3b_migration_helpers import RW3B_ADDED_OBJECTS
from tests.drop_dead_table_remainder_migration_helpers import J3_DROPPED_OBJECTS
from tests.drop_dead_tables_migration_helpers import J2_DROPPED_OBJECTS

HEAD = MIGRATION_HEAD_FIXTURE / "state.sqlite"
NOW = "2026-10-20T10:00:00Z"
SECTION_6_3_LINKS = {"id", "extraction_id", "span_id", "target_kind", "target_id", "relation", "quote", "ledger_id",
                     "state_key", "model", "prompt_version", "created_at"}
SECTION_6_3_IMPRESSIONS = {"id", "link_id", "learning_object_id", "visit_id", "shown", "suppressed_reason", "propensity", "seed", "p_open",
                           "p_open_source", "density", "response", "response_text_hash", "created_at", "responded_at"}


def _database_at(tmp_path: Path, version: int) -> Path:
    through = tmp_path / f"through_{version}"
    through.mkdir()
    for migration in discover_migrations():
        if migration.version <= version:
            (through / migration.path.name).write_text(migration.path.read_text(encoding="utf-8"), encoding="utf-8")
    database = tmp_path / "state.sqlite"
    apply_migrations(database, migrations_dir=through)
    assert max(applied_versions(database)) == version
    return database


def _schema(database: Path) -> dict[str, str]:
    with closing(sqlite3.connect(database)) as connection:
        return {name: sql or "" for name, sql in connection.execute(
            "SELECT name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_stat%'")}


def _upgrade(tmp_path: Path) -> Path:
    # From 214 (adaptive difficulty AD2+AD3's, composed onto main at its compose round; it alters
    # AD1's two receipts, so the "215 alters nothing" diff starts after it).
    database = _database_at(tmp_path, 214)
    before = _schema(database)
    with upgrade_allowance(UPGRADE_TEST_HELPER):
        applied = apply_migrations(database)
    # Reader RW5a's 216 and RW7a's 217 (their own two tables each, altering nothing) follow on the way to head.
    assert [migration.version for migration in applied] == migrations_from(215)  # and T1's 218, RW2d's 219, local retrieval P1's 220
    after = _schema(database)
    assert set(after) - set(before) - RW5A_ADDED_OBJECTS - RW7A_ADDED_OBJECTS - RW2D_ADDED_OBJECTS - P1_ADDED_OBJECTS - C0A_ADDED_OBJECTS - RW5D_ADDED_OBJECTS - PR4_ADDED_OBJECTS - RW6B_ADDED_OBJECTS - C0B_ADDED_OBJECTS - C2_ADDED_OBJECTS - P3_ADDED_OBJECTS - TE1_ADDED_OBJECTS - P5_ADDED_OBJECTS - RW5C_ADDED_OBJECTS - M2A_ADDED_OBJECTS - DATA_CAPTURE_ADDED_OBJECTS - FOLLOWUP_ADDED_OBJECTS - MARKS_ADDED_OBJECTS - RO0_ADDED_OBJECTS - RO2_ADDED_OBJECTS - RO4_ADDED_OBJECTS - TE2LOG_ADDED_OBJECTS - IH3_ADDED_OBJECTS - B1_ADDED_OBJECTS - SEEN_SPANS_ADDED_OBJECTS - TOPIC_WORK_ADDED_OBJECTS - JOB_PROGRESS_ADDED_OBJECTS - APPLICATION_ORDER_ADDED_OBJECTS - LIFECYCLE_INPUTS_ADDED_OBJECTS - RD0_ADDED_OBJECTS - RD0_GUARDS_ADDED_OBJECTS - MASTERY_SEED_ADDED_OBJECTS - RD4_ADDED_OBJECTS - RD8A_ADDED_OBJECTS - RD10_ADDED_OBJECTS - RD7A_ADDED_OBJECTS - GRADE_CURVE_OBJECTS - WRITER_FENCE_OBJECTS - WB3_ADDED_OBJECTS - TE6_ADDED_OBJECTS - INPUT_CAPTURE_ADDED_OBJECTS - REVEAL_VERDICTS_ADDED_OBJECTS - PARTIAL_RECEIPTS_ADDED_OBJECTS - LESSON_INPUTS_ADDED_OBJECTS - DEBTS_AND_OUTCOMES_ADDED_OBJECTS - EVIDENCE_ORDER_ADDED_OBJECTS == RW3B_ADDED_OBJECTS
    assert {name for name in before if before[name] != after.get(name)} - (J2_DROPPED_OBJECTS | J3_DROPPED_OBJECTS) - T1_ALTERED_TABLES - (RW2D_ALTERED_TABLES | CLAIM_POINT_ALTERED_TABLES | PR4_ALTERED_TABLES | DR2_ALTERED_TABLES | C5_ALTERED_TABLES | P3_ALTERED_TABLES | UNLINKED_ALTERED_TABLES | TE1_ALTERED_TABLES | (B1_ALTERED_TABLES | (K35_ALTERED_TABLES | SECTION_END_ALTERED_TABLES | ROUTER_STOP_ALTERED_TABLES | WB3_PRE_RD0_ALTERED_TABLES)) | TE3A_ALTERED_TABLES) - GRADE_CURVE_OBJECTS - WRITER_FENCE_OBJECTS - WB3_ADDED_OBJECTS - TE6_ADDED_OBJECTS - INPUT_CAPTURE_ADDED_OBJECTS - REVEAL_VERDICTS_ADDED_OBJECTS - PARTIAL_RECEIPTS_ADDED_OBJECTS - LESSON_INPUTS_ADDED_OBJECTS - DEBTS_AND_OUTCOMES_ADDED_OBJECTS - EVIDENCE_ORDER_ADDED_OBJECTS - INPUT_CAPTURE_ALTERED_TABLES - EVIDENCE_ORDER_ALTERED_TABLES == set(), "215 alters nothing"
    return database


def _ledger(connection, ledger_id: str = "pcj_1") -> None:
    connection.execute(
        "INSERT INTO judgment_ledger (id, created_at, task, left_kind, left_id, right_kind, right_id, judge, "
        "judge_model, prompt_version, input_hash, verdict, score, rationale) VALUES (?, ?, 'passage_cue', "
        "'cue_target', 'ext|misconception:m1|k', 'reader_span', 'ext/s1', 'llm', 'm', 'v', 'h', "
        "'clarifies_distinction', 1.0, '{}')", (ledger_id, NOW))


def _link(connection, link_id: str = "plink_1", *, ledger_id: str = "pcj_1", **columns) -> None:
    row = {"id": link_id, "extraction_id": "ext", "span_id": "s1", "target_kind": "misconception", "target_id": "m1",
           "relation": "clarifies_distinction", "quote": "the quoted words", "pick_rank": 1, "ledger_id": ledger_id,
           "state_key": "k", "model": "m", "prompt_version": "v", "created_at": NOW, **columns}
    names = sorted(row)
    connection.execute(f"INSERT INTO passage_links ({', '.join(names)}) VALUES ({', '.join('?' for _ in names)})",
                       [row[name] for name in names])


def _impression(connection, impression_id: str = "cimp_1", **columns) -> None:
    row = {"id": impression_id, "cue_id": "dcue_1", "link_id": "plink_1", "extraction_id": "ext", "span_id": "s1",
           "kind": "distinction", "visit_id": "v1", "shown": 1, "suppressed_reason": None, "propensity": 0.9,
           "seed": "abc", "p_open": 1.0, "p_open_source": "misconception_lifecycle", "density": "normal",
           "created_at": NOW, **columns}
    names = sorted(row)
    connection.execute(
        f"INSERT INTO reader_cue_impressions ({', '.join(names)}) VALUES ({', '.join('?' for _ in names)})",
        [row[name] for name in names])


def _check(database: Path) -> None:
    with closing(connect(database)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        assert SECTION_6_3_LINKS <= {row[1] for row in connection.execute("PRAGMA table_info(passage_links)")}
        assert SECTION_6_3_IMPRESSIONS <= {
            row[1] for row in connection.execute("PRAGMA table_info(reader_cue_impressions)")}
        _ledger(connection)
        _link(connection)
        assert tuple(connection.execute("SELECT ranks_json, roles_json FROM passage_links").fetchone()) == ("{}", "[]")
        # A link cites a real verdict; its vocabularies are CHECKed; it never changes.
        for bad in ({"id": "plink_2", "ledger_id": "pcj_missing", "span_id": "s2"},
                    {"id": "plink_3", "relation": "none", "span_id": "s3"},
                    {"id": "plink_4", "target_kind": "learner", "span_id": "s4"},
                    {"id": "plink_5", "pick_rank": 0, "span_id": "s5"}):
            link_id = bad.pop("id")
            with pytest.raises(sqlite3.IntegrityError):
                _link(connection, link_id, **bad)
        with pytest.raises(sqlite3.IntegrityError):  # one row per (extraction, target, state, span)
            _link(connection, "plink_dup")
        for statement in ("UPDATE passage_links SET quote = 'x'", "DELETE FROM passage_links"):
            with pytest.raises(sqlite3.IntegrityError, match="append-only"):
                connection.execute(statement)
        # An impression: shown or not with its reason; a holdout names a link; the
        # learner's first response is written once and nothing else changes.
        _impression(connection)
        _impression(connection, "cimp_g", cue_id="cue_guide", link_id=None, kind="revisit", propensity=None,
                    seed=None)
        _impression(connection, "cimp_h", cue_id="dcue_2", shown=0, suppressed_reason="holdout", propensity=0.1)
        for bad in ({"id": "cimp_b1", "cue_id": "c_b1", "shown": 0, "suppressed_reason": None},
                    {"id": "cimp_b2", "cue_id": "c_b2", "shown": 1, "suppressed_reason": "spacing"},
                    {"id": "cimp_b3", "cue_id": "c_b3", "shown": 0, "suppressed_reason": "holdout", "link_id": None},
                    {"id": "cimp_b4", "cue_id": "c_b4", "shown": 0, "suppressed_reason": "skim"},
                    {"id": "cimp_b5", "cue_id": "c_b5", "density": "lots"},
                    {"id": "cimp_b6", "cue_id": "c_b6", "link_id": "plink_missing"},
                    {"id": "cimp_b7", "cue_id": "c_b7", "propensity": 0.0},
                    {"id": "cimp_b8", "cue_id": "dcue_1"}):  # one per (visit, cue)
            impression_id = bad.pop("id")
            with pytest.raises(sqlite3.IntegrityError):
                _impression(connection, impression_id, **bad)
        connection.execute("UPDATE reader_cue_impressions SET response = 'opened', responded_at = ? "
                           "WHERE id = 'cimp_1'", (NOW,))
        for statement in ("UPDATE reader_cue_impressions SET response = 'check_me' WHERE id = 'cimp_1'",
                          "UPDATE reader_cue_impressions SET shown = 0, suppressed_reason = 'spacing' WHERE id = 'cimp_g'",
                          "UPDATE reader_cue_impressions SET propensity = 0.5 WHERE id = 'cimp_h'",
                          "UPDATE reader_cue_impressions SET learning_object_id = 'lo_x' WHERE id = 'cimp_h'",
                          "DELETE FROM reader_cue_impressions"):
            with pytest.raises(sqlite3.IntegrityError):
                connection.execute(statement)
        with pytest.raises(sqlite3.IntegrityError):  # a response without its time
            connection.execute("UPDATE reader_cue_impressions SET response = 'opened' WHERE id = 'cimp_g'")
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


def test_215_adds_the_two_rw3b_tables_and_nothing_else(tmp_path):
    _check(_upgrade(tmp_path))


@pytest.mark.durability
def test_215_on_the_durability_lane(tmp_path):
    database = _upgrade(tmp_path)
    with closing(sqlite3.connect(database)) as connection:
        assert connection.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    _check(database)


def test_the_rw3b_tables_are_classified():
    assert role_for_table("passage_links") is TableRole.WORKFLOW
    assert role_for_table("reader_cue_impressions") is TableRole.RECEIPT


def test_the_head_fixture_is_at_head_in_rollback_mode_with_empty_rw3b_tables(tmp_path):
    from learnloop.db.copies import backup_database

    assert HEAD.read_bytes()[18:20] == b"\x01\x01"
    with closing(sqlite3.connect(f"file:{HEAD}?mode=ro", uri=True)) as connection:
        assert connection.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
        for table in ("passage_links", "reader_cue_impressions"):
            assert connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0
    database = tmp_path / "head.sqlite"
    backup_database(HEAD, database)
    _check(database)
