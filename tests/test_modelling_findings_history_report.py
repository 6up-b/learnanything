"""Modelling-paper observation 22(c) and plan-review C2 (MP-30): the history report's calibration slopes.

Each drawn presentation writes two ``llm_history_v1`` receipts (the anchor ``H3`` and the drawn rung) under the same
model and prompt version, and the report's slopes grouped scored rows by version only, so each presentation's
outcome entered twice; the slopes also mixed repeats into what every other table of the report keeps on the
first-attempt split. Triage: ``docs/reviews/modelling-paper-findings-triage.md`` (22(c), C2, "Landing 2").
"""

from __future__ import annotations

from learnloop.adaptive_difficulty.scoring import HISTORY_SUBJECT, version_points

_VERSIONS = {"model": "m", "prompt": "ad-llm-history-v1"}


def _row(receipt_id: str, forecaster: str, p: float, outcome: float, *, first: bool) -> dict:
    return {"receipt_id": receipt_id, "forecaster": forecaster, "p": p, "outcome": outcome,
            "first_attempt_lo": first, "status": "scored"}


def test_mp30_the_slopes_read_one_point_per_first_attempt_presentation():
    """Before landing 2, ``version_points`` gave three points here (both rungs and the repeat) where the first-attempt
    H3 slope has one."""

    rows = [_row("r_h3", HISTORY_SUBJECT, 0.7, 1.0, first=True),
            _row("r_h1", "llm_history_v1:H1", 0.4, 1.0, first=True),        # the same presentation's drawn rung
            _row("r_h3_repeat", HISTORY_SUBJECT, 0.9, 0.0, first=False)]   # a repeat attempt
    receipts = {row["receipt_id"]: {"id": row["receipt_id"], "forecaster": row["forecaster"], "versions": _VERSIONS}
                for row in rows}
    assert version_points(rows, receipts) == {"m|ad-llm-history-v1": [(0.7, 1.0)]}


def test_mp30_the_forecast_audit_sweep_reads_the_reports_points(tmp_path):
    """The forecast audit's prior sweep (``learnloop ad forecast-audit --mode prior-sweep``) refits the report's
    calibration slopes at several prior scales; at scale 1 it is the report's fit, so both read one population."""

    from contextlib import closing
    from datetime import timedelta

    from learnloop.adaptive_difficulty.history_audit import run_audit
    from learnloop.adaptive_difficulty.scoring import history_report
    from learnloop.db.connection import connect
    from learnloop.db.repositories import Repository
    from learnloop.vault.loader import load_vault

    from tests.modelling_findings_helpers import history_presentation_vault

    paths, start = history_presentation_vault(tmp_path)
    vault = load_vault(paths.root)
    repository = Repository(paths.sqlite_path)
    with closing(connect(paths.sqlite_path, read_only=True)) as connection:
        report = history_report(connection, vault, repository, now=(start + timedelta(days=4)).isoformat())
    sweep = run_audit(vault, repository, mode="prior-sweep")
    assert sweep["sweep"]["1.0"] == report["calibration_slopes"]
