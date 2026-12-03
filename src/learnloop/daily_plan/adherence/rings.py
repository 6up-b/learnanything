"""Apple-style 3-arc Calm Daily Rings and 28-day capability trend arrows (WB3 DA4).

- Inner arc (``show_up``): closes on 1 Ignition step / 60s session / attempt / pad write.
- Middle arc (``active_recall``): closes when planned recall checks finish (default >= 3 reps).
- Outer arc (``reading_synthesis``): closes on a Checkpoint Synthesis, pad emission, spoken
  explain-back, or Reading Path section pass.
- 28-day rolling trend arrows are derived strictly from Tier-1 attempt history (``practice_attempts``).
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta
from typing import Any

DEFAULT_RECALL_TARGET = 3
TREND_DELTA_THRESHOLD = 0.04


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


def compute_daily_rings(
    connection: sqlite3.Connection,
    today: date | datetime | str,
    *,
    planned_recall_target: int = DEFAULT_RECALL_TARGET,
) -> dict[str, Any]:
    """Compute the 3-arc Calm Daily Rings for ``today`` (display-only, zero evidence writes)."""

    day_str = _coerce_day(today).isoformat()
    recall_target = max(1, int(planned_recall_target))

    recall_count = 0
    if _table_exists(connection, "practice_attempts"):
        row = connection.execute(
            "SELECT COUNT(*) FROM practice_attempts "
            "WHERE substr(created_at, 1, 10) = ? "
            "AND COALESCE(attempt_type, '') NOT IN ('skip', 'exam_evidence')",
            (day_str,),
        ).fetchone()
        recall_count = int(row[0]) if row else 0

    sessions_today = 0
    if _table_exists(connection, "sessions"):
        row = connection.execute(
            "SELECT COUNT(*) FROM sessions WHERE substr(started_at, 1, 10) = ?",
            (day_str,),
        ).fetchone()
        sessions_today = int(row[0]) if row else 0

    synthesis_count = 0
    if _table_exists(connection, "pad_block_versions"):
        row = connection.execute(
            "SELECT COUNT(*) FROM pad_block_versions "
            "WHERE tombstone = 0 AND substr(created_at, 1, 10) = ? "
            "AND provenance IN ('learner', 'spoken_transcription', 'learner_correction')",
            (day_str,),
        ).fetchone()
        synthesis_count += int(row[0]) if row else 0
    if _table_exists(connection, "reading_path_section_passes"):
        row = connection.execute(
            "SELECT COUNT(*) FROM reading_path_section_passes "
            "WHERE completed_at IS NOT NULL AND substr(completed_at, 1, 10) = ?",
            (day_str,),
        ).fetchone()
        synthesis_count += int(row[0]) if row else 0

    show_up_done = (recall_count > 0) or (sessions_today > 0) or (synthesis_count > 0)
    show_up_progress = 1.0 if show_up_done else 0.0
    recall_progress = min(1.0, recall_count / float(recall_target))
    synthesis_progress = min(1.0, float(synthesis_count))

    rings = {
        "show_up": {
            "label": "Show Up",
            "current": 1 if show_up_done else 0,
            "target": 1,
            "progress": show_up_progress,
            "closed": show_up_done,
        },
        "active_recall": {
            "label": "Active Recall",
            "current": recall_count,
            "target": recall_target,
            "progress": round(recall_progress, 4),
            "closed": recall_count >= recall_target,
        },
        "reading_synthesis": {
            "label": "Reading & Synthesis",
            "current": synthesis_count,
            "target": 1,
            "progress": round(synthesis_progress, 4),
            "closed": synthesis_count >= 1,
        },
    }
    return {
        "day": day_str,
        "rings": rings,
        "all_closed": all(ring["closed"] for ring in rings.values()),
    }


def _arrow(direction: str) -> str:
    return {"up": "↑", "down": "↓", "steady": "→", "insufficient_data": "·"}.get(direction, "·")


def compute_28d_trends(
    connection: sqlite3.Connection,
    today: date | datetime | str,
) -> dict[str, Any]:
    """Compute 28-day rolling capability trend arrows strictly from Tier-1 attempt history."""

    today_date = _coerce_day(today)
    recent_start = (today_date - timedelta(days=13)).isoformat()
    prior_start = (today_date - timedelta(days=27)).isoformat()
    today_iso = today_date.isoformat()

    if not _table_exists(connection, "practice_attempts"):
        return {
            "window_days": 28,
            "cold_check_fluency": {
                "direction": "insufficient_data",
                "arrow": "·",
                "recent_mean": None,
                "prior_mean": None,
                "recent_count": 0,
                "prior_count": 0,
            },
            "practice_rhythm": {
                "direction": "insufficient_data",
                "arrow": "·",
                "recent_active_days": 0,
                "prior_active_days": 0,
            },
            "summary_line": "Gathering baseline over your next few sessions",
        }

    rows = connection.execute(
        "SELECT substr(created_at, 1, 10) AS day, correctness, COALESCE(hints_used, 0), COALESCE(primed, 0) "
        "FROM practice_attempts "
        "WHERE created_at IS NOT NULL "
        "AND substr(created_at, 1, 10) >= ? AND substr(created_at, 1, 10) <= ? "
        "AND COALESCE(attempt_type, '') NOT IN ('skip', 'exam_evidence')",
        (prior_start, today_iso),
    ).fetchall()

    recent_cold: list[float] = []
    prior_cold: list[float] = []
    recent_all: list[float] = []
    prior_all: list[float] = []
    recent_days: set[str] = set()
    prior_days: set[str] = set()

    for day_str, correctness, hints_used, primed in rows:
        is_recent = str(day_str) >= recent_start
        if is_recent:
            recent_days.add(str(day_str))
        else:
            prior_days.add(str(day_str))
        if correctness is None:
            continue
        score = float(correctness)
        if is_recent:
            recent_all.append(score)
        else:
            prior_all.append(score)
        if int(hints_used) == 0 and int(primed) == 0:
            if is_recent:
                recent_cold.append(score)
            else:
                prior_cold.append(score)

    use_cold = len(recent_cold) > 0 and len(prior_cold) > 0
    recent_scores = recent_cold if use_cold else recent_all
    prior_scores = prior_cold if use_cold else prior_all

    recent_mean = round(sum(recent_scores) / len(recent_scores), 4) if recent_scores else None
    prior_mean = round(sum(prior_scores) / len(prior_scores), 4) if prior_scores else None

    if recent_mean is None or prior_mean is None:
        fluency_dir = "insufficient_data"
    else:
        delta = recent_mean - prior_mean
        if delta >= TREND_DELTA_THRESHOLD:
            fluency_dir = "up"
        elif delta <= -TREND_DELTA_THRESHOLD:
            fluency_dir = "down"
        else:
            fluency_dir = "steady"

    if not recent_days and not prior_days:
        rhythm_dir = "insufficient_data"
    elif not prior_days and recent_days:
        rhythm_dir = "up"
    else:
        day_delta = len(recent_days) - len(prior_days)
        if day_delta >= 2:
            rhythm_dir = "up"
        elif day_delta <= -2:
            rhythm_dir = "down"
        else:
            rhythm_dir = "steady"

    parts: list[str] = []
    if fluency_dir != "insufficient_data":
        parts.append(f"answers on your own {_arrow(fluency_dir)}")
    if rhythm_dir != "insufficient_data":
        word = {"up": "rising", "steady": "steady", "down": "lighter"}[rhythm_dir]
        parts.append(f"rhythm {word}")
    summary_line = " · ".join(parts) if parts else "Gathering baseline over your next few sessions"

    return {
        "window_days": 28,
        "cold_check_fluency": {
            "direction": fluency_dir,
            "arrow": _arrow(fluency_dir),
            "recent_mean": recent_mean,
            "prior_mean": prior_mean,
            "recent_count": len(recent_scores),
            "prior_count": len(prior_scores),
        },
        "practice_rhythm": {
            "direction": rhythm_dir,
            "arrow": _arrow(rhythm_dir),
            "recent_active_days": len(recent_days),
            "prior_active_days": len(prior_days),
        },
        "summary_line": summary_line,
    }


__all__ = [
    "DEFAULT_RECALL_TARGET",
    "TREND_DELTA_THRESHOLD",
    "compute_28d_trends",
    "compute_daily_rings",
]
