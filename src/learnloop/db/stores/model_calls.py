"""Short transactions for call receipts and validated ingestion checkpoints."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any
from contextlib import closing

from learnloop.db.connection import connect
from learnloop.db.scopes import allow_late_model_records
from learnloop.db.stores.source_service import ReservationReleased, released_reservations

#: Optional receipt labels (``learnloop.ai.execution.call_labels``).
LABEL_FIELDS = ("judge", "question_set_version", "state_hash")


_FINISH_FIELDS = ("status", "finished_at", "input_tokens", "output_tokens", "cached_input_tokens", "cache_write_tokens", "reasoning_tokens", "cost", "provider_response_id", "resolved_model", "usage_json", "finish_reason", "error_type", "output_text")


def root_calls(connection: Any, *, owner_kind: str, owner_id: str, question_set_version: str) -> int:
    """Logical model calls (root receipts) one owner made under one question set, failed and unfinished ones
    included: a receipt is written before its request is sent, so each is a call that may have been paid for."""

    row = connection.execute(
        "SELECT COUNT(*) FROM model_call_receipts WHERE owner_kind = ? AND owner_id = ? "
        "AND parent_call_id IS NULL AND question_set_version = ?",
        (owner_kind, owner_id, question_set_version),
    ).fetchone()
    return int(row[0] or 0)


def annotate_started_receipt(connection: Any, call_id: str, notes: dict[str, Any]) -> None:
    """Attach request metadata before send, in the decision writer's transaction."""
    row = connection.execute("SELECT budget_json FROM model_call_receipts WHERE id=? AND status='started'",
                             (call_id,)).fetchone()
    if row is None:
        raise ValueError("A request annotation needs a started receipt")
    # Keep other observers' budget and retry annotations, including explicit nulls in a snapshot.
    budget = {**json.loads(row[0] or "{}"), **notes}
    connection.execute("UPDATE model_call_receipts SET budget_json=? WHERE id=?", (json.dumps(budget), call_id))


def finish_receipt(connection: Any, event: dict[str, Any], *, owner_kind: str, owner_id: str) -> None:
    """Finalize a started receipt on the caller's connection (the caller owns the transaction)."""

    finished = connection.execute(
        f"UPDATE model_call_receipts SET {','.join(f'{field}=?' for field in _FINISH_FIELDS)} WHERE id=? AND status='started' AND owner_kind=? AND owner_id=? RETURNING purpose",
        (*(event.get(field) for field in _FINISH_FIELDS), event["id"], owner_kind, owner_id),
    ).fetchone()
    if (finished and event.get("receipt_checkpoint") and event.get("status") == "completed"
            and event.get("output_text") is not None):
        key, tokens = event["receipt_checkpoint"]
        result = json.loads(event["output_text"])
        # A crash after this receipt commits must leave the validated answer available to resume.
        insert_checkpoint(connection, key, purpose=finished[0], result=result,
                          usage={"input_tokens_estimate": tokens,
                                 "output_tokens_estimate": max(1, len(json.dumps(result, ensure_ascii=False)) // 4)})
        connection.execute("UPDATE model_call_receipts SET budget_json=json_set(COALESCE(budget_json,'{}'), "
                           "'$.checkpoint_key', ?) WHERE id=?", (key, event["id"]))


def insert_checkpoint(connection: Any, cache_key: str, *, purpose: str, result: dict[str, Any], usage: dict[str, Any] | None = None) -> None:
    """Write a checkpoint once on the caller's connection (the caller owns the transaction)."""

    connection.execute(
        "INSERT INTO model_work_checkpoints(cache_key,purpose,result_json,usage_json,created_at) VALUES (?,?,?,?,?) ON CONFLICT(cache_key) DO NOTHING",
        (cache_key, purpose, json.dumps(result, sort_keys=True), json.dumps(usage or {}, sort_keys=True), datetime.now(timezone.utc).isoformat()),
    )


def update_checkpoint(connection: Any, cache_key: str, *, expected: Any, result: Any) -> bool:
    """Replace one checkpoint's answer while it is still ``expected`` (the stored text, compared as
    :func:`delete_checkpoint` compares it), on the caller's connection: a change another process made first is never
    overwritten. Whether the row changed."""

    cursor = connection.execute(
        "UPDATE model_work_checkpoints SET result_json=? WHERE cache_key=? AND result_json=?",
        (json.dumps(result, sort_keys=True), cache_key, json.dumps(expected, sort_keys=True)),
    )
    return cursor.rowcount == 1


def checkpoints_under(connection: Any, prefix: str) -> list[dict[str, Any]]:
    """Every checkpoint whose key starts with ``prefix``, oldest first."""

    rows = connection.execute(
        "SELECT cache_key, result_json, created_at FROM model_work_checkpoints WHERE cache_key >= ? AND cache_key < ? "
        "ORDER BY created_at, cache_key", (prefix, prefix + "\U0010ffff"),
    ).fetchall()
    return [{"key": row[0], "result": json.loads(row[1]), "created_at": row[2]} for row in rows]


def delete_checkpoint(connection: Any, cache_key: str, *, result: Any = None) -> None:
    """Delete one checkpoint on the caller's connection (the caller owns the transaction).

    With ``result``, only while the stored answer is that one: a run drops the answer it judged, and by the time
    it does another run may have dropped it and saved a fresh one under the same key. The comparison is on the
    stored text, written by :func:`insert_checkpoint` with the same serialization, in one statement."""

    if result is None:
        connection.execute("DELETE FROM model_work_checkpoints WHERE cache_key=?", (cache_key,))
        return
    connection.execute("DELETE FROM model_work_checkpoints WHERE cache_key=? AND result_json=?",
                       (cache_key, json.dumps(result, sort_keys=True)))


class ModelCallStoreMixin:
    def record_model_event(self, action: str, event: dict[str, Any], *, owner_kind: str, owner_id: str) -> None:
        if action == "finish":
            # This call already owns a durable start. A late response may
            # finalize only that receipt, never a canonical row. Use a separate
            # short connection so a borrowed job fence cannot drop known usage
            # after takeover.
            with allow_late_model_records(), closing(connect(self.sqlite_path, read_only=self._read_only)) as connection, connection:
                finish_receipt(connection, event, owner_kind=owner_kind, owner_id=owner_id)
            return
        with self.connection() as connection:
            if action == "start":
                fields = ("id", "parent_call_id", "purpose", "provider", "model", "endpoint", "prompt_hash", "schema_hash", "input_text", "schema_json", "budget_json", "output_budget_tokens", "started_at")
                # Judgment-call labels (migration 175) are written only when a
                # caller set them, so unlabelled calls keep working on a
                # database below that migration.
                fields += tuple(label for label in LABEL_FIELDS if event.get(label) is not None)
                # The trace (migration 253, ADR-017) likewise, so a call made outside every entry point
                # still records on a database below it.
                if event.get("trace_id") is not None:
                    fields += ("trace_id",)
                connection.execute(
                    f"INSERT INTO model_call_receipts ({','.join(fields)},owner_kind,owner_id,status) VALUES ({','.join('?' for _ in fields)},?,?,'started')",
                    (*(event.get(field) for field in fields), owner_kind, owner_id),
                )
                # Fenced by the daily cap's recovery (sources spend accounting):
                # a root receipt naming a reservation recovery released does
                # not start, so its request is never sent. Checked after the
                # insert, in its transaction, so the release cannot interleave.
                if event.get("budget_json"):
                    released = released_reservations(connection, event.get("budget_json"))
                    if released:
                        raise ReservationReleased(
                            f"reservation {', '.join(released)} was released by recovery (its owner was presumed "
                            "terminal): the request is not sent")
            else:
                raise ValueError(f"Unknown model receipt action: {action}")

    def model_call_roots_since(self, *, owner_kind: str, since: str) -> int:
        """Logical model calls (root receipts) of one owner kind started at or
        after ``since`` -- failed and unfinished calls included, since a receipt
        is written before its request is sent."""

        with self.connection() as connection:
            row = connection.execute(
                "SELECT COUNT(*) FROM model_call_receipts WHERE owner_kind = ? AND parent_call_id IS NULL "
                "AND started_at >= ?",
                (owner_kind, since),
            ).fetchone()
        return int(row[0] or 0)

    def model_call_roots_for(self, *, owner_kind: str, owner_id: str, question_set_version: str) -> int:
        """:func:`root_calls` in a connection of its own."""

        with self.connection() as connection:
            return root_calls(connection, owner_kind=owner_kind, owner_id=owner_id,
                              question_set_version=question_set_version)

    def model_call_times(self, *, owner_kind: str, owner_id: str) -> list[dict[str, Any]]:
        """When each of one owner's model calls was sent and, once it finished, ended: ``id``, ``status``,
        ``started_at``, ``finished_at``, oldest first. A receipt is written before its request is sent, so a
        ``started`` one is a request in flight (or one whose end was never recorded)."""

        with self.connection() as connection:
            rows = connection.execute(
                "SELECT id, status, started_at, finished_at FROM model_call_receipts "
                "WHERE owner_kind = ? AND owner_id = ? ORDER BY started_at, id",
                (owner_kind, owner_id),
            ).fetchall()
        return [dict(row) for row in rows]

    def model_call_spend_rows(
        self,
        *,
        started_since: str | None = None,
        owner_kind: str | None = None,
        owner_ids: Any = None,
    ) -> list[dict[str, Any]]:
        """Usage rows for spend accounting: every receipt (usage lands on the
        innermost one), optionally since an ISO time and for some owners."""

        query = (
            "SELECT provider, input_tokens, output_tokens, cost, usage_json, output_budget_tokens, budget_json, "
            "parent_call_id, status, started_at, owner_kind, owner_id FROM model_call_receipts WHERE 1=1"
        )
        params: list[Any] = []
        if started_since is not None:
            query += " AND started_at >= ?"
            params.append(started_since)
        if owner_kind is not None:
            query += " AND owner_kind = ?"
            params.append(owner_kind)
        if owner_ids is not None:
            ids = sorted({str(value) for value in owner_ids})
            if not ids:
                return []
            query += f" AND owner_id IN ({','.join('?' for _ in ids)})"
            params.extend(ids)
        with self.connection() as connection:
            rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def model_route_receipts(self) -> list[dict[str, Any]]:
        """Root receipts, oldest first, for the doctor's route health.

        ``failure_text`` is the error text a transport recorded on a failed
        call (``finish_reason`` ``http_<status>`` or ``network``, already
        redacted); any other output, such as a malformed paid answer, is left
        out, so no model output reaches the report.
        """

        with self.connection() as connection:
            rows = connection.execute(
                "SELECT purpose, provider, model, status, started_at, finish_reason, error_type, "
                "CASE WHEN status = 'failed' AND (finish_reason LIKE 'http\\_%' ESCAPE '\\' "
                "OR finish_reason = 'network') THEN substr(output_text, 1, 300) END AS failure_text "
                "FROM model_call_receipts WHERE parent_call_id IS NULL ORDER BY started_at, rowid"
            ).fetchall()
        return [dict(row) for row in rows]

    def model_checkpoint(self, cache_key: str) -> dict[str, Any] | None:
        with self.connection() as connection:
            row = connection.execute("SELECT result_json,usage_json FROM model_work_checkpoints WHERE cache_key=?", (cache_key,)).fetchone()
        return {"result": json.loads(row[0]), "usage": json.loads(row[1])} if row else None

    def save_model_checkpoint(self, cache_key: str, *, purpose: str, result: dict[str, Any], usage: dict[str, Any] | None = None) -> None:
        # Saved even after the job lost ownership (see allow_late_model_records).
        # A separate short connection keeps a borrowed, fenced connection from
        # rejecting it.
        with allow_late_model_records(), closing(connect(self.sqlite_path, read_only=self._read_only)) as connection, connection:
            insert_checkpoint(connection, cache_key, purpose=purpose, result=result, usage=usage)

    def replace_model_checkpoint(self, cache_key: str, *, purpose: str, result: dict[str, Any],
                                 usage: dict[str, Any] | None = None) -> None:
        """Replace whatever checkpoint ``cache_key`` holds with ``result`` in one transaction (a short connection of its
        own, as a save is): a failure between the removal and the save leaves the old checkpoint, never none."""

        with allow_late_model_records(), closing(connect(self.sqlite_path, read_only=self._read_only)) as connection, connection:
            delete_checkpoint(connection, cache_key)
            insert_checkpoint(connection, cache_key, purpose=purpose, result=result, usage=usage)

    def model_checkpoints_under(self, prefix: str) -> list[dict[str, Any]]:
        with self.connection() as connection:
            return checkpoints_under(connection, prefix)

    def update_model_checkpoint(self, cache_key: str, *, expected: Any, result: Any) -> bool:
        # A short connection of its own, as a save is (a borrowed, fenced connection would refuse it).
        with allow_late_model_records(), closing(connect(self.sqlite_path, read_only=self._read_only)) as connection, connection:
            return update_checkpoint(connection, cache_key, expected=expected, result=result)

    def discard_model_checkpoint(self, cache_key: str, *, result: Any = None) -> None:
        """Delete a checkpoint whose stored result no longer validates, or
        whose answer the quality gates rejected.

        Checkpoints are write-once, so an unreadable or rejected one would
        otherwise fail every retry of the work it was meant to save. ``result``
        names the stored answer that was read or judged: a newer one saved
        under the key since is kept (:func:`delete_checkpoint`).
        """

        with self.connection() as connection:
            delete_checkpoint(connection, cache_key, result=result)
