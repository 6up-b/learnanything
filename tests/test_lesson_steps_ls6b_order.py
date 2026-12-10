"""The evidence order: places follow commit order across processes and insertion order within a transaction, on every
store and connection; a rolled-back savepoint or transaction leaves no committed place; a deleted exposure row never
frees a place at or below a recorded cutoff or application position; each of the allocator's six lookups is an index
read however many unplaced rows the ledgers hold; a capture's knowledge is read under one write lock (another
process's display lands wholly before or after it); backups, the export's snapshot and its JSONL keep the places and
the records, and a rebuild clears none. Fakes only."""

from __future__ import annotations

import json
from contextlib import closing

from learnloop.attempts import evidence_capture
from learnloop.db import evidence_order
from learnloop.db.connection import connect
from learnloop.db.stores import lessons as lesson_store
from learnloop.db.stores import reveal_verdicts as verdict_store
from tests.lesson_steps_ls2_helpers import wait_for_file
from tests.lesson_steps_ls6b_helpers import (
    ITEM,
    LO,
    applications,
    basic,
    child_done,
    live_submit,
    records,
    rows,
    start_child,
)


def _place(repository, table, row_id):
    return rows(repository, f"SELECT evidence_seq FROM {table} WHERE id = ?", (row_id,))[0]["evidence_seq"]


def _reveal(repository, row_id):
    return repository.insert_reveal_event({"id": row_id, "practice_item_id": ITEM, "learning_object_id": LO,
                                           "source_kind": "tutor_answer", "amount": 0.2, "basis": "lesson:les_o"})


def _exposure(repository, row_id):
    return repository.insert_source_exposure_event({"id": row_id, "extraction_id": "ext_1", "span_id": "s1",
                                                    "context": "reader"})


def _check(connection, row_id):
    return lesson_store.insert_check(connection, {
        "id": row_id, "lesson_id": "les_o", "node_id": "n1", "check_ref": "c1", "learning_object_id": LO,
        "minted_item_id": ITEM, "status": "withdrawn", "created_at": "2026-12-10T09:00:00Z"})


def _input(connection, display_id):
    return verdict_store.record_input(connection, display_kind="tutor_answer", display_id=display_id,
                                      practice_item_id=ITEM, contract_version_id=None, payload={"shown": "x"},
                                      recorded_at="2026-12-10T09:00:00Z")


def _lesson(repository):
    with repository.connection() as connection:
        connection.execute(
            "INSERT INTO lessons(id, driver, origin, entry, goal_text, goal_json, learning_object_ids_json, "
            "doctrine_version, brief_version, algorithm_version, opened_at) VALUES ('les_o', 'desktop', 'learner_pick', "
            "'learning_object', '', '{}', '[]', 'd1', 'b1', 'mvp-test', '2026-12-10T09:00:00Z')")
        connection.commit()


def test_every_store_places_its_row_on_any_connection_inside_a_transaction_or_alone(tmp_path):
    env = basic(tmp_path)
    repository = env.repository
    _lesson(repository)
    _reveal(repository, "rev_alone")
    _exposure(repository, "see_alone")
    with repository.atomic():  # inside a caller's transaction, on the repository's own connection
        _reveal(repository, "rev_in")
        _check(repository.connection(), "lc_in")
        _input(repository.connection(), "q_in")
        _exposure(repository, "see_in")
    with closing(connect(repository.sqlite_path)) as supplied:  # a connection a store is handed, alone
        _check(supplied, "lc_alone")
        _input(supplied, "q_alone")
        supplied.commit()
    places = [_place(repository, "reveal_events", "rev_alone"), _place(repository, "source_exposure_events", "see_alone"),
              _place(repository, "reveal_events", "rev_in"), _place(repository, "lesson_checks", "lc_in"),
              rows(repository, "SELECT evidence_seq FROM reveal_judgment_inputs WHERE display_id = 'q_in'")[0][
                  "evidence_seq"],
              _place(repository, "source_exposure_events", "see_in"), _place(repository, "lesson_checks", "lc_alone"),
              rows(repository, "SELECT evidence_seq FROM reveal_judgment_inputs WHERE display_id = 'q_alone'")[0][
                  "evidence_seq"]]
    assert places == list(range(1, 9))  # consecutive, in the order they were inserted and committed
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        assert evidence_order.cutoff(connection) == 8


def test_a_rolled_back_savepoint_frees_its_places_and_a_rolled_back_transaction_commits_none(tmp_path):
    env = basic(tmp_path)
    repository = env.repository
    _reveal(repository, "rev_1")

    class Undo(Exception):
        pass

    with repository.atomic():
        try:
            with repository.atomic():  # a savepoint
                _reveal(repository, "rev_undone")
                raise Undo
        except Undo:
            pass
        _reveal(repository, "rev_2")
    try:
        with repository.atomic():
            _reveal(repository, "rev_lost")
            raise Undo
    except Undo:
        pass
    _reveal(repository, "rev_3")
    placed = {row["id"]: row["evidence_seq"] for row in rows(repository, "SELECT id, evidence_seq FROM reveal_events")}
    assert placed == {"rev_1": 1, "rev_2": 2, "rev_3": 3}


def test_places_follow_commit_order_across_two_processes(tmp_path):
    env = basic(tmp_path)
    repository = env.repository
    _reveal(repository, "rev_parent_1")
    marker, go = tmp_path / "holding", tmp_path / "go"
    child = start_child("hold", db=str(repository.sqlite_path), id="rev_child", item=ITEM, lo=LO,
                        marker=str(marker), go=str(go))
    wait_for_file(marker, child)  # the child placed its row and holds the write lock, uncommitted
    go.write_text("go", encoding="utf-8")
    _reveal(repository, "rev_parent_2")  # waits for the child's commit, then takes the next place
    child_done(child)
    placed = {row["id"]: row["evidence_seq"] for row in rows(repository, "SELECT id, evidence_seq FROM reveal_events")}
    assert placed == {"rev_parent_1": 1, "rev_child": 2, "rev_parent_2": 3}


def test_deleting_the_largest_exposure_row_never_frees_a_place_a_record_has_seen(tmp_path):
    env = basic(tmp_path)
    repository = env.repository
    _exposure(repository, "see_top")
    from learnloop.attempts.attempts import AttemptDraft

    live_submit(env, AttemptDraft(practice_item_id=ITEM, learner_answer_md="an answer", submission_id="sub_seen",
                                  entry_surface="desktop_practice"))
    (record,) = records(repository)
    (application,) = applications(repository)
    assert record["exposure_cutoff"] == 1 == application["applied_position"]
    with repository.connection() as connection:  # as a source's deletion takes its exposure rows with it
        connection.execute("DELETE FROM source_exposure_events WHERE id = 'see_top'")
        connection.commit()
    _reveal(repository, "rev_after")
    assert _place(repository, "reveal_events", "rev_after") == 2


def test_each_of_the_six_lookups_is_an_index_read_over_a_large_unplaced_population(tmp_path):
    env = basic(tmp_path)
    with closing(connect(env.repository.sqlite_path)) as connection:
        connection.executemany(
            "INSERT INTO reveal_events(id, practice_item_id, source_kind, amount, created_at) VALUES (?, ?, "
            "'tutor_answer', 0.1, '2026-01-01T00:00:00Z')", [(f"rev_old_{n}", ITEM) for n in range(20000)])
        connection.executemany(
            "INSERT INTO source_exposure_events(id, context, extraction_id, span_id, created_at) VALUES (?, 'reader', "
            "'ext_1', 's1', '2026-01-01T00:00:00Z')", [(f"see_old_{n}",) for n in range(20000)])
        connection.commit()
        connection.execute("ANALYZE")
        plan = [str(row[3]) for row in connection.execute(f"EXPLAIN QUERY PLAN SELECT {evidence_order.CUTOFF}")]
    searches = [line for line in plan if line.startswith(("SEARCH", "SCAN")) and line != "SCAN CONSTANT ROW"]
    assert len(searches) == 6, plan
    assert not [line for line in searches if line.startswith("SCAN")], plan
    for index in ("idx_reveal_events_evidence_seq", "idx_reveal_judgment_inputs_evidence_seq",
                  "idx_lesson_checks_evidence_seq", "idx_source_exposure_events_evidence_seq",
                  "idx_evidence_submissions_cutoff", "idx_evidence_submission_applications_position"):
        assert any(index in line for line in searches), (index, plan)


def test_a_display_committed_by_another_process_during_a_capture_lands_wholly_after_it(tmp_path, monkeypatch):
    from learnloop.attempts.attempts import AttemptDraft

    env = basic(tmp_path)
    _reveal(env.repository, "rev_before")
    marker = tmp_path / "inserting"
    started: list[object] = []
    original = evidence_capture._practice_help

    def help_that_lets_a_display_try(draft):
        read = original(draft)

        def inside(connection):
            # Under the capture's write lock: another process's display is started and reaches its insert.
            started.append(start_child("insert", db=str(env.repository.sqlite_path), id="rev_during", item=ITEM,
                                       lo=LO, marker=str(marker)))
            wait_for_file(marker, started[0])
            return read(connection)

        return inside

    monkeypatch.setattr(evidence_capture, "_practice_help", help_that_lets_a_display_try)
    live_submit(env, AttemptDraft(practice_item_id=ITEM, learner_answer_md="an answer", submission_id="sub_during",
                                  entry_surface="desktop_practice"))
    child_done(started[0])
    (record,) = records(env.repository)
    assert record["exposure_cutoff"] == _place(env.repository, "reveal_events", "rev_before") == 1
    assert _place(env.repository, "reveal_events", "rev_during") > record["exposure_cutoff"]


def test_backups_the_snapshot_and_the_jsonl_keep_places_and_records_and_a_rebuild_clears_none(tmp_path):
    from learnloop.attempts.attempts import AttemptDraft
    from learnloop.db.copies import backup_database
    from learnloop.substrate.dataset import export_dataset
    from learnloop.substrate.replay import rebuild_derived_state

    env = basic(tmp_path)
    _reveal(env.repository, "rev_kept")
    words = "Unmistakable learner words about U, Sigma and V."
    live_submit(env, AttemptDraft(practice_item_id=ITEM, learner_answer_md=words, submission_id="sub_export",
                                  entry_surface="desktop_practice"))
    before = (records(env.repository), applications(env.repository))
    rebuild_derived_state(env.vault, env.repository)
    assert (records(env.repository), applications(env.repository)) == before
    out = tmp_path / "export"
    export_dataset(env.repository.sqlite_path, out)
    exported = [json.loads(line) for line in (out / "evidence_submissions.jsonl").read_text().splitlines()]
    assert [row["submission_key"] for row in exported] == ["sub_export"]
    assert words in exported[0]["payload_json"]  # the learner's words travel in the dataset, as the owner allowed
    assert (out / "evidence_submission_applications.jsonl").read_text().strip()
    assert (out / "evidence_submission_help.jsonl").exists()
    copy = tmp_path / "backup.sqlite"
    backup_database(env.repository.sqlite_path, copy)
    for database in (copy, out / "snapshot.sqlite"):
        with closing(connect(database, read_only=True)) as connection:
            assert connection.execute("SELECT evidence_seq FROM reveal_events WHERE id = 'rev_kept'").fetchone()[0] == 1
            assert connection.execute("SELECT COUNT(*) FROM evidence_submissions").fetchone()[0] == 1
            assert connection.execute("SELECT COUNT(*) FROM evidence_submission_applications").fetchone()[0] == 1
