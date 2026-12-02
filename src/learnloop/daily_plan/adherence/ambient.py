"""Anti-habituation single-thread ambient peripheral status (WB3 DA3).

Supports Desktop Wayland (Waybar/Polybar) and Tauri tray indicators. Rotates calmly
between yesterday's Zeigarnik cliffhanger, the active Desk thread, or a 60s Ignition
prompt. **Invariant:** NEVER returns or formats a numeric ``"N items due"`` debt counter.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime
from typing import Any

from learnloop.daily_plan.adherence.cliffhangers import latest_cliffhanger
from learnloop.clock import Clock, SystemClock


def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    return (
        connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
            (table,),
        ).fetchone()
        is not None
    )


def _active_desk_thread(connection: sqlite3.Connection) -> dict[str, Any] | None:
    if not _table_exists(connection, "desks"):
        return None
    row = connection.execute(
        "SELECT desk_id, title, goal_id FROM desks WHERE archived_at IS NULL ORDER BY updated_at DESC LIMIT 1"
    ).fetchone()
    if row is None:
        return None
    return {
        "kind": "desk_thread",
        "text": f"Continue: {row[1]}",
        "action_label": "Open Desk",
        "deep_link": f"learnloop://desk/{row[0]}",
        "desk_id": str(row[0]),
        "goal_id": row[2],
    }


def build_ambient_thread(
    connection: sqlite3.Connection,
    today: date | datetime | str | None = None,
    *,
    rotation_index: int | None = None,
    clock: Clock | None = None,
) -> dict[str, Any]:
    """Return one calm, rotating single-thread status item — never a debt/due count."""

    candidates: list[dict[str, Any]] = []

    cliff = latest_cliffhanger(connection)
    if cliff is not None:
        desk_id = cliff.get("desk_id")
        candidates.append({
            "kind": "cliffhanger",
            "text": f"Handle: {cliff['text']}",
            "action_label": "Resume handle",
            "deep_link": f"learnloop://desk/{desk_id}" if desk_id else "learnloop://today/ignition",
            "desk_id": desk_id,
            "goal_id": cliff.get("goal_id"),
        })

    desk = _active_desk_thread(connection)
    if desk is not None:
        candidates.append(desk)

    candidates.append({
        "kind": "ignition",
        "text": "60s Ignition warm-up ready",
        "action_label": "Start 60s Ignition",
        "deep_link": "learnloop://today/ignition",
        "desk_id": desk["desk_id"] if desk else None,
        "goal_id": desk["goal_id"] if desk else None,
    })

    if rotation_index is not None:
        slot = int(rotation_index) % len(candidates)
    else:
        now_dt = (clock or SystemClock()).now()
        # Rotate gently every 4 hours so the peripheral cue stays fresh without flickering.
        slot = (now_dt.timetuple().tm_yday * 6 + now_dt.hour // 4) % len(candidates)

    chosen = dict(candidates[slot])
    chosen["rotation_slot"] = slot
    chosen["candidate_count"] = len(candidates)
    chosen["today"] = (
        today.isoformat()[:10]
        if isinstance(today, (date, datetime))
        else (str(today)[:10] if today else (clock or SystemClock()).now().date().isoformat())
    )
    return chosen


__all__ = ["build_ambient_thread"]
