"""In-text flow scaffolds: PaperWeaver bridges, Scim facets, Fluid peeks & CiteSee badges (WB3 FI2–FI4).

All cached scaffolds are stored as append-only ``RECEIPT`` rows in
``source_section_scaffolds`` (migration 277) keyed by
``(extraction_id, section_id, kind, fingerprint)``.

Standing invariants (spec_reader_workbench_v3_and_daily_adherence.md §1, §3.2–§3.4, §7):
- Replay deterministic (L5): deterministic offline fallbacks require zero model
  calls; cached LLM receipts replay from SQLite without re-calling models.
- Strictly veil-aware: while an inline cold check is open (``check_veil_sets``),
  no veiled span excerpt, LO bridge reference, or Fluid peek reveals protected
  material.
- Zero mastery mutation: all outputs are display/reading-flow scaffolds only.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from learnloop.clock import Clock, utc_now_iso
from learnloop.goals.goal_certification import lo_certification
from learnloop.ids import new_ulid
from learnloop.reader.formula_dag import (
    VEILED_GLOSS_PLACEHOLDER,
    VeilProtection,
    active_veil_protection,
    compute_section_content_hash,
)

SKIM_FACET_KINDS: tuple[str, ...] = (
    "definition",
    "core_claim",
    "assumption",
    "limit_or_counterexample",
)

PROVENANCE_DOTS: dict[str, str] = {
    "demonstrated": "●",
    "in_progress": "◌",
    "unread": "○",
}

_FACET_PATTERNS: dict[str, tuple[re.Pattern[str], ...]] = {
    "definition": (
        re.compile(r"\b(?:definition|we\s+define|is\s+defined\s+as|denote[sd]?|let\s+.+\s+denote)\b", re.IGNORECASE),
        re.compile(r"\b(?:stands\s+for|called\s+the|known\s+as\s+the|refers\s+to)\b", re.IGNORECASE),
    ),
    "core_claim": (
        re.compile(
            r"\b(?:theorem|proposition|lemma|corollary|main\s+result|we\s+(?:show|prove|establish)|"
            r"therefore|thus|it\s+follows\s+that|implies\s+that|yields)\b",
            re.IGNORECASE,
        ),
    ),
    "assumption": (
        re.compile(
            r"\b(?:assume|assuming|suppose|given\s+that|under\s+the\s+(?:assumption|condition)|"
            r"provided\s+that|requires?\s+that|if\s+and\s+only\s+if|hypothesis)\b",
            re.IGNORECASE,
        ),
    ),
    "limit_or_counterexample": (
        re.compile(
            r"\b(?:however|counterexample|limitation|caveat|fails?\s+when|breaks?\s+down|"
            r"does\s+not\s+hold|cannot\s+be|edge\s+case|in\s+general\s+.*not|warning)\b",
            re.IGNORECASE,
        ),
    ),
}

_CROSS_REF_RE = re.compile(
    r"\b(?P<label>(?:Theorem|Lemma|Proposition|Definition|Corollary|Section|Chapter|Equation|Eq\.?)\s+"
    r"(?:\(\s*[0-9]+(?:\.[0-9]+)*\s*\)|[0-9]+(?:\.[0-9]+)*))"
    r"|(?P<sec>§\s*[0-9]+(?:\.[0-9]+)*)"
    r"|(?P<cite>\[[A-Z][A-Za-z\-]+(?:\s+(?:et\s+al\.?|&|and)\s+[A-Z][A-Za-z\-]+)?(?:,?\s*[12][0-9]{3}[a-z]?)\])",
    re.IGNORECASE,
)

_STOPWORDS = frozenset({
    "the", "and", "for", "with", "that", "this", "from", "into", "over", "under", "using",
    "where", "when", "which", "then", "than", "each", "some", "have", "been", "being", "will",
    "are", "was", "were", "can", "may", "also", "such", "more", "only", "both", "very", "most",
})


def _span_dict(span: Any) -> dict[str, Any]:
    if isinstance(span, Mapping):
        return {
            "span_id": str(span.get("span_id") or ""),
            "text": str(span.get("text") or span.get("markdown") or ""),
            "block_type": str(span.get("block_type") or "Text"),
            "section_path": list(span.get("section_path") or ()),
            "learning_object_id": span.get("learning_object_id") or span.get("lo_id"),
        }
    return {
        "span_id": str(getattr(span, "span_id", "")),
        "text": str(getattr(span, "text", "") or ""),
        "block_type": str(getattr(span, "block_type", "Text") or "Text"),
        "section_path": list(getattr(span, "section_path", ()) or ()),
        "learning_object_id": getattr(span, "learning_object_id", None),
    }


def _spans_for_section(repository: Any, extraction_id: str, section_id: str) -> list[dict[str, Any]]:
    ir = repository.load_document_ir(extraction_id)
    if ir is None:
        return []
    ordered = sorted(ir.blocks, key=lambda b: b.ordinal)
    unit = next((u for u in (ir.units or ()) if u.unit_id == section_id), None)
    if unit is not None and unit.span_ids:
        wanted = set(unit.span_ids)
        selected = [b for b in ordered if b.span_id in wanted]
    elif section_id in ("__all__", "*"):
        selected = ordered
    else:
        selected = [b for b in ordered if section_id in (b.section_path or ())]
        if not selected:
            selected = ordered
    return [_span_dict(b) for b in selected]


def _load_cached_scaffold(
    repository: Any,
    extraction_id: str,
    section_id: str,
    kind: str,
    fingerprint: str,
) -> dict[str, Any] | None:
    with repository.connection() as connection:
        row = connection.execute(
            "SELECT scaffold_id, payload_json, judgment_ref, created_at "
            "FROM source_section_scaffolds "
            "WHERE extraction_id = ? AND section_id = ? AND kind = ? AND fingerprint = ? "
            "ORDER BY created_at DESC LIMIT 1",
            (extraction_id, section_id, kind, fingerprint),
        ).fetchone()
    if row is None:
        return None
    return {
        "scaffold_id": str(row[0]),
        "payload": json.loads(row[1]),
        "judgment_ref": row[2],
        "created_at": str(row[3]),
    }


def _save_scaffold(
    repository: Any,
    extraction_id: str,
    section_id: str,
    kind: str,
    fingerprint: str,
    payload: Mapping[str, Any],
    *,
    judgment_ref: str | None = None,
    clock: Clock | None = None,
) -> dict[str, Any]:
    scaffold_id = f"scf_{new_ulid()}"
    now = utc_now_iso(clock)
    with repository.connection() as connection:
        connection.execute(
            "INSERT INTO source_section_scaffolds ("
            "scaffold_id, extraction_id, section_id, kind, fingerprint, payload_json, judgment_ref, created_at"
            ") VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                scaffold_id,
                extraction_id,
                section_id,
                kind,
                fingerprint,
                json.dumps(dict(payload), sort_keys=True),
                judgment_ref,
                now,
            ),
        )
    return {
        "scaffold_id": scaffold_id,
        "payload": dict(payload),
        "judgment_ref": judgment_ref,
        "created_at": now,
    }


def _keywords(text: str) -> set[str]:
    tokens = re.findall(r"[a-zA-Z]{3,}", text.lower())
    return {tok for tok in tokens if tok not in _STOPWORDS}


def _demonstrated_los_from_vault(vault: Any, repository: Any) -> list[dict[str, Any]]:
    if vault is None:
        return []

    out: list[dict[str, Any]] = []
    los = getattr(vault, "learning_objects", None) or {}
    items = los.values() if isinstance(los, Mapping) else los
    for lo in items:
        try:
            cert = lo_certification(vault, repository, lo)
        except Exception:  # noqa: BLE001 - optional certification lookup
            continue
        if getattr(cert, "demonstrated", False):
            out.append(
                {
                    "lo_id": str(getattr(lo, "id", "")),
                    "title": str(getattr(lo, "title", "") or getattr(lo, "id", "")),
                    "summary": str(getattr(lo, "summary", "") or getattr(lo, "description", "") or ""),
                    "extraction_id": None,
                    "span_id": None,
                    "section_label": None,
                }
            )
    out.sort(key=lambda item: item["lo_id"])
    return out


def _bridge_fingerprint(content_hash: str, demonstrated_los: Sequence[Mapping[str, Any]]) -> str:
    lo_ids = sorted(str(lo.get("lo_id") or "") for lo in demonstrated_los if lo.get("lo_id"))
    raw = f"{content_hash}|{'|'.join(lo_ids)}"
    return "sha256:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _build_bridge_deterministic(
    spans: Sequence[Mapping[str, Any]],
    demonstrated_los: Sequence[Mapping[str, Any]],
    *,
    section_title: str | None = None,
) -> dict[str, Any]:
    section_text = " ".join(str(sp.get("text") or "") for sp in spans)
    section_terms = _keywords(section_text)
    heading = section_title or next(
        (str(sp["text"]).strip().lstrip("# ") for sp in spans if sp.get("block_type") == "Section" and sp.get("text")),
        "this section",
    )

    scored: list[tuple[int, dict[str, Any], list[str]]] = []
    for lo in demonstrated_los:
        lo_id = str(lo.get("lo_id") or "")
        title = str(lo.get("title") or lo_id)
        summary = str(lo.get("summary") or "")
        lo_terms = _keywords(f"{title} {summary}")
        shared = sorted(section_terms & lo_terms)
        scored.append((len(shared), dict(lo), shared))

    scored.sort(key=lambda entry: (-entry[0], str(entry[1].get("lo_id") or "")))
    matched = [entry for entry in scored if entry[0] > 0][:3]
    if not matched and scored:
        matched = scored[:2]

    cited_concepts = [
        {
            "lo_id": str(lo.get("lo_id") or ""),
            "title": str(lo.get("title") or lo.get("lo_id") or ""),
            "status": "demonstrated",
            "dot": PROVENANCE_DOTS["demonstrated"],
            "extraction_id": lo.get("extraction_id"),
            "span_id": lo.get("span_id"),
            "section_label": lo.get("section_label"),
            "shared_terms": shared[:4],
        }
        for _score, lo, shared in matched
    ]

    if cited_concepts:
        titles = ", ".join(f"{c['dot']} {c['title']}" for c in cited_concepts[:2])
        shared_note = ""
        all_shared = [t for c in cited_concepts for t in c["shared_terms"]]
        if all_shared:
            unique_shared = list(dict.fromkeys(all_shared))[:3]
            shared_note = f" via {', '.join(unique_shared)}"
        bridge_md = (
            f"Builds on your demonstrated {titles}{shared_note}. "
            f"Focus here on what {heading} adds beyond those foundations."
        )
    else:
        bridge_md = f"New territory in {heading}; no prior demonstrated concepts linked yet."

    return {
        "bridge_md": bridge_md,
        "section_title": heading,
        "cited_concepts": cited_concepts,
        "source": "deterministic",
    }


def _apply_veil_to_bridge(
    payload: Mapping[str, Any],
    protection: VeilProtection,
    *,
    extraction_id: str,
) -> dict[str, Any]:
    out = json.loads(json.dumps(dict(payload)))
    if not protection.active:
        out["veiled"] = False
        return out

    kept_concepts = []
    any_veiled = False
    for concept in out.get("cited_concepts") or ():
        if protection.is_protected(
            span_id=concept.get("span_id"),
            lo_id=concept.get("lo_id"),
            extraction_id=concept.get("extraction_id") or extraction_id,
        ):
            any_veiled = True
            kept_concepts.append(
                {
                    "lo_id": concept.get("lo_id"),
                    "title": VEILED_GLOSS_PLACEHOLDER,
                    "status": "veiled",
                    "dot": "·",
                    "veiled": True,
                }
            )
        else:
            kept_concepts.append({**concept, "veiled": False})

    out["cited_concepts"] = kept_concepts
    if any_veiled:
        out["veiled"] = True
        out["bridge_md"] = "Bridge partially veiled while an inline cold check is active."
    else:
        out["veiled"] = False
    return out


def get_or_build_section_bridge(
    repository: Any,
    extraction_id: str,
    section_id: str,
    *,
    vault: Any = None,
    spans: Sequence[Any] | None = None,
    demonstrated_los: Sequence[Mapping[str, Any]] | None = None,
    llm_builder: Callable[[list[dict[str, Any]], list[dict[str, Any]]], Mapping[str, Any] | None] | None = None,
    clock: Clock | None = None,
    apply_veil: bool = True,
) -> dict[str, Any]:
    """Build and cache a 1–2 line PaperWeaver bridge grounded in demonstrated ``●`` LOs."""
    resolved_spans = [_span_dict(s) for s in spans] if spans is not None else _spans_for_section(
        repository, extraction_id, section_id
    )
    content_hash = compute_section_content_hash(resolved_spans)
    demo_los = (
        [dict(lo) for lo in demonstrated_los]
        if demonstrated_los is not None
        else _demonstrated_los_from_vault(vault, repository)
    )
    fingerprint = _bridge_fingerprint(content_hash, demo_los)

    cached_row = _load_cached_scaffold(
        repository, extraction_id, section_id, "paperweaver_bridge", fingerprint
    )
    if cached_row is not None:
        payload = cached_row["payload"]
        scaffold_id = cached_row["scaffold_id"]
        cached = True
    else:
        payload = _build_bridge_deterministic(resolved_spans, demo_los)
        judgment_ref: str | None = None
        if llm_builder is not None and resolved_spans:
            enriched = llm_builder(resolved_spans, demo_los)
            if isinstance(enriched, Mapping) and str(enriched.get("bridge_md") or "").strip():
                payload = {
                    **payload,
                    "bridge_md": str(enriched["bridge_md"]).strip(),
                    "cited_concepts": list(enriched.get("cited_concepts") or payload["cited_concepts"]),
                    "source": "llm",
                }
                judgment_ref = enriched.get("judgment_ref")
        saved = _save_scaffold(
            repository,
            extraction_id,
            section_id,
            "paperweaver_bridge",
            fingerprint,
            payload,
            judgment_ref=judgment_ref,
            clock=clock,
        )
        payload = saved["payload"]
        scaffold_id = saved["scaffold_id"]
        cached = False

    protection = active_veil_protection(repository) if apply_veil else VeilProtection(active=False)
    filtered = _apply_veil_to_bridge(payload, protection, extraction_id=extraction_id) if apply_veil else payload

    return {
        "scaffold_id": scaffold_id,
        "extraction_id": extraction_id,
        "section_id": section_id,
        "kind": "paperweaver_bridge",
        "fingerprint": fingerprint,
        "cached": cached,
        "veil_active": protection.active,
        **filtered,
    }


def _classify_span_facets_deterministic(span: Mapping[str, Any]) -> list[str]:
    text = str(span.get("text") or "").strip()
    if not text or span.get("block_type") == "Section":
        return []
    matched: list[str] = []
    for facet in SKIM_FACET_KINDS:
        patterns = _FACET_PATTERNS[facet]
        if any(p.search(text) for p in patterns):
            matched.append(facet)
    # Equation definitions with '=' and display math count as definitions if untagged.
    if not matched and ("$$" in text or r"\[" in text) and "=" in text:
        matched.append("definition")
    return matched


def _build_skim_facets_deterministic(spans: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    tags: list[dict[str, Any]] = []
    counts: dict[str, int] = {k: 0 for k in SKIM_FACET_KINDS}
    for sp in spans:
        span_id = str(sp.get("span_id") or "")
        if not span_id:
            continue
        facets = _classify_span_facets_deterministic(sp)
        if not facets:
            continue
        excerpt = " ".join(str(sp.get("text") or "").split())[:160]
        for facet in facets:
            counts[facet] += 1
            tags.append(
                {
                    "span_id": span_id,
                    "facet": facet,
                    "confidence": 0.75,
                    "excerpt": excerpt,
                    "lo_id": sp.get("learning_object_id"),
                }
            )
    return {
        "facets": tags,
        "counts": counts,
        "source": "deterministic",
    }


def get_or_build_skim_facets(
    repository: Any,
    extraction_id: str,
    section_id: str,
    *,
    spans: Sequence[Any] | None = None,
    llm_tagger: Callable[[list[dict[str, Any]]], Mapping[str, Any] | None] | None = None,
    clock: Clock | None = None,
    apply_veil: bool = True,
) -> dict[str, Any]:
    """Tag section spans into Scim facets and cache in ``source_section_scaffolds``."""
    resolved_spans = [_span_dict(s) for s in spans] if spans is not None else _spans_for_section(
        repository, extraction_id, section_id
    )
    fingerprint = compute_section_content_hash(resolved_spans)

    cached_row = _load_cached_scaffold(
        repository, extraction_id, section_id, "skim_facets", fingerprint
    )
    if cached_row is not None:
        payload = cached_row["payload"]
        scaffold_id = cached_row["scaffold_id"]
        cached = True
    else:
        payload = _build_skim_facets_deterministic(resolved_spans)
        judgment_ref: str | None = None
        if llm_tagger is not None and resolved_spans:
            enriched = llm_tagger(resolved_spans)
            if isinstance(enriched, Mapping) and isinstance(enriched.get("facets"), list):
                valid_tags = [
                    dict(t)
                    for t in enriched["facets"]
                    if isinstance(t, Mapping) and t.get("facet") in SKIM_FACET_KINDS and t.get("span_id")
                ]
                counts = {k: 0 for k in SKIM_FACET_KINDS}
                for t in valid_tags:
                    counts[str(t["facet"])] += 1
                payload = {
                    "facets": valid_tags,
                    "counts": counts,
                    "source": "llm",
                }
                judgment_ref = enriched.get("judgment_ref")
        saved = _save_scaffold(
            repository,
            extraction_id,
            section_id,
            "skim_facets",
            fingerprint,
            payload,
            judgment_ref=judgment_ref,
            clock=clock,
        )
        payload = saved["payload"]
        scaffold_id = saved["scaffold_id"]
        cached = False

    protection = active_veil_protection(repository) if apply_veil else VeilProtection(active=False)
    facets = []
    for item in payload.get("facets") or ():
        entry = dict(item)
        if protection.is_protected(
            span_id=entry.get("span_id"),
            lo_id=entry.get("lo_id"),
            extraction_id=extraction_id,
        ):
            entry["veiled"] = True
            entry["excerpt"] = VEILED_GLOSS_PLACEHOLDER
        else:
            entry["veiled"] = False
        facets.append(entry)

    return {
        "scaffold_id": scaffold_id,
        "extraction_id": extraction_id,
        "section_id": section_id,
        "kind": "skim_facets",
        "fingerprint": fingerprint,
        "cached": cached,
        "veil_active": protection.active,
        "facets": facets,
        "counts": dict(payload.get("counts") or {}),
        "source": payload.get("source", "deterministic"),
    }


def _touched_provenance_sets(repository: Any, extraction_id: str) -> tuple[set[str], set[str]]:
    """Return ``(annotated_span_ids, read_section_ids)`` from standing reading & annotation tables."""
    spans: set[str] = set()
    sections: set[str] = set()
    try:
        with repository.connection() as conn:
            for row in conn.execute(
                """
                SELECT DISTINCT seg.span_id
                FROM source_annotation_anchor_segments seg
                JOIN source_annotation_anchor_versions av ON av.id = seg.anchor_version_id
                WHERE av.extraction_id = ? AND seg.span_id IS NOT NULL
                """,
                (extraction_id,),
            ).fetchall():
                spans.add(str(row["span_id"]))
            for row in conn.execute(
                """
                SELECT section_id
                FROM reader_section_progress
                WHERE extraction_id = ?
                  AND (completed_at IS NOT NULL OR COALESCE(spans_seen, 0) > 0)
                """,
                (extraction_id,),
            ).fetchall():
                sections.add(str(row["section_id"]))
            for row in conn.execute(
                """
                SELECT DISTINCT section_id
                FROM reading_path_section_passes
                WHERE extraction_id = ?
                """,
                (extraction_id,),
            ).fetchall():
                sections.add(str(row["section_id"]))
    except Exception:  # noqa: BLE001
        pass
    return spans, sections


def _section_id_for_span(ir: Any, span_id: str | None) -> str | None:
    if ir is None or not span_id:
        return None
    for unit in ir.units or ():
        if span_id in (unit.span_ids or ()):
            return str(unit.unit_id)
    return None


def _provenance_for_target(
    repository: Any,
    extraction_id: str,
    span_id: str | None,
    *,
    section_id: str | None = None,
    lo_id: str | None = None,
    vault: Any = None,
    touched: tuple[set[str], set[str]] | None = None,
) -> dict[str, Any]:
    annotated_spans, read_sections = (
        touched if touched is not None else _touched_provenance_sets(repository, extraction_id)
    )
    is_seen = bool(
        (span_id and span_id in annotated_spans)
        or (section_id and section_id in read_sections)
    )
    status = "in_progress" if is_seen else "unread"

    if vault is not None and lo_id:
        los = getattr(vault, "learning_objects", None) or {}
        lo = los.get(lo_id) if isinstance(los, Mapping) else None
        if lo is not None:
            try:
                cert = lo_certification(vault, repository, lo)
                if getattr(cert, "demonstrated", False):
                    status = "demonstrated"
            except Exception:  # noqa: BLE001
                pass

    return {
        "status": status,
        "dot": PROVENANCE_DOTS[status],
        "seen": is_seen,
        "lo_id": lo_id,
    }


def _resolve_block_by_ref(ir: Any, target_ref: str) -> Any | None:
    needle = re.sub(r"\s+", " ", target_ref.strip()).lower()
    if not needle:
        return None
    # Strip leading § or punctuation for fuzzy section/eq matching.
    compact = needle.lstrip("§").strip()
    ordered = sorted(ir.blocks, key=lambda b: b.ordinal)
    for block in ordered:
        text = (block.text or "").lower()
        if needle in text or (compact and compact in text):
            return block
    for block in ordered:
        if any(compact in str(seg).lower() for seg in (block.section_path or ())):
            return block
    return None


def resolve_fluid_peek(
    repository: Any,
    extraction_id: str,
    *,
    target_span_id: str | None = None,
    target_ref: str | None = None,
    lo_id: str | None = None,
    vault: Any = None,
    apply_veil: bool = True,
) -> dict[str, Any]:
    """Resolve an inline Fluid Documents interline peek for a span or cross-reference.

    Strictly veil-aware: if the target span or LO overlaps an open cold check's
    ``check_veil_sets``, returns a masked response with zero passage text.
    """
    protection = active_veil_protection(repository) if apply_veil else VeilProtection(active=False)

    ir = repository.load_document_ir(extraction_id)
    block = None
    if ir is not None:
        if target_span_id:
            block = ir.block_by_span(target_span_id)
        elif target_ref:
            block = _resolve_block_by_ref(ir, target_ref)

    resolved_span_id = block.span_id if block is not None else target_span_id
    resolved_lo_id = lo_id or (getattr(block, "learning_object_id", None) if block is not None else None)

    if apply_veil and protection.is_protected(
        span_id=resolved_span_id,
        lo_id=resolved_lo_id,
        extraction_id=extraction_id,
    ):
        return {
            "found": True,
            "veiled": True,
            "extraction_id": extraction_id,
            "span_id": resolved_span_id,
            "target_ref": target_ref,
            "title": VEILED_GLOSS_PLACEHOLDER,
            "excerpt_md": "",
            "message": "Protected while an inline cold check is open.",
            "provenance": {"status": "veiled", "dot": "·", "seen": False, "lo_id": None},
        }

    if block is None:
        return {
            "found": False,
            "veiled": False,
            "extraction_id": extraction_id,
            "span_id": target_span_id,
            "target_ref": target_ref,
            "title": target_ref or "Reference",
            "excerpt_md": "",
            "message": "Referenced passage could not be located in this extraction.",
            "provenance": {"status": "unread", "dot": PROVENANCE_DOTS["unread"], "seen": False, "lo_id": resolved_lo_id},
        }

    section_path = list(block.section_path or ())
    title = target_ref or (section_path[-1] if section_path else block.block_type or "Passage")
    provenance = _provenance_for_target(
        repository,
        extraction_id,
        block.span_id,
        section_id=getattr(block, "section_id", None) or _section_id_for_span(ir, block.span_id),
        lo_id=resolved_lo_id,
        vault=vault,
    )

    return {
        "found": True,
        "veiled": False,
        "extraction_id": extraction_id,
        "span_id": block.span_id,
        "target_ref": target_ref,
        "title": title,
        "block_type": block.block_type,
        "section_path": section_path,
        "excerpt_md": str(block.text or "").strip(),
        "provenance": provenance,
    }


def resolve_citesee_badges(
    repository: Any,
    extraction_id: str,
    section_id: str,
    *,
    spans: Sequence[Any] | None = None,
    explicit_refs: Sequence[Mapping[str, Any]] | None = None,
    vault: Any = None,
    apply_veil: bool = True,
) -> dict[str, Any]:
    """Resolve CiteSee inline ``○ / ◌ / ●`` personal provenance badges for cross-references."""
    resolved_spans = [_span_dict(s) for s in spans] if spans is not None else _spans_for_section(
        repository, extraction_id, section_id
    )
    ir = repository.load_document_ir(extraction_id)
    touched = _touched_provenance_sets(repository, extraction_id)
    protection = active_veil_protection(repository) if apply_veil else VeilProtection(active=False)

    badges: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, str]] = set()

    if explicit_refs is not None:
        candidates = [dict(r) for r in explicit_refs]
    else:
        candidates = []
        for sp in resolved_spans:
            sid = sp["span_id"]
            text = sp["text"]
            for match in _CROSS_REF_RE.finditer(text):
                label = next((g for g in match.groups() if g), "").strip()
                if not label:
                    continue
                key = (sid, label.lower())
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                target_block = _resolve_block_by_ref(ir, label) if ir is not None else None
                candidates.append(
                    {
                        "source_span_id": sid,
                        "label": label,
                        "target_span_id": target_block.span_id if target_block is not None else None,
                        "lo_id": sp.get("learning_object_id"),
                    }
                )

    for cand in candidates:
        target_span_id = cand.get("target_span_id")
        lo_id = cand.get("lo_id")
        source_span_id = cand.get("source_span_id")
        is_veiled = apply_veil and (
            protection.is_protected(span_id=target_span_id, lo_id=lo_id, extraction_id=extraction_id)
            or protection.is_span_veiled(source_span_id, extraction_id=extraction_id)
        )
        if is_veiled:
            badges.append(
                {
                    "source_span_id": source_span_id,
                    "label": str(cand.get("label") or ""),
                    "target_span_id": target_span_id,
                    "lo_id": None,
                    "status": "veiled",
                    "dot": "·",
                    "veiled": True,
                    "tooltip": VEILED_GLOSS_PLACEHOLDER,
                }
            )
            continue

        prov = _provenance_for_target(
            repository,
            extraction_id,
            target_span_id,
            section_id=cand.get("section_id") or _section_id_for_span(ir, target_span_id),
            lo_id=lo_id,
            vault=vault,
            touched=touched,
        )
        tooltip = {
            "demonstrated": "demonstrated on your own",
            "in_progress": "in progress / previously viewed",
            "unread": "unread prerequisite or reference",
        }[prov["status"]]
        badges.append(
            {
                "source_span_id": source_span_id,
                "label": str(cand.get("label") or ""),
                "target_span_id": target_span_id,
                "lo_id": lo_id,
                "status": prov["status"],
                "dot": prov["dot"],
                "seen": prov["seen"],
                "veiled": False,
                "tooltip": tooltip,
            }
        )

    return {
        "extraction_id": extraction_id,
        "section_id": section_id,
        "veil_active": protection.active,
        "badges": badges,
    }


__all__ = [
    "PROVENANCE_DOTS",
    "SKIM_FACET_KINDS",
    "get_or_build_section_bridge",
    "get_or_build_skim_facets",
    "resolve_citesee_badges",
    "resolve_fluid_peek",
]
