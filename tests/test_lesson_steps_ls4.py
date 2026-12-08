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
    GRADER, TEACHER, Crash, Observed, WriteLockHolder, checkpoints, child_result, crash_finishing, roots, start_child,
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


def test_ls4_a_corrections_answer_is_captured_under_the_first_requests_key_with_its_receipt(tmp_path, monkeypatch):
    from learnloop.ai.structured_contracts import RECOVERY_NOTE
    from learnloop.attempts import reveal_ledger

    lesson = Observed(tmp_path, [plan_turn])

    def died_publishing(*_args, **_kwargs):
        raise Crash("the process died after the correction's answer was captured, before its turn was recorded")

    monkeypatch.setattr(reveal_ledger, "record_reveal_strict", died_publishing)
    with pytest.raises(Crash):
        lesson.step("reply", {"text": "Go on."}, script=[{"message": "   "}, {"message": "The corrected turn."}])
    first, correction = roots(lesson.repository, TEACHER)[-2:]
    assert first["status"] == "failed" and "capture_key" not in first["budget"]  # rejected inside its receipt
    key = correction["budget"][RECOVERY_NOTE]["request_key"]
    assert correction["status"] == "completed" and correction["budget"]["capture_key"] == key
    assert key.startswith(f"{S.TURN_CHECKPOINT_PURPOSE}:{lesson.lesson_id}:")
    assert [(row["key"], row["result"]["message"]) for row in checkpoints(lesson.repository,
                                                                          S.TURN_CHECKPOINT_PURPOSE)] == \
        [(key, "The corrected turn.")]


def test_ls4_a_schema_repairs_answer_is_captured_with_its_operation(tmp_path):
    """A provider's schema repair is a second physical request inside one operation: the answer the operation returns
    (the repaired one) is what is captured, at the operation's finish; the physical requests are child receipts."""

    from learnloop.ai.execution import model_call

    class Repairing(TeacherFake):
        def complete(self, request):
            for purpose in ("chat_request", "chat_request"):  # the first answer, then its repair
                with model_call(self, purpose=purpose, prompt=request.prompt):
                    pass
            return super().complete(request)

    lesson = Observed(tmp_path, [plan_turn])
    lesson.step("reply", {"text": "Go on."}, teacher=Repairing([{"message": "The repaired turn."}]))
    with lesson.repository.connection() as connection:
        children = connection.execute(
            "SELECT c.purpose, c.status FROM model_call_receipts c JOIN model_call_receipts p ON c.parent_call_id = p.id "
            "WHERE p.purpose = ? ORDER BY c.started_at", (TEACHER,)).fetchall()
    assert [tuple(row) for row in children] == [("chat_request", "completed")] * 2
    operation = roots(lesson.repository, TEACHER)[-1]
    assert operation["status"] == "completed" and operation["budget"]["capture_key"]
    assert lesson.view["feed"][-1]["text"] == "The repaired turn."
