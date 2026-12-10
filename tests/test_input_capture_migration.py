"""The capture migration adds only its declared schema and never backfills input."""

from learnloop.db.connection import connect
from learnloop.db.migrate import apply_migrations, discover_migrations
from learnloop.db.stores.write_provenance import Inputs, WriteRecord, record_text_write
from tests.input_capture_migration_helpers import INPUT_CAPTURE_ADDED_OBJECTS, INPUT_CAPTURE_ALTERED_TABLES
from tests.lesson_partial_receipts_migration_helpers import PARTIAL_RECEIPTS_ADDED_OBJECTS, PARTIAL_RECEIPTS_FENCE
from tests.boundary_debts_migration_helpers import DEBTS_AND_OUTCOMES_ADDED_OBJECTS
from tests.evidence_order_migration_helpers import EVIDENCE_ORDER_ADDED_OBJECTS, EVIDENCE_ORDER_ALTERED_TABLES
from tests.lesson_inputs_migration_helpers import LESSON_INPUTS_ADDED_OBJECTS
from tests.reveal_verdicts_migration_helpers import REVEAL_VERDICTS_ADDED_OBJECTS, REVEAL_VERDICTS_FENCE_TRIGGERS


def test_migration_preserves_raw_evidence_without_backfill(tmp_path, migration_upgrade_allowed):
    migrations = discover_migrations()
    capture = next(migration for migration in migrations if migration.name == "diagnosis_input_captures")
    predecessor = tmp_path / "predecessor"
    predecessor.mkdir()
    for migration in migrations:
        if migration.version < capture.version:
            (predecessor / migration.path.name).write_text(migration.path.read_text(encoding="utf-8"), encoding="utf-8")
    database = tmp_path / "state.sqlite"
    apply_migrations(database, migrations_dir=predecessor)
    with connect(database) as connection:
        record_text_write(connection, kind="diagnosis", record_id="old", text="original summary", writer="legacy",
                          record=WriteRecord(Inputs.of(answers={"answer": "original-contract"})))
        connection.commit()
        columns = [row[1] for row in connection.execute("PRAGMA table_info(text_write_provenance)")]
        evidence = [tuple(row) for row in connection.execute("SELECT * FROM text_write_provenance")]
        before = dict(connection.execute("SELECT name, sql FROM sqlite_master"))
    apply_migrations(database)
    with connect(database) as connection:
        after = dict(connection.execute("SELECT name, sql FROM sqlite_master"))
        assert [tuple(row) for row in connection.execute(f"SELECT {', '.join(columns)} FROM text_write_provenance")] == evidence
        assert connection.execute("SELECT count(*) FROM diagnosis_input_captures").fetchone()[0] == 0
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    # Migrations later than this one are applied too: theirs are their own tests' to check.
    later = REVEAL_VERDICTS_ADDED_OBJECTS | REVEAL_VERDICTS_FENCE_TRIGGERS | PARTIAL_RECEIPTS_ADDED_OBJECTS \
        | PARTIAL_RECEIPTS_FENCE | LESSON_INPUTS_ADDED_OBJECTS | DEBTS_AND_OUTCOMES_ADDED_OBJECTS | EVIDENCE_ORDER_ADDED_OBJECTS
    assert set(after) - set(before) - later == INPUT_CAPTURE_ADDED_OBJECTS
    assert {name for name in before if before[name] != after[name]} - EVIDENCE_ORDER_ALTERED_TABLES == INPUT_CAPTURE_ALTERED_TABLES
