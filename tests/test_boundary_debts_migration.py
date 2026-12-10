"""Migration 284: ``lesson_boundary_debts`` (WORKFLOW, kept out of the captured tables) and the two cold-submission
receipts (RECEIPT, append-only, exported) are added alone; the migration-head fixture holds them empty."""

from __future__ import annotations

import sqlite3
from contextlib import closing

import pytest

from learnloop.db.connection import connect
from learnloop.db.migrate import apply_migrations, discover_migrations
from learnloop.db.table_roles import CAPTURE_EXCLUDED_TABLES, TABLE_ROLES, TableRole
from tests.boundary_debts_migration_helpers import ADMISSIONS, DEBTS, DEBTS_AND_OUTCOMES_ADDED_OBJECTS, DISPOSITIONS
from tests.evidence_order_migration_helpers import EVIDENCE_ORDER_ADDED_OBJECTS, EVIDENCE_ORDER_ALTERED_TABLES
from tests.helpers import MIGRATION_HEAD_FIXTURE


def _predecessor(tmp_path):
    migrations = discover_migrations()
    own = next(migration for migration in migrations if migration.name == "lesson_boundary_debts_and_cold_outcomes")
    directory = tmp_path / "predecessor"
    directory.mkdir()
    for migration in migrations:
        if migration.version < own.version:
            (directory / migration.path.name).write_text(migration.path.read_text(encoding="utf-8"), encoding="utf-8")
    database = tmp_path / "state.sqlite"
    apply_migrations(database, migrations_dir=directory)
    return database


def test_the_migration_adds_only_its_three_tables(tmp_path, migration_upgrade_allowed):
    database = _predecessor(tmp_path)
    with connect(database) as connection:
        before = dict(connection.execute("SELECT name, sql FROM sqlite_master"))
    apply_migrations(database)
    with connect(database) as connection:
        after = dict(connection.execute("SELECT name, sql FROM sqlite_master"))
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    assert set(after) - set(before) - EVIDENCE_ORDER_ADDED_OBJECTS == DEBTS_AND_OUTCOMES_ADDED_OBJECTS
    assert {name for name in before if before[name] != after[name]} - EVIDENCE_ORDER_ALTERED_TABLES == set()
    roles = dict(TABLE_ROLES)
    assert roles[DEBTS] is TableRole.WORKFLOW and DEBTS in CAPTURE_EXCLUDED_TABLES
    assert roles[ADMISSIONS] is TableRole.RECEIPT and ADMISSIONS not in CAPTURE_EXCLUDED_TABLES
    assert roles[DISPOSITIONS] is TableRole.RECEIPT and DISPOSITIONS not in CAPTURE_EXCLUDED_TABLES


def test_the_head_fixture_holds_the_three_tables_empty():
    database = MIGRATION_HEAD_FIXTURE / "state.sqlite"
    with closing(sqlite3.connect(f"file:{database}?mode=ro", uri=True)) as connection:
        for table in (DEBTS, ADMISSIONS, DISPOSITIONS):
            assert connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0
        assert connection.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0] == max(
            migration.version for migration in discover_migrations())


def _admission(connection, admission_id, *, submission="sub_a", payload="h1", decision="admitted", reason=None,
               ignore=True):
    # OR IGNORE is how the writer keeps a resend from adding a row; it would also swallow a CHECK, so the CHECK cases
    # insert plainly.
    connection.execute(
        f"INSERT {'OR IGNORE ' if ignore else ''}INTO {ADMISSIONS} (id, submission_id, payload_hash, practice_item_id, "
        "measurement_key, door, decision, refusal_reason, refusal_reveal_ids_json, seen_reveal_ids_json, "
        "seen_check_ids_json, door_primed, door_auto_primed, door_exposed, reveal_watermark, admitted_at) "
        "VALUES (?, ?, ?, 'item_a', 'followup_task:t1', 'desktop_practice', ?, ?, '[]', '[]', '[]', 0, 0, 0, NULL, "
        "'2026-12-09T10:00:00Z')",
        (admission_id, submission, payload, decision, reason))


def test_the_receipts_are_append_only_and_keyed_by_submission_words_and_measurement(tmp_path,
                                                                                    migration_upgrade_allowed):
    database = tmp_path / "state.sqlite"
    apply_migrations(database)
    with closing(sqlite3.connect(database)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        _admission(connection, "adm_1")
        _admission(connection, "adm_2")  # the same submission and words: nothing more
        _admission(connection, "adm_3", payload="h2")  # changed words: a new admission
        assert [row[0] for row in connection.execute(f"SELECT id FROM {ADMISSIONS} ORDER BY id")] == ["adm_1", "adm_3"]
        with pytest.raises(sqlite3.IntegrityError):  # a refusal names its reason
            _admission(connection, "adm_4", payload="h3", decision="refused_before_grading", ignore=False)
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute(f"UPDATE {ADMISSIONS} SET door = 'x'")
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute(f"DELETE FROM {ADMISSIONS}")
        insert = (f"INSERT INTO {DISPOSITIONS} (id, admission_id, disposition, attempt_id, refusal_reason, "
                  "late_reveal_ids_json, late_check_ids_json, late_decisive, decided_at) VALUES (?, ?, ?, ?, ?, '[]', "
                  "'[]', 0, '2026-12-09T10:01:00Z')")
        connection.execute(insert, ("dis_1", "adm_1", "attempt_recorded", "att_1", None))
        with pytest.raises(sqlite3.IntegrityError):  # one disposition per admission
            connection.execute(insert, ("dis_2", "adm_1", "refused_at_application", None, "cold_check_primed"))
        with pytest.raises(sqlite3.IntegrityError):  # a recorded attempt names it
            connection.execute(insert, ("dis_3", "adm_3", "attempt_recorded", None, None))
        with pytest.raises(sqlite3.IntegrityError):  # an unknown admission
            connection.execute(insert, ("dis_4", "adm_9", "refused_at_application", None, "cold_check_primed"))
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute(f"UPDATE {DISPOSITIONS} SET late_decisive = 1")
        connection.execute(f"INSERT INTO {DEBTS} (id, boundary, origin, recorded_at) VALUES ('d1', 'open', 'desktop', "
                           "'2026-12-09T10:00:00Z')")
        with pytest.raises(sqlite3.IntegrityError):  # drained names its drainer
            connection.execute(f"UPDATE {DEBTS} SET drained_at = '2026-12-09T10:02:00Z' WHERE id = 'd1'")
        connection.execute(f"UPDATE {DEBTS} SET drained_at = '2026-12-09T10:02:00Z', drained_by = 'waiter' "
                           "WHERE id = 'd1'")
