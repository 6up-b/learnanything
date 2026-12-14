"""The decision records' store (migration 253, ADR-017): a write with its own short transaction, and a trace's calls.

``learnloop.provenance`` holds the record, the trace and the read; this module
adds what needs a ``Repository``: :func:`write_decision` for a shell that holds
no connection (it joins the repository's pinned or atomic connection when one
is active, and takes a short transaction of its own otherwise), and
:func:`trace_model_calls`, the join from a trace to its model calls by
``model_call_receipts.trace_id`` (metadata only: never the prompt or the output), and
:func:`discarded_calls`, the calls that answered after their decision was taken.
"""

from __future__ import annotations

import logging
import re
import sqlite3
from collections.abc import Iterable, Mapping
from datetime import datetime, timezone
from typing import Any

from learnloop import provenance

LOG = logging.getLogger(__name__)

#: The receipt columns ``why`` shows for a trace's calls: ids, times, statuses and
#: accounting. ``input_text``, ``schema_json`` and ``output_text`` are payloads.
TRACE_CALL_COLUMNS = (
    "id", "trace_id", "parent_call_id", "owner_kind", "owner_id", "purpose", "provider", "model", "status",
    "error_type", "started_at", "finished_at", "input_tokens", "output_tokens", "cost",
)


def write_decision(repository: Any, record: provenance.DecisionRecord) -> str | None:
    """Write ``record`` through ``repository``; its id, or ``None`` when it was not written. Never raises.

    It joins a transaction the caller holds on a pinned or atomic connection without committing it
    (:func:`provenance.write_through`), and takes a short one of its own otherwise.
    """

    return provenance.write_through(repository, record)


def job_attempt_decisions(repository, job_id, *, record=None, publish=True):
    """Keep a pending author verdict on its job until its decision row commits.

    A new verdict replaces the interrupted verdict with the same ID. Each successful insert and removal
    share the caller's transaction, including a figure commit or lease expiry.
    """
    with repository.atomic():
        job = repository.get_ingest_job(job_id) if job_id else None
        if job is None:
            if publish and record:
                write_decision(repository, record)
            return
        payload = dict(job["payload"])
        pending = payload.pop("pending_author_verdicts", {})
        if not (pending or record):
            return
        if record:
            pending[record.id] = record.as_dict()
        if publish:
            pending = {key: row for key, row in pending.items()
                       if write_decision(repository, provenance.DecisionRecord(**row)) is None}
        if pending:
            payload["pending_author_verdicts"] = pending
        repository.update_ingest_job_payload(job_id, payload)


def write_decision_without_waiting(repository: Any, record: provenance.DecisionRecord) -> str | None:
    """Write ``record`` in a short transaction on a connection of its own that never waits for a lock; its id, or
    ``None``. Never raises.

    For a caller on a wall-clock budget holding no transaction (the router's spend guard after a refusal): a lock
    held elsewhere, another writer's or, in rollback-journal mode, a reader's snapshot that blocks the commit, drops
    the record with a warning instead of holding the caller for the busy timeout.
    """

    from learnloop.db.connection import connect

    connection = None
    try:
        connection = connect(repository.sqlite_path)
        connection.execute("PRAGMA busy_timeout = 0")
        return provenance.write(connection, record)
    except Exception as exc:  # noqa: BLE001 - a record never changes the decision it describes
        LOG.warning("decision record %r not written (trace %s): %s", record.kind,
                    record.trace_id or provenance.current_trace(), type(exc).__name__)
        return None
    finally:
        if connection is not None:
            try:
                if connection.in_transaction:  # a commit refused for a lock leaves its transaction open
                    connection.rollback()
                connection.close()
            except Exception:  # noqa: BLE001 - closing discards whatever is left
                pass


#: What retention leaves in a pruned record's two payload columns (migration 254's trigger allows exactly these).
PRUNED_ALTERNATIVES = "[]"
PRUNED_FACTS = '{"payload_pruned":true}'
#: Records whose payload retention keeps: their facts are compact ids, hashes and codes, and they are the only stored
#: account of what ended a check on your own (``attempts.check_end_records``), which a report reads per month for as
#: long as the vault exists. Clearing them would turn an attributed end into an unknown one.
PAYLOAD_KEPT_KINDS = ("check_end",)


def prune_decision_payloads(connection: Any, *, before: str) -> int:
    """Clear ``alternatives_json`` and ``facts_json`` on records created before ``before``
    (``router.payload_retention_days``, as ``db.stores.router.prune_router_payloads`` does for the router's
    payloads); the row, its identity and its pointers stay. The number of rows cleared; 0 below migration 254, whose
    trigger is what permits the update (253's refuses every one). Records of :data:`PAYLOAD_KEPT_KINDS` keep theirs."""

    kept = ", ".join("?" for _ in PAYLOAD_KEPT_KINDS)
    try:
        return connection.execute(
            f"UPDATE {provenance.TABLE} SET alternatives_json = ?, facts_json = ? WHERE created_at < ? "
            f"AND NOT (alternatives_json = ? AND facts_json = ?) AND kind NOT IN ({kept})",
            (PRUNED_ALTERNATIVES, PRUNED_FACTS, before, PRUNED_ALTERNATIVES, PRUNED_FACTS, *PAYLOAD_KEPT_KINDS),
        ).rowcount
    except sqlite3.OperationalError as exc:
        if "no such table" in str(exc):
            return 0
        raise
    except sqlite3.IntegrityError as exc:
        if "append-only" in str(exc):  # migration 253's trigger: this vault has no retention yet
            return 0
        raise


def prune_old_decision_payloads(repository: Any, *, retention_days: int, now: datetime | None = None) -> int:
    """The maintenance pass: clear the payloads of records older than ``retention_days``, in one short transaction.
    Never raises (a locked or older vault keeps its payloads until the next pass)."""

    from datetime import timedelta

    moment = now or datetime.now(timezone.utc)
    moment = moment.replace(tzinfo=timezone.utc) if moment.tzinfo is None else moment.astimezone(timezone.utc)
    before = (moment - timedelta(days=int(retention_days))).strftime("%Y-%m-%dT%H:%M:%S")
    try:
        with repository.connection() as connection:
            return prune_decision_payloads(connection, before=before)
    except Exception as exc:  # noqa: BLE001 - retention is housekeeping; it never fails what runs it
        LOG.warning("decision record payloads not pruned: %s", type(exc).__name__)
        return 0


def trace_model_calls(connection: Any, trace_ids: Iterable[str]) -> list[dict[str, Any]]:
    """Model calls made under any of ``trace_ids``, oldest first (empty below migration 253)."""

    traces = sorted({str(trace) for trace in trace_ids if trace})
    if not traces:
        return []
    try:
        rows = connection.execute(
            f"SELECT {', '.join(TRACE_CALL_COLUMNS)} FROM model_call_receipts "
            f"WHERE trace_id IN ({', '.join('?' for _ in traces)}) ORDER BY started_at, id",
            traces,
        ).fetchall()
    except sqlite3.OperationalError as exc:
        if "no such column" in str(exc) or "no such table" in str(exc):
            return []
        raise
    return [dict(zip(TRACE_CALL_COLUMNS, row, strict=True)) for row in rows]


#: Record kinds whose ``created_at`` is at or after the moment the decision took its models' answers, so a call of its
#: traces that finished later answered too late and was discarded. ``plan_block`` stamps that moment. The follow-up
#: gate's record is written just after its draw, so a call finishing in between is missed (``late_ms`` is a lower
#: bound) but nothing on time is ever called late. A kind whose ``created_at`` could precede its draw never joins.
LATE_ANSWER_KINDS = frozenset({"plan_block", "followup_gate"})


def _moment(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=timezone.utc)


_FRACTION = re.compile(r"T\d\d:\d\d:\d\d(?:[.,](\d+))?")


def time_precision_ms(*values: Any) -> int | None:
    """The coarsest precision, in ms, among ISO times (``1000`` for whole seconds, ``1`` for ms or finer): the
    precision of a difference between them, e.g. ``late_ms`` from a receipt's ``finished_at`` stored to the second."""

    precisions = []
    for value in values:
        found = _FRACTION.search(value) if isinstance(value, str) else None
        if found is None:
            return None
        digits = len(found.group(1) or "")
        precisions.append(10 ** (3 - digits) if digits < 3 else 1)
    return max(precisions) if precisions else None


def discarded_calls(records: Iterable[provenance.DecisionRecord],
                    calls: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The calls each decision discarded: started before it under its own or its prefetch's trace, for its boundary
    key when it names one, and finished after it (``late_ms``) or not at all (``late_ms`` None). Derived at read time,
    with no write: a late answer comes after its decision's record by definition."""

    calls = list(calls)
    out: list[dict[str, Any]] = []
    for record in records:
        decided = _moment(record.created_at)
        if record.kind not in LATE_ANSWER_KINDS or record.parent_id is not None or decided is None:
            continue
        traces = {record.trace_id, record.facts.get("prefetch_trace")} - {None}
        key = record.facts.get("boundary_key")
        for call in calls:
            started, finished = _moment(call.get("started_at")), _moment(call.get("finished_at"))
            if call.get("trace_id") not in traces or (key and call.get("owner_id") != key):
                continue
            if started is None or started > decided or (finished is not None and finished <= decided):
                continue
            out.append({
                "record_id": record.id, "call_id": call.get("id"), "trace_id": call.get("trace_id"),
                "purpose": call.get("purpose"), "model": call.get("model"), "status": call.get("status"),
                "finished_at": call.get("finished_at"),
                "late_ms": None if finished is None else int(round((finished - decided).total_seconds() * 1000)),
                "late_ms_precision_ms": None if finished is None else time_precision_ms(call.get("finished_at"),
                                                                                         record.created_at),
                "label": "native",
            })
    return out


#: ``daily_plan.router_runtime.RECEIPT_OWNER``: the owner kind of a router model call, whose ``owner_id`` is the
#: decision's boundary key (named here, not imported: a store doesn't import the planner).
ROUTER_OWNER = "router_decision"


def unclaimed_calls(connection: Any, records: Iterable[provenance.DecisionRecord],
                    calls: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Router calls whose boundary key no decision names: neither a shown record nor any logged router decision. Their
    decision was never made (its key changed before the serve, or its prefetch was evicted), so whatever they answered
    or failed with went nowhere. Derived at read time, with no write."""

    router = [call for call in calls if call.get("owner_kind") == ROUTER_OWNER and call.get("owner_id")]
    keys = {str(call["owner_id"]) for call in router}
    claimed = {record.facts.get("boundary_key") for record in records} & keys
    rest = sorted(keys - claimed)
    if rest:
        try:
            found = connection.execute(
                "SELECT DISTINCT json_extract(detail_json, '$.mixture.boundary_key') FROM router_decisions "
                f"WHERE json_extract(detail_json, '$.mixture.boundary_key') IN ({', '.join('?' for _ in rest)})", rest,
            ).fetchall()
            claimed |= {row[0] for row in found}
        except sqlite3.Error:
            return []  # no ledger to check against: say nothing rather than call everything unclaimed
    return [{"call_id": call.get("id"), "trace_id": call.get("trace_id"), "boundary_key": call.get("owner_id"),
             "purpose": call.get("purpose"), "model": call.get("model"), "status": call.get("status"),
             "error_type": call.get("error_type")}
            for call in router if call["owner_id"] not in claimed]


# -- the queue hop: a job continues the trace that queued it ---------------------------------------------------

#: A job was queued (``subject = job:<id>``). The worker that leases the job continues this record's trace, with
#: the record as the cause of everything the job records, so submit, grade, diagnosis and follow-up share one trace.
JOB_ENQUEUED = "job_enqueued"


def job_enqueued_record(*, queue: str, job_id: str, job_kind: str, rule: str | None = None,
                        facts: Mapping[str, Any] | None = None) -> provenance.DecisionRecord:
    """The record of one queued job (pure). ``queue`` is its table, ``job_kind`` its kind there, ``rule`` why it was
    queued (``queued`` unless a caller says, e.g. ``requeued``); ``facts`` holds ids and codes only (what a value that is
    not a code would be is dropped, so one odd id never drops the record)."""

    kept = {key: value for key, value in dict(facts or {}).items()
            if value is None or isinstance(value, (bool, int, float)) or provenance.is_code(value)}
    return provenance.DecisionRecord(
        kind=JOB_ENQUEUED, status="deferred", subject_kind="job", subject_id=job_id, decided_by=queue,
        rule=rule or "queued", facts={"queue": queue, "job_kind": job_kind, **kept}, detail_table=queue,
        detail_id=job_id, parent_id=provenance.current_cause(),
    )


def record_job_enqueued(connection: Any, *, queue: str, job_id: str | None, job_kind: str, rule: str | None = None,
                        facts: Mapping[str, Any] | None = None) -> str | None:
    """Write a queued job's record on the enqueuing connection, in its transaction; its id, or None. Never raises.

    Called only when the enqueue inserted (or requeued) a row, so a repeated enqueue of the same job leaves one record.
    """

    if not job_id:
        return None
    try:
        record = job_enqueued_record(queue=queue, job_id=str(job_id), job_kind=job_kind, rule=rule, facts=facts)
    except Exception as exc:  # noqa: BLE001 - a record never changes the decision it describes
        LOG.warning("decision record %r not written (trace %s): %s", JOB_ENQUEUED, provenance.current_trace(),
                    type(exc).__name__)
        return None
    return provenance.write(connection, record)


def continue_job_trace(repository: Any, job_id: str) -> str | None:
    """Continue the trace that queued ``job_id`` for the rest of the worker's scope; the trace now current.

    Reads one thing of the table: the newest ``job_enqueued`` record's trace and id for this job (a requeued job
    continues its latest enqueuer). No record (a job queued before this existed, or whose record did not write):
    the job keeps the scope's own trace. Never raises: a failed read leaves the trace as it was. The trace and id go
    to the ``ContextVar`` only; no record's content reaches the job.
    """

    query = (f"SELECT trace_id, id FROM {provenance.TABLE} WHERE kind = ? AND subject_kind = 'job' "
             "AND subject_id = ? ORDER BY created_at DESC, id DESC LIMIT 1", (JOB_ENQUEUED, str(job_id)))
    try:
        connection = repository.connection()
        if getattr(connection, "owns_connection", False):
            with connection as owned:
                row = owned.execute(*query).fetchone()
        else:  # a pinned connection's exit would commit whatever its holder has open
            row = connection.execute(*query).fetchone()
    except Exception as exc:  # noqa: BLE001 - below migration 253, or a closed connection: the job runs as it would
        LOG.debug("job %s keeps its own trace: %s", job_id, type(exc).__name__)
        return provenance.current_trace()
    if row is None:
        return provenance.continue_trace(None)
    return provenance.continue_trace(str(row[0]), cause=str(row[1]))
