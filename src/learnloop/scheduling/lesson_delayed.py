"""The lessons' delayed-check ledger as the serving doors read it (migration 279).

``lesson_delayed_checks`` records each lesson retention check's events (``committed``, ``admitted``, ``ready``,
``missing``, ``exposed``); this module folds them into the state a reader shows and answers the one question every
serving door asks of a generated delayed check: may its own Check once serve it now (:func:`due_items`,
:func:`serve_refusal`)? It sits below the teacher (which writes the commitments, :mod:`learnloop.teacher.delayed_generated`)
and beside the serving exclusions that read it, so neither reaches into the other.

**Exposure at serve**: a ready question can no longer be taken cold once an answer was shown on its
item or its LO since it became ready (the reveal ledger's topic-wide check, as a lesson probe's answer is judged), or
its LO was re-taught in a lesson check since. The door that finds it records ``exposed`` and withdraws the question.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import timedelta
from typing import Any

from learnloop.attempts import check_end_records as CE
from learnloop.attempts.delayed_check_exposure import exposure_reading, topic_exposure
from learnloop.clock import Clock, parse_utc, utc_now_iso
from learnloop.db.stores import lessons as store

VAULT, GENERATED = "vault", "generated"
PURPOSE = "retention"
# The events of a check (the table's CHECK) and the states a reader shows.
COMMITTED, ADMITTED, READY, MISSING, EXPOSED = "committed", "admitted", "ready", "missing", "exposed"
#: The serve step published the sealed question as an ordinary item (``scheduling.lesson_delayed_serve``).
SERVED = "served"
BEING_WRITTEN, ANSWERED = "being_written", "answered"
STATES = (BEING_WRITTEN, READY, MISSING, EXPOSED, ANSWERED)
#: The close's fallback when a vault draw has no vault item left (``teacher.delayed.VAULT_ITEM_GONE``).
VAULT_ITEM_GONE = "vault_item_gone"
#: A question still not written when its day has passed.
NOT_WRITTEN_BY_ITS_DATE = "not_written_by_its_date"
#: A sealed question the vault can no longer hold when its day comes (its learning object or subject is gone).
CONTENT_GONE = "content_gone"


@dataclass
class DelayedCheck:
    """One check's events folded: its source, draw, question, commitment and date."""

    lesson_id: str
    node_id: str
    purpose: str
    learning_object_id: str
    source: str
    draw: dict[str, Any] = field(default_factory=dict)
    events: dict[str, dict[str, Any]] = field(default_factory=dict)

    @property
    def item_id(self) -> str | None:
        for event in (READY, ADMITTED, MISSING):
            if event in self.events and self.events[event].get("item_id"):
                return str(self.events[event]["item_id"])
        return None

    @property
    def commitment_id(self) -> str | None:
        ready = self.events.get(READY)
        return str(ready["commitment_id"]) if ready and ready.get("commitment_id") else None

    @property
    def due(self) -> str | None:
        ready = self.events.get(READY)
        return str(ready["due"]) if ready and ready.get("due") else None

    @property
    def committed_at(self) -> str | None:
        committed = self.events.get(COMMITTED)
        return str(committed["created_at"]) if committed else None

    @property
    def served_at(self) -> str | None:
        served = self.events.get(SERVED)
        return str(served["created_at"]) if served else None

    @property
    def ready_at(self) -> str | None:
        ready = self.events.get(READY)
        return str(ready["created_at"]) if ready else None

    @property
    def assigned(self) -> dict[str, Any]:
        """The draw's assignment as it was made (immutable): the arm and its propensity."""

        return {"source": self.draw.get("source"), "propensity": self.draw.get("propensity")}

    def realized(self, entry: Mapping[str, Any] | None = None) -> dict[str, Any]:
        """What was served and its distribution: the assignment, unless the close's fallback decided (a vault draw
        with no vault item left: generated with certainty, ``entry['realized']`` or a generated event's source)."""

        if entry is not None and entry.get("realized"):
            return dict(entry["realized"])
        if self.draw.get("source") == VAULT and any(row.get("source") == GENERATED for row in self.events.values()):
            return {"source": GENERATED, "propensity": 1.0, "policy": VAULT_ITEM_GONE}
        return {"source": self.draw.get("source") or self.source, "propensity": self.draw.get("propensity")}

    def recorded_state(self) -> tuple[str, str | None]:
        """The state the events alone say, with its reason (``answered`` needs the attempt ledger: :func:`state`)."""

        for event in (EXPOSED, MISSING):
            if event in self.events:
                return event, self.events[event].get("reason")
        if READY in self.events:
            return READY, None
        return BEING_WRITTEN, None


def checks(repository: Any, lesson_id: str | None = None, *, item_id: str | None = None,
           until: str | None = None) -> dict[tuple[str, str, str], DelayedCheck]:
    """Every check's events folded, by ``(lesson, node, purpose)``, as recorded by ``until`` (all when None); {} before
    migration 279."""

    with repository.connection() as connection:
        rows = store.delayed_events(connection, lesson_id=lesson_id, item_id=item_id, until=until)
    out: dict[tuple[str, str, str], DelayedCheck] = {}
    for row in rows:
        key = (str(row["lesson_id"]), str(row["node_id"]), str(row["purpose"]))
        check = out.get(key)
        if check is None:
            check = out[key] = DelayedCheck(lesson_id=key[0], node_id=key[1], purpose=key[2],
                                            learning_object_id=str(row["learning_object_id"]),
                                            source=str(row["source"]))
        check.events[str(row["event"])] = row
        # The latest event's source is the check's (a vault draw whose item was gone by the close is generated).
        check.source = str(row["source"])
        if row["event"] == COMMITTED:
            check.draw = dict((row.get("detail") or {}).get("draw") or {})
    return out


def check_of(repository: Any, lesson_id: str, node_id: str, purpose: str = PURPOSE) -> DelayedCheck | None:
    return checks(repository, lesson_id).get((lesson_id, node_id, purpose))


def write_event(repository: Any, *, algorithm_version: str, lesson_id: str, node_id: str, learning_object_id: str,
                event: str, source: str, item_id: str | None = None, commitment_id: str | None = None,
                job_id: str | None = None, due: str | None = None, reason: str | None = None,
                detail: Mapping[str, Any] | None = None, clock: Clock | None = None) -> bool:
    """One event, at most once per kind and check (a retried write is a no-op, False)."""

    with repository.atomic(), repository.connection() as connection:
        return store.insert_delayed_event(connection, {
            "lesson_id": lesson_id, "node_id": node_id, "purpose": PURPOSE, "learning_object_id": learning_object_id,
            "event": event, "source": source, "item_id": item_id, "commitment_id": commitment_id,
            "generation_job_id": job_id, "due": due, "reason": reason, "detail": dict(detail or {}),
            "algorithm_version": algorithm_version, "created_at": utc_now_iso(clock)})


def answer_after(repository: Any, item_id: str, after: str | None, *, until: str | None = None,
                 known: str = "created_at") -> dict[str, Any] | None:
    """The question's first attempt at or after ``after`` (its one administration's answer), or None. ``until``: a
    reading as of that instant sees only an attempt known by then (``known``: the attempt ledger's availability
    expression, ``db.attempt_availability.attempt_time_sql``), so a later answer never changes an earlier reading."""

    clauses, values = ["practice_item_id = ?"], [item_id]
    if after:
        clauses.append("created_at >= ?")
        values.append(after)
    if until:
        clauses.append(f"{known} <= ?")
        values.append(until)
    with repository.connection() as connection:
        row = connection.execute(
            f"SELECT id, correctness, created_at FROM practice_attempts WHERE {' AND '.join(clauses)} "
            "ORDER BY created_at, id LIMIT 1", values).fetchone()
    return {"attempt_id": str(row[0]), "correctness": row[1], "answered_at": str(row[2])} if row else None


def past(due: str, now: str) -> bool:
    """The check's day has ended: ``due`` is a date (the first day it may be served)."""

    end = parse_utc(f"{str(due)[:10]}T00:00:00Z")
    current = parse_utc(now)
    return end is not None and current is not None and current >= end + timedelta(days=1)


def state(repository: Any, check: DelayedCheck, *, due: str | None = None, now: str | None = None,
          entry: Mapping[str, Any] | None = None, known: str = "created_at") -> dict[str, Any]:
    """What a reader shows: the state and its reason, the question, the commitment, the date and the answer. A question
    still being written past its date (``due``: the receipt's, before the question exists) reads ``missing``.
    ``source`` and ``propensity`` are the realized ones (``policy`` when the close's fallback decided), ``assigned``
    the draw's; ``entry`` is the lesson receipt's entry for the check, when the reader has it. With ``now`` the
    reading is as of then: an answer not known by ``now`` (``known``, :func:`answer_after`) is not there yet."""

    recorded, reason = check.recorded_state()
    if entry is not None and due is None:
        due = entry.get("due")
    realized = check.realized(entry)
    out: dict[str, Any] = {"state": recorded, "reason": reason, "source": realized.get("source") or check.source,
                           "item_id": check.item_id, "commitment_id": check.commitment_id, "due": check.due or due,
                           "propensity": realized.get("propensity"), "assigned": check.assigned,
                           **({"policy": realized["policy"]} if realized.get("policy") else {})}
    if recorded == READY and check.item_id:
        answer = answer_after(repository, check.item_id, check.ready_at, until=now, known=known)
        if answer is not None:
            out.update(state=ANSWERED, **answer)
    if recorded == BEING_WRITTEN and out["due"] and now and past(out["due"], now) \
            and not waits_for_serve_screen(check):
        out.update(state=MISSING, reason=NOT_WRITTEN_BY_ITS_DATE)
    return out


def waits_for_serve_screen(check: DelayedCheck) -> bool:
    """Open lessons: a question written (admitted) at the open-lessons tag and not screened yet waits for the screen
    its serve asks for (``scheduling.lesson_delayed_serve``): never ``missing`` for that alone, however late, and never
    served before it. Below the tag, the closed-lesson reading exactly."""

    from learnloop.algorithm_versions import open_lessons_on

    admitted = check.events.get(ADMITTED)
    return admitted is not None and open_lessons_on(str(admitted.get("algorithm_version") or ""))


def exposure_end(repository: Any, check: DelayedCheck, *, now: str, why: str, writer: str,
                 algorithm_version: str | None) -> Any:
    """The record of what ended ``check`` (``attempts.check_end_records``), for the writer that found it exposed: the
    exposure rule read once more at the same instant, every branch with what it counted. The decision is the
    writer's (:func:`exposure_since`); this only describes it, so a reading that fails gives a record carrying the
    error and never stops the end. Read before the end's transaction where the writer can, so the reading never
    lengthens a write lock."""

    since = check.committed_at or check.ready_at
    common: dict[str, Any] = {
        "writer": writer, "rule": why, "item_id": check.item_id, "lesson_id": check.lesson_id,
        "node_id": check.node_id, "learning_object_id": check.learning_object_id, "now": now, "since": since,
        "algorithm_version": algorithm_version}

    def build() -> Any:
        reading = exposure_reading(repository, item_id=str(check.item_id), learning_object_id=check.learning_object_id,
                                   lesson_id=check.lesson_id, since=str(since), now=now)
        counted = [row for name in CE.BRANCHES if name != "retaught" for row in getattr(reading, name).ids]
        with repository.connection() as connection:
            kinds = CE.row_kinds(connection, counted)
        return CE.exposure_end(**common, reading=reading, kinds=kinds)

    return CE.quietly(build, lambda error: CE.exposure_end(**common, error=error))


def write_end(repository: Any, record: Any, check: DelayedCheck, event: str) -> None:
    """``record`` pointed at the check's ``event`` row and written in the caller's transaction (the end's own). Never
    raises."""

    def pointed() -> Any:
        with repository.connection() as connection:
            found = CE.event_id(connection, lesson_id=check.lesson_id, node_id=check.node_id, purpose=check.purpose,
                                event=event)
        return replace(record, detail_id=found)

    if record is not None:
        CE.write(repository, CE.quietly(pointed, lambda _error: record))


def exposure_since(repository: Any, check: DelayedCheck, *, now: str) -> str | None:
    """Why a check can no longer be taken cold at ``now``, or None: the one rule
    (``attempts.delayed_check_exposure.topic_exposure``), from the check's commitment."""

    since = check.committed_at or check.ready_at
    if since is None or not check.item_id:
        return None
    return topic_exposure(repository, item_id=check.item_id, learning_object_id=check.learning_object_id,
                          lesson_id=check.lesson_id, since=since, now=now)


def current_state(repository: Any, check: DelayedCheck, *, now: str, entry: Mapping[str, Any] | None = None,
                  known: str = "created_at") -> dict[str, Any]:
    """The one current reading of a check: :func:`state` as recorded, and ``exposed`` (reason, ``recorded: False``)
    when a ready, unanswered question's topic was shown since its commitment and no door or worker has recorded it
    yet. Read-only: the worker records it (:func:`record_exposures`)."""

    shown = state(repository, check, now=now, entry=entry, known=known)
    if shown["state"] == READY and check.source == GENERATED:
        why = exposure_since(repository, check, now=now)
        if why is not None:
            shown.update(state=EXPOSED, reason=why, recorded=False)
    return shown


def lifecycle(repository: Any, lesson_id: str, entries: Sequence[Mapping[str, Any]], *, now: str
              ) -> list[dict[str, Any]]:
    """Each of a closed lesson's delayed checks as a reader shows it now: purpose, LO, date, source, state and reason;
    never its question, key or item. An entry with no draw (a vault check, or a node landed below the tag) is ready
    when it was committed and missing otherwise, as its receipt says."""

    folded = checks(repository, lesson_id)
    out = []
    for entry in entries:
        base = {"purpose": entry.get("purpose"), "learning_object_id": entry.get("learning_object_id"),
                "node_id": entry.get("node_id"), "due": entry.get("due")}
        check = folded.get((lesson_id, str(entry.get("node_id")), str(entry.get("purpose"))))
        if check is None:
            state_now = READY if entry.get("commitment_id") else (
                entry.get("state") or (BEING_WRITTEN if entry.get("source") == GENERATED else MISSING))
            out.append({**base, "source": entry.get("source") or VAULT, "state": state_now,
                        "reason": entry.get("reason")})
            continue
        shown = current_state(repository, check, now=now, entry=entry)
        out.append({**base, "due": shown.get("due") or base["due"], "source": shown.get("source"),
                    "state": shown["state"], "reason": shown.get("reason")})
    return out


def record_exposures(repository: Any, *, algorithm_version: str, clock: Clock | None = None) -> int:
    """Withdraw every ready, unanswered generated question whose topic was shown since its commitment, recording
    ``exposed`` (the delayed checks' worker calls this, the authorized writer of their lifecycle, so the readers that
    leave an exposed question out of every queue never wait for a door that is not reached). Returns how many."""

    from learnloop.followup_serve import identity

    now = utc_now_iso(clock)
    recorded = 0
    for check in checks(repository).values():
        if check.recorded_state()[0] != READY or check.source != GENERATED or not check.item_id:
            continue
        if answer_after(repository, check.item_id, check.ready_at) is not None:
            continue
        why = exposure_since(repository, check, now=now)
        if why is None:
            continue
        end = exposure_end(repository, check, now=now, why=why, writer=CE.WORKER, algorithm_version=algorithm_version)
        with repository.atomic():
            identity.withdraw(repository, check.item_id, reason=f"lesson_delayed_{why}", clock=clock)
            if write_event(repository, algorithm_version=algorithm_version, lesson_id=check.lesson_id,
                           node_id=check.node_id, learning_object_id=check.learning_object_id, event=EXPOSED,
                           source=GENERATED, item_id=check.item_id, commitment_id=check.commitment_id, due=check.due,
                           reason=why, detail={"at": "worker"}, clock=clock):
                write_end(repository, end, check, EXPOSED)
        recorded += 1
    return recorded


def due_now(check: DelayedCheck, now: str) -> bool:
    return bool(check.due) and str(check.due)[:10] <= str(now)[:10]


def due_items(repository: Any, *, now: str) -> frozenset[str]:
    """The generated questions whose own Check once may serve them now: ready, on or after the date, unanswered and
    not exposed. Read-only; the door records an exposure (:func:`serve_refusal`)."""

    out = set()
    for check in checks(repository).values():
        if check.recorded_state()[0] != READY or check.source != GENERATED or not check.item_id:
            continue
        if not due_now(check, now) or answer_after(repository, check.item_id, check.ready_at) is not None:
            continue
        if exposure_since(repository, check, now=now) is not None:
            continue
        out.add(check.item_id)
    return frozenset(out)


def serve_refusal(repository: Any, item_id: str, *, clock: Clock | None = None) -> str | None:
    """A door's verdict for a generated delayed check: None when its own Check once may serve it now (the caller then
    takes the generated probe's first-serve claim, which decides a re-open), else why not. An exposure found here is
    recorded (``exposed``) and the question withdrawn, so no door serves it again."""

    from learnloop.followup_serve import identity

    check = next((c for c in checks(repository, item_id=item_id).values() if c.item_id == item_id), None)
    if check is None or check.recorded_state()[0] != READY:
        return identity.GENERATED_PROBE_CLOSED if check is not None and check.recorded_state()[0] in (
            MISSING, EXPOSED) else identity.GENERATED_PROBE_RESERVED
    now = utc_now_iso(clock)
    if not due_now(check, now):
        return identity.GENERATED_PROBE_RESERVED
    if item_id in identity.closed_probe_ids(repository):
        return None
    why = exposure_since(repository, check, now=now)
    if why is not None:
        # The tag the check was made ready under (a door holds no vault); the writer fence checks the connection's.
        tag = str(check.events[READY]["algorithm_version"])
        end = exposure_end(repository, check, now=now, why=why, writer=CE.DOOR, algorithm_version=tag)
        with repository.atomic():
            identity.withdraw(repository, item_id, reason=f"lesson_delayed_{why}", clock=clock)
            if write_event(repository, algorithm_version=tag, lesson_id=check.lesson_id,
                           node_id=check.node_id, learning_object_id=check.learning_object_id, event=EXPOSED,
                           source=GENERATED, item_id=item_id, commitment_id=check.commitment_id, due=check.due,
                           reason=why, clock=clock):
                write_end(repository, end, check, EXPOSED)
        return identity.GENERATED_PROBE_CLOSED
    return None


__all__ = [
    "ADMITTED", "ANSWERED", "BEING_WRITTEN", "COMMITTED", "CONTENT_GONE", "DelayedCheck", "EXPOSED", "GENERATED",
    "MISSING",
    "NOT_WRITTEN_BY_ITS_DATE", "PURPOSE", "READY", "SERVED", "STATES", "VAULT", "VAULT_ITEM_GONE", "answer_after",
    "check_of", "checks", "current_state", "due_items", "due_now", "exposure_end", "lifecycle", "record_exposures",
    "exposure_since", "write_end", "past", "serve_refusal", "state", "waits_for_serve_screen", "write_event",
]
