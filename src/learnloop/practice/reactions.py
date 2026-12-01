"""1-tap Metacognitive Friction Chips on attempts (``attempt_reactions``, WB3 DA7).

- Append-only ``attempt_reactions`` (``RAW_LEDGER``, migration 277):
  ``parroting | fuzzy_why | wall_of_text | already_solid``.
- Rendered in plain words for ``TE0`` / Teacher / Companion LLM context
  (e.g., ``"answered right, marked: parroting"``).
- ``parroting`` and ``fuzzy_why`` offer a 1-click return bridge to the item's anchored
  source passage + Companion ``c``.
- **CRITICAL INVARIANT:** Never touches FSRS math, mastery, certification, or blind grader!
"""

from __future__ import annotations

import sqlite3
import uuid
from collections.abc import Mapping, Sequence
from typing import Any

from learnloop.clock import Clock, utc_now_iso

VALID_REACTIONS: tuple[str, ...] = ("parroting", "fuzzy_why", "wall_of_text", "already_solid")
RETURN_BRIDGE_REACTIONS: frozenset[str] = frozenset({"parroting", "fuzzy_why"})
REACTION_LABELS: dict[str, str] = {
    "parroting": "parroting",
    "fuzzy_why": "fuzzy why",
    "wall_of_text": "wall of text",
    "already_solid": "already solid",
}


def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    return (
        connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
            (table,),
        ).fetchone()
        is not None
    )


def lookup_return_bridge(
    connection: sqlite3.Connection,
    attempt_id: str,
) -> dict[str, Any] | None:
    """Resolve the 1-click return bridge (anchored source passage + active desk + ``c``) for an attempt."""

    practice_item_id: str | None = None
    learning_object_id: str | None = None
    if _table_exists(connection, "practice_attempts"):
        row = connection.execute(
            "SELECT practice_item_id, learning_object_id FROM practice_attempts WHERE id = ?",
            (attempt_id,),
        ).fetchone()
        if row is not None:
            practice_item_id = str(row[0]) if row[0] else None
            learning_object_id = str(row[1]) if row[1] else None

    extraction_id: str | None = None
    span_id: str | None = None

    # 1. Check question_event_spans linked via question_events on this attempt/item.
    if _table_exists(connection, "question_events") and _table_exists(connection, "question_event_spans"):
        if practice_item_id:
            row = connection.execute(
                "SELECT s.extraction_id, s.span_id FROM question_event_spans AS s "
                "INNER JOIN question_events AS q ON q.id = s.question_event_id "
                "WHERE (q.attempt_id = ? OR q.practice_item_id = ?) AND s.span_id IS NOT NULL "
                "ORDER BY q.created_at DESC LIMIT 1",
                (attempt_id, practice_item_id),
            ).fetchone()
            if row is not None:
                extraction_id, span_id = str(row[0]), str(row[1])

    # 2. Fall back to question_event_spans by learning_object_id.
    if extraction_id is None and learning_object_id and _table_exists(connection, "question_event_spans"):
        row = connection.execute(
            "SELECT extraction_id, span_id FROM question_event_spans "
            "WHERE learning_object_id = ? AND span_id IS NOT NULL LIMIT 1",
            (learning_object_id,),
        ).fetchone()
        if row is not None:
            extraction_id, span_id = str(row[0]), str(row[1])

    # 3. Fall back to latest pad_block_anchors link.
    if extraction_id is None and _table_exists(connection, "pad_block_anchors"):
        row = connection.execute(
            "SELECT extraction_id, span_id FROM pad_block_anchors "
            "WHERE action = 'link' AND span_id IS NOT NULL ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
        if row is not None:
            extraction_id, span_id = str(row[0]), str(row[1])

    desk_id: str | None = None
    if _table_exists(connection, "desks"):
        desk_row = connection.execute(
            "SELECT desk_id FROM desks WHERE archived_at IS NULL ORDER BY updated_at DESC LIMIT 1"
        ).fetchone()
        if desk_row is not None:
            desk_id = str(desk_row[0])

    if extraction_id is None and desk_id is None:
        return None

    return {
        "available": True,
        "label": "Return to passage + c",
        "extraction_id": extraction_id,
        "span_id": span_id,
        "desk_id": desk_id,
        "open_companion": True,
        "deep_link": (
            f"learnloop://source/{extraction_id}/{span_id}?companion=1"
            if (extraction_id and span_id)
            else (f"learnloop://desk/{desk_id}?companion=1" if desk_id else None)
        ),
    }


def record_attempt_reaction(
    connection: sqlite3.Connection,
    attempt_id: str,
    reaction: str,
    *,
    clock: Clock | None = None,
) -> dict[str, Any]:
    """Append a 1-tap metacognitive friction reaction onto ``attempt_reactions``.

    Strictly Tier-2 learner metadata: never mutates FSRS, mastery, certification, or grading.
    """

    clean_attempt_id = str(attempt_id or "").strip()
    if not clean_attempt_id:
        raise ValueError("attempt_id must not be empty.")
    if reaction not in VALID_REACTIONS:
        raise ValueError(f"Invalid reaction {reaction!r}; expected one of {VALID_REACTIONS}")

    reaction_id = f"react_{uuid.uuid4().hex[:16]}"
    created_at = utc_now_iso(clock)
    connection.execute(
        "INSERT INTO attempt_reactions (reaction_id, attempt_id, reaction, created_at) "
        "VALUES (?, ?, ?, ?)",
        (reaction_id, clean_attempt_id, reaction, created_at),
    )

    bridge = (
        lookup_return_bridge(connection, clean_attempt_id)
        if reaction in RETURN_BRIDGE_REACTIONS
        else None
    )
    return {
        "reaction_id": reaction_id,
        "attempt_id": clean_attempt_id,
        "reaction": reaction,
        "label": REACTION_LABELS[reaction],
        "created_at": created_at,
        "return_bridge": bridge,
        "affects_fsrs": False,
        "affects_blind_grader": False,
    }


def reactions_for_attempt(connection: sqlite3.Connection, attempt_id: str) -> list[dict[str, Any]]:
    """Return recorded reactions for ``attempt_id`` in chronological order."""

    if not _table_exists(connection, "attempt_reactions"):
        return []
    rows = connection.execute(
        "SELECT reaction_id, attempt_id, reaction, created_at "
        "FROM attempt_reactions WHERE attempt_id = ? ORDER BY created_at ASC, rowid ASC",
        (attempt_id,),
    ).fetchall()
    return [
        {
            "reaction_id": str(row[0]),
            "attempt_id": str(row[1]),
            "reaction": str(row[2]),
            "label": REACTION_LABELS.get(str(row[2]), str(row[2])),
            "created_at": str(row[3]),
        }
        for row in rows
    ]


def format_reactions_for_llm_context(
    reactions: Sequence[str | Mapping[str, Any]],
    *,
    attempt_correctness: float | None = None,
) -> str:
    """Render attempt reactions in plain words for ``TE0`` / Teacher / Companion LLM context.

    Never emits numeric FSRS weights or grading instructions; strictly descriptive learner
    metacognition (e.g., ``"answered right, marked: parroting"``).
    """

    labels: list[str] = []
    seen: set[str] = set()
    for item in reactions:
        code = str(item["reaction"]) if isinstance(item, Mapping) else str(item)
        if code not in REACTION_LABELS or code in seen:
            continue
        seen.add(code)
        labels.append(REACTION_LABELS[code])
    if not labels:
        return ""
    joined = ", ".join(labels)
    if attempt_correctness is None:
        return f"learner marked: {joined}"
    outcome = "answered right" if float(attempt_correctness) >= 0.8 else "missed"
    return f"{outcome}, marked: {joined}"


__all__ = [
    "REACTION_LABELS",
    "RETURN_BRIDGE_REACTIONS",
    "VALID_REACTIONS",
    "format_reactions_for_llm_context",
    "lookup_return_bridge",
    "reactions_for_attempt",
    "record_attempt_reaction",
]
