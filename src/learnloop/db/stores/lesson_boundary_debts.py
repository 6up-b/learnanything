"""Persistence of a lesson boundary's debt (migration 284).

A desktop boundary that found a lesson step running owes the open lessons' partial receipts: one row, until a drain
repays it. A drain marks the rows it repays in the same transaction as the receipts it writes, and only rows no other
drain marked first (``drained_at IS NULL``), so a debt is repaid once however many drainers race. The callers own the
transaction.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from typing import Any

from learnloop.ids import new_ulid

TABLE = "lesson_boundary_debts"


def tables_present(connection: sqlite3.Connection) -> bool:
    return connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (TABLE,)).fetchone() is not None


def insert(connection: sqlite3.Connection, *, boundary: str, origin: str | None, recorded_at: str) -> str:
    debt_id = f"lbd_{new_ulid().lower()}"
    connection.execute(f"INSERT INTO {TABLE} (id, boundary, origin, recorded_at) VALUES (?, ?, ?, ?)",
                       (debt_id, boundary, origin, recorded_at))
    return debt_id


def outstanding(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    """The debts no drain has repaid, oldest first; [] before migration 284."""

    if not tables_present(connection):
        return []
    cursor = connection.execute(
        f"SELECT id, boundary, origin, recorded_at FROM {TABLE} WHERE drained_at IS NULL ORDER BY recorded_at, id")
    return [{"id": row[0], "boundary": row[1], "origin": row[2], "recorded_at": row[3]} for row in cursor.fetchall()]


def claim(connection: sqlite3.Connection, debt_ids: Iterable[str], *, by: str, at: str) -> list[str]:
    """Mark the debts repaid by ``by`` at ``at``; returns those this call marked (a debt another drain marked first is
    left as it is and not returned)."""

    claimed = []
    for debt_id in debt_ids:
        cursor = connection.execute(
            f"UPDATE {TABLE} SET drained_at = ?, drained_by = ? WHERE id = ? AND drained_at IS NULL", (at, by, debt_id))
        if cursor.rowcount == 1:
            claimed.append(debt_id)
    return claimed


def unclaim(connection: sqlite3.Connection, debt_ids: Iterable[str]) -> None:
    """Take back this transaction's own marks: a lesson's receipt failed, so the debts stay owed."""

    for debt_id in debt_ids:
        connection.execute(f"UPDATE {TABLE} SET drained_at = NULL, drained_by = NULL WHERE id = ?", (debt_id,))


def get(connection: sqlite3.Connection, debt_id: str) -> dict[str, Any] | None:
    row = connection.execute(
        f"SELECT id, boundary, origin, recorded_at, drained_at, drained_by FROM {TABLE} WHERE id = ?",
        (debt_id,)).fetchone()
    if row is None:
        return None
    return dict(zip(("id", "boundary", "origin", "recorded_at", "drained_at", "drained_by"), row, strict=True))


__all__ = ["TABLE", "claim", "get", "insert", "outstanding", "tables_present", "unclaim"]
