"""Claim feedback on the review that resolves it.

When a review resolves a scope the learner marked as
known ("I know this", or "too easy" on an item: a ``self_report``
assumption), that review's feedback says so in one quiet line: "You marked
this as known; this check: missed". Accuracy feedback on a claim is what
raises self-assessment validity. Nothing else is shown: no score, no
calibration figure, no trait label.

Display only, read after grading from the placement ledger: the line is
never an input to grading, to mastery or to the resolution itself, and the
grader never sees the claim. It appears on the one attempt the placement
state names as the assumption's resolving attempt, so it never repeats on a
later or unrelated review; a miss whose diagnosis has not landed has no
resolving attempt yet, so its line appears once the diagnosis decides it (on
the next open of that review's feedback). Placement is read as it stands NOW,
not at the review's own time: a miss the diagnosis wait decides (its deadline
passes with the diagnosis still queued) is resolved only after the review, so
the review is matched by ``resolving_attempt_id`` against the current state.

Gated with the claim fixes, under their kill switch
(``learnloop.learner.mastery.claim_fixes_live``); placement off, nothing.
"""

from __future__ import annotations

from typing import Any

from learnloop.db.repositories import Repository
from learnloop.learner.mastery import claim_fixes_live
from learnloop.placement.state import load_placement_state, placement_active
from learnloop.vault.models import LoadedVault

#: The assumption source a learner's own "I know this" / "too easy" writes.
_LEARNER_CLAIM_SOURCE = "self_report"

#: The resolved statuses, worded as the review reads them.
_CHECK_WORDS = {"passed": "passed", "failed": "missed"}


def claim_check(
    vault: LoadedVault, repository: Repository, attempt_id: str, *, now_iso: str | None = None
) -> dict[str, Any] | None:
    """The claim line for the review ``attempt_id``, or None when it resolves no claim.

    ``now_iso`` (default: the wall clock) is when placement is evaluated: the
    review's own time would still see a timeout-decided miss as pending."""

    if not claim_fixes_live(vault) or not placement_active(vault):
        return None
    if repository.fetch_practice_attempt(attempt_id) is None:
        return None
    state = load_placement_state(vault, repository, now_iso=now_iso)
    for assumption in state.assumptions:
        if (
            assumption.source == _LEARNER_CLAIM_SOURCE
            and assumption.resolving_attempt_id == attempt_id
            and assumption.status in _CHECK_WORDS
        ):
            check = _CHECK_WORDS[assumption.status]
            return {
                "claim": "marked_known",
                "check": check,
                "line": f"You marked this as known; this check: {check}.",
            }
    return None


__all__ = ["claim_check"]
