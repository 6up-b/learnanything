"""UX-115: a lesson the learner closes keeps an answer that was saved but never graded.

An answer to a lesson's check or quick question is saved before its grader is called (``_save_submission``). When the
grade fails (an outage, not the spending cap) the answer waits, saved and ungraded. Closing the lesson then (*Close
it* on Today, *Close the lesson* on the Lessons tab, *Stop the lesson*) used to close it with that answer kept nowhere
the transcript shows. Now the close keeps it as the learner's answer turn marked unassessed, once, in the close's
transaction, exactly as the budget close keeps a refused answer (``_keep_answer_unassessed``): no grade, no attempt, no
evidence, nothing else. With no saved answer a close writes what it wrote before. Fakes only; no model call.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest

from learnloop.clock import FrozenClock
from learnloop.db.stores import lessons as store
from learnloop.teacher import checks as CK
from learnloop.teacher import probes as PR
from learnloop.teacher import service as S
from learnloop.vault.loader import load_vault

from tests.helpers import NOW
from tests.reading_path_fixtures import call, context, table_counts
from tests.teacher_fakes import TeacherFake, build_teacher_vault, check_turn, clients, close_turn, plan_turn
from tests.teacher_te2_review_fixes_helpers import _served
from tests.ux_phase1_support import set_config

ANSWER = {"answer": "det(A - tI) = 0", "thinking": "the characteristic polynomial", "tap": 4}


def _grader_down(monkeypatch):
    def grade(*args, **kwargs):
        raise RuntimeError("the grader is unavailable")

    monkeypatch.setattr(CK, "grade_answer", grade)


class _Outage(TeacherFake):
    """The teacher's route fails (an outage while a Stop waits for its recap)."""

    def complete(self, request: Any) -> Any:
        if request.purpose == "teacher_turn":
            raise RuntimeError("the teacher is unavailable")
        return super().complete(request)


def _payloads(repository, lesson_id, action):
    with repository.connection() as connection:
        return [turn["payload"] for turn in store.turns(connection, lesson_id) if turn["action"] == action]


def _actions(repository, lesson_id):
    with repository.connection() as connection:
        return [(turn["actor"], turn["action"], turn["validation"]) for turn in store.turns(connection, lesson_id)]


def _check_lesson(tmp_path, monkeypatch, *, save_answer: bool = True):
    """A lesson with its check open and, unless ``save_answer`` is false, an answer saved whose grade failed."""

    paths, repository = build_teacher_vault(tmp_path / "vault")
    fake = TeacherFake([plan_turn, check_turn()])
    view = S.open_lesson(load_vault(paths.root), repository, entry="learning_object", learning_object_ids=["lo_eigen"],
                         clients=clients(fake), clock=FrozenClock(NOW))
    lesson_id = view["lesson_id"]
    view = S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="reply",
                       payload={"text": "and?"}, clients=clients(fake), clock=FrozenClock(NOW + timedelta(minutes=1)))
    check_ref = view["open_check"]["check_ref"]
    if save_answer:
        _grader_down(monkeypatch)
        with pytest.raises(S.LessonError) as failed:
            S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="answer_check",
                        payload=ANSWER, clients=clients(fake), clock=FrozenClock(NOW + timedelta(minutes=2)))
        assert failed.value.code == "grading_unavailable"
        state = S.load_state(repository, lesson_id)
        assert S.submission(repository, state, check_ref)["answer"] == ANSWER["answer"]
    return paths, repository, fake, lesson_id, check_ref


def _close(paths, repository, fake, lesson_id, action="close", minute=3):
    return S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action=action, payload={},
                       clients=clients(fake), clock=FrozenClock(NOW + timedelta(minutes=minute)))


def _assert_kept_check_answer(repository, lesson_id, check_ref, because="learner_stop"):
    (kept,) = _payloads(repository, lesson_id, "check_answer")
    assert kept["check_ref"] == check_ref and kept["answer"] == ANSWER["answer"]
    assert kept["thinking"] == ANSWER["thinking"] and kept["tap"] == ANSWER["tap"]
    assert kept["assessed"] is False and kept["unassessed_because"] == because
    # No grade, no attempt, no evidence; the saved submission is gone (the transcript holds the words now).
    assert _payloads(repository, lesson_id, "check_result") == []
    with repository.connection() as connection:
        assert connection.execute("SELECT COUNT(*) FROM practice_attempts").fetchone()[0] == 0
    state = S.load_state(repository, lesson_id)
    assert state.closed and S.submission(repository, state, check_ref) is None


def test_close_it_keeps_a_saved_ungraded_check_answer_unassessed(tmp_path, monkeypatch):
    paths, repository, fake, lesson_id, check_ref = _check_lesson(tmp_path, monkeypatch)
    view = _close(paths, repository, fake, lesson_id)
    assert view["closed"] and view["close_reason"] == "learner_stop"
    _assert_kept_check_answer(repository, lesson_id, check_ref)
    # The closed lesson's review shows it, with the note the budget close's answer has.
    shown = [entry for entry in view["feed"] if entry.get("kind") == "learner" and entry.get("text") == ANSWER["answer"]]
    assert shown and shown[0]["note"] == S.UNASSESSED_NOTE


def test_close_from_today_or_the_lessons_tab_keeps_it_through_the_sidecar(tmp_path, monkeypatch):
    """Today's *Close it* and the Lessons tab's *Close the lesson* send ``lesson.turn`` ``close``."""

    paths, repository, _fake, lesson_id, check_ref = _check_lesson(tmp_path, monkeypatch)
    ctx = context(paths.root)
    view = call(ctx, "lesson.turn", {"action": "close", "lesson_id": lesson_id})
    assert view["closed"]
    _assert_kept_check_answer(repository, lesson_id, check_ref)


def test_close_with_lessons_switched_off_keeps_it(tmp_path, monkeypatch):
    """UX-112's read-only lesson: with lessons off, *Close the lesson* is the lesson's own close."""

    paths, repository, _fake, lesson_id, check_ref = _check_lesson(tmp_path, monkeypatch)
    set_config(paths.root, {("teacher", "enabled"): False})
    ctx = context(paths.root)
    view = call(ctx, "lesson.turn", {"action": "close", "lesson_id": lesson_id})
    assert view["closed"]
    _assert_kept_check_answer(repository, lesson_id, check_ref)


@pytest.mark.parametrize("teacher", ["closes_with_a_recap", "pauses", "unavailable"])
def test_stop_keeps_it_whatever_ends_the_lesson(tmp_path, monkeypatch, teacher):
    """*Stop the lesson*: the teacher's recap turn closes it (with its own reason), or the close follows the turn, or
    the teacher is unavailable and the lesson closes without a recap."""

    paths, repository, fake, lesson_id, check_ref = _check_lesson(tmp_path, monkeypatch)
    if teacher == "closes_with_a_recap":
        fake.turns = [close_turn()]
    elif teacher == "unavailable":
        fake = _Outage([])
    view = _close(paths, repository, fake, lesson_id, action="stop")
    assert view["closed"]
    _assert_kept_check_answer(repository, lesson_id, check_ref, because=view["close_reason"])


def test_a_saved_probe_answer_is_kept_unassessed_and_the_probe_retires_as_with_the_budget_close(tmp_path, monkeypatch):
    lesson, probe = _served(tmp_path)
    _grader_down(monkeypatch)
    with pytest.raises(S.LessonError) as failed:
        lesson.act("answer_probe", {"answer": "(1, 0) by three", "tap": 3})
    assert failed.value.code == "grading_unavailable"
    view = lesson.act("close")
    assert view["closed"] and view["close_reason"] == "learner_stop"
    (kept,) = _payloads(lesson.repository, lesson.lesson_id, PR.ANSWER)
    assert kept["probe_ref"] == probe.ref and kept["answer"] == "(1, 0) by three" and kept["tap"] == 3
    assert kept["assessed"] is False and kept["unassessed_because"] == "learner_stop"
    assert _payloads(lesson.repository, lesson.lesson_id, PR.RESULT) == []
    assert lesson.rows("SELECT COUNT(*) FROM practice_attempts WHERE id = ?", (probe.attempt_id,)) == [(0,)]
    assert [p.status for p in PR.probes(S.load_state(lesson.repository, lesson.lesson_id).turns)] == ["retired"]


def test_stop_keeps_a_saved_probe_answer(tmp_path, monkeypatch):
    lesson, probe = _served(tmp_path)
    _grader_down(monkeypatch)
    with pytest.raises(S.LessonError):
        lesson.act("answer_probe", {"answer": "(1, 0) by three", "tap": 3})
    view = lesson.act("stop", turns=[close_turn()])
    assert view["closed"]
    (kept,) = _payloads(lesson.repository, lesson.lesson_id, PR.ANSWER)
    assert kept["probe_ref"] == probe.ref and kept["assessed"] is False


def test_the_answer_is_kept_once(tmp_path, monkeypatch):
    """A turn already recording that exact text (an earlier build wrote it before grading) is that answer."""

    paths, repository, fake, lesson_id, check_ref = _check_lesson(tmp_path, monkeypatch)
    state = S.load_state(repository, lesson_id)
    with repository.atomic():
        S._keep_answer_unassessed(repository, state, action="check_answer", key="check_ref", ref=check_ref,
                                  refs={"item": state.open_check["item_id"]},
                                  answer={k: ANSWER[k] for k in ("answer", "thinking", "tap")}, because="budget",
                                  clock=FrozenClock(NOW + timedelta(minutes=2, seconds=30)))
    _close(paths, repository, fake, lesson_id)
    _close(paths, repository, fake, lesson_id, minute=4)
    assert len(_payloads(repository, lesson_id, "check_answer")) == 1


def _closed_run(tmp_path, monkeypatch, *, saved: bool):
    """A lesson whose answer was submitted and whose grade failed, closed by the learner: with its saved submission
    (``saved``), or with that submission discarded first (the same lesson with no saved answer: the close's baseline),
    through the repository's own discard."""

    paths, repository, fake, lesson_id, check_ref = _check_lesson(tmp_path, monkeypatch)
    if not saved:
        repository.discard_model_checkpoint(f"{S.SUBMISSION_PURPOSE}:{lesson_id}:{check_ref}")
        assert S.submission(repository, S.load_state(repository, lesson_id), check_ref) is None
    before = table_counts(repository)
    _close(paths, repository, fake, lesson_id)
    return before, table_counts(repository), _actions(repository, lesson_id)


def test_with_no_saved_answer_a_close_writes_no_answer_and_touches_no_checkpoint(tmp_path, monkeypatch):
    before, after, actions = _closed_run(tmp_path, monkeypatch, saved=False)
    assert ("learner", "check_answer", "ok") not in actions
    assert after["model_work_checkpoints"] == before["model_work_checkpoints"]
    # The close's own writes, in order: the learner's stop, then the close (nothing between them).
    stop = actions.index(("learner", "learner_stop", "ok"))
    assert actions[stop + 1:] == [("code", "close", "ok")]


def test_with_a_saved_answer_the_only_difference_is_the_unassessed_turn(tmp_path, monkeypatch):
    """Against the same close with no saved answer, everything else a close writes (its checks, receipt, reveals,
    episodes, the lesson row) is the same: only the unassessed turn (its row and its payload's row) is added, and the
    saved submission is gone either way."""

    _before, without, actions_without = _closed_run(tmp_path / "without", monkeypatch, saved=False)
    _before, kept, actions_kept = _closed_run(tmp_path / "kept", monkeypatch, saved=True)
    changed = {name: (without[name], kept[name]) for name in kept if kept[name] != without.get(name)}
    assert changed == {"lesson_turns": (without["lesson_turns"], without["lesson_turns"] + 1),
                       "lesson_turn_payloads": (without["lesson_turn_payloads"],
                                                without["lesson_turn_payloads"] + 1)}
    stop = actions_kept.index(("learner", "learner_stop", "ok"))
    assert actions_kept[stop + 1] == ("learner", "check_answer", "ok")
    assert actions_kept[:stop + 1] + actions_kept[stop + 2:] == actions_without
