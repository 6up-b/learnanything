"""Zeigarnik Cliffhanger Handles ("Handle for tomorrow?", WB3 DA5).

Append-only ``session_cliffhangers`` (``RAW_LEDGER``, migration 277) capture an optional
one-line curiosity thread at session wrap-up and surface it as tomorrow's System-1 launch
headline. Strictly Tier-2b intent (``propensity_kind='none'``); never writes evidence.
"""

from __future__ import annotations

import sqlite3
import uuid
from typing import Any

from learnloop.clock import Clock, utc_now_iso

MAX_CLIFFHANGER_CHARS = 280


def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    return (
        connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
            (table,),
        ).fetchone()
        is not None
    )


def record_cliffhanger(
    connection: sqlite3.Connection,
    text: str,
    *,
    session_id: str | None = None,
    desk_id: str | None = None,
    goal_id: str | None = None,
    clock: Clock | None = None,
) -> dict[str, Any]:
    """Persist an append-only Zeigarnik cliffhanger handle for tomorrow's launch."""

    cleaned = " ".join(str(text or "").split())
    if not cleaned:
        raise ValueError("Cliffhanger handle text must not be empty.")
    if len(cleaned) > MAX_CLIFFHANGER_CHARS:
        raise ValueError(f"Cliffhanger handle must be at most {MAX_CLIFFHANGER_CHARS} characters.")
    cliffhanger_id = f"cliff_{uuid.uuid4().hex[:16]}"
    created_at = utc_now_iso(clock)
    connection.execute(
        "INSERT INTO session_cliffhangers (cliffhanger_id, session_id, desk_id, goal_id, text, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (cliffhanger_id, session_id, desk_id, goal_id, cleaned, created_at),
    )
    return {
        "cliffhanger_id": cliffhanger_id,
        "session_id": session_id,
        "desk_id": desk_id,
        "goal_id": goal_id,
        "text": cleaned,
        "created_at": created_at,
    }


def latest_cliffhanger(
    connection: sqlite3.Connection,
    *,
    desk_id: str | None = None,
    goal_id: str | None = None,
) -> dict[str, Any] | None:
    """Return the most recent Zeigarnik cliffhanger (optionally scoped by desk or goal)."""

    if not _table_exists(connection, "session_cliffhangers"):
        return None
    clauses: list[str] = []
    params: list[Any] = []
    if desk_id is not None:
        clauses.append("desk_id = ?")
        params.append(desk_id)
    if goal_id is not None:
        clauses.append("goal_id = ?")
        params.append(goal_id)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    row = connection.execute(
        f"SELECT cliffhanger_id, session_id, desk_id, goal_id, text, created_at "
        f"FROM session_cliffhangers {where} ORDER BY created_at DESC, rowid DESC LIMIT 1",
        tuple(params),
    ).fetchone()
    if row is None:
        return None
    return {
        "cliffhanger_id": str(row[0]),
        "session_id": row[1],
        "desk_id": row[2],
        "goal_id": row[3],
        "text": str(row[4]),
        "created_at": str(row[5]),
    }


def recent_cliffhangers(connection: sqlite3.Connection, *, limit: int = 5) -> list[dict[str, Any]]:
    """Return up to ``limit`` most recent cliffhanger handles, newest first."""

    if not _table_exists(connection, "session_cliffhangers"):
        return []
    rows = connection.execute(
        "SELECT cliffhanger_id, session_id, desk_id, goal_id, text, created_at "
        "FROM session_cliffhangers ORDER BY created_at DESC, rowid DESC LIMIT ?",
        (max(1, int(limit)),),
    ).fetchall()
    return [
        {
            "cliffhanger_id": str(row[0]),
            "session_id": row[1],
            "desk_id": row[2],
            "goal_id": row[3],
            "text": str(row[4]),
            "created_at": str(row[5]),
        }
        for row in rows
    ]


__all__ = [
    "MAX_CLIFFHANGER_CHARS",
    "latest_cliffhanger",
    "recent_cliffhangers",
    "record_cliffhanger",
]
