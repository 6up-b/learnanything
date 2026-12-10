"""Migration 285: the evidence order's column on the four exposure ledgers and the three submission-record tables are
added alone; the integrity rules (append-only, every unique identity guarded, help membership closed at capture, an
application agreeing with its record, paired anchors, the admission's foreign key) hold in the schema itself; the
migration-head fixture holds the new tables empty and its existing rows unchanged."""

from __future__ import annotations

import sqlite3
from contextlib import closing

import pytest

from learnloop.adaptive_difficulty import column_classes, protected_tables
from learnloop.db import writer_fence
from learnloop.db.connection import connect
from learnloop.db.migrate import apply_migrations, discover_migrations
from learnloop.db.table_roles import CAPTURE_EXCLUDED_TABLES, TABLE_ROLES, TableRole
from tests.evidence_order_migration_helpers import (
    APPLICATIONS,
    EVIDENCE_ORDER_ADDED_OBJECTS,
    EVIDENCE_ORDER_ALTERED_TABLES,
    HELP,
    ORDERED_TABLES,
    RECORDS,
)
from tests.helpers import MIGRATION_HEAD_FIXTURE


def _predecessor(tmp_path):
    migrations = discover_migrations()
    own = next(migration for migration in migrations if migration.name == "evidence_order_and_submissions")
    directory = tmp_path / "predecessor"
    directory.mkdir()
    for migration in migrations:
        if migration.version < own.version:
            (directory / migration.path.name).write_text(migration.path.read_text(encoding="utf-8"), encoding="utf-8")
    database = tmp_path / "state.sqlite"
    apply_migrations(database, migrations_dir=directory)
    return database


def _columns(connection, table):
    return [row[1] for row in connection.execute(f"PRAGMA table_info({table})")]


def test_the_migration_adds_its_objects_and_one_column_to_five_tables(tmp_path, migration_upgrade_allowed):
    database = _predecessor(tmp_path)
    with connect(database) as connection:
        before = dict(connection.execute("SELECT name, sql FROM sqlite_master"))
        columns_before = {table: _columns(connection, table) for table in EVIDENCE_ORDER_ALTERED_TABLES}
    apply_migrations(database)
    with connect(database) as connection:
        after = dict(connection.execute("SELECT name, sql FROM sqlite_master"))
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        for table in ORDERED_TABLES:
            assert _columns(connection, table) == [*columns_before[table], "evidence_seq"]
        assert _columns(connection, "cold_submission_admissions") == [
            *columns_before["cold_submission_admissions"], "evidence_submission_id"]
    assert set(after) - set(before) == EVIDENCE_ORDER_ADDED_OBJECTS
    assert {name for name in before if before[name] != after[name]} == EVIDENCE_ORDER_ALTERED_TABLES
    roles = dict(TABLE_ROLES)
    for table in (RECORDS, HELP, APPLICATIONS):
        assert roles[table] is TableRole.RAW_LEDGER and table not in CAPTURE_EXCLUDED_TABLES


def test_both_adaptive_difficulty_registries_and_the_fence_registry_know_the_new_column_and_tables():
    for table in ORDERED_TABLES:
        assert column_classes.CLASSES[table]["evidence_seq"] == column_classes.METADATA
    for table in ("reveal_events", "reveal_judgment_inputs", "source_exposure_events"):
        assert protected_tables.COLUMNS[table]["evidence_seq"] == protected_tables.VALUE
    assert dict(protected_tables.ROLES)["lesson_checks"] == protected_tables.DENIED
    assert {(RECORDS, "INSERT"), (APPLICATIONS, "INSERT")} <= set(writer_fence.GUARDED)
    assert (HELP, "INSERT") not in set(writer_fence.GUARDED)


def test_the_head_fixture_holds_the_new_tables_empty_and_no_place_or_record_on_old_rows():
    database = MIGRATION_HEAD_FIXTURE / "state.sqlite"
    with closing(sqlite3.connect(f"file:{database}?mode=ro", uri=True)) as connection:
        for table in (RECORDS, HELP, APPLICATIONS):
            assert connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0
        for table in ORDERED_TABLES:
            assert connection.execute(f"SELECT COUNT(*) FROM {table} WHERE evidence_seq IS NOT NULL").fetchone()[0] == 0
        assert connection.execute("SELECT COUNT(*) FROM cold_submission_admissions "
                                  "WHERE evidence_submission_id IS NOT NULL").fetchone()[0] == 0
        assert connection.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0] == max(
            migration.version for migration in discover_migrations())


def _record(connection, record_id, *, key="k1", revision="r1", item="item_a", owner="attempt", interpretation="legacy",
            help_rows=0, time_anchor=(None, None), cutoff=0):
    connection.execute(
        f"INSERT INTO {RECORDS} (id, source, submission_key, keyed, practice_item_id, learning_object_id, session_id, "
        "owner_kind, payload_version, payload_json, binding_json, revision_hash, help_json, help_row_count, "
        "measurement_key, measurement_json, capture_version, interpretation, algorithm_version, exposure_cutoff, "
        "verdict_watermark, frontier_cutoff, legacy_position_anchor, time_anchor_attempt_id, time_anchor_at, "
        "last_attempt_id, last_attempt_at, anchors_json, finalized_at) VALUES (?, 'practice_door', ?, 1, ?, NULL, "
        "NULL, ?, 'practice_door/1', '{}', '{}', ?, '{}', ?, NULL, '{}', 'submission-capture/1', ?, 'mvp-test', ?, 0, "
        "NULL, NULL, ?, ?, NULL, NULL, '{}', '2026-12-10T10:00:00Z')",
        (record_id, key, item, owner, revision, help_rows, interpretation, cutoff, *time_anchor))


@pytest.fixture
def head(tmp_path, migration_upgrade_allowed):
    database = tmp_path / "state.sqlite"
    apply_migrations(database)
    with closing(sqlite3.connect(database)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        yield connection


def test_a_record_is_append_only_and_every_unique_identity_is_guarded(head):
    _record(head, "es_1")
    for statement in (f"UPDATE {RECORDS} SET submission_key = 'k2'", f"DELETE FROM {RECORDS}"):
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            head.execute(statement)
    with pytest.raises(sqlite3.IntegrityError, match="immutable"):  # the natural key, under another id
        _record(head, "es_2")
    with pytest.raises(sqlite3.IntegrityError, match="immutable"):  # REPLACE never bypasses the guard
        head.execute(f"INSERT OR REPLACE INTO {RECORDS} SELECT * FROM {RECORDS}")
    _record(head, "es_3", revision="r2")  # another revision of the same key is another row
    assert head.execute(f"SELECT COUNT(*) FROM {RECORDS}").fetchone()[0] == 2


def test_anchors_are_paired_and_places_are_never_negative(head):
    with pytest.raises(sqlite3.IntegrityError):
        _record(head, "es_1", time_anchor=("att_1", None))
    with pytest.raises(sqlite3.IntegrityError):
        _record(head, "es_1", cutoff=-1)
    _record(head, "es_1", time_anchor=("att_1", "2026-12-10T09:00:00Z"))


def test_help_membership_is_closed_at_capture(head):
    _record(head, "es_1", help_rows=1)
    columns = f"INSERT INTO {HELP} (submission_id, ordinal, help_kind, help_id, counted_as) VALUES "
    head.execute(columns + "('es_1', 0, 'help_assist', 'ha_1', 'hint')")
    with pytest.raises(sqlite3.IntegrityError, match="closed"):  # never an ordinal past the declared rows
        head.execute(columns + "('es_1', 1, 'help_assist', 'ha_2', 'hint')")
    with pytest.raises(sqlite3.IntegrityError, match="immutable"):  # never a second row at a taken ordinal
        head.execute(columns + "('es_1', 0, 'help_assist', 'ha_2', 'hint')")
    with pytest.raises(sqlite3.IntegrityError, match="closed"):  # never without its record
        head.execute(columns + "('es_missing', 0, 'help_assist', 'ha_3', 'hint')")
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        head.execute(f"DELETE FROM {HELP}")


def test_replace_never_swaps_a_help_row_on_either_of_its_identities(head):
    _record(head, "es_help", help_rows=1)
    head.execute(f"INSERT INTO {HELP} VALUES ('es_help', 0, 'help_assist', 'original', 'hint')")
    for statement in (  # a taken ordinal under another help id, and the same help at another ordinal
            f"INSERT OR REPLACE INTO {HELP} VALUES ('es_help', 0, 'help_assist', 'replacement', 'primed');",
            f"INSERT OR REPLACE INTO {HELP} VALUES ('es_help', 0, 'help_assist', 'original', 'primed');"):
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            head.execute(statement)
    assert head.execute(f"SELECT ordinal, help_id, counted_as FROM {HELP}").fetchall() == [(0, "original", "hint")]


def test_replace_never_takes_a_place_another_row_holds(head):
    columns = "(id, extraction_id, span_id, context, section_path_json, created_at, evidence_seq)"
    head.execute(f"INSERT INTO source_exposure_events {columns} "
                 "VALUES ('se_1', 'ext', 's1', 'reader', '[]', '2026-12-10T09:00:00Z', 1)")
    with pytest.raises(sqlite3.IntegrityError, match="given once"):
        head.execute(f"INSERT OR REPLACE INTO source_exposure_events {columns} "
                     "VALUES ('se_2', 'ext', 's2', 'reader', '[]', '2026-12-10T09:00:00Z', 1)")
    assert head.execute("SELECT id FROM source_exposure_events").fetchall() == [("se_1",)]
    for table in ORDERED_TABLES:
        sql = head.execute("SELECT sql FROM sqlite_master WHERE name = ?", (f"{table}_place_given_once",)).fetchone()
        assert sql is not None and "NEW.evidence_seq" in sql[0], table


def test_an_application_must_agree_with_its_record_and_is_append_only(head):
    _record(head, "es_1", interpretation="historical")
    application = (f"INSERT INTO {APPLICATIONS} (owner_kind, owner_id, submission_id, practice_item_id, interpretation, "
                   "applied_position, applied_at) VALUES (?, 'att_1', 'es_1', ?, ?, 0, '2026-12-10T10:00:00Z')")
    for owner, item, interpretation in (("attempt", "item_a", "legacy"), ("attempt", "item_b", "historical"),
                                        ("causal_report", "item_a", "historical")):
        with pytest.raises(sqlite3.IntegrityError, match="agree"):
            head.execute(application, (owner, item, interpretation))
    head.execute(application, ("attempt", "item_a", "historical"))
    with pytest.raises(sqlite3.IntegrityError, match="immutable"):
        head.execute(application, ("attempt", "item_a", "historical"))
    for statement in (f"UPDATE {APPLICATIONS} SET applied_position = 3", f"DELETE FROM {APPLICATIONS}"):
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            head.execute(statement)


def test_the_admission_names_only_an_existing_record(head):
    insert = ("INSERT INTO cold_submission_admissions (id, submission_id, payload_hash, practice_item_id, "
              "measurement_key, door, decision, refusal_reason, refusal_reveal_ids_json, seen_reveal_ids_json, "
              "seen_check_ids_json, door_primed, door_auto_primed, door_exposed, reveal_watermark, admitted_at, "
              "evidence_submission_id) VALUES (?, ?, 'h', 'item_a', 'followup_task:t1', 'desktop_practice', 'admitted', "
              "NULL, '[]', '[]', '[]', 0, 0, 0, NULL, '2026-12-10T10:00:00Z', ?)")
    head.execute(insert, ("adm_1", "sub_1", None))
    with pytest.raises(sqlite3.IntegrityError):
        head.execute(insert, ("adm_2", "sub_2", "es_missing"))
    _record(head, "es_1")
    head.execute(insert, ("adm_3", "sub_3", "es_1"))
