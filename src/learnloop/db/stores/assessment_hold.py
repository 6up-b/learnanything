"""Which items an assessment holds, read once: the one SQL reading behind ``exam_material.held_items``.

Two kinds of item are held until their administration ends, and no door shows or sends their question's key, rubric
or hints, or offers help on them, meanwhile:

* ``exam``: an unreleased row of a goal's exam pool (``exam_pool_items``), until the pool is released;
* ``delayed_check``: a lesson's generated delayed check (FG1 identity source ``lesson_delayed``) from its serve to its
  answer, and for good once it was withdrawn unanswered (retired, or recorded missing or exposed after its serve).

The delayed check's lifecycle state is read here too (:func:`delayed_check_states`), so the item door's reading of a
check (``followup_serve.delayed_access``) and the class's membership are the same rows read the same way. Nothing here
is derived: the identity, its burns, the attempts and the delayed-check ledger are raw, so every device and a rebuild
read the same answer, and an attempt's row ends a check's hold in the answer's own transaction.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

EXAM, DELAYED_CHECK = "exam", "delayed_check"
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


def held_items(connection: Any, item_ids: Iterable[str] | None = None) -> dict[str, str]:
    """``{item id: kind}`` for the held items among ``item_ids`` (every one when None): :data:`EXAM` or
    :data:`DELAYED_CHECK`."""

    wanted = _wanted(item_ids)
    if wanted == []:
        return {}
    out: dict[str, str] = {}
    if _present(connection, "exam_pool_items"):
        sql = "SELECT practice_item_id FROM exam_pool_items WHERE released_at IS NULL"
        params: list[Any] = []
        if wanted is not None:
            sql += f" AND practice_item_id IN ({','.join('?' for _ in wanted)})"
            params = list(wanted)
        out.update({str(row[0]): EXAM for row in connection.execute(sql, params)})
    for item_id, state in delayed_check_states(connection, wanted).items():
        if state in HELD_STATES:
            out.setdefault(item_id, DELAYED_CHECK)
    return out


__all__ = ["ANSWERED", "DELAYED_CHECK", "DELAYED_SOURCE", "EXAM", "HELD_STATES", "RESERVED", "SERVED", "WITHDRAWN",
           "delayed_check_states", "held_items"]
