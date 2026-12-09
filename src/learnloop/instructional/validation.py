"""Post-import validation of an authored exercise against its request.

The implementation lives in ``learnloop.content.authoring.draft_validation``
so the interactive import job can validate a learner's pick against its
proposal.
"""
from __future__ import annotations

from learnloop.content.authoring.draft_validation import draft_validator

__all__ = ["draft_validator"]
