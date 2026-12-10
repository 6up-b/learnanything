"""Persistence of the submission records (migration 285): what a submission was when its evidence became final at the
server, and the help it had taken. Append-only; the callers own the transaction; only
``learnloop.attempts.evidence_capture`` calls this store. Each read here is a bounded, indexed lookup: a capture holds
the writer lock while it reads."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable, Mapping
from typing import Any

RECORDS = "evidence_submissions"
HELP = "evidence_submission_help"
APPLICATIONS = "evidence_submission_applications"

_RECORD_COLUMNS = (
    "id", "source", "submission_key", "keyed", "practice_item_id", "learning_object_id", "session_id", "owner_kind",
    "payload_version", "payload_json", "binding_json", "revision_hash", "help_json", "help_row_count",
    "measurement_key", "measurement_json", "capture_version", "interpretation", "algorithm_version", "exposure_cutoff",
    "verdict_watermark", "frontier_cutoff", "legacy_position_anchor", "time_anchor_attempt_id", "time_anchor_at",
    "last_attempt_id", "last_attempt_at", "anchors_json", "finalized_at",
)


def find_revision(connection: sqlite3.Connection, *, source: str, submission_key: str,
                  revision_hash: str) -> str | None:
    """The record of exactly this revision (source, key, payload and binding), or None."""

    row = connection.execute(
        f"SELECT id FROM {RECORDS} WHERE source = ? AND submission_key = ? AND revision_hash = ?",
        (source, submission_key, revision_hash)).fetchone()
    return None if row is None else str(row[0])


def records_for_key(connection: sqlite3.Connection, *, source: str, submission_key: str,
                    newest_first: bool = False) -> list[dict[str, Any]]:
    """Every record of one source's key (oldest first, or newest first): id, item, interpretation and the decoded
    payload and binding."""

    direction = "DESC" if newest_first else "ASC"
    cursor = connection.execute(
        f"SELECT id, practice_item_id, interpretation, payload_json, binding_json FROM {RECORDS} WHERE source = ? "
        f"AND submission_key = ? ORDER BY finalized_at {direction}, id {direction}", (source, submission_key))
    return [{"id": str(row[0]), "practice_item_id": row[1], "interpretation": str(row[2]),
             "payload": json.loads(row[3]), "binding": json.loads(row[4])} for row in cursor.fetchall()]


def verdict_watermark(connection: sqlite3.Connection) -> int:
    """The largest reveal verdict seq committed (0 before any): the verdict knowledge a record holds."""

    return int(connection.execute("SELECT COALESCE(MAX(seq), 0) FROM reveal_verdicts").fetchone()[0])


#: The item's latest attempt by ``created_at`` then id: one descending walk of
#: ``idx_practice_attempts_item_created`` that stops at its first row.
LAST_ATTEMPT = ("SELECT id, created_at FROM practice_attempts WHERE practice_item_id = ? "
                "ORDER BY created_at DESC, id DESC LIMIT 1")
#: The largest position among the item's ``legacy`` applications: an endpoint of
#: ``idx_evidence_submission_applications_item``.
LEGACY_POSITION = (f"SELECT MAX(applied_position) FROM {APPLICATIONS} WHERE practice_item_id = ? "
                   "AND interpretation = 'legacy'")


def anchors(connection: sqlite3.Connection, practice_item_id: str | None) -> dict[str, Any]:
    """The anchors a capture reads, each one indexed lookup: the largest ``legacy`` application position and the item's
    latest attempt. The frontier and the time anchor are left NULL (``anchors_json`` says they were not evaluated):
    each would walk the item's linked history, unbounded, under the writer lock."""

    out: dict[str, Any] = {"frontier_cutoff": None, "legacy_position_anchor": None, "time_anchor_attempt_id": None,
                           "time_anchor_at": None, "last_attempt_id": None, "last_attempt_at": None}
    if practice_item_id is None:
        return out
    position = connection.execute(LEGACY_POSITION, (practice_item_id,)).fetchone()[0]
    last = connection.execute(LAST_ATTEMPT, (practice_item_id,)).fetchone()
    out["legacy_position_anchor"] = None if position is None else int(position)
    if last is not None:
        out["last_attempt_id"], out["last_attempt_at"] = str(last[0]), str(last[1])
    return out


def insert_record(connection: sqlite3.Connection, record: Mapping[str, Any],
                  help_rows: Iterable[tuple[str, str, str]]) -> None:
    """One record and its help rows (``(help_kind, help_id, counted_as)``), together: the record declares how many help
    rows it has, and each row takes an ordinal below that count, so none can be added after this call."""

    rows = sorted(set(help_rows))
    values = {**record, "help_row_count": len(rows)}
    connection.execute(
        f"INSERT INTO {RECORDS} ({', '.join(_RECORD_COLUMNS)}) VALUES ({', '.join('?' for _ in _RECORD_COLUMNS)})",
        tuple(values[column] for column in _RECORD_COLUMNS))
    connection.executemany(
        f"INSERT INTO {HELP} (submission_id, ordinal, help_kind, help_id, counted_as) VALUES (?, ?, ?, ?, ?)",
        [(record["id"], ordinal, kind, help_id, counted_as)
         for ordinal, (kind, help_id, counted_as) in enumerate(rows)])


__all__ = ["APPLICATIONS", "HELP", "LAST_ATTEMPT", "LEGACY_POSITION", "RECORDS", "anchors", "find_revision",
           "insert_record", "records_for_key", "verdict_watermark"]
