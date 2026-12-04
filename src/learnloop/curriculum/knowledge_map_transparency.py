"""Knowledge Map Transparency projections (spec §5 KM, WB3-6).

Pure deterministic SQL / replay queries over existing mastery, attempt, certification,
check, and pad tables. Zero model calls, zero evidence/mastery/FSRS writes, safe fallbacks
when optional tables are absent.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Callable, Iterable, Mapping
from datetime import timedelta
import json
import math
import sqlite3
from typing import Any

from learnloop.clock import parse_utc, utc_now_iso
from learnloop.goals.certification import is_demonstrated_credit
from learnloop.goals.goal_certification import lo_certification
from learnloop.substrate.intervention_outcomes import is_assisted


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


def _safe_json(raw: Any, default: Any) -> Any:
    if not raw:
        return default
    if isinstance(raw, type(default)):
        return raw
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError):
        return default
    return parsed if isinstance(parsed, type(default)) else default


def _sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


#: What the caller knows of certification crossings: ``(after, lo_ids)`` -> ``{lo_id: {"demonstrated_on",
#: "attempt_id"}}``, the learning objects among ``lo_ids`` demonstrated now that were not at ``after``, each dated by
#: its certifying attempt (``reader.recap.demonstrated_since``, which replays the grading ledger as it stood then).
#: A ledger cell's ``updated_at`` moves with every later update, so it never dates a crossing. Injected by the sidecar:
#: that replay lives above this package. Without it no crossing is claimed.
CertifiedSince = Callable[[str, Iterable[str]], Mapping[str, Mapping[str, Any]]]
#: ``after`` for "ever": every crossing a learning object has had.
EVER = "1970-01-01T00:00:00Z"


def _ledger_capabilities(connection: sqlite3.Connection, vault: Any) -> Callable[[str], set[str]]:
    """``facet -> capabilities`` with the canonical demonstrated credit in the ledger now (``goals.certification``)."""

    canonical = getattr(vault, "canonical_facet_id", str)
    cells: dict[str, set[str]] = {}
    if _table_exists(connection, "facet_capability_evidence"):
        for row in _rows_as_dicts(connection,
                                  "SELECT facet_id, capability, certification_credit FROM facet_capability_evidence"):
            if is_demonstrated_credit(float(row["certification_credit"] or 0.0)):
                cells.setdefault(str(canonical(str(row["facet_id"]))), set()).add(str(row["capability"]))
    return lambda facet: cells.get(str(canonical(str(facet))), set())


def demonstrated_learning_objects(connection: sqlite3.Connection, vault: Any = None) -> set[str]:
    """The learning objects demonstrated now: ``goals.goal_certification.lo_certification`` over the ledger, so a
    recipe's capabilities, its ``any_of`` alternatives (one clears the group) and its contract modalities hold, as
    everywhere else "demonstrated" is read. An answer's score never makes it, nor a mastery mean. Without a vault (no
    recipes to certify against) nothing is."""

    if vault is None:
        return set()
    demonstrated = _ledger_capabilities(connection, vault)
    return {
        lo_id for lo_id, lo in (getattr(vault, "learning_objects", {}) or {}).items()
        if getattr(lo, "blueprints", None) and lo_certification(vault, None, lo, demonstrated=demonstrated).demonstrated
    }


def _blueprint_los(vault: Any) -> list[str]:
    return sorted(lo_id for lo_id, lo in (getattr(vault, "learning_objects", {}) or {}).items()
                  if getattr(lo, "blueprints", None))


def lo_facets(vault: Any = None) -> dict[str, set[str]]:
    """Each LO's facets from its blueprints (empty without a vault)."""

    return _lo_facets_map(vault)[0]


def _title_for(entity_id: str, vault: Any = None) -> str:
    if vault is None:
        return entity_id
    facets = getattr(vault, "evidence_facets", {}) or {}
    if entity_id in facets and getattr(facets[entity_id], "title", None):
        return str(facets[entity_id].title)
    los = getattr(vault, "learning_objects", {}) or {}
    if entity_id in los and getattr(los[entity_id], "title", None):
        return str(los[entity_id].title)
    return entity_id


def _lo_facets_map(vault: Any = None) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """Return ``(lo_to_facets, facet_to_los)`` from vault blueprints when available."""

    lo_to_facets: dict[str, set[str]] = {}
    facet_to_los: dict[str, set[str]] = {}
    if vault is None:
        return lo_to_facets, facet_to_los
    canonical = getattr(vault, "canonical_facet_id", lambda f: str(f))
    for lo_id, lo in (getattr(vault, "learning_objects", {}) or {}).items():
        for blueprint in getattr(lo, "blueprints", ()) or ():
            for recipe in getattr(blueprint, "recipes", ()) or ():
                comps = [*getattr(recipe, "all_of", ()), *getattr(recipe, "any_of", ())]
                integ = getattr(recipe, "integration", None)
                if integ is not None:
                    comps.append(integ)
                for comp in comps:
                    raw_facet = getattr(comp, "facet", None)
                    if not raw_facet:
                        continue
                    fid = str(canonical(str(raw_facet)))
                    lo_to_facets.setdefault(lo_id, set()).add(fid)
                    facet_to_los.setdefault(fid, set()).add(lo_id)
    return lo_to_facets, facet_to_los


def progress_summary(
    connection: sqlite3.Connection,
    days: int = 7,
    *,
    vault: Any = None,
    now: str | None = None,
    limit: int = 4,
    certified_since: CertifiedSince | None = None,
) -> dict[str, Any]:
    """Compute the calm top strip ``Recently Moved to ●`` items + pending cold check count.

    Moved to ● is a learning object whose certification crossed inside the window, dated by its certifying attempt
    (``certified_since``); an answer's score alone never moves anything. Pending checks are SQL over
    ``followup_tasks`` and ``check_administrations`` (zero model calls).
    """

    window = max(1, int(days))
    now_iso = now or utc_now_iso()
    now_dt = parse_utc(now_iso)
    if now_dt is None:
        raise ValueError(f"Invalid timestamp: {now_iso!r}")
    since_iso = (now_dt - timedelta(days=window)).strftime("%Y-%m-%dT%H:%M:%SZ")

    moved: dict[str, dict[str, Any]] = {}
    crossed = certified_since(since_iso, _blueprint_los(vault)) if certified_since is not None and vault else {}
    for lo_id, crossing in crossed.items():
        moved[f"lo:{lo_id}"] = {
            "id": lo_id,
            "kind": "lo",
            "title": _title_for(lo_id, vault),
            "moved_at": str(crossing["demonstrated_on"]),
            "facet_id": None,
            "learning_object_id": lo_id,
        }

    all_moved = sorted(
        moved.values(),
        key=lambda item: (item["moved_at"], item["id"]),
        reverse=True,
    )

    # 3. Pending cold check count: open followup_tasks (kind='cold_retry') + open cold check_administrations.
    pending_keys: set[str] = set()
    if _table_exists(connection, "followup_tasks"):
        for row in _rows_as_dicts(
            connection,
            """
            SELECT id, learning_object_id, selected_item_id
            FROM followup_tasks
            WHERE kind = 'cold_retry' AND status IN ('pending', 'served')
            """,
        ):
            ref = row.get("learning_object_id") or row.get("selected_item_id") or row["id"]
            pending_keys.add(f"task:{ref}")

    if _table_exists(connection, "check_administrations"):
        for row in _rows_as_dicts(
            connection,
            """
            SELECT administration_token, commitment_id, practice_item_id
            FROM check_administrations
            WHERE cold = 1 AND state = 'open'
            """,
        ):
            ref = row.get("commitment_id") or row.get("practice_item_id") or row["administration_token"]
            pending_keys.add(f"admin:{ref}")

    return {
        "since": since_iso,
        "as_of": now_iso,
        "days": window,
        "moved_to_demonstrated": all_moved[: max(0, int(limit))],
        "all_moved_count": len(all_moved),
        "pending_cold_check_count": len(pending_keys),
    }


def _attempt_rows(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    """Every attempt, oldest first, with its surprise row's posterior delta when there is one."""

    if not _table_exists(connection, "practice_attempts"):
        return []
    if _table_exists(connection, "attempt_surprise"):
        return _rows_as_dicts(
            connection,
            """
            SELECT a.id, a.learning_object_id, a.attempt_type, a.correctness, a.hints_used, a.primed,
                   a.evidence_facets_json, a.created_at, s.posterior_delta_json
            FROM practice_attempts a
            LEFT JOIN attempt_surprise s ON s.attempt_id = a.id
            ORDER BY a.created_at ASC, a.id ASC
            """,
        )
    return _rows_as_dicts(
        connection,
        """
        SELECT id, learning_object_id, attempt_type, correctness, hints_used, primed,
               evidence_facets_json, created_at, NULL AS posterior_delta_json
        FROM practice_attempts
        ORDER BY created_at ASC, id ASC
        """,
    )


def _facet_canonical_state(connection: sqlite3.Connection, facet_ids: set[str]) -> dict[str, float]:
    """The facets' current recall from ``facet_recall_state`` (returned); every facet seen there or in the capability
    ledger joins ``facet_ids``. Whether a facet is demonstrated is its learning objects' certification, not read here."""

    recall_current: dict[str, float] = {}
    if _table_exists(connection, "facet_recall_state"):
        for row in _rows_as_dicts(
            connection,
            """
            SELECT facet_id, recall_alpha, recall_beta, independent_evidence_mass
            FROM facet_recall_state
            WHERE practice_item_id IS NULL
            """,
        ):
            fid = str(row["facet_id"])
            facet_ids.add(fid)
            alpha = float(row["recall_alpha"] or 1.0)
            beta = float(row["recall_beta"] or 1.0)
            mass = float(row["independent_evidence_mass"] or 0.0)
            if mass > 0.0 and (alpha + beta) > 0.0:
                recall_current[fid] = alpha / (alpha + beta)

    if _table_exists(connection, "facet_capability_evidence"):
        for row in _rows_as_dicts(
            connection,
            "SELECT DISTINCT facet_id FROM facet_capability_evidence",
        ):
            facet_ids.add(str(row["facet_id"]))
    return recall_current


def _beta_depth(stats: list[float] | None) -> float:
    if not stats or stats[1] <= 0.0:
        return 0.0
    pos, total = stats
    # Smooth Beta(1, 1) posterior mean weighted by visibility = n / (n + 1.2)
    mean = (1.0 + pos) / (2.0 + total)
    vis = total / (total + 1.2)
    return round(mean * vis, 4)


def _delta_entry(entity_id: str, vault: Any, before: float, current: float, was_demo: bool,
                 now_demo: bool) -> dict[str, Any]:
    return {
        "id": entity_id,
        "title": _title_for(entity_id, vault),
        "before_depth": before,
        "current_depth": current,
        "delta": round(current - before, 4),
        "before_demonstrated": was_demo,
        "current_demonstrated": now_demo,
        "newly_demonstrated": now_demo and not was_demo,
    }


def delta_snapshot(
    connection: sqlite3.Connection,
    window_days: int = 7,
    *,
    vault: Any = None,
    now: str | None = None,
    certified_since: CertifiedSince | None = None,
) -> dict[str, Any]:
    """Compute before-depth at ``now - window_days`` vs. current depth per facet and LO.

    Depth is a replay/query over ``practice_attempts``, ``attempt_surprise``, ``learning_object_mastery`` and
    ``facet_recall_state``. Demonstrated is certification: an LO now by :func:`demonstrated_learning_objects`, before
    the window unless its certification crossed inside it (``certified_since``; without it no move is claimed); a
    facet when a demonstrated LO names it. Zero model calls.
    """

    window = max(1, int(window_days))
    now_iso = now or utc_now_iso()
    now_dt = parse_utc(now_iso)
    if now_dt is None:
        raise ValueError(f"Invalid timestamp: {now_iso!r}")
    cutoff_iso = (now_dt - timedelta(days=window)).strftime("%Y-%m-%dT%H:%M:%SZ")

    # -- Learning Objects ------------------------------------------------------------------------
    lo_before_depth: dict[str, float] = {}
    lo_current_depth: dict[str, float] = {}
    lo_before_demo: set[str] = set()
    lo_current_demo: set[str] = set()
    lo_ids: set[str] = set()

    attempt_rows = _attempt_rows(connection)

    # Also track per-facet replay counts for before vs current.
    facet_before_stats: dict[str, list[float]] = {}  # [pos_sum, total_count]
    facet_current_stats: dict[str, list[float]] = {}
    facet_before_demo: set[str] = set()
    facet_current_demo: set[str] = set()
    facet_ids: set[str] = set()

    # Optional trace_exercised_facets joined by attempt_id.
    trace_facets_by_attempt: dict[str, list[str]] = {}
    if _table_exists(connection, "trace_exercised_facets"):
        for row in _rows_as_dicts(
            connection,
            "SELECT attempt_id, facet_id FROM trace_exercised_facets ORDER BY created_at ASC, id ASC",
        ):
            trace_facets_by_attempt.setdefault(str(row["attempt_id"]), []).append(str(row["facet_id"]))

    lo_before_scores: dict[str, list[float]] = {}
    lo_current_scores: dict[str, list[float]] = {}

    for row in attempt_rows:
        created_at = str(row["created_at"])
        is_before = created_at <= cutoff_iso
        corr = float(row["correctness"]) if row.get("correctness") is not None else None

        lo_id = row.get("learning_object_id")
        if lo_id:
            lo_str = str(lo_id)
            lo_ids.add(lo_str)
            delta_obj = _safe_json(row.get("posterior_delta_json"), {})
            mu_after = delta_obj.get("mu_after")
            if mu_after is not None:
                val = _sigmoid(float(mu_after))
                lo_current_depth[lo_str] = val
                if is_before:
                    lo_before_depth[lo_str] = val
            elif corr is not None:
                lo_current_scores.setdefault(lo_str, []).append(corr)
                if is_before:
                    lo_before_scores.setdefault(lo_str, []).append(corr)

        # Collect facets referenced on this attempt.
        row_facets = [str(f) for f in _safe_json(row.get("evidence_facets_json"), []) if f]
        row_facets.extend(trace_facets_by_attempt.get(str(row["id"]), ()))
        for fid in sorted(set(row_facets)):
            facet_ids.add(fid)
            if corr is not None:
                cur = facet_current_stats.setdefault(fid, [0.0, 0.0])
                cur[0] += corr
                cur[1] += 1.0
                if is_before:
                    bef = facet_before_stats.setdefault(fid, [0.0, 0.0])
                    bef[0] += corr
                    bef[1] += 1.0

    # Supplement LO current depth from learning_object_mastery when present.
    if _table_exists(connection, "learning_object_mastery"):
        for row in _rows_as_dicts(
            connection,
            "SELECT learning_object_id, logit_mean, evidence_count FROM learning_object_mastery",
        ):
            lo_str = str(row["learning_object_id"])
            lo_ids.add(lo_str)
            if int(row["evidence_count"] or 0) > 0 and lo_str not in lo_current_depth:
                lo_current_depth[lo_str] = _sigmoid(float(row["logit_mean"] or 0.0))

    # Fallback LO depth from attempt scores if no surprise/mastery row existed.
    for lo_str, scores in lo_current_scores.items():
        if lo_str not in lo_current_depth and scores:
            lo_current_depth[lo_str] = sum(scores) / len(scores)
    for lo_str, scores in lo_before_scores.items():
        if lo_str not in lo_before_depth and scores:
            lo_before_depth[lo_str] = sum(scores) / len(scores)

    # Supplement facet current depth from canonical tables.
    facet_recall_current = _facet_canonical_state(connection, facet_ids)
    # Demonstrated is the LO's certification (its recipes, alternatives and capabilities), never a number here.
    lo_current_demo |= demonstrated_learning_objects(connection, vault)
    crossed = certified_since(cutoff_iso, sorted(lo_current_demo)) if certified_since is not None else {}
    lo_before_demo |= lo_current_demo - set(crossed)
    lo_ids |= lo_current_demo
    for lo_str, facets in lo_facets(vault).items():
        if lo_str in lo_current_demo:
            facet_current_demo |= facets
        if lo_str in lo_before_demo:
            facet_before_demo |= facets

    lo_entries = [
        _delta_entry(lo_str, vault, round(float(lo_before_depth.get(lo_str, 0.0)), 4),
                     round(float(lo_current_depth.get(lo_str, 0.0)), 4), lo_str in lo_before_demo,
                     lo_str in lo_current_demo)
        for lo_str in sorted(lo_ids)
    ]
    facet_entries = [
        _delta_entry(fid, vault, _beta_depth(facet_before_stats.get(fid)),
                     round(facet_recall_current[fid], 4) if fid in facet_recall_current
                     else _beta_depth(facet_current_stats.get(fid)),
                     fid in facet_before_demo, fid in facet_current_demo)
        for fid in sorted(facet_ids)
    ]

    return {
        "window_days": window,
        "as_of": now_iso,
        "before_at": cutoff_iso,
        "facets": facet_entries,
        "learning_objects": lo_entries,
    }


def _receipt_indexes(
    connection: sqlite3.Connection, target: str,
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], set[str], dict[str, dict[str, Any]], set[str]]:
    """What a receipt timeline joins its attempts to: the pad submissions (all, and by attempt), the spoken blocks,
    the check administrations by attempt, and the attempts whose trace exercised ``target``."""

    pad_subs_by_attempt: dict[str, dict[str, Any]] = {}
    all_pad_subs: list[dict[str, Any]] = []
    if _table_exists(connection, "pad_block_submissions"):
        all_pad_subs = _rows_as_dicts(
            connection,
            """
            SELECT submission_id, block_id, version_id, pad_id, submitted_as,
                   practice_item_id, attempt_id, teach_back_id, created_at
            FROM pad_block_submissions
            ORDER BY created_at ASC, submission_id ASC
            """,
        )
        for sub in all_pad_subs:
            if sub.get("attempt_id"):
                pad_subs_by_attempt[str(sub["attempt_id"])] = sub

    spoken_block_ids: set[str] = set()
    if _table_exists(connection, "pad_block_versions"):
        for row in _rows_as_dicts(
            connection,
            "SELECT DISTINCT block_id FROM pad_block_versions WHERE kind = 'spoken' AND tombstone = 0",
        ):
            spoken_block_ids.add(str(row["block_id"]))

    check_by_attempt: dict[str, dict[str, Any]] = {}
    if _table_exists(connection, "check_administrations"):
        for row in _rows_as_dicts(
            connection,
            "SELECT attempt_id, surface, cold, administration_token FROM check_administrations WHERE attempt_id IS NOT NULL",
        ):
            check_by_attempt[str(row["attempt_id"])] = row

    trace_attempt_ids: set[str] = set()
    if _table_exists(connection, "trace_exercised_facets"):
        for row in _rows_as_dicts(
            connection,
            "SELECT DISTINCT attempt_id FROM trace_exercised_facets WHERE facet_id = ?",
            (target,),
        ):
            trace_attempt_ids.add(str(row["attempt_id"]))
    return all_pad_subs, pad_subs_by_attempt, spoken_block_ids, check_by_attempt, trace_attempt_ids


def _attempt_stage(row: dict[str, Any], pad_sub: dict[str, Any] | None, is_spoken: bool) -> tuple[str, str, str]:
    """An attempt's place on the receipt timeline: its stage, symbol and label. "Demonstrated cold" is never an
    attempt's (no single answer's score makes it): it is the target's certification, its own receipt."""

    attempt_type = str(row.get("attempt_type") or "practice")
    is_teach_back = attempt_type == "teach_back" or (
        pad_sub is not None and str(pad_sub.get("submitted_as") or "") == "teach_back"
    )
    if is_teach_back:
        return "teach_back", "◈", "spoken teach-back" if is_spoken else "teach-back"
    if is_assisted(row):
        return "worked_with_help", "◌", "worked with help"
    return "attempted", "○", "attempted"


def _certification_receipt(target: str, certified_at: str, related_los: set[str]) -> dict[str, Any]:
    return {
        "receipt_id": f"rcpt_certified_{target}",
        "created_at": certified_at,
        "stage": "demonstrated_cold",
        "symbol": "●",
        "label": "demonstrated cold",
        "surface": "certification",
        "attempt_id": None,
        "practice_item_id": None,
        "learning_object_id": target if target in related_los else None,
        "correctness": None,
        "hints_used": 0,
        "spoken": False,
        "pad_id": None,
        "block_id": None,
        "teach_back_id": None,
        "deep_link": None,
    }


def _standalone_submission_receipts(
    all_pad_subs: list[dict[str, Any]],
    seen_submission_ids: set[str],
    spoken_block_ids: set[str],
    target: str,
    related_los: set[str],
    vault: Any,
) -> list[dict[str, Any]]:
    """Pad submissions with no attempt row on the timeline yet (a teach-back still being graded), when they name a
    practice item of the target."""

    target_item_ids: set[str] = set()
    if vault is not None:
        for item_id, item in (getattr(vault, "practice_items", {}) or {}).items():
            if getattr(item, "learning_object_id", None) in related_los or target in (
                getattr(item, "evidence_facets", ()) or ()
            ):
                target_item_ids.add(str(item_id))

    receipts: list[dict[str, Any]] = []
    for sub in all_pad_subs:
        sub_id = str(sub["submission_id"])
        if sub_id in seen_submission_ids:
            continue
        item_id = str(sub.get("practice_item_id") or "")
        if item_id and (item_id == target or item_id in target_item_ids):
            is_spoken = str(sub.get("block_id")) in spoken_block_ids
            is_tb = str(sub.get("submitted_as") or "") == "teach_back"
            receipts.append(
                {
                    "receipt_id": f"rcpt_padsub_{sub_id}",
                    "created_at": str(sub["created_at"]),
                    "stage": "teach_back" if is_tb else "worked_with_help",
                    "symbol": "◈" if is_tb else "◌",
                    "label": ("spoken teach-back" if is_spoken else "teach-back") if is_tb else "pad submission",
                    "surface": "pad",
                    "attempt_id": sub.get("attempt_id"),
                    "practice_item_id": item_id or None,
                    "learning_object_id": target if target in related_los else None,
                    "correctness": None,
                    "hints_used": 0,
                    "spoken": is_spoken,
                    "pad_id": sub.get("pad_id"),
                    "block_id": sub.get("block_id"),
                    "teach_back_id": sub.get("teach_back_id"),
                    "deep_link": f"learnloop://pad/{sub['pad_id']}/{sub['block_id']}",
                }
            )
    return receipts


def capability_receipts(
    connection: sqlite3.Connection,
    facet_or_lo_id: str,
    *,
    vault: Any = None,
    certified_since: CertifiedSince | None = None,
) -> dict[str, Any]:
    """Ordered capability receipt timeline for a facet or learning object (spec §5 KM).

    Shows progression such as ``worked with help`` -> ``demonstrated cold``, plus
    ``teach_back``, ``spoken`` explain-back, and originating pad block deep links. "Demonstrated cold" is a receipt
    of its own, never an attempt's label: the target LO's certification (for a facet, the first of the demonstrated
    LOs naming it), dated by its certifying attempt (``certified_since``). Zero model calls.
    """

    target = str(facet_or_lo_id).strip()
    _, facet_to_los = _lo_facets_map(vault)
    related_los = set(facet_to_los.get(target, set()))
    related_los.add(target)

    all_pad_subs, pad_subs_by_attempt, spoken_block_ids, check_by_attempt, trace_attempt_ids = _receipt_indexes(
        connection, target)

    receipts: list[dict[str, Any]] = []
    seen_attempt_ids: set[str] = set()
    seen_submission_ids: set[str] = set()

    if _table_exists(connection, "practice_attempts"):
        rows = _rows_as_dicts(
            connection,
            """
            SELECT id, practice_item_id, learning_object_id, attempt_type,
                   evidence_facets_json, correctness, hints_used, primed,
                   entry_surface, created_at
            FROM practice_attempts
            ORDER BY created_at ASC, id ASC
            """,
        )
        for row in rows:
            attempt_id = str(row["id"])
            lo_id = str(row.get("learning_object_id") or "")
            facets = [str(f) for f in _safe_json(row.get("evidence_facets_json"), []) if f]
            matches = (
                lo_id in related_los
                or target in facets
                or attempt_id in trace_attempt_ids
            )
            if not matches:
                continue

            seen_attempt_ids.add(attempt_id)
            pad_sub = pad_subs_by_attempt.get(attempt_id)
            if pad_sub is not None:
                seen_submission_ids.add(str(pad_sub["submission_id"]))
            check_row = check_by_attempt.get(attempt_id)

            hints = int(row.get("hints_used") or 0)
            corr = float(row["correctness"]) if row.get("correctness") is not None else None
            is_spoken = bool(pad_sub and str(pad_sub.get("block_id")) in spoken_block_ids)
            stage, symbol, label = _attempt_stage(row, pad_sub, is_spoken)

            surface = (
                str(check_row["surface"])
                if check_row and check_row.get("surface")
                else str(row.get("entry_surface") or "practice")
            )
            if pad_sub is not None:
                deep_link = f"learnloop://pad/{pad_sub['pad_id']}/{pad_sub['block_id']}"
            else:
                deep_link = f"learnloop://attempt/{attempt_id}"

            receipts.append(
                {
                    "receipt_id": f"rcpt_attempt_{attempt_id}",
                    "created_at": str(row["created_at"]),
                    "stage": stage,
                    "symbol": symbol,
                    "label": label,
                    "surface": surface,
                    "attempt_id": attempt_id,
                    "practice_item_id": row.get("practice_item_id"),
                    "learning_object_id": lo_id or None,
                    "correctness": corr,
                    "hints_used": hints,
                    "spoken": is_spoken,
                    "pad_id": pad_sub.get("pad_id") if pad_sub else None,
                    "block_id": pad_sub.get("block_id") if pad_sub else None,
                    "teach_back_id": pad_sub.get("teach_back_id") if pad_sub else None,
                    "deep_link": deep_link,
                }
            )

    receipts.extend(_standalone_submission_receipts(all_pad_subs, seen_submission_ids, spoken_block_ids, target,
                                                    related_los, vault))
    demonstrated = sorted(demonstrated_learning_objects(connection, vault) & related_los)
    crossings = certified_since(EVER, demonstrated) if certified_since is not None and demonstrated else {}
    if crossings:
        certified_at = min(str(crossing["demonstrated_on"]) for crossing in crossings.values())
        receipts.append(_certification_receipt(target, certified_at, related_los))

    receipts.sort(key=lambda item: (item["created_at"], item["receipt_id"]))

    return {
        "target_id": target,
        "title": _title_for(target, vault),
        "receipts": receipts,
        "has_demonstrated_cold": any(r["stage"] == "demonstrated_cold" for r in receipts),
        "has_teach_back": any(r["stage"] == "teach_back" for r in receipts),
    }


def dependency_cone(
    connection: sqlite3.Connection,
    lo_id: str,
    *,
    vault: Any = None,
) -> dict[str, Any]:
    """Compute upstream prerequisite cone and downstream unlock cone IDs for ``lo_id`` (or a facet ID).

    Pure deterministic graph traversal over vault prerequisites, concept prerequisite edges,
    ``deliverable_path_sections``, and ``section_coverage.assumes_json``. Zero model calls.
    """

    target = str(lo_id).strip()
    lo_to_facets, facet_to_los = _lo_facets_map(vault)

    # Build directed prereq -> dependent graph over LOs.
    prereqs_of: dict[str, set[str]] = {}
    unlocks_of: dict[str, set[str]] = {}

    def add_edge(prereq: str, dependent: str) -> None:
        if not prereq or not dependent or prereq == dependent:
            return
        prereqs_of.setdefault(dependent, set()).add(prereq)
        unlocks_of.setdefault(prereq, set()).add(dependent)

    if vault is not None:
        learning_objects = getattr(vault, "learning_objects", {}) or {}
        by_concept: dict[str, list[str]] = {}
        for lid, lo in learning_objects.items():
            cid = getattr(lo, "concept_id", None)
            if cid:
                by_concept.setdefault(str(cid), []).append(lid)
        for lid, lo in learning_objects.items():
            for req in getattr(lo, "prerequisites", ()) or ():
                req_str = str(req)
                if req_str in learning_objects:
                    add_edge(req_str, lid)
                for req_lo in by_concept.get(req_str, ()):
                    add_edge(req_lo, lid)
        for edge in getattr(vault, "concept_edges", ()) or ():
            if getattr(edge, "relation_type", None) != "prerequisite":
                continue
            src = str(getattr(edge, "from_concept_id", "") or "")
            dst = str(getattr(edge, "to_concept_id", "") or "")
            for src_lo in by_concept.get(src, ()):
                for dst_lo in by_concept.get(dst, ()):
                    add_edge(src_lo, dst_lo)

    if _table_exists(connection, "section_coverage"):
        cov_rows = _rows_as_dicts(
            connection,
            "SELECT learning_object_id, assumes_json FROM section_coverage WHERE learner_override IS NULL",
        )
        known_cov = {str(r["learning_object_id"]) for r in cov_rows}
        for row in cov_rows:
            lid = str(row["learning_object_id"])
            for assumed in _safe_json(row.get("assumes_json"), []):
                aid = str(assumed)
                if aid and (aid in known_cov or aid in prereqs_of or aid in unlocks_of):
                    add_edge(aid, lid)

    if _table_exists(connection, "deliverable_path_sections"):
        by_goal: dict[str, list[dict[str, Any]]] = {}
        for row in _rows_as_dicts(
            connection,
            """
            SELECT goal_id, learning_object_id, label, ordinal
            FROM deliverable_path_sections
            WHERE learner_override IS NULL AND label != 'alternate'
            ORDER BY ordinal ASC, learning_object_id ASC
            """,
        ):
            by_goal.setdefault(str(row["goal_id"]), []).append(row)
        for goal_rows in by_goal.values():
            prereqs = [r for r in goal_rows if r["label"] == "prerequisite"]
            cores = [r for r in goal_rows if r["label"] in ("core", "already_shown", "assumed")]
            for pre in prereqs:
                for core in cores:
                    if int(pre["ordinal"]) < int(core["ordinal"]):
                        add_edge(str(pre["learning_object_id"]), str(core["learning_object_id"]))

    # Seed traversal with target (and owning LOs if target is a facet ID).
    seed_los = set(facet_to_los.get(target, set()))
    seed_los.add(target)

    def _bfs(adj: dict[str, set[str]]) -> list[str]:
        visited: set[str] = set()
        queue: deque[str] = deque()
        for seed in sorted(seed_los):
            for nxt in sorted(adj.get(seed, set())):
                if nxt not in seed_los and nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)
        while queue:
            curr = queue.popleft()
            for nxt in sorted(adj.get(curr, set())):
                if nxt not in seed_los and nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)
        return sorted(visited)

    upstream_lo_ids = _bfs(prereqs_of)
    downstream_lo_ids = _bfs(unlocks_of)

    upstream_facet_ids = sorted(
        {fid for lid in upstream_lo_ids for fid in lo_to_facets.get(lid, set())} - {target}
    )
    downstream_facet_ids = sorted(
        {fid for lid in downstream_lo_ids for fid in lo_to_facets.get(lid, set())} - {target}
    )

    return {
        "target_id": target,
        "upstream_lo_ids": upstream_lo_ids,
        "downstream_lo_ids": downstream_lo_ids,
        "upstream_facet_ids": upstream_facet_ids,
        "downstream_facet_ids": downstream_facet_ids,
    }


__all__ = [
    "capability_receipts",
    "delta_snapshot",
    "dependency_cone",
    "progress_summary",
]
