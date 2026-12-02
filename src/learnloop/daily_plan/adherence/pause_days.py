"""Explicit Pause / Rest Days and humane streak computation (WB3 DA4).

Pause events are append-only on ``adherence_pause_days`` (``RAW_LEDGER``, migration 277).
Paused days preserve ``session_day_streak`` continuity honestly without inflating active
practice counts, render as soft dashed dots in the 14-day rolling rhythm strip, and
prevent false Fresh-Start triggers during intentional rest/travel/crunch.
"""

from __future__ import annotations

import sqlite3
import uuid
from datetime import date, datetime, timedelta
from typing import Any

from learnloop.clock import Clock, utc_now_iso

PAUSE_ACTIONS: tuple[str, ...] = ("pause", "cancel")
PAUSE_REASONS: tuple[str, ...] = ("rest", "travel", "crunch", "other")
DEFAULT_FRESH_START_GAP_DAYS = 2
RHYTHM_DAYS = 14


def _coerce_day(value: date | datetime | str) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raw = str(value).strip()[:10]
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError(f"Expected ISO YYYY-MM-DD date, got {value!r}") from exc


def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table,),
    ).fetchone()
    return row is not None


def set_pause_day(
    connection: sqlite3.Connection,
    day: date | datetime | str,
    *,
    action: str = "pause",
    reason: str = "rest",
    note: str | None = None,
    clock: Clock | None = None,
) -> dict[str, Any]:
    """Append a ``pause`` or ``cancel`` event for ``day`` onto ``adherence_pause_days``."""

    day_str = _coerce_day(day).isoformat()
    if action not in PAUSE_ACTIONS:
        raise ValueError(f"Invalid pause action {action!r}; expected one of {PAUSE_ACTIONS}")
    if reason not in PAUSE_REASONS:
        raise ValueError(f"Invalid pause reason {reason!r}; expected one of {PAUSE_REASONS}")
    clean_note = note.strip()[:280] if isinstance(note, str) and note.strip() else None
    event_id = f"pause_{uuid.uuid4().hex[:16]}"
    created_at = utc_now_iso(clock)
    connection.execute(
        "INSERT INTO adherence_pause_days (event_id, day, action, reason, note, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (event_id, day_str, action, reason, clean_note, created_at),
    )
    return {
        "event_id": event_id,
        "day": day_str,
        "action": action,
        "reason": reason,
        "note": clean_note,
        "created_at": created_at,
        "paused": action == "pause",
    }


def active_pause_days(
    connection: sqlite3.Connection,
    *,
    start_day: date | datetime | str | None = None,
    end_day: date | datetime | str | None = None,
) -> dict[str, dict[str, Any]]:
    """Replay append-only pause events and return currently paused days keyed by ``YYYY-MM-DD``."""

    if not _table_exists(connection, "adherence_pause_days"):
        return {}
    clauses: list[str] = []
    params: list[Any] = []
    if start_day is not None:
        clauses.append("day >= ?")
        params.append(_coerce_day(start_day).isoformat())
    if end_day is not None:
        clauses.append("day <= ?")
        params.append(_coerce_day(end_day).isoformat())
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = connection.execute(
        f"SELECT event_id, day, action, reason, note, created_at "
        f"FROM adherence_pause_days {where} ORDER BY created_at ASC, rowid ASC",
        tuple(params),
    ).fetchall()
    active: dict[str, dict[str, Any]] = {}
    for event_id, day_str, action, reason, note, created_at in rows:
        if action == "pause":
            active[str(day_str)] = {
                "event_id": str(event_id),
                "day": str(day_str),
                "reason": str(reason),
                "note": note,
                "created_at": str(created_at),
            }
        elif action == "cancel":
            active.pop(str(day_str), None)
    return active


def active_activity_days(connection: sqlite3.Connection) -> set[str]:
    """Return distinct ``YYYY-MM-DD`` days with real learner activity (attempts, sessions, or pad writes)."""

    days: set[str] = set()
    if _table_exists(connection, "practice_attempts"):
        for (day_str,) in connection.execute(
            "SELECT DISTINCT substr(created_at, 1, 10) FROM practice_attempts "
            "WHERE created_at IS NOT NULL AND COALESCE(attempt_type, '') NOT IN ('skip', 'exam_evidence')"
        ).fetchall():
            if day_str and len(str(day_str)) == 10:
                days.add(str(day_str))
    if _table_exists(connection, "sessions"):
        for (day_str,) in connection.execute(
            "SELECT DISTINCT substr(started_at, 1, 10) FROM sessions WHERE started_at IS NOT NULL"
        ).fetchall():
            if day_str and len(str(day_str)) == 10:
                days.add(str(day_str))
    if _table_exists(connection, "pad_block_versions"):
        for (day_str,) in connection.execute(
            "SELECT DISTINCT substr(created_at, 1, 10) FROM pad_block_versions "
            "WHERE tombstone = 0 AND created_at IS NOT NULL "
            "AND provenance IN ('learner', 'spoken_transcription', 'learner_correction')"
        ).fetchall():
            if day_str and len(str(day_str)) == 10:
                days.add(str(day_str))
    return days


def compute_humane_streak(
    connection: sqlite3.Connection,
    today: date | datetime | str,
    *,
    fresh_start_gap_days: int = DEFAULT_FRESH_START_GAP_DAYS,
) -> dict[str, Any]:
    """Compute the humane daily streak, 14-day rolling rhythm, and Fresh-Start flag.

    Paused days bridge consecutive active days honestly without breaking the streak or
    counting as practiced days. After ``> fresh_start_gap_days`` unpaused days since the
    last active day, ``fresh_start_needed`` becomes ``True`` for calm re-entry framing.
    """

    today_date = _coerce_day(today)
    today_iso = today_date.isoformat()
    active_days = {d for d in active_activity_days(connection) if d <= today_iso}
    paused_map = active_pause_days(connection, end_day=today_iso)

    today_active = today_iso in active_days
    today_paused = today_iso in paused_map

    # Walk backward to compute streak_days and paused_days_in_streak.
    # If today has no activity and isn't paused yet, the streak is still alive from yesterday.
    cursor = today_date if (today_active or today_paused) else (today_date - timedelta(days=1))
    streak_days = 0
    paused_in_streak = 0
    pending_paused = 0
    earliest_bound = today_date - timedelta(days=3650)

    while cursor >= earliest_bound:
        iso = cursor.isoformat()
        if iso in active_days:
            streak_days += 1
            paused_in_streak += pending_paused
            pending_paused = 0
            cursor -= timedelta(days=1)
        elif iso in paused_map:
            pending_paused += 1
            cursor -= timedelta(days=1)
        else:
            break

    last_active_day = max(active_days) if active_days else None
    if last_active_day is None or today_active:
        unpaused_gap_days = 0
    else:
        last_date = date.fromisoformat(last_active_day)
        gap = 0
        probe = last_date + timedelta(days=1)
        while probe <= today_date:
            if probe.isoformat() not in paused_map:
                gap += 1
            probe += timedelta(days=1)
        unpaused_gap_days = gap

    fresh_start_needed = bool(
        last_active_day is not None
        and not today_active
        and unpaused_gap_days > int(fresh_start_gap_days)
    )

    rhythm_14d: list[dict[str, Any]] = []
    for offset in range(RHYTHM_DAYS - 1, -1, -1):
        d = today_date - timedelta(days=offset)
        iso = d.isoformat()
        if iso in active_days:
            status = "active"
            reason = None
        elif iso in paused_map:
            status = "paused"
            reason = paused_map[iso]["reason"]
        elif d == today_date:
            status = "today_open"
            reason = None
        else:
            status = "missed"
            reason = None
        rhythm_14d.append({"day": iso, "status": status, "reason": reason})

    if streak_days > 0 and paused_in_streak > 0:
        rest_word = "rest day" if paused_in_streak == 1 else "rest days"
        label = f"{streak_days}-day streak · {paused_in_streak} {rest_word} paused"
    elif streak_days > 0:
        label = f"{streak_days}-day streak"
    elif today_paused:
        label = "Rest day paused"
    else:
        label = "Ready for today"

    return {
        "today": today_iso,
        "streak_days": streak_days,
        "paused_days_in_streak": paused_in_streak,
        "today_active": today_active,
        "today_paused": today_paused,
        "last_active_day": last_active_day,
        "unpaused_gap_days": unpaused_gap_days,
        "fresh_start_needed": fresh_start_needed,
        "label": label,
        "rhythm_14d": rhythm_14d,
        "14_day_rhythm": rhythm_14d,
    }


__all__ = [
    "DEFAULT_FRESH_START_GAP_DAYS",
    "PAUSE_ACTIONS",
    "PAUSE_REASONS",
    "RHYTHM_DAYS",
    "active_activity_days",
    "active_pause_days",
    "compute_humane_streak",
    "set_pause_day",
]
