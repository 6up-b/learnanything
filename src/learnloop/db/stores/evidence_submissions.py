"""Persistence of the submission records (migration 285): what a submission was when its evidence became final at the
server, the help it had taken, and which record each attempt or causal report was applied from. All three tables are
append-only and the callers own the transaction; only ``learnloop.attempts.evidence_capture`` calls this store."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable, Mapping
from typing import Any

from learnloop.db import evidence_order

RECORDS = "evidence_submissions"
HELP = "evidence_submission_help"
APPLICATIONS = "evidence_submission_applications"

_RECORD_COLUMNS = (
    "id", "source", "submission_key", "keyed", "practice_item_id", "learning_object_id", "session_id", "owner_kind",
    "payload_version", "payload_json", "binding_json", "revision_hash", "help_json", "help_row_count",
    "measurement_key", "measurement_json", "capture_version", "interpretation", "algorithm_version", "exposure_cutoff",
    "verdict_watermark", "frontier_cutoff", "legacy_position_anchor", "time_anchor_attempt_id", "time_anchor_at",
    "last_attempt_id", "last_attempt_at", "finalized_at",
)


def find_revision(connection: sqlite3.Connection, *, source: str, submission_key: str,
                  revision_hash: str) -> str | None:
    """The record of exactly this revision (source, key, payload and binding), or None."""

    row = connection.execute(
        f"SELECT id FROM {RECORDS} WHERE source = ? AND submission_key = ? AND revision_hash = ?",
        (source, submission_key, revision_hash)).fetchone()
    return None if row is None else str(row[0])


def records_for_key(connection: sqlite3.Connection, *, source: str, submission_key: str) -> list[dict[str, Any]]:
    """Every record of one source's key, oldest first: id, item, interpretation and the decoded payload."""

    cursor = connection.execute(
        f"SELECT id, practice_item_id, interpretation, payload_json FROM {RECORDS} WHERE source = ? "
        "AND submission_key = ? ORDER BY finalized_at, id", (source, submission_key))
    return [{"id": str(row[0]), "practice_item_id": row[1], "interpretation": str(row[2]),
             "payload": json.loads(row[3])} for row in cursor.fetchall()]


def record_identity(connection: sqlite3.Connection, record_id: str) -> tuple[str, str | None, str] | None:
    """A record's (owner kind, item, interpretation): what its application must agree with; None when it is gone."""

    row = connection.execute(f"SELECT owner_kind, practice_item_id, interpretation FROM {RECORDS} WHERE id = ?",
                             (record_id,)).fetchone()
    return None if row is None else (str(row[0]), row[1], str(row[2]))


def verdict_watermark(connection: sqlite3.Connection) -> int:
    """The largest reveal verdict seq committed (0 before any): the verdict knowledge a record holds."""

    return int(connection.execute("SELECT COALESCE(MAX(seq), 0) FROM reveal_verdicts").fetchone()[0])


def anchors(connection: sqlite3.Connection, practice_item_id: str | None, *,
            excluding_attempt_id: str | None = None) -> dict[str, Any]:
    """The item's anchors as they stand on ``connection``: the frontier (the largest cutoff among its ``submit_order``
    applications), the largest position among its ``legacy`` applications, its latest attempt with no link or a
    ``historical`` one, and its latest attempt; each attempt by ``created_at`` then id. ``excluding_attempt_id``: an
    attempt written in the same transaction as the capture, which is not before it. Nothing to anchor to is None."""

    empty: dict[str, Any] = {"frontier_cutoff": None, "legacy_position_anchor": None, "time_anchor_attempt_id": None,
                             "time_anchor_at": None, "last_attempt_id": None, "last_attempt_at": None}
    if practice_item_id is None:
        return empty
    frontier = connection.execute(
        f"SELECT MAX(records.exposure_cutoff) FROM {APPLICATIONS} applications JOIN {RECORDS} records "
        "ON records.id = applications.submission_id WHERE applications.practice_item_id = ? "
        "AND applications.interpretation = 'submit_order'", (practice_item_id,)).fetchone()[0]
    position = connection.execute(
        f"SELECT MAX(applied_position) FROM {APPLICATIONS} WHERE practice_item_id = ? AND interpretation = 'legacy'",
        (practice_item_id,)).fetchone()[0]
    excluded = excluding_attempt_id or ""
    last = connection.execute(
        "SELECT id, created_at FROM practice_attempts WHERE practice_item_id = ? AND id != ? "
        "ORDER BY created_at DESC, id DESC LIMIT 1", (practice_item_id, excluded)).fetchone()
    unlinked = connection.execute(
        "SELECT id, created_at FROM practice_attempts attempts WHERE practice_item_id = ? AND id != ? "
        f"AND NOT EXISTS (SELECT 1 FROM {APPLICATIONS} applications WHERE applications.owner_kind = 'attempt' "
        "AND applications.owner_id = attempts.id AND applications.interpretation != 'historical') "
        "ORDER BY created_at DESC, id DESC LIMIT 1", (practice_item_id, excluded)).fetchone()
    return {
        "frontier_cutoff": None if frontier is None else int(frontier),
        "legacy_position_anchor": None if position is None else int(position),
        "time_anchor_attempt_id": None if unlinked is None else str(unlinked[0]),
        "time_anchor_at": None if unlinked is None else str(unlinked[1]),
        "last_attempt_id": None if last is None else str(last[0]),
        "last_attempt_at": None if last is None else str(last[1]),
    }


def insert_record(connection: sqlite3.Connection, record: Mapping[str, Any],
                  help_rows: Iterable[tuple[str, str, str]]) -> None:
    """One record and its help rows (``(help_kind, help_id, counted_as)``), together: the record declares how many help
    rows it has, so none can be added after this call."""

    rows = sorted(set(help_rows))
    values = {**record, "help_row_count": len(rows)}
    connection.execute(
        f"INSERT INTO {RECORDS} ({', '.join(_RECORD_COLUMNS)}) VALUES ({', '.join('?' for _ in _RECORD_COLUMNS)})",
        tuple(values[column] for column in _RECORD_COLUMNS))
    connection.executemany(
        f"INSERT INTO {HELP} (submission_id, help_kind, help_id, counted_as) VALUES (?, ?, ?, ?)",
        [(record["id"], kind, help_id, counted_as) for kind, help_id, counted_as in rows])


def insert_application(connection: sqlite3.Connection, *, owner_kind: str, owner_id: str, submission_id: str,
                       practice_item_id: str | None, interpretation: str, applied_at: str) -> None:
    """The link from an applied owner to its record; its position is the evidence order's maximum, read in this
    statement under the application's write lock."""

    connection.execute(
        f"INSERT INTO {APPLICATIONS} (owner_kind, owner_id, submission_id, practice_item_id, interpretation, "
        f"applied_position, applied_at) VALUES (?, ?, ?, ?, ?, (SELECT {evidence_order.CUTOFF}), ?)",
        (owner_kind, owner_id, submission_id, practice_item_id, interpretation, applied_at))


__all__ = ["APPLICATIONS", "HELP", "RECORDS", "anchors", "find_revision", "insert_application", "insert_record",
           "record_identity", "records_for_key", "verdict_watermark"]
