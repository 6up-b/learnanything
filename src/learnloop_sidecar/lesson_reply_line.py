"""The practice screen's "a new lesson reply covers this" line, and the server sentences it rewords.

When lesson replies the learner has not had on screen are, on their own, enough to make an answer on the served item
count as practice, the screen says so before the answer, with no button and naming no lesson: the question is already
on screen, and a way to the lesson from here would run the lesson's writing view. Only "sufficient alone" is shown
(``attempts.lesson_priming.sufficient_alone``): a decision that also leans on a tutor display still waiting for the
Decider, or on a routine display about to lapse, could reverse before Submit, but lesson rows never lapse and are never
judged, so the line stays true until the item's next attempt.

Nothing appears:

* for a lesson the goal lens holds (the line would point at a topic a begun check covers);
* on a screen that is not ordinary practice or a Check once made practice: an item an assessment holds (an exam item, a
  lesson's delayed check), teach-back, the day's randomized check (answered with no help), or a check on your own
  still taken on your own (a cold Check once, a cold follow-up still open);
* when the lesson rows are only part of what makes the item practice: today's words stand then, since the tutor part of
  "you've seen this answer" is true and the screen does not split a joint cause.

The read writes nothing: no claim, no administration, no served record.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from learnloop.attempts import lesson_priming
from learnloop.attempts.reveal_ledger import serving_draft
from learnloop.clock import utc_now_iso
from learnloop.db.stores import lessons as lesson_store


def _held(vault: Any, repository: Any, lesson_ids: tuple[str, ...]) -> bool:
    """Whether the goal lens holds any of the lessons now (as Today's list would name them)."""

    from learnloop.curriculum import goal_lens as GL
    from learnloop_sidecar.handlers.goal_lens import protection_now

    with repository.connection() as connection:
        lessons = [lesson_store.lesson(connection, lesson_id) for lesson_id in lesson_ids]
    summaries = []
    for lesson in lessons:
        if lesson is None:
            continue
        los = list(lesson.get("learning_object_ids") or [])
        titles = [vault.learning_objects[lo].title for lo in los if lo in vault.learning_objects]
        summaries.append({"learning_object_ids": los, "title": ", ".join(titles) or str(lesson.get("goal_text") or ""),
                          "goal": lesson.get("goal_text")})
    if not summaries:
        return False
    protection, _next_due = protection_now(vault, repository)
    return any(row.get("held") for row in GL.protect_lessons(summaries, protection))


def covered_by_new_replies(vault: Any, repository: Any, practice_item_id: str, *, session_id: str | None,
                           at: str | None = None) -> bool:
    """Whether unopened lesson replies alone make an answer on the item practice now, and no lesson among them is held.
    The screen-kind exclusions are the caller's (:func:`excluded`)."""

    from learnloop import serve_eligibility

    item = vault.practice_items.get(practice_item_id)
    if item is None:
        return False
    learning_object = vault.learning_object_for_item(item)
    inputs = serve_eligibility.gather(
        repository, practice_item_id=practice_item_id,
        learning_object_id=learning_object.id if learning_object is not None else None, at=at or utc_now_iso(),
        draft=serving_draft(repository, session_id))
    lessons = lesson_priming.sufficient_alone(repository, inputs)
    return bool(lessons) and not _held(vault, repository, lessons)


def excluded(item: Any, *, assessment_hold: Any, intent_check: Mapping[str, Any] | None, cold_followup: bool,
             no_help: bool) -> bool:
    """Whether this screen is not one the line belongs on (module docstring)."""

    return bool(assessment_hold is not None or getattr(item, "practice_mode", None) == "teach_back" or no_help
                or cold_followup or (intent_check is not None and intent_check.get("cold")))


__all__ = ["covered_by_new_replies", "excluded"]
