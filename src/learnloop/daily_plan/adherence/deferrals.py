"""Guilt-free "Not right now" exponential-backoff deferral valve (WB3 DA5).

Append-only ``item_deferrals`` (``RAW_LEDGER``, migration 277):
- Exponential backoff ``1d -> 3d -> 7d`` with **zero FSRS penalty** (never writes to
  ``practice_item_state``, ``practice_attempts``, mastery, or certification).
- On the 3rd consecutive deferral without an intervening attempt (``defer_count_in_run >= 3``),
  surfaces ``needs_triage: True`` with a calm prompt to rewrite, link to a passage/goal, or retire.
"""

from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timedelta
from typing import Any

from learnloop.clock import Clock, SystemClock, parse_utc, utc_now_iso
from learnloop.scheduling.serving_exclusions import learner_deferred_item_ids

BACKOFF_SCHEDULE_DAYS: tuple[int, ...] = (1, 3, 7)
TRIAGE_THRESHOLD = 3
TRIAGE_STATES: tuple[str, ...] = ("pending", "rewritten", "linked", "retired")
_RESOLVED_TRIAGE_STATES = frozenset({"rewritten", "linked", "retired"})


def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    return (
        connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
            (table,),
        ).fetchone()
        is not None
    )


def _now_dt(now: datetime | str | None, clock: Clock | None) -> datetime:
    if isinstance(now, datetime):
        return now
    if isinstance(now, str):
        parsed = parse_utc(now)
        if parsed is not None:
            return parsed
    return (clock or SystemClock()).now()


def _last_attempt_timestamp(connection: sqlite3.Connection, practice_item_id: str) -> str | None:
    if not _table_exists(connection, "practice_attempts"):
        return None
    row = connection.execute(
        "SELECT MAX(created_at) FROM practice_attempts "
        "WHERE practice_item_id = ? AND COALESCE(attempt_type, '') NOT IN ('skip')",
        (practice_item_id,),
    ).fetchone()
    return str(row[0]) if row and row[0] else None


def _prior_deferrals_in_run(connection: sqlite3.Connection, practice_item_id: str) -> int:
    if not _table_exists(connection, "item_deferrals"):
        return 0
    last_attempt = _last_attempt_timestamp(connection, practice_item_id)
    if last_attempt is not None:
        rows = connection.execute(
            "SELECT triage_state FROM item_deferrals "
            "WHERE practice_item_id = ? AND created_at > ? ORDER BY created_at ASC, rowid ASC",
            (practice_item_id, last_attempt),
        ).fetchall()
    else:
        rows = connection.execute(
            "SELECT triage_state FROM item_deferrals "
            "WHERE practice_item_id = ? ORDER BY created_at ASC, rowid ASC",
            (practice_item_id,),
        ).fetchall()
    count = 0
    for (triage_state,) in rows:
        if triage_state in _RESOLVED_TRIAGE_STATES:
            count = 0
        else:
            count += 1
    return count


def backoff_days_for_count(defer_count_in_run: int) -> int:
    """Return exponential backoff duration in days: 1d -> 3d -> 7d."""

    index = max(0, min(int(defer_count_in_run) - 1, len(BACKOFF_SCHEDULE_DAYS) - 1))
    return BACKOFF_SCHEDULE_DAYS[index]


def defer_item(
    connection: sqlite3.Connection,
    practice_item_id: str,
    *,
    session_id: str | None = None,
    triage_resolution: str | None = None,
    now: datetime | str | None = None,
    clock: Clock | None = None,
) -> dict[str, Any]:
    """Record a guilt-free "not right now" deferral with exponential backoff and zero FSRS mutation."""

    item_id = str(practice_item_id or "").strip()
    if not item_id:
        raise ValueError("practice_item_id must not be empty.")
    if triage_resolution is not None and triage_resolution not in TRIAGE_STATES:
        raise ValueError(f"Invalid triage_resolution {triage_resolution!r}")

    now_value = _now_dt(now, clock)
    created_at = now_value.strftime("%Y-%m-%dT%H:%M:%SZ")
    prior = _prior_deferrals_in_run(connection, item_id)
    defer_count = prior + 1
    days = backoff_days_for_count(defer_count)
    backoff_until = (now_value + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    needs_triage = defer_count >= TRIAGE_THRESHOLD and triage_resolution not in _RESOLVED_TRIAGE_STATES
    triage_state: str | None = triage_resolution if triage_resolution is not None else ("pending" if needs_triage else None)

    deferral_id = f"defer_{uuid.uuid4().hex[:16]}"
    connection.execute(
        "INSERT INTO item_deferrals "
        "(deferral_id, practice_item_id, session_id, defer_count_in_run, backoff_until, triage_state, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (deferral_id, item_id, session_id, defer_count, backoff_until, triage_state, created_at),
    )
    triage_prompt = (
        f"Deferred {defer_count}× — rewrite prompt, attach to a passage/goal, or retire?"
        if needs_triage
        else None
    )
    return {
        "deferral_id": deferral_id,
        "practice_item_id": item_id,
        "session_id": session_id,
        "defer_count_in_run": defer_count,
        "backoff_days": days,
        "backoff_until": backoff_until,
        "needs_triage": needs_triage,
        "triage_state": triage_state,
        "triage_prompt": triage_prompt,
        "fsrs_penalty": False,
        "created_at": created_at,
    }


def latest_deferral(connection: sqlite3.Connection, practice_item_id: str) -> dict[str, Any] | None:
    """Return the latest deferral row for ``practice_item_id``, if any."""

    if not _table_exists(connection, "item_deferrals"):
        return None
    row = connection.execute(
        "SELECT deferral_id, practice_item_id, session_id, defer_count_in_run, backoff_until, triage_state, created_at "
        "FROM item_deferrals WHERE practice_item_id = ? ORDER BY created_at DESC, rowid DESC LIMIT 1",
        (practice_item_id,),
    ).fetchone()
    if row is None:
        return None
    return {
        "deferral_id": str(row[0]),
        "practice_item_id": str(row[1]),
        "session_id": row[2],
        "defer_count_in_run": int(row[3]),
        "backoff_until": str(row[4]),
        "triage_state": row[5],
        "needs_triage": int(row[3]) >= TRIAGE_THRESHOLD and row[5] not in _RESOLVED_TRIAGE_STATES,
        "created_at": str(row[6]),
    }


def active_deferred_item_ids(
    connection: sqlite3.Connection,
    *,
    now: datetime | str | None = None,
    clock: Clock | None = None,
) -> set[str]:
    """Return practice item IDs currently inside their guilt-free backoff window: the set serving withholds."""

    now_iso = _now_dt(now, clock).strftime("%Y-%m-%dT%H:%M:%SZ") if now is not None else utc_now_iso(clock)
    return set(learner_deferred_item_ids(connection, now_iso=now_iso))


#: Why "Not right now" is not offered, in the learner's words. A probe and a teach-back keep their own ways out: a
#: generated probe's skip abandons it (it is single-use), a probe presentation ends with its episode, and a teach-back
#: conversation is left from its own screen; a deferral would hold the item behind the workflow's back instead.
NOT_DEFERRABLE: dict[str, str] = {
    "probe": "This short check is part of a diagnosis: skip it to leave it.",
    "teach_back": "A teach-back is left from its own screen.",
}


def deferral_refusal(connection: sqlite3.Connection, item: Any, *, generated_probe: bool) -> str | None:
    """Why ``item`` cannot be put off with "Not right now" (a key of :data:`NOT_DEFERRABLE`), or None.

    The one predicate: the server refuses the deferral with it and the practice screen offers the control by it.
    ``generated_probe``: the item is a generated probe (the follow-up workflow's own record)."""

    mode = str(getattr(item, "practice_mode", "") or "")
    if mode == "teach_back":
        return "teach_back"
    if generated_probe or mode == "diagnostic_microprobe":
        return "probe"
    if _table_exists(connection, "probe_presentations") and connection.execute(
        "SELECT 1 FROM probe_presentations WHERE practice_item_id = ? AND status IN ('selected', 'served') LIMIT 1",
        (str(item.id),),
    ).fetchone() is not None:
        return "probe"
    return None


def next_backoff_until(connection: sqlite3.Connection, practice_item_id: str, *, now: datetime | str | None = None,
                       clock: Clock | None = None) -> str:
    """When a deferral made now would end (:func:`defer_item`'s own arithmetic)."""

    now_value = _now_dt(now, clock)
    days = backoff_days_for_count(_prior_deferrals_in_run(connection, practice_item_id) + 1)
    return (now_value + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")


def checks_outlasted(connection: sqlite3.Connection, practice_item_id: str, *, backoff_until: str,
                     now_iso: str) -> list[dict[str, Any]]:
    """The open follow-up checks (a cold retry or a certification check) on the item whose window closes before a
    deferral's backoff ends: held for the backoff, they could only lapse unseen. Each is a measurement, so a deferral
    ends it with its disposition instead (the learner declined it), as a skipped randomized check is resolved skipped
    rather than moved. A window already closed is the expiry sweep's, not the deferral's."""

    if not _table_exists(connection, "followup_tasks"):
        return []
    rows = connection.execute(
        "SELECT id, kind, expires_at FROM followup_tasks WHERE selected_item_id = ? AND status IN ('pending', 'served') "
        "AND expires_at IS NOT NULL AND expires_at <= ? AND expires_at >= ? ORDER BY expires_at, id",
        (practice_item_id, backoff_until, now_iso),
    ).fetchall()
    return [{"id": str(row[0]), "kind": str(row[1]), "expires_at": str(row[2])} for row in rows]


__all__ = [
    "BACKOFF_SCHEDULE_DAYS",
    "NOT_DEFERRABLE",
    "TRIAGE_STATES",
    "TRIAGE_THRESHOLD",
    "active_deferred_item_ids",
    "backoff_days_for_count",
    "checks_outlasted",
    "defer_item",
    "deferral_refusal",
    "latest_deferral",
    "next_backoff_until",
]
