"""What "Not right now" does for one item at this vault's tag, read by the practice serve (to offer the control), the
phone's waiting room (to list the item at all) and the deferral RPC (to refuse or act): one predicate for all three, in
a module none of their handlers owns."""

from __future__ import annotations

from contextlib import closing
from datetime import datetime
from typing import Any

from learnloop.algorithm_versions import not_right_now_on
from learnloop.clock import SystemClock
from learnloop.daily_plan.adherence.deferrals import deferral_refusal
from learnloop.db.connection import connect

#: The measurements with a deadline :func:`deadline_check` names.
COLD_FOLLOWUP = "cold_followup"
CHECK_ONCE = "check_once"
RANDOMIZED_CHECK = "randomized_check"
EXAM_ITEM = "exam_item"


def deadline_check(vault: Any, repository: Any, practice_item_id: str, *, now: datetime) -> str | None:
    """The measurement with a deadline ``practice_item_id`` is at ``now``, read from the vault's state, or None.

    * a due cold retry or certification check (``not_before`` passed, window open) that the one eligibility decision
      administers cold now: a check whose item cannot be cold now (its answer shown since it was set, practised since,
      or a display still covering it) is served as practice, so it is no measurement at this serve;
    * a due "Check once" (DL2; a lesson's delayed check is one) taken cold now;
    * the day's randomized check (RO5), open in today's plan;
    * an exam-class item: reserved for a goal's exam, or made from held-out material.

    A check that falls due later is none of these: the deferral holds the ordinary question, and the follow-up door
    never holds a cold check (``serving_exclusions.hold_deferred_followups``), so it is served when it falls due.
    Called inside the deferral's transaction, so the refusal and the write read one state."""

    from learnloop.serve_eligibility import COLD_CHECK, COLD_FOLLOWUP_TASK_KINDS, SERVE, FollowupTask, decide, gather

    item = vault.practice_items.get(practice_item_id)
    if item is None:
        return None
    at = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    tasks = [FollowupTask.from_row(row) for row in repository.open_followup_tasks_for_item(practice_item_id)]
    if any(task.kind in COLD_FOLLOWUP_TASK_KINDS and task.due(at) for task in tasks):
        decision = decide(gather(repository, practice_item_id=practice_item_id,
                                 learning_object_id=getattr(item, "learning_object_id", None), at=at), COLD_CHECK)
        if decision.verdict == SERVE and decision.task_ids:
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
    from learnloop.goals.exam_pool import reserved_item_ids

    if practice_item_id in reserved_item_ids(repository) or (
            held_out_selection_active(vault) and practice_item_id in held_out_items(vault, repository)):
        return EXAM_ITEM
    return None


def deferral_refusal_now(vault: Any, repository: Any, practice_item_id: str, *,
                         now: datetime | None = None) -> str | None:
    """Why the item cannot be put off now (a key of ``deferrals.NOT_DEFERRABLE``), or None: the server's one predicate
    over the vault's state. Inside the deferral's transaction it reads that transaction's state."""

    from learnloop.followup_serve.identity import is_generated_probe

    item = vault.practice_items.get(practice_item_id)
    if item is None:
        return None
    deadline = deadline_check(vault, repository, practice_item_id, now=now or SystemClock().now())
    generated = is_generated_probe(repository, practice_item_id)
    if repository.in_atomic():
        return deferral_refusal(repository.connection(), item, generated_probe=generated, deadline_check=deadline)
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        return deferral_refusal(connection, item, generated_probe=generated, deadline_check=deadline)


def deferral_view(vault: Any, repository: Any, practice_item_id: str) -> dict[str, Any]:
    """What "Not right now" does for this item now, for a surface to offer it by: ``offered`` (the server's own
    refusal predicate), ``refusal`` (its key; ``deferrals.NOT_DEFERRABLE`` holds its sentence, shown as ``reason``),
    ``lets_go`` (the deferral passes the question: the plan skips it and serving holds it, from the tag; below it the
    screen keeps Skip beside it)."""

    from learnloop.daily_plan.adherence.deferrals import NOT_DEFERRABLE

    item = vault.practice_items.get(practice_item_id)
    refusal = None if item is None else deferral_refusal_now(vault, repository, practice_item_id)
    return {"offered": item is not None and refusal is None, "refusal": refusal,
            "reason": NOT_DEFERRABLE.get(refusal) if refusal else None, "lets_go": not_right_now_on(vault.config)}
