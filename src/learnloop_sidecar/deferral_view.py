"""What "Not right now" does for one item at this vault's tag, read by the practice serve (to offer the control), the
phone's waiting room (to list the item at all) and the deferral RPC (to refuse or act): one predicate for all three, in
a module none of their handlers owns."""

from __future__ import annotations

from collections.abc import Mapping
from contextlib import closing
from datetime import datetime
from typing import Any

from learnloop.algorithm_versions import not_right_now_on
from learnloop.clock import SystemClock
from learnloop.content.sources.exam_material import HELD_CHECK, held_item
from learnloop.daily_plan.adherence.deferrals import deferral_refusal
from learnloop.db.connection import connect

#: The measurements with a deadline :func:`deadline_check` names.
COLD_FOLLOWUP = "cold_followup"
CHECK_ONCE = "check_once"
RANDOMIZED_CHECK = "randomized_check"
EXAM_ITEM = "exam_item"
DELAYED_CHECK = "delayed_check"


def frozen_self_grade(disclosure: Mapping[str, Any] | None, practice_item_id: str,
                      submission_id: str | None = None) -> tuple[str | None, str | None]:
    """The retry key and trace a plain self-grade frozen for this item would submit: the identity its own disclosure
    rows carry, which submit exempts (``serve_eligibility.attributable_disclosure_ids``). ``disclosure`` is the
    session checkpoint's frozen self-grade as ``sessions.draft_self_grade_disclosure`` reads it (the caller reads it:
    the session handlers import this module). ``(None, None)`` without one, for another item, or when
    ``submission_id`` names another draft."""

    from learnloop.attempts.trace_evidence import compose_learner_trace

    if disclosure is None or disclosure["practice_item_id"] != practice_item_id or (
            submission_id is not None and disclosure["submission_id"] != submission_id):
        return None, None
    return disclosure["submission_id"], compose_learner_trace(disclosure["answer_md"], disclosure["explanation_md"])


def deadline_check(vault: Any, repository: Any, practice_item_id: str, *, now: datetime,
                   submission_id: str | None = None, learner_answer_md: str | None = None) -> str | None:
    """The measurement with a deadline ``practice_item_id`` is at ``now``, read from the vault's state, or None.

    * a due cold retry or certification check (``not_before`` passed, window open) that the one eligibility decision
      administers cold now: a check whose item cannot be cold now (its answer shown since it was set, practised since,
      or a display still covering it) is served as practice, so it is no measurement at this serve;
    * a due "Check once" (DL2; a lesson's delayed check is one) taken cold now;
    * the day's randomized check (RO5), open in today's plan;
    * an item an assessment holds (``exam_material.held_items``: reserved for a goal's exam, or a lesson's delayed
      check from its serve to its answer), or one made from held-out material.

    A check that falls due later is none of these: the deferral holds the ordinary question, and the follow-up door
    never holds a cold check (``serving_exclusions.hold_deferred_followups``), so it is served when it falls due.
    ``submission_id`` and ``learner_answer_md``: the draft's frozen self-grade (:func:`frozen_self_grade`), whose own
    disclosure is exempt here as at submit; without them a display of the key would make the check practice here
    while the answer, submitted, is taken cold. Reads only: the deferral asks it before preparing anything, and again
    inside its transaction."""

    from learnloop.serve_eligibility import cold_check_due_now

    item = vault.practice_items.get(practice_item_id)
    if item is None:
        return None
    # The held class first: the same membership every assessment door asks, so a check held from its serve is a
    # check here whatever its own Check once's state reads.
    held = held_item(repository, practice_item_id)
    if held is not None:
        return DELAYED_CHECK if held == HELD_CHECK else EXAM_ITEM
    if cold_check_due_now(repository, practice_item_id=practice_item_id,
                          learning_object_id=getattr(item, "learning_object_id", None),
                          at=now.strftime("%Y-%m-%dT%H:%M:%SZ"), submission_id=submission_id,
                          learner_answer_md=learner_answer_md):
        return COLD_FOLLOWUP
    from learnloop.intent.checks import served_check

    check = served_check(vault, repository, practice_item_id, now=now)
    if check is not None and check.get("cold"):
        return CHECK_ONCE
    from learnloop.clock import FrozenClock
    from learnloop.daily_plan.engine import PlanEnv, open_randomized_check

    if open_randomized_check(PlanEnv(vault=vault, repository=repository, clock=FrozenClock(now)), practice_item_id):
        return RANDOMIZED_CHECK
    from learnloop.content.sources.exam_material import held_out_items, held_out_selection_active

    if held_out_selection_active(vault) and practice_item_id in held_out_items(vault, repository):
        return EXAM_ITEM
    return None


def deferral_refusal_now(vault: Any, repository: Any, practice_item_id: str, *, now: datetime | None = None,
                         disclosure: Mapping[str, Any] | None = None, submission_id: str | None = None) -> str | None:
    """Why the item cannot be put off now (a key of ``deferrals.NOT_DEFERRABLE``), or None: the server's one predicate
    over the vault's state. Inside the deferral's transaction it reads that transaction's state.

    None below ``NOT_RIGHT_NOW_ALGORITHM_VERSION``: there every deferral is accepted and recorded, as by the
    predecessor (its row drives the backoff and the third deferral's triage, so refusing one would change what an
    older vault's records mean). ``disclosure`` (the session checkpoint's frozen self-grade) and ``submission_id`` name
    the draft being put off, so its own disclosure is judged as submit judges it (:func:`frozen_self_grade`)."""

    from learnloop.followup_serve.identity import is_generated_probe

    item = vault.practice_items.get(practice_item_id)
    if item is None or not not_right_now_on(vault.config):
        return None
    key, trace = frozen_self_grade(disclosure, practice_item_id, submission_id)
    deadline = deadline_check(vault, repository, practice_item_id, now=now or SystemClock().now(),
                              submission_id=key, learner_answer_md=trace)
    # A lesson's delayed check is stored as a generated probe, but it is a check, not part of a diagnosis: refused
    # with the check's sentence.
    generated = deadline != DELAYED_CHECK and is_generated_probe(repository, practice_item_id)
    if repository.in_atomic():
        return deferral_refusal(repository.connection(), item, generated_probe=generated, deadline_check=deadline)
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        return deferral_refusal(connection, item, generated_probe=generated, deadline_check=deadline)


def deferral_view(vault: Any, repository: Any, practice_item_id: str, *,
                  disclosure: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """What "Not right now" does for this item now, for a surface to offer it by: ``offered`` (the server's own
    refusal predicate), ``refusal`` (its key; ``deferrals.NOT_DEFERRABLE`` holds its sentence, shown as ``reason``),
    ``lets_go`` (the deferral passes the question: the plan skips it and serving holds it, from the tag; below it the
    screen keeps Skip beside it)."""

    from learnloop.daily_plan.adherence.deferrals import NOT_DEFERRABLE

    item = vault.practice_items.get(practice_item_id)
    refusal = None if item is None else deferral_refusal_now(vault, repository, practice_item_id, disclosure=disclosure)
    return {"offered": item is not None and refusal is None, "refusal": refusal,
            "reason": NOT_DEFERRABLE.get(refusal) if refusal else None, "lets_go": not_right_now_on(vault.config)}
