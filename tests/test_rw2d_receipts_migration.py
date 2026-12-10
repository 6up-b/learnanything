"""Reader workbench RW2d: migration 219 (``field_signal_receipts``).

One RECEIPT table, append-only by trigger: what the predecessor's field
derivation and placement rule would have decided where RW2d's workbench
signals changed a fast-track or quick-check decision; and one column,
``workbench_sessions.contract_subject_id``, the subject recorded with a
session's frozen contract (re-review F3). Nothing else is added or altered.
"""
from __future__ import annotations

from tests.input_capture_migration_helpers import INPUT_CAPTURE_ADDED_OBJECTS, INPUT_CAPTURE_ALTERED_TABLES
from tests.lesson_partial_receipts_migration_helpers import PARTIAL_RECEIPTS_ADDED_OBJECTS
from tests.boundary_debts_migration_helpers import DEBTS_AND_OUTCOMES_ADDED_OBJECTS
from tests.evidence_order_migration_helpers import EVIDENCE_ORDER_ADDED_OBJECTS, EVIDENCE_ORDER_ALTERED_BESIDE_EARLIER
from tests.lesson_inputs_migration_helpers import LESSON_INPUTS_ADDED_OBJECTS
from tests.reveal_verdicts_migration_helpers import REVEAL_VERDICTS_ADDED_OBJECTS

from contextlib import closing
from pathlib import Path
import sqlite3

import pytest

from learnloop.db.migrate import (
    UPGRADE_TEST_HELPER,
    applied_versions,
    apply_migrations,
    discover_migrations,
    upgrade_allowance,
)
from learnloop.db.table_roles import TableRole, role_for_table
from tests.te3a_migration_helpers import TE3A_ALTERED_TABLES
from tests.retrieval_spaces_migration_helpers import P1_ADDED_OBJECTS
from tests.learner_claim_application_migration_helpers import CLAIM_POINT_ALTERED_TABLES
from tests.section_coverage_migration_helpers import C0A_ADDED_OBJECTS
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
from tests.rw2d_receipts_migration_helpers import RW2D_ADDED_OBJECTS, RW2D_ALTERED_TABLES
from tests.drop_dead_table_remainder_migration_helpers import J3_DROPPED_OBJECTS
from tests.drop_dead_tables_migration_helpers import J2_DROPPED_OBJECTS

HEAD = MIGRATION_HEAD_FIXTURE / "state.sqlite"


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


def _receipt(**overrides):
    row = {
        "id": "r1", "receipt_key": "fast_track::lo:abc", "decision_kind": "fast_track", "decision_ref": None,
        "learning_object_id": "lo", "signal_ids_json": "[]", "predecessor_json": "{}", "successor_json": "{}",
        "signal_version": "workbench-field-signals-v1", "algorithm_version": "mvp-0.31",
        "created_at": "2026-10-24T00:00:00Z",
    }
    row.update(overrides)
    return row


def test_219_adds_the_receipt_table_and_the_subject_column_and_nothing_else(tmp_path):
    database = _database_at(tmp_path, 218)
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.execute(
            "INSERT INTO workbench_sessions (id, practice_item_id, stem_md, origin, entry, status, created_at, "
            "updated_at, assessment_contract_version_id) "
            "VALUES ('wb_old', 'pi', 'A problem.', 'reader', 'work_through', 'open', 't', 't', 'acv')"
        )
    before = _schema(database)
    with upgrade_allowance(UPGRADE_TEST_HELPER):
        applied = apply_migrations(database)
    # Local retrieval P1's 220 (its three tables, altering nothing) follows on the way to head.
    assert [migration.version for migration in applied] == migrations_from(219)
    after = _schema(database)
    assert set(after) - set(before) - P1_ADDED_OBJECTS - C0A_ADDED_OBJECTS - RW5D_ADDED_OBJECTS - PR4_ADDED_OBJECTS - RW6B_ADDED_OBJECTS - C0B_ADDED_OBJECTS - C2_ADDED_OBJECTS - P3_ADDED_OBJECTS - TE1_ADDED_OBJECTS - P5_ADDED_OBJECTS - RW5C_ADDED_OBJECTS - M2A_ADDED_OBJECTS - DATA_CAPTURE_ADDED_OBJECTS - FOLLOWUP_ADDED_OBJECTS - MARKS_ADDED_OBJECTS - RO0_ADDED_OBJECTS - RO2_ADDED_OBJECTS - RO4_ADDED_OBJECTS - TE2LOG_ADDED_OBJECTS - IH3_ADDED_OBJECTS - B1_ADDED_OBJECTS - SEEN_SPANS_ADDED_OBJECTS - TOPIC_WORK_ADDED_OBJECTS - JOB_PROGRESS_ADDED_OBJECTS - APPLICATION_ORDER_ADDED_OBJECTS - LIFECYCLE_INPUTS_ADDED_OBJECTS - RD0_ADDED_OBJECTS - RD0_GUARDS_ADDED_OBJECTS - MASTERY_SEED_ADDED_OBJECTS - RD4_ADDED_OBJECTS - RD8A_ADDED_OBJECTS - RD10_ADDED_OBJECTS - RD7A_ADDED_OBJECTS - GRADE_CURVE_OBJECTS - WRITER_FENCE_OBJECTS - WB3_ADDED_OBJECTS - TE6_ADDED_OBJECTS - INPUT_CAPTURE_ADDED_OBJECTS - REVEAL_VERDICTS_ADDED_OBJECTS - PARTIAL_RECEIPTS_ADDED_OBJECTS - LESSON_INPUTS_ADDED_OBJECTS - DEBTS_AND_OUTCOMES_ADDED_OBJECTS - EVIDENCE_ORDER_ADDED_OBJECTS == RW2D_ADDED_OBJECTS
    assert {name for name in set(before) - (J2_DROPPED_OBJECTS | J3_DROPPED_OBJECTS) if before[name] != after[name]} - GRADE_CURVE_OBJECTS - WRITER_FENCE_OBJECTS - WB3_ADDED_OBJECTS - TE6_ADDED_OBJECTS - INPUT_CAPTURE_ADDED_OBJECTS - REVEAL_VERDICTS_ADDED_OBJECTS - PARTIAL_RECEIPTS_ADDED_OBJECTS - LESSON_INPUTS_ADDED_OBJECTS - DEBTS_AND_OUTCOMES_ADDED_OBJECTS - EVIDENCE_ORDER_ADDED_OBJECTS - INPUT_CAPTURE_ALTERED_TABLES - EVIDENCE_ORDER_ALTERED_BESIDE_EARLIER == (RW2D_ALTERED_TABLES | CLAIM_POINT_ALTERED_TABLES | RW5D_ALTERED_TABLES | PR4_ALTERED_TABLES | DR2_ALTERED_TABLES | C5_ALTERED_TABLES | P3_ALTERED_TABLES | UNLINKED_ALTERED_TABLES | TE1_ALTERED_TABLES | (B1_ALTERED_TABLES | (K35_ALTERED_TABLES | SECTION_END_ALTERED_TABLES | ROUTER_STOP_ALTERED_TABLES | WB3_PRE_RD0_ALTERED_TABLES)) | TE3A_ALTERED_TABLES)
    assert role_for_table("field_signal_receipts") is TableRole.RECEIPT
    with closing(sqlite3.connect(database)) as connection:
        columns = [row[1] for row in connection.execute("PRAGMA table_info(workbench_sessions)")]
        # Reader CA2's 221 adds earlier_opened_at after it on the way to head.
        assert columns[-2:] == ["contract_subject_id", "earlier_opened_at"]
        # A session from before 219 has no subject on record: the field says so.
        assert connection.execute(
            "SELECT contract_subject_id FROM workbench_sessions WHERE id = 'wb_old'").fetchone() == (None,)


def test_the_receipts_are_append_only_and_keyed_once(tmp_path):
    from learnloop.db.stores import field_signal_receipts as store

    database = _database_at(tmp_path, 219)
    with closing(sqlite3.connect(database)) as connection:
        assert store.insert_receipt(connection, _receipt())
        assert not store.insert_receipt(connection, _receipt(id="r2"))  # same key: ignored
        with pytest.raises(sqlite3.IntegrityError):
            store.insert_receipt(connection, _receipt(id="r3", receipt_key="k3", decision_kind="queue"))
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute("UPDATE field_signal_receipts SET learning_object_id = 'x'")
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute("DELETE FROM field_signal_receipts")
        assert [row["id"] for row in store.receipts(connection)] == ["r1"]


def test_the_head_fixture_holds_219_in_rollback_mode():
    assert 219 in applied_versions(HEAD)
    assert HEAD.read_bytes()[18:20] == b"\x01\x01"
    with closing(sqlite3.connect(f"file:{HEAD}?mode=ro", uri=True)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM field_signal_receipts").fetchone() == (0,)
        assert "contract_subject_id" in [row[1] for row in connection.execute("PRAGMA table_info(workbench_sessions)")]
        assert connection.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
    for suffix in ("-wal", "-shm", "-journal"):
        assert not HEAD.with_name(HEAD.name + suffix).exists()


@pytest.mark.durability
def test_219_on_the_durability_lane(tmp_path):
    from learnloop.db.stores import field_signal_receipts as store

    database = _database_at(tmp_path, 218)
    with upgrade_allowance(UPGRADE_TEST_HELPER):
        assert [migration.version for migration in apply_migrations(database)] == migrations_from(219)
    with closing(sqlite3.connect(database)) as connection:
        assert connection.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        with connection:
            assert store.insert_receipt(connection, _receipt())
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute("DELETE FROM field_signal_receipts")
