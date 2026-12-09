"""The attempt validator's refusals, apart from the validator so the record of a cold submission
(``attempts.cold_outcomes``) can name them without importing it."""

from __future__ import annotations

from typing import Any


class AttemptValidationError(ValueError):
    pass


class EligibilityRefused(AttemptValidationError):
    """Submit's eligibility decision refused the draft: at the door before grading (``stage`` ``door``), or after the
    door admitted it (``application``: the graded door's own check before it applies, or the application's in its
    transaction). Every handler of :class:`AttemptValidationError` handles it unchanged; it carries the decision so
    the door's record of a cold submission can be written after the application's transaction rolled back."""

    def __init__(self, message: str, *, decision: Any, stage: str) -> None:
        super().__init__(message)
        self.decision = decision
        self.stage = stage


__all__ = ["AttemptValidationError", "EligibilityRefused"]
