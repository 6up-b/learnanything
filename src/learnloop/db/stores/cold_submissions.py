"""Persistence of the record of cold submissions (migration 284): the admissions a live grading door writes before
grading and the one disposition of each. Both tables are append-only; the callers own the transaction."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable
from typing import Any

from learnloop.ids import new_ulid

ADMISSIONS = "cold_submission_admissions"
DISPOSITIONS = "cold_submission_dispositions"
_JSON = ("refusal_reveal_ids_json", "seen_reveal_ids_json", "seen_check_ids_json")


def insert_admission(connection: sqlite3.Connection, *, submission_id: str, payload_hash: str, practice_item_id: str,
                     measurement_key: str, door: str, decision: str, refusal_reason: str | None,
                     refusal_reveal_ids: Iterable[str], seen_reveal_ids: Iterable[str], seen_check_ids: Iterable[str],
                     door_primed: bool, door_auto_primed: bool, door_exposed: bool, reveal_watermark: int | None,
                     admitted_at: str, evidence_submission_id: str | None = None) -> tuple[dict[str, Any], bool]:
    """The admission of one submission's words for one measurement, and whether this call wrote it. A resend of the
    same words inserts nothing (the UNIQUE key) and gets the stored row back: what the first admission saw, which its
    later decisions are compared with. ``evidence_submission_id`` (the record this call's door captured) is stored
    only by the call that creates the row: a resend's existing admission never stands for the record the resend
    captured, whose declarations may differ from the words it shares."""

    cursor = connection.execute(
        f"INSERT OR IGNORE INTO {ADMISSIONS} (id, submission_id, payload_hash, practice_item_id, measurement_key, door, "
        "decision, refusal_reason, refusal_reveal_ids_json, seen_reveal_ids_json, seen_check_ids_json, door_primed, "
        "door_auto_primed, door_exposed, reveal_watermark, admitted_at, evidence_submission_id) VALUES (?, ?, ?, ?, ?, "
        "?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (f"csa_{new_ulid().lower()}", submission_id, payload_hash, practice_item_id, measurement_key, door, decision,
         refusal_reason, json.dumps(sorted(refusal_reveal_ids)), json.dumps(sorted(seen_reveal_ids)),
         json.dumps(sorted(seen_check_ids)), int(door_primed), int(door_auto_primed), int(door_exposed),
         reveal_watermark, admitted_at, evidence_submission_id))
    created = cursor.rowcount == 1
    found = connection.execute(
        f"SELECT * FROM {ADMISSIONS} WHERE submission_id = ? AND payload_hash = ? AND measurement_key = ?",
        (submission_id, payload_hash, measurement_key))
    names = [description[0] for description in found.description]
    row = dict(zip(names, found.fetchone(), strict=True))
    # The record named is not part of what a later decision is compared with: the row stays as it was before records.
    row.pop("evidence_submission_id", None)
    for column in _JSON:
        row[column[:-len("_json")]] = json.loads(row.pop(column) or "[]")
    return row, created


def has_disposition(connection: sqlite3.Connection, admission_id: str) -> bool:
    return connection.execute(f"SELECT 1 FROM {DISPOSITIONS} WHERE admission_id = ?", (admission_id,)).fetchone() \
        is not None


def insert_disposition(connection: sqlite3.Connection, *, admission_id: str, disposition: str, attempt_id: str | None,
                       refusal_reason: str | None, late_reveal_ids: Iterable[str], late_check_ids: Iterable[str],
                       late_decisive: bool, decided_at: str) -> bool:
    """The admission's disposition; False when it has one already (the first stands)."""

    cursor = connection.execute(
        f"INSERT OR IGNORE INTO {DISPOSITIONS} (id, admission_id, disposition, attempt_id, refusal_reason, "
        "late_reveal_ids_json, late_check_ids_json, late_decisive, decided_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (f"csd_{new_ulid().lower()}", admission_id, disposition, attempt_id, refusal_reason,
         json.dumps(list(late_reveal_ids)), json.dumps(list(late_check_ids)), 1 if late_decisive else 0, decided_at))
    return cursor.rowcount == 1


__all__ = ["ADMISSIONS", "DISPOSITIONS", "has_disposition", "insert_admission", "insert_disposition"]
