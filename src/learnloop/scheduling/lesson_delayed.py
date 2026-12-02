"""Teacher TE6's delayed-check ledger as the serving doors read it (spec_teacher_v2 §7.2; migration 278).

``lesson_delayed_checks`` records each lesson retention check's events (``committed``, ``admitted``, ``ready``,
``missing``, ``exposed``); this module folds them into the state a reader shows and answers the one question every
serving door asks of a generated delayed check: may its own Check once serve it now (:func:`due_items`,
:func:`serve_refusal`)? It sits below the teacher (which writes the commitments, :mod:`learnloop.teacher.delayed_generated`)
and beside the serving exclusions that read it, so neither reaches into the other.

**Exposure at serve** (§7.2 step 4): a ready question can no longer be taken cold once an answer was shown on its
item or its LO since it became ready (the reveal ledger's topic-wide check, as a lesson probe's answer is judged), or
its LO was re-taught in a lesson check since. The door that finds it records ``exposed`` and withdraws the question.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

from learnloop.attempts.reveal_ledger import production_admissibility
from learnloop.clock import Clock, parse_utc, utc_now_iso
from learnloop.db.stores import lessons as store

VAULT, GENERATED = "vault", "generated"
PURPOSE = "retention"
# The events of a check (the table's CHECK) and the states a reader shows.
COMMITTED, ADMITTED, READY, MISSING, EXPOSED = "committed", "admitted", "ready", "missing", "exposed"
BEING_WRITTEN, ANSWERED = "being_written", "answered"
STATES = (BEING_WRITTEN, READY, MISSING, EXPOSED, ANSWERED)
#: The close's fallback when a vault draw has no vault item left (``teacher.delayed.VAULT_ITEM_GONE``).
VAULT_ITEM_GONE = "vault_item_gone"
#: A question still not written when its day has passed.
NOT_WRITTEN_BY_ITS_DATE = "not_written_by_its_date"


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
    migration 278."""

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


def answer_after(repository: Any, item_id: str, after: str | None) -> dict[str, Any] | None:
    """The question's first attempt at or after ``after`` (its one administration's answer), or None."""

    with repository.connection() as connection:
        row = connection.execute(
            "SELECT id, correctness, created_at FROM practice_attempts WHERE practice_item_id = ? "
            + ("AND created_at >= ? " if after else "") + "ORDER BY created_at, id LIMIT 1",
            (item_id, after) if after else (item_id,)).fetchone()
    return {"attempt_id": str(row[0]), "correctness": row[1], "answered_at": str(row[2])} if row else None


def past(due: str, now: str) -> bool:
    """The check's day has ended: ``due`` is a date (the first day it may be served)."""

    end = parse_utc(f"{str(due)[:10]}T00:00:00Z")
    current = parse_utc(now)
    return end is not None and current is not None and current >= end + timedelta(days=1)


def state(repository: Any, check: DelayedCheck, *, due: str | None = None, now: str | None = None,
          entry: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """What a reader shows: the state and its reason, the question, the commitment, the date and the answer. A question
    still being written past its date (``due``: the receipt's, before the question exists) reads ``missing``.
    ``source`` and ``propensity`` are the realized ones (``policy`` when the close's fallback decided), ``assigned``
    the draw's; ``entry`` is the lesson receipt's entry for the check, when the reader has it."""

    recorded, reason = check.recorded_state()
    if entry is not None and due is None:
        due = entry.get("due")
    realized = check.realized(entry)
    out: dict[str, Any] = {"state": recorded, "reason": reason, "source": realized.get("source") or check.source,
                           "item_id": check.item_id, "commitment_id": check.commitment_id, "due": check.due or due,
                           "propensity": realized.get("propensity"), "assigned": check.assigned,
                           **({"policy": realized["policy"]} if realized.get("policy") else {})}
    if recorded == READY and check.item_id:
        answer = answer_after(repository, check.item_id, check.ready_at)
        if answer is not None:
            out.update(state=ANSWERED, **answer)
    if recorded == BEING_WRITTEN and out["due"] and now and past(out["due"], now):
        out.update(state=MISSING, reason=NOT_WRITTEN_BY_ITS_DATE)
    return out


def exposure_since(repository: Any, check: DelayedCheck, *, now: str) -> str | None:
    """Why a check can no longer be taken cold at ``now``, or None (the module docstring).

    The window opens at the commitment, not at ``ready``: while the question is still being written another lesson
    may re-teach the LO, and that counts. The committing lesson's own checks are not counted here: what that lesson
    displayed is the screen's to judge (``teacher.delayed_generated.screen``)."""

    since = check.committed_at or check.ready_at
    if since is None or not check.item_id:
        return None
    verdict = production_admissibility(repository, practice_item_id=check.item_id,
                                       learning_object_id=check.learning_object_id, produced_at=now, since=since)
    if not verdict.admissible:
        return "answer_shown_since"
    with repository.connection() as connection:
        retaught = connection.execute(
            "SELECT 1 FROM lesson_checks WHERE learning_object_id = ? AND lesson_id != ? AND created_at > ? "
            "AND created_at <= ? LIMIT 1",
            (check.learning_object_id, check.lesson_id, since, now)).fetchone()
    return "retaught_since" if retaught else None


def answer_exposure(repository: Any, item_id: str, *, at: str) -> tuple[DelayedCheck, str] | None:
    """A generated delayed check's answer, at ``at``: its check and why the answer is not cold (anything shown on its
    topic since the commitment, through the submission), or None (not a ready generated check, or cold). Asked in
    the answer's transaction, so an exposure between opening the check and submitting it is caught."""

    check = next((c for c in checks(repository, item_id=item_id).values()
                  if c.item_id == item_id and c.source == GENERATED and READY in c.events), None)
    if check is None:
        return None
    why = exposure_since(repository, check, now=at)
    return (check, why) if why is not None else None


def current_state(repository: Any, check: DelayedCheck, *, now: str, entry: Mapping[str, Any] | None = None
                  ) -> dict[str, Any]:
    """The one current reading of a check: :func:`state` as recorded, and ``exposed`` (reason, ``recorded: False``)
    when a ready, unanswered question's topic was shown since its commitment and no door or worker has recorded it
    yet. Read-only: the worker records it (:func:`record_exposures`)."""

    shown = state(repository, check, now=now, entry=entry)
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
        with repository.atomic():
            identity.withdraw(repository, check.item_id, reason=f"lesson_delayed_{why}", clock=clock)
            write_event(repository, algorithm_version=algorithm_version, lesson_id=check.lesson_id,
                        node_id=check.node_id, learning_object_id=check.learning_object_id, event=EXPOSED,
                        source=GENERATED, item_id=check.item_id, commitment_id=check.commitment_id, due=check.due,
                        reason=why, detail={"at": "worker"}, clock=clock)
        recorded += 1
    return recorded


def _due_now(check: DelayedCheck, now: str) -> bool:
    return bool(check.due) and str(check.due)[:10] <= str(now)[:10]


def due_items(repository: Any, *, now: str) -> frozenset[str]:
    """The generated questions whose own Check once may serve them now: ready, on or after the date, unanswered and
    not exposed. Read-only; the door records an exposure (:func:`serve_refusal`)."""

    out = set()
    for check in checks(repository).values():
        if check.recorded_state()[0] != READY or check.source != GENERATED or not check.item_id:
            continue
        if not _due_now(check, now) or answer_after(repository, check.item_id, check.ready_at) is not None:
            continue
        if exposure_since(repository, check, now=now) is not None:
            continue
        out.add(check.item_id)
    return frozenset(out)


def serve_refusal(repository: Any, item_id: str, *, clock: Clock | None = None) -> str | None:
    """A door's verdict for a generated delayed check: None when its own Check once may serve it now (the caller then
    takes FG1's first-serve claim, which decides a re-open), else why not. An exposure found here is recorded
    (``exposed``) and the question withdrawn, so no door serves it again."""

    from learnloop.followup_serve import identity

    check = next((c for c in checks(repository, item_id=item_id).values() if c.item_id == item_id), None)
    if check is None or check.recorded_state()[0] != READY:
        return identity.GENERATED_PROBE_CLOSED if check is not None and check.recorded_state()[0] in (
            MISSING, EXPOSED) else identity.GENERATED_PROBE_RESERVED
    now = utc_now_iso(clock)
    if not _due_now(check, now):
        return identity.GENERATED_PROBE_RESERVED
    if item_id in identity.closed_probe_ids(repository):
        return None
    why = exposure_since(repository, check, now=now)
    if why is not None:
        with repository.atomic():
            identity.withdraw(repository, item_id, reason=f"lesson_delayed_{why}", clock=clock)
            # The tag the check was made ready under (a door holds no vault); the writer fence checks the connection's.
            write_event(repository, algorithm_version=str(check.events[READY]["algorithm_version"]),
                        lesson_id=check.lesson_id,
                        node_id=check.node_id, learning_object_id=check.learning_object_id, event=EXPOSED,
                        source=GENERATED, item_id=item_id, commitment_id=check.commitment_id, due=check.due,
                        reason=why, clock=clock)
        return identity.GENERATED_PROBE_CLOSED
    return None


__all__ = [
    "ADMITTED", "ANSWERED", "BEING_WRITTEN", "COMMITTED", "DelayedCheck", "EXPOSED", "GENERATED", "MISSING",
    "NOT_WRITTEN_BY_ITS_DATE", "PURPOSE", "READY", "STATES", "VAULT", "VAULT_ITEM_GONE", "answer_after",
    "answer_exposure", "check_of", "checks", "current_state", "due_items", "lifecycle", "record_exposures",
    "exposure_since", "past", "serve_refusal", "state", "write_event",
]
