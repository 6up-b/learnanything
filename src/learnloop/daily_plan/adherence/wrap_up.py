"""Zero-Sigh whole-library retention wrap-up & Peak-End receipts (WB3 DA5).

Strictly L4 display-only: reads ``practice_item_state`` and ``practice_attempts`` to
contextualize the session against the whole active library and celebrate newly
demonstrated ``●`` Capability Receipts. Never writes evidence, FSRS, or mastery.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime
from typing import Any

from learnloop.daily_plan.adherence.cliffhangers import latest_cliffhanger
from learnloop.clock import Clock, SystemClock, parse_utc
from learnloop.scheduling import fsrs

SOLID_RETRIEVABILITY_THRESHOLD = 0.85
SHARP_CORRECTNESS_THRESHOLD = 0.8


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


def build_wrap_up_summary(
    connection: sqlite3.Connection,
    today: date | datetime | str,
    *,
    session_id: str | None = None,
    now: datetime | str | None = None,
    clock: Clock | None = None,
) -> dict[str, Any]:
    """Compute the honest whole-library stability wrap-up and Peak-End receipts (read-only)."""

    today_date = _coerce_day(today)
    today_iso = today_date.isoformat()
    if isinstance(now, datetime):
        at_dt = now
    elif isinstance(now, str):
        at_dt = parse_utc(now) or (clock or SystemClock()).now()
    else:
        at_dt = parse_utc(f"{today_iso}T23:59:59Z") or (clock or SystemClock()).now()

    weights = fsrs.FSRS6_DEFAULT_WEIGHTS
    total_active = 0
    evaluated = 0
    solid_count = 0
    if _table_exists(connection, "practice_item_state"):
        rows = connection.execute(
            "SELECT stability, retrievability, last_attempt_at FROM practice_item_state WHERE active = 1"
        ).fetchall()
        total_active = len(rows)
        for stability, stored_r, last_attempt_at in rows:
            r_val: float | None = None
            if stability is not None and float(stability) > 0 and last_attempt_at:
                last_dt = parse_utc(str(last_attempt_at))
                if last_dt is not None:
                    elapsed_days = max(0.0, (at_dt - last_dt).total_seconds() / 86400.0)
                    r_val = float(fsrs.retrievability(float(stability), elapsed_days, weights))
            if r_val is None and stored_r is not None:
                r_val = float(stored_r)
            if r_val is not None:
                evaluated += 1
                if r_val >= SOLID_RETRIEVABILITY_THRESHOLD:
                    solid_count += 1

    whole_library_solid_pct = round(100.0 * solid_count / evaluated) if evaluated > 0 else None

    # Today's or session's attempts & Peak-End newly demonstrated ● receipts.
    session_attempts = 0
    session_sharp = 0
    peak_receipts: list[dict[str, Any]] = []
    if _table_exists(connection, "practice_attempts"):
        if session_id is not None:
            attempt_rows = connection.execute(
                "SELECT id, practice_item_id, learning_object_id, concept, correctness, "
                "COALESCE(hints_used, 0), COALESCE(primed, 0), created_at "
                "FROM practice_attempts "
                "WHERE session_id = ? AND COALESCE(attempt_type, '') NOT IN ('skip', 'exam_evidence') "
                "ORDER BY created_at DESC",
                (session_id,),
            ).fetchall()
        else:
            attempt_rows = connection.execute(
                "SELECT id, practice_item_id, learning_object_id, concept, correctness, "
                "COALESCE(hints_used, 0), COALESCE(primed, 0), created_at "
                "FROM practice_attempts "
                "WHERE substr(created_at, 1, 10) = ? "
                "AND COALESCE(attempt_type, '') NOT IN ('skip', 'exam_evidence') "
                "ORDER BY created_at DESC",
                (today_iso,),
            ).fetchall()
        session_attempts = len(attempt_rows)
        seen_concepts: set[str] = set()
        for aid, item_id, lo_id, concept, correctness, hints_used, primed, created_at in attempt_rows:
            score = float(correctness) if correctness is not None else 0.0
            if score >= SHARP_CORRECTNESS_THRESHOLD:
                session_sharp += 1
                if int(hints_used) == 0 and int(primed) == 0:
                    label = str(concept or lo_id or item_id)
                    if label not in seen_concepts:
                        seen_concepts.add(label)
                        peak_receipts.append({
                            "attempt_id": str(aid),
                            "practice_item_id": str(item_id),
                            "learning_object_id": lo_id,
                            "label": label,
                            "badge": "●",
                            "kind": "demonstrated_cold",
                            "created_at": str(created_at),
                        })

    hardest_share_pct = (
        max(1, round(100.0 * session_attempts / total_active))
        if (total_active > 0 and session_attempts > 0)
        else None
    )

    if whole_library_solid_pct is not None and session_attempts > 0 and hardest_share_pct is not None:
        context_line = (
            f"Today focused on your hardest {hardest_share_pct}% ({session_sharp}/{session_attempts} sharp). "
            f"Across your active library, ~{whole_library_solid_pct}% of concepts remain solid."
        )
    elif whole_library_solid_pct is not None:
        context_line = f"Across your active library, ~{whole_library_solid_pct}% of concepts remain solid."
    elif session_attempts > 0:
        context_line = f"Completed {session_attempts} check{'s' if session_attempts != 1 else ''} today ({session_sharp} sharp)."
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
        "session_sharp_count": session_sharp,
        "hardest_share_pct": hardest_share_pct,
        "context_line": context_line,
        "peak_receipts": peak_receipts[:6],
        "cliffhanger_prompt": "Handle for tomorrow?",
        "latest_cliffhanger": latest_cliffhanger(connection),
        "display_only": True,
    }


__all__ = [
    "SHARP_CORRECTNESS_THRESHOLD",
    "SOLID_RETRIEVABILITY_THRESHOLD",
    "build_wrap_up_summary",
]
