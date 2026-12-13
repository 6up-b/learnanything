"""What a submission knew of the reveal verdicts, and the record it keeps of it.

At the reveal adjudication's tag a submission reads the verdicts at or below the largest verdict sequence stored when
it began (its watermark), so the priming it records is decided by exactly those verdicts, whatever lands while it is
graded. The watermark and the verdicts applied are recorded with the attempt (``reveal_watermarks``, in the attempt's
own transaction) and kept on its debug payload; a replay carries them forward verbatim and never re-reads them. Every
later read as of the attempt (its check-once, its coldness receipt, its independence, the lesson-weight and field
replays) applies only the verdicts at or below that watermark. Below the tag nothing is stamped or recorded.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from learnloop.clock import Clock, utc_now_iso
from learnloop.db.stores.reveal_verdicts import current_watermark, record_watermark
from learnloop.serve_eligibility import LIVE, Knowledge, repository_knowledge, through


def stamp_watermark(repository: Any, draft: Any) -> Any:
    """``draft`` with the watermark it decides by (the largest verdict sequence now), once; unchanged below the tag."""

    if draft.reveal_watermark is not None or not repository_knowledge(repository).reads:
        return draft
    with repository.connection() as connection:
        return replace(draft, reveal_watermark=current_watermark(connection))


def decision_knowledge(repository: Any, draft: Any) -> Knowledge:
    """What a submission's decision reads: the verdicts at or below its watermark (live before it is stamped); none
    below the tag."""

    known = repository_knowledge(repository)
    if not known.reads:
        return known
    return LIVE if draft.reveal_watermark is None else through(draft.reveal_watermark)


def record_attempt_knowledge(repository: Any, attempt_id: str, draft: Any, *, clock: Clock | None = None) -> None:
    """Record what the attempt knew, in its transaction. A watermark of 0 (no verdict existed) needs no row: an
    attempt without one knows none."""

    if not draft.reveal_watermark:
        return
    with repository.atomic():
        record_watermark(repository.connection(), owner_kind="attempt", owner_id=attempt_id,
                         watermark=int(draft.reveal_watermark), verdict_ids=list(draft.reveal_verdict_ids),
                         primed_by=primed_by(draft), recorded_at=utc_now_iso(clock))


def primed_by(draft: Any) -> str | None:
    if not draft.primed or draft.auto_primed_reveal_total is None:
        return None
    return "verdict" if draft.reveal_given else "count"


def payload_reveal_facts(draft: Any) -> dict[str, Any]:
    """The attempt's debug payload keys for what decided its priming: the verdicts, where verdicts were in force, then
    whether lesson replies the learner had not opened decided it, where that was recorded
    (``attempts.lesson_priming``). None of either otherwise, so such a payload is unchanged."""

    from learnloop.attempts import lesson_priming

    verdicts = {} if not draft.reveal_verdict_ids else {
        "reveal_verdict_ids": list(draft.reveal_verdict_ids), "reveal_primed_by": primed_by(draft),
        "reveal_given": bool(draft.reveal_given), "reveal_watermark": draft.reveal_watermark}
    return {**verdicts, **lesson_priming.payload_facts(draft)}


def recorded_primed_by(payload: Mapping[str, Any]) -> str | None:
    """What made an attempt practice with help, from its debug payload: ``verdict`` (a verdict in force at submit),
    ``count`` (the ledger's rows alone: no verdict was in force, or none decided it), or None (not made so by help)."""

    if payload.get("reveal_verdict_ids"):
        primed = payload.get("reveal_primed_by")
        return str(primed) if primed in ("verdict", "count") else None
    return "count" if isinstance(payload.get("auto_primed_reveal_total"), (int, float)) else None


def replayed_reveal_facts(payload: Mapping[str, Any]) -> dict[str, Any]:
    """The replay draft's reveal facts and lesson-reply priming record, read back from the recorded payload (never
    re-derived)."""

    from learnloop.attempts import lesson_priming

    return {"reveal_verdict_ids": tuple(str(value) for value in payload.get("reveal_verdict_ids") or ()),
            "reveal_given": bool(payload.get("reveal_given")),
            "reveal_watermark": payload.get("reveal_watermark"), **lesson_priming.replayed_facts(payload)}


__all__ = [
    "decision_knowledge",
    "payload_reveal_facts",
    "primed_by",
    "record_attempt_knowledge",
    "recorded_primed_by",
    "replayed_reveal_facts",
    "stamp_watermark",
]
