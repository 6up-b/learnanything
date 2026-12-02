"""Teacher TE6: a generated delayed check's lifecycle is shown from one current reader (being written, ready,
answered, missing, exposed), never its question, and an exposure is recorded at the worker's boundary, so the lesson
view, the delivery reader and the router's population stop treating an exposed check as pending without a door."""

from __future__ import annotations

from datetime import timedelta

from learnloop.clock import FrozenClock, parse_utc
from learnloop.daily_plan import check_delivery as CD
from learnloop.scheduling import lesson_delayed as LD
from tests.teacher_fakes import close_turn, landed_turn, plan_turn
from tests.teacher_te6_helpers import KEY, QUESTION, DelayedLesson, force_arm


def _closed_before_writing(tmp_path, monkeypatch):
    force_arm(monkeypatch, "generated")
    lesson = DelayedLesson(tmp_path, [plan_turn])
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    return lesson


def _view_checks(lesson):
    view = lesson.look()
    [close] = [entry for entry in view["feed"] if entry.get("kind") == "close"]
    return view, close["delayed_checks"]


def test_the_lesson_view_shows_each_check_from_the_current_reader(tmp_path, monkeypatch):
    lesson = _closed_before_writing(tmp_path, monkeypatch)
    view, shown = _view_checks(lesson)
    [retention] = [c for c in shown if c["purpose"] == "retention"]
    assert retention["state"] == LD.BEING_WRITTEN and retention["due"]
    lesson.run_jobs()
    view, shown = _view_checks(lesson)
    [retention] = [c for c in shown if c["purpose"] == "retention"]
    assert retention["state"] == LD.READY
    assert QUESTION not in str(view) and KEY not in str(view)


def test_an_exposure_is_recorded_by_the_worker_and_delivery_stops_counting_it_pending(tmp_path, monkeypatch):
    from learnloop.attempts.reveal_ledger import record_reveal_strict

    lesson = _closed_before_writing(tmp_path, monkeypatch)
    lesson.run_jobs()
    check = lesson.check()
    due = FrozenClock(parse_utc(f"{check.due}T12:00:00Z"))
    record_reveal_strict(lesson.repository, practice_item_id="pi_eig_1", source_kind="tutor_answer", amount=1.0,
                         learning_object_id="lo_eigen", basis="test", clock=FrozenClock(due.now() - timedelta(days=1)))
    # On its date the lesson view shows it exposed at once (the current reader), with no door reached.
    lesson.days = (due.now() - lesson.clock().now()).days + 1
    _view, shown = _view_checks(lesson)
    assert [c["state"] for c in shown if c["purpose"] == "retention"] == [LD.EXPOSED]
    assert LD.EXPOSED not in lesson.check().events
    # The worker, the delayed checks' own writer, records it and withdraws the question.
    lesson.run_jobs()
    assert lesson.check().events[LD.EXPOSED]["reason"] == "answer_shown_since"
    after = (due.now() + timedelta(days=1)).isoformat().replace("+00:00", "Z")
    trials = [t for t in CD.classify(lesson.repository, as_of=after) if t.regime == CD.GENERATED_REGIME]
    assert [t.outcome for t in trials] == [CD.FAILURE]
