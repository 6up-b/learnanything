"""A lesson's generated delayed check, sealed from its writing until its serve (teacher TE6; migration 279).

The question, its key, rubric and hints exist only here until the check is served: they are not a practice item, so
no reader that lists, searches, embeds, exports, inspects or prompts with items can come across them. The content
column (``sealed_json``) has exactly three readers, each a call site that
``tests/test_lesson_delayed_sealed_census.py`` names: the author job that writes it (:func:`insert`), the screen that
vets it and the serve step that makes it an ordinary item (:func:`sealed_content`). Everything else gets
:func:`index` (ids, the LO, the surface family, hashes) or :func:`reserved_digests` (hashes of the checks still
waiting), never a word of the question.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable, Mapping
from typing import Any

TABLE = "lesson_delayed_sealed"
#: The columns any reader may see: no text of the question.
INDEX_COLUMNS: tuple[str, ...] = (
    "item_id", "lesson_id", "node_id", "purpose", "learning_object_id", "surface_family", "item_revision",
    "digests_json", "algorithm_version", "created_at",
)
_INSERT_COLUMNS: tuple[str, ...] = (*INDEX_COLUMNS[:7], "digests_json", "sealed_json", "algorithm_version", "created_at")


def present(connection: sqlite3.Connection) -> bool:
    return connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (TABLE,)
                              ).fetchone() is not None


def any_sealed(connection: sqlite3.Connection) -> bool:
    """Whether any question was ever sealed (a serving build's cheap first question)."""

    return present(connection) and connection.execute(f"SELECT 1 FROM {TABLE} LIMIT 1").fetchone() is not None


def insert(connection: sqlite3.Connection, row: Mapping[str, Any]) -> None:
    """Seal one question: ``row`` carries the index columns, ``digests`` and ``sealed`` (the practice item's payload
    and its family link). Raises ``sqlite3.IntegrityError`` when the id or the check already has one."""

    values = {**row, "digests_json": json.dumps(row["digests"], sort_keys=True),
              "sealed_json": json.dumps(row["sealed"], sort_keys=True)}
    connection.execute(
        f"INSERT INTO {TABLE} ({', '.join(_INSERT_COLUMNS)}) VALUES ({', '.join('?' for _ in _INSERT_COLUMNS)})",
        [values.get(column) for column in _INSERT_COLUMNS])


def _index_row(cursor: sqlite3.Cursor, raw: Any) -> dict[str, Any]:
    row = dict(zip([column[0] for column in cursor.description], raw, strict=True))
    row["digests"] = json.loads(row.pop("digests_json") or "{}")
    return row


def index(connection: sqlite3.Connection, *, learning_object_id: str | None = None,
          item_ids: Iterable[str] | None = None) -> list[dict[str, Any]]:
    """The sealed questions' ids, LO, surface family and hashes (never their text), oldest first; [] before 279."""

    if not present(connection):
        return []
    clauses: list[str] = []
    values: list[Any] = []
    if learning_object_id is not None:
        clauses.append("learning_object_id = ?")
        values.append(learning_object_id)
    if item_ids is not None:
        wanted = sorted({str(item_id) for item_id in item_ids if item_id})
        if not wanted:
            return []
        clauses.append(f"item_id IN ({','.join('?' for _ in wanted)})")
        values.extend(wanted)
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    cursor = connection.execute(f"SELECT {', '.join(INDEX_COLUMNS)} FROM {TABLE}{where} ORDER BY created_at, item_id",
                                values)
    return [_index_row(cursor, raw) for raw in cursor.fetchall()]


def reserved_digests(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    """The hashes of every sealed question still waiting for its serve: not served (an ordinary item now, withheld as
    one), and not missing or exposed (never asked, so an echo of it shows nothing)."""

    if not present(connection):
        return []
    cursor = connection.execute(
        f"SELECT digests_json FROM {TABLE} WHERE item_id NOT IN ("
        "SELECT item_id FROM lesson_delayed_checks WHERE item_id IS NOT NULL "
        "AND event IN ('served', 'missing', 'exposed')) ORDER BY created_at, item_id")
    return [json.loads(raw[0] or "{}") for raw in cursor.fetchall()]


def sealed_content(connection: sqlite3.Connection, item_id: str) -> dict[str, Any] | None:
    """The sealed question itself (``payload``: the practice item it becomes; ``family``: its family link), or None.
    Only the screen and the serve step call this (the census test fails on any other caller)."""

    if not present(connection):
        return None
    row = connection.execute(f"SELECT sealed_json FROM {TABLE} WHERE item_id = ?", (str(item_id),)).fetchone()
    return json.loads(row[0]) if row is not None else None


__all__ = ["INDEX_COLUMNS", "TABLE", "any_sealed", "index", "insert", "present", "reserved_digests", "sealed_content"]
