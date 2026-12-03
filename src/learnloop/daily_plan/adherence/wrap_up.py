"""Zero-Sigh whole-library retention wrap-up & Peak-End receipts (WB3 DA5).

Strictly L4 display-only: reads ``practice_item_state`` and ``practice_attempts`` to
contextualize the session against the whole active library and celebrate newly
demonstrated ``●`` Capability Receipts. Never writes evidence, FSRS, or mastery.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime
from typing import Any

from learnloop.daily_plan.adherence.cliffhangers import latest_cliffhanger
from learnloop.clock import Clock, SystemClock, parse_utc
from learnloop.goals.certification import DEMONSTRATED_CREDIT
from learnloop.substrate.intervention_outcomes import is_assisted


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

    # Today's or session's attempts & Peak-End ● receipts: an unaided answer (the canonical test) on a facet that
    # reached certification at or after it. A score alone never earns ●: certification stands for the cold passes.
    session_attempts = 0
    peak_receipts: list[dict[str, Any]] = []
    certified_at: dict[str, str] = {}
    if _table_exists(connection, "facet_capability_evidence"):
        certified_at = {
            str(facet): str(moved)
            for facet, moved in connection.execute(
                "SELECT facet_id, MAX(updated_at) FROM facet_capability_evidence WHERE certification_credit >= ? "
                "GROUP BY facet_id",
                (DEMONSTRATED_CREDIT,),
            ).fetchall()
        }
    if _table_exists(connection, "practice_attempts"):
        columns = (
            "SELECT id, practice_item_id, learning_object_id, concept, attempt_type, COALESCE(hints_used, 0), "
            "COALESCE(primed, 0), evidence_facets_json, created_at FROM practice_attempts "
        )
        if session_id is not None:
            attempt_rows = connection.execute(
                columns + "WHERE session_id = ? AND COALESCE(attempt_type, '') NOT IN ('skip', 'exam_evidence') "
                "ORDER BY created_at DESC",
                (session_id,),
            ).fetchall()
        else:
            attempt_rows = connection.execute(
                columns + "WHERE substr(created_at, 1, 10) = ? "
                "AND COALESCE(attempt_type, '') NOT IN ('skip', 'exam_evidence') ORDER BY created_at DESC",
                (today_iso,),
            ).fetchall()
        session_attempts = len(attempt_rows)
        seen_concepts: set[str] = set()
        for aid, item_id, lo_id, concept, attempt_type, hints_used, primed, facets_json, created_at in attempt_rows:
            if is_assisted({"attempt_type": attempt_type, "hints_used": hints_used, "primed": primed}):
                continue
            try:
                facets = [str(f) for f in json.loads(facets_json or "[]")]
            except (TypeError, ValueError):
                facets = []
            if not any(certified_at.get(facet, "") >= str(created_at) for facet in facets):
                continue
            label = str(concept or lo_id or item_id)
            if label in seen_concepts:
                continue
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
