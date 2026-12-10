"""Migration 283 (lesson steps LS3, spec_lesson_steps_background_v1 §5.1): ``lesson_inputs``, the lesson outbox, is
added alone, as WORKFLOW state kept out of the captured tables; the migration-head fixture holds it empty."""

from __future__ import annotations

import sqlite3
from contextlib import closing

import pytest

from learnloop.db.connection import connect
from learnloop.db.migrate import apply_migrations, discover_migrations
from learnloop.db.stores import lesson_inputs as store
from learnloop.db.table_roles import CAPTURE_EXCLUDED_TABLES, TABLE_ROLES, TableRole
from tests.helpers import MIGRATION_HEAD_FIXTURE
from tests.boundary_debts_migration_helpers import DEBTS_AND_OUTCOMES_ADDED_OBJECTS
from tests.evidence_order_migration_helpers import EVIDENCE_ORDER_ADDED_OBJECTS, EVIDENCE_ORDER_ALTERED_TABLES
from tests.lesson_inputs_migration_helpers import LESSON_INPUTS_ADDED_OBJECTS, TABLE


def _predecessor(tmp_path):
    migrations = discover_migrations()
    own = next(migration for migration in migrations if migration.name == "lesson_inputs")
    directory = tmp_path / "predecessor"
    directory.mkdir()
    for migration in migrations:
        if migration.version < own.version:
            (directory / migration.path.name).write_text(migration.path.read_text(encoding="utf-8"), encoding="utf-8")
    database = tmp_path / "state.sqlite"
    apply_migrations(database, migrations_dir=directory)
    return database


def test_the_migration_adds_only_the_outbox(tmp_path, migration_upgrade_allowed):
    database = _predecessor(tmp_path)
    with connect(database) as connection:
        before = dict(connection.execute("SELECT name, sql FROM sqlite_master"))
    apply_migrations(database)
    with connect(database) as connection:
        after = dict(connection.execute("SELECT name, sql FROM sqlite_master"))
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    assert set(after) - set(before) - DEBTS_AND_OUTCOMES_ADDED_OBJECTS - EVIDENCE_ORDER_ADDED_OBJECTS == LESSON_INPUTS_ADDED_OBJECTS
    assert {name for name in before if before[name] != after[name]} - EVIDENCE_ORDER_ALTERED_TABLES == set()
    assert dict(TABLE_ROLES)[TABLE] is TableRole.WORKFLOW
    assert TABLE in CAPTURE_EXCLUDED_TABLES


def test_the_head_fixture_holds_the_outbox_empty():
    database = MIGRATION_HEAD_FIXTURE / "state.sqlite"
    with closing(sqlite3.connect(f"file:{database}?mode=ro", uri=True)) as connection:
        assert connection.execute(f"SELECT COUNT(*) FROM {TABLE}").fetchone()[0] == 0
        assert connection.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0] == max(
            migration.version for migration in discover_migrations())


def test_a_row_is_pending_until_one_terminal_state_and_returned_rows_keep_their_words(tmp_path,
                                                                                    migration_upgrade_allowed):
    database = tmp_path / "state.sqlite"
    apply_migrations(database)
    with closing(sqlite3.connect(database)) as connection:
        row = {"lesson_id": "les_a", "action": "reply", "ref": {}, "based_on_seq": 3, "replaces": None,
               "payload": {"text": "words"}, "input_hash": "h", "admitted_by": "run_a",
               "created_at": "2026-12-08T09:00:00Z"}
        store.insert(connection, request_id="req_a", **row)
        store.insert(connection, request_id="req_b", **row)
        with pytest.raises(sqlite3.IntegrityError):
            store.insert(connection, request_id="req_a", **row)  # one row per request id
        with pytest.raises(sqlite3.IntegrityError):  # a terminal state carries its instant
            connection.execute("UPDATE lesson_inputs SET state = 'journaled' WHERE request_id = 'req_a'")
        assert store.resolve(connection, "req_a", state="journaled", result_turn_id="lt_1", disposition=None,
                             resolved_at="2026-12-08T09:01:00Z")
        assert not store.resolve(connection, "req_a", state="returned", result_turn_id=None, disposition="x",
                                 resolved_at="2026-12-08T09:02:00Z"), "a terminal state is written once"
        assert store.get(connection, "req_a")["payload"] is None  # the journal holds the words
        assert store.resolve(connection, "req_b", state="returned", result_turn_id=None, disposition="stale_revision",
                             resolved_at="2026-12-08T09:01:00Z")
        assert store.get(connection, "req_b")["payload"] == {"text": "words"}
        assert [r["request_id"] for r in store.unresolved(connection)] == ["req_b"]
        assert store.release_payload(connection, "req_b") and not store.release_payload(connection, "req_b")
        assert store.unresolved(connection) == []
        with pytest.raises(sqlite3.IntegrityError):  # returned needs its disposition
            connection.execute("INSERT INTO lesson_inputs(request_id, lesson_id, action, ref_json, input_hash, state, "
                               "admitted_by, created_at, resolved_at) VALUES ('req_c', 'les_a', 'reply', '{}', 'h', "
                               "'returned', 'run_a', 'x', 'y')")
