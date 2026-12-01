"""Desk & Goal posture management and One-Key 'Assemble for This Intention' (spec §2.5 RP5).

Strictly workflow state (never evidence): stays inside ``learnloop.desks`` import fences
(never imports scheduling, substrate, learner, attempts, goals, diagnosis, placement,
field, router, adaptive_difficulty, daily_plan, or notes).
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import sqlite3
from typing import Any
import uuid

from learnloop.clock import utc_now_iso
from learnloop.db.stores import desks as desk_store
from learnloop.db.stores import pad_reads
from learnloop.db.stores import pads as pad_store
from learnloop.vault.yaml_io import read_yaml, yaml_to_string
from learnloop.vault_lock import vault_mutation_lock

VALID_POSTURES: tuple[str, ...] = ("syllabus", "quest")
VALID_INTENT_KINDS: tuple[str, ...] = ("goal_lo", "today_reading", "quest_milestone", "reading_path", "section", "source")


def _validate_posture(posture: str) -> str:
    value = str(posture).strip().lower()
    if value not in VALID_POSTURES:
        raise ValueError(f"Invalid posture {posture!r}; expected one of {VALID_POSTURES}.")
    return value


def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table,),
    ).fetchone()
    return row is not None


def _rows_as_dicts(
    connection: sqlite3.Connection,
    sql: str,
    params: tuple[Any, ...] = (),
) -> list[dict[str, Any]]:
    try:
        cursor = connection.execute(sql, params)
    except sqlite3.OperationalError:
        return []
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()]


def set_desk_posture(
    connection: sqlite3.Connection,
    desk_id: str,
    posture: str,
    *,
    now: str | None = None,
) -> dict[str, Any]:
    """Set a Desk's workbench posture ('syllabus' | 'quest') and bump its version."""

    normalized = _validate_posture(posture)
    desk = desk_store.desk(connection, desk_id)
    if desk is None:
        raise KeyError(f"Desk not found: {desk_id}")
    if desk.get("archived_at") is not None:
        raise ValueError(f"Desk is archived: {desk_id}")

    ts = now or utc_now_iso()
    connection.execute(
        "UPDATE desks SET posture = ?, version = version + 1, updated_at = ? WHERE desk_id = ?",
        (normalized, ts, desk_id),
    )
    version_row = connection.execute(
        "SELECT version FROM desks WHERE desk_id = ?",
        (desk_id,),
    ).fetchone()
    new_version = int(version_row[0]) if version_row else int(desk["version"]) + 1
    return {
        "desk_id": desk_id,
        "posture": normalized,
        "desk_version": new_version,
    }


def _write_goals_atomic(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.posture-{os.getpid()}.tmp")
    tmp.write_text(yaml_to_string(data), encoding="utf-8")
    os.replace(tmp, path)


def set_goal_posture(
    vault_dir: Path | str,
    goal_id: str,
    posture: str,
    *,
    now: str | None = None,
) -> dict[str, Any]:
    """Persist a Goal's posture ('syllabus' | 'quest') in ``profile/goals.yaml`` atomically."""

    normalized = _validate_posture(posture)
    root = Path(vault_dir)
    goals_path = root / "profile" / "goals.yaml"
    ts = now or utc_now_iso()

    with vault_mutation_lock(root, purpose="goal_posture"):
        if not goals_path.exists():
            raise KeyError(f"Goal not found (missing goals.yaml): {goal_id}")
        goals_data = read_yaml(goals_path) or {}
        goals_list = goals_data.get("goals")
        if not isinstance(goals_list, list):
            raise KeyError(f"Goal not found: {goal_id}")

        target = next((g for g in goals_list if isinstance(g, dict) and g.get("id") == goal_id), None)
        if target is None:
            raise KeyError(f"Goal not found: {goal_id}")

        target["posture"] = normalized
        target["updated_at"] = ts
        _write_goals_atomic(goals_path, goals_data)

    return {
        "goal_id": goal_id,
        "posture": normalized,
        "updated_at": ts,
    }


def _resolve_intent_target(
    connection: sqlite3.Connection,
    intent_kind: str,
    ref_id: str,
    *,
    goal_id: str | None = None,
    extraction_id: str | None = None,
    source_id: str | None = None,
    span_id: str | None = None,
) -> dict[str, Any]:
    """Resolve goal, primary source extraction, and anchor span from existing SQLite tables."""

    resolved_goal_id = goal_id
    resolved_extraction = extraction_id
    resolved_source = source_id
    resolved_span = span_id
    resolved_section: str | None = None

    if intent_kind in ("goal_lo", "quest_milestone") and _table_exists(connection, "deliverable_path_sections"):
        if resolved_goal_id:
            rows = _rows_as_dicts(
                connection,
                """
                SELECT goal_id, extraction_id, section_id, exercise_span_id
                FROM deliverable_path_sections
                WHERE goal_id = ? AND learning_object_id = ? AND learner_override IS NULL
                ORDER BY CASE WHEN label = 'alternate' THEN 1 ELSE 0 END, created_at DESC
                LIMIT 1
                """,
                (resolved_goal_id, ref_id),
            )
        else:
            rows = _rows_as_dicts(
                connection,
                """
                SELECT goal_id, extraction_id, section_id, exercise_span_id
                FROM deliverable_path_sections
                WHERE learning_object_id = ? AND learner_override IS NULL
                ORDER BY CASE WHEN label = 'alternate' THEN 1 ELSE 0 END, created_at DESC
                LIMIT 1
                """,
                (ref_id,),
            )
        if rows:
            resolved_goal_id = resolved_goal_id or str(rows[0]["goal_id"])
            resolved_extraction = resolved_extraction or str(rows[0]["extraction_id"])
            resolved_section = str(rows[0]["section_id"])
            resolved_span = resolved_span or rows[0].get("exercise_span_id")

    if not resolved_extraction and intent_kind in ("goal_lo", "quest_milestone") and _table_exists(connection, "section_coverage"):
        rows = _rows_as_dicts(
            connection,
            """
            SELECT extraction_id, section_id
            FROM section_coverage
            WHERE learning_object_id = ? AND learner_override IS NULL
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (ref_id,),
        )
        if rows:
            resolved_extraction = str(rows[0]["extraction_id"])
            resolved_section = resolved_section or str(rows[0]["section_id"])

    if not resolved_extraction and intent_kind in ("today_reading", "section", "source"):
        if ":" in ref_id:
            ext_part, sec_part = ref_id.split(":", 1)
            resolved_extraction = ext_part
            resolved_section = sec_part
        elif "/" in ref_id:
            ext_part, sec_part = ref_id.split("/", 1)
            resolved_extraction = ext_part
            resolved_section = sec_part
        else:
            resolved_extraction = ref_id

    if resolved_extraction and not resolved_source:
        resolved_source = resolved_extraction

    return {
        "goal_id": resolved_goal_id,
        "extraction_id": resolved_extraction,
        "source_id": resolved_source,
        "section_id": resolved_section,
        "span_id": resolved_span,
    }


def _find_or_create_desk(
    connection: sqlite3.Connection,
    *,
    goal_id: str | None,
    posture: str | None,
    intent_kind: str,
    title: str | None,
    now: str,
) -> tuple[dict[str, Any], bool, str]:
    existing: dict[str, Any] | None = None
    if goal_id:
        rows = _rows_as_dicts(
            connection,
            """
            SELECT * FROM desks
            WHERE goal_id = ? AND archived_at IS NULL
            ORDER BY updated_at DESC, desk_id ASC
            LIMIT 1
            """,
            (goal_id,),
        )
        if rows:
            existing = rows[0]

    if existing is not None:
        effective_posture = _validate_posture(posture) if posture is not None else str(existing.get("posture") or "syllabus")
        if posture is not None and effective_posture != existing.get("posture"):
            connection.execute(
                "UPDATE desks SET posture = ?, updated_at = ? WHERE desk_id = ?",
                (effective_posture, now, existing["desk_id"]),
            )
            existing["posture"] = effective_posture
        return existing, True, effective_posture

    effective_posture = (
        _validate_posture(posture)
        if posture is not None
        else ("quest" if intent_kind == "quest_milestone" else "syllabus")
    )
    desk_id = f"desk_{uuid.uuid4().hex[:10]}"
    existing_desks = desk_store.open_desks(connection)
    position = f"{len(existing_desks) + 1:04d}"
    desk_title = (title or "").strip() or ("Quest workbench" if effective_posture == "quest" else "Reading desk")
    desk_store.insert_desk(
        connection,
        desk_id=desk_id,
        title=desk_title,
        position=position,
        goal_id=goal_id,
        companion_dock="br",
        now=now,
    )
    if effective_posture != "syllabus":
        connection.execute(
            "UPDATE desks SET posture = ? WHERE desk_id = ?",
            (effective_posture, desk_id),
        )
    created = desk_store.desk(connection, desk_id)
    assert created is not None
    return created, False, effective_posture


def _ensure_running_pad_id(connection: sqlite3.Connection, desk_id: str, title: str, now: str) -> str:
    running = pad_reads.running_pad_ids(connection, desk_id)
    if running:
        return str(running[0])
    pad_id = f"pad_{uuid.uuid4().hex[:10]}"
    pad_store.insert_pad(
        connection,
        pad_id=pad_id,
        kind="running",
        title=title or "Running pad",
        home_desk_id=desk_id,
        workbench_session_id=None,
        lesson_id=None,
        now=now,
    )
    return pad_id


def _window_summary(row: dict[str, Any]) -> dict[str, Any]:
    try:
        spec = json.loads(row.get("spec_json") or "{}")
    except (TypeError, ValueError):
        spec = {}
    try:
        view = json.loads(row.get("view_json") or "{}")
    except (TypeError, ValueError):
        view = {}
    return {
        "window_id": row["window_id"],
        "slot": int(row["slot"]),
        "pane": int(row["pane"]),
        "kind": row["kind"],
        "spec": spec,
        "view": view,
    }


def assemble_for_intent(
    connection: sqlite3.Connection,
    intent_kind: str,
    ref_id: str,
    posture: str | None = None,
    *,
    goal_id: str | None = None,
    extraction_id: str | None = None,
    source_id: str | None = None,
    span_id: str | None = None,
    title: str | None = None,
    include_reading_path: bool = False,
    now: str | None = None,
) -> dict[str, Any]:
    """Auto-materialize or focus a ready Desk strip for an intention (spec §2.5 RP5).

    - ``syllabus`` posture: ``[Primary Source | Running Pad]`` (+ optional ``reading_path`` slot).
    - ``quest`` posture: ``[Work Artifact (pad_stack) | Blocking Source]`` (+ optional ``reading_path`` slot).
    - Reuses an existing open Desk linked to the goal when present.
    - Supports ``kind = 'reading_path'`` windows (widened in migration 277).
    """

    kind_clean = str(intent_kind).strip()
    if not kind_clean:
        raise ValueError("intent_kind must be non-empty.")
    ref_clean = str(ref_id).strip()
    if not ref_clean:
        raise ValueError("ref_id must be non-empty.")

    ts = now or utc_now_iso()
    target = _resolve_intent_target(
        connection,
        kind_clean,
        ref_clean,
        goal_id=goal_id,
        extraction_id=extraction_id,
        source_id=source_id,
        span_id=span_id,
    )
    desk, reused, effective_posture = _find_or_create_desk(
        connection,
        goal_id=target["goal_id"],
        posture=posture,
        intent_kind=kind_clean,
        title=title,
        now=ts,
    )
    desk_id = str(desk["desk_id"])
    pad_title = "Work artifact" if effective_posture == "quest" else "Running pad"
    pad_id = _ensure_running_pad_id(connection, desk_id, pad_title, ts)

    open_wins = desk_store.open_windows(connection, desk_id)

    def find_window(win_kind: str, matcher: Any = None) -> dict[str, Any] | None:
        for win in open_wins:
            if win["kind"] != win_kind:
                continue
            if matcher is None or matcher(win):
                return win
        return None

    # Prepare Source window (when a source/extraction is resolved).
    source_win: dict[str, Any] | None = None
    if target["extraction_id"]:
        ext_id = str(target["extraction_id"])
        src_id = str(target["source_id"] or ext_id)
        source_win = find_window(
            "source",
            lambda w: (json.loads(w.get("spec_json") or "{}").get("content") or {}).get("extraction_id") == ext_id,
        )
        source_view: dict[str, Any] = {
            "intent_kind": kind_clean,
            "ref_id": ref_clean,
        }
        if target["span_id"]:
            source_view["span_id"] = target["span_id"]
        if target["section_id"]:
            source_view["section_id"] = target["section_id"]

        if source_win is None:
            source_win_id = f"win_{uuid.uuid4().hex[:10]}"
            source_spec = {
                "content": {
                    "kind": "source",
                    "source_id": src_id,
                    "extraction_id": ext_id,
                    "view": "render",
                }
            }
            desk_store.insert_window(
                connection,
                window_id=source_win_id,
                desk_id=desk_id,
                slot=len(open_wins),
                kind="source",
                spec=source_spec,
                view=source_view,
                now=ts,
            )
            source_win = desk_store.window(connection, source_win_id)
            assert source_win is not None
            open_wins.append(source_win)
        else:
            existing_view = json.loads(source_win.get("view_json") or "{}")
            existing_view.update(source_view)
            desk_store.update_window(
                connection,
                source_win["window_id"],
                {"view_json": json.dumps(existing_view, sort_keys=True)},
            )

    # Prepare Pad / Work Artifact window.
    pad_win = find_window("pad_stack")
    pad_view: dict[str, Any] = {
        "posture": effective_posture,
        "open_thread": ref_clean,
        "intent_kind": kind_clean,
    }
    if pad_win is None:
        pad_win_id = f"win_{uuid.uuid4().hex[:10]}"
        pad_spec = {"stack": [{"kind": "pad", "pad_id": pad_id}]}
        desk_store.insert_window(
            connection,
            window_id=pad_win_id,
            desk_id=desk_id,
            slot=len(open_wins),
            kind="pad_stack",
            spec=pad_spec,
            view=pad_view,
            now=ts,
        )
        pad_win = desk_store.window(connection, pad_win_id)
        assert pad_win is not None
        open_wins.append(pad_win)
    else:
        existing_view = json.loads(pad_win.get("view_json") or "{}")
        existing_view.update(pad_view)
        desk_store.update_window(
            connection,
            pad_win["window_id"],
            {"view_json": json.dumps(existing_view, sort_keys=True)},
        )

    # Prepare optional reading_path window when requested or when intent_kind == 'reading_path'.
    path_win: dict[str, Any] | None = None
    if include_reading_path or kind_clean == "reading_path":
        path_win = find_window("reading_path")
        path_view = {
            "mode": "rail",
            "tab": "dag" if effective_posture == "quest" else "spine",
            "lens": "upstream_blockers" if effective_posture == "quest" else "forward",
            "target_lo_id": ref_clean,
        }
        path_spec = {
            "content": {
                "kind": "reading_path",
                "goal_id": target["goal_id"],
                "target_lo_id": ref_clean,
            }
        }
        if path_win is None:
            path_win_id = f"win_{uuid.uuid4().hex[:10]}"
            desk_store.insert_window(
                connection,
                window_id=path_win_id,
                desk_id=desk_id,
                slot=len(open_wins),
                kind="reading_path",
                spec=path_spec,
                view=path_view,
                now=ts,
            )
            path_win = desk_store.window(connection, path_win_id)
            assert path_win is not None
            open_wins.append(path_win)
        else:
            desk_store.update_window(
                connection,
                path_win["window_id"],
                {
                    "spec_json": json.dumps(path_spec, sort_keys=True),
                    "view_json": json.dumps(path_view, sort_keys=True),
                },
            )

    # Order the primary slots according to posture:
    # - syllabus: [Source, Pad, (optional reading_path), ...others]
    # - quest:    [Pad (Work Artifact), Source (Blocking Source), (optional reading_path), ...others]
    if effective_posture == "quest":
        preferred = [w for w in (pad_win, source_win, path_win) if w is not None]
    else:
        preferred = [w for w in (source_win, pad_win, path_win) if w is not None]

    preferred_ids = {w["window_id"] for w in preferred}
    others = [w for w in open_wins if w["window_id"] not in preferred_ids]
    ordered = [*preferred, *others]

    for slot_idx, win in enumerate(ordered):
        desk_store.update_window(
            connection,
            win["window_id"],
            {"slot": slot_idx, "pane": 0, "active": 1},
        )

    focus_window_id = ordered[0]["window_id"] if ordered else None
    new_version = desk_store.update_desk(connection, desk_id, {"focus_window_id": focus_window_id}, ts)

    refreshed = [_window_summary(w) for w in desk_store.open_windows(connection, desk_id)]
    return {
        "desk_id": desk_id,
        "reused": reused,
        "posture": effective_posture,
        "goal_id": target["goal_id"],
        "intent_kind": kind_clean,
        "ref_id": ref_clean,
        "focus_window_id": focus_window_id,
        "desk_version": new_version,
        "windows": refreshed,
    }


__all__ = [
    "VALID_INTENT_KINDS",
    "VALID_POSTURES",
    "assemble_for_intent",
    "set_desk_posture",
    "set_goal_posture",
]
