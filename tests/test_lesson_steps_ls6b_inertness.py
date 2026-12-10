"""Submission records are inert. The same journeys, run with capture as it lands and with capture and the evidence
order stubbed out, return the same values and errors and leave every table that existed before the record tables
equal row for row, authoritative ids included (seeded, never normalized); the sources that capture nothing leave the
record tables empty. A capture that meets a real SQLite failure (a full database, an interrupt, a busy database held
by a second connection) leaves its connection out of any transaction and usable, and the answer as the stub leaves
it; a stale process, or a fence check that cannot be answered, skips the capture and raises no refusal; a capture
never joins a transaction already open; and a caller's clock that advances on every read is never read by a capture.
Fakes only."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import timedelta

import pytest

from learnloop.attempts import evidence_capture
from learnloop.db import evidence_order, writer_fence
from learnloop.db.connection import connect
from learnloop.ids import new_ulid
from tests.lesson_steps_ls6b_helpers import (
    CAPTURING,
    FIXED,
    ITEM,
    JOURNEYS,
    basic,
    deterministic,
    due_cold_task,
    first_difference,
    pre_record_tables,
    records,
    run_isolated,
    stub_capture,
)


def _run(tmp_path, name, *, stubbed, monkeypatch, mutation=None):
    with monkeypatch.context() as patch:
        deterministic(patch)
        if stubbed:
            stub_capture(patch)
        if mutation is not None:
            mutation(patch)
        directory = tmp_path / ("stubbed" if stubbed else "landed")
        directory.mkdir(parents=True)
        outcome = JOURNEYS[name](directory, patch)
        following = new_ulid()  # the next authoritative id after the journey
    database = directory / "vault" / "state.sqlite"
    return outcome, following, pre_record_tables(database), database


@pytest.mark.parametrize("name", sorted(JOURNEYS))
def test_a_journey_leaves_every_value_and_existing_table_as_the_stub_does(tmp_path, name):
    # Each arm in a fresh process: a process's caches, lazily built templates and background state are the same for
    # both, so what differs is the capture alone.
    landed = run_isolated(tmp_path / "landed", name, stubbed=False)
    stubbed = run_isolated(tmp_path / "stubbed", name, stubbed=True)
    assert landed["outcome"] == stubbed["outcome"], "a returned value or error differs"
    assert landed["following"] == stubbed["following"], "capture moved the next authoritative id"
    assert first_difference(landed["tables"], stubbed["tables"]) is None
    if name in CAPTURING:
        assert landed["records"], f"{name} captured no record"
    else:
        assert landed["records"] == 0, f"{name} must capture nothing: its writes are the answer's own transaction"


def test_a_caller_clock_that_advances_on_every_read_is_never_read_by_a_capture(tmp_path, monkeypatch):
    from learnloop.ai.runtime import AIRuntimeReport
    from learnloop.attempts.attempts import AttemptDraft, SelfGradeInput, complete_attempt_with_ai_fallback

    class Advancing:
        def __init__(self):
            self.moment = FIXED

        def now(self):
            self.moment += timedelta(seconds=1)
            return self.moment

    def arm(name, stubbed):
        with monkeypatch.context() as patch:
            deterministic(patch)
            if stubbed:
                stub_capture(patch)
            env = basic(tmp_path / name)
            due_cold_task(env)
            result = complete_attempt_with_ai_fallback(
                env.vault, env.repository, AttemptDraft(practice_item_id=ITEM, learner_answer_md="an answer",
                                                        submission_id="sub_clock", entry_surface="desktop_practice"),
                SelfGradeInput(criterion_points={"correctness": 4}, confidence=4),
                runtime=AIRuntimeReport(status="provider_unavailable", active_provider="none"), ai_client=None,
                clock=Advancing())
            return repr(result), pre_record_tables(env.paths.sqlite_path), env

    arm("warm", True)
    landed, stubbed = arm("landed", False), arm("stubbed", True)
    assert landed[0] == stubbed[0] and first_difference(landed[1], stubbed[1]) is None
    assert records(landed[2].repository)


# -- Real SQLite failures inside a capture --------------------------------------------------------------------------


def _check(env):
    item = env.vault.practice_items[ITEM]
    return evidence_capture.at_lesson_check(env.vault, env.repository, lesson_id="les_f", check_ref="c1", item=item,
                                            answer="the answer")


def _usable(env, raw):
    """The connection the capture used is out of any transaction and takes an authoritative write."""

    assert raw.in_transaction is False
    env.repository.insert_reveal_event({"practice_item_id": ITEM, "source_kind": "tutor_answer", "amount": 0.1})
    assert raw.in_transaction is False


def test_a_full_database_rolls_the_capture_back_and_leaves_the_connection_usable(tmp_path):
    env = basic(tmp_path)
    item = env.vault.practice_items[ITEM]
    with env.repository.pinned():
        raw = env.repository.connection()
        raw.execute("VACUUM")  # no free page left: a record's overflow pages must grow the file
        pages = raw.execute("PRAGMA page_count").fetchone()[0]
        raw.execute(f"PRAGMA max_page_count = {pages}")
        # SQLITE_FULL: SQLite rolled the whole capture back; nothing raised.
        assert evidence_capture.at_lesson_check(env.vault, env.repository, lesson_id="les_f", check_ref="c1",
                                                item=item, answer="a long answer " * 20000) is None
        raw.execute("PRAGMA max_page_count = 1073741823")
        _usable(env, raw)
    assert records(env.repository) == []


def test_an_interrupt_rolls_the_capture_back_and_leaves_the_connection_usable(tmp_path, monkeypatch):
    env = basic(tmp_path)
    original = evidence_order.cutoff

    def interrupted(connection):
        fired = []

        def once():
            fired.append(1)
            return 1 if len(fired) == 1 else 0

        connection.set_progress_handler(once, 1)
        try:
            return original(connection)
        finally:
            connection.set_progress_handler(None, 0)

    monkeypatch.setattr(evidence_order, "cutoff", interrupted)
    with env.repository.pinned():
        raw = env.repository.connection()
        assert _check(env) is None  # SQLITE_INTERRUPT inside the capture's transaction
        _usable(env, raw)
    assert records(env.repository) == []


def test_a_busy_database_held_by_a_second_connection_skips_the_capture(tmp_path):
    env = basic(tmp_path)
    with closing(sqlite3.connect(env.paths.sqlite_path, timeout=0)) as holder:
        holder.execute("BEGIN IMMEDIATE")
        holder.execute("INSERT INTO reveal_events(id, practice_item_id, source_kind, amount, created_at) VALUES "
                       "('rev_holder', ?, 'tutor_answer', 0.1, '2026-12-10T09:00:00Z')", (ITEM,))
        with env.repository.pinned():
            raw = env.repository.connection()
            assert _check(env) is None  # its BEGIN IMMEDIATE met the holder past the busy timeout
            assert raw.in_transaction is False
        holder.commit()
    with env.repository.pinned():
        raw = env.repository.connection()
        _usable(env, raw)
    assert records(env.repository) == []


def test_a_capture_never_joins_a_transaction_already_open(tmp_path):
    env = basic(tmp_path)
    with env.repository.atomic():
        assert _check(env) is None
    with env.repository.pinned():
        raw = env.repository.connection()
        raw.execute("BEGIN")
        raw.execute("SELECT 1 FROM reveal_events").fetchall()
        assert _check(env) is None
        assert raw.in_transaction is True  # the caller's transaction, untouched
        raw.rollback()
    assert records(env.repository) == []
    assert _check(env) is not None  # alone, it captures


# -- The writer fence -------------------------------------------------------------------------------------------------


def _stale(env):
    with closing(connect(env.paths.sqlite_path)) as connection:
        connection.execute("INSERT INTO writer_fence(id, algorithm_version, updated_at) VALUES (1, 'mvp-elsewhere', "
                           "'2026-12-10T09:00:00Z')")
        connection.commit()


def test_a_stale_process_skips_its_capture_and_raises_no_refusal(tmp_path):
    env = basic(tmp_path)
    _stale(env)
    assert _check(env) is None
    assert writer_fence.refusals(env.paths.sqlite_path) == 0 and records(env.repository) == []


def test_without_the_fence_check_the_stale_capture_would_meet_the_refusal(tmp_path, monkeypatch):
    # What the check prevents: the trigger's refusal is real and is a BaseException no capture handler catches.
    env = basic(tmp_path)
    _stale(env)
    monkeypatch.setattr(writer_fence, "allows_optional_write", lambda connection: True)
    with pytest.raises(writer_fence.WriterFenceRefusal):
        _check(env)


def test_an_interrupted_fence_check_skips_and_an_unfenced_door_raises_nothing(tmp_path, monkeypatch):
    """The self-grade freeze is unfenced: with the vault upgraded behind this process and the capture's fence check
    interrupted (no answer), the freeze returns as it does without capture, and nothing is raised or recorded."""

    from tests.not_right_now_helpers import call, sidecar

    env = basic(tmp_path)
    ctx = sidecar(env.root)
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    _stale(env)
    original = writer_fence.allows_optional_write
    asked = []

    def interrupted(connection):
        connection.set_progress_handler(lambda: 1, 1)
        try:
            answer = original(connection)
        finally:
            connection.set_progress_handler(None, 0)
        asked.append(answer)
        return answer

    monkeypatch.setattr(writer_fence, "allows_optional_write", interrupted)
    reply = call(ctx, "record_self_grade_disclosure", {"sessionId": session_id, "practiceItemId": ITEM,
                                                       "submissionId": "sub_stale", "answerMd": "frozen"})
    assert reply["frozen"] is True and asked == [False]
    assert records(env.repository) == [] and writer_fence.refusals(env.paths.sqlite_path) == 0


# -- The proof detects what it must ----------------------------------------------------------------------------------


def _differs(tmp_path, monkeypatch, mutation):
    """Whether the differential comparison of the cold journey tells the landed code, with ``mutation`` applied,
    from the stub."""

    _run(tmp_path / "warm", "cold_answered", stubbed=True, monkeypatch=monkeypatch)
    landed = _run(tmp_path / "mutated", "cold_answered", stubbed=False, monkeypatch=monkeypatch, mutation=mutation)
    stubbed = _run(tmp_path / "clean", "cold_answered", stubbed=True, monkeypatch=monkeypatch)
    return landed[0] != stubbed[0] or landed[1] != stubbed[1] or first_difference(landed[2], stubbed[2]) is not None


def test_the_proof_detects_a_capture_that_draws_an_authoritative_id(tmp_path, monkeypatch):
    def mutation(patch):
        original = evidence_capture.revision_hash

        def drawing(*args, **kwargs):
            new_ulid()
            return original(*args, **kwargs)

        patch.setattr(evidence_capture, "revision_hash", drawing)

    assert _differs(tmp_path, monkeypatch, mutation)


def test_the_proof_detects_a_capture_that_writes_an_existing_table(tmp_path, monkeypatch):
    def mutation(patch):
        original = evidence_order.cutoff

        def writing(connection):
            connection.execute("INSERT INTO reveal_events(id, practice_item_id, source_kind, amount, created_at) "
                               "VALUES ('rev_injected', 'pi_svd_define_001', 'tutor_answer', 0.1, "
                               "'2026-12-10T09:00:00Z')")
            return original(connection)

        patch.setattr(evidence_order, "cutoff", writing)

    assert _differs(tmp_path, monkeypatch, mutation)


def test_the_proof_detects_a_decision_that_branches_on_the_record(tmp_path, monkeypatch):
    from dataclasses import replace

    def mutation(patch):
        original = evidence_capture.at_practice_door

        def priming(vault, repository, draft, **kwargs):
            captured = original(vault, repository, draft, **kwargs)
            return replace(captured, primed=True) if captured.evidence_submission_id else captured

        patch.setattr(evidence_capture, "at_practice_door", priming)

    assert _differs(tmp_path, monkeypatch, mutation)
