"""The reveal verdicts' store (migration 281): the verdicts, the judgment inputs recorded at display time, and what
each decision knew of the verdicts (its watermark).

The functions run inside the caller's connection or transaction; none commits. What a verdict does to "was this answer
shown" is :mod:`learnloop.serve_eligibility`'s (its reveal verdicts section); the judgment that writes one is
:mod:`learnloop.attempts.reveal_judgment`'s.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from learnloop.algorithm_versions import REVEAL_VERDICT_VERSIONS
from learnloop.db import evidence_order
from learnloop.ids import new_ulid
from learnloop.serve_eligibility import LIVE, NO_VERDICTS, Knowledge, through
from learnloop.serve_eligibility import VERDICT_OK as OK
from learnloop.serve_eligibility import verdict_stream_row as stream_row

TABLE = "reveal_verdicts"
INPUTS = "reveal_judgment_inputs"
WATERMARKS = "reveal_watermarks"
COLUMNS = (
    "id", "display_kind", "display_id", "practice_item_id", "learning_object_id", "contract_version_id", "attempt_id",
    "basis", "shown_hash", "input_hash", "displayed_at", "status", "gave_away_answer", "shows_any", "key_stated",
    "criteria_json", "judgment_ids_json", "model", "question_set_version", "latency_ms", "known_at",
)


def _rows(cursor: Any) -> list[dict[str, Any]]:
    names = [column[0] for column in cursor.description]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


def _absent(exc: sqlite3.OperationalError) -> bool:
    """A database older than migration 281 (a read-only copy opened unmigrated) holds none of these tables."""

    return "no such table" in str(exc)


# -- what a read may know ---------------------------------------------------------------------------------------------


def reads_verdicts(tags: Iterable[str | None]) -> bool:
    """Whether work under these algorithm tags reads reveal verdicts (any at or above the reveal adjudication's tag)."""

    return any(tag in REVEAL_VERDICT_VERSIONS for tag in tags)


def knowledge_for(version: str | None) -> Knowledge:
    """A live read's knowledge for a vault at ``version``: every verdict at or above the tag, none below it."""

    return LIVE if reads_verdicts([version]) else NO_VERDICTS


def vault_knowledge(sqlite_path: Path | str) -> Knowledge:
    """A live read's knowledge for the vault whose database is ``sqlite_path``, by the tag the work in this context
    runs under (the writer fence's binding: the request's vault, the repository's, else the config this process
    loaded); none when no vault was loaded for it."""

    from learnloop.db import writer_fence

    return LIVE if reads_verdicts(writer_fence.binding(sqlite_path)) else NO_VERDICTS


def connection_knowledge(connection: Any) -> Knowledge:
    """:func:`vault_knowledge` for the database a connection is open on (none for a connection without one)."""

    try:
        rows = connection.execute("PRAGMA database_list").fetchall()
    except Exception:  # noqa: BLE001 - a stand-in connection has no file: no verdicts
        return NO_VERDICTS
    path = next((str(row[2]) for row in rows if isinstance(row, (tuple, sqlite3.Row)) and len(row) > 2
                 and row[1] == "main" and row[2]), None)
    return vault_knowledge(path) if path else NO_VERDICTS


def attempt_knowledge(connection: Any, attempt_id: str | None, *, reads: bool) -> Knowledge:
    """A read as of an attempt: the verdicts it recorded knowing (``reveal_watermarks``; none recorded, none known);
    none below the tag (``reads`` false), where the table is not read."""

    if not reads:
        return NO_VERDICTS
    return through(watermark_of(connection, "attempt", attempt_id) if attempt_id else None)


# -- the verdicts -----------------------------------------------------------------------------------------------------


def insert_verdict(connection: Any, record: Mapping[str, Any]) -> str:
    """Append one verdict (``record`` holds :data:`COLUMNS`, ``criteria`` and ``judgment_ids`` as lists); its id. Its
    ``seq`` is one more than the largest, assigned in this statement under the inserting transaction's write lock, so
    the verdicts' order is the order their transactions committed in."""

    values = dict(record)
    values.setdefault("id", f"rvd_{new_ulid().lower()}")
    values["criteria_json"] = json.dumps(list(values.pop("criteria", [])), sort_keys=True, ensure_ascii=False)
    values["judgment_ids_json"] = json.dumps(list(values.pop("judgment_ids", [])))
    ok = values.get("status") == OK
    values["gave_away_answer"] = (1 if values.get("gave_away_answer") else 0) if ok else None
    values["shows_any"] = 1 if ok and (values["gave_away_answer"] or any(
        entry.get("revealed") == "true" for entry in json.loads(values["criteria_json"]))) else 0
    values["key_stated"] = 1 if values.get("key_stated") else 0
    connection.execute(
        f"INSERT INTO {TABLE}(seq, {', '.join(COLUMNS)}) VALUES ((SELECT COALESCE(MAX(seq), 0) + 1 FROM {TABLE}), "
        f"{', '.join('?' for _ in COLUMNS)})",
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


def current_watermark(connection: Any) -> int:
    """The largest verdict sequence stored now (0 for none): what a decision taken now knows."""

    try:
        row = connection.execute(f"SELECT COALESCE(MAX(seq), 0) FROM {TABLE}").fetchone()
    except sqlite3.OperationalError as exc:
        if _absent(exc):
            return 0
        raise
    return int(row[0] or 0)


def stream_rows_for_target(connection: Any, *, practice_item_id: str | None, learning_object_id: str | None,
                           watermark: int | None = None) -> list[dict[str, Any]]:
    """The ``ok`` verdicts on the item OR anywhere in its learning object, at or below ``watermark`` (None: every one),
    as rows of the ledger's stream (``serve_eligibility.verdict_stream_row``), oldest first."""

    targets, parameters = [], []
    if practice_item_id is not None:
        targets.append("practice_item_id = ?")
        parameters.append(practice_item_id)
    if learning_object_id is not None:
        targets.append("learning_object_id = ?")
        parameters.append(learning_object_id)
    if not targets:
        return []
    known = " AND seq <= ?" if watermark is not None else ""
    try:
        cursor = connection.execute(
            f"SELECT * FROM {TABLE} WHERE status = ? AND ({' OR '.join(targets)}){known} ORDER BY displayed_at, seq",
            [OK, *parameters, *([watermark] if watermark is not None else [])])
    except sqlite3.OperationalError as exc:
        if _absent(exc):
            return []
        raise
    return [stream_row(row) for row in _rows(cursor)]


def gave_away_by_verdict(repository: Any, *, display_id: str, practice_item_id: str,
                         knowledge: Knowledge) -> bool | None:
    """Whether the display's ``ok`` verdict that ``knowledge`` admits says it gave the answer away; None when it has
    none the read may know (pending, the Decider gave no answer, below the tag) or its shown text stated the key
    exactly (the count decides that display, whatever the verdict says)."""

    if not display_id or not knowledge.reads:
        return None
    known = " AND seq <= ?" if knowledge.watermark is not None else ""
    with repository.connection() as connection:
        row = connection.execute(
            f"SELECT gave_away_answer FROM {TABLE} WHERE display_id = ? AND practice_item_id = ? AND status = ? "
            f"AND key_stated = 0{known}",
            [display_id, practice_item_id, OK, *([knowledge.watermark] if knowledge.watermark is not None else [])],
        ).fetchone()
    return None if row is None else bool(row[0])


def verdicts_between(connection: Any, *, practice_item_id: str, since: str | None,
                     until: str) -> list[dict[str, Any]]:
    """Every verdict (any status) on displays of the item shown in ``(since, until]``, in sequence order."""

    clause = " AND displayed_at > ?" if since is not None else ""
    return _rows(connection.execute(
        f"SELECT * FROM {TABLE} WHERE practice_item_id = ? AND displayed_at <= ?{clause} ORDER BY seq",
        [practice_item_id, until, *([since] if since is not None else [])]))


def all_verdicts(connection: Any) -> list[dict[str, Any]]:
    return _rows(connection.execute(f"SELECT * FROM {TABLE} ORDER BY seq"))


def decoded_criteria(row: Mapping[str, Any]) -> list[dict[str, Any]]:
    try:
        value = json.loads(row.get("criteria_json") or "[]")
    except ValueError:
        return []
    return [dict(entry) for entry in value if isinstance(entry, Mapping)]


# -- what a decision knew ---------------------------------------------------------------------------------------------


def record_watermark(connection: Any, *, owner_kind: str, owner_id: str, watermark: int,
                     verdict_ids: Sequence[str], primed_by: str | None, recorded_at: str) -> None:
    """Record, in the decision's own transaction, the largest verdict sequence it saw and the verdicts it applied."""

    connection.execute(
        f"INSERT INTO {WATERMARKS}(owner_kind, owner_id, watermark, verdict_ids_json, primed_by, recorded_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (owner_kind, owner_id, int(watermark), json.dumps(list(verdict_ids)), primed_by, recorded_at))


def watermark_of(connection: Any, owner_kind: str, owner_id: str) -> int | None:
    """The watermark a decision recorded, or None (it recorded none: before the tag)."""

    try:
        row = connection.execute(
            f"SELECT watermark FROM {WATERMARKS} WHERE owner_kind = ? AND owner_id = ?", (owner_kind, owner_id),
        ).fetchone()
    except sqlite3.OperationalError as exc:
        if _absent(exc):
            return None
        raise
    return None if row is None else int(row[0])


def watermarks(connection: Any, owner_kind: str = "attempt") -> dict[str, int]:
    """Every recorded watermark of ``owner_kind``, by owner (empty before migration 281)."""

    try:
        rows = connection.execute(
            f"SELECT owner_id, watermark FROM {WATERMARKS} WHERE owner_kind = ?", (owner_kind,)).fetchall()
    except sqlite3.OperationalError as exc:
        if _absent(exc):
            return {}
        raise
    return {str(row[0]): int(row[1]) for row in rows}


# -- the judgment's input, as recorded at display time ----------------------------------------------------------------


def input_digest(payload: Mapping[str, Any]) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def record_input(connection: Any, *, display_kind: str, display_id: str, practice_item_id: str,
                 contract_version_id: str | None, payload: Mapping[str, Any], recorded_at: str) -> str:
    """Record a display's judgment input once (a second record of the same display is refused by its guard)."""

    record_id = f"rji_{new_ulid().lower()}"
    connection.execute(
        f"INSERT INTO {INPUTS}(id, display_kind, display_id, practice_item_id, contract_version_id, input_json, "
        f"input_hash, recorded_at, evidence_seq) VALUES (?, ?, ?, ?, ?, ?, ?, ?, {evidence_order.NEXT})",
        (record_id, display_kind, display_id, practice_item_id, contract_version_id,
         json.dumps(dict(payload), sort_keys=True, ensure_ascii=False), input_digest(payload), recorded_at))
    return record_id


def input_for(connection: Any, *, display_kind: str, display_id: str, practice_item_id: str) -> dict[str, Any] | None:
    """A display's recorded judgment input (``input`` decoded, ``contract_version_id``, ``input_hash``), or None."""

    found = _rows(connection.execute(
        f"SELECT * FROM {INPUTS} WHERE display_kind = ? AND display_id = ? AND practice_item_id = ?",
        (display_kind, display_id, practice_item_id)))
    if not found:
        return None
    row = evidence_order.hide(found[0])
    row["input"] = json.loads(row.pop("input_json"))
    return row


__all__ = [
    "COLUMNS",
    "INPUTS",
    "TABLE",
    "WATERMARKS",
    "all_verdicts",
    "attempt_knowledge",
    "connection_knowledge",
    "current_watermark",
    "decoded_criteria",
    "gave_away_by_verdict",
    "input_digest",
    "input_for",
    "insert_verdict",
    "knowledge_for",
    "reads_verdicts",
    "record_input",
    "record_watermark",
    "stream_rows_for_target",
    "vault_knowledge",
    "verdict_for_display",
    "verdicts_between",
    "watermark_of",
    "watermarks",
]
