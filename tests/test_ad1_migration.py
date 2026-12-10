"""Adaptive difficulty AD1's migration 213 (spec_adaptive_difficulty_v1 §11.2; docs/reviews/adaptive-difficulty-ad1.md).

The 212 -> 213 upgrade adds the two nullable ``practice_attempts`` columns
(``difficulty_rating``, ``first_hint_progress``, CHECKed vocabularies), the
nullable ``question_events.answered_at`` (Codex review F4) and
``question_events.answer_mode`` (CHECKed; fix round 4, V5),
``item_serve_inputs`` and ``ad_reading_opportunities`` (RECEIPT, append-only
by trigger) and ``item_forecast_payloads`` (WORKFLOW), and nothing else; no
``item_forecasts`` table (item forecasts are ``forecast_receipts`` rows of
kind ``item_unassisted_success``). Every row an earlier version wrote reads
null in the new columns. The head fixture is at 213 in rollback mode; the
durability lane runs the same upgrade under WAL; the FK check is clean.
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
from tests.figures_migration_helpers import RW5A_ADDED_OBJECTS
from tests.reader_rw3b_migration_helpers import RW3B_ADDED_OBJECTS
from tests.reader_rw7a_migration_helpers import RW7A_ADDED_OBJECTS
from tests.t1_batch_origin_migration_helpers import T1_ALTERED_TABLES
from tests.rw2d_receipts_migration_helpers import RW2D_ADDED_OBJECTS, RW2D_ALTERED_TABLES
from tests.retrieval_spaces_migration_helpers import P1_ADDED_OBJECTS
from tests.section_coverage_migration_helpers import C0A_ADDED_OBJECTS

from tests.ad23_migration_helpers import AD23_ADDED_OBJECTS
from tests.learner_claim_application_migration_helpers import CLAIM_POINT_ALTERED_TABLES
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
from tests.ad1_migration_helpers import AD1_ALTERED_TABLES
from tests.drop_dead_table_remainder_migration_helpers import J3_DROPPED_OBJECTS
from tests.drop_dead_tables_migration_helpers import J2_DROPPED_OBJECTS

HEAD = MIGRATION_HEAD_FIXTURE / "state.sqlite"
NEW_TABLES = {"item_serve_inputs", "ad_reading_opportunities", "item_forecast_payloads"}
NEW_OBJECTS = NEW_TABLES | {
    "idx_item_serve_inputs_item", "idx_item_serve_inputs_plan", "item_serve_inputs_no_update",
    "item_serve_inputs_no_delete", "idx_ad_reading_opportunities_lo", "idx_ad_reading_opportunities_written",
    "ad_reading_opportunities_no_update", "ad_reading_opportunities_no_delete", "idx_item_forecast_payloads_created",
    "sqlite_autoindex_item_serve_inputs_2", "sqlite_autoindex_ad_reading_opportunities_2",
    "sqlite_autoindex_ad_reading_opportunities_3", "sqlite_autoindex_item_forecast_payloads_2",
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


def _upgrade(tmp_path: Path) -> Path:
    database = _database_at(tmp_path, 212)
    with closing(sqlite3.connect(database)) as connection:
        connection.execute(
            "INSERT INTO practice_attempts(id, practice_item_id, learning_object_id, practice_mode, attempt_type, "
            "created_at) VALUES ('att_old', 'pi', 'lo', 'short_answer', 'independent_attempt', '2026-10-01T00:00:00Z')")
        connection.commit()
    before = _schema(database)
    with upgrade_allowance(UPGRADE_TEST_HELPER):
        applied = apply_migrations(database)
    # Adaptive difficulty AD2+AD3's 214, Reader RW3b's 215, RW5a's 216 and RW7a's 217 (their own
    # tables; 214 alters AD1's two receipts) follow on the way to head, then T1's 218
    # (ingest_batches.origin_method), RW2d's 219 (its receipt table, workbench_sessions.contract_subject_id) and local retrieval P1's 220 (its three tables).
    assert [migration.version for migration in applied] == migrations_from(213)
    after = _schema(database)
    assert set(after) - set(before) - AD23_ADDED_OBJECTS - RW3B_ADDED_OBJECTS - RW5A_ADDED_OBJECTS - RW7A_ADDED_OBJECTS - RW2D_ADDED_OBJECTS - P1_ADDED_OBJECTS - C0A_ADDED_OBJECTS - RW5D_ADDED_OBJECTS - PR4_ADDED_OBJECTS - RW6B_ADDED_OBJECTS - C0B_ADDED_OBJECTS - C2_ADDED_OBJECTS - P3_ADDED_OBJECTS - TE1_ADDED_OBJECTS - P5_ADDED_OBJECTS - RW5C_ADDED_OBJECTS - M2A_ADDED_OBJECTS - DATA_CAPTURE_ADDED_OBJECTS - FOLLOWUP_ADDED_OBJECTS - MARKS_ADDED_OBJECTS - RO0_ADDED_OBJECTS - RO2_ADDED_OBJECTS - RO4_ADDED_OBJECTS - TE2LOG_ADDED_OBJECTS - IH3_ADDED_OBJECTS - B1_ADDED_OBJECTS - SEEN_SPANS_ADDED_OBJECTS - TOPIC_WORK_ADDED_OBJECTS - JOB_PROGRESS_ADDED_OBJECTS - APPLICATION_ORDER_ADDED_OBJECTS - LIFECYCLE_INPUTS_ADDED_OBJECTS - RD0_ADDED_OBJECTS - RD0_GUARDS_ADDED_OBJECTS - MASTERY_SEED_ADDED_OBJECTS - RD4_ADDED_OBJECTS - RD8A_ADDED_OBJECTS - RD10_ADDED_OBJECTS - RD7A_ADDED_OBJECTS - GRADE_CURVE_OBJECTS - WRITER_FENCE_OBJECTS - WB3_ADDED_OBJECTS - TE6_ADDED_OBJECTS - INPUT_CAPTURE_ADDED_OBJECTS - REVEAL_VERDICTS_ADDED_OBJECTS - PARTIAL_RECEIPTS_ADDED_OBJECTS - LESSON_INPUTS_ADDED_OBJECTS - DEBTS_AND_OUTCOMES_ADDED_OBJECTS - EVIDENCE_ORDER_ADDED_OBJECTS == {name for name in NEW_OBJECTS if not name.startswith("sqlite_autoindex")} | {
        name for name in after if name.startswith("sqlite_autoindex") and name.split("_autoindex_")[1].rsplit("_", 1)[0]
        in NEW_TABLES}
    changed = {name for name in before if before[name] != after.get(name)} - (J2_DROPPED_OBJECTS | J3_DROPPED_OBJECTS) - T1_ALTERED_TABLES - (RW2D_ALTERED_TABLES | CLAIM_POINT_ALTERED_TABLES | PR4_ALTERED_TABLES | DR2_ALTERED_TABLES | C5_ALTERED_TABLES | P3_ALTERED_TABLES | UNLINKED_ALTERED_TABLES | TE1_ALTERED_TABLES | (B1_ALTERED_TABLES | (K35_ALTERED_TABLES | SECTION_END_ALTERED_TABLES | ROUTER_STOP_ALTERED_TABLES | WB3_PRE_RD0_ALTERED_TABLES | INPUT_CAPTURE_ALTERED_TABLES | EVIDENCE_ORDER_ALTERED_TABLES)))
    # RO0's 243 also alters question_events, and RO1's 244 practice_attempts (and derived_state_rebuilds), on the
    # way to head, so this diff can no longer tell 213's own apart:
    # its two columns are checked by name below.
    assert changed | {"question_events", "practice_attempts"} == AD1_ALTERED_TABLES, (
        "213 alters practice_attempts (two columns) and question_events (answered_at, answer_mode) and nothing else")
    assert "item_forecasts" not in after
    return database


def _check(database: Path) -> None:
    with closing(connect(database)) as connection:
        columns = {row[1]: row for row in connection.execute("PRAGMA table_info(practice_attempts)")}
        assert columns["difficulty_rating"][3] == 0 and columns["first_hint_progress"][3] == 0  # nullable
        questions = {row[1]: row for row in connection.execute("PRAGMA table_info(question_events)")}
        assert questions["answered_at"][3] == 0 and questions["answered_at"][4] is None  # nullable, no default
        assert questions["answer_mode"][3] == 0 and questions["answer_mode"][4] is None  # nullable, no default
        ask = ("INSERT INTO question_events(id, context, question_md, answer_status, created_at, answer_mode) "
               "VALUES (?, 'reader', 'why?', 'answered', '2026-10-18T00:00:00Z', ?)")
        for index, mode in enumerate(("answer_directly", "help_me_reason", "ask_me_first", None)):
            connection.execute(ask, (f"q_ok_{index}", mode))
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(ask, ("q_bad", "reader"))
        old = connection.execute("SELECT difficulty_rating, first_hint_progress FROM practice_attempts "
                                 "WHERE id = 'att_old'").fetchone()
        assert old is None or tuple(old) == (None, None)
        insert = ("INSERT INTO practice_attempts(id, practice_item_id, learning_object_id, practice_mode, attempt_type, "
                  "created_at, difficulty_rating, first_hint_progress) VALUES (?, 'pi', 'lo', 'short_answer', "
                  "'independent_attempt', '2026-10-18T00:00:00Z', ?, ?)")
        for index, (rating, marker) in enumerate((("easy", "no_draft"), ("about_right", "draft_started"),
                                                  ("hard", None), (None, None))):
            connection.execute(insert, (f"att_ok_{index}", rating, marker))
        for index, (rating, marker) in enumerate((("very_hard", None), (None, "typing"))):
            with pytest.raises(sqlite3.IntegrityError):
                connection.execute(insert, (f"att_bad_{index}", rating, marker))
        connection.execute(
            "INSERT INTO item_serve_inputs(id, receipt_key, presentation_kind, plan_presentation_id, practice_item_id, "
            "content_hash, served_at, audit_json, signals_json, pre_exposed, resolution_version, created_at) "
            "VALUES ('sin_1', 'plan_presentation:pp1', 'plan_presentation', 'pp1', 'pi', 'h', '2026-10-18T00:00:00Z', "
            "'{}', '{}', 0, 'ad_feature_resolution_v1', '2026-10-18T00:00:00Z')")
        with pytest.raises(sqlite3.IntegrityError):  # a plan presentation row names its presentation
            connection.execute(
                "INSERT INTO item_serve_inputs(id, receipt_key, presentation_kind, practice_item_id, content_hash, "
                "served_at, audit_json, signals_json, pre_exposed, resolution_version, created_at) VALUES ('sin_2', "
                "'k2', 'plan_presentation', 'pi', 'h', 't', '{}', '{}', 0, 'v', 't')")
        reading = ("INSERT INTO ad_reading_opportunities(id, opportunity_key, kind, subkind, source_table, source_id, "
                   "source_written_at, learning_object_id, facet_doses_json, mapping_version, sweep, swept_at, "
                   "authority_class) VALUES (?, ?, ?, 'section_read', 'reader_section_progress', ?, 't', 'lo', '{}', "
                   "'v', 'serve', 't', ?)")
        connection.execute(reading, ("ro_1", "k1", "reading", "s1", "salience_only"))
        for row in (("ro_2", "k2", "dwell", "s2", "salience_only"), ("ro_3", "k3", "reading", "s3", "evidence"),
                    ("ro_4", "k1", "reading", "s4", "salience_only")):
            with pytest.raises(sqlite3.IntegrityError):
                connection.execute(reading, row)
        for statement in ("UPDATE item_serve_inputs SET pre_exposed = 1", "DELETE FROM item_serve_inputs",
                          "UPDATE ad_reading_opportunities SET learning_object_id = 'x'",
                          "DELETE FROM ad_reading_opportunities"):
            with pytest.raises(sqlite3.IntegrityError, match="append-only"):
                connection.execute(statement)
        connection.execute("INSERT INTO item_forecast_payloads(id, owner_key, forecaster, kind, content_hash, "
                           "content_json, created_at) VALUES ('p1', 'k', 'llm_v1:item', 'request', 'h', '{}', 't')")
        connection.execute("DELETE FROM item_forecast_payloads")  # WORKFLOW: pruned
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        connection.commit()


def test_213_adds_the_ad1_receipts_and_nothing_else(tmp_path):
    _check(_upgrade(tmp_path))


@pytest.mark.durability
def test_213_on_the_durability_lane(tmp_path):
    database = _upgrade(tmp_path)
    with closing(sqlite3.connect(database)) as connection:
        assert connection.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    _check(database)


def test_the_head_fixture_is_at_head_with_empty_ad1_tables(tmp_path):
    from learnloop.db.copies import backup_database

    with closing(sqlite3.connect(f"file:{HEAD}?mode=ro", uri=True)) as connection:
        assert connection.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
        assert all(connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0 for table in NEW_TABLES)
    database = tmp_path / "head.sqlite"
    backup_database(HEAD, database)
    _check(database)


def test_the_ad1_tables_are_classified():
    assert role_for_table("item_serve_inputs") is TableRole.RECEIPT
    assert role_for_table("ad_reading_opportunities") is TableRole.RECEIPT
    assert role_for_table("item_forecast_payloads") is TableRole.WORKFLOW


def test_a_served_revision_hashes_as_the_scheduler_snapshots_it(tmp_path):
    from learnloop.adaptive_difficulty.feature_audit import item_revision
    from learnloop.scheduling.scheduler import _practice_item_snapshot
    from learnloop.vault.loader import load_vault
    from tests.helpers import create_basic_vault

    item = load_vault(create_basic_vault(tmp_path / "vault").root).practice_items["pi_svd_define_001"]
    assert item_revision(item) == _practice_item_snapshot(item)
