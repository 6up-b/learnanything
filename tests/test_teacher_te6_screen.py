"""Teacher TE6: the screen of a generated delayed check records ``uncertain`` where its lexical stand-in cannot
establish that the question is independent of what the lesson showed (spec_teacher_v2 §7.2 step 3).

The stand-in (``tutor_qa.span_answer_overlap``) cannot measure a one-token answer without a digit pair ("No", "0"),
and word-pair overlap cannot see a worked example restated in other words around the same object. An uncertain
question is never a cold measurement: the check is ``missing`` with reason ``screen_uncertain``, the question stays
sealed for good, and its receipt says ``uncertain``, never ``passed``. No number decides it: the first is the stand-in's own
domain, the second an object (a bracketed numeric literal) the question shares with the lesson.
"""

from __future__ import annotations

import pytest

from learnloop.scheduling import lesson_delayed as LD
from tests.teacher_fakes import close_turn, landed_turn, plan_turn
from tests.teacher_te6_helpers import DelayedAuthor, DelayedLesson, force_arm, is_sealed


class TitledAuthor(DelayedAuthor):
    """Writes each queued question under the LO's title, as the live author grounds a question in its target."""

    def run_followup_probe_authoring(self, context):
        if self.answers and "prompt" in self.answers[0]:
            self.answers[0] = {**self.answers[0],
                               "prompt": f"On {context.learning_object_title}: {self.answers[0]['prompt']}"}
        return super().run_followup_probe_authoring(context)


@pytest.mark.parametrize(("shown", "answer"), [
    # A one-word key the lesson stated outright.
    ("A rotation by a quarter turn has no real eigenvector: no.",
     {"prompt": "Does turning the plane a quarter turn keep any real eigenvector direction? Yes or no.",
      "key": "No"}),
    # A one-digit key: the eigenvalue the lesson's worked example stated.
    ("Worked example: the projection [[1,0],[0,0]] sends (0, 1) to zero, so its eigenvalue there is 0.",
     {"prompt": "Which eigenvalue does the matrix that keeps x and drops y give the vertical direction?",
      "key": "0"}),
    # The lesson's worked example, restated in other words around the same matrix.
    ("Worked example: Find the eigenvalues of [[2,0],[0,5]] using the characteristic polynomial. They are 2 and 5.",
     {"prompt": "[[2,0],[0,5]] scales two directions; by which two factors?",
      "key": "two and five, the entries on the diagonal of this triangular matrix"}),
])
def test_where_the_stand_in_cannot_establish_independence_the_screen_is_uncertain(tmp_path, monkeypatch, shown,
                                                                                 answer):
    force_arm(monkeypatch, "generated")
    lesson = DelayedLesson(tmp_path, [plan_turn], author=TitledAuthor(answer))
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.act("reply", {"text": "show me one"}, turns=[{"message": shown}])
    outcomes = lesson.run_jobs()
    item_id = lesson.check().item_id
    assert item_id, (outcomes, {k: v["reason"] for k, v in lesson.check().events.items()})
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    check = lesson.check()
    assert LD.READY not in check.events
    assert check.events[LD.MISSING]["reason"] == "screen_uncertain"
    assert check.events[LD.MISSING]["detail"]["screen"]["verdict"] == "uncertain"
    assert is_sealed(lesson, item_id)


def test_a_question_on_fresh_objects_with_a_measurable_key_still_passes(tmp_path, monkeypatch):
    force_arm(monkeypatch, "generated")
    lesson = DelayedLesson(tmp_path, [plan_turn])
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.act("reply", {"text": "show me one"}, turns=[{"message": "Worked example: [[2,0],[0,5]] has 2 and 5."}])
    lesson.run_jobs()
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    check = lesson.check()
    assert LD.READY in check.events and check.events[LD.READY]["detail"]["screen"]["verdict"] == "passed"


def test_an_uncertain_check_is_in_the_lesson_view_as_missing_with_its_reason(tmp_path, monkeypatch):
    """The view never lists an uncertain check as a cold check to come: its state and reason travel to the screen
    (``LessonView``'s renderer turns them into plain words)."""

    force_arm(monkeypatch, "generated")
    answer = {"prompt": "Which eigenvalue does the matrix that keeps x and drops y give the vertical direction?",
              "key": "0"}
    lesson = DelayedLesson(tmp_path, [plan_turn], author=TitledAuthor(answer))
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.run_jobs()
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    view = lesson.look()
    [close] = [entry for entry in view["feed"] if entry.get("kind") == "close"]
    [retention] = [c for c in close["delayed_checks"] if c["purpose"] == "retention"]
    assert retention["state"] == LD.MISSING and retention["reason"] == "screen_uncertain"
    assert "due" in retention
