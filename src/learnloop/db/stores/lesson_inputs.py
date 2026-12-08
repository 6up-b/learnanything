"""Lesson steps LS3 persistence (migration 283; spec_lesson_steps_background_v1 §5): the lesson outbox.

One row per learner input to a lesson step, keyed by the client's request id: ``pending`` until one terminal state
(``journaled``, ``done``, ``settled``, ``returned``) is written in the transaction of the lesson row it names. The
learner's words (``payload_json``) are released (set NULL) when the journal holds them, on an explicit discard, or when
a replacement naming the row is journaled; the text-free terminal rows are kept. The callers own the transaction.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Mapping, Sequence
from typing import Any

PENDING = "pending"
JOURNALED = "journaled"
DONE = "done"
SETTLED = "settled"
RETURNED = "returned"
TERMINAL = frozenset({JOURNALED, DONE, SETTLED, RETURNED})
#: Terminal states whose named lesson row holds the words, so the payload goes with the state (§5.4); ``done`` names a
#: control action's row (a control action carries no words).
RELEASING = frozenset({JOURNALED, SETTLED, DONE})


def _dumps(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, default=str)


def tables_present(connection: sqlite3.Connection) -> bool:
    return connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'lesson_inputs'").fetchone() is not None


def _out(cursor: sqlite3.Cursor, row: Sequence[Any]) -> dict[str, Any]:
    data = {description[0]: value for description, value in zip(cursor.description, row, strict=True)}
    data["ref"] = json.loads(data.pop("ref_json") or "{}")
    payload = data.pop("payload_json")
    data["payload"] = None if payload is None else json.loads(payload)
    return data


def get(connection: sqlite3.Connection, request_id: str) -> dict[str, Any] | None:
    cursor = connection.execute("SELECT * FROM lesson_inputs WHERE request_id = ?", (request_id,))
    row = cursor.fetchone()
    return None if row is None else _out(cursor, row)


def insert(connection: sqlite3.Connection, *, request_id: str, lesson_id: str, action: str, ref: Mapping[str, Any],
           based_on_seq: int | None, replaces: str | None, payload: Mapping[str, Any] | None, input_hash: str,
           admitted_by: str, created_at: str) -> None:
    connection.execute(
        "INSERT INTO lesson_inputs(request_id, lesson_id, action, ref_json, based_on_seq, replaces, payload_json, "
        "input_hash, state, admitted_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)",
        (request_id, lesson_id, action, _dumps(dict(ref)), based_on_seq, replaces,
         None if payload is None else _dumps(dict(payload)), input_hash, admitted_by, created_at))


def readmit(connection: sqlite3.Connection, request_id: str, *, admitted_by: str) -> bool:
    """A resend of a ``pending`` row under its own id: the run now working on it."""

    cursor = connection.execute("UPDATE lesson_inputs SET admitted_by = ? WHERE request_id = ? AND state = 'pending'",
                                (admitted_by, request_id))
    return cursor.rowcount == 1


def resolve(connection: sqlite3.Connection, request_id: str, *, state: str, result_turn_id: str | None,
            disposition: str | None, resolved_at: str) -> bool:
    """A ``pending`` row's one terminal state (False: the row is not pending, so nothing changed). A state whose named
    row holds the words releases them in the same statement; ``returned`` keeps them."""

    if state not in TERMINAL:
        raise ValueError(f"not a terminal input state: {state!r}")
    cursor = connection.execute(
        "UPDATE lesson_inputs SET state = ?, result_turn_id = ?, disposition = ?, resolved_at = ?, "
        "payload_json = CASE WHEN ? THEN NULL ELSE payload_json END WHERE request_id = ? AND state = 'pending'",
        (state, result_turn_id, disposition, resolved_at, state in RELEASING, request_id))
    return cursor.rowcount == 1


def release_payload(connection: sqlite3.Connection, request_id: str) -> bool:
    """Release a ``returned`` row's words (the learner's discard, or its journaled replacement). False when there was
    nothing to release (no such row, not returned, or released already)."""

    cursor = connection.execute(
        "UPDATE lesson_inputs SET payload_json = NULL WHERE request_id = ? AND state = 'returned' "
        "AND payload_json IS NOT NULL", (request_id,))
    return cursor.rowcount == 1


def pending_of_lesson(connection: sqlite3.Connection, lesson_id: str) -> list[dict[str, Any]]:
    cursor = connection.execute(
        "SELECT * FROM lesson_inputs WHERE lesson_id = ? AND state = 'pending' ORDER BY created_at, request_id",
        (lesson_id,))
    return [_out(cursor, row) for row in cursor.fetchall()]


def unresolved(connection: sqlite3.Connection, *, lesson_id: str | None = None) -> list[dict[str, Any]]:
    """Inputs whose words are still the learner's to act on: every ``pending`` row and every ``returned`` row that keeps
    its words, oldest first; one lesson's, or the vault's."""

    where = "(state = 'pending' OR (state = 'returned' AND payload_json IS NOT NULL))"
    params: tuple[Any, ...] = ()
    if lesson_id is not None:
        where += " AND lesson_id = ?"
        params = (lesson_id,)
    cursor = connection.execute(f"SELECT * FROM lesson_inputs WHERE {where} ORDER BY created_at, request_id", params)
    return [_out(cursor, row) for row in cursor.fetchall()]


def many(connection: sqlite3.Connection, request_ids: Sequence[str]) -> dict[str, dict[str, Any]]:
    if not request_ids:
        return {}
    marks = ",".join("?" for _ in request_ids)
    cursor = connection.execute(f"SELECT * FROM lesson_inputs WHERE request_id IN ({marks})", tuple(request_ids))
    return {row["request_id"]: row for row in (_out(cursor, raw) for raw in cursor.fetchall())}


__all__ = [
    "DONE", "JOURNALED", "PENDING", "RELEASING", "RETURNED", "SETTLED", "TERMINAL", "get", "insert", "many",
    "pending_of_lesson", "readmit", "release_payload", "resolve", "tables_present", "unresolved",
]
