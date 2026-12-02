"""Zero-decision System-1 launch surface & 60–90s Ignition Step (WB3 DA1, DA5).

Builds a single calm launch payload combining:
1. Yesterday's Zeigarnik Cliffhanger Handle (or active Desk thread).
2. One 60–90s ``Ignition Step`` (pen-free RE3 Setup-Only warm-up check, or instant 1-click
   jump to the learner's last active Desk slot).
3. Apple-style 3-arc Calm Daily Rings + 14-day rhythm + humane streak + 28-day trends.
4. Calm Fresh-Start flag when unpaused gap > 2 days.
5. Optional periodic 90s Spaced Evergreen ``Distilled`` pad revisit (<= 1 per 3 active days
   for blocks >= 14 days old).
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timedelta
from typing import Any

from learnloop.daily_plan.adherence.cliffhangers import latest_cliffhanger
from learnloop.daily_plan.adherence.deferrals import active_deferred_item_ids
from learnloop.daily_plan.adherence.pause_days import active_activity_days, compute_humane_streak
from learnloop.daily_plan.adherence.rings import compute_28d_trends, compute_daily_rings
from learnloop.algorithm_versions import wb3_on
from learnloop.clock import Clock
from learnloop.recognition.setup_only import build_setup_only_prompt

EVERGREEN_MIN_AGE_DAYS = 14
EVERGREEN_CADENCE_ACTIVE_DAYS = 3
EVERGREEN_ESTIMATED_SECONDS = 90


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


def _latest_active_desk(connection: sqlite3.Connection) -> dict[str, Any] | None:
    if not _table_exists(connection, "desks"):
        return None
    row = connection.execute(
        "SELECT desk_id, title, focus_window_id, goal_id, updated_at "
        "FROM desks WHERE archived_at IS NULL ORDER BY updated_at DESC LIMIT 1"
    ).fetchone()
    if row is None:
        return None
    return {
        "desk_id": str(row[0]),
        "title": str(row[1]),
        "focus_window_id": row[2],
        "goal_id": row[3],
        "updated_at": str(row[4]),
    }


def _select_ignition_step(
    connection: sqlite3.Connection,
    today_date: date,
    *,
    vault: Any | None = None,
    clock: Clock | None = None,
) -> dict[str, Any]:
    """Choose one low-friction 60–90s Ignition Step: pen-free RE3 Setup-Only or active Desk resume."""

    deferred = active_deferred_item_ids(
        connection,
        now=f"{today_date.isoformat()}T12:00:00Z",
        clock=clock,
    )
    if _table_exists(connection, "practice_item_state"):
        rows = connection.execute(
            "SELECT practice_item_id, retrievability, due_at "
            "FROM practice_item_state "
            "WHERE active = 1 "
            "ORDER BY CASE WHEN due_at IS NOT NULL AND substr(due_at, 1, 10) <= ? THEN 0 ELSE 1 END, "
            "COALESCE(retrievability, 1.0) ASC, practice_item_id ASC "
            "LIMIT 25",
            (today_date.isoformat(),),
        ).fetchall()
        for item_id, _retr, _due_at in rows:
            item_key = str(item_id)
            if item_key in deferred:
                continue
            item = vault.practice_items.get(item_key) if (vault is not None and hasattr(vault, "practice_items")) else None
            stem = str(getattr(item, "prompt", "") or getattr(item, "title", "") or f"Practice item {item_key}")
            concept = str(getattr(item, "concept", "") or getattr(item, "learning_object_id", "") or item_key)
            drill = build_setup_only_prompt(
                practice_item_id=item_key,
                concept=concept,
                source_problem=stem,
            )
            return {
                "kind": "re3_setup_only",
                "title": f"60s Setup-Only warm-up · {concept}",
                "cta_label": "Start 60s Ignition",
                "estimated_seconds": drill["estimated_seconds"],
                "pen_free": True,
                "practice_item_id": item_key,
                "prompt": drill["prompt"],
                "template_kind": drill["template_kind"],
                "desk_id": None,
            }

    desk = _latest_active_desk(connection)
    if desk is not None:
        return {
            "kind": "desk_resume",
            "title": f"Resume {desk['title']}",
            "cta_label": "Start 60s Ignition",
            "estimated_seconds": 60,
            "pen_free": True,
            "practice_item_id": None,
            "prompt": f"Pick up right where you left off in “{desk['title']}”.",
            "template_kind": None,
            "desk_id": desk["desk_id"],
            "focus_window_id": desk["focus_window_id"],
        }

    return {
        "kind": "quick_reflection",
        "title": "60s Quick Start",
        "cta_label": "Start 60s Ignition",
        "estimated_seconds": 60,
        "pen_free": True,
        "practice_item_id": None,
        "prompt": "Open a reading or jot one question in a scratchpad to close your Show Up ring.",
        "template_kind": None,
        "desk_id": None,
    }


def _select_evergreen_revisit(
    connection: sqlite3.Connection,
    today_date: date,
) -> dict[str, Any] | None:
    """Return at most 1 periodic 90s Evergreen revisit per 3 active days for blocks >= 14 days old."""

    # Enforce <= 1 revisit per 3 active days via interaction_events if present.
    if _table_exists(connection, "interaction_events"):
        row = connection.execute(
            "SELECT MAX(substr(created_at, 1, 10)) FROM interaction_events "
            "WHERE kind = 'evergreen_revisit_shown' AND created_at IS NOT NULL"
        ).fetchone()
        last_shown_day = str(row[0]) if row and row[0] else None
        if last_shown_day:
            active_days = sorted(d for d in active_activity_days(connection) if d > last_shown_day and d <= today_date.isoformat())
            if len(active_days) < EVERGREEN_CADENCE_ACTIVE_DAYS:
                return None

    cutoff_iso = (today_date - timedelta(days=EVERGREEN_MIN_AGE_DAYS)).isoformat()

    # Candidate 1: Latest non-tombstone distilled learner pad block >= 14d old.
    if _table_exists(connection, "pad_block_versions"):
        rows = connection.execute(
            "SELECT v.block_id, v.pad_id, v.kind, v.body_md, v.payload_json, v.created_at "
            "FROM pad_block_versions AS v "
            "INNER JOIN ("
            "  SELECT block_id, MAX(rowid) AS max_rowid FROM pad_block_versions GROUP BY block_id"
            ") AS head ON head.block_id = v.block_id AND head.max_rowid = v.rowid "
            "WHERE v.tombstone = 0 "
            "AND v.kind IN ('text', 'note', 'compare_table', 'spoken') "
            "AND v.provenance IN ('learner', 'learner_correction', 'spoken_transcription') "
            "AND length(trim(v.body_md)) > 0 "
            "AND substr(v.created_at, 1, 10) <= ? "
            "ORDER BY v.created_at ASC LIMIT 20",
            (cutoff_iso,),
        ).fetchall()
        for block_id, pad_id, kind, body_md, payload_json, created_at in rows:
            try:
                payload = json.loads(payload_json or "{}")
            except (TypeError, ValueError):
                payload = {}
            if isinstance(payload, dict) and payload.get("scratch"):
                continue
            created_day = date.fromisoformat(str(created_at)[:10])
            age_days = max(EVERGREEN_MIN_AGE_DAYS, (today_date - created_day).days)
            excerpt = " ".join(str(body_md).split())[:220]
            return {
                "kind": "pad_block",
                "block_id": str(block_id),
                "pad_id": str(pad_id),
                "block_kind": str(kind),
                "excerpt": excerpt,
                "age_days": age_days,
                "prompt": "Still believe this? Edit or keep",
                "estimated_seconds": EVERGREEN_ESTIMATED_SECONDS,
            }

    # Candidate 2: Open carried_question >= 14d old.
    if _table_exists(connection, "carried_questions"):
        row = connection.execute(
            "SELECT carried_id, desk_id, text, since FROM carried_questions "
            "WHERE state = 'open' AND substr(since, 1, 10) <= ? "
            "ORDER BY since ASC LIMIT 1",
            (cutoff_iso,),
        ).fetchone()
        if row is not None:
            created_day = date.fromisoformat(str(row[3])[:10])
            age_days = max(EVERGREEN_MIN_AGE_DAYS, (today_date - created_day).days)
            return {
                "kind": "carried_question",
                "carried_id": str(row[0]),
                "desk_id": row[1],
                "excerpt": " ".join(str(row[2]).split())[:220],
                "age_days": age_days,
                "prompt": "Still open for you? Edit or keep",
                "estimated_seconds": EVERGREEN_ESTIMATED_SECONDS,
            }

    return None


def _event_anchor_from_config(config: Any) -> str | None:
    if config is None:
        return None
    if isinstance(config, dict):
        adherence = config.get("adherence") or {}
        anchor = adherence.get("event_anchor") if isinstance(adherence, dict) else None
    else:
        adherence = getattr(config, "adherence", None)
        anchor = getattr(adherence, "event_anchor", None) if adherence is not None else None
    cleaned = " ".join(str(anchor or "").split())
    return cleaned or None


def build_launch_surface(
    connection: sqlite3.Connection,
    config: Any,
    today: date | datetime | str,
    *,
    vault: Any | None = None,
    planned_recall_target: int = 3,
    clock: Clock | None = None,
) -> dict[str, Any]:
    """Assemble the zero-decision System-1 launch card for Desktop Today and Mobile."""

    today_date = _coerce_day(today)
    enabled = True if config is None else (wb3_on(config) if hasattr(config, "algorithms") else True)
    cliffhanger = latest_cliffhanger(connection)
    desk = _latest_active_desk(connection)
    streak = compute_humane_streak(connection, today_date)
    rings = compute_daily_rings(connection, today_date, planned_recall_target=planned_recall_target)
    trends_28d = compute_28d_trends(connection, today_date)
    ignition_step = _select_ignition_step(connection, today_date, vault=vault, clock=clock)
    evergreen_revisit = _select_evergreen_revisit(connection, today_date)

    if cliffhanger is not None:
        headline = cliffhanger["text"]
        headline_source = "cliffhanger"
    elif desk is not None:
        headline = desk["title"]
        headline_source = "active_desk"
    else:
        headline = "Start with one 60-second step"
        headline_source = "default"

    fresh_start = {
        "needed": bool(streak["fresh_start_needed"]),
        "unpaused_gap_days": int(streak["unpaused_gap_days"]),
        "message": (
            "Fresh start — one calm 60-second warm-up is enough to begin again."
            if streak["fresh_start_needed"]
            else None
        ),
    }

    return {
        "enabled": enabled,
        "today": today_date.isoformat(),
        "headline": headline,
        "headline_source": headline_source,
        "cliffhanger": cliffhanger,
        "event_anchor": _event_anchor_from_config(config),
        "ignition_step": ignition_step,
        "rings": rings,
        "streak": streak,
        "rhythm_14d": streak["rhythm_14d"],
        "trends_28d": trends_28d,
        "fresh_start": fresh_start,
        "evergreen_revisit": evergreen_revisit,
    }


__all__ = [
    "EVERGREEN_CADENCE_ACTIVE_DAYS",
    "EVERGREEN_ESTIMATED_SECONDS",
    "EVERGREEN_MIN_AGE_DAYS",
    "build_launch_surface",
]
