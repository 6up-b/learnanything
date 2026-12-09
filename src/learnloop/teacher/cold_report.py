"""The counters of what became of cold submissions, and of exposure from a lesson reply the learner had not opened.

Read-only. Per month: the admitted cold submissions (the denominator: distinct admissions decided ``admitted``,
accepted operations rather than deliveries, a resend adds none, unresolved ones stay in it); among them, by
disposition, the attempts recorded (and those that answered their measurement cold, from the measurement's own ledger),
the refusals at application, the resends refused, and the unresolved; across dispositions the overlap facts (some
provenance committed after admission; the decision changed by it), each naming the lessons whose rows they were.
Apart: submissions refused before grading on a lesson's row (a row the refusal named); attempts primed by a lesson's
row of a reply the learner had not opened before the attempt; and cold or generated checks withdrawn or recorded
exposed on such a row before any attempt. "Not opened" is the lesson screen's foreground intervals: no foreground
interval of that lesson ends after the row and starts by the moment in question (a proxy: an interval shows the lesson
was in front of the learner, not that the reply was read). These count what happened; no acceptable rate is set.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable, Mapping
from typing import Any

from learnloop import serve_eligibility
from learnloop.attempts import cold_outcomes as CO
from learnloop.clock import parse_utc

FIGURES = ("admitted", "attempt_recorded", "answered_cold", "refused_at_application", "refused_on_resend",
           "unresolved", "with_late_rows", "late_decisive", "refused_before_grading_on_a_lesson_row",
           "primed_by_an_unopened_lesson_reply", "checks_ended_by_an_unopened_lesson_reply")
LESSON_LISTS = ("late", "decisive", "refused_before_grading", "primed", "checks_ended")


def report(repository: Any) -> dict[str, Any]:
    months: dict[str, Counter] = {}
    named: dict[str, dict[str, set[str]]] = {}

    def at(month: str) -> tuple[Counter, dict[str, set[str]]]:
        return months.setdefault(month, Counter()), named.setdefault(month, {kind: set() for kind in LESSON_LISTS})

    with repository.connection() as connection:
        if _table(connection, CO.ADMISSIONS):
            _submissions(connection, at)
        intervals = _intervals(connection)
    _primed_attempts(repository, intervals, at)
    _ended_checks(repository, intervals, at)
    out = {month: {**{name: counts.get(name, 0) for name in FIGURES},
                   "lessons": {kind: sorted(ids) for kind, ids in named[month].items()}}
           for month, counts in sorted(months.items())}
    lines = [f"cold submissions {month}: {e['admitted']} admitted; {e['attempt_recorded']} recorded "
             f"({e['answered_cold']} answered cold), {e['refused_at_application']} refused at application, "
             f"{e['refused_on_resend']} refused on resend, {e['unresolved']} unresolved; {e['with_late_rows']} with "
             f"exposure committed after admission ({e['late_decisive']} decisive); "
             f"{e['refused_before_grading_on_a_lesson_row']} refused before grading on a lesson's row; "
             f"{e['primed_by_an_unopened_lesson_reply']} attempts primed by an unopened lesson reply; "
             f"{e['checks_ended_by_an_unopened_lesson_reply']} checks ended by one" for month, e in out.items()]
    return {"months": out, "lines": lines}


def _table(connection: Any, name: str) -> bool:
    return connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)).fetchone() \
        is not None


def _submissions(connection: Any, at: Any) -> None:
    rows = connection.execute(
        f"SELECT substr(a.admitted_at, 1, 7), a.decision, a.measurement_key, a.practice_item_id, "
        f"a.refusal_reveal_ids_json, d.disposition, d.attempt_id, d.late_reveal_ids_json, d.late_check_ids_json, "
        f"d.late_decisive FROM {CO.ADMISSIONS} a LEFT JOIN {CO.DISPOSITIONS} d ON d.admission_id = a.id "
        f"ORDER BY a.admitted_at, a.id").fetchall()
    bases = CO._reveal_bases(connection, {rid for row in rows for column in (4, 7) if row[column]
                                          for rid in json.loads(row[column])})
    for month, decision, key, item_id, refusal_json, disposition, attempt_id, late_json, checks_json, decisive in rows:
        counts, named = at(month)
        if decision == CO.REFUSED_BEFORE_GRADING:
            lessons = _lessons_of(json.loads(refusal_json or "[]"), bases)
            if lessons:
                counts["refused_before_grading_on_a_lesson_row"] += 1
                named["refused_before_grading"] |= lessons
            continue
        counts["admitted"] += 1
        if disposition is None:
            counts["unresolved"] += 1
            continue
        counts[disposition] += 1
        if disposition == CO.ATTEMPT_RECORDED and _answered_cold(connection, key, item_id, attempt_id):
            counts["answered_cold"] += 1
        late = json.loads(late_json or "[]")
        if late or json.loads(checks_json or "[]"):
            counts["with_late_rows"] += 1
            named["late"] |= _lessons_of(late, bases)
        if decisive:
            counts["late_decisive"] += 1
            named["decisive"] |= _lessons_of(late, bases)


def _lessons_of(ids: Iterable[str], bases: Mapping[str, str]) -> set[str]:
    return {bases[rid][len("lesson:"):] for rid in ids if bases.get(rid, "").startswith("lesson:")}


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


# -- "not opened" ------------------------------------------------------------------------------------------------------


def _stamp(value: Any) -> str | None:
    """A stamp in the ledger's form (the screen's own clock writes the intervals in any ISO form)."""

    try:
        when = parse_utc(str(value)) if value else None
    except ValueError:
        return None
    return None if when is None else when.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _intervals(connection: Any) -> dict[str, list[tuple[str, str]]]:
    if not _table(connection, "lesson_activity_intervals"):
        return {}
    out: dict[str, list[tuple[str, str]]] = {}
    for lesson_id, started, ended in connection.execute(
            "SELECT lesson_id, started_at, ended_at FROM lesson_activity_intervals WHERE foreground = 1"):
        start, end = _stamp(started), _stamp(ended)
        if start and end:
            out.setdefault(str(lesson_id), []).append((start, end))
    return out


def _unopened(row: Any, by: str, intervals: Mapping[str, list[tuple[str, str]]]) -> str | None:
    """The lesson of a lesson's reveal row whose lesson shows no foreground interval ending after the row and starting
    by ``by``, else None."""

    basis = str((row.get("basis") if isinstance(row, Mapping) else getattr(row, "basis", None)) or "")
    if not basis.startswith("lesson:"):
        return None
    created = _stamp(row.get("created_at") if isinstance(row, Mapping) else getattr(row, "created_at", None))
    lesson_id = basis[len("lesson:"):]
    if created is None:
        return None
    opened = any(end > created and start <= by for start, end in intervals.get(lesson_id, ()))
    return None if opened else lesson_id


def _counted_rows(repository: Any, *, item_id: str, learning_object_id: str | None, until: str,
                  previous: tuple[str, str] | None, knowledge: Any) -> tuple[Any, ...]:
    """The rows submit's exposure counted on the item at ``until``, its window opened by ``previous`` (the item's attempt
    before, or None)."""

    inputs = serve_eligibility.gather(repository, practice_item_id=item_id, learning_object_id=learning_object_id,
                                      at=until, window_until=until, knowledge=knowledge)
    from dataclasses import replace

    return serve_eligibility.submit_exposure(replace(inputs, last_attempt=previous)).counted


def _primed_attempts(repository: Any, intervals: Mapping[str, list[tuple[str, str]]], at: Any) -> None:
    known = serve_eligibility.repository_knowledge(repository)
    with repository.connection() as connection:
        attempts = connection.execute(
            "SELECT id, practice_item_id, learning_object_id, created_at FROM practice_attempts WHERE primed = 1 "
            "ORDER BY created_at, rowid").fetchall()
        watermarks = _watermarks(connection)
        for attempt_id, item_id, learning_object_id, created in attempts:
            previous = connection.execute(
                "SELECT id, created_at FROM practice_attempts WHERE practice_item_id = ? AND id != ? AND "
                "(created_at < ? OR (created_at = ? AND rowid < (SELECT rowid FROM practice_attempts WHERE id = ?))) "
                "ORDER BY created_at DESC, rowid DESC LIMIT 1", (item_id, attempt_id, created, created, attempt_id)
            ).fetchone()
            knowledge = known if not known.reads else serve_eligibility.through(watermarks.get(str(attempt_id), 0))
            rows = _counted_rows(repository, item_id=str(item_id), learning_object_id=learning_object_id,
                                 until=str(created), previous=(str(previous[0]), str(previous[1])) if previous
                                 else None, knowledge=knowledge)
            lessons = {lesson for row in rows if (lesson := _unopened(row, str(created), intervals))}
            if lessons:
                counts, named = at(str(created)[:7])
                counts["primed_by_an_unopened_lesson_reply"] += 1
                named["primed"] |= lessons


def _watermarks(connection: Any) -> dict[str, int]:
    if not _table(connection, "reveal_watermarks"):
        return {}
    return {str(owner): int(mark) for owner, mark in connection.execute(
        "SELECT owner_id, watermark FROM reveal_watermarks WHERE owner_kind = 'attempt'")}


def _ended_checks(repository: Any, intervals: Mapping[str, list[tuple[str, str]]], at: Any) -> None:
    """Cold checks withdrawn, and generated delayed checks recorded exposed by anything but an answer, on an unopened
    lesson reply's row, with no attempt on the item between the check's creation and its end (a generated check's item
    exists only once it is published, and an exposure its answer found is recorded as the answer's)."""

    from learnloop.attempts.delayed_check_exposure import answer_provenance
    from learnloop.diagnosis.remediation import WITHDRAWN_COLD_RETRY_OUTCOME

    with repository.connection() as connection:
        tasks = connection.execute(
            "SELECT id, kind, selected_item_id, learning_object_id, created_at, updated_at FROM followup_tasks "
            "WHERE status = 'expired' AND consumed_attempt_id IS NULL AND selected_item_id IS NOT NULL").fetchall()
        outcomes = {str(row[0]): json.loads(row[1] or "{}") for row in connection.execute(
            "SELECT followup_task_id, detail_json FROM causal_cold_outcomes WHERE outcome = ?",
            (WITHDRAWN_COLD_RETRY_OUTCOME,))} if _table(connection, "causal_cold_outcomes") else {}
        exposures = connection.execute(
            "SELECT lesson_id, node_id, item_id, created_at, detail_json FROM lesson_delayed_checks "
            "WHERE event = 'exposed' AND source = 'generated' AND item_id IS NOT NULL").fetchall() \
            if _table(connection, "lesson_delayed_checks") else []
        reveal = {str(row["id"]): dict(row) for row in map(_row(connection), connection.execute(
            "SELECT id, basis, created_at FROM reveal_events WHERE basis LIKE 'lesson:%'"))}

        def attempted(item_id: str, since: str, until: str) -> bool:
            return connection.execute(
                "SELECT 1 FROM practice_attempts WHERE practice_item_id = ? AND created_at > ? AND created_at <= ? "
                "LIMIT 1", (item_id, since, until)).fetchone() is not None

        for task_id, kind, item_id, learning_object_id, created, ended in tasks:
            if attempted(str(item_id), str(created), str(ended)):
                continue
            if str(task_id) in outcomes:  # a withdrawn cold retry names the rows its withdrawal counted
                rows = [reveal[rid] for rid in outcomes[str(task_id)].get("reveal_event_ids") or () if rid in reveal]
            elif kind == "certification_cold_probe":  # its withdrawal names no rows: what the rule counted then
                rows = list(_counted_rows(repository, item_id=str(item_id), learning_object_id=learning_object_id,
                                          until=str(ended), previous=None,
                                          knowledge=serve_eligibility.repository_knowledge(repository)))
            else:
                continue
            lessons = {lesson for row in rows if (lesson := _unopened(row, str(ended), intervals))}
            if lessons:
                counts, named = at(str(ended)[:7])
                counts["checks_ended_by_an_unopened_lesson_reply"] += 1
                named["checks_ended"] |= lessons
        for _lesson_id, _node_id, item_id, ended, detail in exposures:
            if (json.loads(detail or "{}").get("at") or "") == "answer":
                continue
            provenance = answer_provenance(repository, str(item_id), at=str(ended), as_recorded=False) or {}
            rows = [reveal[rid] for rid in provenance.get("reveal_ids") or () if rid in reveal]
            lessons = {lesson for row in rows if (lesson := _unopened(row, str(ended), intervals))}
            if lessons:
                counts, named = at(str(ended)[:7])
                counts["checks_ended_by_an_unopened_lesson_reply"] += 1
                named["checks_ended"] |= lessons


def _row(connection: Any) -> Any:
    def make(raw: Any) -> dict[str, Any]:
        return {"id": raw[0], "basis": raw[1], "created_at": raw[2]}

    return make


__all__ = ["FIGURES", "report"]
