""""Not right now" in a stored plan: which of its open items the learner put off (from
``NOT_RIGHT_NOW_ALGORITHM_VERSION``), read where the plan is reconciled, so a plan built or served before the
deferral, or a deferral that named no session (the phone's), never serves the question during its backoff.

The plan appends ``item_displaced`` for such an item (reason :data:`PUT_OFF`); nothing it recorded earlier is
rewritten. The item comes back in a later plan once its backoff ends (serving's hold ends with it)."""

from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import Any

from learnloop.daily_plan.records import ORIGIN_LEARNER_PICK

#: The displacement reason of a put-off item.
PUT_OFF = "learner_deferred"


def deferrals(env: Any) -> dict[str, str]:
    """The items put off with "Not right now" and still in their backoff, with when (none below the tag)."""

    from learnloop.algorithm_versions import not_right_now_on
    from learnloop.scheduling.serving_exclusions import learner_deferrals

    if not not_right_now_on(env.vault.config):
        return {}
    with env.repository.connection() as connection:
        return learner_deferrals(connection, now_iso=env.now_iso())


def reason(item: Any, deferred: Mapping[str, str], cold_items: Collection[str]) -> str | None:
    """:data:`PUT_OFF` for a planned item the learner put off, else None. A cold check is never put off (the deferral
    was refused while it was due), and a learner pick made after the deferral is the learner's own choice to take it
    after all."""

    deferred_at = deferred.get(item.practice_item_id)
    if deferred_at is None or item.practice_item_id in cold_items:
        return None
    return PUT_OFF if item.origin != ORIGIN_LEARNER_PICK or item.planned_at <= deferred_at else None


__all__ = ["PUT_OFF", "deferrals", "reason"]
