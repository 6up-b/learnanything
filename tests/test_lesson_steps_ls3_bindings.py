"""Lesson steps LS3, the review's fix round (spec_lesson_steps_background_v1 §5): bindings, replacements, whole
submissions, discards and every close.

* An input under a request id must carry its binding (a reply its revision, an answer its question); a missing one is
  refused with nothing written. Without an id the old optional bindings stand.
* ``replaces`` names only a pending or returned input of the same lesson, action and question; anything else is refused
  with nothing written, and the replacement relationship is part of the request's identity.
* "Already answered" settles only on the whole submission (answer, thinking, confidence); a different one is returned
  with its words kept.
* Discarding a pending answer drops its saved submission in the same transaction, only while it is still that request's.
* A call without an id that sends exactly a saved submission again keeps its request's ownership and journals it.
* Every close reason keeps an eligible saved submission unassessed and journals its request in the close's transaction.
* Two processes overlapping on one request id: one request, one row (subprocess).
"""

from __future__ import annotations

import time

import pytest

from learnloop.db.stores import lesson_inputs as inputs
from learnloop.teacher import intake as I
from learnloop.teacher import service as S
from tests.lesson_steps_ls3_helpers import (
    Down,
    Lesson,
    actions,
    child_result,
    outbox,
    prediction_turn,
    start_child,
    turn_by_id,
    wait_for_file,
)
from tests.teacher_fakes import check_turn, close_turn, plan_turn
from tests.teacher_te2_probes_helpers import _Lesson, probe_turn


def _rows(repository):
    with repository.connection() as connection:
        return connection.execute("SELECT COUNT(*) FROM lesson_inputs").fetchone()[0]


# -- missing bindings ----------------------------------------------------------------------------------------------


def test_an_input_under_a_request_id_without_its_binding_is_refused_and_nothing_is_written(tmp_path):
    lesson = Lesson(tmp_path, [check_turn(), {"message": "Noted."}])
    ref = lesson.view["open_check"]["check_ref"]
    cases = [("reply", {"text": "Go on."}), ("answer_check", {"answer": "det(A - tI) = 0"}),
             ("answer_prediction", {"answer": "It doubles."}), ("answer_probe", {"answer": "(1, 0)"}),
             ("teach_anyway", {})]
    before = actions(lesson.repository, lesson.lesson_id)
    for action, payload in cases:
        with pytest.raises(S.LessonError) as refused:
            lesson.step(action, payload, request_id=f"req_unbound_{action}", unbound=True)
        assert refused.value.code == "binding_required", action
        assert refused.value.details["missing"] == I.REQUIRED_BINDINGS[action]
        assert outbox(lesson.repository, f"req_unbound_{action}") is None
    assert actions(lesson.repository, lesson.lesson_id) == before and _rows(lesson.repository) == 0
    # Without an id the old optional reference still stands (an older caller).
    lesson.step("answer_check", {"answer": "det(A - tI) = 0"})
    assert "check_answer" in actions(lesson.repository, lesson.lesson_id)
    assert ref


def test_a_resend_of_an_unbound_prediction_can_never_attach_to_a_newer_one(tmp_path):
    """The review's scenario: an answer admitted without its prediction, interrupted, P1 replaced by P2, then resent:
    with the binding required the first send is refused, so nothing waits to attach to P2."""

    lesson = Lesson(tmp_path, [prediction_turn("P1?")])
    with pytest.raises(S.LessonError) as refused:
        lesson.step("answer_prediction", {"answer": "It doubles."}, request_id="req_p", unbound=True)
    assert refused.value.code == "binding_required"
    lesson.step("reply", {"text": "Why?"}, script=[prediction_turn("P2?")])
    with pytest.raises(S.LessonError):
        lesson.step("answer_prediction", {"answer": "It doubles."}, request_id="req_p", unbound=True)
    assert "prediction_answer" not in actions(lesson.repository, lesson.lesson_id)


# -- replacements ----------------------------------------------------------------------------------------------------


def _returned_reply(lesson, rid, text="My words."):
    old = lesson.view["revision"]
    lesson.step("reply", {"text": "Go on."}, script=[{"message": "Something new."}])
    with pytest.raises(S.LessonError):
        lesson.step("reply", {"text": text}, request_id=rid, based_on_seq=old)
    return old


def test_replaces_naming_another_lessons_input_is_refused_and_its_words_are_kept(tmp_path):
    first = Lesson(tmp_path / "a", [plan_turn])
    _returned_reply(first, "req_l1")
    # Another lesson in the same vault.
    second_view = S.open_lesson(first.vault(), first.repository, entry="learning_object",
                                learning_object_ids=["lo_eigen"], clients=first.clients)
    first.fake.turns = [{"message": "Sure."}]
    before = actions(first.repository, second_view["lesson_id"])
    with pytest.raises(S.LessonError) as refused:
        S.take_turn(first.vault(), first.repository, lesson_id=second_view["lesson_id"], action="reply",
                    payload={"text": "Hello."}, clients=first.clients, request_id="req_l2",
                    based_on_seq=second_view["revision"], replaces="req_l1")
    assert refused.value.code == "replacement_refused" and refused.value.details["reason"] == "another_input"
    assert outbox(first.repository, "req_l2") is None
    assert actions(first.repository, second_view["lesson_id"]) == before
    assert outbox(first.repository, "req_l1")["payload"] == {"text": "My words."}


def test_replaces_naming_another_question_or_a_used_input_is_refused(tmp_path):
    lesson = Lesson(tmp_path, [check_turn(), {"message": "Right."}])
    ref = lesson.view["open_check"]["check_ref"]
    with pytest.raises(S.LessonError):
        lesson.step("answer_check", {"check_ref": ref, "answer": "x"}, request_id="req_c1", teacher=Down(grading=True))
    with pytest.raises(S.LessonError) as other_question:
        lesson.step("answer_check", {"check_ref": "c_other", "answer": "y"}, request_id="req_c2", replaces="req_c1")
    assert other_question.value.code == "replacement_refused"
    assert other_question.value.details["reason"] == "another_question"
    lesson.step("reply", {"text": "Hint?"}, request_id="req_r1", script=[{"message": "Think of det."}])
    with pytest.raises(S.LessonError) as used:
        lesson.step("reply", {"text": "Again."}, request_id="req_r2", replaces="req_r1",
                    script=[{"message": "x"}])
    assert used.value.details["reason"] == "already_used"
    assert outbox(lesson.repository, "req_c1")["state"] == "pending"
    assert outbox(lesson.repository, "req_c1")["payload"]["answer"] == "x"


def test_the_replacement_relationship_is_part_of_the_requests_identity(tmp_path):
    lesson = Lesson(tmp_path, [plan_turn])
    _returned_reply(lesson, "req_back_a", "Words A.")
    _returned_reply(lesson, "req_back_b", "Words B.")
    revision = lesson.read()["revision"]
    lesson.step("reply", {"text": "Words A."}, request_id="req_new", based_on_seq=revision, replaces="req_back_a",
                script=[{"message": "Sure."}])
    with pytest.raises(S.LessonError) as reused:
        lesson.step("reply", {"text": "Words A."}, request_id="req_new", based_on_seq=revision, replaces="req_back_b")
    assert reused.value.code == "request_reused"
    assert outbox(lesson.repository, "req_back_b")["payload"] == {"text": "Words B."}


def test_a_replacement_releases_only_its_own_lessons_predecessor_even_unchecked(tmp_path):
    """Defence in depth: the release itself checks the predecessor's lesson and action, so even a row admitted without
    the check (written here directly) releases nothing of another lesson."""

    lesson = Lesson(tmp_path, [plan_turn])
    _returned_reply(lesson, "req_mine")
    with lesson.repository.atomic():
        connection = lesson.repository.connection()
        inputs.insert(connection, request_id="req_foreign", lesson_id="les_other", action="reply", ref={},
                      based_on_seq=1, replaces=None, payload={"text": "Foreign words."}, input_hash="h",
                      admitted_by="run_x", created_at="2026-12-08T10:00:00Z")
        I.replace(connection, "req_foreign", lesson_id=lesson.lesson_id, action="reply", clock=None)
    assert outbox(lesson.repository, "req_foreign")["payload"] == {"text": "Foreign words."}
    assert outbox(lesson.repository, "req_foreign")["state"] == "pending"


# -- whole submissions -----------------------------------------------------------------------------------------------


def test_an_answer_with_the_same_text_but_other_thinking_is_returned_with_its_words_never_settled(tmp_path):
    lesson = Lesson(tmp_path, [check_turn(), {"message": "Right."}])
    ref = lesson.view["open_check"]["check_ref"]
    lesson.step("answer_check", {"check_ref": ref, "answer": "42", "thinking": "first explanation"},
                request_id="req_window_a")
    with pytest.raises(S.LessonError) as stale:
        lesson.step("answer_check", {"check_ref": ref, "answer": "42", "thinking": "a different proof"},
                    request_id="req_window_b")
    assert stale.value.code == "stale_check"
    row = outbox(lesson.repository, "req_window_b")
    assert row["state"] == "returned" and row["payload"]["thinking"] == "a different proof"
    with pytest.raises(S.LessonError) as other_tap:
        lesson.step("answer_check", {"check_ref": ref, "answer": "42", "thinking": "first explanation", "tap": 2},
                    request_id="req_window_c")
    assert other_tap.value.code == "stale_check"
    # The very same submission (a lost response from another window) is settled.
    same = lesson.step("answer_check", {"check_ref": ref, "answer": "42", "thinking": "first explanation"},
                       request_id="req_window_d")
    assert same["input"]["state"] == "settled"


def test_a_probe_answer_with_another_confidence_is_returned(tmp_path):
    inner = _Lesson(tmp_path, [probe_turn, {"message": "Thanks."}])
    inner.generate()
    inner.look()
    from learnloop.db.stores import lessons as store
    from learnloop.teacher import probes as PR
    from tests.teacher_fakes import clients

    with inner.repository.connection() as connection:
        ref = PR.probes(store.turns(connection, inner.lesson_id))[0].ref

    def send(rid, tap):
        return S.take_turn(inner.vault(), inner.repository, lesson_id=inner.lesson_id, action="answer_probe",
                           payload={"probe_ref": ref, "answer": "(1, 0)", "tap": tap}, clients=clients(inner.fake),
                           clock=inner.clock(), request_id=rid)

    send("req_pa", 3)
    with pytest.raises(S.LessonError) as stale:
        send("req_pb", 5)
    assert stale.value.code == "stale_probe" and outbox(inner.repository, "req_pb")["payload"]["tap"] == 5


# -- a discard drops the submission it saved ------------------------------------------------------------------------


def test_discarding_a_pending_answer_drops_its_saved_submission_only_while_it_is_still_that_requests(tmp_path):
    lesson = Lesson(tmp_path, [check_turn()])
    ref = lesson.view["open_check"]["check_ref"]
    with pytest.raises(S.LessonError):
        lesson.step("answer_check", {"check_ref": ref, "answer": "first"}, request_id="req_first",
                    teacher=Down(grading=True))
    with pytest.raises(S.LessonError):
        lesson.step("answer_check", {"check_ref": ref, "answer": "second"}, request_id="req_second",
                    teacher=Down(grading=True))
    state = S.load_state(lesson.repository, lesson.lesson_id)
    assert S.submission(lesson.repository, state, ref)["request_id"] == "req_second"
    I.release(lesson.repository, "req_first")  # not the saved one: it stays
    assert S.submission(lesson.repository, state, ref)["request_id"] == "req_second"
    I.release(lesson.repository, "req_second")
    assert S.submission(lesson.repository, state, ref) is None
    lesson.step("close", request_id="req_close")
    assert not [turn for turn in actions(lesson.repository, lesson.lesson_id) if turn == "check_answer"], (
        "a discarded answer was kept by the close")


# -- a call without an id keeps the saved submission's ownership ------------------------------------------------------


def test_a_call_without_an_id_that_sends_a_saved_answer_again_journals_the_request_that_saved_it(tmp_path):
    lesson = Lesson(tmp_path, [check_turn(), {"message": "Right."}])
    ref = lesson.view["open_check"]["check_ref"]
    with pytest.raises(S.LessonError):
        lesson.step("answer_check", {"check_ref": ref, "answer": "det(A - tI) = 0"}, request_id="req_saved",
                    teacher=Down(grading=True))
    lesson.step("answer_check", {"check_ref": ref, "answer": "det(A - tI) = 0"})  # an older caller, no id
    row = outbox(lesson.repository, "req_saved")
    assert row["state"] == "journaled", row["state"]
    assert turn_by_id(lesson.repository, lesson.lesson_id, row["result_turn_id"])["action"] == "check_answer"


# -- every close reason keeps the saved answer ------------------------------------------------------------------------


def test_a_teacher_close_keeps_an_earlier_saved_answer_unassessed_and_journals_its_request(tmp_path):
    lesson = Lesson(tmp_path, [check_turn()])
    ref = lesson.view["open_check"]["check_ref"]
    with pytest.raises(S.LessonError):
        lesson.step("answer_check", {"check_ref": ref, "answer": "det(A - tI) = 0"}, request_id="req_saved",
                    teacher=Down(grading=True))
    # A help reply; the teacher closes the lesson (goal reached), with the answer still saved and ungraded.
    view = lesson.step("reply", {"text": "Can we stop here?"}, request_id="req_help", script=[close_turn()])
    assert view["closed"] and view["close_reason"] == "goal_reached"
    row = outbox(lesson.repository, "req_saved")
    assert row["state"] == "journaled"
    kept = turn_by_id(lesson.repository, lesson.lesson_id, row["result_turn_id"])
    assert kept["action"] == "check_answer" and kept["payload"]["assessed"] is False
    assert kept["payload"]["unassessed_because"] == "goal_reached"
    assert S.submission(lesson.repository, S.load_state(lesson.repository, lesson.lesson_id), ref) is None


# -- two processes on one request id at once --------------------------------------------------------------------------


@pytest.mark.slow
def test_two_processes_overlapping_on_one_request_id_make_one_request_and_one_row(tmp_path):
    lesson = Lesson(tmp_path, [plan_turn])
    revision = lesson.view["revision"]
    log, release = tmp_path / "requests.log", tmp_path / "release"
    job = {"root": str(lesson.paths.root), "db": str(lesson.repository.sqlite_path), "lesson_id": lesson.lesson_id,
           "action": "reply", "payload": {"text": "Tell me more."}, "request_id": "req_same", "based_on_seq": revision,
           "log": str(log), "release": str(release)}
    first = start_child("step_held", name="A", marker=str(tmp_path / "A"), **job)
    wait_for_file(tmp_path / "A", first)
    # A holds the lesson lock in its teacher request, its input admitted; B sends the same id now.
    other = start_child("step_held", name="B", marker=str(tmp_path / "B"), **job)
    time.sleep(0.5)
    release.touch()
    a, b = child_result(first), child_result(other)
    assert a["input"]["state"] == "journaled"
    assert b["input"] == a["input"], "the second process was not answered from the first's row"
    assert log.read_text(encoding="utf-8").splitlines() == ["A:teacher_turn"], "one request id bought twice"
    assert actions(lesson.repository, lesson.lesson_id).count("learner_reply") == 1 and _rows(lesson.repository) == 1
