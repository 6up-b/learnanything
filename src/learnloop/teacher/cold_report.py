"""The counters of what became of cold submissions, read from their stored admissions and dispositions alone.

Read-only. Per month: the admitted cold submissions (the denominator: distinct admissions decided ``admitted``,
accepted operations rather than deliveries, a resend adds none, unresolved ones stay in it); among them, by
disposition, the attempts recorded (and those that answered their measurement cold, from the measurement's own ledger),
the refusals at application, the resends refused, and the unresolved; across dispositions the overlap facts (some
provenance committed after admission; the decision changed by it), each naming the lessons whose rows (a reveal row of
the lesson, or another lesson's check) they were. Apart: submissions refused before grading on a lesson's row (a row
the refusal named). These count what happened; no acceptable rate is set. Attribution to replies the learner had not
opened is counted beside these, from facts recorded when each decision was taken (``teacher.lesson_reply_report``).
"""

from __future__ import annotations

import json
from collections import Counter
from typing import Any

from learnloop.attempts import cold_outcomes as CO

FIGURES = ("admitted", "attempt_recorded", "answered_cold", "refused_at_application", "refused_on_resend",
           "unresolved", "with_late_rows", "late_decisive", "refused_before_grading_on_a_lesson_row")
LESSON_LISTS = ("late", "decisive", "refused_before_grading")


def report(repository: Any) -> dict[str, Any]:
    months: dict[str, Counter] = {}
    named: dict[str, dict[str, set[str]]] = {}
    with repository.connection() as connection:
        if connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
                              (CO.ADMISSIONS,)).fetchone() is not None:
            rows = connection.execute(
                f"SELECT substr(a.admitted_at, 1, 7), a.decision, a.measurement_key, a.practice_item_id, "
                f"a.refusal_reveal_ids_json, d.disposition, d.attempt_id, d.late_reveal_ids_json, "
                f"d.late_check_ids_json, d.late_decisive FROM {CO.ADMISSIONS} a "
                f"LEFT JOIN {CO.DISPOSITIONS} d ON d.admission_id = a.id ORDER BY a.admitted_at, a.id").fetchall()
        else:
            rows = []
        for month, decision, key, item_id, refusal_json, disposition, attempt_id, late_json, checks_json, decisive \
                in rows:
            counts = months.setdefault(month, Counter())
            lessons = named.setdefault(month, {kind: set() for kind in LESSON_LISTS})
            if decision == CO.REFUSED_BEFORE_GRADING:
                refused_on = CO.lesson_names(connection, json.loads(refusal_json or "[]"), ())
                if refused_on:
                    counts["refused_before_grading_on_a_lesson_row"] += 1
                    lessons["refused_before_grading"] |= refused_on
                continue
            counts["admitted"] += 1
            if disposition is None:
                counts["unresolved"] += 1
                continue
            counts[disposition] += 1
            if disposition == CO.ATTEMPT_RECORDED and _answered_cold(connection, key, item_id, attempt_id):
                counts["answered_cold"] += 1
            late, checks = json.loads(late_json or "[]"), json.loads(checks_json or "[]")
            late_lessons = CO.lesson_names(connection, late, checks)
            if late or checks:
                counts["with_late_rows"] += 1
                lessons["late"] |= late_lessons
            if decisive:
                counts["late_decisive"] += 1
                lessons["decisive"] |= late_lessons
    out = {month: {**{name: counts.get(name, 0) for name in FIGURES},
                   "lessons": {kind: sorted(ids) for kind, ids in named[month].items()}}
           for month, counts in sorted(months.items())}
    lines = [f"cold submissions {month}: {e['admitted']} admitted; {e['attempt_recorded']} recorded "
             f"({e['answered_cold']} answered cold), {e['refused_at_application']} refused at application, "
             f"{e['refused_on_resend']} refused on resend, {e['unresolved']} unresolved; {e['with_late_rows']} with "
             f"exposure committed after admission ({e['late_decisive']} decisive); "
             f"{e['refused_before_grading_on_a_lesson_row']} refused before grading on a lesson's row"
             for month, e in out.items()]
    return {"months": out, "lines": lines}


def _answered_cold(connection: Any, key: str, item_id: str, attempt_id: str | None) -> bool:
    """Whether the recorded attempt answered its measurement cold, as that measurement's own ledger says: the cold task
    consumed by it, or the delayed check answered by it unprimed with no exposure recorded."""

    if not attempt_id:
        return False
    if key.startswith("followup_task:"):
        row = connection.execute("SELECT consumed_attempt_id FROM followup_tasks WHERE id = ?",
                                 (key[len("followup_task:"):],)).fetchone()
        return row is not None and row[0] == attempt_id
    primed = connection.execute("SELECT primed FROM practice_attempts WHERE id = ?", (attempt_id,)).fetchone()
    exposed = connection.execute("SELECT 1 FROM lesson_delayed_checks WHERE item_id = ? AND event = 'exposed' LIMIT 1",
                                 (item_id,)).fetchone()
    return primed is not None and not primed[0] and exposed is None


__all__ = ["FIGURES", "report"]
