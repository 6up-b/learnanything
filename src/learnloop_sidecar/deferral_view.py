"""What "Not right now" does for one item at this vault's tag, read by the practice serve (to offer the control) and
the deferral RPC (to refuse or act): one predicate for both, in a module neither handler owns."""

from __future__ import annotations

from contextlib import closing
from typing import Any

from learnloop.algorithm_versions import not_right_now_on
from learnloop.clock import utc_now_iso
from learnloop.daily_plan.adherence.deferrals import checks_outlasted, deferral_refusal, next_backoff_until
from learnloop.db.connection import connect


def deferral_view(vault: Any, repository: Any, practice_item_id: str) -> dict[str, Any]:
    """What "Not right now" does for this item now, for the practice screen to offer it by: ``offered`` (the server's
    own refusal predicate), ``lets_go`` (the deferral passes the question: the plan skips it and serving holds it,
    from the tag; below it the screen keeps Skip beside it), ``ends_check_by`` (the earliest window of an open check
    the deferral would end, so the control says so before it is pressed)."""

    from learnloop.followup_serve.identity import is_generated_probe

    item = vault.practice_items.get(practice_item_id)
    lets_go = not_right_now_on(vault.config)
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        refusal = None if item is None else deferral_refusal(
            connection, item, generated_probe=is_generated_probe(repository, practice_item_id))
        ended = checks_outlasted(connection, practice_item_id, backoff_until=next_backoff_until(
            connection, practice_item_id), now_iso=utc_now_iso()) if lets_go and refusal is None else []
    return {"offered": item is not None and refusal is None, "refusal": refusal, "lets_go": lets_go,
            "ends_check_by": ended[0]["expires_at"] if ended else None}
