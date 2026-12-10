"""Adaptive difficulty AD2+AD3's migration 214 (spec_adaptive_difficulty_v1 §11.2; docs/reviews/adaptive-difficulty-ad23.md).

The 213 -> 214 upgrade adds exactly §11.2's AD2/AD3 tables and alters only the two AD1 receipts it
stamps with the protection epoch (the AD23 redesign, round 2: ``item_serve_inputs`` gains a column,
``ad_reading_opportunities`` is rebuilt with its identity gaining the epoch; every row kept):
``ad_selections`` and ``ad_dose_offers`` (RAW_LEDGER, append-only by trigger),
``ad_commission_results``, ``ad_relatedness_runs`` and
``ad_coupling_versions`` (RECEIPT, append-only), ``ad_state`` and
``ad_attempt_trace`` (DERIVED, the AD replayer) and ``item_forecast_scores``
(DERIVED, the forecast-score replayer). Every pre-existing row is unchanged.
The head fixture (tests/helpers.py's MIGRATION_HEAD_FIXTURE) holds 214 with main's 215-220, in rollback mode; the durability lane runs the same
upgrade under WAL; the FK check is clean.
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
from learnloop.db.migrate import UPGRADE_TEST_HELPER, applied_versions, apply_migrations, discover_migrations, \
    upgrade_allowance
from learnloop.db.table_roles import TableRole, role_for_table
from tests.helpers import MIGRATION_HEAD_FIXTURE, migrations_from
from tests.ad23_migration_helpers import AD23_ADDED_OBJECTS, NEW_TABLES

HEAD = MIGRATION_HEAD_FIXTURE / "state.sqlite"
#: The AD1 receipts 214 stamps with the protection epoch (the AD23 redesign, round 2).
EPOCH_STAMPED = {"item_serve_inputs", "ad_reading_opportunities"}
ROLES = {
    "ad_selections": TableRole.RAW_LEDGER, "ad_dose_offers": TableRole.RAW_LEDGER,
    "ad_commission_results": TableRole.RECEIPT, "ad_relatedness_runs": TableRole.RECEIPT,
    "ad_coupling_versions": TableRole.RECEIPT, "ad_state": TableRole.DERIVED, "ad_attempt_trace": TableRole.DERIVED,
    "item_forecast_scores": TableRole.DERIVED,
}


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


def _rows(database: Path) -> dict[str, list[tuple]]:
    with closing(sqlite3.connect(database)) as connection:
        tables = [row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        return {table: sorted(connection.execute(f"SELECT * FROM {table}").fetchall(), key=repr)
                for table in tables if table != "schema_migrations"}


def _upgrade(tmp_path: Path) -> Path:
    database = _database_at(tmp_path, 213)
    with closing(sqlite3.connect(database)) as connection:
        connection.execute(
            "INSERT INTO practice_attempts(id, practice_item_id, learning_object_id, practice_mode, attempt_type, "
            "created_at) VALUES ('att_old', 'pi', 'lo', 'short_answer', 'independent_attempt', '2026-10-01T00:00:00Z')")
        connection.commit()
    before = _schema(database)
    rows_before = _rows(database)
    # Through 214 only: main's 215-217 follow it (and the runner is set-based, so a vault at 218
    # without 214 gets it too: test_a_vault_at_218_without_214_gets_it).
    through = tmp_path / "through_214"
    through.mkdir()
    for migration in discover_migrations():
        if migration.version <= 214:
            (through / migration.path.name).write_text(migration.path.read_text(encoding="utf-8"), encoding="utf-8")
    with upgrade_allowance(UPGRADE_TEST_HELPER):
        applied = apply_migrations(database, migrations_dir=through)
    assert [migration.version for migration in applied] == [214]
    after = _schema(database)
    assert set(after) - set(before) == AD23_ADDED_OBJECTS
    # The AD23 redesign's round 2: AD1's two receipts AD reads back gain their protection epoch
    # (item_serve_inputs a column; ad_reading_opportunities rebuilt, its identity gaining the epoch).
    assert {name for name in before if before[name] != after.get(name)} - INPUT_CAPTURE_ALTERED_TABLES - EVIDENCE_ORDER_ALTERED_TABLES == EPOCH_STAMPED, \
        "214 alters only the AD1 receipts it stamps"
    for table in EPOCH_STAMPED | {"ad_selections", "ad_commission_results", "ad_dose_offers"}:
        assert "protection_epoch" in after[table], table
    rows_after = _rows(database)
    assert {table: rows for table, rows in rows_after.items() if table in rows_before} == rows_before
    assert all(not rows_after[table] for table in NEW_TABLES)
    return database


def _check(database: Path) -> None:
    with closing(connect(database)) as connection:
        connection.execute(
            "INSERT INTO ad_selections(id, decision_key, kind, view, mode, support_json, excluded_json, "
            "constants_json, seed, empty_support, state_hash, versions_json, algorithm_version, created_at) VALUES "
            "('s1', 'serve:b:1', 'serve', 'subject', 'band', '[]', '[]', '{}', 'seed', 0, 'h', '{}', 'mvp-0.30', 't')")
        with pytest.raises(sqlite3.IntegrityError):  # the vocabulary of modes
            connection.execute(
                "INSERT INTO ad_selections(id, decision_key, kind, view, mode, support_json, excluded_json, "
                "constants_json, seed, empty_support, state_hash, versions_json, algorithm_version, created_at) "
                "VALUES ('s2', 'k2', 'serve', 'subject', 'greedy', '[]', '[]', '{}', 's', 0, 'h', '{}', 'v', 't')")
        connection.execute(
            "INSERT INTO ad_commission_results(id, selection_id, practice_item_id, p_bar, status, state_hash, "
            "created_at) VALUES ('c1', 's1', 'pi', 0.7, 'in_band', 'h', 't')")
        with pytest.raises(sqlite3.IntegrityError):  # foreign key to its selection
            connection.execute(
                "INSERT INTO ad_commission_results(id, selection_id, practice_item_id, p_bar, status, state_hash, "
                "created_at) VALUES ('c2', 'missing', 'pi2', 0.7, 'in_band', 'h', 't')")
        connection.execute(
            "INSERT INTO ad_dose_offers(id, row_kind, draw_key, chosen_variant, created_at) VALUES "
            "('d1', 'draw', 'visit:section', 'none', 't')")
        connection.execute("INSERT INTO ad_dose_offers(id, row_kind, draw_id, created_at) VALUES "
                           "('d2', 'dismissed', 'd1', 't')")
        for bad in ("INSERT INTO ad_dose_offers(id, row_kind, created_at) VALUES ('d3', 'draw', 't')",
                    "INSERT INTO ad_dose_offers(id, row_kind, draw_key, created_at) VALUES ('d4', 'taken', 'x', 't')",
                    "INSERT INTO ad_dose_offers(id, row_kind, draw_key, chosen_variant, created_at) VALUES "
                    "('d5', 'draw', 'k5', 'extra_dwell', 't')"):
            with pytest.raises(sqlite3.IntegrityError):
                connection.execute(bad)
        connection.execute(
            "INSERT INTO ad_relatedness_runs(id, run_key, subject_id, input_hash, units_json, judgment_ids_json, "
            "status, prompt_version, created_at) VALUES ('r1', 'subj:h', 'subj', 'h', '[]', '[]', 'ok', 'v', 't')")
        connection.execute(
            "INSERT INTO ad_coupling_versions(id, subject_id, version, coupling_version, run_ids_json, adopted_by, "
            "adopted_at) VALUES ('v1', 'subj', 1, 'subj:v1', '[\"r1\"]', 'owner_backfill', 't')")
        for statement in ("UPDATE ad_selections SET mode = 'calibrate'", "DELETE FROM ad_selections",
                          "UPDATE ad_commission_results SET p_bar = 0.1", "DELETE FROM ad_commission_results",
                          "UPDATE ad_dose_offers SET chosen_variant = 'extra_question'", "DELETE FROM ad_dose_offers",
                          "UPDATE ad_relatedness_runs SET status = 'failed'", "DELETE FROM ad_relatedness_runs",
                          "UPDATE ad_coupling_versions SET version = 2", "DELETE FROM ad_coupling_versions"):
            with pytest.raises(sqlite3.IntegrityError, match="append-only"):
                connection.execute(statement)
        # The DERIVED tables are cleared and rebuilt.
        connection.execute("INSERT INTO ad_state(view, part, payload_json, state_hash, versions_json) VALUES "
                           "('subject', 'summary', '{}', 'h', '{}')")
        connection.execute("DELETE FROM ad_state")
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        connection.rollback()


def test_214_adds_the_ad23_tables_and_nothing_else(tmp_path: Path) -> None:
    _check(_upgrade(tmp_path))


@pytest.mark.durability
def test_214_on_the_durability_lane(tmp_path: Path) -> None:
    _check(_upgrade(tmp_path))


def test_the_tables_are_classified() -> None:
    for table, role in ROLES.items():
        assert role_for_table(table) is role, table


def test_head_fixture_at_head_with_214_in_rollback_mode() -> None:
    assert {213, 214, 215, 216, 217, 218, 219, 220} <= applied_versions(HEAD)
    header = HEAD.read_bytes()[:20]
    assert (header[18], header[19]) == (1, 1)  # rollback journal, no WAL companion
    for suffix in ("-wal", "-shm"):
        assert not HEAD.with_name(HEAD.name + suffix).exists()
    with closing(sqlite3.connect(HEAD)) as connection:
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert NEW_TABLES <= tables


def test_a_vault_at_218_without_214_gets_it(tmp_path) -> None:
    """The compose rounds: main's vaults reach 215-218 (T1's 218 last) before AD's 214; the set-based
    runner applies 214 after them, adding exactly AD's objects and altering only what it alters on 213."""

    database = tmp_path / "state.sqlite"
    through = tmp_path / "without_214"
    through.mkdir()
    # Teacher TE3a's 249 rebuilds 214's epoch-keyed reading receipt (its kind CHECK), so it needs 214 first: such a
    # vault reached 248 at most without 214, and the runner applies 214 and then 249, in order.
    for migration in discover_migrations():
        if migration.version != 214 and migration.version < 249:
            (through / migration.path.name).write_text(migration.path.read_text(encoding="utf-8"), encoding="utf-8")
    apply_migrations(database, migrations_dir=through)
    # Since curriculum C0a's 222 the head is 222: such a vault holds 215-222 without 214.
    assert 214 not in applied_versions(database) and max(applied_versions(database)) == 248
    before = _schema(database)
    with upgrade_allowance(UPGRADE_TEST_HELPER):
        applied = apply_migrations(database)
    assert [migration.version for migration in applied] == [214, *migrations_from(249)]
    after = _schema(database)
    # Instruct hand-off IH3's 251 (its own table) follows on the way to head.
    from tests.ih3_migration_helpers import IH3_ADDED_OBJECTS
    from tests.decision_records_migration_helpers import B1_ADDED_OBJECTS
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

    assert set(after) - set(before) - IH3_ADDED_OBJECTS - B1_ADDED_OBJECTS - SEEN_SPANS_ADDED_OBJECTS - TOPIC_WORK_ADDED_OBJECTS - JOB_PROGRESS_ADDED_OBJECTS - APPLICATION_ORDER_ADDED_OBJECTS - LIFECYCLE_INPUTS_ADDED_OBJECTS - RD0_ADDED_OBJECTS - RD0_GUARDS_ADDED_OBJECTS - MASTERY_SEED_ADDED_OBJECTS - RD4_ADDED_OBJECTS - RD8A_ADDED_OBJECTS - RD10_ADDED_OBJECTS - RD7A_ADDED_OBJECTS - GRADE_CURVE_OBJECTS - WRITER_FENCE_OBJECTS - WB3_ADDED_OBJECTS - TE6_ADDED_OBJECTS - INPUT_CAPTURE_ADDED_OBJECTS - REVEAL_VERDICTS_ADDED_OBJECTS - PARTIAL_RECEIPTS_ADDED_OBJECTS - LESSON_INPUTS_ADDED_OBJECTS - DEBTS_AND_OUTCOMES_ADDED_OBJECTS - EVIDENCE_ORDER_ADDED_OBJECTS == AD23_ADDED_OBJECTS
    # Phone V3's 250 (help_assists' surface CHECK) runs after them too.
    from tests.mobile_v3_migration_helpers import V3_ALTERED_TABLES
    # RE0's 252 (practice_attempts.active_seconds) and refactor B1's 253 (model_call_receipts.trace_id) last.
    from tests.re0_capture_helpers import RE0_ALTERED_TABLES
    from tests.decision_records_migration_helpers import B1_ALTERED_TABLES
    from tests.apply_intents_conflicted_migration_helpers import K35_ALTERED_TABLES
    from tests.reader_section_completion_migration_helpers import SECTION_END_ALTERED_TABLES
    from tests.probe_router_stop_migration_helpers import ROUTER_STOP_ALTERED_TABLES
    # Refactor J2's 260 drops five dead tables, then the Reader workbench's 266 rebuilds three gap tables.
    from tests.drop_dead_table_remainder_migration_helpers import J3_DROPPED_OBJECTS
    from tests.drop_dead_tables_migration_helpers import J2_DROPPED_OBJECTS
    from tests.reader_rd4_migration_helpers import RD4_ALTERED_TABLES
    from tests.teacher_te6_migration_helpers import TE6_REBUILT

    TE6_ALTERED_TABLES = frozenset(TE6_REBUILT)

    assert {name for name in before if before[name] != after.get(name)} - (J2_DROPPED_OBJECTS | J3_DROPPED_OBJECTS) - INPUT_CAPTURE_ALTERED_TABLES - EVIDENCE_ORDER_ALTERED_TABLES == EPOCH_STAMPED | V3_ALTERED_TABLES | RE0_ALTERED_TABLES | (B1_ALTERED_TABLES | (K35_ALTERED_TABLES | SECTION_END_ALTERED_TABLES | ROUTER_STOP_ALTERED_TABLES | WB3_PRE_RD0_ALTERED_TABLES)) | RD4_ALTERED_TABLES | TE6_ALTERED_TABLES
