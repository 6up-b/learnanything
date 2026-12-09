"""A desktop boundary that meets a running lesson step becomes a durable debt, repaid once: by the step's waiter when
it lets go, by a later admission before its first write (in another process too), or by the next boundary; the
admission handshake keeps an admission from overtaking a boundary caught between its failed attempt and its debt; a
debt outlives the process that recorded it; a rebuild repays none. Every model is a fake; no network."""

from __future__ import annotations

import json
import signal
import threading

import pytest

from learnloop.teacher import boundary_debts as BD
from learnloop.teacher import open_lessons as OL
from learnloop.teacher import service as S
from learnloop.teacher import step_lock as SL
from tests.lesson_steps_ls2_helpers import wait_for_file
from tests.lesson_steps_ls6a_helpers import (
    WAIT, Waiters, boundary, child_result, debts, partial_rows, start_child, step_held,
)
from tests.teacher_fakes import landed_turn
from tests.teacher_te8a_helpers import open_lesson


@pytest.fixture
def lesson(tmp_path, monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    return lesson


def test_a_boundary_beside_a_step_records_a_debt_its_waiter_repays_when_the_step_lets_go(lesson):
    waiters = Waiters()
    with step_held(lesson.repository):
        assert boundary(lesson, OL.AT_SESSION_END, spawn=waiters) == []
        [debt] = debts(lesson.repository)
        assert debt["boundary"] == OL.AT_SESSION_END and debt["drained_at"] is None
        assert partial_rows(lesson.repository, lesson.lesson_id) == []
        assert len(waiters.threads) == 1
    waiters.join()  # no further request: the step letting go is enough
    [debt] = debts(lesson.repository)
    assert debt["drained_by"] == BD.BY_WAITER
    assert partial_rows(lesson.repository, lesson.lesson_id) == [OL.AT_SESSION_END]


def test_without_a_step_a_boundary_writes_as_before_and_records_no_debt(lesson):
    assert boundary(lesson) == [lesson.lesson_id]
    assert debts(lesson.repository) == []


def test_two_waiters_released_together_write_the_receipts_once(lesson):
    waiters = Waiters()
    with step_held(lesson.repository):
        assert boundary(lesson, OL.AT_SESSION_END, spawn=waiters) == []
        assert boundary(lesson, OL.AT_SESSION_START, spawn=waiters) == []
        assert len(debts(lesson.repository)) == 2
    waiters.join()
    first, second = debts(lesson.repository)
    # One drain marked both, with the receipts, in one transaction; the other found nothing left to repay.
    assert first["drained_by"] == second["drained_by"] == BD.BY_WAITER
    assert first["drained_at"] == second["drained_at"]
    assert partial_rows(lesson.repository, lesson.lesson_id) == [OL.AT_SESSION_END]


def test_a_drain_whose_marks_change_no_row_writes_nothing(lesson):
    """Two drains read the same outstanding debt; the second to commit claims nothing and writes no receipt."""

    BD.record(lesson.repository, boundary=OL.AT_OPEN, origin=OL.DESKTOP, clock=lesson.clock())
    real_outstanding = BD.outstanding
    stale = real_outstanding(lesson.repository)
    assert BD.drain(lesson.vault(), lesson.repository, by=BD.BY_BOUNDARY, receipts=S.PARTIAL_RECEIPTS,
                    clock=lesson.clock()) == [lesson.lesson_id]
    lesson.act("reply", {"text": "And then?"}, turns=[landed_turn("n2")])  # something a second receipt could record
    BD.outstanding = lambda repository: stale  # the second drain read the debt before the first committed
    try:
        assert BD.drain(lesson.vault(), lesson.repository, by=BD.BY_WAITER, receipts=S.PARTIAL_RECEIPTS,
                        clock=lesson.clock()) is None
    finally:
        BD.outstanding = real_outstanding
    assert [debt["drained_by"] for debt in debts(lesson.repository)] == [BD.BY_BOUNDARY]
    assert partial_rows(lesson.repository, lesson.lesson_id) == [OL.AT_OPEN]


def test_a_later_admission_in_another_process_repays_the_debt_before_its_first_write(lesson, tmp_path):
    # The recording context is gone before its waiter could run (a spawn that starts nothing).
    with step_held(lesson.repository):
        assert boundary(lesson, OL.AT_NEW_DAY, spawn=lambda target, name: None) == []
    [debt] = debts(lesson.repository)
    assert debt["drained_at"] is None
    seen = tmp_path / "seen.json"
    child = start_child("close", db=str(lesson.repository.sqlite_path), root=str(lesson.paths.root),
                        lesson_id=lesson.lesson_id, request_id="req_close_1", seen=str(seen),
                        at=lesson.clock().now().isoformat())
    assert child_result(child) == {"closed": True}
    assert json.loads(seen.read_text(encoding="utf-8")) == [], "the step's first write saw the debt outstanding"
    [debt] = debts(lesson.repository)
    assert debt["drained_by"] == BD.BY_ADMISSION
    assert partial_rows(lesson.repository, lesson.lesson_id) == [OL.AT_NEW_DAY]


def test_an_admission_waits_for_a_boundary_caught_between_its_failed_attempt_and_its_debt(lesson, monkeypatch):
    """The boundary is paused after its shared attempt failed and before its debt commits, holding the admission lock;
    the step lets go and an admission starts: it waits on the admission lock, then repays the debt before its first
    write."""

    from learnloop.teacher import intake as I

    paused, go, progressed = threading.Event(), threading.Event(), threading.Event()
    real_record, real_admit, real_sleep = BD.record, I.admit, SL.time.sleep
    reached: list[bool] = []

    def paused_record(repository, **kwargs):
        paused.set()
        assert go.wait(WAIT)
        return real_record(repository, **kwargs)

    def watched_sleep(seconds):
        # The admission's thread polling a lock it could not take: it is waiting.
        if threading.current_thread().name == "admission":
            progressed.set()
        real_sleep(seconds)

    seen: list[list[dict]] = []

    def watched_admit(repository, **kwargs):
        if threading.current_thread().name == "admission":
            reached.append(True)
            progressed.set()
        seen.append(debts(repository))  # every debt row, repaid or not, as the step's first write finds them
        return real_admit(repository, **kwargs)

    monkeypatch.setattr(BD, "record", paused_record)
    monkeypatch.setattr(SL.time, "sleep", watched_sleep)
    # The admission waits for the boundary's event, not for its own bound: the bound is the test's wait.
    monkeypatch.setattr(SL, "ADMISSION_WAIT_S", WAIT)
    monkeypatch.setattr(I, "admit", watched_admit)
    waiters = Waiters()
    vault, clock = lesson.vault(), lesson.clock()
    with step_held(lesson.repository):
        recorder = threading.Thread(target=lambda: BD.at_boundary(vault, lesson.repository, boundary=OL.AT_OPEN,
                                                                  origin=OL.DESKTOP, receipts=S.PARTIAL_RECEIPTS,
                                                                  clock=clock, spawn=waiters))
        recorder.start()
        assert paused.wait(WAIT)
    # The step has let go; the boundary still holds the admission lock with its debt uncommitted.
    closing: dict = {}

    def admit_close() -> None:
        from tests.teacher_fakes import TeacherFake, clients

        closing["view"] = S.take_turn(lesson.vault(), lesson.repository, lesson_id=lesson.lesson_id, action="close",
                                      payload={}, clients=clients(TeacherFake([])), clock=lesson.clock(),
                                      request_id="req_close_2")

    admission = threading.Thread(target=admit_close, name="admission")
    admission.start()
    # Either the admission waits (it polls the admission lock the boundary holds) or it went ahead to its first write.
    assert progressed.wait(WAIT)
    assert not reached, "the admission reached its first write while the boundary's debt was uncommitted"
    go.set()
    recorder.join(WAIT)
    admission.join(WAIT)
    waiters.join()
    assert closing["view"]["closed"]
    # The debt was committed before the step's admission read the debts, and repaid before its first write (by the
    # admission, or by the waiter if it took the lock first).
    [[at_first_write]] = seen
    assert at_first_write["boundary"] == OL.AT_OPEN and at_first_write["drained_at"] is not None
    assert partial_rows(lesson.repository, lesson.lesson_id) == [OL.AT_OPEN]


def test_a_debt_outlives_the_process_that_recorded_it(lesson, tmp_path):
    marker = tmp_path / "recorded.json"
    with step_held(lesson.repository):
        child = start_child("boundary", db=str(lesson.repository.sqlite_path), root=str(lesson.paths.root),
                            boundary=OL.AT_SESSION_START, marker=str(marker), at=lesson.clock().now().isoformat())
        wait_for_file(marker, child)
        assert json.loads(marker.read_text(encoding="utf-8")) == []
        child.send_signal(signal.SIGKILL)  # its waiter dies with it, still blocked
        child.communicate(timeout=WAIT)
    [debt] = debts(lesson.repository)
    assert debt["drained_at"] is None and debt["boundary"] == OL.AT_SESSION_START
    # The next boundary (the desktop opening the vault again) repays it first.
    assert boundary(lesson, OL.AT_OPEN) == [lesson.lesson_id]
    [debt] = debts(lesson.repository)
    assert debt["drained_by"] == BD.BY_BOUNDARY
    assert partial_rows(lesson.repository, lesson.lesson_id) == [OL.AT_SESSION_START]


def test_a_waiter_stopped_with_its_context_leaves_the_debt_for_the_next_vault_opening(lesson):
    """A vault switch closes the context that recorded the debt: its waiter stops waiting and writes nothing; the next
    opening of the vault is a boundary and repays it."""

    stopped = threading.Event()
    stopped.set()
    with step_held(lesson.repository):
        assert boundary(lesson, OL.AT_SESSION_END, spawn=lambda target, name: target(stopped.is_set)) == []
    assert debts(lesson.repository)[0]["drained_at"] is None
    assert boundary(lesson, OL.AT_OPEN) == [lesson.lesson_id]
    assert debts(lesson.repository)[0]["drained_by"] == BD.BY_BOUNDARY


def test_a_rebuild_repays_no_debt(lesson):
    from learnloop.substrate.rebuild_orchestrator import rebuild_all_derived_state

    BD.record(lesson.repository, boundary=OL.AT_OPEN, origin=OL.DESKTOP, clock=lesson.clock())
    rebuild_all_derived_state(lesson.vault(), lesson.repository)
    [debt] = debts(lesson.repository)
    assert debt["drained_at"] is None
    assert partial_rows(lesson.repository, lesson.lesson_id) == []


def test_a_boundary_inside_the_vault_lock_leaves_its_receipts_to_a_waiter(lesson):
    """A workbench submit starts its practice session (a boundary) under the vault mutation lock, where the lesson lock
    may not be taken: the boundary records a debt and its waiter, on its own thread, repays it."""

    from learnloop.vault_lock import vault_mutation_lock

    waiters = Waiters()
    with vault_mutation_lock(lesson.paths.root, purpose="test_workbench_admission"):
        assert boundary(lesson, OL.AT_SESSION_START, spawn=waiters) == []
    waiters.join()
    [debt] = debts(lesson.repository)
    assert debt["drained_by"] == BD.BY_WAITER
    assert partial_rows(lesson.repository, lesson.lesson_id) == [OL.AT_SESSION_START]


@pytest.mark.parametrize("writer", ["boundary", "waiter", "admission"])
def test_every_partial_receipt_is_written_while_the_lesson_lock_is_held(lesson, monkeypatch, writer):
    """Behavioural (the receipt writers reach the debts as a value the static census cannot follow): at a boundary with
    no step, by a waiter, and at a later step's admission, the receipt finds the lock file held (a separate open's
    exclusive attempt is refused)."""

    import errno
    import fcntl
    import os

    from learnloop.db.stores import lessons as lessons_store

    held: list[bool] = []
    real = lessons_store.insert_partial_receipt

    def checked(connection, **kwargs):
        descriptor = os.open(SL.lock_path(lesson.repository.sqlite_path), os.O_RDWR | os.O_CREAT, 0o644)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            held.append(exc.errno in (errno.EACCES, errno.EAGAIN))
        else:
            held.append(False)
            fcntl.flock(descriptor, fcntl.LOCK_UN)
        finally:
            os.close(descriptor)
        return real(connection, **kwargs)

    monkeypatch.setattr(lessons_store, "insert_partial_receipt", checked)
    if writer == "boundary":
        assert boundary(lesson, OL.AT_OPEN) == [lesson.lesson_id]
    elif writer == "waiter":
        waiters = Waiters()
        with step_held(lesson.repository):
            boundary(lesson, OL.AT_OPEN, spawn=waiters)
        waiters.join()
    else:
        with step_held(lesson.repository):
            boundary(lesson, OL.AT_OPEN, spawn=lambda target, name: None)
        lesson.act("reply", {"text": "More."}, turns=[{"message": "Here is the next piece."}])
    assert held == [True]
    assert partial_rows(lesson.repository, lesson.lesson_id) == [OL.AT_OPEN]
