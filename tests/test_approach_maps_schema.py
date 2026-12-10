"""Adaptive hints H1's migration 211: ``approach_maps`` (spec_adaptive_hints_v1 §9, G-H13).

The 210 -> 211 upgrade adds the table, its two indexes and its two triggers
and nothing else; rows are immutable (a new version is a new row) and never
deleted; one row per item revision and seeds and per item version; the table
is WORKFLOW (paid output, no replayer); the head fixture is at 211 in
rollback mode; the durability lane runs the same upgrade under WAL.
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
from learnloop.db.migrate import UPGRADE_TEST_HELPER, apply_migrations, applied_versions, discover_migrations, \
    upgrade_allowance
from learnloop.db.stores import approach_maps as store
from learnloop.db.table_roles import TableRole, role_for_table
from tests.ro1_availability_helpers import RO1_ALTERED_TABLES
from tests.ad1_migration_helpers import AD1_ADDED_OBJECTS, AD1_ALTERED_TABLES
from tests.ad23_migration_helpers import AD23_ADDED_OBJECTS
from tests.figures_migration_helpers import RW5A_ADDED_OBJECTS
from tests.reader_rw3b_migration_helpers import RW3B_ADDED_OBJECTS
from tests.reader_rw7a_migration_helpers import RW7A_ADDED_OBJECTS
from tests.t1_batch_origin_migration_helpers import T1_ALTERED_TABLES
from tests.rw2d_receipts_migration_helpers import RW2D_ADDED_OBJECTS, RW2D_ALTERED_TABLES
from tests.retrieval_spaces_migration_helpers import P1_ADDED_OBJECTS
from tests.learner_claim_application_migration_helpers import CLAIM_POINT_ALTERED_TABLES
from tests.section_coverage_migration_helpers import C0A_ADDED_OBJECTS
from tests.figure_requests_migration_helpers import RW5D_ADDED_OBJECTS
from tests.session_ownership_migration_helpers import PR4_ADDED_OBJECTS, PR4_ALTERED_TABLES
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
from tests.helpers import MIGRATION_HEAD_FIXTURE
from tests.drop_dead_table_remainder_migration_helpers import J3_DROPPED_OBJECTS
from tests.drop_dead_tables_migration_helpers import J2_DROPPED_OBJECTS

HEAD = MIGRATION_HEAD_FIXTURE / "state.sqlite"
NOW = "2026-10-18T09:00:00Z"
#: §9's columns, plus the revision keys and the trigger H1 adds.
SPEC_COLUMNS = {"id", "practice_item_id", "practice_item_hash", "family_id", "version", "map_json", "seeds_json",
                "validation_json", "verified_goal", "model", "prompt_version", "input_hash", "created_at",
                "supersedes_id"}
H1_COLUMNS = {"seeds_hash", "structure_hash", "trigger"}


def _database_at_210(tmp_path: Path) -> Path:
    through = tmp_path / "through_210"
    through.mkdir()
    for migration in discover_migrations():
        if migration.version <= 210:
            (through / migration.path.name).write_text(migration.path.read_text(encoding="utf-8"), encoding="utf-8")
    database = tmp_path / "state.sqlite"
    apply_migrations(database, migrations_dir=through)
    assert max(applied_versions(database)) == 210
    return database


def _schema(database: Path) -> dict[str, str]:
    with closing(sqlite3.connect(database)) as connection:
        return {name: sql for name, sql in connection.execute(
            "SELECT name, sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%'")}


def _upgrade(tmp_path: Path) -> Path:
    database = _database_at_210(tmp_path)
    before = _schema(database)
    with upgrade_allowance(UPGRADE_TEST_HELPER):
        applied = apply_migrations(database)
    # Later migrations (adaptive hints H2b's 212) follow 211 on the way to head.
    assert [migration.version for migration in applied][0] == 211
    after = _schema(database)
    # Adaptive difficulty AD1's 213 (its receipts) follows on the way to head.
    # ... and adaptive difficulty's 214, Reader RW3b's 215, RW5a's 216 and RW7a's 217 (their two tables each), RW2d's 219 and local retrieval P1's 220.
    assert set(after) - set(before) - AD1_ADDED_OBJECTS - AD23_ADDED_OBJECTS - RW3B_ADDED_OBJECTS - RW5A_ADDED_OBJECTS - RW7A_ADDED_OBJECTS - RW2D_ADDED_OBJECTS - P1_ADDED_OBJECTS - C0A_ADDED_OBJECTS - RW5D_ADDED_OBJECTS - PR4_ADDED_OBJECTS - RW6B_ADDED_OBJECTS - C0B_ADDED_OBJECTS - C2_ADDED_OBJECTS - P3_ADDED_OBJECTS - TE1_ADDED_OBJECTS - P5_ADDED_OBJECTS - RW5C_ADDED_OBJECTS - M2A_ADDED_OBJECTS - DATA_CAPTURE_ADDED_OBJECTS - FOLLOWUP_ADDED_OBJECTS - MARKS_ADDED_OBJECTS - RO0_ADDED_OBJECTS - RO2_ADDED_OBJECTS - RO4_ADDED_OBJECTS - TE2LOG_ADDED_OBJECTS - IH3_ADDED_OBJECTS - B1_ADDED_OBJECTS - SEEN_SPANS_ADDED_OBJECTS - TOPIC_WORK_ADDED_OBJECTS - JOB_PROGRESS_ADDED_OBJECTS - APPLICATION_ORDER_ADDED_OBJECTS - LIFECYCLE_INPUTS_ADDED_OBJECTS - RD0_ADDED_OBJECTS - RD0_GUARDS_ADDED_OBJECTS - MASTERY_SEED_ADDED_OBJECTS - RD4_ADDED_OBJECTS - RD8A_ADDED_OBJECTS - RD10_ADDED_OBJECTS - RD7A_ADDED_OBJECTS - GRADE_CURVE_OBJECTS - WRITER_FENCE_OBJECTS - WB3_ADDED_OBJECTS - TE6_ADDED_OBJECTS - INPUT_CAPTURE_ADDED_OBJECTS - REVEAL_VERDICTS_ADDED_OBJECTS - PARTIAL_RECEIPTS_ADDED_OBJECTS - LESSON_INPUTS_ADDED_OBJECTS - DEBTS_AND_OUTCOMES_ADDED_OBJECTS - EVIDENCE_ORDER_ADDED_OBJECTS == {"approach_maps", "idx_approach_maps_item", "idx_approach_maps_family",
                                        "approach_maps_no_update", "approach_maps_no_delete"}
    # 212 rebuilds the two learner-text tables (their source_kind CHECK only).
    # Adaptive difficulty AD1's 213 adds two practice_attempts columns on the way.
    assert {name: sql for name, sql in after.items()
            if name in before and not name.startswith("learner_text_gap") and name not in EVIDENCE_ORDER_ALTERED_TABLES | AD1_ALTERED_TABLES | T1_ALTERED_TABLES | (RW2D_ALTERED_TABLES | CLAIM_POINT_ALTERED_TABLES | PR4_ALTERED_TABLES | DR2_ALTERED_TABLES | P3_ALTERED_TABLES | (TE1_ALTERED_TABLES | (B1_ALTERED_TABLES | (K35_ALTERED_TABLES | SECTION_END_ALTERED_TABLES | ROUTER_STOP_ALTERED_TABLES | WB3_PRE_RD0_ALTERED_TABLES | INPUT_CAPTURE_ALTERED_TABLES)) | RO1_ALTERED_TABLES))} \
        == {name: sql for name, sql in before.items()
            if name not in (J2_DROPPED_OBJECTS | J3_DROPPED_OBJECTS) and not name.startswith("learner_text_gap") and name not in EVIDENCE_ORDER_ALTERED_TABLES | AD1_ALTERED_TABLES | T1_ALTERED_TABLES | (RW2D_ALTERED_TABLES | CLAIM_POINT_ALTERED_TABLES | PR4_ALTERED_TABLES | DR2_ALTERED_TABLES | P3_ALTERED_TABLES | (TE1_ALTERED_TABLES | (B1_ALTERED_TABLES | (K35_ALTERED_TABLES | SECTION_END_ALTERED_TABLES | ROUTER_STOP_ALTERED_TABLES | WB3_PRE_RD0_ALTERED_TABLES | INPUT_CAPTURE_ALTERED_TABLES)) | RO1_ALTERED_TABLES))}  # nothing else changed
    return database


def _row(map_id: str, **columns) -> dict:
    return {"id": map_id, "practice_item_id": "pi_1", "practice_item_hash": "h1", "family_id": None, "version": 1,
            "map_json": "{}", "seeds_json": "{}", "seeds_hash": "s1", "structure_hash": "t1",
            "validation_json": "{}", "verified_goal": 0, "trigger": "cli", "model": "m", "prompt_version": "v",
            "input_hash": "i", "created_at": NOW, "supersedes_id": None, **columns}


def _check(database: Path) -> None:
    with closing(connect(database)) as connection:
        columns = [row[1] for row in connection.execute("PRAGMA table_info(approach_maps)")]
        assert tuple(columns) == store.COLUMNS and set(columns) == SPEC_COLUMNS | H1_COLUMNS
        store.insert_map(connection, _row("am_1"))
        store.insert_map(connection, _row("am_2", version=2, seeds_hash="s2", supersedes_id="am_1"))
        assert store.next_version(connection, "pi_1") == (3, "am_2")
        for bad in (_row("am_x", version=2, seeds_hash="s9"),  # the version is taken
                    _row("am_y", version=3, seeds_hash="s1"),  # this revision and seeds are stored
                    _row("am_z", version=3, seeds_hash="s3", trigger="replay"),
                    _row("am_w", version=3, seeds_hash="s4", verified_goal=2),
                    _row("am_v", version=0, seeds_hash="s5"),
                    _row("am_u", version=3, seeds_hash="s6", supersedes_id="am_u"),
                    _row("am_t", version=3, seeds_hash="s7", supersedes_id="am_missing")):
            with pytest.raises(sqlite3.IntegrityError):
                store.insert_map(connection, bad)
        for statement in ("UPDATE approach_maps SET map_json = '{\"x\": 1}' WHERE id = 'am_1'",
                          "UPDATE approach_maps SET supersedes_id = NULL WHERE id = 'am_2'",
                          "DELETE FROM approach_maps WHERE id = 'am_1'"):
            with pytest.raises(sqlite3.IntegrityError):
                connection.execute(statement)
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        connection.commit()
        assert store.latest_map(connection, "pi_1")["id"] == "am_2"
        assert store.current_map(connection, "pi_1", practice_item_hash="h1", structure_hash="t1")["id"] == "am_2"
        assert store.map_exists(connection, "am_1") and not store.map_exists(connection, "am_9")


def test_211_adds_approach_maps_and_nothing_else(tmp_path):
    _check(_upgrade(tmp_path))


@pytest.mark.durability
def test_211_on_the_durability_lane(tmp_path):
    database = _upgrade(tmp_path)
    with closing(sqlite3.connect(database)) as connection:
        assert connection.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    _check(database)


def test_the_head_fixture_carries_the_empty_table(tmp_path):
    from learnloop.db.copies import backup_database

    database = tmp_path / "head.sqlite"
    backup_database(HEAD, database)
    with closing(sqlite3.connect(database)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM approach_maps").fetchone()[0] == 0
    _check(database)


def test_approach_maps_is_workflow():
    assert role_for_table("approach_maps") is TableRole.WORKFLOW


def test_the_store_refuses_unknown_columns(tmp_path):
    from learnloop.db.copies import backup_database

    database = tmp_path / "head.sqlite"
    backup_database(HEAD, database)
    with closing(connect(database)) as connection:
        with pytest.raises(ValueError, match="routes"):
            store.insert_map(connection, {**_row("am_1"), "routes": "[]"})


def test_the_head_fixture_is_at_head_in_rollback_mode():
    assert HEAD.read_bytes()[18:20] == b"\x01\x01"
    for suffix in ("-wal", "-shm", "-journal"):
        assert not HEAD.with_name(HEAD.name + suffix).exists()
