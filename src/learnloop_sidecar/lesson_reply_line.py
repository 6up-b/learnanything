"""The practice screen's "a new lesson reply covers this" line, and the server sentences it rewords.

When lesson replies the learner has not had on screen are, on their own, enough to make an answer on the served item
count as practice, the screen says so before the answer, with no button and naming no lesson: the question is already
on screen, and a way to the lesson from here would run the lesson's writing view. Only "sufficient alone" is shown
(``attempts.lesson_priming.sufficient_alone``): a decision that also leans on a tutor display still waiting for the
Decider, or on a routine display about to lapse, could reverse before Submit, but lesson rows never lapse and are never
judged, so the line stays true until the item's next attempt.

Nothing appears:

* while an inline check is being taken (the goal lens may hold the reply's lesson, and working out which lessons it
  holds is too costly for an optional label);
* on a screen that is not ordinary practice or a Check once made practice: an item an assessment holds (an exam item, a
  lesson's delayed check), teach-back, the day's randomized check (answered with no help), or a check on your own
  still taken on your own (a cold Check once, a cold follow-up still open);
* when the lesson rows are only part of what makes the item practice: today's words stand then, since the tutor part of
  "you've seen this answer" is true and the screen does not split a joint cause.

The read writes nothing: no claim, no administration, no served record.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

from learnloop.attempts import lesson_priming
from learnloop.attempts.reveal_ledger import serving_draft
from learnloop.clock import utc_now_iso

LOG = logging.getLogger(__name__)


def a_check_is_open(repository: Any) -> bool:
    """Whether an inline check is being taken now. The goal lens holds a lesson only for the topic of a check whose
    administration is open; with none open nothing is held. With one open, working out which lessons it holds means
    rebuilding the whole serving view, too much for an optional label, so the label is simply not said meanwhile."""

    from learnloop.db.stores import check_administrations as store

    with repository.connection() as connection:
        return bool(store.open_commitments(connection))


def _lesson_rows_since_last_attempt(repository: Any, practice_item_id: str) -> bool:
    """A cheap first look: does the item have any lesson display since its last attempt? Most serves have none, and
    then nothing more is read."""

    with repository.connection() as connection:
        return connection.execute(
            "SELECT 1 FROM reveal_events WHERE practice_item_id = ? AND basis LIKE 'lesson:%' AND created_at > "
            "COALESCE((SELECT MAX(created_at) FROM practice_attempts WHERE practice_item_id = ?), '') LIMIT 1",
            (practice_item_id, practice_item_id)).fetchone() is not None


def _inputs(vault: Any, repository: Any, practice_item_id: str, *, session_id: str | None, at: str) -> Any:
    from learnloop import serve_eligibility

    item = vault.practice_items[practice_item_id]
    learning_object = vault.learning_object_for_item(item)
    return serve_eligibility.gather(
        repository, practice_item_id=practice_item_id,
        learning_object_id=learning_object.id if learning_object is not None else None, at=at,
        draft=serving_draft(repository, session_id))


def covered_by_new_replies(vault: Any, repository: Any, practice_item_id: str, *, session_id: str | None,
                           at: str | None = None) -> bool:
    """Whether unopened lesson replies alone make an answer on the item practice now, with no check open that could
    hold their lesson. The screen-kind exclusions are the caller's (:func:`excluded`). Any failure says no: the line is
    optional and must never cost the serve that carries it."""

    try:
        if practice_item_id not in vault.practice_items or not _lesson_rows_since_last_attempt(
                repository, practice_item_id) or a_check_is_open(repository):
            return False
        inputs = _inputs(vault, repository, practice_item_id, session_id=session_id, at=at or utc_now_iso())
        return bool(lesson_priming.sufficient_alone(repository, inputs))
    except Exception:  # noqa: BLE001 - see above
        LOG.warning("lesson reply line not read for %s", practice_item_id, exc_info=True)
        return False


def excluded(item: Any, *, assessment_hold: Any, intent_check: Mapping[str, Any] | None, cold_followup: bool,
             no_help: bool) -> bool:
    """Whether this screen is not one the line belongs on (module docstring). The serve passes what its own DTO says;
    the re-read passes the same facts read from the same sources."""

    return bool(assessment_hold is not None or getattr(item, "practice_mode", None) == "teach_back" or no_help
                or cold_followup or (intent_check is not None and intent_check.get("cold")))


__all__ = ["a_check_is_open", "covered_by_new_replies", "excluded"]
