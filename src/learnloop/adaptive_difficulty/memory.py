"""An unused, value-only FSRS fold over AD's admitted graded attempts.

The caller resolves revisions, grades and protection through AD's material view. This
module reads no vault or store; serving and replay must not import it before the memory
successor. Repeats belong in this fold even while D10 excludes them from AD's update.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

from learnloop.clock import parse_utc
from learnloop.db.evidence_cutoff import Cutoff
from learnloop.scheduling.family_memory_model import weights_digest
from learnloop.scheduling.fsrs import MemoryState, Rating, apply_review


@dataclass(frozen=True)
class MemoryAttempt:
    """Current corrected grade and resolved surface/revision, in the caller's tie order.

    ``admitted`` is material visibility, not AD measurement eligibility. A protected
    review must not create a key or change the elapsed time of any subsequent review.
    """

    attempt_id: str
    created_at: str
    practice_item_id: str
    surface_group: str
    rating: Rating | None
    admitted: bool


@dataclass(frozen=True)
class FoldState:
    state: MemoryState
    last_review_at: datetime
    review_count: int


@dataclass(frozen=True)
class MemoryFold:
    items: dict[str, FoldState]
    surfaces: dict[str, FoldState]
    weights_digest: str
    cutoff: Cutoff
    served_at: str


def memory_fold(attempts: Iterable[MemoryAttempt], weights: tuple[float, ...], *,
                served_at: str, as_of: str | None) -> MemoryFold:
    """Fold reviews strictly before a serve, using current corrections and explicit weights.

    ``ad_replay(as_of)`` names the inclusive replay horizon. The serve adds a strict
    boundary, so an equal-time review cannot become its own feature. Stable sorting by
    instant preserves the material view's application order among equal-time reviews.
    No reveal, reading or lesson is a review. The supplied grades, including repeats,
    carry ratings resolved by ``attempts.fsrs_rating_for_attempt`` (None for an ungraded
    row). The rating is a value because AD cannot import the evidence writer that owns
    that rule. No AD eligibility discount is invented here.
    """

    serve = parse_utc(served_at)
    if serve is None:
        raise ValueError("memory fold needs a readable serve time")
    cutoff = Cutoff.ad_replay(as_of)
    # Validate the horizon even for an empty history, as replay does before loading rows.
    cutoff.admits(served_at)
    reviews = []
    for attempt in attempts:
        if not attempt.admitted or attempt.rating is None or not cutoff.admits(attempt.created_at):
            continue
        at = parse_utc(attempt.created_at)
        if at is not None and at < serve:
            reviews.append((at, attempt))
    reviews.sort(key=lambda entry: entry[0])
    items: dict[str, FoldState] = {}
    surfaces: dict[str, FoldState] = {}
    for at, attempt in reviews:
        for states, key in ((items, attempt.practice_item_id), (surfaces, attempt.surface_group)):
            previous = states.get(key)
            elapsed = (at - previous.last_review_at).total_seconds() / 86400 if previous else 0.0
            state = apply_review(previous.state if previous else None, attempt.rating, elapsed, weights)
            states[key] = FoldState(state, at, previous.review_count + 1 if previous else 1)
    return MemoryFold(items, surfaces, weights_digest(weights), cutoff, served_at)
