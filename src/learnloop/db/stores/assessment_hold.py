"""A lesson's delayed check's lifecycle state, read once: the reading behind both the item door
(``followup_serve.delayed_access``) and the class of items an assessment holds (``exam_material.held_items``, which
adds the exam pool's reservations).

A check (follow-up identity source ``lesson_delayed``) is held from its serve to its answer, and for good once it was
withdrawn unanswered (retired, or recorded missing or exposed after its serve): :data:`HELD_STATES`. The door and the
class read the same rows the same way, so they cannot disagree. Nothing here is derived: the identity, its burns, the
attempts and the delayed-check ledger are raw, so every device and a rebuild read the same answer, and an attempt's
row ends a check's hold in the answer's own transaction.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

#: The identity source of a lesson's delayed check (``followup_serve.identity.LESSON_DELAYED_SOURCE``).
DELAYED_SOURCE = "lesson_delayed"
RESERVED, SERVED, ANSWERED, WITHDRAWN = "reserved", "served_unanswered", "answered", "withdrawn"
#: The delayed-check states the class holds.
HELD_STATES = frozenset({RESERVED, SERVED, WITHDRAWN})


def _present(connection: Any, table: str) -> bool:
    return connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)).fetchone() is not None


def _wanted(item_ids: Iterable[str] | None) -> list[str] | None:
    if item_ids is None:
        return None
    return sorted({str(item_id) for item_id in item_ids if item_id})


def delayed_check_states(connection: Any, item_ids: Iterable[str] | None = None) -> dict[str, str]:
    """``{item id: state}`` for the lesson delayed checks among ``item_ids`` (every one when None)."""

    wanted = _wanted(item_ids)
    if wanted == [] or not _present(connection, "generated_probe_items"):
        return {}
    params: list[Any] = [DELAYED_SOURCE]
    where = "source = ?"
    if wanted is not None:
        where += f" AND practice_item_id IN ({','.join('?' for _ in wanted)})"
        params.extend(wanted)
    ids = [str(row[0]) for row in connection.execute(
        f"SELECT practice_item_id FROM generated_probe_items WHERE {where}", params)]
    if not ids:
        return {}
    marks = ",".join("?" for _ in ids)
    answered = {str(row[0]) for row in connection.execute(
        f"SELECT DISTINCT practice_item_id FROM practice_attempts WHERE practice_item_id IN ({marks})", ids)}
    burns: dict[str, set[str]] = {}
    for item_id, kind in connection.execute(
            f"SELECT practice_item_id, kind FROM generated_probe_burns WHERE practice_item_id IN ({marks})", ids):
        burns.setdefault(str(item_id), set()).add(str(kind))
    ended: set[str] = set()
    if _present(connection, "lesson_delayed_checks"):
        ended = {str(row[0]) for row in connection.execute(
            f"SELECT DISTINCT item_id FROM lesson_delayed_checks WHERE item_id IN ({marks}) "
            "AND event IN ('missing', 'exposed')", ids)}
    out: dict[str, str] = {}
    for item_id in ids:
        kinds = burns.get(item_id, set())
        if item_id in answered:
            out[item_id] = ANSWERED
        elif "retired" in kinds or item_id in ended:
            out[item_id] = WITHDRAWN
        elif "served" in kinds:
            out[item_id] = SERVED
        else:
            out[item_id] = RESERVED
    return out


__all__ = ["ANSWERED", "DELAYED_SOURCE", "HELD_STATES", "RESERVED", "SERVED", "WITHDRAWN", "delayed_check_states"]
