"""Companion pre-reveal hunch (DA2) & post-answer autobiographical Motivation Anchors (DA8).

- ``validate_learner_hunch`` / ``format_question_with_hunch``: optional 1-line pre-reveal
  cognitive forcing function for Companion ``c`` — strictly isolated from the blind grader.
- ``record_exchange_context``: writes ``companion_exchange_context`` atomically including
  WB3's ``learner_hunch``, ``pinned_span_ids_json``, ``recent_symbol_lookups_json``, and
  ``motivation_excerpt`` columns (respecting the table's append-only triggers).
- ``get_motivation_anchor``: strictly returns ``None`` until the vault holds the learner's answer to
  this serving (``answered_this_serving``) OR when the practice item is neither user-authored nor
  goal/Quest-linked.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Mapping, Sequence
from typing import Any

from learnloop.clock import Clock, utc_now_iso
from learnloop.db.attempt_order import LEGACY_ORDER, AttemptOrder, attempt_order_for

MAX_HUNCH_CHARS = 600
MAX_PINNED_SPANS = 20
MAX_RECENT_SYMBOLS = 12
MAX_MOTIVATION_EXCERPT_CHARS = 280
LIVE = "live"


def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    return (
        connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
            (table,),
        ).fetchone()
        is not None
    )


def validate_learner_hunch(raw: str | None) -> str | None:
    """Normalize and validate an optional 1-line pre-reveal learner hunch."""

    if raw is None:
        return None
    cleaned = " ".join(str(raw).split())
    if not cleaned:
        return None
    if len(cleaned) > MAX_HUNCH_CHARS:
        raise ValueError(f"learner_hunch must be at most {MAX_HUNCH_CHARS} characters.")
    return cleaned


def format_question_with_hunch(question_md: str, learner_hunch: str | None) -> str:
    """Attach the learner's pre-reveal hunch to the Companion prompt context (never the blind grader)."""

    hunch = validate_learner_hunch(learner_hunch)
    if not hunch:
        return question_md
    return (
        f"{question_md}\n\n"
        f"[Learner's pre-reveal hunch — address this prior intuition directly]: {hunch}"
    )


def record_exchange_context(
    repository: Any,
    *,
    question_event_id: str,
    surface: str,
    desk_id: str | None = None,
    window_spec: Mapping[str, Any] | None = None,
    pad_block_ids: Sequence[str] | None = None,
    goal_id: str | None = None,
    learner_hunch: str | None = None,
    pinned_span_ids: Sequence[str] | None = None,
    recent_symbol_lookups: Sequence[str] | None = None,
    motivation_excerpt: str | None = None,
    clock: Clock | None = None,
) -> bool:
    """Record where a companion exchange was asked plus WB3 hunch/pin/symbol/motivation context.

    Append-only: a second call for the same ``question_event_id`` is a no-op returning ``False``.
    """

    clean_hunch = validate_learner_hunch(learner_hunch)
    pins = list(dict.fromkeys(str(s).strip() for s in (pinned_span_ids or ()) if str(s).strip()))[:MAX_PINNED_SPANS]
    symbols = list(dict.fromkeys(str(s).strip() for s in (recent_symbol_lookups or ()) if str(s).strip()))[
        :MAX_RECENT_SYMBOLS
    ]
    excerpt = (
        " ".join(str(motivation_excerpt).split())[:MAX_MOTIVATION_EXCERPT_CHARS]
        if motivation_excerpt and str(motivation_excerpt).strip()
        else None
    )

    with repository.connection() as connection:
        exists = connection.execute(
            "SELECT 1 FROM companion_exchange_context WHERE question_event_id = ?",
            (str(question_event_id),),
        ).fetchone()
        if exists is not None:
            return False
        connection.execute(
            "INSERT INTO companion_exchange_context ("
            "question_event_id, desk_id, surface, window_spec_json, pad_block_ids_json, goal_id, origin, created_at, "
            "learner_hunch, pinned_span_ids_json, recent_symbol_lookups_json, motivation_excerpt"
            ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                str(question_event_id),
                desk_id,
                surface,
                json.dumps(dict(window_spec), sort_keys=True) if window_spec is not None else None,
                json.dumps(list(pad_block_ids)) if pad_block_ids is not None else None,
                goal_id,
                LIVE,
                utc_now_iso(clock),
                clean_hunch,
                json.dumps(pins) if pins else None,
                json.dumps(symbols) if symbols else None,
                excerpt,
            ),
        )
        return True


def _item_eligibility_from_vault(vault: Any | None, practice_item_id: str) -> tuple[bool, bool, str | None]:
    """Inspect optional vault metadata for user-authorship or goal/Quest linkage."""

    if vault is None or not hasattr(vault, "practice_items"):
        return False, False, None
    item = vault.practice_items.get(practice_item_id)
    if item is None:
        return False, False, None
    origin = str(getattr(item, "origin", "") or getattr(item, "source_kind", "") or "").lower()
    author = str(getattr(item, "author", "") or getattr(item, "authorship", "") or "").lower()
    user_authored = bool(
        getattr(item, "user_authored", False)
        or origin in ("learner", "user", "user_authored", "pad", "companion")
        or author in ("learner", "user")
    )
    goal_id = getattr(item, "goal_id", None) or getattr(item, "quest_id", None)
    goal_ids = getattr(item, "goal_ids", None) or ()
    goal_linked = bool(goal_id or goal_ids)
    resolved_goal = str(goal_id) if goal_id else (str(goal_ids[0]) if goal_ids else None)
    return user_authored, goal_linked, resolved_goal


#: Every serving of an item, by the identity its answer consumes: (table, identity column, time column, the attempt
#: column naming the identity it answered, extra condition). A serving at or after the answer that is not the
#: answer's own is a serving the answer does not answer; a tie in the second counts as one (it never shows early).
_SERVINGS: tuple[tuple[str, str, str, str, str], ...] = (
    ("plan_presentations", "id", "served_at", "plan_presentation_id", ""),
    ("scheduler_slate_candidates", "id", "created_at", "scheduler_candidate_id", " AND was_returned = 1"),
    ("probe_presentations", "id", "COALESCE(served_at, created_at)", "probe_presentation_id", ""),
)


def answered_this_serving(connection: sqlite3.Connection, practice_item_id: str, attempt_id: str | None, *,
                          order: AttemptOrder = LEGACY_ORDER) -> bool:
    """Whether the vault holds ``attempt_id`` as the learner's answer to the current serving of the item. The
    client's word is not enough: the anchor quotes where the question came from, so before an answer it is a hint.

    The answer: an attempt on this item (a skip is no answer), the item's newest in the ledger's ``order`` (the
    vault's, ``db.attempt_order.attempt_order_for``: occurrence time, then the application sequence or the id, never
    the database's row numbering, which an import or a copy need not keep). The serving it
    answers is bound by identity: no plan presentation, queue offer, probe presentation or inline administration of
    the item at or after the answer other than the one the attempt consumed; no protected administration of the item
    unanswered now (an open inline check, a probe presentation still selected or served); and no direct open in
    progress (an open session's checkpoint drafting this item under another retry key than the answer's)."""

    if not attempt_id or not _table_exists(connection, "practice_attempts"):
        return False
    row = connection.execute(
        "SELECT id, created_at, plan_presentation_id, scheduler_candidate_id, probe_presentation_id, submission_id "
        "FROM practice_attempts WHERE id = ? AND practice_item_id = ? AND COALESCE(attempt_type, '') <> 'skip'",
        (str(attempt_id), practice_item_id),
    ).fetchone()
    if row is None:
        return False
    answered_at, own_submission = str(row[1]), row[5]
    own = {"plan_presentation_id": row[2], "scheduler_candidate_id": row[3], "probe_presentation_id": row[4]}
    if _newer_attempt(connection, practice_item_id, (answered_at, str(row[0])), order):
        return False
    for table, identity, at, attempt_column, extra in _SERVINGS:
        if _table_exists(connection, table) and connection.execute(
            f"SELECT 1 FROM {table} WHERE practice_item_id = ? AND {at} >= ? AND {identity} IS NOT ?{extra} LIMIT 1",
            (practice_item_id, answered_at, own[attempt_column]),
        ).fetchone() is not None:
            return False
    if _table_exists(connection, "probe_presentations") and connection.execute(
        "SELECT 1 FROM probe_presentations WHERE practice_item_id = ? AND status IN ('selected', 'served') LIMIT 1",
        (practice_item_id,),
    ).fetchone() is not None:
        return False
    if _table_exists(connection, "check_administrations") and connection.execute(
        "SELECT 1 FROM check_administrations WHERE practice_item_id = ? "
        "AND (state = 'open' OR (opened_at >= ? AND attempt_id IS NOT ?)) LIMIT 1",
        (practice_item_id, answered_at, str(attempt_id)),
    ).fetchone() is not None:
        return False
    return not _drafting_elsewhere(connection, practice_item_id, own_submission)


def _newer_attempt(connection: sqlite3.Connection, practice_item_id: str, position: tuple[str, str],
                   order: AttemptOrder) -> bool:
    # Any attempt on the item after the answer in the ledger's order (a skip too: the serving moved on past it).
    before, parameters = order.before_sql(position)
    return connection.execute(
        f"SELECT 1 FROM practice_attempts WHERE practice_item_id = ? AND id <> ? AND NOT {before} LIMIT 1",
        (practice_item_id, position[1], *parameters),
    ).fetchone() is not None


def _drafting_elsewhere(connection: sqlite3.Connection, practice_item_id: str, own_submission: Any) -> bool:
    # A direct open records no presentation; its draft does: a checkpoint on this item under another retry key is
    # a serving of it still unanswered. Only an open session's: starting afresh ends the old session and leaves its
    # checkpoint behind, and a draft nobody can return to serves nothing.
    if not _table_exists(connection, "session_checkpoints"):
        return False
    for (focus_json,) in connection.execute(
        "SELECT checkpoint.focus_block_state_json FROM session_checkpoints AS checkpoint "
        "LEFT JOIN sessions AS session ON session.id = checkpoint.session_id "
        "WHERE checkpoint.current_practice_item_id = ? AND session.ended_at IS NULL", (practice_item_id,),
    ):
        try:
            focus = json.loads(focus_json or "{}")
        except (TypeError, ValueError):
            focus = {}
        practice = focus.get("practice") if isinstance(focus, dict) else None
        key = (practice.get("submissionId") or practice.get("submission_id")) if isinstance(practice, dict) else None
        if key is None or key != own_submission:
            return True
    return False


def get_motivation_anchor(
    connection: sqlite3.Connection,
    practice_item_id: str,
    *,
    attempt_id: str | None,
    vault: Any | None = None,
    is_user_authored: bool | None = None,
    is_goal_linked: bool | None = None,
) -> dict[str, Any] | None:
    """Return the optional post-answer autobiographical Motivation Anchor for an item.

    **Strict invariants (DA8):**
    1. Pre-answer: ALWAYS returns ``None`` to preserve cold blindness. "Answered" is the vault's state
       (:func:`answered_this_serving` on ``attempt_id``), never a caller's flag.
    2. Scope: ONLY returned for **user-authored** or **goal/Quest-linked** items; returns
       ``None`` for generic system-generated items with no learner authorship or goal link.
    """

    item_id = str(practice_item_id or "").strip()
    if not item_id:
        return None
    order = attempt_order_for(vault.config) if getattr(vault, "config", None) is not None else LEGACY_ORDER
    if not answered_this_serving(connection, item_id, attempt_id, order=order):
        return None

    vault_user_authored, vault_goal_linked, vault_goal_id = _item_eligibility_from_vault(vault, item_id)
    user_authored = vault_user_authored if is_user_authored is None else bool(is_user_authored)
    goal_linked = vault_goal_linked if is_goal_linked is None else bool(is_goal_linked)

    # Look up originating companion exchange context for this item.
    exchange_anchor: dict[str, Any] | None = None
    if _table_exists(connection, "companion_exchange_context") and _table_exists(connection, "question_events"):
        row = connection.execute(
            "SELECT c.question_event_id, c.desk_id, c.goal_id, c.motivation_excerpt, c.created_at, q.question_md "
            "FROM companion_exchange_context AS c "
            "INNER JOIN question_events AS q ON q.id = c.question_event_id "
            "WHERE q.practice_item_id = ? "
            "ORDER BY c.created_at DESC LIMIT 1",
            (item_id,),
        ).fetchone()
        if row is not None:
            q_id, desk_id, goal_id, motivation_excerpt, created_at, question_md = row
            if goal_id:
                goal_linked = True
            text = str(motivation_excerpt or question_md or "").strip()
            if text:
                exchange_anchor = {
                    "origin_kind": "companion_exchange",
                    "question_event_id": str(q_id),
                    "desk_id": desk_id,
                    "goal_id": goal_id or vault_goal_id,
                    "excerpt": text[:MAX_MOTIVATION_EXCERPT_CHARS],
                    "created_at": str(created_at),
                }

    # Look up originating pad block anchor if linked via pad_block_versions payload or desk goal.
    pad_anchor: dict[str, Any] | None = None
    if exchange_anchor is None and _table_exists(connection, "pad_block_anchors") and _table_exists(
        connection, "pad_block_versions"
    ):
        row = connection.execute(
            "SELECT a.block_id, a.extraction_id, a.span_id, v.body_md, v.created_at, p.home_desk_id, d.goal_id, d.title "
            "FROM pad_block_anchors AS a "
            "INNER JOIN pad_block_versions AS v ON v.block_id = a.block_id "
            "INNER JOIN pads AS p ON p.pad_id = v.pad_id "
            "LEFT JOIN desks AS d ON d.desk_id = p.home_desk_id "
            "WHERE a.action = 'link' AND v.tombstone = 0 AND v.payload_json LIKE ? "
            "ORDER BY v.created_at DESC LIMIT 1",
            (f"%{item_id}%",),
        ).fetchone()
        if row is not None:
            block_id, extraction_id, span_id, body_md, created_at, desk_id, desk_goal_id, desk_title = row
            if desk_goal_id:
                goal_linked = True
            excerpt = " ".join(str(body_md or "").split())[:MAX_MOTIVATION_EXCERPT_CHARS]
            if excerpt:
                pad_anchor = {
                    "origin_kind": "pad_block_anchor",
                    "block_id": str(block_id),
                    "extraction_id": extraction_id,
                    "span_id": span_id,
                    "desk_id": desk_id,
                    "desk_title": desk_title,
                    "goal_id": desk_goal_id or vault_goal_id,
                    "excerpt": excerpt,
                    "created_at": str(created_at),
                }

    # Enforce strict scope: must be user-authored or goal/Quest-linked!
    if not (user_authored or goal_linked):
        return None

    chosen = exchange_anchor or pad_anchor
    if chosen is None:
        return {
            "practice_item_id": item_id,
            "toggle_label": "why I saved this ▸",
            "collapsed_by_default": True,
            "origin_kind": "goal_link" if goal_linked else "user_authored",
            "goal_id": vault_goal_id,
            "desk_id": None,
            "excerpt": None,
            "origin_summary": (
                f"Origin: linked to your goal ({vault_goal_id})."
                if (goal_linked and vault_goal_id)
                else "Origin: saved from your own notes."
            ),
            "created_at": None,
        }

    when = str(chosen["created_at"])[:10] if chosen.get("created_at") else "an earlier session"
    if chosen["origin_kind"] == "companion_exchange":
        summary = f"Origin: you asked this on {when} — “{chosen['excerpt']}”"
    else:
        where = f" in {chosen['desk_title']}" if chosen.get("desk_title") else ""
        summary = f"Origin: anchored from your pad on {when}{where} — “{chosen['excerpt']}”"

    return {
        "practice_item_id": item_id,
        "toggle_label": "why I saved this ▸",
        "collapsed_by_default": True,
        "origin_kind": chosen["origin_kind"],
        "goal_id": chosen.get("goal_id"),
        "desk_id": chosen.get("desk_id"),
        "extraction_id": chosen.get("extraction_id"),
        "span_id": chosen.get("span_id"),
        "excerpt": chosen.get("excerpt"),
        "origin_summary": summary,
        "created_at": chosen.get("created_at"),
    }


__all__ = [
    "MAX_HUNCH_CHARS",
    "MAX_MOTIVATION_EXCERPT_CHARS",
    "MAX_PINNED_SPANS",
    "MAX_RECENT_SYMBOLS",
    "format_question_with_hunch",
    "get_motivation_anchor",
    "record_exchange_context",
    "validate_learner_hunch",
]
