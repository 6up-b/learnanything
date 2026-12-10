"""Migration 281 adds only the append-only reveal verdicts table and its guards, and writes no row."""

import sqlite3

import pytest

from learnloop.db.connection import connect
from learnloop.db.migrate import apply_migrations, discover_migrations
from tests.lesson_partial_receipts_migration_helpers import PARTIAL_RECEIPTS_ADDED_OBJECTS, PARTIAL_RECEIPTS_FENCE
from tests.boundary_debts_migration_helpers import DEBTS_AND_OUTCOMES_ADDED_OBJECTS
from tests.evidence_order_migration_helpers import EVIDENCE_ORDER_ADDED_OBJECTS, EVIDENCE_ORDER_ALTERED_TABLES
from tests.lesson_inputs_migration_helpers import LESSON_INPUTS_ADDED_OBJECTS
from tests.reveal_verdicts_migration_helpers import REVEAL_VERDICTS_ADDED_OBJECTS, REVEAL_VERDICTS_FENCE_TRIGGERS


def test_migration_adds_only_the_verdicts_and_writes_nothing(tmp_path, migration_upgrade_allowed):
    migrations = discover_migrations()
    verdicts = next(migration for migration in migrations if migration.name == "reveal_verdicts")
    predecessor = tmp_path / "predecessor"
    predecessor.mkdir()
    for migration in migrations:
        if migration.version < verdicts.version:
            (predecessor / migration.path.name).write_text(migration.path.read_text(encoding="utf-8"), encoding="utf-8")
    database = tmp_path / "state.sqlite"
    apply_migrations(database, migrations_dir=predecessor)
    with connect(database) as connection:
        before = dict(connection.execute("SELECT name, sql FROM sqlite_master"))
    apply_migrations(database)
    with connect(database) as connection:
        after = dict(connection.execute("SELECT name, sql FROM sqlite_master"))
        assert connection.execute("SELECT count(*) FROM reveal_verdicts").fetchone()[0] == 0
    # Migrations later than this one are applied too: theirs are their own tests' to check.
    later = PARTIAL_RECEIPTS_ADDED_OBJECTS | PARTIAL_RECEIPTS_FENCE | LESSON_INPUTS_ADDED_OBJECTS | DEBTS_AND_OUTCOMES_ADDED_OBJECTS | EVIDENCE_ORDER_ADDED_OBJECTS
    assert set(after) - set(before) - later == REVEAL_VERDICTS_ADDED_OBJECTS | REVEAL_VERDICTS_FENCE_TRIGGERS
    assert {name for name in before if before[name] != after[name]} - EVIDENCE_ORDER_ALTERED_TABLES == set()


def _verdict(connection, **values):
    row = {"id": "rvd_1", "display_kind": "tutor_answer", "display_id": "q1", "practice_item_id": "pi",
           "shown_hash": "h", "input_hash": "i", "displayed_at": "2026-12-06T10:00:00Z", "status": "ok",
           "gave_away_answer": 0, "shows_any": 0, "criteria_json": "[]", "judgment_ids_json": "[]",
           "question_set_version": "reveal-judgment-v1", "known_at": "2026-12-06T10:00:30Z", "seq": 1, **values}
    connection.execute(f"INSERT INTO reveal_verdicts({', '.join(row)}) VALUES ({', '.join('?' for _ in row)})",
                       list(row.values()))


def test_a_verdict_is_written_once_and_never_changed(tmp_path, migration_upgrade_allowed):
    database = tmp_path / "state.sqlite"
    apply_migrations(database)
    with connect(database) as connection:
        _verdict(connection)
        for statement in ("UPDATE reveal_verdicts SET status = 'failed'", "DELETE FROM reveal_verdicts"):
            with pytest.raises(sqlite3.IntegrityError):
                connection.execute(statement)
        with pytest.raises(sqlite3.IntegrityError):
            _verdict(connection, id="rvd_2")  # the same display and item
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("INSERT OR REPLACE INTO reveal_verdicts SELECT * FROM reveal_verdicts")
        # No answer carries no verdict; an answer carries one.
        with pytest.raises(sqlite3.IntegrityError):
            _verdict(connection, id="rvd_3", display_id="q3", status="failed", gave_away_answer=1)
        with pytest.raises(sqlite3.IntegrityError):
            _verdict(connection, id="rvd_4", display_id="q4", gave_away_answer=None)
