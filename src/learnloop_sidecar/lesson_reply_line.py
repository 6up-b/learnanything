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
  lesson's delayed check), teach-back, the day's randomized check (answered with no help), a check on your own
  still taken on your own (a cold Check once, a cold follow-up still open), or a diagnostic short check (the desktop
  serves one through the same item serve, beside the probe contract, so the serve itself must leave it out);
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

#: The withdrawn cold follow-up's message when lesson replies the learner has not had on screen are, on their own,
#: what made its answer shown: the cause reworded (nothing says the learner saw it), the consequence kept. Worded by
#: :func:`worded` for the serve's shell and the re-read, never in the decision, whose record holds no message.
LESSON_REPLY_WITHDRAWN_MESSAGE = "Practice: a new lesson reply covers this, so this question no longer counts as a check."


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


def covered_now(vault: Any, repository: Any, practice_item_id: str, *, session_id: str | None,
                at: str | None = None) -> bool | None:
    """Whether unopened lesson replies alone make an answer on the item practice now: True or False when that was
    established, None when it cannot be said (an inline check is open, so the goal lens may hold the reply's lesson,
    and nothing about the reply may be said either way). A read that fails raises: "could not tell" is not "no". The
    screen-kind exclusions are the caller's (:func:`excluded`)."""

    if practice_item_id not in vault.practice_items or not _lesson_rows_since_last_attempt(repository, practice_item_id):
        return False
    if a_check_is_open(repository):
        return None
    inputs = _inputs(vault, repository, practice_item_id, session_id=session_id, at=at or utc_now_iso())
    return bool(lesson_priming.sufficient_alone(repository, inputs, strict=True))


def covered_by_new_replies(vault: Any, repository: Any, practice_item_id: str, *, session_id: str | None,
                           at: str | None = None) -> bool:
    """:func:`covered_now` for the serve, where anything short of an established yes says no: the line is optional
    and must never cost the serve that carries it, and the serve's own sentences then stand as the decision gave them."""

    try:
        return covered_now(vault, repository, practice_item_id, session_id=session_id, at=at) is True
    except Exception:  # noqa: BLE001 - see above
        LOG.warning("lesson reply line not read for %s", practice_item_id, exc_info=True)
        return False


def randomized_check(vault: Any, repository: Any, practice_item_id: str, *, presentation_id: str | None) -> bool:
    """Whether the item is the day's randomized check. It is administered as an ordinary-looking question with no label
    (a device offers it no help), so no line may cue it. Read from today's plan, whoever asks and whatever session they
    name or leave out, plus ``presentation_id``, the presentation a named session's checkpoint answers (a check left
    half answered from an earlier day is still that check): protection never rests on the caller supplying a
    session."""

    from learnloop.daily_plan.engine import PlanEnv, open_randomized_check

    return bool(open_randomized_check(PlanEnv(vault=vault, repository=repository), practice_item_id,
                                      presentation_id=presentation_id))


def excluded(item: Any, *, assessment_hold: Any, intent_check: Mapping[str, Any] | None, cold_followup: bool,
             no_help: bool, diagnostic: bool) -> bool:
    """Whether this screen is not one the line belongs on (module docstring). The serve passes what its own DTO says;
    the re-read passes the same facts read from the same sources; both pass :func:`diagnostic_presentation`."""

    return bool(assessment_hold is not None or getattr(item, "practice_mode", None) == "teach_back" or no_help
                or cold_followup or diagnostic or (intent_check is not None and intent_check.get("cold")))


def diagnostic_presentation(vault: Any, repository: Any, item: Any, *, session_id: str | None) -> bool:
    """Whether opening this item now serves it, or may serve it, as a diagnostic short check. Read only: the probe
    contract itself commits, serves, ends and records presentations, so neither the serve's line nor the re-read may
    call it; this follows its first steps without their effects.

    A diagnostic needs the item's topic to have a diagnosis in progress that placement does not ignore. Then a
    presentation already committed for this open (precommitted with the session's plan, or one no session owns)
    decides: this item's is a short check, another item's or another session's leaves this one ordinary practice.
    With none, a topic whose next question the probe router picks serves only the router's committed one; otherwise
    the probe contract may commit one as the item opens. Whether its remaining gates (the session's caps, a grader to
    measure with, whether one more question is worth it) would admit it cannot be read without their own records, so
    the item counts as a possible short check: leaving the optional line out costs less than saying it on a question
    that turns out to be a measurement.

    Last, every probe commit and serve passes the one eligibility decision for a probe, which refuses an item whose
    answer a submit would count as shown; a lesson reply that alone makes the answer practice is such a reveal. So
    today an item the line is true for is never served as a short check (its committed presentation is ended unshown
    and it is ordinary practice), and this read never takes a true line away; it keeps the line off a measurement if
    that decision ever stops counting lesson replies."""

    from learnloop.diagnosis.probe_episodes import router_selected_episode
    from learnloop.diagnosis.probe_presentations import OTHER_SESSION, committed_presentation_for_open, probe_eligibility
    from learnloop.placement.state import episode_ignored

    episode = repository.open_probe_episode(item.learning_object_id)
    if episode is None or episode.status != "in_progress" or episode_ignored(vault, repository, episode):
        return False
    active = committed_presentation_for_open(repository, episode, session_id)
    if active is OTHER_SESSION:
        return False
    if active is not None and active.practice_item_id != item.id:
        return False
    if active is None and router_selected_episode(vault, repository, episode):
        return False
    return probe_eligibility(repository, item.id).serves


def worded(line: bool, *, intent_check: Mapping[str, Any] | None, eligibility: Mapping[str, Any] | None,
           ) -> tuple[Mapping[str, Any] | None, Mapping[str, Any] | None]:
    """The serve's two sentences that can name a new lesson reply, worded for ``line``: the Check once made practice
    banner and the withdrawn cold follow-up's message. Either direction, so the re-read can take back a rewording that
    no longer holds (the learner has since had the lesson on screen) as well as make one: the cause changes, the
    consequence (practice, the check comes back later / no longer counts) stays. Anything else passes unchanged."""

    from learnloop import serve_eligibility
    from learnloop.intent.checks import LESSON_REPLY_PRACTICE_BANNER, PRACTICE_BANNER

    if intent_check is not None and intent_check.get("banner") in (PRACTICE_BANNER, LESSON_REPLY_PRACTICE_BANNER):
        intent_check = {**intent_check, "banner": LESSON_REPLY_PRACTICE_BANNER if line else PRACTICE_BANNER}
    if eligibility is not None and eligibility.get("reason") == serve_eligibility.COLD_CHECK_ANSWER_SHOWN:
        eligibility = {**eligibility, "message": LESSON_REPLY_WITHDRAWN_MESSAGE if line
                       else serve_eligibility.COLD_CHECK_ANSWER_SHOWN_MESSAGE}
    return intent_check, eligibility


__all__ = ["LESSON_REPLY_WITHDRAWN_MESSAGE", "a_check_is_open", "covered_by_new_replies", "covered_now", "diagnostic_presentation",
           "excluded", "randomized_check", "worded"]
