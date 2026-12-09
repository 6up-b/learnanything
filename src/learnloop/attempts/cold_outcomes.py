"""What became of each cold submission: the record a grading door keeps of a measurement it was sent for.

A **cold submission** is a submission whose decision before grading names a cold measurement: the due cold follow-up
task the decision answers (``serve_eligibility.COLD_FOLLOWUP_TASK_KINDS``), or a ready generated delayed check on the
item. Its measurement key is ``followup_task:<id>`` or ``lesson_delayed:<lesson>:<node>:<purpose>``. None of this
changes what is admitted: every eligibility decision is taken exactly as before, and a refusal stays a refusal. It
records them, so the cold answers lost to exposure that lands while an answer is graded can be counted.

* **Admission** (``cold_submission_admissions``): written by the door once the payload is final and before grading
  starts, in its own short transaction, at the door's first decision of a real submission: admitted or refused before
  grading (with the reason), the ids of every reveal row the decision's read returned for the item and its learning
  object (ledger and verdict stand-ins: exposure provenance by row identity), and the verdict watermark the draft
  carries. Keyed by (submission, the hash of the trace graded, measurement): a resend of the same words inserts
  nothing and its later decision attaches to the first row; changed words are a new admission.
* **Disposition** (``cold_submission_dispositions``, one per admission): ``attempt_recorded``, written inside the
  attempt's own transaction (so it exists exactly when the attempt does); or ``refused_at_application``, written by
  the door's wrapper (:func:`track`) from the typed refusal, once it has left every transaction (the application's
  rolled back). A refusal after grading comes from the graded door's own check before it applies, or from the
  application's check inside its transaction, whichever first counts the late rows; both are this disposition. The first
  disposition of an admission stands (``INSERT OR IGNORE``): a door whose fallback meets the same refusal again, or a
  later resend under the same admission, adds none. The overlap facts are separate columns: the reveal rows the
  application's decision counted that the admission had not seen (exposure committed after admission), and whether the
  decision taken on the seen rows alone would have differed.
* **Unresolved**: an admission with no disposition (a process that died while grading). Nothing sweeps it; the report
  shows it as unresolved, and a resend of the same submission resolves it.

Only live grading doors inside :func:`track` write; replay, rebuild, a regrade, an adjudication, seeding, a sim and the
CLI's preflight never do (they never enter it, and replay takes no decision before grading).
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, replace
from typing import Any

from learnloop import serve_eligibility
from learnloop.clock import Clock, utc_now_iso
from learnloop.ids import new_ulid

ADMISSIONS = "cold_submission_admissions"
DISPOSITIONS = "cold_submission_dispositions"
ADMITTED = "admitted"
REFUSED_BEFORE_GRADING = "refused_before_grading"
ATTEMPT_RECORDED = "attempt_recorded"
REFUSED_AT_APPLICATION = "refused_at_application"
#: The learner's words for a refusal at application that exposure committed while the answer was graded decided, when
#: that exposure was a lesson's display. Said in place of the refusal's own words; nothing says what was shown.
LATE_LESSON_REFUSAL = ("Your lesson covered this answer while it was being checked, so it can't count as your check on "
                       "your own, and it wasn't recorded.")


@dataclass
class _Admission:
    id: str
    measurement_key: str
    seen: frozenset[str]
    #: The door's draft priming, for the decision re-taken on the seen rows alone.
    primed: bool
    auto_primed: bool
    #: For a delayed check: whether its exposure stood already at the door (read, never acted on there).
    delayed_exposed: bool = False


@dataclass
class _Application:
    late: tuple[str, ...]
    decisive: bool
    lesson_late: bool
    refusal: str | None = None


@dataclass
class _Tracker:
    repository: Any
    admission: _Admission | None = None
    #: The first application decision taken under the admission (a fallback's later ones never replace it).
    application: _Application | None = None


_ACTIVE: ContextVar[_Tracker | None] = ContextVar("cold_outcomes_tracker", default=None)


@contextmanager
def track(repository: Any) -> Iterator[None]:
    """Around a grading door: its decision before grading records the admission (:func:`at_door`), its application's
    decision is remembered (:func:`at_application`), and a refusal at application leaving the door is recorded as the
    admission's disposition, in a new short transaction, once the exception has left the application's (then
    re-raised). A door inside another tracked door (the agent's self-grade fallback) is tracked by the outer one."""

    if _ACTIVE.get() is not None:
        yield
        return
    tracker = _Tracker(repository)
    token = _ACTIVE.set(tracker)
    try:
        yield
    except BaseException:
        application = tracker.application
        if tracker.admission is not None and application is not None and application.refusal is not None:
            _write_disposition(repository, tracker.admission.id, REFUSED_AT_APPLICATION, attempt_id=None,
                               refusal=application.refusal, application=application, clock=None)
        raise
    finally:
        _ACTIVE.reset(token)


def measurement_key(repository: Any, inputs: serve_eligibility.EligibilityInputs,
                    decision: serve_eligibility.EligibilityDecision) -> str | None:
    """The cold measurement a submit decision names, or None: the due cold follow-up task it answers (or refuses for),
    else a ready generated delayed check on the item."""

    task = serve_eligibility.active_task(inputs)
    if task is not None and task.cold and task.id in decision.task_ids:
        return f"followup_task:{task.id}"
    check = _ready_delayed_check(repository, inputs.practice_item_id)
    return None if check is None else "lesson_delayed:" + ":".join(check)


def _ready_delayed_check(repository: Any, item_id: str) -> tuple[str, str, str] | None:
    from learnloop.db.stores import lessons as lesson_store

    with repository.connection() as connection:
        if connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'lesson_delayed_checks'"
                              ).fetchone() is None:
            return None
        rows = lesson_store.delayed_events(connection, item_id=item_id)
    for row in rows:
        if row["event"] == "ready" and row.get("source") == "generated" and row.get("item_id") == item_id:
            return str(row["lesson_id"]), str(row["node_id"]), str(row["purpose"])
    return None


def at_door(repository: Any, draft: Any, inputs: serve_eligibility.EligibilityInputs,
            decision: serve_eligibility.EligibilityDecision, *, clock: Clock | None = None) -> None:
    """The door's decision before grading, for a tracked door: its admission row when the submission is a cold one."""

    tracker = _ACTIVE.get()
    if tracker is None or tracker.admission is not None:
        return
    key = measurement_key(repository, inputs, decision)
    if key is None:
        return
    seen = frozenset(row.id for row in inputs.reveals if row.id)
    refused = decision.verdict == serve_eligibility.REFUSE
    submission = draft.submission_id or f"unkeyed:{new_ulid()}"
    payload = serve_eligibility.trace_hash(draft.learner_answer_md)
    with repository.atomic():
        connection = repository.connection()
        connection.execute(
            f"INSERT OR IGNORE INTO {ADMISSIONS} (id, submission_id, payload_hash, practice_item_id, measurement_key, "
            "door, decision, refusal_reason, seen_reveal_ids_json, reveal_watermark, admitted_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (f"csa_{new_ulid().lower()}", submission, payload, draft.practice_item_id, key,
             str(draft.entry_surface or "unspecified"), REFUSED_BEFORE_GRADING if refused else ADMITTED,
             decision.reason if refused else None, json.dumps(sorted(seen)), draft.reveal_watermark,
             utc_now_iso(clock)))
        admission_id = connection.execute(
            f"SELECT id FROM {ADMISSIONS} WHERE submission_id = ? AND payload_hash = ? AND measurement_key = ?",
            (submission, payload, key)).fetchone()[0]
    delayed_exposed = False
    if key.startswith("lesson_delayed:"):
        from learnloop.attempts.delayed_check_exposure import answer_exposure
        from learnloop.attempts.reveal_decisions import decision_knowledge

        delayed_exposed = answer_exposure(repository, draft.practice_item_id, at=inputs.at,
                                          submission=(draft.submission_id, draft.learner_answer_md),
                                          knowledge=decision_knowledge(repository, draft)) is not None
    tracker.admission = _Admission(id=str(admission_id), measurement_key=key, seen=seen, primed=bool(draft.primed),
                                   auto_primed=draft.auto_primed_reveal_total is not None,
                                   delayed_exposed=delayed_exposed)


def at_application(repository: Any, inputs: serve_eligibility.EligibilityInputs,
                   decision: serve_eligibility.EligibilityDecision) -> _Application | None:
    """A decision taken after the admission (the graded door's own check before it applies, the application in its
    transaction, a fallback door of the same submission): the reveal rows it counted that the admission had not seen,
    and whether the decision on the seen rows alone would have differed (the pure decision taken again on the inputs
    restricted to them, with the door's own priming). Remembered for the disposition; returned for the refusal's words.
    The first such decision stands: a refusal there ends the submission, and a later one meets the same rows."""

    tracker = _ACTIVE.get()
    if tracker is None or tracker.admission is None:
        return None
    if tracker.application is not None:
        return tracker.application
    admission = tracker.admission
    counted = serve_eligibility.submit_exposure(inputs).counted
    late_rows = [row for row in counted if row.id and row.id not in admission.seen]
    late = tuple(sorted({row.id for row in late_rows}))
    if admission.measurement_key.startswith("followup_task:"):
        restricted = replace(inputs, reveals=tuple(row for row in inputs.reveals if row.id in admission.seen),
                             declared_primed=admission.primed, auto_primed=admission.auto_primed)
        alone = serve_eligibility.decide(restricted, serve_eligibility.SUBMIT)
        decisive = bool(late) and (alone.verdict, alone.reason) != (decision.verdict, decision.reason)
    else:
        decisive = False  # set when the attempt is recorded (:func:`record_applied`): its exposure decides it
    application = _Application(
        late=late, decisive=decisive,
        lesson_late=any(str(row.basis or "").startswith("lesson:") for row in late_rows),
        refusal=decision.reason if decision.verdict == serve_eligibility.REFUSE else None)
    tracker.application = application
    return application


def admitted() -> bool:
    """Whether the tracked submission's admission is written: every later decision of it (the graded door's own check
    before it applies, the application, a fallback door) is a decision after admission."""

    tracker = _ACTIVE.get()
    return tracker is not None and tracker.admission is not None


def late_refusal_words(application: _Application | None) -> str | None:
    """The words for a refusal at application: a lesson's display committed while the answer was graded, and the
    decision on what the admission had seen would have admitted it. None keeps the refusal's own words."""

    if application is None or application.refusal is None or not application.decisive or not application.lesson_late:
        return None
    return LATE_LESSON_REFUSAL


def record_applied(repository: Any, attempt_id: str, *, delayed_exposed: bool = False,
                   clock: Clock | None = None) -> None:
    """Inside the attempt's own transaction: its admission's disposition, ``attempt_recorded``. ``delayed_exposed``:
    whether the answer's own transaction found its delayed check exposed (decisive when the door had not)."""

    tracker = _ACTIVE.get()
    if tracker is None or tracker.admission is None or tracker.application is None:
        return
    application = tracker.application
    if tracker.admission.measurement_key.startswith("lesson_delayed:"):
        application = replace(application, decisive=bool(delayed_exposed and not tracker.admission.delayed_exposed))
    _write_disposition(repository, tracker.admission.id, ATTEMPT_RECORDED, attempt_id=attempt_id, refusal=None,
                       application=application, clock=clock)


def _write_disposition(repository: Any, admission_id: str, disposition: str, *, attempt_id: str | None,
                       refusal: str | None, application: _Application, clock: Clock | None) -> None:
    with repository.atomic():
        repository.connection().execute(
            f"INSERT OR IGNORE INTO {DISPOSITIONS} (id, admission_id, disposition, attempt_id, refusal_reason, "
            "late_reveal_ids_json, late_decisive, decided_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (f"csd_{new_ulid().lower()}", admission_id, disposition, attempt_id, refusal,
             json.dumps(list(application.late)), 1 if application.decisive else 0, utc_now_iso(clock)))


# -- the report ----------------------------------------------------------------------------------------------------------


def report(repository: Any) -> dict[str, Any]:
    """The counters, per month of admission (read-only). The denominator is the admitted cold submissions: distinct
    admissions decided ``admitted``, accepted operations rather than deliveries (a resend adds none) or completed
    decisions (unresolved ones stay in it). Among them, by disposition: attempts recorded (and of those, the ones that
    answered their measurement cold, read from the measurement's own ledger), refusals at application, unresolved; and
    across dispositions the overlap facts (late reveal rows, and late rows that were decisive), each naming the lessons
    whose rows they were. Apart: refusals before grading where a lesson's row was among the rows the decision saw.
    These count what happened; none shows whether text was read, and no acceptable rate is set."""

    with repository.connection() as connection:
        if connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
                              (ADMISSIONS,)).fetchone() is None:
            return {"months": {}, "lines": []}
        rows = connection.execute(
            f"SELECT a.id, substr(a.admitted_at, 1, 7), a.decision, a.measurement_key, a.practice_item_id, "
            f"a.seen_reveal_ids_json, d.disposition, d.attempt_id, d.late_reveal_ids_json, d.late_decisive "
            f"FROM {ADMISSIONS} a LEFT JOIN {DISPOSITIONS} d ON d.admission_id = a.id ORDER BY a.admitted_at, a.id"
        ).fetchall()
        bases = _reveal_bases(connection, {rid for row in rows for column in (5, 8) if row[column]
                                           for rid in json.loads(row[column])})
        months: dict[str, Counter] = {}
        lessons: dict[str, dict[str, set[str]]] = {}
        for (_id, month, decision, key, item_id, seen_json, disposition, attempt_id, late_json, decisive) in rows:
            counts = months.setdefault(month, Counter())
            named = lessons.setdefault(month, {"late": set(), "decisive": set(), "refused_before_grading": set()})
            seen_lessons = _lessons_of(json.loads(seen_json or "[]"), bases)
            if decision == REFUSED_BEFORE_GRADING:
                if seen_lessons:
                    counts["refused_before_grading_with_lesson_rows"] += 1
                    named["refused_before_grading"] |= seen_lessons
                continue
            counts["admitted"] += 1
            if disposition is None:
                counts["unresolved"] += 1
                continue
            if disposition == ATTEMPT_RECORDED:
                counts["attempt_recorded"] += 1
                if _answered_cold(connection, key, item_id, attempt_id):
                    counts["answered_cold"] += 1
            else:
                counts["refused_at_application"] += 1
            late = json.loads(late_json or "[]")
            if late:
                counts["with_late_rows"] += 1
                named["late"] |= _lessons_of(late, bases)
                if decisive:
                    counts["late_decisive"] += 1
                    named["decisive"] |= _lessons_of(late, bases)
    out = {month: {**{name: counts.get(name, 0) for name in (
        "admitted", "attempt_recorded", "answered_cold", "refused_at_application", "unresolved", "with_late_rows",
        "late_decisive", "refused_before_grading_with_lesson_rows")},
        "lessons": {kind: sorted(ids) for kind, ids in lessons[month].items()}} for month, counts in months.items()}
    lines = [f"cold submissions {month}: {entry['admitted']} admitted; {entry['attempt_recorded']} recorded "
             f"({entry['answered_cold']} answered cold), {entry['refused_at_application']} refused at application, "
             f"{entry['unresolved']} unresolved; {entry['with_late_rows']} with reveal rows committed after admission "
             f"({entry['late_decisive']} decisive); {entry['refused_before_grading_with_lesson_rows']} refused before "
             f"grading with a lesson's row among those seen" for month, entry in out.items()]
    return {"months": out, "lines": lines}


def _reveal_bases(connection: Any, ids: set[str]) -> Mapping[str, str]:
    if not ids:
        return {}
    found: dict[str, str] = {}
    listed = sorted(ids)
    for start in range(0, len(listed), 500):
        chunk = listed[start:start + 500]
        marks = ",".join("?" * len(chunk))
        for rid, basis in connection.execute(f"SELECT id, basis FROM reveal_events WHERE id IN ({marks})", chunk):
            found[str(rid)] = str(basis or "")
    return found


def _lessons_of(ids: list[str], bases: Mapping[str, str]) -> set[str]:
    return {bases[rid][len("lesson:"):] for rid in ids if bases.get(rid, "").startswith("lesson:")}


def _answered_cold(connection: Any, key: str, item_id: str, attempt_id: str | None) -> bool:
    """Whether the recorded attempt answered its measurement cold, as that measurement's own ledger says: the cold task
    consumed by it, or the delayed check answered by it with no exposure recorded."""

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


__all__ = ["ADMISSIONS", "ADMITTED", "ATTEMPT_RECORDED", "DISPOSITIONS", "LATE_LESSON_REFUSAL",
           "REFUSED_AT_APPLICATION", "REFUSED_BEFORE_GRADING", "admitted", "at_application", "at_door", "late_refusal_words",
           "measurement_key", "record_applied", "report", "track"]
