"""Lesson steps LS4 (spec_lesson_steps_background_v1 §8, §13.6): a lesson step's paid results.

A teacher's or grader's paid answer is stored restorably in the same fenced transaction that finishes its receipt
(LS4-1, LS4-2, LS4-4); a capture failure keeps its type through every handler (LS4-5); "outcome unknown" belongs to
unresolved logical work, read from annotated receipts (LS4-6); across an activation a captured answer is reused and a
late one refused (LS4-7); an opening's receipts name the lesson minted for it (LS4-8). LS4-3 (faults at every write) is
``tests/test_lesson_steps_ls4_faults.py``. Helpers: ``tests/lesson_steps_ls4_helpers.py``.
"""

from __future__ import annotations

import json
import signal
import sqlite3
import threading
from contextlib import closing

import pytest

from learnloop.algorithm_versions import LATEST_ALGORITHM_VERSION
from learnloop.attempts import paid_results
from learnloop.db import writer_fence
from learnloop.db.stores import lesson_inputs as inputs
from learnloop.db.stores import model_calls as MC
from learnloop.teacher import paid_work as PW
from learnloop.teacher import service as S
from learnloop.vault.loader import load_vault
from tests.lesson_steps_ls4_helpers import (
    GRADER, TEACHER, Answering, Crash, Observed, WriteLockHolder, checkpoints, child_result, crash_finishing, roots, start_child,
    wait_for_file,
)
from tests.teacher_fakes import TeacherFake, check_turn, clients, plan_turn


def _short_waits(monkeypatch, *, busy_ms: int, window_s: float) -> None:
    """A short ``busy_timeout`` for connections opened from here on, and a short capture window."""

    from learnloop.db import connection

    monkeypatch.setattr(connection, "BUSY_TIMEOUT_MS", busy_ms)
    monkeypatch.setattr(MC, "capture_window", lambda _seconds: window_s)


# -- LS4-1: the write lock held by another connection at the capture --------------------------------------------------


@pytest.mark.durability
@pytest.mark.fresh_connections
@pytest.mark.parametrize("held_s, saved", [(0.8, True), (4.0, False)], ids=["below_the_window", "above_the_window"])
def test_ls4_1_a_busy_capture_is_retried_within_its_window_and_only_then_reported_unsaved(tmp_path, monkeypatch,
                                                                                          held_s, saved):
    lesson = Observed(tmp_path, [plan_turn])
    _short_waits(monkeypatch, busy_ms=200, window_s=2.0)
    holder = WriteLockHolder(lesson.repository.sqlite_path, held_s)
    lesson.fake.on_teacher = holder.start  # the answer returns while another connection holds the write lock
    before, accepted = lesson.teacher_calls(), len(lesson.accepted())
    if saved:
        view = lesson.step("reply", {"text": "Go on."}, request_id="req_busy",
                           script=[{"message": "Saved once the lock was free."}])
        holder.join()
        assert view["feed"][-1]["text"] == "Saved once the lock was free."
        receipt = roots(lesson.repository, TEACHER)[-1]
        assert receipt["status"] == "completed" and receipt["budget"]["capture_key"].startswith("lesson_teacher_turn:")
    else:
        with pytest.raises(S.LessonError) as raised:
            lesson.step("reply", {"text": "Go on."}, request_id="req_busy",
                        script=[{"message": "Paid for, and never saved."}])
        holder.join()
        assert raised.value.code == PW.RESULT_UNSAVED
        assert str(raised.value) == PW.RESULT_UNSAVED_LINE and raised.value.details["retry"] == "resume"
        # The learner's words are in the lesson: the reply was journaled before the teacher was asked.
        assert raised.value.details["input"] == inputs.JOURNALED
        assert len(lesson.accepted()) == accepted
        assert all("Paid for" not in json.dumps(turn["payload"]) for turn in lesson.turns())
        receipt = roots(lesson.repository, TEACHER)[-1]
        assert receipt["status"] == "started" and "capture_key" not in receipt["budget"]
        assert checkpoints(lesson.repository, S.TURN_CHECKPOINT_PURPOSE) == []
        view = lesson.read()
        assert view["awaiting_teacher"] and view["continue_note"]["kind"] == PW.OUTCOME_UNKNOWN
    assert lesson.teacher_calls() == before + 1  # one request, never resent


# -- LS4-2: the fence's refusal rolls back receipt and capture together ----------------------------------------------


def test_ls4_2_the_fences_refusal_rolls_back_the_receipt_and_the_capture_together(tmp_path):
    lesson = Observed(tmp_path, [plan_turn])

    def activation_committed():
        # Another process's activation commits while the request is out: the database's tag moves on.
        with closing(sqlite3.connect(lesson.repository.sqlite_path)) as connection:
            writer_fence.advance(connection, predecessor=LATEST_ALGORITHM_VERSION, target="mvp-99.0",
                                 recorded_at="2026-12-08T00:00:00Z")
            connection.commit()

    lesson.fake.on_teacher = activation_committed
    accepted = len(lesson.accepted())
    with pytest.raises(writer_fence.WriterFenceRefusal):
        lesson.step("reply", {"text": "Go on."}, script=[{"message": "Refused at its capture."}])
    receipt = roots(lesson.repository, TEACHER)[-1]
    assert receipt["status"] == "started" and "capture_key" not in receipt["budget"]
    assert checkpoints(lesson.repository, S.TURN_CHECKPOINT_PURPOSE) == []
    assert len(lesson.accepted()) == accepted and lesson.teacher_calls() == 2


# -- LS4-4: a retained grade is validated again and published without a second request -------------------------------


def test_ls4_4_a_retained_grade_is_validated_again_and_published_without_a_second_request(tmp_path, monkeypatch):
    lesson = Observed(tmp_path, [plan_turn, check_turn()])
    lesson.step("reply", {"text": "A check, please."})
    answer = lesson.check_answer()
    real = paid_results.validated

    def died_before_validating(repository, paid):
        raise Crash("the process died after the grade was captured, before it was marked validated")

    monkeypatch.setattr(paid_results, "validated", died_before_validating)
    with pytest.raises(Crash):
        lesson.step("answer_check", answer)
    monkeypatch.setattr(paid_results, "validated", real)
    (row,) = checkpoints(lesson.repository, paid_results.PURPOSE)
    assert row["result"]["state"] == paid_results.RETAINED and lesson.grader_calls() == 1
    (receipt,) = roots(lesson.repository, GRADER)
    assert receipt["status"] == "completed" and receipt["budget"]["capture_key"] == row["key"]
    lesson.step("answer_check", answer, script=[{"message": "Right."}])
    assert lesson.grader_calls() == 1  # validated again from the kept row; never asked again
    (row,) = checkpoints(lesson.repository, paid_results.PURPOSE)
    assert row["result"]["state"] == paid_results.PUBLISHED
    assert lesson.view["open_check"] is None and any(e["kind"] == "check_result" for e in lesson.view["feed"])


# -- LS4-5: a capture failure keeps its type: Stop leaves the lesson open, grading is not "unavailable" ---------------


@pytest.mark.fresh_connections
def test_ls4_5_a_capture_failure_during_stop_leaves_the_lesson_open_and_the_error_typed(tmp_path, monkeypatch):
    lesson = Observed(tmp_path, [plan_turn])
    _short_waits(monkeypatch, busy_ms=100, window_s=0.5)
    holder = WriteLockHolder(lesson.repository.sqlite_path, 2.0)
    lesson.fake.on_teacher = holder.start
    with pytest.raises(S.LessonError) as raised:
        lesson.step("stop", script=[{"message": "Here is your recap."}])
    holder.join()
    assert raised.value.code == PW.RESULT_UNSAVED  # not teacher_unavailable, and no fallback close
    assert not lesson.read()["closed"] and "close" not in [turn["action"] for turn in lesson.turns()]
    assert [turn["action"] for turn in lesson.turns()].count("learner_stop") == 1
    assert roots(lesson.repository, TEACHER)[-1]["status"] == "started"
    assert lesson.view["awaiting_teacher"] and lesson.view["continue_note"]["kind"] == PW.OUTCOME_UNKNOWN
    lesson.fake.on_teacher = None
    lesson.step("resume", script=[{"message": "We're done.", "requests": [
        {"action": "close", "close_reason": "goal_reached", "recap": "Retrieve later: det(A - tI) = 0."}]}])
    assert lesson.view["closed"] and lesson.view["continue_note"] is None


@pytest.mark.fresh_connections
def test_ls4_5_a_grade_whose_capture_fails_is_not_reported_as_grading_unavailable(tmp_path, monkeypatch):
    lesson = Observed(tmp_path, [plan_turn, check_turn()])
    lesson.step("reply", {"text": "A check, please."})
    answer = lesson.check_answer()
    _short_waits(monkeypatch, busy_ms=100, window_s=0.5)
    holder = WriteLockHolder(lesson.repository.sqlite_path, 2.0)
    lesson.fake.on_grader = holder.start
    with pytest.raises(S.LessonError) as raised:
        lesson.step("answer_check", answer, request_id="req_check")
    holder.join()
    assert raised.value.code == PW.RESULT_UNSAVED and str(raised.value) == PW.GRADE_UNSAVED_LINE
    assert raised.value.details["input"] == inputs.PENDING  # the words stay the learner's, saved with the check
    assert checkpoints(lesson.repository, paid_results.PURPOSE) == []
    assert roots(lesson.repository, GRADER)[-1]["status"] == "started"
    view = lesson.read()
    assert view["open_check"]["submitted"]["answer"] == answer["answer"]
    assert view["continue_note"] == {"kind": PW.OUTCOME_UNKNOWN, "work": PW.answer_work(
        S.submission(lesson.repository, S.load_state(lesson.repository, lesson.lesson_id),
                     answer["check_ref"])["attempt_id"]), "purpose": GRADER}


# -- LS4-6: a started receipt of any phase makes its unresolved work unknown, until a later step resolves it ----------


def _find_sources_turn(_context):
    return {"message": "Let me look that up.",
            "requests": [{"action": "find_sources", "query": "eigenvalue of a diagonal matrix", "intent": "explain"}]}


def _offer_turn(context):
    from tests.lesson_steps_ls3_helpers import proposal

    return proposal(context)


def _phase_call(monkeypatch, lesson, module, name, purpose):
    """Make the phase function ``module.name`` start a root model call (``purpose``) before it does its work."""

    from learnloop.ai.execution import model_call

    real = getattr(module, name)

    def phase(*args, **kwargs):
        with model_call(lesson.fake, purpose=purpose, prompt=name):
            pass
        return real(*args, **kwargs)

    monkeypatch.setattr(module, name, phase)


@pytest.mark.parametrize("phase", ["teacher", "grader", "reads", "resolver"])
def test_ls4_6_a_started_receipt_makes_its_unresolved_work_unknown_until_continue_resolves_it(tmp_path, monkeypatch,
                                                                                            phase):
    from learnloop.teacher import actions as A

    lesson = Observed(tmp_path, [plan_turn, check_turn()] if phase == "grader" else [plan_turn])
    purpose = {"teacher": TEACHER, "grader": GRADER, "reads": "lesson_read", "resolver": "lesson_resolver"}[phase]
    if phase == "reads":
        _phase_call(monkeypatch, lesson, A, "run_read", purpose)
    if phase == "resolver":
        _phase_call(monkeypatch, lesson, A, "resolve_offer", purpose)
    if phase == "grader":
        lesson.step("reply", {"text": "A check, please."})
        answer = lesson.check_answer()
    crash_finishing(monkeypatch, {purpose})
    with pytest.raises(Crash):
        if phase == "grader":
            lesson.step("answer_check", answer)
        else:
            script = {"teacher": [{"message": "Lost with the process."}], "reads": [_find_sources_turn],
                      "resolver": [_offer_turn]}[phase]
            lesson.step("reply", {"text": "Go on."}, script=script)
    (started,) = [receipt for receipt in roots(lesson.repository, purpose) if receipt["status"] == "started"]
    note = lesson.read()["continue_note"]
    assert note == {"kind": PW.OUTCOME_UNKNOWN, "work": started["budget"][PW.WORK_KEY], "purpose": purpose}
    assert started["budget"][PW.LESSON_KEY] == lesson.lesson_id
    if phase == "teacher":
        expected = PW.turn_work(next(t for t in reversed(lesson.turns()) if t["action"] == "learner_reply")["id"])
    elif phase == "grader":
        state = S.load_state(lesson.repository, lesson.lesson_id)
        expected = PW.answer_work(S.submission(lesson.repository, state, answer["check_ref"])["attempt_id"])
    else:  # an accepted turn's unexecuted effect (its read, its offer's resolution)
        expected = PW.turn_work(lesson.accepted()[-1]["id"])
    assert note["work"] == expected
    # A later step resolves the work: nothing reads unknown, and the old receipt is still (truthfully) started.
    if phase == "grader":
        lesson.step("answer_check", answer, script=[{"message": "Right."}])
    else:
        lesson.step("resume", script=[{"message": "Here is what I found."}])
    assert lesson.read()["continue_note"] is None
    assert [r["status"] for r in roots(lesson.repository, purpose) if r["id"] == started["id"]] == ["started"]


def test_ls4_6_a_transport_failure_reads_may_be_paid_again_and_later_steps_resolve_unknown_work(tmp_path, monkeypatch):
    from tests.lesson_steps_ls3_helpers import Down

    lesson = Observed(tmp_path, [plan_turn])
    with pytest.raises(S.LessonError):
        lesson.step("reply", {"text": "Go on."}, teacher=Down())
    reply = next(t for t in reversed(lesson.turns()) if t["action"] == "learner_reply")
    failed = roots(lesson.repository, TEACHER)[-1]
    assert failed["status"] == "failed" and failed["budget"][PW.WORK_KEY] == PW.turn_work(reply["id"])
    assert lesson.read()["continue_note"] == {"kind": PW.MAY_BE_PAID_AGAIN, "work": PW.turn_work(reply["id"]),
                                              "purpose": TEACHER}
    fired = crash_finishing(monkeypatch, {TEACHER})
    with pytest.raises(Crash):
        lesson.step("resume", script=[{"message": "Lost with the process."}])
    lost = roots(lesson.repository, TEACHER)[-1]
    assert lost["status"] == "started" and lesson.read()["continue_note"]["kind"] == PW.OUTCOME_UNKNOWN
    # New words answered by the teacher resolve the earlier obligation with them (its receipts name the new reply):
    # nothing reads unknown, though the lost request's receipt is still started.
    lesson.step("reply", {"text": "Something else, then."}, script=[{"message": "Both answered."}])
    assert lesson.read()["continue_note"] is None
    assert [r["status"] for r in roots(lesson.repository, TEACHER) if r["id"] == lost["id"]] == ["started"]
    fired.clear()
    with pytest.raises(Crash):
        lesson.step("reply", {"text": "And one more."}, script=[{"message": "Lost with the process."}])
    assert lesson.read()["continue_note"]["kind"] == PW.OUTCOME_UNKNOWN
    lesson.step("close")  # a close resolves every obligation of the lesson
    assert lesson.read()["continue_note"] is None
    assert roots(lesson.repository, TEACHER)[-1]["status"] == "started"


def test_ls4_6_the_note_is_read_only_and_absent_while_a_step_holds_the_lock(tmp_path, monkeypatch):
    """Already-held behaviour pinned beside LS4-6: the note is a read (the whole database is unchanged by it), and a
    read-only view, made while a step holds the lesson lock, carries none."""

    from learnloop.teacher import step_lock as SL

    lesson = Observed(tmp_path, [plan_turn])
    crash_finishing(monkeypatch, {TEACHER})
    with pytest.raises(Crash):
        lesson.step("reply", {"text": "Go on."}, script=[{"message": "Lost."}])

    def dump():
        with closing(sqlite3.connect(lesson.repository.sqlite_path)) as connection:
            return list(connection.iterdump())

    before = dump()
    taken, done = threading.Event(), threading.Event()

    def step_elsewhere():
        # A step holding the lesson lock (another thread: its own open of the lock file, as another process has).
        held = SL.acquire(lesson.repository, mode=SL.EXCLUSIVE, wait_s=0, kind="lesson.turn",
                          lesson_id=lesson.lesson_id)
        taken.set()
        done.wait(30)
        held.release()

    holder = threading.Thread(target=step_elsewhere)
    holder.start()
    assert taken.wait(30)
    try:
        busy = S.view_lesson(lesson.vault(), lesson.repository, lesson.lesson_id)
    finally:
        done.set()
        holder.join(30)
    assert busy["step"]["running"] and busy["continue_note"] is None
    assert S.view(lesson.vault(), lesson.repository, lesson.lesson_id, writes=False)["continue_note"]["kind"] == \
        PW.OUTCOME_UNKNOWN
    assert dump() == before


# -- LS4-7: across an activation (subprocess) -------------------------------------------------------------------------


def _vault_at_predecessor(tmp_path):
    """A teacher vault at the last link's predecessor, fenced (one fence-aware activation behind it), with a lesson."""

    from learnloop.ops.upgrades import UPGRADES, upgrade

    last = UPGRADES[-1]
    before = next(link for link in UPGRADES if link.tag == last.predecessor)
    lesson = Observed(tmp_path, [plan_turn], version=before.predecessor)
    assert upgrade(lesson.paths.root, to=last.predecessor).upgraded
    lesson.view = S.open_lesson(lesson.vault(), lesson.repository, entry="learning_object",
                                learning_object_ids=["lo_eigen"], clients=clients(TeacherFake([plan_turn])))
    lesson.lesson_id = lesson.view["lesson_id"]
    return lesson, last.tag


def _activate_elsewhere(paths, to):
    import os
    import subprocess
    import sys

    done = subprocess.run([sys.executable, "-c", "import sys; from learnloop.ops.upgrades import upgrade; "
                           "sys.exit(0 if upgrade(sys.argv[1], to=sys.argv[2]).upgraded else 3)", str(paths.root), to],
                          env=dict(os.environ), capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr


def _job(lesson, tmp_path, name, **job):
    return {"name": name, "db": str(lesson.repository.sqlite_path), "root": str(lesson.paths.root),
            "lesson_id": lesson.lesson_id, "log": str(tmp_path / "requests.log"), **job}


def _requests(tmp_path) -> list[str]:
    log = tmp_path / "requests.log"
    return log.read_text(encoding="utf-8").split() if log.exists() else []


def test_ls4_7_a_result_captured_before_an_activation_is_reused_after_it(tmp_path):
    lesson, target = _vault_at_predecessor(tmp_path)
    died = start_child("step", **_job(lesson, tmp_path, "A", action="reply", payload={"text": "Go on."},
                                      die_after_capture=True, message="Bought before the upgrade."))
    died.communicate(timeout=120)
    assert died.returncode == 9  # died after the capture, before its turn was recorded
    assert [row["result"]["message"] for row in checkpoints(lesson.repository, S.TURN_CHECKPOINT_PURPOSE)] == \
        ["Bought before the upgrade."]
    _activate_elsewhere(lesson.paths, target)
    resumed = child_result(start_child("step", **_job(lesson, tmp_path, "B", action="resume", payload={},
                                                      message="never bought")))
    assert resumed["code"] is None and resumed["last"] == "Bought before the upgrade."
    assert _requests(tmp_path) == ["A:teacher_turn"]  # the captured answer, reused after the activation
    assert checkpoints(lesson.repository, S.TURN_CHECKPOINT_PURPOSE) == []


def test_ls4_7_a_result_returning_after_an_activation_is_refused_at_capture_and_leaves_the_work_unknown(tmp_path):
    lesson, target = _vault_at_predecessor(tmp_path)
    marker, release = tmp_path / "in_request", tmp_path / "release"
    child = start_child("step", **_job(lesson, tmp_path, "A", action="reply", payload={"text": "Go on."},
                                       hold="teacher", marker=str(marker), release=str(release)))
    wait_for_file(marker, child)
    _activate_elsewhere(lesson.paths, target)  # commits while the request is out
    release.write_text("go", encoding="utf-8")
    assert child_result(child)["code"] == "WriterFenceRefusal"
    assert checkpoints(lesson.repository, S.TURN_CHECKPOINT_PURPOSE) == []
    receipt = roots(lesson.repository, TEACHER)[-1]
    assert receipt["status"] == "started"
    view = lesson.read()
    assert view["awaiting_teacher"] and view["continue_note"] == {
        "kind": PW.OUTCOME_UNKNOWN, "work": receipt["budget"][PW.WORK_KEY], "purpose": TEACHER}
    assert _requests(tmp_path) == ["A:teacher_turn"]  # nothing asked again by itself


# -- LS4-8: an opening killed in its first request (subprocess) -------------------------------------------------------


@pytest.mark.parametrize("entry", ["typed_goal", "learning_object"])
def test_ls4_8_an_opening_killed_in_its_first_request_has_its_receipt_linked_to_the_minted_lesson(tmp_path, entry):
    from tests.teacher_fakes import build_teacher_vault

    paths, repository = build_teacher_vault(tmp_path / "vault")
    marker = tmp_path / "in_request"
    child = start_child("open", name="A", db=str(repository.sqlite_path), root=str(paths.root),
                        log=str(tmp_path / "requests.log"), request_id="req_open", entry=entry,
                        goal_text="eigenvalues of a matrix" if entry == "typed_goal" else None,
                        learning_object_ids=["lo_eigen"] if entry == "learning_object" else [],
                        hold="resolver" if entry == "typed_goal" else "teacher", marker=str(marker))
    wait_for_file(marker, child)
    child.send_signal(signal.SIGKILL)
    child.communicate(timeout=60)
    with repository.connection() as connection:
        row = inputs.get(connection, "req_open")
    minted = row["lesson_id"]
    assert minted and row["state"] == (inputs.PENDING if entry == "typed_goal" else inputs.JOURNALED)
    (receipt,) = [r for r in roots(repository) if r["status"] == "started"]
    assert receipt["budget"][PW.LESSON_KEY] == minted
    if entry == "typed_goal":
        assert receipt["budget"][PW.WORK_KEY] == PW.opening_work(minted)
        # The pending-input read reports the opening's outcome (review item 4).
        from learnloop.teacher import intake as I

        (listed,) = I.pending_inputs(repository)["inputs"]
        assert listed["outcome"] == {"kind": PW.OUTCOME_UNKNOWN, "work": PW.opening_work(minted),
                                     "purpose": receipt["purpose"]}
    else:
        lesson = S.view_lesson(load_vault(paths.root), repository, minted)
        assert lesson["continue_note"] == {"kind": PW.OUTCOME_UNKNOWN, "work": receipt["budget"][PW.WORK_KEY],
                                           "purpose": TEACHER}


def test_ls4_receipts_name_the_lesson_and_work_of_every_phase_they_serve(tmp_path):
    """The annotation itself (§8.3), on the happy path: the opening's first call names its open row, a reply's call
    its reply, a grade its answer, the call after a grade the check's result."""

    lesson = Observed(tmp_path, [plan_turn, check_turn()])
    lesson.step("reply", {"text": "A check, please."})
    lesson.step("answer_check", lesson.check_answer(), script=[{"message": "Right."}])
    turns = lesson.turns()
    rows = {action: next(t["id"] for t in turns if t["action"] == action)
            for action in ("open", "learner_reply", "check_result")}
    attempt = next(t for t in turns if t["action"] == "check_answer")["refs"]["attempt"]
    named = [(r["purpose"], r["budget"].get(PW.LESSON_KEY), r["budget"].get(PW.WORK_KEY))
             for r in roots(lesson.repository)]
    assert named == [(TEACHER, lesson.lesson_id, PW.turn_work(rows["open"])),
                     (TEACHER, lesson.lesson_id, PW.turn_work(rows["learner_reply"])),
                     (GRADER, lesson.lesson_id, PW.answer_work(attempt)),
                     (TEACHER, lesson.lesson_id, PW.turn_work(rows["check_result"]))]
    assert all(r["status"] == "completed" and r["budget"]["capture_key"] for r in roots(lesson.repository))


# -- The review focus: a correction's re-ask and a schema repair are captured too ------------------------------------


def _die_publishing(monkeypatch):
    """The process dies after a teacher's answer was captured, before its turn is recorded (the accepted turn's exposure
    rows are written in that turn's transaction). Returns what puts publishing back."""

    from learnloop.attempts import reveal_ledger

    real = reveal_ledger.record_reveal_strict

    def died_publishing(*_args, **_kwargs):
        raise Crash("the process died after the answer was captured, before its turn was recorded")

    monkeypatch.setattr(reveal_ledger, "record_reveal_strict", died_publishing)
    return lambda: monkeypatch.setattr(reveal_ledger, "record_reveal_strict", real)


def test_ls4_a_corrections_captured_answer_is_restored_by_continue_without_a_second_request(tmp_path, monkeypatch):
    """Review blocker 1 (UX-123): the blank turn a correction answers enters the transcript, so the next first prompt
    differs from the one the capture is keyed by; Continue finds the capture by its unresolved turn instead."""

    from learnloop.ai.structured_contracts import RECOVERY_NOTE

    lesson = Observed(tmp_path, [plan_turn])
    publish = _die_publishing(monkeypatch)
    with pytest.raises(Crash):
        lesson.step("reply", {"text": "Go on."}, script=[{"message": "   "}, {"message": "The corrected turn."}])
    first, correction = roots(lesson.repository, TEACHER)[-2:]
    assert first["status"] == "failed" and "capture_key" not in first["budget"]  # rejected inside its receipt
    key = correction["budget"][RECOVERY_NOTE]["request_key"]
    assert correction["status"] == "completed" and correction["budget"]["capture_key"] == key
    assert [(row["key"], row["result"]["message"]) for row in checkpoints(lesson.repository,
                                                                          S.TURN_CHECKPOINT_PURPOSE)] == \
        [(key, "The corrected turn.")]
    # The answer was paid for and never reached the learner: the lesson says it is kept, not that all is well.
    assert lesson.read()["continue_note"] == {"kind": PW.ANSWER_KEPT, "work": correction["budget"][PW.WORK_KEY],
                                              "purpose": TEACHER}
    publish()
    calls = lesson.teacher_calls()
    view = lesson.step("resume", request_id="req_continue", script=[{"message": "A second purchase."}])
    assert lesson.teacher_calls() == calls  # restored, not bought again
    assert view["feed"][-1]["text"] == "The corrected turn." and view["continue_note"] is None
    assert checkpoints(lesson.repository, S.TURN_CHECKPOINT_PURPOSE) == []  # consumed by its publication


def test_ls4_a_capture_tipping_the_compaction_forecast_is_restored_by_continue(tmp_path, monkeypatch):
    """Review blocker 2: a restart near the context limit, the unpublished answer larger than any before it. Its own
    receipt's token counts tip the compaction forecast, so the prompt Continue would build is projected differently
    and hashes to another key; Continue restores the capture before it builds or limits a prompt."""

    from tests.lesson_steps_ls4_helpers import Counted

    def opening(context):
        turn = plan_turn(context)
        turn["message"] = "Old explanation. " * 120  # history the projection can summarize
        return turn

    lesson = Observed(tmp_path, [], teacher=Counted([opening], [(1000, 60)]),
                      config="[teacher]\nepisode_log = true\n[ingest.providers.fake_teacher]\ncontext_tokens = 40000\n")
    lesson.step("reply", {"text": "And then?"}, teacher=Counted([{"message": "A short answer."}], [(1100, 60)]))
    publish = _die_publishing(monkeypatch)
    crashing = Counted([{"message": "A long answer, bigger than any before it."}], [(1200, 60000)])
    with pytest.raises(Crash):
        lesson.step("reply", {"text": "Go on."}, teacher=crashing)
    sent = roots(lesson.repository, TEACHER)[-1]
    assert sent["status"] == "completed" and sent["budget"]["transcript_prefix"] == 0
    # The precondition, read without sending: the prompt a restart would build is now compacted (another prefix).
    state = S.load_state(lesson.repository, lesson.lesson_id)
    with S._lesson_spend(lesson.vault(), lesson.repository, state, clock=None):
        _prompt, projection, _estimate = S._limited_prompt(
            lesson.vault(), lesson.repository, state, crashing, 40000,
            dict(results=[], help_reply=False, visuals=False, episodes=True, te2=True, goal_topics=True))
    assert projection.prefix != 0
    publish()
    resumed = Counted([{"message": "A second purchase."}], [(900, 30)])
    view = lesson.step("resume", teacher=resumed)
    assert resumed.prompts == []  # restored, not bought again
    assert view["feed"][-1]["text"] == "A long answer, bigger than any before it."


def test_ls4_a_later_reply_never_picks_up_an_older_capture(tmp_path, monkeypatch):
    """A captured answer belongs to its own unresolved turn: new words from the learner are other work, answered by a
    request of their own, and the older capture is never published for them."""

    lesson = Observed(tmp_path, [plan_turn])
    publish = _die_publishing(monkeypatch)
    with pytest.raises(Crash):
        lesson.step("reply", {"text": "Go on."}, script=[{"message": "The answer to the first words."}])
    publish()
    calls = lesson.teacher_calls()
    view = lesson.step("reply", {"text": "Something else."}, script=[{"message": "The answer to the new words."}])
    assert lesson.teacher_calls() == calls + 1
    assert [e["text"] for e in view["feed"] if e["kind"] == "message"][-1] == "The answer to the new words."
    assert all("first words" not in json.dumps(turn["payload"]) for turn in lesson.accepted())


def test_ls4_a_schema_repairs_answer_is_captured_with_its_operation(tmp_path, monkeypatch):
    """A provider's schema repair through the house fake (``tests/live_dialogue_contract_helpers.chat``: the real
    OpenAI-compatible client over a fake endpoint): the first response is not JSON, the provider repairs it with a
    second physical request, and the operation's repaired answer is what is captured, at the operation's finish."""

    from tests.live_dialogue_contract_helpers import chat

    lesson = Observed(tmp_path, [plan_turn], config="[teacher]\nallow_metered = true\nmetered_price_per_million = 1.0\n"
                                                    "max_lesson_cost_usd = 10.0\n")
    client, requests = chat(monkeypatch, ["not json", {"message": "The repaired turn."}])
    publish = _die_publishing(monkeypatch)
    with pytest.raises(Crash):
        lesson.step("reply", {"text": "Go on."}, teacher=client)
    assert len(requests) == 2  # the malformed answer, then the provider's repair
    operation = roots(lesson.repository, TEACHER)[-1]
    assert operation["status"] == "completed" and operation["budget"]["capture_key"]
    with lesson.repository.connection() as connection:
        children = connection.execute("SELECT status FROM model_call_receipts WHERE parent_call_id = ?",
                                      (operation["id"],)).fetchall()
    assert [row[0] for row in children] == ["completed", "completed"]
    assert [row["result"]["message"] for row in checkpoints(lesson.repository, S.TURN_CHECKPOINT_PURPOSE)] == \
        ["The repaired turn."]
    publish()
    view = lesson.step("resume", teacher=client)
    assert len(requests) == 2 and view["feed"][-1]["text"] == "The repaired turn."


def test_ls4_a_process_killed_between_capture_and_publication_is_resumed_without_a_second_request(tmp_path):
    """A real process death (``SIGKILL``) between the capture's commit and the turn's record; LearnLoop restarted
    (this process) restores the captured answer on Continue, with no request."""

    lesson = Observed(tmp_path, [plan_turn])
    marker = tmp_path / "captured"
    child = start_child("step", name="A", db=str(lesson.repository.sqlite_path), root=str(lesson.paths.root),
                        lesson_id=lesson.lesson_id, log=str(tmp_path / "requests.log"), action="reply",
                        payload={"text": "Go on."}, hang_after_capture=str(marker), message="Bought, then killed.")
    wait_for_file(marker, child)
    child.send_signal(signal.SIGKILL)
    child.communicate(timeout=60)
    assert [row["result"]["message"] for row in checkpoints(lesson.repository, S.TURN_CHECKPOINT_PURPOSE)] == \
        ["Bought, then killed."]
    calls = lesson.teacher_calls()
    view = lesson.step("resume", script=[{"message": "A second purchase."}])
    assert lesson.teacher_calls() == calls and view["feed"][-1]["text"] == "Bought, then killed."


# -- Review blocker 3 (UX-122): a fence refusal after the step's words were journaled --------------------------------


@pytest.mark.fresh_connections
def test_ls4_a_fence_refusal_of_a_journaled_step_names_its_lesson_and_input_through_the_sidecar(tmp_path,
                                                                                                monkeypatch):
    """Through the sidecar's stdio loop: a reply is journaled, then the teacher's answer is refused at its capture by an
    activation committed meanwhile. The sidecar still answers ``vault_upgraded_while_open`` (and reloads), now with the
    lesson, the input's outbox state (``journaled``: the words are in the lesson) and what Try again does."""

    from types import SimpleNamespace

    from learnloop.ai import routing
    from learnloop_sidecar.server import serve
    from tests.teacher_fakes import build_teacher_vault

    paths, _repository = build_teacher_vault(tmp_path / "vault")
    fake = Answering([plan_turn, {"message": "Refused at its capture."}])
    monkeypatch.setattr(routing, "ready_client_for_task",
                        lambda *_args, **_kwargs: ("fake_teacher", SimpleNamespace(ready=True), fake))

    def activation_committed():
        with closing(sqlite3.connect(paths.sqlite_path)) as connection:
            writer_fence.advance(connection, predecessor=LATEST_ALGORITHM_VERSION, target="mvp-99.0",
                                 recorded_at="2026-12-08T00:00:00Z")
            connection.commit()

    opened: dict = {}

    def lines():
        yield json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                          "params": {"vaultPath": str(paths.root)}}) + "\n"
        yield json.dumps({"jsonrpc": "2.0", "id": 2, "method": "lesson.turn", "params": {
            "action": "open", "entry": "learning_object", "learningObjectIds": ["lo_eigen"],
            "requestId": "req_open"}}) + "\n"
        fake.on_teacher = activation_committed
        yield json.dumps({"jsonrpc": "2.0", "id": 3, "method": "lesson.turn", "params": {
            "action": "reply", "lessonId": opened["lessonId"], "text": "Go on.", "requestId": "req_reply",
            "basedOnSeq": opened["revision"]}}) + "\n"

    class Out:
        def __init__(self):
            self.responses = []

        def write(self, text):
            response = json.loads(text)
            self.responses.append(response)
            if response.get("id") == 2:
                opened.update(response["result"])

        def flush(self):
            pass

    out = Out()
    serve(lines(), out)  # type: ignore[arg-type]
    by_id = {response["id"]: response for response in out.responses}
    error = by_id[3]["error"]["data"]
    assert error["code"] == "vault_upgraded_while_open"
    assert error["details"]["lesson_id"] == opened["lessonId"] and error["details"]["request_id"] == "req_reply"
    assert error["details"]["input"] == inputs.JOURNALED and error["details"]["retry"] == "resume"


def test_ls4_a_fence_refusal_names_an_input_that_never_journaled(tmp_path):
    """The other disposition, through the service: a check's answer whose grade is refused at its capture stays
    ``pending`` (its words are not in the lesson, and stay the learner's to send)."""

    lesson = Observed(tmp_path, [plan_turn, check_turn()])
    lesson.step("reply", {"text": "A check, please."})
    answer = lesson.check_answer()

    def activation_committed():
        with closing(sqlite3.connect(lesson.repository.sqlite_path)) as connection:
            writer_fence.advance(connection, predecessor=LATEST_ALGORITHM_VERSION, target="mvp-99.0",
                                 recorded_at="2026-12-08T00:00:00Z")
            connection.commit()

    lesson.fake.on_grader = activation_committed
    with pytest.raises(writer_fence.WriterFenceRefusal) as refused:
        lesson.step("answer_check", answer, request_id="req_check")
    assert refused.value.details["input"] == inputs.PENDING
    assert refused.value.details["lesson_id"] == lesson.lesson_id and refused.value.details["request_id"] == "req_check"


# -- Review item 4: pending command inputs and openings in the outcome reporting -------------------------------------


def test_ls4_a_pending_commands_started_work_reads_unknown_until_the_input_is_discarded(tmp_path, monkeypatch):
    """*Library tN* runs its retrieval before its row exists (its receipts name the request). A death there leaves the
    input pending and its receipt started: the lesson view and the pending-input read say the outcome is unknown, until
    the learner discards the input."""

    from learnloop.teacher import actions as A
    from learnloop.teacher import intake as I
    from tests.deliverable_fixtures import DeliverableFake
    from tests.lesson_steps_ls3_helpers import offer_of

    lesson = Observed(tmp_path, [plan_turn, _offer_turn],
                      resolver=DeliverableFake(unmatched=("when diagonalization fails",)))
    lesson.step("reply", {"text": "What else could I study?"}, request_id="req_ask")
    offer = offer_of(lesson.repository, lesson.lesson_id)
    _phase_call(monkeypatch, lesson, A, "run_read", "lesson_read")
    crash_finishing(monkeypatch, {"lesson_read"})
    with pytest.raises(Crash):
        lesson.step("reply", {"text": f"Library t{offer['seq']}"}, request_id="req_library")
    with lesson.repository.connection() as connection:
        assert inputs.get(connection, "req_library")["state"] == inputs.PENDING
    note = {"kind": PW.OUTCOME_UNKNOWN, "work": PW.input_work("req_library"), "purpose": "lesson_read"}
    assert lesson.read()["continue_note"] == note
    (listed,) = I.pending_inputs(lesson.repository, lesson_id=lesson.lesson_id)["inputs"]
    assert listed["request_id"] == "req_library" and listed["outcome"] == note
    I.release(lesson.repository, "req_library")
    assert lesson.read()["continue_note"] is None


# -- Review item 5: no SQLite wait passes the capture window ---------------------------------------------------------


@pytest.mark.fresh_connections
def test_ls4_each_sqlite_wait_of_a_capture_is_capped_by_what_remains_of_its_window(tmp_path, monkeypatch):
    """With the default ``busy_timeout`` (5 s) and a 0.5 s window, a capture that meets a writer holding the lock for
    3 s gives up near 0.5 s: one SQLite wait cannot carry it past the window (before the cap, the first wait alone
    lasted until the writer let go, and the capture then succeeded at 3 s)."""

    import time

    lesson = Observed(tmp_path, [plan_turn])
    monkeypatch.setattr(MC, "capture_window", lambda _seconds: 0.5)
    durations: list[float] = []
    real = MC.PaidCapture.commit

    def timed(self, receipt):
        started = time.monotonic()
        try:
            return real(self, receipt)
        finally:
            durations.append(time.monotonic() - started)

    monkeypatch.setattr(MC.PaidCapture, "commit", timed)
    holder = WriteLockHolder(lesson.repository.sqlite_path, 3.0)
    lesson.fake.on_teacher = holder.start
    with pytest.raises(S.LessonError) as raised:
        lesson.step("reply", {"text": "Go on."}, script=[{"message": "Held up."}])
    holder.join()
    assert raised.value.code == PW.RESULT_UNSAVED
    assert durations and durations[-1] < 1.5, durations


def _activation_during_the_reply(lesson, after=None):
    def activation_committed():
        with closing(sqlite3.connect(lesson.repository.sqlite_path)) as connection:
            writer_fence.advance(connection, predecessor=LATEST_ALGORITHM_VERSION, target="mvp-99.0",
                                 recorded_at="2026-12-08T00:00:00Z")
            connection.commit()
        if after is not None:
            after()

    lesson.fake.on_teacher = activation_committed


def test_ls4_a_fence_refusal_whose_input_cannot_be_read_says_its_outcome_is_unknown(tmp_path, monkeypatch):
    """Second review B3: the outbox read that would say what became of the words fails; the refusal still names its
    lesson and request, and says the outcome is unknown (the screen then reconciles the request id as uncertain)."""

    from learnloop.teacher import intake as I

    lesson = Observed(tmp_path, [plan_turn])

    def outbox_unreadable(*_args, **_kwargs):
        raise sqlite3.OperationalError("disk I/O error")

    _activation_during_the_reply(lesson, after=lambda: monkeypatch.setattr(I, "find", outbox_unreadable))
    with pytest.raises(writer_fence.WriterFenceRefusal) as refused:
        lesson.step("reply", {"text": "Go on."}, request_id="req_reply", script=[{"message": "Refused."}])
    details = refused.value.details
    assert details["lesson_id"] == lesson.lesson_id and details["request_id"] == "req_reply"
    assert details["outcome"] == "unknown" and details["input"] is None


def test_ls4_a_fence_refusal_whose_retry_advice_cannot_be_read_keeps_its_input_state(tmp_path, monkeypatch):
    """Second review B3: the read of what Try again does fails after the input was read as journaled; the refusal keeps
    the lesson, the request and ``journaled`` (the words stay out of the composer), and only the advice is missing."""

    lesson = Observed(tmp_path, [plan_turn])

    def unreadable(*_args, **_kwargs):
        raise sqlite3.OperationalError("database disk image is malformed")

    _activation_during_the_reply(lesson, after=lambda: monkeypatch.setattr(S, "retry_kind", unreadable))
    with pytest.raises(writer_fence.WriterFenceRefusal) as refused:
        lesson.step("reply", {"text": "Go on."}, request_id="req_reply", script=[{"message": "Refused."}])
    details = refused.value.details
    assert details["lesson_id"] == lesson.lesson_id and details["request_id"] == "req_reply"
    assert details["input"] == inputs.JOURNALED and "retry" not in details and "outcome" not in details


# -- Second review B1 + B2: a capture is reused only while its semantic identity matches ----------------------------


class _OtherModel(TeacherFake):
    model = "another-teacher-model"


def test_ls4_a_capture_is_not_restored_for_another_model_and_the_new_answer_names_its_own(tmp_path, monkeypatch):
    lesson = Observed(tmp_path, [plan_turn])
    publish = _die_publishing(monkeypatch)
    with pytest.raises(Crash):
        lesson.step("reply", {"text": "Go on."}, script=[{"message": "Written by the first model."}])
    publish()
    other = _OtherModel([{"message": "Written by the second model."}])
    view = lesson.step("resume", teacher=other)
    assert sum(1 for purpose, _ in other.prompts if purpose == TEACHER) == 1  # asked afresh
    assert view["feed"][-1]["text"] == "Written by the second model."
    assert lesson.accepted()[-1]["payload"]["model"] == "another-teacher-model"
    assert checkpoints(lesson.repository, S.TURN_CHECKPOINT_PURPOSE) == []  # the stale capture went with the outcome


def test_ls4_a_restored_answer_is_published_under_the_model_that_produced_it(tmp_path, monkeypatch):
    lesson = Observed(tmp_path, [plan_turn])
    publish = _die_publishing(monkeypatch)
    with pytest.raises(Crash):
        lesson.step("reply", {"text": "Go on."}, script=[{"message": "Kept."}])
    produced_by = roots(lesson.repository, TEACHER)[-1]
    publish()
    lesson.step("resume", script=[{"message": "never bought"}])
    assert lesson.accepted()[-1]["payload"]["turn"]["message"] == "Kept."
    with lesson.repository.connection() as connection:
        model = connection.execute("SELECT model FROM model_call_receipts WHERE id = ?",
                                   (produced_by["id"],)).fetchone()[0]
    assert lesson.accepted()[-1]["payload"]["model"] == model == "fake-teacher-model"


@pytest.mark.parametrize("verb", ["skip", "add"])
def test_ls4_a_topic_decision_after_the_capture_means_continue_asks_afresh(tmp_path, monkeypatch, verb):
    """Crash after the capture of a reply's answer; the learner then decides an earlier topic offer (*Skip tN*, *Add
    tN*); Continue: the kept answer was written for the lesson before that decision, so it is not shown; the lesson
    view says so before Continue (``answer_kept_outdated``), and the outcome's transaction deletes the capture."""

    from tests.deliverable_fixtures import DeliverableFake
    from tests.lesson_steps_ls3_helpers import offer_of

    lesson = Observed(tmp_path, [plan_turn, _offer_turn],
                      resolver=DeliverableFake(unmatched=("when diagonalization fails",)))
    lesson.step("reply", {"text": "What else could I study?"})
    offer = offer_of(lesson.repository, lesson.lesson_id)
    publish = _die_publishing(monkeypatch)
    with pytest.raises(Crash):
        lesson.step("reply", {"text": "Go on."}, script=[{"message": "Written before the decision."}])
    publish()
    assert lesson.read()["continue_note"]["kind"] == PW.ANSWER_KEPT
    lesson.step("reply", {"text": f"{verb.capitalize()} t{offer['seq']}"}, request_id=f"req_{verb}")
    assert lesson.read()["continue_note"]["kind"] == PW.ANSWER_KEPT_OUTDATED
    calls = lesson.teacher_calls()
    view = lesson.step("resume", script=[{"message": "Written after the decision."}])
    assert lesson.teacher_calls() == calls + 1
    assert view["feed"][-1]["text"] == "Written after the decision."
    assert all("before the decision" not in json.dumps(turn["payload"]) for turn in lesson.accepted())
    assert checkpoints(lesson.repository, S.TURN_CHECKPOINT_PURPOSE) == []


def test_ls4_a_capture_before_a_prompt_changing_activation_is_not_restored_after_it(tmp_path):
    """The successor's teacher instructions differ (an activation whose code changes them): the capture made before it
    is not shown after it; Continue asks afresh, and the outcome deletes the capture."""

    lesson, target = _vault_at_predecessor(tmp_path)
    died = start_child("step", **_job(lesson, tmp_path, "A", action="reply", payload={"text": "Go on."},
                                      die_after_capture=True, message="Under the old instructions."))
    died.communicate(timeout=120)
    assert died.returncode == 9
    _activate_elsewhere(lesson.paths, target)
    resumed = child_result(start_child("step", **_job(lesson, tmp_path, "B", action="resume", payload={},
                                                      message="Under the new instructions.",
                                                      doctrine_suffix=" (the successor's instructions)")))
    assert resumed["code"] is None and resumed["last"] == "Under the new instructions."
    assert _requests(tmp_path) == ["A:teacher_turn", "B:teacher_turn"]
    assert checkpoints(lesson.repository, S.TURN_CHECKPOINT_PURPOSE) == []


def test_ls4_a_command_interrupted_in_its_resolution_is_settled_by_the_same_decision_under_another_id(tmp_path,
                                                                                                     monkeypatch):
    """Second review B4: request A sends *Add tN* and dies in its resolution (its input pending, its receipt started);
    request B sends the same decision and completes. A is settled in B's transaction, so neither the lesson view nor the
    pending-input read says its outcome is unknown any more."""

    from learnloop.teacher import actions as A
    from learnloop.teacher import intake as I
    from tests.deliverable_fixtures import DeliverableFake
    from tests.lesson_steps_ls3_helpers import offer_of

    lesson = Observed(tmp_path, [plan_turn, _offer_turn],
                      resolver=DeliverableFake(unmatched=("when diagonalization fails",)))
    lesson.step("reply", {"text": "What else could I study?"})
    offer = offer_of(lesson.repository, lesson.lesson_id)
    _phase_call(monkeypatch, lesson, A, "resolve_offer", "lesson_resolver")
    crash_finishing(monkeypatch, {"lesson_resolver"})
    with pytest.raises(Crash):
        lesson.step("reply", {"text": f"Add t{offer['seq']}"}, request_id="req_a")
    unknown = {"kind": PW.OUTCOME_UNKNOWN, "work": PW.input_work("req_a"), "purpose": "lesson_resolver"}
    assert lesson.read()["continue_note"] == unknown
    assert I.pending_inputs(lesson.repository, lesson_id=lesson.lesson_id)["inputs"][0]["outcome"] == unknown
    # The opposite decision, interrupted too (before its row committed), is other words: it is left pending.
    from tests.lesson_steps_ls3_helpers import Crash as OutboxCrash, crash_at

    with crash_at(monkeypatch, "req_skip", "before"), pytest.raises(OutboxCrash):
        lesson.step("reply", {"text": f"Skip t{offer['seq']}"}, request_id="req_skip")
    lesson.step("reply", {"text": f"Add t{offer['seq']}"}, request_id="req_b")
    with lesson.repository.connection() as connection:
        a, b, skip = (inputs.get(connection, rid) for rid in ("req_a", "req_b", "req_skip"))
    assert b["state"] == inputs.JOURNALED and a["state"] == inputs.SETTLED
    assert a["result_turn_id"] == b["result_turn_id"] and skip["state"] == inputs.PENDING
    assert lesson.read()["continue_note"] is None
    assert [row["request_id"] for row in I.pending_inputs(lesson.repository, lesson_id=lesson.lesson_id)["inputs"]] \
        == ["req_skip"]
