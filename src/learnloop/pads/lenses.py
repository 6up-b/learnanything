"""Thinking Move ``/lens`` journeys & *ThinkFlow* pattern extractor (WB3 WC6, spec §4.6).

- Built-in study lenses: ``/dissect-proof`` and ``/paper-to-code``.
- Personal / extracted lenses persisted in ``pad_lenses`` (migration 277).
- Zero-LLM *ThinkFlow* repeated-sequence detector (``detect_repeated_patterns``) notices when a learner
  repeats the same 3+ heading/block label sequence across >= 3 distinct pads and suggests saving it as a personal lens.
"""
from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from typing import Any

from learnloop.clock import utc_now_iso
from learnloop.db.stores import pad_reads as reads
from learnloop.desks.protocol import OpRefused
from learnloop.ids import new_ulid

BUILTIN_LENSES: tuple[dict[str, Any], ...] = (
    {
        "lens_id": "builtin_dissect_proof",
        "slug": "dissect-proof",
        "title": "Dissect Proof",
        "origin": "builtin",
        "stages": [
            {
                "stage_id": "assumptions",
                "label": "1. Assumptions & Regime",
                "kind": "text",
                "prompt": "## Assumptions & Regime\n",
            },
            {
                "stage_id": "concrete_case",
                "label": "2. Smallest Concrete Case",
                "kind": "cell",
                "prompt": "# Smallest concrete case / numerical sanity check\n",
            },
            {
                "stage_id": "core_move",
                "label": "3. Core Move in 1 Sentence",
                "kind": "text",
                "prompt": "## Core Move\n",
            },
        ],
    },
    {
        "lens_id": "builtin_paper_to_code",
        "slug": "paper-to-code",
        "title": "Paper to Code",
        "origin": "builtin",
        "stages": [
            {
                "stage_id": "inputs_shapes",
                "label": "1. Inputs & Shapes",
                "kind": "text",
                "prompt": "## Inputs & Shapes\n",
            },
            {
                "stage_id": "equations",
                "label": "2. Equations",
                "kind": "text",
                "prompt": "## Equations\n",
            },
            {
                "stage_id": "sanity_check",
                "label": "3. Numerical Sanity Check",
                "kind": "cell",
                "prompt": "# Numerical sanity check on a toy input\n",
            },
            {
                "stage_id": "failure_modes",
                "label": "4. Known Failure Modes",
                "kind": "text",
                "prompt": "## Known Failure Modes\n",
            },
        ],
    },
)

_SLUG_RE = re.compile(r"[^a-z0-9-]+")
_HEADING_RE = re.compile(r"^\s*#{1,6}\s+(.+?)\s*$")
_BOLD_PREFIX_RE = re.compile(r"^\s*\*\*([^*]{2,48})\*\*\s*:?")
_COLON_PREFIX_RE = re.compile(r"^\s*(?:\d+[.)]\s*)?([A-Za-z][A-Za-z0-9 /&_-]{1,40})\s*:")
_NUM_PREFIX_RE = re.compile(r"^\s*\d+[.)]\s+")


def normalize_slug(raw: str) -> str:
    cleaned = str(raw or "").strip().lstrip("/").lower().replace("_", "-").replace(" ", "-")
    cleaned = _SLUG_RE.sub("-", cleaned).strip("-")
    cleaned = re.sub(r"-{2,}", "-", cleaned)
    if not cleaned:
        raise OpRefused("invalid_slug", "Give the lens a short name such as 'my-proof-check'.")
    return cleaned


def _row_to_lens(row: Sequence[Any]) -> dict[str, Any]:
    return {
        "lens_id": str(row[0]),
        "slug": str(row[1]),
        "title": str(row[2]),
        "origin": str(row[3]),
        "stages": json.loads(row[4] or "[]"),
        "created_at": str(row[5]),
        "archived_at": row[6],
    }


def list_lenses(repository: Any, *, include_archived: bool = False) -> list[dict[str, Any]]:
    """Return built-in lenses merged with persisted ``pad_lenses`` rows."""

    by_slug: dict[str, dict[str, Any]] = {
        lens["slug"]: {**lens, "stages": [dict(s) for s in lens["stages"]], "created_at": None, "archived_at": None}
        for lens in BUILTIN_LENSES
    }
    with repository.connection() as connection:
        sql = "SELECT lens_id, slug, title, origin, stages_json, created_at, archived_at FROM pad_lenses"
        if not include_archived:
            sql += " WHERE archived_at IS NULL"
        sql += " ORDER BY created_at, slug"
        for row in connection.execute(sql).fetchall():
            item = _row_to_lens(row)
            by_slug[item["slug"]] = item
    return list(by_slug.values())


def save_lens(
    repository: Any,
    *,
    slug: str,
    title: str,
    stages: list[Mapping[str, Any]],
    origin: str = "learner",
    lens_id: str | None = None,
    clock: Any = None,
) -> dict[str, Any]:
    """Create or update a personal / extracted lens in ``pad_lenses``."""

    norm_slug = normalize_slug(slug)
    clean_title = str(title or "").strip() or norm_slug.replace("-", " ").title()
    if origin not in ("builtin", "extracted", "learner"):
        raise OpRefused("invalid_origin", f"Unknown lens origin: {origin!r}.")
    if not stages:
        raise OpRefused("empty_stages", "A lens must contain at least one stage.")
    norm_stages: list[dict[str, Any]] = []
    for idx, stage in enumerate(stages):
        label = str(stage.get("label") or "").strip()
        if not label:
            raise OpRefused("empty_stage_label", "Every lens stage needs a label.")
        stage_id = str(stage.get("stage_id") or f"s{idx + 1}")
        kind = str(stage.get("kind") or "text")
        prompt = str(stage.get("prompt") or f"## {label}\n")
        norm_stages.append({"stage_id": stage_id, "label": label, "kind": kind, "prompt": prompt})

    now = utc_now_iso(clock)
    stages_json = json.dumps(norm_stages, sort_keys=True, ensure_ascii=False)
    with repository.atomic():
        connection = repository.connection()
        existing = connection.execute(
            "SELECT lens_id, created_at FROM pad_lenses WHERE slug = ?",
            (norm_slug,),
        ).fetchone()
        if existing is not None:
            lid = str(existing[0])
            created_at = str(existing[1])
            connection.execute(
                "UPDATE pad_lenses SET title = ?, origin = ?, stages_json = ?, archived_at = NULL WHERE lens_id = ?",
                (clean_title, origin, stages_json, lid),
            )
        else:
            lid = lens_id or new_ulid()
            created_at = now
            connection.execute(
                "INSERT INTO pad_lenses (lens_id, slug, title, origin, stages_json, created_at, archived_at) "
                "VALUES (?, ?, ?, ?, ?, ?, NULL)",
                (lid, norm_slug, clean_title, origin, stages_json, created_at),
            )
    return {
        "lens_id": lid,
        "slug": norm_slug,
        "title": clean_title,
        "origin": origin,
        "stages": norm_stages,
        "created_at": created_at,
        "archived_at": None,
    }


def _extract_block_label(head: Mapping[str, Any]) -> tuple[str, str] | None:
    """Extract a normalized structural label ``(canonical_key, display_label)`` from one block."""

    payload = head.get("payload") or {}
    explicit = payload.get("stage_label") or payload.get("heading") or payload.get("lens_stage")
    if isinstance(explicit, str) and explicit.strip():
        display = _NUM_PREFIX_RE.sub("", explicit.strip()).strip()
        key = " ".join(display.lower().split())
        return (key, display) if key else None

    body = str(head.get("body_md") or "").strip()
    if not body:
        return None
    first = body.splitlines()[0].strip()
    for regex in (_HEADING_RE, _BOLD_PREFIX_RE, _COLON_PREFIX_RE):
        match = regex.match(first)
        if match:
            display = _NUM_PREFIX_RE.sub("", match.group(1).strip()).strip(" :-")
            key = " ".join(display.lower().split())
            if key and len(key) >= 2:
                return (key, display)
    return None


def detect_repeated_patterns(
    repository: Any,
    *,
    min_pads: int = 3,
    min_length: int = 3,
    max_length: int = 6,
) -> list[dict[str, Any]]:
    """Zero-LLM *ThinkFlow* detector: find repeated contiguous 3+ heading/stage sequences across >= ``min_pads`` pads."""

    existing_lenses = list_lenses(repository)
    known_sequences: set[tuple[str, ...]] = set()
    for lens in existing_lenses:
        seq = tuple(
            " ".join(_NUM_PREFIX_RE.sub("", str(stage.get("label") or "")).lower().split())
            for stage in lens.get("stages") or []
            if stage.get("label")
        )
        if seq:
            known_sequences.add(seq)

    pad_sequences: dict[str, list[tuple[str, str]]] = {}
    with repository.connection() as connection:
        pad_rows = connection.execute(
            "SELECT pad_id FROM pads WHERE archived_at IS NULL ORDER BY created_at, pad_id"
        ).fetchall()
        for (pad_id,) in pad_rows:
            labels: list[tuple[str, str]] = []
            for head in reads.heads(connection, str(pad_id)):
                if head["tombstone"] or head["kind"] in ("lifted", "source_quote", "source_piece"):
                    continue
                extracted = _extract_block_label(head)
                if extracted is not None:
                    # Collapse consecutive identical labels inside one pad
                    if not labels or labels[-1][0] != extracted[0]:
                        labels.append(extracted)
            if len(labels) >= min_length:
                pad_sequences[str(pad_id)] = labels

    # Count distinct pads containing each contiguous subsequence of length [min_length..max_length]
    occurrences: dict[tuple[str, ...], dict[str, Any]] = {}
    for pad_id, seq in pad_sequences.items():
        keys = [k for k, _ in seq]
        displays = [d for _, d in seq]
        seen_in_pad: set[tuple[str, ...]] = set()
        upper = min(max_length, len(keys))
        for length in range(min_length, upper + 1):
            for start in range(0, len(keys) - length + 1):
                sub = tuple(keys[start:start + length])
                if sub in seen_in_pad or sub in known_sequences:
                    continue
                seen_in_pad.add(sub)
                bucket = occurrences.setdefault(sub, {"pad_ids": [], "labels": displays[start:start + length]})
                bucket["pad_ids"].append(pad_id)

    candidates = [
        (sub, info)
        for sub, info in occurrences.items()
        if len(info["pad_ids"]) >= min_pads
    ]
    # Prefer longer sequences, then higher pad counts, then deterministic lexicographic order
    candidates.sort(key=lambda item: (-len(item[0]), -len(item[1]["pad_ids"]), item[0]))

    # Prune sub-sequences strictly covered by a longer selected sequence on the exact same (or superset) pads
    selected: list[tuple[tuple[str, ...], dict[str, Any]]] = []
    for sub, info in candidates:
        pad_set = set(info["pad_ids"])
        sub_str = "\x00".join(sub)
        covered = False
        for chosen_sub, chosen_info in selected:
            if len(chosen_sub) > len(sub) and sub_str in "\x00".join(chosen_sub):
                if pad_set.issubset(set(chosen_info["pad_ids"])):
                    covered = True
                    break
        if not covered:
            selected.append((sub, info))

    results: list[dict[str, Any]] = []
    for sub, info in selected:
        labels = list(info["labels"])
        slug_base = normalize_slug("-".join(sub[:3]))
        title = " → ".join(labels)
        stages = [
            {
                "stage_id": f"s{idx + 1}",
                "label": label,
                "kind": "text",
                "prompt": f"## {label}\n",
            }
            for idx, label in enumerate(labels)
        ]
        results.append({
            "pattern_key": list(sub),
            "suggested_slug": f"my-{slug_base}"[:48].strip("-"),
            "suggested_title": title,
            "labels": labels,
            "stages": stages,
            "pad_ids": list(info["pad_ids"]),
            "pad_count": len(info["pad_ids"]),
        })
    return results


__all__ = [
    "BUILTIN_LENSES",
    "detect_repeated_patterns",
    "list_lenses",
    "normalize_slug",
    "save_lens",
]
