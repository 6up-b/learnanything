"""Every lesson step's admission screens and publishes the vault's due generated delayed checks before its first
write: a written check is screened and published, one its screen rejects is recorded exposed, a failing file write
leaves the check claimed and the step goes on, an unfinished one is left to its job, a crash between claim and file is
repaired before the next turn, a check whose lesson moved after its screen is screened again first, and a check of
another lesson is drained too. Every model is a fake; no network."""

from __future__ import annotations

from datetime import date

import pytest

from learnloop.scheduling import lesson_delayed as LD
from learnloop.teacher import service as S
from tests.teacher_fakes import TeacherFake, clients, landed_turn, plan_turn
from tests.teacher_te2_probes_helpers import T0
from tests.teacher_te8a_helpers import boundary, jobs_on_its_date, open_lesson, partial_due, serve_on_its_date

#: The check's answer in other words (``teacher_te6_helpers.KEY``): it gives the answer away without quoting it.
GIVES_IT_AWAY = "Kestrel heron: the vector stretched by four."


class Crash(BaseException):
    """The process dying at that point (nothing after it runs, no handler takes it)."""


def _written(tmp_path, monkeypatch):
    """A generated check a partial receipt committed, its question written, the lesson still open."""

    lesson = open_lesson(tmp_path, monkeypatch, arm="generated")
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    boundary(lesson)
    lesson.run_jobs()
    check = lesson.check("n1")
    assert LD.ADMITTED in check.events and LD.READY not in check.events
    return lesson


def _to_its_date(lesson) -> None:
    """The lesson's own clock (its steps') moved to the check's date."""

    lesson.days = (date.fromisoformat(partial_due(lesson)) - T0.date()).days


def _latest_turn(lesson) -> int:
    return lesson.rows("SELECT MAX(seq) FROM lesson_turns WHERE lesson_id = ?", (lesson.lesson_id,))[0][0]


def _screens(lesson) -> list[tuple[int, str]]:
    return lesson.rows("SELECT turn_seq, verdict FROM lesson_delayed_screens WHERE lesson_id = ? ORDER BY turn_seq",
                       (lesson.lesson_id,))


def _published(lesson) -> bool:
    return lesson.check("n1").item_id in lesson.vault().practice_items


def test_a_written_check_is_screened_and_published_at_the_next_admission_before_its_first_write(tmp_path,
                                                                                               monkeypatch):
    lesson = _written(tmp_path, monkeypatch)
    before = _latest_turn(lesson)
    _to_its_date(lesson)
    lesson.act("reply", {"text": "Go on."}, turns=[{"message": "Here is the next piece."}])
    check = lesson.check("n1")
    assert LD.SERVED in check.events and _published(lesson)
    # Screened and claimed at the turn the lesson stood at before this step wrote anything.
    assert _screens(lesson) == [(before, "passed")]
    assert check.events[LD.SERVED]["detail"]["screened_at_turn"] == before
    assert _latest_turn(lesson) > before


def test_a_check_its_screen_rejects_is_recorded_exposed_and_the_step_goes_on(tmp_path, monkeypatch):
    lesson = _written(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Remind me?"}, turns=[{"message": f"Keep this in mind. {GIVES_IT_AWAY}"}])
    _to_its_date(lesson)
    view = lesson.act("reply", {"text": "Go on."}, turns=[{"message": "Here is the next piece."}])
    check = lesson.check("n1")
    assert LD.EXPOSED in check.events and LD.SERVED not in check.events and not _published(lesson)
    assert view["lesson_id"] == lesson.lesson_id


def test_a_failing_file_write_leaves_the_check_claimed_and_the_step_goes_on(tmp_path, monkeypatch):
    from learnloop.followup_serve import publish
    from learnloop.scheduling import lesson_delayed_serve as LDS

    lesson = _written(tmp_path, monkeypatch)
    before = _latest_turn(lesson)
    _to_its_date(lesson)

    def lost(*args, **kwargs):
        raise OSError("the disk went away")

    with monkeypatch.context() as patch:
        patch.setattr(publish, "write_parked_file", lost)
        lesson.act("reply", {"text": "Go on."}, turns=[{"message": "Here is the next piece."}])
    check = lesson.check("n1")
    assert LD.SERVED in check.events and LD.EXPOSED not in check.events and not _published(lesson)
    assert _latest_turn(lesson) > before  # the step went on
    # Its lesson went on after the claim, so the next drain never publishes it (the claimed-check rule).
    lesson.act("reply", {"text": "And?"}, turns=[{"message": "One more piece."}])
    check = lesson.check("n1")
    assert check.events[LD.EXPOSED]["reason"] == LDS.SHOWN_BEFORE_PUBLICATION and not _published(lesson)


def test_a_crash_between_claim_and_file_is_repaired_before_the_next_turn(tmp_path, monkeypatch):
    from learnloop.followup_serve import publish

    lesson = _written(tmp_path, monkeypatch)
    before = _latest_turn(lesson)
    _to_its_date(lesson)

    def dies(*args, **kwargs):
        raise Crash()

    with monkeypatch.context() as patch:
        patch.setattr(publish, "write_parked_file", dies)
        with pytest.raises(Crash):
            lesson.act("reply", {"text": "Go on."}, turns=[{"message": "Here is the next piece."}])
    check = lesson.check("n1")
    assert LD.SERVED in check.events and not _published(lesson)
    assert _latest_turn(lesson) == before  # the step died before its first write
    lesson.act("reply", {"text": "Go on."}, turns=[{"message": "Here is the next piece."}])
    check = lesson.check("n1")
    assert _published(lesson) and LD.EXPOSED not in check.events


def test_an_unfinished_check_is_left_to_its_job(tmp_path, monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch, arm="generated")
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    boundary(lesson)  # committed; its job has not written the question
    _to_its_date(lesson)
    lesson.act("reply", {"text": "Go on."}, turns=[{"message": "Here is the next piece."}])
    check = lesson.check("n1")
    assert check.item_id is None and check.recorded_state()[0] == LD.BEING_WRITTEN
    assert lesson.rows("SELECT state FROM followup_generation_jobs WHERE kind = 'lesson_delayed'") == [("queued",)]


def test_a_check_whose_lesson_moved_after_its_screen_is_screened_again_before_publication(tmp_path, monkeypatch):
    lesson = _written(tmp_path, monkeypatch)
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)  # screened at serve, passed, not yet claimed
    first = _latest_turn(lesson)
    assert _screens(lesson) == [(first, "passed")] and not _published(lesson)
    # Before its date by the lesson's own clock: the step's admission does not publish it, and its turn moves.
    lesson.act("reply", {"text": "Mm."}, turns=[{"message": "A picture of a stretch, nothing more."}])
    moved = _latest_turn(lesson)
    assert moved > first and not _published(lesson)
    _to_its_date(lesson)
    lesson.act("reply", {"text": "Go on."}, turns=[{"message": "Here is the next piece."}])
    check = lesson.check("n1")
    assert _screens(lesson) == [(first, "passed"), (moved, "passed")]
    assert _published(lesson) and check.events[LD.SERVED]["detail"]["screened_at_turn"] == moved


def test_another_lessons_admission_drains_the_check(tmp_path, monkeypatch):
    lesson = _written(tmp_path, monkeypatch)
    _to_its_date(lesson)
    other = S.open_lesson(lesson.vault(), lesson.repository, entry="learning_object", learning_object_ids=["lo_det"],
                          clients=clients(TeacherFake([plan_turn])), clock=lesson.clock())
    assert other["lesson_id"] != lesson.lesson_id
    assert LD.SERVED in lesson.check("n1").events and _published(lesson)


def test_the_screen_job_waits_beside_a_running_step(tmp_path, monkeypatch):
    """The worker's screen at serve takes the lesson lock shared without waiting: beside a step it screens nothing and
    is put back to wait, its run given back."""

    from tests.lesson_steps_ls6a_helpers import step_held

    lesson = _written(tmp_path, monkeypatch)
    serve_on_its_date(lesson)  # queues the screen
    attempts = lesson.rows("SELECT attempt_count FROM followup_generation_jobs WHERE kind = 'lesson_delayed'")
    with step_held(lesson.repository):
        outcomes = jobs_on_its_date(lesson, hours=1)
    assert [outcome.state for outcome in outcomes] == ["parked"]
    assert LD.READY not in lesson.check("n1").events and _screens(lesson) == []
    assert lesson.rows("SELECT state, last_error, attempt_count FROM followup_generation_jobs "
                       "WHERE kind = 'lesson_delayed'") == [("queued", "lesson_step_running", attempts[0][0])]


def test_one_check_that_cannot_be_drained_never_stops_the_others(tmp_path, monkeypatch):
    """The drain's loop: a check whose attempt raises (its content unreadable for the moment) is left as it was and
    named with its failure's kind; the next check is still attempted."""

    from dataclasses import replace

    from learnloop.teacher import delayed_drain as DD

    lesson = _written(tmp_path, monkeypatch)
    check = lesson.check("n1")
    other = replace(check, node_id="n2", events={event: {**row, "item_id": "pi_other_written"}
                                                 for event, row in check.events.items()})
    monkeypatch.setattr(LD, "checks", lambda repository, *args: {("a",): check, ("b",): other})

    def screen(items, repository, current, **kwargs):
        if current.item_id == check.item_id:
            raise OSError("the check's content could not be read")
        return LD.MISSING  # the other's screen decides it

    monkeypatch.setattr(DD, "screen_due_now", screen)
    _to_its_date(lesson)
    outcome = DD.drain_due(lesson.vault(), lesson.repository, clock=lesson.clock())
    assert outcome.failed == [(check.item_id, "OSError")] and outcome.rejected == ["pi_other_written"]
    assert lesson.rows("SELECT COUNT(*) FROM lesson_delayed_checks WHERE event = 'served'") == [(0,)]
