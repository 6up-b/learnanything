"""Modelling-paper observation 22(c) and plan-review C2 (MP-30): the history report's calibration slopes.

Each drawn presentation writes two ``llm_history_v1`` receipts (the anchor ``H3`` and the drawn rung) under the same
model and prompt version, and the report's slopes grouped scored rows by version only, so each presentation's
outcome entered twice; the slopes also mixed repeats into what every other table of the report keeps on the
first-attempt split. Triage: ``docs/reviews/modelling-paper-findings-triage.md`` (22(c), C2, "Landing 2").
"""

from __future__ import annotations

import pytest

from learnloop.adaptive_difficulty.scoring import HISTORY_SUBJECT, version_points

_VERSIONS = {"model": "m", "prompt": "ad-llm-history-v1"}


def _row(receipt_id: str, forecaster: str, p: float, outcome: float, *, first: bool) -> dict:
    return {"receipt_id": receipt_id, "forecaster": forecaster, "p": p, "outcome": outcome,
            "first_attempt_lo": first, "status": "scored"}


@pytest.mark.xfail(strict=True, reason=(
    "MP-30: version_points counts each drawn presentation once per rung (H3 and the drawn H1 under one model|prompt) "
    "and reads repeats, giving three points where the first-attempt H3 slope has one"))
def test_mp30_the_slopes_read_one_point_per_first_attempt_presentation():
    rows = [_row("r_h3", HISTORY_SUBJECT, 0.7, 1.0, first=True),
            _row("r_h1", "llm_history_v1:H1", 0.4, 1.0, first=True),        # the same presentation's drawn rung
            _row("r_h3_repeat", HISTORY_SUBJECT, 0.9, 0.0, first=False)]   # a repeat attempt
    receipts = {row["receipt_id"]: {"id": row["receipt_id"], "forecaster": row["forecaster"], "versions": _VERSIONS}
                for row in rows}
    assert version_points(rows, receipts) == {"m|ad-llm-history-v1": [(0.7, 1.0)]}
