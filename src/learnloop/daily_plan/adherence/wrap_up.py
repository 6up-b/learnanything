"""Zero-Sigh whole-library retention wrap-up & Peak-End receipts (WB3 DA5).

Strictly L4 display-only: reads ``practice_item_state`` and ``practice_attempts`` to
contextualize the session against the whole active library and celebrate newly
demonstrated ``●`` Capability Receipts. Never writes evidence, FSRS, or mastery.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable, Iterable, Mapping
from datetime import date, datetime
from typing import Any

from learnloop.daily_plan.adherence.cliffhangers import latest_cliffhanger
from learnloop.clock import Clock, SystemClock, parse_utc


def _coerce_day(value: date | datetime | str) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value).strip()[:10])


def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    return (
        connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
            (table,),
        ).fetchone()
        is not None
    )


def wrap_up_window(connection: sqlite3.Connection, today: date, *, session_id: str | None, now: datetime) -> tuple[str, str]:
    """The wrap-up's window: the session's own start and end (now while it is open), else the day."""

    if session_id is not None and _table_exists(connection, "sessions"):
        row = connection.execute("SELECT started_at, ended_at FROM sessions WHERE id = ?", (session_id,)).fetchone()
        if row is not None and row[0]:
            return str(row[0]), str(row[1] or now.strftime("%Y-%m-%dT%H:%M:%SZ"))
    return f"{today.isoformat()}T00:00:00Z", f"{today.isoformat()}T23:59:59Z"


def build_wrap_up_summary(
    connection: sqlite3.Connection,
    today: date | datetime | str,
    *,
    session_id: str | None = None,
    now: datetime | str | None = None,
    clock: Clock | None = None,
    certified_since: Callable[[str, Iterable[str]], Mapping[str, Mapping[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Compute the honest whole-library stability wrap-up and Peak-End receipts (read-only).

    ``certified_since(after, lo_ids)``: the learning objects among ``lo_ids`` demonstrated now that were not at
    ``after``, each with ``demonstrated_on``, its certifying ``attempt_id`` and ``title`` (the sidecar's replay,
    ``reader.recap.demonstrated_since``). Without it no ● receipt is claimed."""

    today_date = _coerce_day(today)
    today_iso = today_date.isoformat()
    if isinstance(now, datetime):
        at_dt = now
    elif isinstance(now, str):
        at_dt = parse_utc(now) or (clock or SystemClock()).now()
    else:
        at_dt = parse_utc(f"{today_iso}T23:59:59Z") or (clock or SystemClock()).now()

    # "Solid" is the scheduler's own word for it: an item not due yet is one it expects still recalled at the
    # retention it schedules for. An item with no due date yet is not counted either way.
    total_active = 0
    evaluated = 0
    solid_count = 0
    at_iso = at_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    if _table_exists(connection, "practice_item_state"):
        rows = connection.execute("SELECT due_at FROM practice_item_state WHERE active = 1").fetchall()
        total_active = len(rows)
        for (due_at,) in rows:
            if not due_at:
                continue
            evaluated += 1
            if str(due_at) > at_iso:
                solid_count += 1

    whole_library_solid_pct = round(100.0 * solid_count / evaluated) if evaluated > 0 else None

    # Today's or session's attempts & Peak-End ● receipts. A ● is a certification crossing inside the window, dated by
    # its certifying attempt (``certified_since``: the grading ledger replayed as it stood); it names that attempt only
    # when the attempt is one of this window's, and is a receipt of the learning object's own otherwise. An answer is
    # never labelled by a certification it did not make (a failed earlier answer, a later pass on another item).
    session_attempts = 0
    peak_receipts: list[dict[str, Any]] = []
    window_start, window_end = wrap_up_window(connection, today_date, session_id=session_id, now=at_dt)
    attempts: dict[str, tuple[Any, ...]] = {}
    if _table_exists(connection, "practice_attempts"):
        columns = "SELECT id, practice_item_id, learning_object_id, concept, created_at FROM practice_attempts "
        excluded = "COALESCE(attempt_type, '') NOT IN ('skip', 'exam_evidence')"
        if session_id is not None:
            attempt_rows = connection.execute(
                columns + f"WHERE session_id = ? AND {excluded} ORDER BY created_at DESC", (session_id,),
            ).fetchall()
        else:
            attempt_rows = connection.execute(
                columns + f"WHERE substr(created_at, 1, 10) = ? AND {excluded} ORDER BY created_at DESC", (today_iso,),
            ).fetchall()
        session_attempts = len(attempt_rows)
        attempts = {str(row[0]): tuple(row) for row in attempt_rows}
    window_los = sorted({str(row[2]) for row in attempts.values() if row[2]})
    crossings = certified_since(window_start, window_los) if certified_since is not None and window_los else {}
    for lo_id, crossing in sorted(crossings.items(), key=lambda pair: (str(pair[1]["demonstrated_on"]), pair[0])):
        crossed_at = str(crossing["demonstrated_on"])
        if crossed_at > window_end:
            continue
        own = attempts.get(str(crossing.get("attempt_id") or ""))
        peak_receipts.append({
            "receipt_id": f"rcpt_certified_{lo_id}",
            "attempt_id": own[0] if own else None,
            "practice_item_id": own[1] if own else None,
            "learning_object_id": lo_id,
            "label": str((own[3] if own else None) or crossing.get("title") or lo_id),
            "badge": "●",
            "kind": "demonstrated_cold" if own else "certified",
            "created_at": crossed_at,
        })

    hardest_share_pct = (
        max(1, round(100.0 * session_attempts / total_active))
        if (total_active > 0 and session_attempts > 0)
        else None
    )

    if whole_library_solid_pct is not None and session_attempts > 0 and hardest_share_pct is not None:
        context_line = (
            f"Today focused on your hardest {hardest_share_pct}%. "
            f"Across your active library, ~{whole_library_solid_pct}% of concepts remain solid."
        )
    elif whole_library_solid_pct is not None:
        context_line = f"Across your active library, ~{whole_library_solid_pct}% of concepts remain solid."
    elif session_attempts > 0:
        context_line = f"Completed {session_attempts} check{'s' if session_attempts != 1 else ''} today."
    else:
        context_line = "Clean pause point — leave a handle for tomorrow whenever you're ready."

    return {
        "today": today_iso,
        "session_id": session_id,
        "total_active_items": total_active,
        "evaluated_items": evaluated,
        "solid_count": solid_count,
        "whole_library_solid_pct": whole_library_solid_pct,
        "session_attempts": session_attempts,
        "hardest_share_pct": hardest_share_pct,
        "context_line": context_line,
        "peak_receipts": peak_receipts[:6],
        "cliffhanger_prompt": "Handle for tomorrow?",
        "latest_cliffhanger": latest_cliffhanger(connection),
        "display_only": True,
    }


__all__ = [
    "build_wrap_up_summary",
]
