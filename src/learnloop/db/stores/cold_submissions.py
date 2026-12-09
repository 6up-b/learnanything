"""Persistence of the record of cold submissions (migration 284): the admissions a grading door writes before grading
and the one disposition of each. Both tables are append-only; the callers own the transaction."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable

from learnloop.ids import new_ulid

ADMISSIONS = "cold_submission_admissions"
DISPOSITIONS = "cold_submission_dispositions"


def insert_admission(connection: sqlite3.Connection, *, submission_id: str, payload_hash: str, practice_item_id: str,
                     measurement_key: str, door: str, decision: str, refusal_reason: str | None,
                     seen_reveal_ids: Iterable[str], reveal_watermark: int | None, admitted_at: str) -> str:
    """The admission of one submission's words for one measurement, or the existing one's id: a resend of the same
    words inserts nothing (the UNIQUE key), so its later decision attaches to the first row."""

    connection.execute(
        f"INSERT OR IGNORE INTO {ADMISSIONS} (id, submission_id, payload_hash, practice_item_id, measurement_key, door, "
        "decision, refusal_reason, seen_reveal_ids_json, reveal_watermark, admitted_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (f"csa_{new_ulid().lower()}", submission_id, payload_hash, practice_item_id, measurement_key, door, decision,
         refusal_reason, json.dumps(sorted(seen_reveal_ids)), reveal_watermark, admitted_at))
    return str(connection.execute(
        f"SELECT id FROM {ADMISSIONS} WHERE submission_id = ? AND payload_hash = ? AND measurement_key = ?",
        (submission_id, payload_hash, measurement_key)).fetchone()[0])


def insert_disposition(connection: sqlite3.Connection, *, admission_id: str, disposition: str, attempt_id: str | None,
                       refusal_reason: str | None, late_reveal_ids: Iterable[str], late_decisive: bool,
                       decided_at: str) -> bool:
    """The admission's disposition; False when it has one already (the first stands)."""

    cursor = connection.execute(
        f"INSERT OR IGNORE INTO {DISPOSITIONS} (id, admission_id, disposition, attempt_id, refusal_reason, "
        "late_reveal_ids_json, late_decisive, decided_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (f"csd_{new_ulid().lower()}", admission_id, disposition, attempt_id, refusal_reason,
         json.dumps(list(late_reveal_ids)), 1 if late_decisive else 0, decided_at))
    return cursor.rowcount == 1


__all__ = ["ADMISSIONS", "DISPOSITIONS", "insert_admission", "insert_disposition"]
