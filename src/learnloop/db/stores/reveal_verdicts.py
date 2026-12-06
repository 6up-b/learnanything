"""The reveal verdicts' store (migration 281): one append-only row per judged display and item.

The functions run inside the caller's connection or transaction; none commits. What a verdict does to "was this answer
shown" is :mod:`learnloop.serve_eligibility`'s (its reveal verdicts section); the judgment that writes one is
:mod:`learnloop.attempts.reveal_judgment`'s.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Mapping, Sequence
from typing import Any

from learnloop.serve_eligibility import VERDICT_OK as OK, verdict_stream_row as stream_row
from learnloop.ids import new_ulid

TABLE = "reveal_verdicts"
COLUMNS = (
    "id", "display_kind", "display_id", "practice_item_id", "learning_object_id", "contract_version_id", "attempt_id",
    "basis", "shown_hash", "input_hash", "displayed_at", "status", "gave_away_answer", "shows_any", "criteria_json",
    "judgment_ids_json", "model", "question_set_version", "latency_ms", "known_at",
)


def _rows(cursor: Any) -> list[dict[str, Any]]:
    names = [column[0] for column in cursor.description]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


def insert_verdict(connection: Any, record: Mapping[str, Any]) -> str:
    """Append one verdict (``record`` holds :data:`COLUMNS`, ``criteria`` and ``judgment_ids`` as lists); its id."""

    values = dict(record)
    values.setdefault("id", f"rvd_{new_ulid().lower()}")
    values["criteria_json"] = json.dumps(list(values.pop("criteria", [])), sort_keys=True, ensure_ascii=False)
    values["judgment_ids_json"] = json.dumps(list(values.pop("judgment_ids", [])))
    ok = values.get("status") == OK
    values["gave_away_answer"] = (1 if values.get("gave_away_answer") else 0) if ok else None
    values["shows_any"] = 1 if ok and (values["gave_away_answer"] or any(
        entry.get("revealed") == "true" for entry in json.loads(values["criteria_json"]))) else 0
    connection.execute(
        f"INSERT INTO {TABLE}({', '.join(COLUMNS)}) VALUES ({', '.join('?' for _ in COLUMNS)})",
        [values.get(column) for column in COLUMNS],
    )
    return str(values["id"])


def verdict_for_display(connection: Any, *, display_kind: str, display_id: str,
                        practice_item_id: str) -> dict[str, Any] | None:
    """The stored verdict on one display and item (any status), or None while it is unjudged."""

    found = _rows(connection.execute(
        f"SELECT * FROM {TABLE} WHERE display_kind = ? AND display_id = ? AND practice_item_id = ?",
        (display_kind, display_id, practice_item_id)))
    return found[0] if found else None


def stream_rows_for_target(connection: Any, *, practice_item_id: str | None,
                           learning_object_id: str | None) -> list[dict[str, Any]]:
    """The ``ok`` verdicts on the item OR anywhere in its learning object, as rows of the ledger's stream
    (``serve_eligibility.verdict_stream_row``), oldest first."""

    targets, parameters = [], []
    if practice_item_id is not None:
        targets.append("practice_item_id = ?")
        parameters.append(practice_item_id)
    if learning_object_id is not None:
        targets.append("learning_object_id = ?")
        parameters.append(learning_object_id)
    if not targets:
        return []
    try:
        cursor = connection.execute(
            f"SELECT * FROM {TABLE} WHERE status = ? AND ({' OR '.join(targets)}) ORDER BY displayed_at, id",
            [OK, *parameters])
    except sqlite3.OperationalError as exc:
        # A database older than the verdicts' table (a read-only copy opened unmigrated) holds none.
        if "no such table" in str(exc):
            return []
        raise
    return [stream_row(row) for row in _rows(cursor)]


def gave_away_by_verdict(repository: Any, *, display_id: str, practice_item_id: str,
                         known_by: str | None) -> bool | None:
    """Whether the display's ``ok`` verdict, known by ``known_by`` (None: now), says it gave the answer away; None
    when it has none by then (pending, or the Decider gave no answer)."""

    if not display_id:
        return None
    clause = " AND known_at <= ?" if known_by is not None else ""
    try:
        with repository.connection() as connection:
            row = connection.execute(
                f"SELECT gave_away_answer FROM {TABLE} WHERE display_id = ? AND practice_item_id = ? AND status = ?"
                f"{clause}", [display_id, practice_item_id, OK, *([known_by] if known_by is not None else [])],
            ).fetchone()
    except sqlite3.OperationalError as exc:
        if "no such table" in str(exc):
            return None
        raise
    return None if row is None else bool(row[0])


def verdicts_between(connection: Any, *, practice_item_id: str, since: str | None,
                     until: str) -> list[dict[str, Any]]:
    """Every verdict (any status) on displays of the item shown in ``(since, until]``, oldest first."""

    clause = " AND displayed_at > ?" if since is not None else ""
    return _rows(connection.execute(
        f"SELECT * FROM {TABLE} WHERE practice_item_id = ? AND displayed_at <= ?{clause} ORDER BY displayed_at, id",
        [practice_item_id, until, *([since] if since is not None else [])]))


def all_verdicts(connection: Any) -> list[dict[str, Any]]:
    return _rows(connection.execute(f"SELECT * FROM {TABLE} ORDER BY displayed_at, id"))


def decoded_criteria(row: Mapping[str, Any]) -> list[dict[str, Any]]:
    try:
        value = json.loads(row.get("criteria_json") or "[]")
    except ValueError:
        return []
    return [dict(entry) for entry in value if isinstance(entry, Mapping)]


def judged_displays(connection: Any, display_ids: Sequence[str]) -> set[str]:
    """Which of ``display_ids`` already hold a verdict of any status."""

    if not display_ids:
        return set()
    return {str(row[0]) for row in connection.execute(
        f"SELECT DISTINCT display_id FROM {TABLE} WHERE display_id IN ({', '.join('?' for _ in display_ids)})",
        list(display_ids))}


__all__ = [
    "COLUMNS",
    "TABLE",
    "all_verdicts",
    "decoded_criteria",
    "gave_away_by_verdict",
    "insert_verdict",
    "judged_displays",
    "stream_rows_for_target",
    "verdict_for_display",
    "verdicts_between",
]
