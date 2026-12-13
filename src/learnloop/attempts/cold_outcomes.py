"""What became of each cold submission: the record a live grading door keeps of a measurement it was sent for.

A **cold submission** is a submission whose first decision, at a live grading door before grading, names a cold
measurement: the due cold follow-up task the decision answers (``serve_eligibility.COLD_FOLLOWUP_TASK_KINDS``), or a
ready generated delayed check on the item. Its measurement key is ``followup_task:<id>`` or
``lesson_delayed:<lesson>:<node>:<purpose>``. None of this changes what is admitted: every eligibility decision is
taken as it would be untracked, and a refusal stays a refusal. It records them, so the cold answers lost to exposure
that lands while an answer is graded can be counted.

Only the live entry points (the agent doors every practice surface submits through, and the live doors' empty stuck
answer) run inside :func:`track`; the grading functions they share with historical writers (an observation import, a
rung-variant self-report, a calibration) record nothing when called outside it. The first decision of a tracked
submission is latched, cold or not: a submission that was not cold at its door never gains an admission later, after
grading or inside the application's transaction.

* **Admission** (``cold_submission_admissions``): written at that first decision, once the payload is final, in its
  own short transaction: admitted or refused before grading (with the reason and the rows the refusal named), the
  exposure provenance the decision read, by row identity (for a cold task every reveal row read for the item and its
  learning object; for a delayed check the rows its own exposure rule counted, learning-object-wide, and another
  lesson's checks on its learning object, its re-teaching, read in the admission's transaction), the door's own priming
  and the verdict watermark. Keyed by (submission, the hash of the trace graded, measurement): a resend of the same
  words gets the stored row back, and its decisions are compared with what that first admission saw.
* **Disposition** (``cold_submission_dispositions``, one per admission): ``attempt_recorded``, written inside the
  attempt's own transaction (so it exists exactly when the attempt does), with the overlap facts of the application's
  own decision; ``refused_at_application``, a refusal after the door admitted (the graded door's own check before it
  applies, a fallback door's, or the application's in its transaction); ``refused_on_resend``, an admitted submission
  whose resend its own door refuses. A refusal is written by :func:`track` once it has left the door, and only the
  first refusal latches; a successful intermediate check never stands for the application, whose own decision replaces
  it. The overlap facts: the provenance the deciding read counted that the admission had not seen, and whether the
  decision taken on what the admission saw would have differed.
* **Unresolved**: an admission with no disposition (a process that died while grading, or a disposition that could not
  be written: logged, the refusal still raised). Nothing sweeps it; the report shows it, and a resend resolves it.

Replay, rebuild, a regrade, an adjudication, seeding, a sim and the CLI's preflight never write (they never enter
:func:`track`, and replay takes no decision before grading).
"""

from __future__ import annotations

import functools
import logging
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, replace
from typing import Any

from learnloop import serve_eligibility
from learnloop.clock import Clock, utc_now_iso
from learnloop.db.stores import cold_submissions as store
from learnloop.ids import new_ulid

LOG = logging.getLogger(__name__)

ADMISSIONS = store.ADMISSIONS
DISPOSITIONS = store.DISPOSITIONS
ADMITTED = "admitted"
REFUSED_BEFORE_GRADING = "refused_before_grading"
ATTEMPT_RECORDED = "attempt_recorded"
REFUSED_AT_APPLICATION = "refused_at_application"
REFUSED_ON_RESEND = "refused_on_resend"
#: The learner's words for a refusal before grading that lesson replies the learner had not opened decided (the
#: decision taken again without them would have admitted the answer). Said in place of the refusal's own words, which
#: would claim the answer was shown; it names no lesson.
LESSON_REPLY_REFUSAL = "A new lesson reply covered this answer, so it can't count as your check on your own."
#: The learner's words for a refusal at application that exposure committed while the answer was graded decided, when
#: that exposure was a lesson's display. Said in place of the refusal's own words; nothing says what was shown.
LATE_LESSON_REFUSAL = ("Your lesson covered this answer while it was being checked, so it can't count as your check on "
                       "your own, and it wasn't recorded.")


@dataclass
class _Admission:
    id: str
    measurement_key: str
    decision: str
    seen_reveals: frozenset[str]
    seen_checks: frozenset[str]
    #: The door's draft priming, for the decision re-taken on what the admission saw.
    primed: bool
    auto_primed: bool
    #: A delayed check's exposure as the admission read it.
    exposed: bool


@dataclass
class _Observation:
    late_reveals: tuple[str, ...]
    late_checks: tuple[str, ...]
    decisive: bool
    lesson_late: bool
    refusal: str | None = None
    disposition: str = REFUSED_AT_APPLICATION


@dataclass
class _Tracker:
    repository: Any
    decided: bool = False
    admission: _Admission | None = None
    #: The first refusal after admission: terminal for the submission unless an attempt is still recorded.
    refusal: _Observation | None = None
    #: The latest successful decision after admission (the application's own replaces any intermediate one).
    latest: _Observation | None = None
    #: The first decision found this submission's admission already written: a resend of words already sent.
    resend: bool = False


_ACTIVE: ContextVar[_Tracker | None] = ContextVar("cold_outcomes_tracker", default=None)


@contextmanager
def track(repository: Any) -> Iterator[None]:
    """Around a live grading entry point: its first decision is latched (and admitted when cold), later decisions are
    compared with the admission, and a refusal leaving the entry point is recorded as the admission's disposition, in a
    new short transaction, then re-raised. A failure to write that disposition never replaces the refusal: it is logged
    (ids only) and the admission stays unresolved. A tracked call inside another one is tracked by the outer one."""

    if _ACTIVE.get() is not None:
        yield
        return
    tracker = _Tracker(repository)
    token = _ACTIVE.set(tracker)
    try:
        yield
    except BaseException:
        if tracker.admission is not None and tracker.refusal is not None:
            try:
                _write_disposition(repository, tracker.admission.id, tracker.refusal.disposition, attempt_id=None,
                                   observation=tracker.refusal, clock=None)
            except Exception as failure:  # noqa: BLE001 - the refusal the learner must read is raised either way
                LOG.warning("cold submission %s: its refusal's disposition not written: %s", tracker.admission.id,
                            type(failure).__name__)
        raise
    finally:
        _ACTIVE.reset(token)


def first_live_decision() -> bool:
    """Whether the next submit decision is the first of a live grading entry point's submission (inside
    :func:`track`, none taken yet): where the submission's record is captured, once per invocation."""

    tracker = _ACTIVE.get()
    return tracker is not None and not tracker.decided


def tracked(door: Callable[..., Any]) -> Callable[..., Any]:
    """A live grading entry point ``door(vault, repository, ...)`` run inside :func:`track`."""

    @functools.wraps(door)
    def run(vault: Any, repository: Any, *args: Any, **kwargs: Any) -> Any:
        with track(repository):
            return door(vault, repository, *args, **kwargs)

    return run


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
        rows = lesson_store.delayed_events(connection, item_id=item_id)
    for row in rows:
        if row["event"] == "ready" and row.get("source") == "generated" and row.get("item_id") == item_id:
            return str(row["lesson_id"]), str(row["node_id"]), str(row["purpose"])
    return None


def decide(repository: Any, draft: Any, inputs: serve_eligibility.EligibilityInputs,
           decision: serve_eligibility.EligibilityDecision, *, at_application: bool,
           clock: Clock | None = None) -> tuple[str | None, str]:
    """A submit decision of the tracked submission, recorded: the first one (never the application's) writes the
    admission when the submission is cold; every later one is compared with it. Returns the refusal's words when they
    differ from the decision's own (None otherwise; at the door, :func:`lesson_reply_words` names unopened lesson
    replies that decided a refusal) and the refusal's stage (``door``: the first decision; ``application``: any decision
    after admission)."""

    tracker = _ACTIVE.get()
    if tracker is None or not tracker.decided:
        if tracker is not None:
            tracker.decided = True
            if not at_application:
                _admit(tracker, repository, draft, inputs, decision, clock)
        stage = "application" if at_application else "door"
        words = late_refusal_words(tracker.refusal if tracker is not None else None)
        return lesson_reply_words(repository, inputs, decision, words=words, stage=stage), stage
    if tracker.admission is None:
        return None, "application"
    observation = _observe(tracker, repository, draft, inputs, decision, disposition=REFUSED_AT_APPLICATION)
    return late_refusal_words(tracker.refusal or observation), "application"


def _admit(tracker: _Tracker, repository: Any, draft: Any, inputs: serve_eligibility.EligibilityInputs,
           decision: serve_eligibility.EligibilityDecision, clock: Clock | None) -> None:
    from learnloop.attempts.delayed_check_exposure import answer_provenance
    from learnloop.attempts.reveal_decisions import decision_knowledge

    key = measurement_key(repository, inputs, decision)
    if key is None:
        return
    refused = decision.verdict == serve_eligibility.REFUSE
    submission = draft.submission_id or f"unkeyed:{new_ulid()}"
    with repository.atomic():
        # A delayed check's provenance is read under the admission's write lock: exposure committed after this read is
        # after the admission too.
        provenance = (answer_provenance(repository, draft.practice_item_id, at=inputs.at,
                                        submission=(draft.submission_id, draft.learner_answer_md),
                                        knowledge=decision_knowledge(repository, draft))
                      if key.startswith("lesson_delayed:") else None)
        seen = provenance["reveal_ids"] if provenance else frozenset(row.id for row in inputs.reveals if row.id)
        row, created = store.insert_admission(
            repository.connection(), submission_id=submission,
            payload_hash=serve_eligibility.trace_hash(draft.learner_answer_md),
            practice_item_id=draft.practice_item_id, measurement_key=key,
            door=str(draft.entry_surface or "unspecified"), decision=REFUSED_BEFORE_GRADING if refused else ADMITTED,
            refusal_reason=decision.reason if refused else None,
            refusal_reveal_ids=decision.reveal_event_ids if refused else (), seen_reveal_ids=seen,
            seen_check_ids=provenance["check_ids"] if provenance else (), door_primed=bool(draft.primed),
            door_auto_primed=draft.auto_primed_reveal_total is not None,
            door_exposed=bool(provenance and provenance["why"]), reveal_watermark=draft.reveal_watermark,
            admitted_at=utc_now_iso(clock), evidence_submission_id=getattr(draft, "evidence_submission_id", None))
        resolved = not created and store.has_disposition(repository.connection(), str(row["id"]))
    tracker.resend = not created
    tracker.admission = _Admission(
        id=str(row["id"]), measurement_key=key, decision=str(row["decision"]),
        seen_reveals=frozenset(row["seen_reveal_ids"]), seen_checks=frozenset(row["seen_check_ids"]),
        primed=bool(row["door_primed"]), auto_primed=bool(row["door_auto_primed"]), exposed=bool(row["door_exposed"]))
    if not created and not resolved and row["decision"] == ADMITTED:
        # A resend of an admitted submission: this door's decision resolves that admission, compared with what it saw.
        _observe(tracker, repository, draft, inputs, decision, disposition=REFUSED_ON_RESEND)


def _observe(tracker: _Tracker, repository: Any, draft: Any, inputs: serve_eligibility.EligibilityInputs,
             decision: serve_eligibility.EligibilityDecision, *, disposition: str) -> _Observation:
    admission = tracker.admission
    assert admission is not None
    refused = decision.verdict == serve_eligibility.REFUSE
    if admission.measurement_key.startswith("followup_task:"):
        counted = serve_eligibility.submit_exposure(inputs).counted
        late_reveals = tuple(sorted({row.id for row in counted if row.id and row.id not in admission.seen_reveals}))
        late_checks: tuple[str, ...] = ()
        restricted = replace(inputs, reveals=tuple(row for row in inputs.reveals if row.id in admission.seen_reveals),
                             declared_primed=admission.primed, auto_primed=admission.auto_primed)
        alone = serve_eligibility.decide(restricted, serve_eligibility.SUBMIT)
        decisive = (alone.verdict, alone.reason) != (decision.verdict, decision.reason)
    else:
        from learnloop.attempts.delayed_check_exposure import answer_provenance
        from learnloop.attempts.reveal_decisions import decision_knowledge

        provenance = answer_provenance(repository, draft.practice_item_id, at=inputs.at,
                                       submission=(draft.submission_id, draft.learner_answer_md),
                                       knowledge=decision_knowledge(repository, draft)) or {}
        late_reveals = tuple(sorted(set(provenance.get("reveal_ids") or ()) - admission.seen_reveals))
        late_checks = tuple(sorted(set(provenance.get("check_ids") or ()) - admission.seen_checks))
        # Its exposure primes the answer and refuses nothing: decisive when the answer's own decision finds the check
        # exposed and the admission had not.
        decisive = bool(provenance.get("why")) and not admission.exposed
    with repository.connection() as connection:
        lesson_late = bool(lesson_names(connection, late_reveals, late_checks))
    observation = _Observation(late_reveals=late_reveals, late_checks=late_checks, decisive=decisive,
                               lesson_late=lesson_late, refusal=decision.reason if refused else None,
                               disposition=disposition)
    if refused:
        if tracker.refusal is None:
            tracker.refusal = observation
    else:
        tracker.latest = observation
    return observation


def late_refusal_words(observation: _Observation | None) -> str | None:
    """The words for a refusal after admission that exposure committed while the answer was being checked decided,
    when that exposure was a lesson's. None keeps the refusal's own words, as for a resend refused at its door: what
    exposed it may have come long after its first sending."""

    if observation is None or observation.refusal is None or not observation.decisive or not observation.lesson_late \
            or observation.disposition == REFUSED_ON_RESEND:
        return None
    return LATE_LESSON_REFUSAL


def lesson_reply_words(repository: Any, inputs: serve_eligibility.EligibilityInputs,
                       decision: serve_eligibility.EligibilityDecision, *, words: str | None, stage: str) -> str | None:
    """The refusal's words, naming unopened lesson replies when they decided a refusal before grading at its first
    door (:data:`LESSON_REPLY_REFUSAL`). Words only: the decision, its record and the admission are as they were. A
    resend refused at its door keeps the door's words, and any other refusal keeps ``words``."""

    from learnloop.attempts.lesson_priming import refusal_decided

    if (decision.verdict == serve_eligibility.REFUSE and decision.reason == serve_eligibility.COLD_CHECK_PRIMED
            and stage == "door" and words is None and not resent() and refusal_decided(repository, inputs)):
        return LESSON_REPLY_REFUSAL
    return words


def resent() -> bool:
    """Whether the tracked submission's door found its admission already written (the same words sent again): a
    refusal there keeps the door's own words, since what decided it may have come long after the first sending."""

    tracker = _ACTIVE.get()
    return tracker is not None and tracker.resend


def record_applied(repository: Any, attempt_id: str, *, delayed_exposed: bool = False,
                   clock: Clock | None = None) -> None:
    """Inside the attempt's own transaction: its admission's disposition, ``attempt_recorded``, with the overlap facts
    of the application's own decision. ``delayed_exposed``: whether the answer's own transaction found its delayed check
    exposed (decisive when the admission had not)."""

    tracker = _ACTIVE.get()
    if tracker is None or tracker.admission is None or tracker.latest is None:
        return
    observation = tracker.latest
    if tracker.admission.measurement_key.startswith("lesson_delayed:"):
        observation = replace(observation, decisive=bool(delayed_exposed and not tracker.admission.exposed))
    _write_disposition(repository, tracker.admission.id, ATTEMPT_RECORDED, attempt_id=attempt_id,
                       observation=observation, clock=clock)


def _write_disposition(repository: Any, admission_id: str, disposition: str, *, attempt_id: str | None,
                       observation: _Observation, clock: Clock | None) -> None:
    with repository.atomic():
        store.insert_disposition(repository.connection(), admission_id=admission_id, disposition=disposition,
                                 attempt_id=attempt_id, refusal_reason=observation.refusal if attempt_id is None
                                 else None, late_reveal_ids=observation.late_reveals,
                                 late_check_ids=observation.late_checks, late_decisive=observation.decisive,
                                 decided_at=utc_now_iso(clock))


def lesson_names(connection: Any, reveal_ids: Iterable[str], check_ids: Iterable[str]) -> set[str]:
    """The lessons provenance names: a reveal row of ``lesson:<id>``, and another lesson's check (its re-teaching)."""

    names = {basis[len("lesson:"):] for basis in _reveal_bases(connection, set(reveal_ids)).values()
             if basis.startswith("lesson:")}
    checks = sorted({check for check in check_ids if ":" not in check})
    for start in range(0, len(checks), 500):
        chunk = checks[start:start + 500]
        names |= {str(row[0]) for row in connection.execute(
            f"SELECT lesson_id FROM lesson_checks WHERE id IN ({','.join('?' * len(chunk))})", chunk)}
    return names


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


__all__ = ["ADMISSIONS", "ADMITTED", "ATTEMPT_RECORDED", "DISPOSITIONS", "LATE_LESSON_REFUSAL", "LESSON_REPLY_REFUSAL", "lesson_reply_words",
           "REFUSED_AT_APPLICATION", "REFUSED_BEFORE_GRADING", "REFUSED_ON_RESEND", "decide", "late_refusal_words",
           "lesson_names",
           "first_live_decision", "measurement_key", "record_applied", "resent", "track", "tracked"]
