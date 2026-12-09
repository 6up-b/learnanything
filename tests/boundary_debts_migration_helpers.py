"""Migration 284's new objects (``284_lesson_boundary_debts_and_cold_outcomes.sql``): the upgrade diffs of earlier
migrations that run to the head leave them out, as they leave out every later migration's. None of the three tables is
behind the writer fence (no algorithm tag decides what they record), so none has a fence trigger."""

from __future__ import annotations

DEBTS = "lesson_boundary_debts"
ADMISSIONS = "cold_submission_admissions"
DISPOSITIONS = "cold_submission_dispositions"
DEBTS_AND_OUTCOMES_ADDED_OBJECTS = frozenset({
    DEBTS, f"{DEBTS}_open", f"sqlite_autoindex_{DEBTS}_1",
    ADMISSIONS, f"{ADMISSIONS}_at", f"{ADMISSIONS}_no_update", f"{ADMISSIONS}_no_delete",
    f"sqlite_autoindex_{ADMISSIONS}_1", f"sqlite_autoindex_{ADMISSIONS}_2",
    DISPOSITIONS, f"{DISPOSITIONS}_at", f"{DISPOSITIONS}_no_update", f"{DISPOSITIONS}_no_delete",
    f"sqlite_autoindex_{DISPOSITIONS}_1", f"sqlite_autoindex_{DISPOSITIONS}_2",
})
