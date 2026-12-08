"""Teacher TE1b: Today's lesson suggestion card (spec_teacher_v1 §15.1, §19).

The imperative shell around :mod:`learnloop.router.lesson_suggestions` (the
acceptance model and the draw). Three steps, each its own call:

* :func:`today_suggestion`: at Today's open, the day's card. The first call of
  a local day records any earlier shown card left unanswered as ``ignored``,
  builds the ``instruct(lesson)`` candidates (LOs new on an active goal, failing
  their two latest cold checks (from instruct hand-off's mvp-0.55, with the owner's
  decision 4: any missed cold check since the last lesson), or predicted by adaptive difficulty's posterior
  well below its practice band; never one with an open lesson or taught since
  its last attempt), replays the response ledger into the acceptance model, draws the
  target the router's way (``router.mode``: the router's ``model_mixture`` with the
  configured weights and floor, or ``epsilon_tiebreak`` in ``staged`` mode; spec
  §15.1, codex re-review F5), and writes ONE ``lesson_suggestion`` router decision
  for the day (shown or not, with its exact propensity; receipt key
  ``lesson_suggestion:<date>``, so at most one a day). Later calls read that
  decision back: the card while it is shown and unanswered (or its Start's lesson
  while that never opened), else nothing. A Start from an earlier day whose lesson
  never opened takes the card instead of a new draw, whatever day it is (codex
  re-review F2). Before a Start left unopened is offered again it is checked against
  the current vault (its LO still there, the exam material readable, as the lesson's
  opening needs); one that can no longer open is let go (an ``expired`` row on its
  decision, nothing deleted) and the day draws normally (landing ruling R2, codex
  verify F8). No candidate: nothing is written (a later open may draw).
* :func:`respond`: the learner's one response (Start = ``accepted``, an
  alternative = ``chose_alternative``, "Not now" = ``declined``), appended to
  ``router_suggestion_responses``. A Start names the lesson id the lesson will
  open under, so the response is recorded before the teacher is called and the
  lesson row carries the decision id (``lessons.origin_ref``, receipt
  ``origin``). On a pending card (a Start whose lesson never opened) "Not now"
  is ``released``: the reservation is let go (one more row on the decision; the
  Start stays recorded) and the LO counts as declined for the decline recovery.
* The lesson itself opens through ``lesson.turn`` (``teacher.service.open_lesson``
  with ``origin = 'router'``), which checks the response.

Suggestions are only this card: never a modal or a notification, and never
during a check (the card lives on Today, not on the practice screen). With the
router, its decision log or lessons off, every call returns nothing and writes
nothing.
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import datetime
from typing import Any

from learnloop.attempts.fact_predicates import graded_cold_check
from learnloop.attempts.facts import submitted_facts
from learnloop.clock import Clock, parse_utc
from learnloop.daily_plan.engine import PlanEnv, latest_today
from learnloop.db.stores import router_suggestions as store
from learnloop.data_capture import prefilter
from learnloop.router_objective import decision_state
from learnloop.scheduling.fsrs import retrievability
from learnloop.db.stores.router import ROUTER_LOG_VERSION, insert_router_decision
from learnloop.ids import new_ulid
from learnloop.learner.lesson_weight import COLD_ATTEMPT_TYPES, predicted_success
from learnloop.router import lesson_suggestions as LS
from learnloop.scheduling import randomization_layer as RL
from learnloop.vault.models import learning_object_facet_union

#: Plain words for each reason (the card's honest "why": the planner's reason, router §7.4).
REASON_WORDS: Mapping[str, str] = {
    "new_goal": "It's on your goal and you haven't started it yet.",
    "cold_failing": "Your last two checks on it didn't come out right.",
    "below_band": "LearnLoop expects it to be hard for you right now.",
    # The owner's decision 4 (Nov 9): any missed cold check since the topic's last lesson, however small (:func:`missed_since`).
    # The words a candidate shows name the miss's date (:func:`reason_words`); these are for a record that carries none.
    "cold_missed": "A check on it wasn't fully right.",
    # Teacher v2 TE8a: an open lesson, offered to pick up (never as a new one).
    "resume": "Pick up your lesson where you left it.",
}
WHY_LABEL = "Suggested by LearnLoop's planner"


def _local_day(at: str) -> datetime | None:
    when = parse_utc(at)
    return None if when is None else when.astimezone()


def reason_words(entry: Mapping[str, Any] | LS.Candidate, *, as_of: str | None = None) -> str:
    """A candidate's reason in plain words. ``cold_missed`` says what happened and when, from the miss itself: "On Nov 3,
    a check on it wasn't fully right." (the year too when it isn't ``as_of``'s, the decision's). That holds for every
    candidate the condition admits: a 0.9 and a 0.0 are both not fully right, and an old miss is dated as old, whatever
    came after it. A record with no date (none is written without one) reads :data:`REASON_WORDS`'s dateless sentence."""

    reason = str(entry.reason if isinstance(entry, LS.Candidate) else entry.get("reason"))
    if reason == LS.RESUME:
        title = str((entry.title if isinstance(entry, LS.Candidate) else entry.get("title")) or "").strip()
        return f"Pick up your lesson on {title} where you left it." if title else REASON_WORDS[LS.RESUME]
    missed_at = entry.missed_at if isinstance(entry, LS.Candidate) else entry.get("missed_at")
    when = _local_day(str(missed_at)) if reason == "cold_missed" and missed_at else None
    if when is None:
        return REASON_WORDS.get(reason, "")
    now = _local_day(as_of) if as_of else None
    day = f"{when:%b} {when.day}" if now is not None and now.year == when.year else f"{when:%b} {when.day}, {when.year}"
    return f"On {day}, a check on it wasn't fully right."


class SuggestionError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def suggestions_enabled(vault: Any) -> bool:
    """TE1b's suggestions are on: the router and its log, and lessons. A card's or an offer's response,
    and a Start whose lesson never opened, are honoured whenever this holds."""

    config = vault.config
    if not (config.router.enabled and config.router.log_decisions):
        return False
    # Lessons may open (``teacher.service.lessons_active``, read here without importing the teacher, a
    # composition layer nothing below imports; a test pins the two equal).
    return bool(config.teacher.enabled)


def offers_in_objective(vault: Any) -> bool:
    """Teacher TE3b (spec_teacher_v1 rev 5 §15.1a): the objective serves the day's offers as plan blocks, so
    Today's open draws no card (``lesson_offer.offers_on``)."""

    from learnloop.daily_plan.lesson_offer import offers_on

    return offers_on(vault)


def suggestions_active(vault: Any) -> bool:
    """Today may draw a suggestion card at its open: TE1b's suggestions on (:func:`suggestions_enabled`), and only
    where the objective does not serve the plan (TE3b, §15.1a: TE1b exactly there)."""

    return suggestions_enabled(vault) and not offers_in_objective(vault)


# =============================================================================
# Candidates
# =============================================================================


def _goal_learning_objects(vault: Any) -> set[str]:
    out: set[str] = set()
    for goal in vault.goals:
        if goal.status != "active":
            continue
        concepts = set(goal.facet_scope.concepts)
        facets = set(goal.facet_scope.facets)
        for lo_id, learning_object in vault.learning_objects.items():
            if learning_object.concept in concepts or (facets & set(learning_object_facet_union(learning_object))):
                out.add(str(lo_id))
    return out


def _cold(row: Mapping[str, Any]) -> bool:
    return graded_cold_check(submitted_facts(attempt_type=row["attempt_type"], hints_used=row["hints_used"],
                                             primed=row["primed"], correctness=row["correctness"]),
                             COLD_ATTEMPT_TYPES)


def missed_since(cold: Sequence[Mapping[str, Any]], last_lesson: str | None) -> str | None:
    """The owner's decision 4 (Nov 9, spec_instruct_handoff_v1 §8): a cold check since the topic's last lesson ended (or
    ever, with none) that was not fully right; the latest one's ``created_at`` (for the words, :func:`reason_words`), None
    when there is none. Structural only: whether a miss exists, never how large it was, how many there were or what kind
    of error it was (a severe surprise, two mild ones and a trivial arithmetic slip are all candidates). The router, the
    diagnosis and the teacher then decide through the algorithm, with their own evidence. ``cold`` is already only what
    counts as an independent cold check (:func:`build_candidates`)."""

    return next((str(row["created_at"]) for row in reversed(cold)
                 if (last_lesson is None or str(row["created_at"]) > last_lesson)
                 and float(row["correctness"]) < 1.0), None)


def _predicted(vault: Any, repository: Any, learning_object_id: str, now_iso: str) -> float | None:
    """The mastery model's predicted unassisted success on the LO (its own prior while it has no evidence):
    the number the lesson brief shows (``teacher.brief.lo_prediction``; a test pins the two equal)."""

    from learnloop.learner.mastery import initial_mastery_state_for_learning_object, resolve_item_irt_params

    learning_object = vault.learning_objects.get(learning_object_id)
    if learning_object is None:
        return None
    a, b = resolve_item_irt_params(None, learning_object, vault.config.mastery,
                                   algorithm_version=vault.config.algorithms.algorithm_version)
    state = repository.mastery_state(learning_object_id)
    if state is None:
        state = initial_mastery_state_for_learning_object(vault, repository, learning_object_id, now_iso)
    if state is None:
        return None
    return float(predicted_success(float(state.logit_mean), float(state.logit_variance), a=a, b=b))


def _band_positions(vault: Any, repository: Any, learning_object_ids: Sequence[str]) -> dict[str, dict[str, Any]]:
    """Adaptive difficulty's prediction against the practice band per LO (``below_band``; codex review
    F6): AD's posterior, never the mastery model. Empty while AD's subject view is not live, and when
    its prediction is unavailable (no below-band reason then: the other two reasons still stand)."""

    if not learning_object_ids:
        return {}
    from learnloop.adaptive_difficulty.successor import subject_view_live

    if not subject_view_live(vault.config):
        return {}
    try:
        from learnloop.adaptive_difficulty.readiness import band_positions

        return band_positions(vault, repository, list(learning_object_ids))
    except Exception:  # noqa: BLE001 - an optional reason; the card never fails on it
        return {}


def build_candidates(vault: Any, repository: Any, *, now_iso: str) -> tuple[list[LS.Candidate], dict[str, list[str]]]:
    """The ``instruct(lesson)`` candidates (without decline days) and why other LOs were left out.

    From the owner's decision 4 (``router_objective_switches.lesson_candidate_after_cold_miss_on``), a topic with any
    missed cold check since its last lesson is a candidate (``cold_missed``, :func:`missed_since`); off, or below the tag,
    mvp-0.54's ``cold_failing``: its two latest cold checks below full.

    "Since its last lesson" is measured from when that lesson ended (review 3, M2), so a placement probe the lesson asked
    while it was open is the lesson's, not a check after it; and an answer the system records as not independent (a lesson
    probe answered after the lesson showed text on the topic, ``LESSON_PROBE_EXPOSED_SOURCE``, the rule
    ``lesson_weight.qualifying_outcomes`` applies) is no cold check. Both are facts on record, not thresholds. A topic AD
    already places below its band keeps ``below_band`` (review 3, m2): the miss is one more reason, not a relabel."""

    from learnloop.causal_activity_policy import LESSON_PROBE_EXPOSED_SOURCE
    from learnloop.router_objective_switches import lesson_candidate_after_cold_miss_on

    any_miss = lesson_candidate_after_cold_miss_on(vault.config)
    with repository.connection() as connection:
        attempts = store.attempts_by_learning_object(connection)
        open_los = store.open_lesson_learning_objects(connection)
        taught = store.last_lesson_opened_by_learning_object(connection)
        ended = store.last_lesson_ended_by_learning_object(connection) if any_miss else {}
        exposed = store.attempts_classified_by(connection, LESSON_PROBE_EXPOSED_SOURCE) if any_miss else set()
    goal_los = _goal_learning_objects(vault)
    excluded: dict[str, list[str]] = {"open_lesson": [], "taught_since_last_attempt": []}
    out: list[LS.Candidate] = []
    attempted = sorted(lo for lo in attempts if lo in vault.learning_objects and lo not in open_los)
    bands = _band_positions(vault, repository, attempted)
    for lo in sorted(goal_los | set(attempts)):
        learning_object = vault.learning_objects.get(lo)
        if learning_object is None:
            continue
        rows = attempts.get(lo, [])
        if lo in open_los:
            excluded["open_lesson"].append(lo)
            continue
        last_taught = taught.get(lo)
        if last_taught is not None and (not rows or last_taught >= str(rows[-1]["created_at"])):
            excluded["taught_since_last_attempt"].append(lo)
            continue
        cold = [row for row in rows if _cold(row)]
        reason: str | None = None
        missed_at: str | None = None
        if any_miss:
            if rows and (bands.get(lo) or {}).get("below"):
                reason = "below_band"
            else:
                missed_at = missed_since([row for row in cold if str(row["id"]) not in exposed], ended.get(lo))
                if missed_at is not None:
                    reason = "cold_missed"
                elif not rows and lo in goal_los:
                    reason = "new_goal"
        elif len(cold) >= 2 and all(float(row["correctness"]) < 1.0 for row in cold[-2:]):
            reason = "cold_failing"
        elif rows:
            # AD predicts success well below the band: AD's own out-of-band rule on P_band, below
            # rather than above (``adaptive_difficulty.readiness.band_positions``).
            if (bands.get(lo) or {}).get("below"):
                reason = "below_band"
        elif lo in goal_los:
            reason = "new_goal"
        if reason is None:
            continue
        # The room to learn in the draw's value: the lesson brief's predicted success (the mastery
        # model, as the teacher shows it), the same quantity for every candidate.
        predicted = _predicted(vault, repository, lo, now_iso)
        out.append(LS.Candidate(ref=LS.lesson_ref(lo), learning_object_ids=(lo,), reason=reason,
                                predicted_success=predicted, title=str(learning_object.title),
                                band=bands.get(lo) if reason == "below_band" else None, missed_at=missed_at))
    return [*out, *_resume_candidates(vault, repository, now_iso=now_iso)], {
        key: value for key, value in excluded.items() if value}


def _resume_candidates(vault: Any, repository: Any, *, now_iso: str) -> list[LS.Candidate]:
    """Teacher v2 TE8a (spec_teacher_v2 §8.3 D): one ``resume`` candidate per open lesson, oldest first, offered to
    pick up where it was left (its Start reopens that lesson, never a new one), and only for an open lesson: its topics
    stay out of the new candidates above. Its predicted success is the lesson's first topic's, the topic it opened on
    (the room to learn, as every candidate's). None below the open-lessons tag (an open lesson's topics are only left
    out, as before)."""

    from learnloop.algorithm_versions import open_lessons_on

    if not open_lessons_on(vault.config.algorithms.algorithm_version):
        return []
    with repository.connection() as connection:
        lessons = store.open_lessons(connection)
    out: list[LS.Candidate] = []
    for lesson_id, los in lessons:
        known = [lo for lo in los if lo in vault.learning_objects]
        if not known:
            continue  # nothing of it is in the vault any more: it can be closed, not picked up
        out.append(LS.Candidate(ref=LS.resume_ref(lesson_id), learning_object_ids=tuple(known), reason=LS.RESUME,
                                predicted_success=_predicted(vault, repository, known[0], now_iso),
                                title=", ".join(str(vault.learning_objects[lo].title) for lo in known),
                                lesson_id=lesson_id))
    return out


# =============================================================================
# The ledger, replayed
# =============================================================================


def _shown(decision: Mapping[str, Any]) -> bool:
    return bool((decision.get("detail") or {}).get("shown"))


def _model(connection: Any, *, with_offers: bool) -> tuple[LS.AcceptanceState, list[dict[str, Any]],
                                                           list[dict[str, Any]]]:
    """The daily draw's acceptance model, its decisions and responses. TE3b: with lesson offers on (``with_offers``:
    ``router_objective_switches.lesson_offers_on``) the drawn offers are shown suggestions too, one model for both;
    off, or below the tag, TE1b's own decisions exactly (Codex review F3), whatever offers the vault drew while the
    switch was on (a Start on one that never opened is still honoured: :func:`_recovered` reads them)."""

    decisions = store.all_decisions(connection) if with_offers else store.decisions(connection)
    responses = store.responses(connection)
    details = {str(d["id"]): d["detail"] for d in decisions}
    return LS.replay(LS.observations(details, responses)), decisions, responses


def _days(now: datetime, at: str | None) -> float | None:
    when = parse_utc(at) if at else None
    return None if when is None else LS.days_between(now, when)


def _context(env: PlanEnv, decisions: Sequence[Mapping[str, Any]]) -> LS.Context:
    now = env.now()
    local = now.astimezone()
    record = latest_today(env)
    minutes_left = float(record.minutes_left()) if record is not None and record.is_open else None
    shown = [d for d in decisions if _shown(d)]
    if shown:
        since = _days(now, str(shown[-1]["created_at"]))
    elif decisions:
        since = _days(now, str(decisions[0]["created_at"]))
    else:
        since = None
    return LS.Context(local_hour=local.hour + local.minute / 60.0, minutes_left=minutes_left,
                      reentry=bool(env.gap().due), days_since_last=since)


def _sweep_ignored(connection: Any, decisions: Sequence[Mapping[str, Any]], *, config: Any, today: str,
                   now_iso: str) -> int:
    """Record each earlier day's shown card left unanswered as ``ignored`` (its day has ended). An offer the learner never
    saw is released instead (IH2, review M5): this reaches a passed offer before the plan's own sweep can."""

    from learnloop.daily_plan import lesson_offer as LO

    written = 0
    for decision in decisions:
        if not _shown(decision) or decision["day"] >= today or store.response_for(connection, decision["id"]):
            continue
        if store.release_for(connection, decision["id"]) is not None:
            # TE3b: an offer the plan took back unanswered (``lesson_offer.withdraw``) is not ignored by the learner.
            # A daily card has a release only after its Start, so TE1b's sweep is unchanged.
            continue
        if LO.never_on_screen(config, connection, decision):
            written += int(LO.release_never_shown(connection, decision, at=now_iso))
            continue
        primary = ((decision["detail"].get("card") or {}).get("candidates") or [{}])[0]
        written += int(store.insert_response(
            connection, decision_id=decision["id"], response="ignored", candidate_ref=str(primary.get("ref") or ""),
            learning_object_ids=list(primary.get("learning_object_ids") or []), responded_at=now_iso,
            detail={"recorded": "next_suggestion_step", "shown_on": decision["day"]}))
    return written


# =============================================================================
# Today's card
# =============================================================================


def _card_entry(entry: Mapping[str, Any], *, as_of: str | None = None) -> dict[str, Any]:
    return {"ref": entry["ref"], "title": entry.get("title") or "", "learning_object_ids": list(entry["learning_object_ids"]),
            "reason": entry["reason"], "why": reason_words(entry, as_of=as_of),
            # TE8a: a resume card names the open lesson its Start picks up (absent on every other card).
            **({"lesson_id": str(entry["lesson_id"])} if entry.get("lesson_id") else {})}


def card_view(connection: Any, decision: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """The card a decision shows while it is unanswered; None when it showed none or was answered.

    A Start (or an alternative) whose lesson never opened (the teacher was unavailable, or the app
    stopped between the response and the opening) stays on the card as that one lesson to open, with
    the lesson id its response recorded (codex review F2): ``pending_lesson``, no alternatives. It is
    gone once a lesson on its LOs opens (its own, or one the learner started with "Teach me")."""

    if decision is None or not _shown(decision):
        return None
    entries = (decision["detail"].get("card") or {}).get("candidates") or []
    if not entries:
        return None
    base = {"decision_id": decision["id"], "day": decision["day"], "minutes": LS.CARD_MINUTES, "why_label": WHY_LABEL}
    response = store.response_for(connection, decision["id"])
    if response is None:
        as_of = str(decision.get("created_at") or "") or None
        return {**base, "suggestion": _card_entry(entries[0], as_of=as_of),
                "alternatives": [_card_entry(e, as_of=as_of) for e in entries[1:]], "pending_lesson": None}
    lesson_id = response.get("lesson_id")
    if (response["response"] not in ("accepted", "chose_alternative") or not lesson_id
            or store.lesson_exists(connection, str(lesson_id))
            or store.release_for(connection, decision["id"]) is not None):
        return None
    opened = store.last_lesson_opened_by_learning_object(connection)
    reserved = json.loads(response.get("learning_object_ids_json") or "[]")
    if any(opened.get(str(lo), "") >= str(response["responded_at"]) for lo in reserved):
        return None
    chosen = next((entry for entry in entries if entry["ref"] == response["candidate_ref"]), entries[0])
    return {**base, "suggestion": _card_entry(chosen, as_of=str(decision.get("created_at") or "") or None), "alternatives": [],
            "pending_lesson": _response_view(response, chosen)["lesson"]}


def _pending_from_earlier_day(connection: Any, decisions: Sequence[Mapping[str, Any]], *,
                              today: str) -> dict[str, Any] | None:
    """The newest earlier day's Start whose lesson never opened, as its card (codex re-review F2).

    It takes Today's card slot until the lesson opens: one card in Today (spec §15.1), and no new
    draw is logged while the learner is shown this one instead."""

    for decision in reversed(decisions):
        # TE3b: a plan offer's Start whose lesson never opened waits on Today's card from its own day on (the plan
        # block it was answered on has ended); a daily card's own day reads it through its decision.
        if decision["day"] >= today and not (decision.get("detail") or {}).get("plan_offer"):
            continue
        view = card_view(connection, decision)
        if view is not None and view.get("pending_lesson") is not None:
            return view
    return None


def _protection_readable(vault: Any, repository: Any) -> bool:
    """The exam material can be checked: what a lesson's opening needs before its brief
    (``teacher.brief.protection_state`` is None otherwise and the opening refuses; read here
    without importing the teacher; a test pins the two equal)."""

    from learnloop.learner_protection import withheld_items
    from learnloop.source_retrieval.section_coverage import CoverageError, read_protection

    try:
        if not withheld_items(vault, repository).available:
            return False
        read_protection(vault, repository)
    except CoverageError:
        return False
    return True


def reservation_problem(vault: Any, repository: Any, view: Mapping[str, Any]) -> str | None:
    """Why a pending card's reserved lesson can no longer open on the current vault, or None.

    Landing ruling R2 (codex verify F8): every LO it reserved must still be in the vault (the
    opening refuses ``unknown_topic`` otherwise, and no lesson row would ever clear the card) and
    the exam material must be readable (the opening refuses otherwise)."""

    lesson = view.get("pending_lesson") or {}
    los = [str(lo) for lo in lesson.get("learning_object_ids") or ()]
    if not los or any(lo not in vault.learning_objects for lo in los):
        return "learning_object_missing"
    if not _protection_readable(vault, repository):
        return "protection_unavailable"
    return None


def _expire(connection: Any, view: Mapping[str, Any], problem: str, *, now_iso: str) -> None:
    """Let an unopenable reservation go: an ``expired`` row on its decision (nothing deleted)."""

    lesson = view.get("pending_lesson") or {}
    store.insert_response(
        connection, decision_id=str(view["decision_id"]), response="expired",
        candidate_ref=str((view.get("suggestion") or {}).get("ref") or ""),
        learning_object_ids=list(lesson.get("learning_object_ids") or ()), responded_at=now_iso,
        detail={"reason": problem, "lesson_id": lesson.get("lesson_id"), "recorded": "suggestion_step",
                "shown_on": view.get("day")})


def _recovered(vault: Any, repository: Any, *, today: str, now_iso: str) -> tuple[bool, dict[str, Any] | None]:
    """Today's card before any draw: ``(True, card)`` when the day already has its decision or an
    earlier day's Start still waits to open (validated first; R2), else ``(False, None)`` (draw).

    A reservation that can no longer open is expired, then the next one is looked at: today's own
    leaves the day without a card (one decision a day), an earlier day's lets the day draw."""

    while True:
        with repository.atomic():
            connection = repository.connection()
            if not store.tables_present(connection):
                return True, None
            # TE3b: with the day's drawn offers (none ever drawn: TE1b's decisions exactly).
            _sweep_ignored(connection, store.all_decisions(connection), config=vault.config, today=today, now_iso=now_iso)
            existing = store.decision_for_day(connection, today)
            if existing is not None:
                view = card_view(connection, existing)
            else:
                view = _pending_from_earlier_day(connection, store.all_decisions(connection), today=today)
        if view is None or view.get("pending_lesson") is None:
            return existing is not None, view
        problem = reservation_problem(vault, repository, view)
        if problem is None:
            return True, view
        with repository.atomic():
            _expire(repository.connection(), view, problem, now_iso=now_iso)


def _target(vault: Any, scored: Sequence[LS.ScoredCandidate], seed: str) -> LS.Target:
    """The day's target, drawn the router's way (spec §15.1, codex re-review F5).

    ``router.mode = "mixture"``: the router's ``model_mixture`` with
    the configured ``router.weights`` and the ``router.epsilon_min`` floor (:func:`LS.mixture_target`;
    the models are not asked about lesson candidates, so their weight is the staged rule's, G7).
    ``staged``: the randomization layer's ``epsilon_tiebreak`` among the near-tied top values, its
    value per lesson ``P(accept) · room`` (every card is the same length)."""

    config = vault.config.router
    if config.mode == "mixture":
        return LS.mixture_target(scored, weights=config.weights.model_dump(), epsilon=config.epsilon_min, seed=seed)
    refs = [s.candidate.ref for s in scored]
    values = [math.exp(s.value) for s in scored]
    assignment = RL.epsilon_tiebreak(None, experiment_id=LS.DECISION_KIND, refs=refs, values=values, seed=seed)
    tied = RL.tied_set(refs, values) if assignment.near_equivalent else [assignment.variant]
    return LS.tiebreak_target(scored, chosen_ref=assignment.variant, tied=tied, margin=RL.EPSILON_TIE_MARGIN)


def draw_inputs(config: Any, state: LS.AcceptanceState, context: LS.Context,
                scored: Sequence[LS.ScoredCandidate]) -> dict[str, Any]:
    """What the day's draw seed hashes with the day (``LS.seed_for``) and its row stores as ``snapshot_hash``:
    a byte that moves here at a fixed input draws a different card (``tests/test_identity_pins.py``)."""

    router = config.router
    return {"version": LS.SUGGESTION_VERSION, "priors_version": LS.PRIORS_VERSION,
            "context": context.as_dict(), "candidates": [s.candidate.as_dict() for s in scored],
            "updates": state.updates, "epsilon": router.epsilon_min, "k": router.k,
            "ceiling": int(router.lesson_suggestions.ceiling_per_day),
            "mode": router.mode, "weights": router.weights.model_dump(),
            "algorithm_version": config.algorithms.algorithm_version}


def today_suggestion(vault: Any, repository: Any, *, clock: Clock | None = None,
                     session_id: str | None = None) -> dict[str, Any] | None:
    """Today's suggestion card, drawing the day's decision on the first call; None when there is none.

    Teacher TE3b (§15.1a): where the objective serves the day's offers as plan blocks, no card is drawn here; a
    Start whose lesson never opened (a card's or an offer's) is still honoured on this card (TE1b ruling R2)."""

    if not suggestions_enabled(vault):
        return None
    env = PlanEnv(vault, repository, clock=clock, session_id=session_id)
    today, now_iso = env.today(), env.now_iso()
    settled, view = _recovered(vault, repository, today=today, now_iso=now_iso)
    if settled:
        return view
    if not suggestions_active(vault):
        return None
    candidates, excluded = build_candidates(vault, repository, now_iso=now_iso)
    if not candidates:
        return None
    from learnloop.adaptive_difficulty.readiness import decision_state_fields
    from learnloop.diagnosis.probe_episodes import effective_posterior_reader

    # RO0 rows 9 and 13, adaptive difficulty's included, read before the draw's transaction opens; written with its row.
    decision_receipt = decision_state.prepare(
        vault, repository, session_id=session_id, clock=clock, retrievability=retrievability,
        candidates=[{"learning_object_ids": list(candidate.learning_object_ids)} for candidate in candidates],
        ad_fields=lambda los: decision_state_fields(vault, repository, list(los)),
        effective_posterior=effective_posterior_reader(vault, repository))
    with repository.atomic():
        connection = repository.connection()
        from learnloop.router_objective_switches import lesson_offers_on

        state, decisions, responses = _model(connection, with_offers=lesson_offers_on(vault.config))
        # A Start that never opened, a card's or an offer's, whatever the switch (TE1b ruling R2; as ``_recovered``).
        raced = (store.decision_for_day(connection, today) is not None
                 or _pending_from_earlier_day(connection, store.all_decisions(connection), today=today) is not None)
        if not raced:
            context = _context(env, decisions)
            details = {str(d["id"]): d["detail"] for d in decisions}
            # A released reservation ("Not now" on a pending card) is a decline of its LOs.
            declined = LS.declines_by_learning_object(
                details, [*responses, *(r for r in store.releases(connection) if r["response"] == "released")])
            now = env.now()
            dated = []
            for candidate in candidates:
                days = [d for lo in candidate.learning_object_ids if (d := _days(now, declined.get(lo))) is not None]
                dated.append(replace(candidate, days_since_decline=min(days) if days else None))
            config = vault.config.router
            scored = LS.score(state, context, dated, k=config.k)
            ceiling = int(config.lesson_suggestions.ceiling_per_day)
            shown_today = sum(1 for d in decisions if _shown(d) and d["day"] == today)
            snapshot = LS.canonical_hash(draw_inputs(vault.config, state, context, scored))
            seed = LS.seed_for(today, snapshot)
            target = _target(vault, scored, seed)
            result = LS.draw(scored, target=target, seed=seed, ceiling_bound=shown_today >= ceiling)
            card = [result.drawn, *result.alternatives] if result.shown else []
            card_payload = {"candidates": [entry.as_dict() for entry in card]}
            detail = {
                "version": LS.SUGGESTION_VERSION, "context": context.as_dict(), "shown": result.shown,
                "drawn_ref": result.drawn.candidate.ref, "drawn_learning_object_ids": list(result.drawn.candidate.learning_object_ids),
                "p_show_drawn": round(result.drawn.p_accept, 12), "p_no_card": round(result.p_no_card, 12),
                # The estimand (codex review F3): the outcome is the drawn target's, so the row's propensity
                # is P(target) · P(arm | target); both factors are here, P(target) for policy evaluation.
                "pi_drawn": round(result.drawn.pi, 12), "arm_propensity": round(result.arm_propensity, 12),
                "propensity_basis": "joint_target_arm",
                # The target's design and its record (codex re-review F5): the router's mixture (weights,
                # components, the floor, the models' status) or the staged tie-break (the tied set).
                "target_design": target.design, "target": dict(target.record),
                # The predeclared outcome scope (codex review F4): the target, then the candidates the card
                # offers (or would offer) beside it, fixed before the arm.
                "target_scope": [{"ref": entry.candidate.ref,
                                  "learning_object_ids": list(entry.candidate.learning_object_ids)}
                                 for entry in result.scope],
                "card": card_payload, "model": state.summary(), "epsilon": config.epsilon_min, "k": config.k,
                "ceiling": {"per_day": ceiling, "shown_today": shown_today, "bound": result.ceiling_bound},
                "candidates_considered": len(candidates),
            }
            row = {
                "id": new_ulid(), "receipt_key": store.receipt_key(today), "decision_kind": LS.DECISION_KIND,
                "surface": LS.SURFACE, "mode": config.mode, "policy": LS.POLICY,
                "algorithm_version": vault.config.algorithms.algorithm_version, "log_version": ROUTER_LOG_VERSION,
                "session_id": session_id, "parent_decision_id": None, "scheduler_slate_id": None,
                "controller_decision_id": None, "snapshot_hash": snapshot, "design": LS.DESIGN, "seed": seed,
                "candidates_json": json.dumps([s.as_dict() for s in result.scored], sort_keys=True),
                "exclusions_json": json.dumps({"named": excluded, "counts": {}}, sort_keys=True),
                "candidate_count": len(result.scored), "chosen_ref": result.chosen_ref,
                "chosen_practice_item_id": None,
                "chosen_learning_object_id": result.drawn.candidate.learning_object_ids[0] if result.shown else None,
                "chosen_scheduler_candidate_id": None, "propensity": result.propensity,
                "mixture_weights_json": (json.dumps(target.record["effective_weights"], sort_keys=True)
                                         if target.design == LS.TARGET_MIXTURE else None),
                "propensity_kind": result.propensity_kind, "learner_pick": 0,
                "card_hash": LS.canonical_hash(card_payload) if result.shown else None,
                "detail_json": json.dumps(detail, sort_keys=True), "created_at": now_iso,
            }
            if insert_router_decision(connection, row):
                # Data capture A1: what the day's draw refused and considered, on its own row.
                prefilter.record(connection, decision_id=str(row["id"]), decision_kind=LS.DECISION_KIND,
                                 material=prefilter.decision_row_material(row, versions={"suggestion": LS.SUGGESTION_VERSION}),
                                 config=vault.config, at=now_iso)
                decision_state.record(connection, decision_id=str(row["id"]), decision_kind=LS.DECISION_KIND, config=vault.config,
                                      at=now_iso, material=decision_receipt)
            return card_view(connection, store.decision_for_day(connection, today))
    # Another call settled the day between the two reads (its decision, or a reservation): read it back.
    return _recovered(vault, repository, today=today, now_iso=now_iso)[1]


# =============================================================================
# The response
# =============================================================================


def respond(vault: Any, repository: Any, *, decision_id: str, response: str, candidate_ref: str | None = None,
            session_id: str | None = None, clock: Clock | None = None) -> dict[str, Any]:
    """Record the learner's one response to a shown card; a Start or an alternative names its lesson id.

    ``released`` is "Not now" on a pending card (a Start whose lesson never opened; landing ruling R2):
    the reservation is let go with one more row on the decision, the Start staying recorded.

    Teacher TE3b (§15.1a): a lesson offer drawn at a plan block boundary is answered here too, on its own
    ``plan_block`` decision (one response a decision), and its block ends with the answer, so the plan goes on at
    the next boundary (a Start: when the lesson closes; "Not now": at once, to the block the plan would serve)."""

    if not suggestions_enabled(vault):
        raise SuggestionError("suggestions_disabled", "Lesson suggestions are switched off.")
    if response not in ("accepted", "chose_alternative", "declined", "released"):
        raise SuggestionError("validation_error", f"unknown response {response!r}")
    env = PlanEnv(vault, repository, clock=clock, session_id=session_id)
    now_iso = env.now_iso()
    with repository.atomic():
        connection = repository.connection()
        decision = store.decision(connection, decision_id)
        if decision is None:
            decision = store.offer_decision(connection, decision_id)
        if decision is None or not _shown(decision):
            raise SuggestionError("not_found", "That suggestion isn't on your Today card.")
        if (decision["detail"] or {}).get("plan_offer") and response != "released" \
                and store.response_for(connection, decision_id) is None:
            # TE3b (Codex review F1, F2): an unanswered offer the plan took back (a question came first, or offers
            # were switched off) takes no answer; with offers off, none is answered before the plan takes it back.
            from learnloop.daily_plan import lesson_offer as LO

            if LO.withdrawn(connection, decision_id) is not None or not LO.offers_on(vault):
                raise SuggestionError("not_found", "That suggestion is no longer in your plan.")
        if response == "released":
            return _release(connection, decision, session_id=session_id, now_iso=now_iso)
        entries = (decision["detail"].get("card") or {}).get("candidates") or []
        primary, alternatives = entries[0], entries[1:]
        if response == "chose_alternative":
            chosen = next((entry for entry in alternatives if entry["ref"] == candidate_ref), None)
            if chosen is None:
                raise SuggestionError("validation_error", "That lesson wasn't one of the card's alternatives.")
        else:
            chosen = primary
        existing = store.response_for(connection, decision_id)
        if existing is not None:
            if existing["response"] != response or existing["candidate_ref"] != chosen["ref"]:
                raise SuggestionError("already_answered", "You already answered this suggestion.")
            return _response_view(existing, chosen)
        lesson_id = None
        offer_block = (decision["detail"] or {}).get("block_id") if (decision["detail"] or {}).get("plan_offer") else None
        stale = False
        if response in ("accepted", "chose_alternative"):
            # TE8a: a resume card's Start names the open lesson it picks up (the lesson screen then shows that lesson,
            # ``teacher.service``'s ``lesson_exists``); any other Start reserves a new lesson's id.
            lesson_id = str(chosen["lesson_id"]) if chosen.get("lesson_id") else f"les_{new_ulid().lower()}"
            stale = bool(chosen.get("lesson_id")) and not store.lesson_open(connection, lesson_id)
        if stale:
            # Closed (or gone) since the card was drawn: the card is taken back in this transaction (an ``expired`` row,
            # the plan's act, never the learner's answer) and nothing is resumed; the learner is told below.
            _withdraw_stale_resume(connection, decision, chosen, offer_block, now_iso=now_iso)
        else:
            store.insert_response(
                connection, decision_id=decision_id, response=response, candidate_ref=str(chosen["ref"]),
                learning_object_ids=list(chosen["learning_object_ids"]), responded_at=now_iso, lesson_id=lesson_id,
                session_id=session_id, detail={"card_hash": decision.get("card_hash"),
                                               **({"plan_offer": True, "block_id": offer_block} if offer_block else {})})
            if offer_block:
                from learnloop.daily_plan.lesson_offer import end_block

                end_block(connection, offer_block, response, at=now_iso)
            return _response_view(store.response_for(connection, decision_id), chosen)
    raise SuggestionError("not_found", "That lesson is already finished, so there is nothing to pick up.")


#: TE8a: why a resume card was taken back at its Start (its lesson had closed since the card was drawn).
RESUME_LESSON_CLOSED = "resume_lesson_closed"


def _withdraw_stale_resume(connection: Any, decision: Mapping[str, Any], chosen: Mapping[str, Any],
                           offer_block: str | None, *, now_iso: str) -> None:
    """TE8a: a resume card whose lesson is no longer open, taken back: an ``expired`` row naming why (never read as the
    learner's answer by the acceptance model or the decline recovery), and an offer's block ended ``withdrawn``."""

    store.insert_response(
        connection, decision_id=str(decision["id"]), response="expired", candidate_ref=str(chosen.get("ref") or ""),
        learning_object_ids=list(chosen.get("learning_object_ids") or []), responded_at=now_iso,
        detail={"reason": RESUME_LESSON_CLOSED, "lesson_id": chosen.get("lesson_id"),
                **({"plan_offer": True, "block_id": offer_block} if offer_block else {})})
    if offer_block:
        from learnloop.daily_plan.lesson_offer import WITHDRAWN, end_block

        end_block(connection, offer_block, WITHDRAWN, at=now_iso, reason=RESUME_LESSON_CLOSED)


def offer_card_view(block: Any) -> dict[str, Any]:
    """Teacher TE3b: a plan block's offer card (the step's and the plan view's), from the card its decision drew:
    "Learn *X* now? (about N min)" with the reason in plain words, Start, up to two alternatives and "Not now"."""

    record = dict((getattr(block, "chosen", None) or {}).get("lesson_offer") or {})
    entries = list((record.get("card") or {}).get("candidates") or [])
    if not entries:
        return {}
    minutes = max(1, int(round(float(getattr(block, "budget_minutes", LS.CARD_MINUTES) or LS.CARD_MINUTES))))
    as_of = str(getattr(block, "created_at", None) or "") or None
    return {"decision_id": getattr(block, "decision_ref", None), "block_id": getattr(block, "id", None),
            "day": None, "minutes": minutes, "why_label": WHY_LABEL,
            "suggestion": _card_entry(entries[0], as_of=as_of), "alternatives": [_card_entry(e, as_of=as_of) for e in entries[1:]],
            "pending_lesson": None, "answered": getattr(block, "outcome", None)}


def _release(connection: Any, decision: Mapping[str, Any], *, session_id: str | None,
             now_iso: str) -> dict[str, Any]:
    """Let a pending card's reservation go (the learner's "Not now" on it); idempotent."""

    existing = store.release_for(connection, decision["id"])
    if existing is not None:
        if existing["response"] != "released":
            raise SuggestionError("not_found", "That lesson is no longer on your Today card.")
        return {"decision_id": existing["decision_id"], "response": "released",
                "candidate_ref": existing["candidate_ref"], "lesson": None}
    view = card_view(connection, decision)
    lesson = (view or {}).get("pending_lesson")
    if lesson is None:
        raise SuggestionError("not_found", "There's no lesson waiting on your Today card for that suggestion.")
    candidate_ref = str((view or {}).get("suggestion", {}).get("ref") or "")
    store.insert_response(
        connection, decision_id=str(decision["id"]), response="released", candidate_ref=candidate_ref,
        learning_object_ids=list(lesson.get("learning_object_ids") or ()), responded_at=now_iso,
        session_id=session_id, detail={"reason": "not_now", "lesson_id": lesson.get("lesson_id"),
                                       "card_hash": decision.get("card_hash")})
    return {"decision_id": decision["id"], "response": "released", "candidate_ref": candidate_ref, "lesson": None}


def _response_view(row: Mapping[str, Any], chosen: Mapping[str, Any]) -> dict[str, Any]:
    lesson = None
    if row.get("lesson_id"):
        lesson = {"lesson_id": row["lesson_id"], "decision_id": row["decision_id"],
                  "learning_object_ids": json.loads(row["learning_object_ids_json"] or "[]"),
                  "title": chosen.get("title") or ""}
    return {"decision_id": row["decision_id"], "response": row["response"], "candidate_ref": row["candidate_ref"],
            "lesson": lesson}


__all__ = [
    "REASON_WORDS",
    "SuggestionError",
    "WHY_LABEL",
    "build_candidates",
    "missed_since",
    "reason_words",
    "card_view",
    "offer_card_view",
    "offers_in_objective",
    "reservation_problem",
    "respond",
    "suggestions_active",
    "suggestions_enabled",
    "today_suggestion",
]
