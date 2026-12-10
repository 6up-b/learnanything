"""Migration 282 (teacher v2 TE8a): ``lesson_partial_receipts`` (one row per boundary and turn) and
``lesson_delayed_screens`` (one row per screen at serve and turn) are added alone, both append-only."""

from __future__ import annotations

import sqlite3
from contextlib import closing

import pytest

from learnloop.db.connection import connect
from learnloop.db.migrate import apply_migrations, discover_migrations
from learnloop.db.stores import lessons as store
from learnloop.db.table_roles import TABLE_ROLES, TableRole
from tests.boundary_debts_migration_helpers import DEBTS_AND_OUTCOMES_ADDED_OBJECTS
from tests.evidence_order_migration_helpers import EVIDENCE_ORDER_ADDED_OBJECTS, EVIDENCE_ORDER_ALTERED_TABLES
from tests.lesson_inputs_migration_helpers import LESSON_INPUTS_ADDED_OBJECTS
from tests.lesson_partial_receipts_migration_helpers import (
    PARTIAL_RECEIPTS_ADDED_OBJECTS,
    PARTIAL_RECEIPTS_FENCE,
    SCREENS,
    TABLE,
)


def _predecessor(tmp_path):
    migrations = discover_migrations()
    own = next(migration for migration in migrations if migration.name == "lesson_partial_receipts")
    directory = tmp_path / "predecessor"
    directory.mkdir()
    for migration in migrations:
        if migration.version < own.version:
            (directory / migration.path.name).write_text(migration.path.read_text(encoding="utf-8"), encoding="utf-8")
    database = tmp_path / "state.sqlite"
    apply_migrations(database, migrations_dir=directory)
    return database


def test_the_migration_adds_only_its_table_and_its_guards(tmp_path, migration_upgrade_allowed):
    database = _predecessor(tmp_path)
    with connect(database) as connection:
        before = dict(connection.execute("SELECT name, sql FROM sqlite_master"))
    apply_migrations(database)
    with connect(database) as connection:
        after = dict(connection.execute("SELECT name, sql FROM sqlite_master"))
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    # Migration 283 (lesson steps LS3) follows on the way to the head.
    assert set(after) - set(before) - LESSON_INPUTS_ADDED_OBJECTS - DEBTS_AND_OUTCOMES_ADDED_OBJECTS - EVIDENCE_ORDER_ADDED_OBJECTS == PARTIAL_RECEIPTS_ADDED_OBJECTS | PARTIAL_RECEIPTS_FENCE
    assert {name for name in before if before[name] != after[name]} - EVIDENCE_ORDER_ALTERED_TABLES == set()
    assert dict(TABLE_ROLES)[TABLE] is TableRole.RECEIPT and dict(TABLE_ROLES)[SCREENS] is TableRole.RECEIPT


def test_a_partial_receipt_is_append_only_and_one_per_turn(tmp_path, migration_upgrade_allowed):
    database = tmp_path / "state.sqlite"
    apply_migrations(database)
    with closing(sqlite3.connect(database)) as connection:
        connection.execute(
            "INSERT INTO lessons(id, driver, origin, entry, goal_text, goal_json, learning_object_ids_json, "
            "doctrine_version, brief_version, algorithm_version, opened_at) VALUES ('les_a', 'desktop', "
            "'learner_pick', 'learning_object', 'x', '{}', '[]', 'd', 'b', 'mvp-0.87', '2026-12-01T09:00:00Z')")
        row = {"lesson_id": "les_a", "seq": 4, "version": "v", "session_ended_at": "2026-12-01T10:00:00Z",
               "receipt": {"nodes": []}, "algorithm_version": "mvp-0.87", "created_at": "2026-12-02T08:00:00Z"}
        assert store.insert_partial_receipt(connection, **row) is True
        assert store.insert_partial_receipt(connection, **row) is False  # a second boundary at the same turn
        for statement in (f"UPDATE {TABLE} SET seq = 5", f"DELETE FROM {TABLE}"):
            with pytest.raises(sqlite3.IntegrityError, match="append-only"):
                connection.execute(statement)
        assert [(r["seq"], r["receipt"]) for r in store.partial_receipts(connection, "les_a")] == [(4, {"nodes": []})]


def test_a_screen_at_serve_is_append_only_one_per_turn_and_the_latest_pass_is_read(tmp_path, migration_upgrade_allowed):
    database = tmp_path / "state.sqlite"
    apply_migrations(database)
    with closing(sqlite3.connect(database)) as connection:
        connection.execute(
            "INSERT INTO lessons(id, driver, origin, entry, goal_text, goal_json, learning_object_ids_json, "
            "doctrine_version, brief_version, algorithm_version, opened_at) VALUES ('les_a', 'desktop', "
            "'learner_pick', 'learning_object', 'x', '{}', '[]', 'd', 'b', 'mvp-0.87', '2026-12-01T09:00:00Z')")
        assert store.latest_passing_screen(connection, "les_a", "n1") is None
        common = {"lesson_id": "les_a", "node_id": "n1", "item_id": "pi_x", "screen": {"verdict": "passed"},
                  "algorithm_version": "mvp-0.87", "created_at": "2026-12-02T08:00:00Z"}
        assert store.insert_delayed_screen(connection, turn=4, verdict=store.SCREEN_PASSED, **common) is True
        assert store.insert_delayed_screen(connection, turn=4, verdict=store.SCREEN_PASSED, **common) is False
        assert store.insert_delayed_screen(connection, turn=9, verdict=store.SCREEN_PASSED, **common) is True
        assert store.latest_passing_screen(connection, "les_a", "n1") == 9
        for statement in (f"UPDATE {SCREENS} SET turn_seq = 5", f"DELETE FROM {SCREENS}"):
            with pytest.raises(sqlite3.IntegrityError, match="append-only"):
                connection.execute(statement)
