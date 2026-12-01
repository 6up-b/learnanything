"""Reading Path v3 helpers: Marimo asymmetric dependency tracing (RP3) and Timeful multi-pass state (RP4).

Strictly workflow/display helpers: zero model calls, zero mastery/FSRS/evidence writes.
Works directly over a SQLite connection with optional vault enrichment and safe fallbacks
when optional tables are absent in minimal test databases.
"""
from __future__ import annotations

from collections import deque
from datetime import timedelta
import json
import math
import sqlite3
from typing import Any
import uuid

from learnloop.clock import parse_utc, utc_now_iso
from learnloop.substrate.intervention_outcomes import UNAIDED_TYPES

#: Minimum cooldown (days) between Pass 1 completion and Pass 2 unlock (spec §2.4 RP4).
PASS2_MIN_DAYS = 3

#: Minimum cold unassisted correctness to count an LO as demonstrated when facet credit is unavailable.
_COLD_PASS_THRESHOLD = 0.8
# A cold pass is an unaided production: the canonical attempt types, no hint, no prime.
_UNAIDED = tuple(sorted(UNAIDED_TYPES))
_UNAIDED_MARKS = ", ".join("?" for _ in _UNAIDED)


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


def _safe_json_list(raw: Any) -> list[Any]:
    if not raw:
        return []
    if isinstance(raw, list):
        return list(raw)
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError):
        return []
    return parsed if isinstance(parsed, list) else []


def _sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def _lo_readiness_map(
    connection: sqlite3.Connection,
    *,
    vault: Any = None,
) -> dict[str, str]:
    """Classify each known LO as 'demonstrated' | 'in_progress' | 'untested' purely from SQLite/vault."""

    status: dict[str, str] = {}

    # 1. Explicit cold unassisted passes in practice_attempts.
    if _table_exists(connection, "practice_attempts"):
        for row in _rows_as_dicts(
            connection,
            f"""
            SELECT learning_object_id,
                   MAX(CASE WHEN correctness >= ? AND COALESCE(hints_used, 0) = 0
                                 AND COALESCE(primed, 0) = 0 AND attempt_type IN ({_UNAIDED_MARKS})
                            THEN 1 ELSE 0 END) AS has_cold_pass,
                   COUNT(*) AS attempt_count
            FROM practice_attempts
            WHERE learning_object_id IS NOT NULL
            GROUP BY learning_object_id
            """,
            (_COLD_PASS_THRESHOLD, *_UNAIDED),
        ):
            lo_id = str(row["learning_object_id"])
            if int(row["has_cold_pass"] or 0) > 0:
                status[lo_id] = "demonstrated"
            elif int(row["attempt_count"] or 0) > 0:
                status.setdefault(lo_id, "in_progress")

    # 2. Facet certification credit when vault maps LOs -> facets.
    if vault is not None and _table_exists(connection, "facet_capability_evidence"):
        certified_facets: set[str] = set()
        for row in _rows_as_dicts(
            connection,
            "SELECT DISTINCT facet_id FROM facet_capability_evidence WHERE certification_credit >= 1.0",
        ):
            certified_facets.add(str(row["facet_id"]))
        learning_objects = getattr(vault, "learning_objects", {}) or {}
        for lo_id, lo in learning_objects.items():
            facets: set[str] = set()
            for blueprint in getattr(lo, "blueprints", ()) or ():
                for recipe in getattr(blueprint, "recipes", ()) or ():
                    for comp in (*getattr(recipe, "all_of", ()), *getattr(recipe, "any_of", ())):
                        facet = getattr(comp, "facet", None)
                        if facet:
                            facets.add(str(facet))
            if facets and facets.issubset(certified_facets):
                status[lo_id] = "demonstrated"

    # 3. learning_object_mastery evidence_count > 0 indicates in_progress if not already demonstrated.
    if _table_exists(connection, "learning_object_mastery"):
        for row in _rows_as_dicts(
            connection,
            "SELECT learning_object_id, logit_mean, evidence_count FROM learning_object_mastery",
        ):
            lo_id = str(row["learning_object_id"])
            if int(row["evidence_count"] or 0) > 0 and lo_id not in status:
                mean = _sigmoid(float(row["logit_mean"] or 0.0))
                status[lo_id] = "demonstrated" if mean >= 0.85 else "in_progress"

    return status


def _read_sections_set(connection: sqlite3.Connection) -> set[tuple[str, str]]:
    """Sections with observed reading progress in SQLite."""

    seen: set[tuple[str, str]] = set()
    if _table_exists(connection, "reader_section_progress"):
        for row in _rows_as_dicts(
            connection,
            """
            SELECT extraction_id, section_id
            FROM reader_section_progress
            WHERE completed_at IS NOT NULL OR COALESCE(spans_seen, 0) > 0
            """,
        ):
            seen.add((str(row["extraction_id"]), str(row["section_id"])))
    if _table_exists(connection, "reading_path_section_passes"):
        for row in _rows_as_dicts(
            connection,
            "SELECT DISTINCT extraction_id, section_id FROM reading_path_section_passes",
        ):
            seen.add((str(row["extraction_id"]), str(row["section_id"])))
    return seen


def _build_dependency_graph(
    connection: sqlite3.Connection,
    goal_id: str | None,
    *,
    vault: Any = None,
) -> tuple[
    dict[str, set[str]],
    dict[str, set[str]],
    dict[str, dict[str, Any]],
    dict[str, str],
]:
    """Build directed prereq -> dependent adjacency maps, primary sections, and LO titles.

    Returns ``(prereqs_of, unlocks_of, primary_sections, titles)`` where:
    - ``prereqs_of[lo]`` is the set of direct prerequisite LO IDs for ``lo``.
    - ``unlocks_of[lo]`` is the set of direct downstream LO IDs unlocked by ``lo``.
    - ``primary_sections[lo]`` is the standing path/coverage section metadata for ``lo``.
    - ``titles[lo]`` is a human-readable title if known.
    """

    prereqs_of: dict[str, set[str]] = {}
    unlocks_of: dict[str, set[str]] = {}
    primary_sections: dict[str, dict[str, Any]] = {}
    titles: dict[str, str] = {}

    def add_edge(prereq_lo: str, dependent_lo: str) -> None:
        if not prereq_lo or not dependent_lo or prereq_lo == dependent_lo:
            return
        prereqs_of.setdefault(dependent_lo, set()).add(prereq_lo)
        unlocks_of.setdefault(prereq_lo, set()).add(dependent_lo)

    # 1. Vault learning object prerequisites and concept prerequisite edges.
    if vault is not None:
        learning_objects = getattr(vault, "learning_objects", {}) or {}
        by_concept: dict[str, list[str]] = {}
        for lo_id, lo in learning_objects.items():
            titles[lo_id] = str(getattr(lo, "title", None) or lo_id)
            concept_id = getattr(lo, "concept_id", None)
            if concept_id:
                by_concept.setdefault(str(concept_id), []).append(lo_id)

        for lo_id, lo in learning_objects.items():
            for req in getattr(lo, "prerequisites", ()) or ():
                req_str = str(req)
                if req_str in learning_objects:
                    add_edge(req_str, lo_id)
                for req_lo in by_concept.get(req_str, ()):
                    add_edge(req_lo, lo_id)

        for edge in getattr(vault, "concept_edges", ()) or ():
            if getattr(edge, "relation_type", None) != "prerequisite":
                continue
            src_concept = str(getattr(edge, "from_concept_id", "") or "")
            dst_concept = str(getattr(edge, "to_concept_id", "") or "")
            for src_lo in by_concept.get(src_concept, ()):
                for dst_lo in by_concept.get(dst_concept, ()):
                    add_edge(src_lo, dst_lo)

    # 2. Deliverable path sections for the goal (standing judged rows).
    path_rows: list[dict[str, Any]] = []
    if _table_exists(connection, "deliverable_path_sections"):
        if goal_id:
            path_rows = _rows_as_dicts(
                connection,
                """
                SELECT learning_object_id, extraction_id, section_id, label, ordinal, reason,
                       exercise_span_id, created_at
                FROM deliverable_path_sections
                WHERE goal_id = ? AND learner_override IS NULL
                ORDER BY created_at DESC, ordinal ASC
                """,
                (goal_id,),
            )
        else:
            path_rows = _rows_as_dicts(
                connection,
                """
                SELECT learning_object_id, extraction_id, section_id, label, ordinal, reason,
                       exercise_span_id, created_at
                FROM deliverable_path_sections
                WHERE learner_override IS NULL
                ORDER BY created_at DESC, ordinal ASC
                """,
            )

    # Deduplicate to latest standing primary section per LO (preferring non-alternate rows).
    ordered_path_los: list[dict[str, Any]] = []
    seen_lo: set[str] = set()
    for row in path_rows:
        lo_id = str(row["learning_object_id"])
        if lo_id in seen_lo:
            continue
        if row["label"] == "alternate":
            continue
        seen_lo.add(lo_id)
        info = {
            "learning_object_id": lo_id,
            "extraction_id": str(row["extraction_id"]),
            "section_id": str(row["section_id"]),
            "label": str(row["label"]),
            "ordinal": int(row["ordinal"]),
            "reason": str(row["reason"] or ""),
            "exercise_span_id": row["exercise_span_id"],
        }
        primary_sections[lo_id] = info
        ordered_path_los.append(info)

    ordered_path_los.sort(key=lambda item: (item["ordinal"], item["learning_object_id"]))

    # 3. Section coverage assumes_json (if available) links assumed LOs/concepts -> covered LO.
    if _table_exists(connection, "section_coverage"):
        cov_rows = _rows_as_dicts(
            connection,
            """
            SELECT learning_object_id, extraction_id, section_id, assumes_json, treatment
            FROM section_coverage
            WHERE learner_override IS NULL
            ORDER BY created_at DESC
            """,
        )
        known_los = set(primary_sections) | set(titles) | {str(r["learning_object_id"]) for r in cov_rows}
        for row in cov_rows:
            lo_id = str(row["learning_object_id"])
            if lo_id not in primary_sections:
                primary_sections[lo_id] = {
                    "learning_object_id": lo_id,
                    "extraction_id": str(row["extraction_id"]),
                    "section_id": str(row["section_id"]),
                    "label": "core",
                    "ordinal": 9999,
                    "reason": str(row["treatment"] or ""),
                    "exercise_span_id": None,
                }
            for assumed in _safe_json_list(row["assumes_json"]):
                assumed_id = str(assumed)
                if assumed_id in known_los:
                    add_edge(assumed_id, lo_id)

    # 4. Path ordering fallback: when a goal path explicitly marks earlier LOs as 'prerequisite'
    #    and later LOs as 'core' (and no explicit edge already links them), link prerequisite -> later core.
    prereq_path_rows = [item for item in ordered_path_los if item["label"] == "prerequisite"]
    core_path_rows = [item for item in ordered_path_los if item["label"] in ("core", "already_shown", "assumed")]
    for pre in prereq_path_rows:
        for core in core_path_rows:
            if pre["ordinal"] < core["ordinal"]:
                if not prereqs_of.get(core["learning_object_id"]) or pre["learning_object_id"] not in unlocks_of:
                    add_edge(pre["learning_object_id"], core["learning_object_id"])

    # Also record already_shown rows from deliverable_path_sections as titles fallback.
    for lo_id in primary_sections:
        titles.setdefault(lo_id, lo_id)

    return prereqs_of, unlocks_of, primary_sections, titles


def dependency_trace(
    connection: sqlite3.Connection,
    goal_id: str,
    target_lo_id: str,
    *,
    vault: Any = None,
) -> dict[str, Any]:
    """Compute asymmetric upstream blockers and downstream unlocks for ``target_lo_id`` in ``goal_id`` (RP3).

    - ``upstream_blockers``: undemonstrated prerequisite LOs (with their primary sections and read flags).
    - ``upstream_satisfied``: demonstrated prerequisite LO IDs (for Quest "already demonstrated, skip" cues).
    - ``downstream_unlocks``: goal LOs / milestones unlocked once ``target_lo_id`` demonstrates.
    """

    prereqs_of, unlocks_of, primary_sections, titles = _build_dependency_graph(
        connection, goal_id, vault=vault
    )
    readiness_map = _lo_readiness_map(connection, vault=vault)
    for lo_id, sec in primary_sections.items():
        if sec.get("label") == "already_shown":
            readiness_map.setdefault(lo_id, "demonstrated")
    read_sections = _read_sections_set(connection)

    # BFS upstream from target_lo_id
    upstream_depths: dict[str, int] = {}
    queue: deque[tuple[str, int]] = deque((pre, 1) for pre in sorted(prereqs_of.get(target_lo_id, set())))
    while queue:
        lo_id, depth = queue.popleft()
        if lo_id == target_lo_id or lo_id in upstream_depths:
            continue
        upstream_depths[lo_id] = depth
        for pre in sorted(prereqs_of.get(lo_id, set())):
            if pre != target_lo_id and pre not in upstream_depths:
                queue.append((pre, depth + 1))

    # BFS downstream from target_lo_id
    downstream_depths: dict[str, int] = {}
    dqueue: deque[tuple[str, int]] = deque((dep, 1) for dep in sorted(unlocks_of.get(target_lo_id, set())))
    while dqueue:
        lo_id, depth = dqueue.popleft()
        if lo_id == target_lo_id or lo_id in downstream_depths:
            continue
        downstream_depths[lo_id] = depth
        for dep in sorted(unlocks_of.get(lo_id, set())):
            if dep != target_lo_id and dep not in downstream_depths:
                dqueue.append((dep, depth + 1))

    def _section_payload(lo_id: str) -> tuple[dict[str, Any] | None, bool]:
        sec = primary_sections.get(lo_id)
        if not sec:
            return None, False
        is_read = (sec["extraction_id"], sec["section_id"]) in read_sections
        return (
            {
                "extraction_id": sec["extraction_id"],
                "section_id": sec["section_id"],
                "label": sec["label"],
                "reason": sec["reason"],
                "exercise_span_id": sec["exercise_span_id"],
            },
            is_read,
        )

    def _sort_key(item: tuple[str, int]) -> tuple[int, int, str]:
        lo_id, depth = item
        ordinal = int(primary_sections.get(lo_id, {}).get("ordinal", 9999))
        return (ordinal, depth, lo_id)

    upstream_blockers: list[dict[str, Any]] = []
    upstream_satisfied: list[str] = []
    for lo_id, depth in sorted(upstream_depths.items(), key=_sort_key):
        rd = readiness_map.get(lo_id, "untested")
        if rd == "demonstrated":
            upstream_satisfied.append(lo_id)
            continue
        section, is_read = _section_payload(lo_id)
        upstream_blockers.append(
            {
                "learning_object_id": lo_id,
                "title": titles.get(lo_id, lo_id),
                "readiness": rd,
                "depth": depth,
                "primary_section": section,
                "read": is_read,
            }
        )

    downstream_unlocks: list[dict[str, Any]] = []
    for lo_id, depth in sorted(downstream_depths.items(), key=_sort_key):
        rd = readiness_map.get(lo_id, "untested")
        section, is_read = _section_payload(lo_id)
        label = primary_sections.get(lo_id, {}).get("label", "core")
        downstream_unlocks.append(
            {
                "learning_object_id": lo_id,
                "title": titles.get(lo_id, lo_id),
                "readiness": rd,
                "depth": depth,
                "label": label,
                "primary_section": section,
                "read": is_read,
            }
        )

    return {
        "goal_id": goal_id,
        "target_lo_id": target_lo_id,
        "upstream_blockers": upstream_blockers,
        "upstream_satisfied": upstream_satisfied,
        "downstream_unlocks": downstream_unlocks,
    }


# -- Timeful multi-pass reading paths (spec §2.4 RP4) ------------------------------------------------


def _fetch_section_passes(
    connection: sqlite3.Connection,
    extraction_id: str,
    section_id: str,
    *,
    goal_id: str | None = None,
) -> list[dict[str, Any]]:
    if not _table_exists(connection, "reading_path_section_passes"):
        return []
    if goal_id is not None:
        rows = _rows_as_dicts(
            connection,
            """
            SELECT * FROM reading_path_section_passes
            WHERE extraction_id = ? AND section_id = ? AND (goal_id = ? OR goal_id IS NULL)
            ORDER BY CASE WHEN goal_id = ? THEN 0 ELSE 1 END, pass_number ASC, updated_at DESC
            """,
            (extraction_id, section_id, goal_id, goal_id),
        )
    else:
        rows = _rows_as_dicts(
            connection,
            """
            SELECT * FROM reading_path_section_passes
            WHERE extraction_id = ? AND section_id = ?
            ORDER BY pass_number ASC, updated_at DESC
            """,
            (extraction_id, section_id),
        )
    return rows


def _find_sibling_sections_read(
    connection: sqlite3.Connection,
    extraction_id: str,
    section_id: str,
    *,
    goal_id: str | None = None,
) -> list[dict[str, str]]:
    """Find distinct sibling or downstream sections read besides ``(extraction_id, section_id)``."""

    found: dict[tuple[str, str], dict[str, str]] = {}

    def record(ext_id: str, sec_id: str, source: str) -> None:
        if (ext_id, sec_id) == (extraction_id, section_id):
            return
        key = (ext_id, sec_id)
        if key not in found:
            found[key] = {"extraction_id": ext_id, "section_id": sec_id, "source": source}

    # 1. Sibling sections in the same extraction from reader_section_progress / ends / seen_spans.
    for ext_id, sec_id in sorted(_read_sections_set(connection)):
        if ext_id == extraction_id and sec_id != section_id:
            record(ext_id, sec_id, "reader_progress")

    # 2. Other completed passes in the same extraction or same goal.
    if _table_exists(connection, "reading_path_section_passes"):
        if goal_id is not None:
            pass_rows = _rows_as_dicts(
                connection,
                """
                SELECT extraction_id, section_id
                FROM reading_path_section_passes
                WHERE completed_at IS NOT NULL
                  AND (extraction_id = ? OR goal_id = ?)
                ORDER BY completed_at DESC
                """,
                (extraction_id, goal_id),
            )
        else:
            pass_rows = _rows_as_dicts(
                connection,
                """
                SELECT extraction_id, section_id
                FROM reading_path_section_passes
                WHERE completed_at IS NOT NULL AND extraction_id = ?
                ORDER BY completed_at DESC
                """,
                (extraction_id,),
            )
        for row in pass_rows:
            record(str(row["extraction_id"]), str(row["section_id"]), "reading_path_pass")

    # 3. Downstream goal sections with reading progress (if goal_id provided and cross-book).
    if goal_id is not None and _table_exists(connection, "deliverable_path_sections"):
        read_set = _read_sections_set(connection)
        goal_secs = _rows_as_dicts(
            connection,
            """
            SELECT DISTINCT extraction_id, section_id
            FROM deliverable_path_sections
            WHERE goal_id = ? AND learner_override IS NULL
            """,
            (goal_id,),
        )
        for row in goal_secs:
            ext_id, sec_id = str(row["extraction_id"]), str(row["section_id"])
            if (ext_id, sec_id) in read_set:
                record(ext_id, sec_id, "goal_section")

    return sorted(found.values(), key=lambda item: (item["extraction_id"], item["section_id"]))


def compute_pass2_eligibility(
    connection: sqlite3.Connection,
    extraction_id: str,
    section_id: str,
    *,
    goal_id: str | None = None,
    now: str | None = None,
    min_days: int = PASS2_MIN_DAYS,
) -> dict[str, Any]:
    """Check whether Pass 2 (Contrast & Transfer) is unlocked for ``(extraction_id, section_id)``.

    Unlocked iff:
    1. Pass 1 has been completed (`completed_at` set), AND
    2. At least ``min_days`` (default 3) have elapsed since Pass 1 completion, AND
    3. At least 1 sibling or downstream section has been read.
    """

    rows = _fetch_section_passes(connection, extraction_id, section_id, goal_id=goal_id)
    pass1 = next((row for row in rows if int(row["pass_number"]) == 1), None)
    siblings = _find_sibling_sections_read(connection, extraction_id, section_id, goal_id=goal_id)

    if pass1 is None or not pass1.get("completed_at"):
        return {
            "eligible": False,
            "reason": "pass1_incomplete",
            "days_elapsed": None,
            "days_required": min_days,
            "next_pass_eligible_at": None,
            "sibling_sections_read": siblings,
        }

    completed_dt = parse_utc(str(pass1["completed_at"]))
    now_dt = parse_utc(now) if now else parse_utc(utc_now_iso())
    if completed_dt is None or now_dt is None:
        return {
            "eligible": False,
            "reason": "pass1_incomplete",
            "days_elapsed": None,
            "days_required": min_days,
            "next_pass_eligible_at": pass1.get("next_pass_eligible_at"),
            "sibling_sections_read": siblings,
        }

    days_elapsed = max(0.0, (now_dt - completed_dt).total_seconds() / 86400.0)
    eligible_dt = completed_dt + timedelta(days=min_days)
    next_eligible_iso = str(pass1.get("next_pass_eligible_at") or eligible_dt.strftime("%Y-%m-%dT%H:%M:%SZ"))

    if days_elapsed < float(min_days):
        return {
            "eligible": False,
            "reason": "waiting_cooldown",
            "days_elapsed": round(days_elapsed, 3),
            "days_required": min_days,
            "next_pass_eligible_at": next_eligible_iso,
            "sibling_sections_read": siblings,
        }

    if not siblings:
        return {
            "eligible": False,
            "reason": "needs_sibling_section",
            "days_elapsed": round(days_elapsed, 3),
            "days_required": min_days,
            "next_pass_eligible_at": next_eligible_iso,
            "sibling_sections_read": [],
        }

    return {
        "eligible": True,
        "reason": "eligible",
        "days_elapsed": round(days_elapsed, 3),
        "days_required": min_days,
        "next_pass_eligible_at": next_eligible_iso,
        "sibling_sections_read": siblings,
    }


def get_pass_state(
    connection: sqlite3.Connection,
    extraction_id: str,
    section_id: str,
    *,
    goal_id: str | None = None,
    now: str | None = None,
    min_days: int = PASS2_MIN_DAYS,
) -> dict[str, Any]:
    """Read current Timeful pass state (Pass 1 pre-questions + Pass 2 eligibility) for a section."""

    rows = _fetch_section_passes(connection, extraction_id, section_id, goal_id=goal_id)
    pass1_row = next((row for row in rows if int(row["pass_number"]) == 1), None)
    pass2_row = next((row for row in rows if int(row["pass_number"]) == 2), None)
    eligibility = compute_pass2_eligibility(
        connection, extraction_id, section_id, goal_id=goal_id, now=now, min_days=min_days
    )

    def _serialize(row: dict[str, Any] | None) -> dict[str, Any] | None:
        if row is None:
            return None
        return {
            "pass_id": row["pass_id"],
            "pass_number": int(row["pass_number"]),
            "pre_questions": _safe_json_list(row.get("pre_questions_json")),
            "completed_at": row.get("completed_at"),
            "next_pass_eligible_at": row.get("next_pass_eligible_at"),
            "created_at": row.get("created_at"),
            "updated_at": row.get("updated_at"),
        }

    pass1 = _serialize(pass1_row)
    pass2 = _serialize(pass2_row)
    current_pass = 2 if (pass2 is not None or eligibility["eligible"]) else 1

    return {
        "extraction_id": extraction_id,
        "section_id": section_id,
        "goal_id": goal_id,
        "current_pass": current_pass,
        "pass1": pass1,
        "pass2": pass2,
        "pre_questions": pass1["pre_questions"] if pass1 is not None else [],
        "pass2_eligible": bool(eligibility["eligible"]),
        "pass2_reason": eligibility["reason"],
        "days_elapsed": eligibility["days_elapsed"],
        "days_required": eligibility["days_required"],
        "next_pass_eligible_at": eligibility["next_pass_eligible_at"],
        "sibling_sections_read": eligibility["sibling_sections_read"],
    }


def record_pass1_complete(
    connection: sqlite3.Connection,
    extraction_id: str,
    section_id: str,
    *,
    goal_id: str | None = None,
    pre_questions: list[Any] | None = None,
    completed_at: str | None = None,
    min_days: int = PASS2_MIN_DAYS,
) -> dict[str, Any]:
    """Record Pass 1 completion (and optional pre-questions) in ``reading_path_section_passes``."""

    completed_iso = completed_at or utc_now_iso()
    completed_dt = parse_utc(completed_iso)
    if completed_dt is None:
        raise ValueError(f"Invalid completed_at timestamp: {completed_iso!r}")
    next_eligible_iso = (completed_dt + timedelta(days=min_days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    now_iso = utc_now_iso()
    pre_json = json.dumps(list(pre_questions), sort_keys=True) if pre_questions is not None else None

    existing = _rows_as_dicts(
        connection,
        """
        SELECT pass_id, pre_questions_json
        FROM reading_path_section_passes
        WHERE extraction_id = ? AND section_id = ? AND pass_number = 1
          AND ((goal_id = ?) OR (goal_id IS NULL AND ? IS NULL))
        ORDER BY updated_at DESC
        LIMIT 1
        """,
        (extraction_id, section_id, goal_id, goal_id),
    )

    if existing:
        pass_id = str(existing[0]["pass_id"])
        final_pre_json = pre_json if pre_json is not None else existing[0].get("pre_questions_json")
        connection.execute(
            """
            UPDATE reading_path_section_passes
            SET pre_questions_json = ?,
                completed_at = ?,
                next_pass_eligible_at = ?,
                updated_at = ?
            WHERE pass_id = ?
            """,
            (final_pre_json, completed_iso, next_eligible_iso, now_iso, pass_id),
        )
    else:
        pass_id = f"rpp_{uuid.uuid4().hex[:12]}"
        connection.execute(
            """
            INSERT INTO reading_path_section_passes (
                pass_id, extraction_id, section_id, goal_id, pass_number,
                pre_questions_json, completed_at, next_pass_eligible_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, 1, ?, ?, ?, ?, ?)
            """,
            (
                pass_id,
                extraction_id,
                section_id,
                goal_id,
                pre_json,
                completed_iso,
                next_eligible_iso,
                now_iso,
                now_iso,
            ),
        )

    return get_pass_state(
        connection,
        extraction_id,
        section_id,
        goal_id=goal_id,
        now=completed_iso,
        min_days=min_days,
    )


__all__ = [
    "PASS2_MIN_DAYS",
    "compute_pass2_eligibility",
    "dependency_trace",
    "get_pass_state",
    "record_pass1_complete",
]
