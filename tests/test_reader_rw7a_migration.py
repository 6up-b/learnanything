"""Reader RW7a's migration 217 (spec_reader_workbench_v1 §10.1, §11): ``reader_path_sections`` and ``reader_path_depths``.

The 215 -> 217 upgrade (AD2+AD3 holds 214 on its own branch, and RW5a's 216
lands on the way; the runner has no contiguity rule) adds the two tables with every
column §10.1 names, their indexes and append-only triggers, and alters
nothing else. Both are WORKFLOW (paid outputs and the learner's choices,
never re-run on rebuild, read by no replay). A judge row cites its
``judgment_ledger`` verdict and is unique per (reading, depth, state, section);
overrides are rows of their own. The durability lane runs the upgrade with
production pragmas.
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
from tests.reader_rw7a_migration_helpers import RW7A_ADDED_OBJECTS
from tests.drop_dead_table_remainder_migration_helpers import J3_DROPPED_OBJECTS
from tests.drop_dead_tables_migration_helpers import J2_DROPPED_OBJECTS

HEAD = MIGRATION_HEAD_FIXTURE / "state.sqlite"
NOW = "2026-10-21T10:00:00Z"
SECTION_10_1 = {"id", "extraction_id", "depth", "section_id", "label", "reason", "exercise_span_id",
                "learner_override", "ledger_id", "state_key", "model", "prompt_version", "created_at"}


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
    database = _database_at(tmp_path, 215)
    before = _schema(database)
    with upgrade_allowance(UPGRADE_TEST_HELPER):
        applied = apply_migrations(database)
    # Reader RW5a's 216 (its own two tables, altering nothing) lands with 217 on the way to head.
    assert [migration.version for migration in applied] == migrations_from(216)  # and T1's 218, RW2d's 219, local retrieval P1's 220
    after = _schema(database)
    assert set(after) - set(before) - RW5A_ADDED_OBJECTS - RW2D_ADDED_OBJECTS - P1_ADDED_OBJECTS - C0A_ADDED_OBJECTS - RW5D_ADDED_OBJECTS - PR4_ADDED_OBJECTS - RW6B_ADDED_OBJECTS - C0B_ADDED_OBJECTS - C2_ADDED_OBJECTS - P3_ADDED_OBJECTS - TE1_ADDED_OBJECTS - P5_ADDED_OBJECTS - RW5C_ADDED_OBJECTS - M2A_ADDED_OBJECTS - DATA_CAPTURE_ADDED_OBJECTS - FOLLOWUP_ADDED_OBJECTS - MARKS_ADDED_OBJECTS - RO0_ADDED_OBJECTS - RO2_ADDED_OBJECTS - RO4_ADDED_OBJECTS - TE2LOG_ADDED_OBJECTS - IH3_ADDED_OBJECTS - B1_ADDED_OBJECTS - SEEN_SPANS_ADDED_OBJECTS - TOPIC_WORK_ADDED_OBJECTS - JOB_PROGRESS_ADDED_OBJECTS - APPLICATION_ORDER_ADDED_OBJECTS - LIFECYCLE_INPUTS_ADDED_OBJECTS - RD0_ADDED_OBJECTS - RD0_GUARDS_ADDED_OBJECTS - MASTERY_SEED_ADDED_OBJECTS - RD4_ADDED_OBJECTS - RD8A_ADDED_OBJECTS - RD10_ADDED_OBJECTS - RD7A_ADDED_OBJECTS - GRADE_CURVE_OBJECTS - WRITER_FENCE_OBJECTS - WB3_ADDED_OBJECTS - TE6_ADDED_OBJECTS - INPUT_CAPTURE_ADDED_OBJECTS - REVEAL_VERDICTS_ADDED_OBJECTS - PARTIAL_RECEIPTS_ADDED_OBJECTS - LESSON_INPUTS_ADDED_OBJECTS - DEBTS_AND_OUTCOMES_ADDED_OBJECTS - EVIDENCE_ORDER_ADDED_OBJECTS == RW7A_ADDED_OBJECTS
    assert {name for name in before if before[name] != after.get(name)} - (J2_DROPPED_OBJECTS | J3_DROPPED_OBJECTS) - T1_ALTERED_TABLES - (RW2D_ALTERED_TABLES | CLAIM_POINT_ALTERED_TABLES | PR4_ALTERED_TABLES | DR2_ALTERED_TABLES | C5_ALTERED_TABLES | P3_ALTERED_TABLES | UNLINKED_ALTERED_TABLES | TE1_ALTERED_TABLES | (B1_ALTERED_TABLES | (K35_ALTERED_TABLES | SECTION_END_ALTERED_TABLES | ROUTER_STOP_ALTERED_TABLES | WB3_PRE_RD0_ALTERED_TABLES)) | TE3A_ALTERED_TABLES) - GRADE_CURVE_OBJECTS - WRITER_FENCE_OBJECTS - WB3_ADDED_OBJECTS - TE6_ADDED_OBJECTS - INPUT_CAPTURE_ADDED_OBJECTS - REVEAL_VERDICTS_ADDED_OBJECTS - PARTIAL_RECEIPTS_ADDED_OBJECTS - LESSON_INPUTS_ADDED_OBJECTS - DEBTS_AND_OUTCOMES_ADDED_OBJECTS - EVIDENCE_ORDER_ADDED_OBJECTS - INPUT_CAPTURE_ALTERED_TABLES - EVIDENCE_ORDER_ALTERED_TABLES == set(), "217 alters nothing"
    return database


def _ledger(connection, ledger_id: str = "rpj_1") -> None:
    connection.execute(
        "INSERT INTO judgment_ledger (id, created_at, task, left_kind, left_id, right_kind, right_id, judge, "
        "judge_model, prompt_version, input_hash, verdict, score, rationale) VALUES (?, ?, 'reading_path_role', "
        "'reading_path', 'ext:fluency', 'reader_section', 'u1', 'llm', 'm', 'v', 'h', 'core', NULL, '{}')",
        (ledger_id, NOW))


def _section(connection, row_id: str = "rps_1", **columns) -> None:
    row = {"id": row_id, "extraction_id": "ext", "depth": "fluency", "section_id": "u1", "label": "core",
           "reason": "needed", "exercise_span_id": None, "learner_override": None, "ledger_id": "rpj_1",
           "state_key": "k", "model": "m", "prompt_version": "v", "created_at": NOW, **columns}
    names = sorted(row)
    connection.execute(
        f"INSERT INTO reader_path_sections ({', '.join(names)}) VALUES ({', '.join('?' for _ in names)})",
        [row[name] for name in names])


def _check(database: Path) -> None:
    with closing(connect(database)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        assert {row[1] for row in connection.execute("PRAGMA table_info(reader_path_sections)")} == SECTION_10_1
        assert {row[1] for row in connection.execute("PRAGMA table_info(reader_path_depths)")} == {
            "id", "source_id", "depth", "created_at"}
        _ledger(connection)
        _section(connection)
        # Every label and override the spec names, each a row of its own.
        for index, label in enumerate(("prerequisite", "enrichment", "already_shown", "assumed")):
            _section(connection, f"rps_l{index}", section_id=f"u{index + 2}", label=label)
        for index, choice in enumerate(("read_anyway", "skip", "none")):
            _section(connection, f"rps_o{index}", learner_override=choice)
        for bad in ({"id": "rps_b1", "section_id": "b1", "ledger_id": "rpj_missing"},
                    {"id": "rps_b2", "section_id": "b2", "label": "essential"},
                    {"id": "rps_b3", "section_id": "b3", "depth": "mastery"},
                    {"id": "rps_b4", "section_id": "b4", "learner_override": "mark_known"},
                    {"id": "rps_b5"}):  # one judge row per (reading, depth, state, section)
            row_id = bad.pop("id")
            with pytest.raises(sqlite3.IntegrityError):
                _section(connection, row_id, **bad)
        for statement in ("UPDATE reader_path_sections SET label = 'enrichment'", "DELETE FROM reader_path_sections"):
            with pytest.raises(sqlite3.IntegrityError, match="append-only"):
                connection.execute(statement)
        connection.execute("INSERT INTO reader_path_depths (id, source_id, depth, created_at) VALUES "
                           "('rpd_1', 'src', 'get_the_idea', ?)", (NOW,))
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("INSERT INTO reader_path_depths (id, source_id, depth, created_at) VALUES "
                               "('rpd_2', 'src', 'deep', ?)", (NOW,))
        for statement in ("UPDATE reader_path_depths SET depth = 'fluency'", "DELETE FROM reader_path_depths"):
            with pytest.raises(sqlite3.IntegrityError, match="append-only"):
                connection.execute(statement)
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


def test_217_adds_the_two_rw7a_tables_and_nothing_else(tmp_path):
    _check(_upgrade(tmp_path))


@pytest.mark.durability
def test_217_on_the_durability_lane(tmp_path):
    database = _upgrade(tmp_path)
    with closing(sqlite3.connect(database)) as connection:
        assert connection.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    _check(database)


def test_the_rw7a_tables_are_workflow():
    assert role_for_table("reader_path_sections") is TableRole.WORKFLOW
    assert role_for_table("reader_path_depths") is TableRole.WORKFLOW


def test_the_head_fixture_is_at_217_in_rollback_mode_with_empty_rw7a_tables(tmp_path):
    from learnloop.db.copies import backup_database

    assert HEAD.read_bytes()[18:20] == b"\x01\x01"
    # RW5a's 216 landed after RW7a; AD2+AD3's 214 joined them at its compose round, T1's 218, RW2d's 219 and local retrieval P1's 220 after.
    assert {214, 215, 216, 217, 218, 219, 220, 221} <= set(applied_versions(HEAD))
    with closing(sqlite3.connect(f"file:{HEAD}?mode=ro", uri=True)) as connection:
        assert connection.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
        for table in ("reader_path_sections", "reader_path_depths"):
            assert connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0
    database = tmp_path / "head.sqlite"
    backup_database(HEAD, database)
    _check(database)
