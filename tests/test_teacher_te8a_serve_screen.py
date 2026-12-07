"""Teacher v2 TE8a: a generated check a partial receipt committed is screened when it is served (spec_teacher_v2 §7.2
steps 3-4; ``teacher.delayed_generated``'s TE8a paragraph).

* The job writes the question and does not screen it; while it waits for its screen the check is neither missing nor
  served, however late.
* On its date the serving build asks for the screen; the job screens it against the lesson's journal as it stands and
  records the lesson's latest turn. The build serves it only while that turn is still the latest; a display after the
  screen sends it back to the job, which exposes it if the display gave it away, and claims it otherwise.
* Learner use with no desktop boundary (the phone alone) still gets the check screened and served.
* Everything the lesson displays is screened, the grader's feedback on its own checks included.
* Below the tag a written question whose job runs after its date is missing, as before.

Every model is a fake; no network.
"""

from __future__ import annotations

import pytest

from learnloop.clock import utc_now_iso
from learnloop.scheduling import lesson_delayed as LD
from learnloop.teacher import service as S
from tests.teacher_fakes import check_turn, close_turn, landed_turn
from learnloop.db.stores import lessons as store
from tests.teacher_te8a_helpers import (
    BEFORE, boundary, jobs_on_its_date, next_day, on_its_date, open_lesson, partials, serve_on_its_date,
)


#: The delayed check's answer (``teacher_te6_helpers.KEY``) in other words: no verbatim quote of the sealed question,
#: so the lesson's guard shows it, but it gives the answer away.
GIVES_IT_AWAY = "Kestrel heron: the vector stretched by four."


def _written(tmp_path, monkeypatch):
    """A generated check committed by a partial receipt, its question written while the lesson stays open."""

    lesson = open_lesson(tmp_path, monkeypatch, arm="generated")
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    boundary(lesson)
    lesson.run_jobs()
    check = lesson.check("n1")
    assert LD.ADMITTED in check.events and LD.READY not in check.events
    return lesson


def _latest_turn(lesson) -> int:
    return lesson.rows("SELECT MAX(seq) FROM lesson_turns WHERE lesson_id = ?", (lesson.lesson_id,))[0][0]


def _job(lesson) -> tuple:
    return lesson.rows("SELECT state FROM followup_generation_jobs WHERE kind = 'lesson_delayed'")[0]


def test_written_and_not_screened_until_its_date_and_never_missing_meanwhile(tmp_path, monkeypatch):
    lesson = _written(tmp_path, monkeypatch)
    assert _job(lesson) == ("done",)  # writing it was the job's whole run
    [entry] = partials(lesson)[0]["receipt"]["delayed_checks"]
    assert entry["source"] == "generated" and entry["state"] == LD.BEING_WRITTEN
    later = utc_now_iso(on_its_date(lesson, hours=24 * 30))
    assert LD.state(lesson.repository, lesson.check("n1"), due=entry["due"], now=later)["state"] == LD.BEING_WRITTEN
    # Before its date no build asks for the screen.
    lesson.run_jobs()
    assert LD.READY not in lesson.check("n1").events


def test_with_no_display_after_its_screen_the_check_is_served(tmp_path, monkeypatch):
    lesson = _written(tmp_path, monkeypatch)
    serve_on_its_date(lesson)
    assert _job(lesson) == ("queued",)
    jobs_on_its_date(lesson, hours=1)
    check = lesson.check("n1")
    assert LD.READY in check.events and LD.SERVED not in check.events
    assert check.events[LD.READY]["detail"]["screened_at_turn"] == _latest_turn(lesson)
    serve_on_its_date(lesson, hours=2)
    check = lesson.check("n1")
    assert LD.SERVED in check.events and check.item_id in lesson.vault().practice_items


def test_a_display_after_its_screen_sends_it_back_and_a_given_away_check_is_exposed_never_served(tmp_path,
                                                                                                monkeypatch):
    lesson = _written(tmp_path, monkeypatch)
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)
    assert LD.READY in lesson.check("n1").events
    lesson.act("reply", {"text": "Remind me?"}, turns=[{"message": f"Keep this in mind. {GIVES_IT_AWAY}"}])
    serve_on_its_date(lesson, hours=2)
    check = lesson.check("n1")
    assert LD.SERVED not in check.events and _job(lesson) == ("queued",)
    jobs_on_its_date(lesson, hours=3)
    check = lesson.check("n1")
    assert LD.EXPOSED in check.events and LD.SERVED not in check.events
    assert check.events[LD.EXPOSED]["reason"] in ("answer_shown", "restates_lesson", "same_as_lesson_check")
    assert check.events[LD.EXPOSED]["detail"]["screened_at_turn"] == _latest_turn(lesson)
    serve_on_its_date(lesson, hours=4)
    assert check.item_id not in lesson.vault().practice_items


def test_a_harmless_display_after_its_screen_is_screened_again_and_claimed_by_the_job(tmp_path, monkeypatch):
    lesson = _written(tmp_path, monkeypatch)
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)
    lesson.act("reply", {"text": "Mm."}, turns=[{"message": "A picture of a stretch, nothing more."}])
    serve_on_its_date(lesson, hours=2)
    assert LD.SERVED not in lesson.check("n1").events
    jobs_on_its_date(lesson, hours=3)
    check = lesson.check("n1")
    assert LD.SERVED in check.events and check.events[LD.SERVED]["detail"]["screened_at_turn"] == _latest_turn(lesson)
    assert check.item_id in lesson.vault().practice_items
    # A queued screen is never queued twice: one row per check, and a busy build leaves a queued one alone.
    assert len(lesson.rows("SELECT id FROM followup_generation_jobs WHERE kind = 'lesson_delayed'")) == 1


def test_a_busy_serve_path_queues_one_screen_per_check(tmp_path, monkeypatch):
    from learnloop.followup_serve import queue

    lesson = _written(tmp_path, monkeypatch)
    for hour in range(3):
        serve_on_its_date(lesson, hours=hour)
    assert lesson.rows("SELECT state, attempt_count FROM followup_generation_jobs WHERE kind = 'lesson_delayed'") == [
        ("queued", 0)]
    assert queue.screen_lesson_delayed_again(lesson.repository, lesson.lesson_id, "n1") is False


def test_phone_only_use_past_its_date_is_screened_and_served_without_a_receipt_or_boundary(tmp_path, monkeypatch):
    """The learner left the lesson open and uses only the phone; the desktop's worker keeps running. No desktop
    boundary runs and no other receipt is written: the serving build and the job alone screen and serve the check."""

    lesson = _written(tmp_path, monkeypatch)

    def no_boundary(*args, **kwargs):
        raise AssertionError("no desktop boundary runs")

    monkeypatch.setattr(S, "partial_receipts_at", no_boundary)
    serve_on_its_date(lesson, hours=24 * 5)
    jobs_on_its_date(lesson, hours=24 * 5 + 1)
    serve_on_its_date(lesson, hours=24 * 5 + 2)
    check = lesson.check("n1")
    assert LD.SERVED in check.events and check.item_id in lesson.vault().practice_items
    assert len(partials(lesson)) == 1


def test_feedback_on_an_inline_check_that_states_the_answer_exposes_the_delayed_check(tmp_path, monkeypatch):
    """The real path: the learner answers another node's inline check; its grader's feedback (shown beside the result)
    states the delayed check's answer, though the inline check's committed solution does not. The delayed check is
    exposed at its screen and never served."""

    from tests.teacher_fakes import TeacherFake

    lesson = _written(tmp_path, monkeypatch)
    real = TeacherFake.run_blind_grading_proposal

    def with_feedback(self, context):
        return real(self, context).model_copy(update={"feedback_md": f"Right. {GIVES_IT_AWAY}"})

    monkeypatch.setattr(TeacherFake, "run_blind_grading_proposal", with_feedback)
    lesson.act("reply", {"text": "Ask me one."}, turns=[check_turn("n2")])
    lesson.act("answer_check", {"answer": "The eigenvalues solve det(A - tI) = 0."}, turns=[{"message": "Good."}],
               right=True)
    with lesson.repository.connection() as connection:
        results = [t["payload"] for t in store.turns(connection, lesson.lesson_id) if t["action"] == "check_result"]
    assert results and GIVES_IT_AWAY in str(results[-1]["grader_feedback"])  # shown beside the result
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)
    serve_on_its_date(lesson, hours=2)
    check = lesson.check("n1")
    assert LD.EXPOSED in check.events and LD.SERVED not in check.events


def test_a_question_written_after_its_lesson_closed_is_still_screened_only_when_served(tmp_path, monkeypatch):
    """Committed by a partial receipt, the lesson then closed, the question written after: neither the close nor the
    job's write screens it (a closed lesson's journal no longer moves, and its serve reads all of it)."""

    lesson = open_lesson(tmp_path, monkeypatch, arm="generated")
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    boundary(lesson)
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    lesson.run_jobs()
    check = lesson.check("n1")
    assert LD.ADMITTED in check.events and LD.READY not in check.events
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)
    serve_on_its_date(lesson, hours=2)
    assert LD.SERVED in lesson.check("n1").events


@pytest.mark.parametrize("version", [BEFORE, "mvp-0.84"])
def test_below_the_tag_a_written_question_whose_job_runs_after_its_date_is_missing(tmp_path, monkeypatch, version):
    """TE6's reading below the open-lessons tag: the question was admitted after the close, its screen interrupted;
    the job's retry after the check's date records it missing, never screens it late."""

    from types import SimpleNamespace

    from learnloop.followup_run.jobs import process_next_job
    from learnloop.teacher import delayed_generated as DG

    lesson = open_lesson(tmp_path, monkeypatch, arm="generated", version=version)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    with monkeypatch.context() as patch:
        def interrupted(*args, **kwargs):
            raise RuntimeError("interrupted")

        patch.setattr(DG, "screen_and_commit", interrupted)
        # One run: it writes the question and is interrupted at its screen; its retry waits for a later run.
        process_next_job(lesson.vault(), lesson.repository, owner="test",
                         clients=SimpleNamespace(author=lesson.delayed_author), clock=lesson.clock())
    check = lesson.check("n1")
    assert LD.ADMITTED in check.events and LD.READY not in check.events
    [entry] = [e for e in lesson.receipt_entries() if e.get("node_id") == "n1"]
    next_day(lesson, 60)
    assert entry["due"] < utc_now_iso(lesson.clock())[:10]
    lesson.run_jobs()
    check = lesson.check("n1")
    # The date's refusal, never a screen run late (a screen's verdict records its receipt).
    assert LD.MISSING in check.events and LD.READY not in check.events
    assert "screen" not in check.events[LD.MISSING]["detail"]
