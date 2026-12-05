""""Not right now" in a stored plan: which of its open items the learner put off (from
``NOT_RIGHT_NOW_ALGORITHM_VERSION``), read where the plan is reconciled, so a plan built or served before the
deferral, or a deferral that named no session (the phone's), never serves the question during its backoff.

The plan appends ``item_displaced`` for such an item (reason :data:`PUT_OFF`); nothing it recorded earlier is
rewritten. The item comes back in a later plan once its backoff ends (serving's hold ends with it)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from learnloop.daily_plan.records import ORIGIN_LEARNER_PICK

#: The displacement reason of a put-off item.
PUT_OFF = "learner_deferred"


def deferrals(env: Any) -> dict[str, str]:
    """The items put off with "Not right now" and still in their backoff, with when (none below the tag), less any
    that is a cold check due now: that one is a measurement taken cold now, which the deferral would refuse, so the
    plan keeps it. A cold check due later exempts nothing: the question is displaced for its backoff, and the check is
    served when it falls due (the follow-up door never holds a cold check behind a deferral). The plan's session's
    frozen draft is read as submit reads it (``reveal_ledger.session_frozen_self_grade``)."""

    from learnloop.algorithm_versions import not_right_now_on
    from learnloop.attempts.reveal_ledger import session_frozen_self_grade
    from learnloop.scheduling.serving_exclusions import learner_deferrals
    from learnloop.serve_eligibility import cold_check_due_now

    if not not_right_now_on(env.vault.config):
        return {}
    now = env.now_iso()
    with env.repository.connection() as connection:
        deferred = learner_deferrals(connection, now_iso=now)

    def taken_cold(item_id: str) -> bool:
        submission_id, learner_answer_md = session_frozen_self_grade(env.repository, env.session_id, item_id)
        return cold_check_due_now(
            env.repository, practice_item_id=item_id, at=now,
            learning_object_id=getattr(env.vault.practice_items.get(item_id), "learning_object_id", None),
            submission_id=submission_id, learner_answer_md=learner_answer_md)

    return {item_id: at for item_id, at in deferred.items() if not taken_cold(item_id)}


def reason(item: Any, deferred: Mapping[str, str]) -> str | None:
    """:data:`PUT_OFF` for a planned item the learner put off, else None. A learner pick made after the deferral is the
    learner's own choice to take it after all."""

    deferred_at = deferred.get(item.practice_item_id)
    if deferred_at is None:
        return None
    return PUT_OFF if item.origin != ORIGIN_LEARNER_PICK or item.planned_at <= deferred_at else None


__all__ = ["PUT_OFF", "deferrals", "reason"]
