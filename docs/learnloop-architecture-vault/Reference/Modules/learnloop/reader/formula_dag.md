---
title: "learnloop.reader.formula_dag"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/reader/formula_dag.py"
source_paths:
  - "src/learnloop/reader/formula_dag.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.reader"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Reader to Practice Workflow"
aliases:
  - "learnloop.reader.formula_dag module"
  - "src/learnloop/reader/formula_dag.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-reader"
---

# `learnloop.reader.formula_dag`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/reader/_package|learnloop.reader]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.reader.formula_dag` exists within [[Reference/Modules/learnloop/reader/_package|learnloop.reader]] to own the behavior summarized by its module contract: ScholarPhi symbol glosses & wigglystuff-compatible FormulaDAG (WB3 FI1).

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/reader/formula_dag.py](../../../../../../src/learnloop/reader/formula_dag.py) |
| Source lines | 1093 |
| Owning package | [[Reference/Modules/learnloop/reader/_package|learnloop.reader]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class FormulaDagError(ValueError)` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 79) — Validation error for a FormulaDAG specification.
- `class FormulaDagCycleError(FormulaDagError)` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 83) — Raised when ``\use{name}`` references form a cycle.
  - `__init__(self, cycle: Sequence[str]) -> None` (line 86; internal)
- `class VeilProtection` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 92) — Active cold-check veil state derived from ``check_administrations`` & ``check_veil_sets``.
  - `is_span_veiled(self, span_id: str | None, *, extraction_id: str | None=None) -> bool` (line 101; public)
  - `is_lo_veiled(self, lo_id: str | None) -> bool` (line 110; public)
  - `is_protected(self, *, span_id: str | None=None, lo_id: str | None=None, extraction_id: str | None=None) -> bool` (line 115; public)
- `normalize_symbol_key(symbol_latex: str) -> str` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 125) — Canonical lookup key for a LaTeX symbol expression.
- `split_lhs(tex: str) -> tuple[str, str] | None` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 149) — Split ``tex`` at its first top-level ``=`` (outside braces), matching wigglystuff.
- `strip_notes(tex: str) -> str` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 164) — Unwrap ``\note{name}{body}`` into ``body``.
- `validate_and_layout_formula_dag(dag_payload: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 213) — Validate a FormulaDAG payload, infer ``\use{name}`` edges, reject cycles, and assign topological rows.
- `compute_section_content_hash(spans: Sequence[Any]) -> str` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 441) — Deterministic SHA-256 content hash over a section's ordered spans.
- `extract_symbols_and_dags_deterministic(spans: Sequence[Any], *, section_id: str | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 472) — Deterministically extract symbol definitions and FormulaDAGs from section spans.
- `active_veil_protection(repository: Any) -> VeilProtection` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 624) — Read active cold-check veil sets from ``check_administrations`` and ``check_veil_sets``.
- `filter_veiled_symbols_and_dags(symbols: Sequence[Mapping[str, Any]], dags: Sequence[Mapping[str, Any]], protection: VeilProtection, *, extraction_id: str | None=None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 669) — Mask any symbol gloss or FormulaDAG node overlapping an active cold-check veil set.
- `build_wigglystuff_formula_dag(dag_payload: Mapping[str, Any], fn_map: Mapping[str, Callable[..., float]] | None=None, *, legend: bool=True, theme: str='auto') -> Any` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 757) — Construct a real ``wigglystuff.FormulaDAG`` widget from a validated DAG payload.
- `load_cached_symbols_and_dags(repository: Any, extraction_id: str, section_id: str, *, content_hash: str | None=None) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str | None]` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 828) — Read cached ``source_symbol_defs`` and ``source_formula_dags`` for a section (<20ms read).
- `persist_symbols_and_dags(repository: Any, extraction_id: str, section_id: str, content_hash: str, symbols: Sequence[Mapping[str, Any]], dags: Sequence[Mapping[str, Any]], *, judgment_ref: str | None=None, clock: Clock | None=None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 900) — Append extracted symbol defs and FormulaDAGs to SQLite (append-only RECEIPT).
- `ensure_section_symbols_and_dags(repository: Any, extraction_id: str, section_id: str, *, spans: Sequence[Any] | None=None, llm_enricher: Callable[[list[dict[str, Any]], dict[str, Any]], dict[str, Any] | None] | None=None, clock: Clock | None=None, apply_veil: bool=True) -> dict[str, Any]` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 969) — Ensure symbols & FormulaDAGs are extracted and cached for ``(extraction_id, section_id)``.
- `get_section_symbols_and_dags(repository: Any, extraction_id: str, section_id: str, *, apply_veil: bool=True) -> dict[str, Any]` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 1048) — Instant cached read of symbols & FormulaDAGs for an active section (<20ms).

### Module constants

- `_USE_RE` ([src/learnloop/reader/formula_dag.py](../../../../../../src/learnloop/reader/formula_dag.py), line 35)
- `_TANGLE_RE` ([src/learnloop/reader/formula_dag.py](../../../../../../src/learnloop/reader/formula_dag.py), line 36)
- `_NOTE_RE` ([src/learnloop/reader/formula_dag.py](../../../../../../src/learnloop/reader/formula_dag.py), line 37)
- `_NAME_RE` ([src/learnloop/reader/formula_dag.py](../../../../../../src/learnloop/reader/formula_dag.py), line 38)
- `_DISPLAY_MATH_RE` ([src/learnloop/reader/formula_dag.py](../../../../../../src/learnloop/reader/formula_dag.py), line 41)
- `_INLINE_MATH_RE` ([src/learnloop/reader/formula_dag.py](../../../../../../src/learnloop/reader/formula_dag.py), line 46)
- `_EQ_LABEL_RE` ([src/learnloop/reader/formula_dag.py](../../../../../../src/learnloop/reader/formula_dag.py), line 47)
- `_PROSE_DEF_RE` ([src/learnloop/reader/formula_dag.py](../../../../../../src/learnloop/reader/formula_dag.py), line 51)
- `_SIGN_CONVENTION_RE` ([src/learnloop/reader/formula_dag.py](../../../../../../src/learnloop/reader/formula_dag.py), line 56)
- `PRODUCER_PALETTE` ([src/learnloop/reader/formula_dag.py](../../../../../../src/learnloop/reader/formula_dag.py), line 63)
- `_NEUTRAL_COLOR` ([src/learnloop/reader/formula_dag.py](../../../../../../src/learnloop/reader/formula_dag.py), line 73)
- `VEILED_GLOSS_PLACEHOLDER` ([src/learnloop/reader/formula_dag.py](../../../../../../src/learnloop/reader/formula_dag.py), line 75)
- `VEILED_SYMBOL_PLACEHOLDER` ([src/learnloop/reader/formula_dag.py](../../../../../../src/learnloop/reader/formula_dag.py), line 76)

### Explicit exports

`__all__` declares:

- `FormulaDagCycleError`
- `FormulaDagError`
- `PRODUCER_PALETTE`
- `VEILED_GLOSS_PLACEHOLDER`
- `VEILED_SYMBOL_PLACEHOLDER`
- `VeilProtection`
- `active_veil_protection`
- `build_wigglystuff_formula_dag`
- `compute_section_content_hash`
- `ensure_section_symbols_and_dags`
- `extract_symbols_and_dags_deterministic`
- `filter_veiled_symbols_and_dags`
- `get_section_symbols_and_dags`
- `load_cached_symbols_and_dags`
- `normalize_symbol_key`
- `persist_symbols_and_dags`
- `split_lhs`
- `strip_notes`
- `validate_and_layout_formula_dag`

## Internal implementation anchors

- `_slug_formula_name(raw: str, existing: set[str]) -> str` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 132) — Convert a LaTeX symbol or label into a valid wigglystuff formula name.
- `_find_cycle(names: Sequence[str], edges: Sequence[tuple[str, str]]) -> list[str] | None` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 184)
- `_truncate_words(text: str, max_words: int=14) -> str` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 373)
- `_extract_math_fragments(text: str) -> list[tuple[str, bool]]` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 380) — Return ``[(latex, is_display), ...]`` from a span's text.
- `_extract_eq_label(text: str) -> str | None` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 400)
- `_extract_convention_note(text: str) -> str | None` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 413)
- `_span_fields(span: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 425)
- `_rhs_references_symbol(rhs: str, symbol: str) -> bool` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 451) — Check whether ``symbol`` appears as a standalone math token in ``rhs``.
- `_replace_symbol_with_use(rhs: str, symbol: str, producer_name: str) -> str` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 462)
- `_spans_for_section(repository: Any, extraction_id: str, section_id: str) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/reader/formula_dag.py), line 810)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/reader/flow_scaffolds|learnloop.reader.flow_scaffolds]] — imports `VEILED_GLOSS_PLACEHOLDER`, `VeilProtection`, `active_veil_protection`, `compute_section_content_hash`; statically calls `VeilProtection`, `active_veil_protection`, `compute_section_content_hash`
- [[Reference/Modules/learnloop_sidecar/handlers/source_flow|learnloop_sidecar.handlers.source_flow]] — imports `module`; statically calls `ensure_section_symbols_and_dags`, `get_section_symbols_and_dags`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/check_administrations|learnloop.db.stores.check_administrations]] — imports `module`; calls `open_administration`, `table_present`, `veil_sets`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `hashlib`, `json`, `re`, `typing`
- Third party: `wigglystuff`

## Larger workflow participation

Use this module in context through:

- [[Reader to Practice Workflow]]

Static participation evidence comes from [[Reference/Modules/learnloop/reader/flow_scaffolds|learnloop.reader.flow_scaffolds]], [[Reference/Modules/learnloop_sidecar/handlers/source_flow|learnloop_sidecar.handlers.source_flow]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_source_flow.py](../../../../../../tests/test_wb3_source_flow.py) — direct import
  - `test_deterministic_extraction_wires_symbols_and_formula_dag`
  - `test_ensure_symbols_caches_and_veils_without_leakage`
  - `test_filter_veiled_by_lo_id_and_root_span`
  - `test_formula_dag_rejects_cycles_and_respects_min_row`
  - `test_paperweaver_bridge_and_scim_facets_caching_and_veiling`
  - `test_real_wigglystuff_formula_dag_instantiation`

## Modification guidance

- Change formula dag policy here when reader owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/reader/formula_dag.py](../../../../../../src/learnloop/reader/formula_dag.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
