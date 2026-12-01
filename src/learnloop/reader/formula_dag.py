"""ScholarPhi symbol glosses & wigglystuff-compatible FormulaDAG (WB3 FI1).

Extracts, validates, caches, and cold-check-veils per-section symbol definitions
(``source_symbol_defs``) and equation dependency DAGs (``source_formula_dags``).

Key invariants (spec_reader_workbench_v3_and_daily_adherence.md §1, §3.1, §8):
- Replay determinism (L5): extracted defs & DAGs are persisted ``RECEIPT`` rows
  keyed by ``(extraction_id, section_id, content_hash)``; append-only.
- Offline-capable: deterministic LaTeX/KaTeX extractor runs with zero model
  calls; an optional LLM enricher hook can refine glosses/DAGs under spend
  controls while falling back cleanly on failure or cycles.
- ``wigglystuff.FormulaDAG`` native schema: ``formulas`` mapping with
  ``\\use{name}``, ``\\note{name}{tex}``, ``\\tangle{name}``, ``notes``,
  ``parameters``, topological ``layers``, and cycle-checked inferred ``edges``.
- Zero-leakage cold-check veil: while an inline cold check is open
  (``check_administrations`` + ``check_veil_sets``), any symbol gloss or
  FormulaDAG node whose ``defining_span_id`` or ``lo_id`` overlaps the active
  veil set is masked in place.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from learnloop.clock import Clock, utc_now_iso
from learnloop.db.stores import check_administrations as check_store
from learnloop.ids import new_ulid

# Matches wigglystuff.formula_dag markers and naming rules.
_USE_RE = re.compile(r"\\use\{([^}]*)\}")
_TANGLE_RE = re.compile(r"\\tangle\{([A-Za-z][A-Za-z0-9_-]*)\}")
_NOTE_RE = re.compile(r"\\note\{([A-Za-z][A-Za-z0-9_-]*)\}")
_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")

# Display / inline math matchers for deterministic extraction.
_DISPLAY_MATH_RE = re.compile(
    r"\$\$([\s\S]+?)\$\$"
    r"|\\\[([\s\S]+?)\\\]"
    r"|\\begin\{(?:equation|align|gather)\*?\}([\s\S]+?)\\end\{(?:equation|align|gather)\*?\}"
)
_INLINE_MATH_RE = re.compile(r"(?<!\\)(?<!\$)\$(?!\$)([^\n$]+?)(?<!\\)\$(?!\$)|\\\((.+?)\\\)")
_EQ_LABEL_RE = re.compile(
    r"(?:\\tag\{([^}]+)\}|\\label\{([^}]+)\}|\beq(?:uation)?\.?\s*\(([^)]+)\)|\(([0-9]+(?:\.[0-9]+)*)\))",
    re.IGNORECASE,
)
_PROSE_DEF_RE = re.compile(
    r"(?:where|here|let|denote|defining)\s+\$([^$\n]{1,48})\$\s+"
    r"(?:is|be|denotes?|represents?|stands\s+for|means)\s+([^.;\n]{3,120})",
    re.IGNORECASE,
)
_SIGN_CONVENTION_RE = re.compile(
    r"\b(?:sign|convention)\s*[:=]\s*([+-]?\s*[A-Za-z0-9_\\ ]{1,32})"
    r"|\b(positive|negative)\s+(ELBO|free\s+energy|entropy|kl|log[- ]?likelihood)\b",
    re.IGNORECASE,
)

# Producer palette mirroring wigglystuff.formula_dag._PRODUCER_COLORS.
PRODUCER_PALETTE: tuple[dict[str, str], ...] = (
    {"light": "#1e66f5", "dark": "#7aa2f7"},
    {"light": "#d95f02", "dark": "#f5a623"},
    {"light": "#7b3294", "dark": "#c594f5"},
    {"light": "#008080", "dark": "#56d4c0"},
    {"light": "#c0392b", "dark": "#f28b82"},
    {"light": "#8a6d00", "dark": "#e3c35a"},
    {"light": "#2f7d32", "dark": "#86d38a"},
    {"light": "#b3262e", "dark": "#ff8a8f"},
)
_NEUTRAL_COLOR = {"light": "#25221d", "dark": "#f2eee8"}

VEILED_GLOSS_PLACEHOLDER = "veiled during cold check"
VEILED_SYMBOL_PLACEHOLDER = "•••"


class FormulaDagError(ValueError):
    """Validation error for a FormulaDAG specification."""


class FormulaDagCycleError(FormulaDagError):
    """Raised when ``\\use{name}`` references form a cycle."""

    def __init__(self, cycle: Sequence[str]) -> None:
        self.cycle = tuple(cycle)
        super().__init__(f"FormulaDAG contains a dependency cycle: {' -> '.join(self.cycle)}")


@dataclass(frozen=True)
class VeilProtection:
    """Active cold-check veil state derived from ``check_administrations`` & ``check_veil_sets``."""

    active: bool = False
    administration_token: str | None = None
    veiled_span_ids: frozenset[str] = frozenset()
    veiled_lo_ids: frozenset[str] = frozenset()
    veiled_extraction_spans: frozenset[tuple[str, str]] = frozenset()

    def is_span_veiled(self, span_id: str | None, *, extraction_id: str | None = None) -> bool:
        if not self.active or not span_id:
            return False
        if span_id in self.veiled_span_ids:
            return True
        if extraction_id and (extraction_id, span_id) in self.veiled_extraction_spans:
            return True
        return False

    def is_lo_veiled(self, lo_id: str | None) -> bool:
        if not self.active or not lo_id:
            return False
        return lo_id in self.veiled_lo_ids

    def is_protected(
        self,
        *,
        span_id: str | None = None,
        lo_id: str | None = None,
        extraction_id: str | None = None,
    ) -> bool:
        return self.is_span_veiled(span_id, extraction_id=extraction_id) or self.is_lo_veiled(lo_id)


def normalize_symbol_key(symbol_latex: str) -> str:
    """Canonical lookup key for a LaTeX symbol expression."""
    cleaned = re.sub(r"\\(?:mathrm|mathbf|mathit|mathbb|mathcal|text|operatorname)\{([^}]*)\}", r"\1", symbol_latex)
    cleaned = re.sub(r"\s+", "", cleaned).strip()
    return cleaned.lower()


def _slug_formula_name(raw: str, existing: set[str]) -> str:
    """Convert a LaTeX symbol or label into a valid wigglystuff formula name."""
    text = re.sub(r"\\(?:mathrm|mathbf|mathit|mathbb|mathcal|text|operatorname)\{([^}]*)\}", r"\1", raw)
    text = re.sub(r"\\([A-Za-z]+)", r"\1", text)
    text = re.sub(r"[^A-Za-z0-9_]+", "_", text).strip("_").lower()
    if not text or not text[0].isalpha():
        text = f"f_{text}" if text else "f_eq"
    text = text[:32]
    candidate = text
    idx = 2
    while candidate in existing:
        candidate = f"{text}_{idx}"
        idx += 1
    existing.add(candidate)
    return candidate


def split_lhs(tex: str) -> tuple[str, str] | None:
    """Split ``tex`` at its first top-level ``=`` (outside braces), matching wigglystuff."""
    depth = 0
    for i, ch in enumerate(tex):
        if ch == "{" and tex[i - 1 : i] != "\\":
            depth += 1
        elif ch == "}" and tex[i - 1 : i] != "\\":
            depth = max(0, depth - 1)
        elif ch == "=" and depth == 0:
            lhs = tex[:i].strip()
            rhs = tex[i + 1 :].strip()
            return (lhs, rhs) if lhs else None
    return None


def strip_notes(tex: str) -> str:
    """Unwrap ``\\note{name}{body}`` into ``body``."""
    out = tex
    while True:
        match = _NOTE_RE.search(out)
        if not match or out[match.end() : match.end() + 1] != "{":
            return out
        depth = 0
        end = match.end()
        for idx in range(match.end(), len(out)):
            if out[idx] == "{" and out[idx - 1 : idx] != "\\":
                depth += 1
            elif out[idx] == "}" and out[idx - 1 : idx] != "\\":
                depth -= 1
                if depth == 0:
                    end = idx
                    break
        out = out[: match.start()] + out[match.end() + 1 : end] + out[end + 1 :]


def _find_cycle(names: Sequence[str], edges: Sequence[tuple[str, str]]) -> list[str] | None:
    children: dict[str, list[str]] = {n: [] for n in names}
    for src, dst in edges:
        children.setdefault(src, []).append(dst)
    state: dict[str, str] = {}
    stack: list[str] = []

    def visit(node: str) -> list[str] | None:
        state[node] = "visiting"
        stack.append(node)
        for nxt in children.get(node, ()):
            if state.get(nxt) == "visiting":
                return stack[stack.index(nxt) :] + [nxt]
            if nxt not in state:
                found = visit(nxt)
                if found:
                    return found
        stack.pop()
        state[node] = "done"
        return None

    for name in names:
        if name not in state:
            found = visit(name)
            if found:
                return found
    return None


def validate_and_layout_formula_dag(dag_payload: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a FormulaDAG payload, infer ``\\use{name}`` edges, reject cycles, and assign topological rows.

    Accepts ``formulas`` (mapping of ``name -> {tex, symbol?, label?, defining_span_id?, lo_id?, row?}``
    or ``name -> tex_str``), optional ``notes``, ``parameters``, and ``root_span_id``.
    Returns a normalized dict ready for storage in ``source_formula_dags.dag_json``,
    frontend rendering in ``FormulaDagCard.tsx``, or ``build_wigglystuff_formula_dag``.
    """
    raw_formulas = dag_payload.get("formulas")
    if not isinstance(raw_formulas, Mapping) or not raw_formulas:
        raise FormulaDagError("FormulaDAG requires a non-empty 'formulas' mapping.")

    specs: dict[str, dict[str, Any]] = {}
    ordered_names: list[str] = []
    for name, raw in raw_formulas.items():
        if not isinstance(name, str) or not _NAME_RE.fullmatch(name):
            raise FormulaDagError(
                f"Invalid formula name {name!r}: must match [A-Za-z][A-Za-z0-9_]*."
            )
        entry = {"tex": raw} if isinstance(raw, str) else dict(raw) if isinstance(raw, Mapping) else None
        if entry is None:
            raise FormulaDagError(f"Formula {name!r} must be a LaTeX string or mapping.")
        tex = str(entry.get("tex") or "").strip()
        if not tex:
            raise FormulaDagError(f"Formula {name!r} needs a non-empty 'tex' string.")
        split = split_lhs(tex)
        symbol = entry.get("symbol")
        if not isinstance(symbol, str) or not symbol.strip():
            symbol = strip_notes(split[0]) if split else rf"\mathrm{{{name}}}"
        label = entry.get("label")
        if not isinstance(label, str) or not label.strip():
            label = name
        min_row = entry.get("row", 0)
        if isinstance(min_row, bool) or not isinstance(min_row, int) or min_row < 0:
            raise FormulaDagError(f"Formula {name!r} 'row' must be a non-negative integer.")
        digits = entry.get("digits", 3)
        if isinstance(digits, bool) or not isinstance(digits, int) or digits < 0:
            digits = 3
        ordered_names.append(name)
        specs[name] = {
            "name": name,
            "tex": tex,
            "symbol": symbol,
            "label": label,
            "defining_span_id": entry.get("defining_span_id"),
            "lo_id": entry.get("lo_id"),
            "min_row": min_row,
            "digits": digits,
            "veiled": bool(entry.get("veiled", False)),
            "readiness": entry.get("readiness"),
        }

    # Infer edges strictly from \use{producer} markers (plus optional explicit edges if validated).
    edge_pairs: list[tuple[str, str]] = []
    seen_edges: set[tuple[str, str]] = set()
    uses_by_formula: dict[str, list[str]] = {}
    tangles_by_formula: dict[str, list[str]] = {}
    notes_by_formula: dict[str, list[str]] = {}

    for name in ordered_names:
        tex = specs[name]["tex"]
        uses: list[str] = []
        for match in _USE_RE.finditer(tex):
            target = match.group(1).strip()
            if target not in specs:
                raise FormulaDagError(f"Formula {name!r} references unknown \\use{{{target}}}.")
            uses.append(target)
            pair = (target, name)
            if pair not in seen_edges:
                seen_edges.add(pair)
                edge_pairs.append(pair)
        uses_by_formula[name] = list(dict.fromkeys(uses))
        tangles_by_formula[name] = list(dict.fromkeys(_TANGLE_RE.findall(tex)))
        notes_by_formula[name] = list(dict.fromkeys(_NOTE_RE.findall(tex)))

    cycle = _find_cycle(ordered_names, edge_pairs)
    if cycle is not None:
        raise FormulaDagCycleError(cycle)

    # Topological row assignment: row(n) = max(min_row(n), 1 + max(row(p) for p in parents, default=-1)).
    parents: dict[str, list[str]] = {n: [] for n in ordered_names}
    children: dict[str, list[str]] = {n: [] for n in ordered_names}
    for src, dst in edge_pairs:
        parents[dst].append(src)
        children[src].append(dst)

    rows: dict[str, int] = {}

    def row_of(node: str) -> int:
        if node not in rows:
            below = 1 + max((row_of(p) for p in parents[node]), default=-1)
            rows[node] = max(int(specs[node]["min_row"]), below)
        return rows[node]

    for name in ordered_names:
        row_of(name)

    # Assign producer colors only to formulas that produce an output used by >=1 consumer.
    producers = [n for n in ordered_names if children[n]]
    producer_colors: dict[str, dict[str, str]] = {
        name: dict(PRODUCER_PALETTE[idx % len(PRODUCER_PALETTE)])
        for idx, name in enumerate(producers)
    }

    layers_map: dict[int, list[str]] = {}
    for name in ordered_names:
        layers_map.setdefault(rows[name], []).append(name)
    layers = [layers_map[r] for r in sorted(layers_map)]

    normalized_formulas: dict[str, dict[str, Any]] = {}
    nodes: list[dict[str, Any]] = []
    for name in ordered_names:
        s = specs[name]
        color = producer_colors.get(name, dict(_NEUTRAL_COLOR))
        entry = {
            "tex": s["tex"],
            "symbol": s["symbol"],
            "label": s["label"],
            "defining_span_id": s["defining_span_id"],
            "lo_id": s["lo_id"],
            "row": rows[name],
            "digits": s["digits"],
            "color": color,
            "uses": uses_by_formula[name],
            "tangles": tangles_by_formula[name],
            "notes_used": notes_by_formula[name],
            "veiled": s["veiled"],
        }
        if s["readiness"] is not None:
            entry["readiness"] = s["readiness"]
        normalized_formulas[name] = entry
        nodes.append({"id": name, **entry})

    raw_notes = dag_payload.get("notes")
    notes = {str(k): str(v) for k, v in raw_notes.items()} if isinstance(raw_notes, Mapping) else {}
    raw_params = dag_payload.get("parameters")
    parameters = (
        {str(k): dict(v) if isinstance(v, Mapping) else {"value": v} for k, v in raw_params.items()}
        if isinstance(raw_params, Mapping)
        else {}
    )

    edges = [{"from": src, "to": dst, "role": "use"} for src, dst in edge_pairs]
    root_span_id = dag_payload.get("root_span_id") or (
        specs[ordered_names[-1]]["defining_span_id"] if ordered_names else None
    )

    return {
        "root_span_id": root_span_id,
        "title": dag_payload.get("title") or specs[ordered_names[-1]]["label"],
        "formulas": normalized_formulas,
        "nodes": nodes,
        "layers": layers,
        "edges": edges,
        "notes": notes,
        "parameters": parameters,
        "root_veiled": bool(dag_payload.get("root_veiled", False)),
    }


def _truncate_words(text: str, max_words: int = 14) -> str:
    words = text.strip().split()
    if len(words) <= max_words:
        return " ".join(words)
    return " ".join(words[:max_words]).rstrip(",;:") + "…"


def _extract_math_fragments(text: str) -> list[tuple[str, bool]]:
    """Return ``[(latex, is_display), ...]`` from a span's text."""
    found: list[tuple[int, str, bool]] = []
    occupied: list[tuple[int, int]] = []
    for match in _DISPLAY_MATH_RE.finditer(text):
        body = next((g for g in match.groups() if g is not None), "").strip()
        if body:
            found.append((match.start(), body, True))
            occupied.append((match.start(), match.end()))
    for match in _INLINE_MATH_RE.finditer(text):
        start, end = match.start(), match.end()
        if any(a <= start and end <= b for a, b in occupied):
            continue
        body = next((g for g in match.groups() if g is not None), "").strip()
        if body:
            found.append((start, body, False))
    found.sort(key=lambda item: item[0])
    return [(latex, is_display) for _, latex, is_display in found]


def _extract_eq_label(text: str) -> str | None:
    match = _EQ_LABEL_RE.search(text)
    if not match:
        return None
    raw = next((g for g in match.groups() if g), None)
    if not raw:
        return None
    cleaned = raw.strip()
    if cleaned.lower().startswith("eq"):
        return cleaned
    return f"eq. ({cleaned})"


def _extract_convention_note(text: str) -> str | None:
    match = _SIGN_CONVENTION_RE.search(text)
    if not match:
        return None
    if match.group(1):
        return f"sign: {match.group(1).strip()}"
    if match.group(2) and match.group(3):
        sign = "+" if match.group(2).lower() == "positive" else "-"
        return f"sign: {sign}{match.group(3).strip()}"
    return None


def _span_fields(span: Any) -> dict[str, Any]:
    if isinstance(span, Mapping):
        return {
            "span_id": str(span.get("span_id") or ""),
            "text": str(span.get("text") or span.get("markdown") or ""),
            "block_type": str(span.get("block_type") or "Text"),
            "learning_object_id": span.get("learning_object_id") or span.get("lo_id"),
        }
    return {
        "span_id": str(getattr(span, "span_id", "")),
        "text": str(getattr(span, "text", "") or ""),
        "block_type": str(getattr(span, "block_type", "Text") or "Text"),
        "learning_object_id": getattr(span, "learning_object_id", None),
    }


def compute_section_content_hash(spans: Sequence[Any]) -> str:
    """Deterministic SHA-256 content hash over a section's ordered spans."""
    parts = []
    for raw in spans:
        s = _span_fields(raw)
        parts.append(f"{s['span_id']}\x1f{s['text']}")
    digest = hashlib.sha256("\x1e".join(parts).encode("utf-8")).hexdigest()
    return f"sha256:{digest}"


def _rhs_references_symbol(rhs: str, symbol: str) -> bool:
    """Check whether ``symbol`` appears as a standalone math token in ``rhs``."""
    sym = symbol.strip()
    if not sym:
        return False
    # For single ASCII letters, require non-letter boundary so 'x' doesn't match '\exp'.
    if len(sym) == 1 and sym.isalpha():
        return bool(re.search(rf"(?<![\\A-Za-z]){re.escape(sym)}(?![A-Za-z])", rhs))
    return sym in rhs


def _replace_symbol_with_use(rhs: str, symbol: str, producer_name: str) -> str:
    sym = symbol.strip()
    if not sym:
        return rhs
    token = rf"\use{{{producer_name}}}"
    if len(sym) == 1 and sym.isalpha():
        return re.sub(rf"(?<![\\A-Za-z]){re.escape(sym)}(?![A-Za-z])", lambda _m: token, rhs)
    return rhs.replace(sym, token)


def extract_symbols_and_dags_deterministic(
    spans: Sequence[Any],
    *,
    section_id: str | None = None,
) -> dict[str, Any]:
    """Deterministically extract symbol definitions and FormulaDAGs from section spans.

    Works completely offline with zero LLM calls:
    1. Finds prose symbol definitions (``where $x$ denotes ...``) and equation
       definitions (``LHS = RHS`` inside inline/display LaTeX).
    2. Infers dependency DAGs when a later equation's RHS references the LHS
       symbol of an earlier equation in the same section, rewriting matches to
       ``\\use{producer}`` so the output is natively ``wigglystuff.FormulaDAG``
       compatible.
    """
    normalized_spans = [_span_fields(s) for s in spans if _span_fields(s)["span_id"]]
    if not normalized_spans:
        return {"symbols": [], "dags": []}

    scope_start = normalized_spans[0]["span_id"]
    scope_end = normalized_spans[-1]["span_id"]

    # Collect prose definitions first so equation defs can inherit human glosses.
    prose_glosses: dict[str, tuple[str, str, str | None, str | None]] = {}
    for sp in normalized_spans:
        conv = _extract_convention_note(sp["text"])
        for match in _PROSE_DEF_RE.finditer(sp["text"]):
            sym = match.group(1).strip()
            gloss = _truncate_words(match.group(2).strip(), 14)
            key = normalize_symbol_key(sym)
            if key and key not in prose_glosses:
                prose_glosses[key] = (sym, gloss, sp["span_id"], conv)

    symbols_by_key: dict[str, dict[str, Any]] = {}
    equations: list[dict[str, Any]] = []
    used_names: set[str] = set()

    for sp in normalized_spans:
        span_id = sp["span_id"]
        text = sp["text"]
        lo_id = sp["learning_object_id"]
        eq_label = _extract_eq_label(text)
        conv = _extract_convention_note(text)

        for raw_math, is_display in _extract_math_fragments(text):
            # Split multi-line align environments into individual equations.
            lines = [line.strip() for line in re.split(r"\\\\", raw_math) if line.strip()]
            for line in lines:
                cleaned_line = re.sub(r"\\(?:tag|label)\{[^}]*\}", "", line).replace("&", "").strip()
                split = split_lhs(cleaned_line)
                if not split:
                    continue
                lhs, rhs = split
                if not lhs or not rhs or len(lhs) > 48:
                    continue
                # Strip leading quantifiers or operators on LHS.
                lhs_clean = lhs.strip()
                key = normalize_symbol_key(lhs_clean)
                if not key:
                    continue
                prose = prose_glosses.get(key)
                short_gloss = prose[1] if prose else _truncate_words(f"defined by {lhs_clean} = {rhs}", 14)
                convention_note = conv or (prose[3] if prose else None)

                if key not in symbols_by_key:
                    symbols_by_key[key] = {
                        "symbol_latex": lhs_clean,
                        "normalized_key": key,
                        "short_gloss": short_gloss,
                        "convention_note": convention_note,
                        "defining_span_id": span_id,
                        "defining_eq_label": eq_label,
                        "scope_start_span_id": scope_start,
                        "scope_end_span_id": scope_end,
                        "learning_object_id": lo_id,
                    }

                fname = _slug_formula_name(lhs_clean, used_names)
                equations.append(
                    {
                        "name": fname,
                        "lhs": lhs_clean,
                        "rhs": rhs,
                        "tex": cleaned_line,
                        "key": key,
                        "label": prose[1] if prose else (eq_label or fname),
                        "defining_span_id": span_id,
                        "lo_id": lo_id,
                        "is_display": is_display,
                    }
                )

    # Include prose-only symbol definitions that didn't appear on an equation LHS.
    for key, (sym, gloss, def_span_id, conv) in prose_glosses.items():
        if key not in symbols_by_key:
            symbols_by_key[key] = {
                "symbol_latex": sym,
                "normalized_key": key,
                "short_gloss": gloss,
                "convention_note": conv,
                "defining_span_id": def_span_id,
                "defining_eq_label": None,
                "scope_start_span_id": scope_start,
                "scope_end_span_id": scope_end,
                "learning_object_id": None,
            }

    # Wire dependency edges strictly forward in equation order (guaranteed acyclic!).
    dags: list[dict[str, Any]] = []
    if equations:
        wired_formulas: dict[str, dict[str, Any]] = {}
        defined_earlier: list[tuple[str, str]] = []  # (name, lhs_symbol)
        has_any_edge = False

        for eq in equations:
            rhs_wired = eq["rhs"]
            # Prefer longer symbols first so \sigma^2 matches before \sigma.
            for prod_name, prod_sym in sorted(defined_earlier, key=lambda pair: len(pair[1]), reverse=True):
                if prod_sym != eq["lhs"] and _rhs_references_symbol(rhs_wired, prod_sym):
                    rhs_wired = _replace_symbol_with_use(rhs_wired, prod_sym, prod_name)
                    has_any_edge = True
            wired_tex = f"{eq['lhs']} = {rhs_wired}"
            wired_formulas[eq["name"]] = {
                "tex": wired_tex,
                "symbol": eq["lhs"],
                "label": eq["label"],
                "defining_span_id": eq["defining_span_id"],
                "lo_id": eq["lo_id"],
                "row": 0,
            }
            defined_earlier.append((eq["name"], eq["lhs"]))

        # Emit a DAG when there is at least one multi-equation dependency OR a display equation.
        if has_any_edge or any(eq["is_display"] for eq in equations):
            root_span_id = equations[-1]["defining_span_id"]
            dag = validate_and_layout_formula_dag(
                {
                    "root_span_id": root_span_id,
                    "title": section_id or equations[-1]["label"],
                    "formulas": wired_formulas,
                    "notes": {},
                    "parameters": {},
                }
            )
            dags.append(dag)

    return {
        "symbols": list(symbols_by_key.values()),
        "dags": dags,
    }


def active_veil_protection(repository: Any) -> VeilProtection:
    """Read active cold-check veil sets from ``check_administrations`` and ``check_veil_sets``."""
    with repository.connection() as connection:
        if not check_store.table_present(connection):
            return VeilProtection(active=False)
        admin = check_store.open_administration(connection)
        if admin is None:
            return VeilProtection(active=False)
        token = str(admin["administration_token"])
        sets = check_store.veil_sets(connection, token)

    span_ids: set[str] = set()
    lo_ids: set[str] = set()
    ext_spans: set[tuple[str, str]] = set()
    for veil_set in sets:
        for ref in veil_set.get("veiled") or ():
            if not isinstance(ref, Mapping):
                continue
            sid = ref.get("span_id") or ref.get("spanId")
            eid = ref.get("extraction_id") or ref.get("extractionId")
            loid = ref.get("learning_object_id") or ref.get("lo_id") or ref.get("learningObjectId")
            if sid:
                span_ids.add(str(sid))
                if eid:
                    ext_spans.add((str(eid), str(sid)))
            for extra_sid in ref.get("span_ids") or ref.get("spanIds") or ():
                if extra_sid:
                    span_ids.add(str(extra_sid))
                    if eid:
                        ext_spans.add((str(eid), str(extra_sid)))
            if loid:
                lo_ids.add(str(loid))
            for extra_lo in ref.get("learning_object_ids") or ref.get("lo_ids") or ():
                if extra_lo:
                    lo_ids.add(str(extra_lo))

    return VeilProtection(
        active=True,
        administration_token=token,
        veiled_span_ids=frozenset(span_ids),
        veiled_lo_ids=frozenset(lo_ids),
        veiled_extraction_spans=frozenset(ext_spans),
    )


def filter_veiled_symbols_and_dags(
    symbols: Sequence[Mapping[str, Any]],
    dags: Sequence[Mapping[str, Any]],
    protection: VeilProtection,
    *,
    extraction_id: str | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Mask any symbol gloss or FormulaDAG node overlapping an active cold-check veil set.

    Guarantees zero leakage: masked symbols strip ``symbol_latex``, ``short_gloss``,
    ``convention_note``, and ``defining_eq_label``; masked DAG nodes strip ``tex``,
    ``symbol``, ``label``, and any attached notes; if a DAG's ``root_span_id`` is
    veiled, every node in that DAG is veiled.
    """
    filtered_symbols: list[dict[str, Any]] = []
    for sym in symbols:
        entry = dict(sym)
        is_veiled = protection.is_protected(
            span_id=entry.get("defining_span_id"),
            lo_id=entry.get("learning_object_id") or entry.get("lo_id"),
            extraction_id=extraction_id,
        )
        if is_veiled:
            entry["veiled"] = True
            entry["symbol_latex"] = VEILED_SYMBOL_PLACEHOLDER
            entry["short_gloss"] = VEILED_GLOSS_PLACEHOLDER
            entry["convention_note"] = None
            entry["defining_eq_label"] = None
        else:
            entry["veiled"] = False
        filtered_symbols.append(entry)

    filtered_dags: list[dict[str, Any]] = []
    for raw_dag in dags:
        dag = json.loads(json.dumps(raw_dag))
        root_veiled = protection.is_span_veiled(dag.get("root_span_id"), extraction_id=extraction_id)
        dag["root_veiled"] = root_veiled
        veiled_names: set[str] = set()
        veiled_note_keys: set[str] = set()

        formulas = dag.get("formulas") or {}
        for name, node in formulas.items():
            node_veiled = root_veiled or protection.is_protected(
                span_id=node.get("defining_span_id"),
                lo_id=node.get("lo_id") or node.get("learning_object_id"),
                extraction_id=extraction_id,
            )
            if node_veiled:
                veiled_names.add(name)
                for nkey in node.get("notes_used") or ():
                    veiled_note_keys.add(str(nkey))
                node["veiled"] = True
                node["tex"] = ""
                node["symbol"] = VEILED_SYMBOL_PLACEHOLDER
                node["label"] = VEILED_GLOSS_PLACEHOLDER
            else:
                node["veiled"] = False

        # Scrub any notes that belonged exclusively to veiled nodes.
        if veiled_note_keys and isinstance(dag.get("notes"), dict):
            unveiled_note_keys = {
                str(nk)
                for name, node in formulas.items()
                if name not in veiled_names
                for nk in (node.get("notes_used") or ())
            }
            for nk in veiled_note_keys - unveiled_note_keys:
                dag["notes"].pop(nk, None)

        if root_veiled:
            dag["title"] = VEILED_GLOSS_PLACEHOLDER

        # Keep convenience ``nodes`` array synchronized with ``formulas``.
        if isinstance(dag.get("nodes"), list):
            synced_nodes = []
            for node in dag["nodes"]:
                nid = node.get("id")
                if nid in formulas:
                    synced_nodes.append({"id": nid, **formulas[nid]})
                else:
                    synced_nodes.append(node)
            dag["nodes"] = synced_nodes

        filtered_dags.append(dag)

    return filtered_symbols, filtered_dags


def build_wigglystuff_formula_dag(
    dag_payload: Mapping[str, Any],
    fn_map: Mapping[str, Callable[..., float]] | None = None,
    *,
    legend: bool = True,
    theme: str = "auto",
) -> Any:
    """Construct a real ``wigglystuff.FormulaDAG`` widget from a validated DAG payload.

    Used inside Marimo Teacher lessons and sandbox notebooks. Extra metadata
    fields (``defining_span_id``, ``lo_id``, ``veiled``, etc.) are stripped
    before constructing the widget; veiled nodes are replaced with inert
    placeholders so a cold check never leaks into a live notebook widget.
    """
    from wigglystuff import FormulaDAG

    raw_formulas = dag_payload.get("formulas")
    if not isinstance(raw_formulas, Mapping) or not raw_formulas:
        raise FormulaDagError("Cannot build wigglystuff.FormulaDAG from an empty payload.")

    widget_formulas: dict[str, dict[str, Any]] = {}
    for name, raw in raw_formulas.items():
        spec = dict(raw) if isinstance(raw, Mapping) else {"tex": str(raw)}
        if spec.get("veiled"):
            entry: dict[str, Any] = {
                "tex": r"\text{veiled}",
                "symbol": r"\bullet",
                "label": VEILED_GLOSS_PLACEHOLDER,
                "row": int(spec.get("row", 0) or 0),
            }
        else:
            entry = {
                "tex": str(spec["tex"]),
                "symbol": str(spec.get("symbol") or name),
                "label": str(spec.get("label") or name),
                "row": int(spec.get("row", 0) or 0),
                "digits": int(spec.get("digits", 3) or 3),
            }
            if fn_map and name in fn_map:
                entry["fn"] = fn_map[name]
        widget_formulas[str(name)] = entry

    parameters = dag_payload.get("parameters") or None
    notes = dag_payload.get("notes") or None
    return FormulaDAG(
        widget_formulas,
        parameters=parameters,
        notes=notes,
        legend=legend,
        theme=theme,
    )


def _spans_for_section(repository: Any, extraction_id: str, section_id: str) -> list[dict[str, Any]]:
    ir = repository.load_document_ir(extraction_id)
    if ir is None:
        return []
    ordered = sorted(ir.blocks, key=lambda b: b.ordinal)
    unit = next((u for u in (ir.units or ()) if u.unit_id == section_id), None)
    if unit is not None and unit.span_ids:
        span_set = set(unit.span_ids)
        selected = [b for b in ordered if b.span_id in span_set]
    elif section_id in ("__all__", "*"):
        selected = ordered
    else:
        selected = [b for b in ordered if section_id in (b.section_path or ())]
        if not selected:
            selected = ordered
    return [_span_fields(b) for b in selected]


def load_cached_symbols_and_dags(
    repository: Any,
    extraction_id: str,
    section_id: str,
    *,
    content_hash: str | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str | None]:
    """Read cached ``source_symbol_defs`` and ``source_formula_dags`` for a section (<20ms read)."""
    with repository.connection() as connection:
        if content_hash is None:
            row = connection.execute(
                "SELECT content_hash FROM source_symbol_defs "
                "WHERE extraction_id = ? AND section_id = ? ORDER BY created_at DESC LIMIT 1",
                (extraction_id, section_id),
            ).fetchone()
            if row is None:
                row = connection.execute(
                    "SELECT content_hash FROM source_formula_dags "
                    "WHERE extraction_id = ? AND section_id = ? ORDER BY created_at DESC LIMIT 1",
                    (extraction_id, section_id),
                ).fetchone()
            if row is None:
                return [], [], None
            content_hash = str(row[0])

        sym_rows = connection.execute(
            "SELECT def_id, symbol_latex, normalized_key, short_gloss, convention_note, "
            "defining_span_id, defining_eq_label, scope_start_span_id, scope_end_span_id, "
            "learning_object_id, judgment_ref, created_at "
            "FROM source_symbol_defs "
            "WHERE extraction_id = ? AND section_id = ? AND content_hash = ? "
            "ORDER BY created_at, def_id",
            (extraction_id, section_id, content_hash),
        ).fetchall()

        dag_rows = connection.execute(
            "SELECT dag_id, root_span_id, dag_json, judgment_ref, created_at "
            "FROM source_formula_dags "
            "WHERE extraction_id = ? AND section_id = ? AND content_hash = ? "
            "ORDER BY created_at, dag_id",
            (extraction_id, section_id, content_hash),
        ).fetchall()

    symbols = [
        {
            "def_id": str(r[0]),
            "symbol_latex": str(r[1]),
            "normalized_key": str(r[2]),
            "short_gloss": str(r[3]),
            "convention_note": r[4],
            "defining_span_id": str(r[5]),
            "defining_eq_label": r[6],
            "scope_start_span_id": r[7],
            "scope_end_span_id": r[8],
            "learning_object_id": r[9],
            "judgment_ref": r[10],
            "created_at": str(r[11]),
        }
        for r in sym_rows
    ]
    dags = []
    for r in dag_rows:
        payload = json.loads(r[2])
        payload["dag_id"] = str(r[0])
        payload["root_span_id"] = str(r[1])
        payload["judgment_ref"] = r[3]
        payload["created_at"] = str(r[4])
        dags.append(payload)

    return symbols, dags, content_hash


def persist_symbols_and_dags(
    repository: Any,
    extraction_id: str,
    section_id: str,
    content_hash: str,
    symbols: Sequence[Mapping[str, Any]],
    dags: Sequence[Mapping[str, Any]],
    *,
    judgment_ref: str | None = None,
    clock: Clock | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Append extracted symbol defs and FormulaDAGs to SQLite (append-only RECEIPT)."""
    now = utc_now_iso(clock)
    saved_symbols: list[dict[str, Any]] = []
    saved_dags: list[dict[str, Any]] = []

    with repository.connection() as connection:
        for sym in symbols:
            def_id = str(sym.get("def_id") or f"sym_{new_ulid()}")
            connection.execute(
                "INSERT INTO source_symbol_defs ("
                "def_id, extraction_id, section_id, content_hash, symbol_latex, normalized_key, "
                "short_gloss, convention_note, defining_span_id, defining_eq_label, "
                "scope_start_span_id, scope_end_span_id, learning_object_id, judgment_ref, created_at"
                ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    def_id,
                    extraction_id,
                    section_id,
                    content_hash,
                    str(sym["symbol_latex"]),
                    str(sym.get("normalized_key") or normalize_symbol_key(str(sym["symbol_latex"]))),
                    str(sym["short_gloss"]),
                    sym.get("convention_note"),
                    str(sym["defining_span_id"]),
                    sym.get("defining_eq_label"),
                    sym.get("scope_start_span_id"),
                    sym.get("scope_end_span_id"),
                    sym.get("learning_object_id") or sym.get("lo_id"),
                    judgment_ref or sym.get("judgment_ref"),
                    now,
                ),
            )
            saved_symbols.append({**dict(sym), "def_id": def_id, "created_at": now})

        for raw_dag in dags:
            validated = validate_and_layout_formula_dag(raw_dag)
            dag_id = str(raw_dag.get("dag_id") or f"fdag_{new_ulid()}")
            root_span_id = str(validated.get("root_span_id") or "")
            connection.execute(
                "INSERT INTO source_formula_dags ("
                "dag_id, extraction_id, section_id, root_span_id, content_hash, dag_json, judgment_ref, created_at"
                ") VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    dag_id,
                    extraction_id,
                    section_id,
                    root_span_id,
                    content_hash,
                    json.dumps(validated, sort_keys=True),
                    judgment_ref or raw_dag.get("judgment_ref"),
                    now,
                ),
            )
            saved_dags.append({**validated, "dag_id": dag_id, "created_at": now})

    return saved_symbols, saved_dags


def ensure_section_symbols_and_dags(
    repository: Any,
    extraction_id: str,
    section_id: str,
    *,
    spans: Sequence[Any] | None = None,
    llm_enricher: Callable[[list[dict[str, Any]], dict[str, Any]], dict[str, Any] | None] | None = None,
    clock: Clock | None = None,
    apply_veil: bool = True,
) -> dict[str, Any]:
    """Ensure symbols & FormulaDAGs are extracted and cached for ``(extraction_id, section_id)``.

    Cache key is ``(extraction_id, section_id, content_hash)``. When cached,
    returns immediately without running extraction or LLM enrichment.
    """
    resolved_spans = [_span_fields(s) for s in spans] if spans is not None else _spans_for_section(
        repository, extraction_id, section_id
    )
    content_hash = compute_section_content_hash(resolved_spans)

    cached_syms, cached_dags, found_hash = load_cached_symbols_and_dags(
        repository, extraction_id, section_id, content_hash=content_hash
    )
    cached = bool(found_hash == content_hash and (cached_syms or cached_dags))

    if cached:
        symbols, dags = cached_syms, cached_dags
    else:
        extracted = extract_symbols_and_dags_deterministic(resolved_spans, section_id=section_id)
        judgment_ref: str | None = None
        if llm_enricher is not None and resolved_spans:
            enriched = llm_enricher(resolved_spans, extracted)
            if isinstance(enriched, Mapping):
                # Validate enriched DAGs before accepting; keep deterministic on any error.
                cand_dags = enriched.get("dags")
                valid_dags: list[dict[str, Any]] = []
                if isinstance(cand_dags, Sequence):
                    for d in cand_dags:
                        try:
                            valid_dags.append(validate_and_layout_formula_dag(d))
                        except FormulaDagError:
                            continue
                extracted = {
                    "symbols": list(enriched.get("symbols") or extracted["symbols"]),
                    "dags": valid_dags or extracted["dags"],
                }
                judgment_ref = enriched.get("judgment_ref")

        if extracted["symbols"] or extracted["dags"]:
            symbols, dags = persist_symbols_and_dags(
                repository,
                extraction_id,
                section_id,
                content_hash,
                extracted["symbols"],
                extracted["dags"],
                judgment_ref=judgment_ref,
                clock=clock,
            )
        else:
            symbols, dags = [], []

    protection = active_veil_protection(repository) if apply_veil else VeilProtection(active=False)
    if apply_veil:
        symbols, dags = filter_veiled_symbols_and_dags(
            symbols, dags, protection, extraction_id=extraction_id
        )

    return {
        "extraction_id": extraction_id,
        "section_id": section_id,
        "content_hash": content_hash,
        "cached": cached,
        "veil_active": protection.active,
        "symbols": symbols,
        "dags": dags,
    }


def get_section_symbols_and_dags(
    repository: Any,
    extraction_id: str,
    section_id: str,
    *,
    apply_veil: bool = True,
) -> dict[str, Any]:
    """Instant cached read of symbols & FormulaDAGs for an active section (<20ms)."""
    symbols, dags, content_hash = load_cached_symbols_and_dags(repository, extraction_id, section_id)
    protection = active_veil_protection(repository) if apply_veil else VeilProtection(active=False)
    if apply_veil:
        symbols, dags = filter_veiled_symbols_and_dags(
            symbols, dags, protection, extraction_id=extraction_id
        )
    return {
        "extraction_id": extraction_id,
        "section_id": section_id,
        "content_hash": content_hash,
        "cached": bool(content_hash),
        "veil_active": protection.active,
        "symbols": symbols,
        "dags": dags,
    }


__all__ = [
    "FormulaDagCycleError",
    "FormulaDagError",
    "PRODUCER_PALETTE",
    "VEILED_GLOSS_PLACEHOLDER",
    "VEILED_SYMBOL_PLACEHOLDER",
    "VeilProtection",
    "active_veil_protection",
    "build_wigglystuff_formula_dag",
    "compute_section_content_hash",
    "ensure_section_symbols_and_dags",
    "extract_symbols_and_dags_deterministic",
    "filter_veiled_symbols_and_dags",
    "get_section_symbols_and_dags",
    "load_cached_symbols_and_dags",
    "normalize_symbol_key",
    "persist_symbols_and_dags",
    "split_lhs",
    "strip_notes",
    "validate_and_layout_formula_dag",
]
