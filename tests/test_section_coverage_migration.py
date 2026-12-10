"""Curriculum C0a: migration 222 (section_coverage), its table role and AD classification."""
from __future__ import annotations

from tests.input_capture_migration_helpers import INPUT_CAPTURE_ADDED_OBJECTS, INPUT_CAPTURE_ALTERED_TABLES
from tests.lesson_partial_receipts_migration_helpers import PARTIAL_RECEIPTS_ADDED_OBJECTS
from tests.boundary_debts_migration_helpers import DEBTS_AND_OUTCOMES_ADDED_OBJECTS
from tests.evidence_order_migration_helpers import EVIDENCE_ORDER_ADDED_OBJECTS, EVIDENCE_ORDER_ALTERED_BESIDE_EARLIER
from tests.lesson_inputs_migration_helpers import LESSON_INPUTS_ADDED_OBJECTS
from tests.reveal_verdicts_migration_helpers import REVEAL_VERDICTS_ADDED_OBJECTS

import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from learnloop.db.migrate import UPGRADE_TEST_HELPER, applied_versions, apply_migrations, discover_migrations, upgrade_allowance
from learnloop.db.table_roles import TableRole, tables_for_role
from tests.ro1_availability_helpers import RO1_ALTERED_TABLES
from tests.te3a_migration_helpers import TE3A_ALTERED_TABLES
from tests.figure_requests_migration_helpers import RW5D_ADDED_OBJECTS, RW5D_ALTERED_TABLES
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
from tests.reader_ca2_fix_orchestrator_helpers import CA2_ALTERED_TABLES
from tests.learner_claim_superseded_migration_helpers import SUPERSEDED_ALTERED_TABLES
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
from tests.section_coverage_migration_helpers import C0A_ADDED_OBJECTS
from tests.drop_dead_table_remainder_migration_helpers import J3_DROPPED_OBJECTS
from tests.drop_dead_tables_migration_helpers import J2_DROPPED_OBJECTS

HEAD = MIGRATION_HEAD_FIXTURE / "state.sqlite"
NOW = "2026-10-25T12:00:00Z"


def _database_at(tmp_path: Path, version: int) -> Path:
    through = tmp_path / f"through_{version}"
    through.mkdir()
    for migration in discover_migrations():
        if migration.version <= version:
            (through / migration.path.name).write_text(migration.path.read_text(encoding="utf-8"), encoding="utf-8")
    database = tmp_path / "state.sqlite"
    apply_migrations(database, migrations_dir=through)
    return database


def _schema(database: Path) -> dict[str, str]:
    with closing(sqlite3.connect(database)) as connection:
        return {name: sql or "" for name, sql in connection.execute(
            "SELECT name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_stat%'")}


def test_222_adds_one_table_and_alters_nothing(tmp_path):
    # Built on LP-min (a)'s 221 at the landing (the branch had 222 on 220; the runner is set-based).
    database = _database_at(tmp_path, 221)
    before = _schema(database)
    with upgrade_allowance(UPGRADE_TEST_HELPER):
        applied = apply_migrations(database)
    assert [migration.version for migration in applied] == migrations_from(222)
    after = _schema(database)
    # Reader CA2's 223 (one workbench_sessions column) and RW5d P1's 224 (its table, and
    # interactive_figures rebuilt) follow on the way to head.
    # The successor mvp-0.36's 225 (one learner_claims column) and mobile PR-4's 226 too.
    assert {name for name in before if before[name] != after.get(name)} - (J2_DROPPED_OBJECTS | J3_DROPPED_OBJECTS) - INPUT_CAPTURE_ALTERED_TABLES - EVIDENCE_ORDER_ALTERED_BESIDE_EARLIER == (
        CA2_ALTERED_TABLES | RW5D_ALTERED_TABLES | SUPERSEDED_ALTERED_TABLES | PR4_ALTERED_TABLES | DR2_ALTERED_TABLES | C5_ALTERED_TABLES | P3_ALTERED_TABLES | UNLINKED_ALTERED_TABLES | (TE1_ALTERED_TABLES | (B1_ALTERED_TABLES | (K35_ALTERED_TABLES | SECTION_END_ALTERED_TABLES | ROUTER_STOP_ALTERED_TABLES | WB3_PRE_RD0_ALTERED_TABLES)) | RO1_ALTERED_TABLES | TE3A_ALTERED_TABLES)
    )
    assert set(after) - set(before) - RW5D_ADDED_OBJECTS - PR4_ADDED_OBJECTS - RW6B_ADDED_OBJECTS - C0B_ADDED_OBJECTS - C2_ADDED_OBJECTS - P3_ADDED_OBJECTS - TE1_ADDED_OBJECTS - P5_ADDED_OBJECTS - RW5C_ADDED_OBJECTS - M2A_ADDED_OBJECTS - DATA_CAPTURE_ADDED_OBJECTS - FOLLOWUP_ADDED_OBJECTS - MARKS_ADDED_OBJECTS - RO0_ADDED_OBJECTS - RO2_ADDED_OBJECTS - RO4_ADDED_OBJECTS - TE2LOG_ADDED_OBJECTS - IH3_ADDED_OBJECTS - B1_ADDED_OBJECTS - SEEN_SPANS_ADDED_OBJECTS - TOPIC_WORK_ADDED_OBJECTS - JOB_PROGRESS_ADDED_OBJECTS - APPLICATION_ORDER_ADDED_OBJECTS - LIFECYCLE_INPUTS_ADDED_OBJECTS - RD0_ADDED_OBJECTS - RD0_GUARDS_ADDED_OBJECTS - MASTERY_SEED_ADDED_OBJECTS - RD4_ADDED_OBJECTS - RD8A_ADDED_OBJECTS - RD10_ADDED_OBJECTS - RD7A_ADDED_OBJECTS - GRADE_CURVE_OBJECTS - WRITER_FENCE_OBJECTS - WB3_ADDED_OBJECTS - TE6_ADDED_OBJECTS - INPUT_CAPTURE_ADDED_OBJECTS - REVEAL_VERDICTS_ADDED_OBJECTS - PARTIAL_RECEIPTS_ADDED_OBJECTS - LESSON_INPUTS_ADDED_OBJECTS - DEBTS_AND_OUTCOMES_ADDED_OBJECTS - EVIDENCE_ORDER_ADDED_OBJECTS == C0A_ADDED_OBJECTS


def test_the_head_fixture_is_at_222_in_rollback_mode():
    versions = applied_versions(HEAD)
    assert 221 in versions  # rebuilt at the landing on main's head 221 (LP-min (a)'s claim fixes)
    assert HEAD.read_bytes()[18:20] == b"\x01\x01"
    with closing(sqlite3.connect(f"file:{HEAD}?mode=ro", uri=True)) as connection:
        assert connection.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
        assert connection.execute("SELECT COUNT(*) FROM section_coverage").fetchone()[0] == 0


def test_table_role_and_ad_classification():
    from learnloop.adaptive_difficulty import protected_tables as PT

    assert "section_coverage" in tables_for_role(TableRole.WORKFLOW)
    assert PT.role("section_coverage") == PT.PROTECTED
    assert "section_coverage" in PT.READING


def _ledger(connection, ledger_id: str = "scv_l1") -> None:
    connection.execute(
        "INSERT INTO judgment_ledger (id, created_at, task, left_kind, left_id, right_kind, right_id, judge, "
        "judge_model, prompt_version, input_hash, verdict, score, rationale) VALUES (?, ?, 'section_coverage', "
        "'learning_object', 'lo', 'reader_section', 'ext/u1', 'llm', 'm', 'v', 'h', 'develops', 1.0, '{}')",
        (ledger_id, NOW))


def _row(connection, row_id: str, **columns) -> None:
    row = {"id": row_id, "extraction_id": "ext", "section_id": "u1", "learning_object_id": "lo",
           "treatment": "develops", "roles_json": "[]", "assumes_json": "[]", "notation_md": None,
           "origin": "retrieval", "candidate_rank": 0, "learner_override": None, "learner_text": None,
           "section_hash": "sh", "lo_hash": "lh", "state_key": "k1", "ledger_id": "scv_l1", "model": "m",
           "prompt_version": "v", "created_at": NOW, **columns}
    names = list(row)
    connection.execute(f"INSERT INTO section_coverage ({','.join(names)}) VALUES ({','.join('?' for _ in names)})",
                       tuple(row[name] for name in names))


def test_the_constraints(tmp_path):
    database = _database_at(tmp_path, 222)
    with closing(sqlite3.connect(database)) as connection:
        _ledger(connection)
        _row(connection, "a")
        with pytest.raises(sqlite3.IntegrityError):  # one judge row per (LO, state, reading, section)
            _row(connection, "b")
        _row(connection, "c", learner_override="not_about", treatment=None, origin="learner")
        _row(connection, "d", learner_override="not_about", treatment=None, origin="learner")  # learner rows repeat
        with pytest.raises(sqlite3.IntegrityError):  # a judge row has a treatment
            _row(connection, "e", treatment=None, state_key="k2")
        with pytest.raises(sqlite3.IntegrityError):
            _row(connection, "f", treatment="maybe", state_key="k3")
        with pytest.raises(sqlite3.IntegrityError):
            _row(connection, "g", origin="guess", state_key="k4")
        connection.commit()
        with pytest.raises(sqlite3.DatabaseError, match="append-only"):
            connection.execute("UPDATE section_coverage SET treatment = 'mentions'")
        with pytest.raises(sqlite3.DatabaseError, match="append-only"):
            connection.execute("DELETE FROM section_coverage")


@pytest.mark.durability
def test_222_on_the_durability_lane(tmp_path):
    from learnloop.db.connection import connect

    database = _database_at(tmp_path, 221)
    with upgrade_allowance(UPGRADE_TEST_HELPER):
        assert [migration.version for migration in apply_migrations(database)] == migrations_from(222)
    with closing(sqlite3.connect(database)) as connection:
        assert connection.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    with closing(connect(database)) as connection:
        _ledger(connection)
        _row(connection, "a")
        connection.commit()
        with pytest.raises(sqlite3.DatabaseError, match="append-only"):
            connection.execute("DELETE FROM section_coverage")
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
