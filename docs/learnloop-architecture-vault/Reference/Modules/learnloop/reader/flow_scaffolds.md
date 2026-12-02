---
title: "learnloop.reader.flow_scaffolds"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/reader/flow_scaffolds.py"
source_paths:
  - "src/learnloop/reader/flow_scaffolds.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.reader"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Reader to Practice Workflow"
aliases:
  - "learnloop.reader.flow_scaffolds module"
  - "src/learnloop/reader/flow_scaffolds.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-reader"
---

# `learnloop.reader.flow_scaffolds`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/reader/_package|learnloop.reader]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.reader.flow_scaffolds` exists within [[Reference/Modules/learnloop/reader/_package|learnloop.reader]] to own the behavior summarized by its module contract: In-text flow scaffolds: PaperWeaver bridges, Scim facets, Fluid peeks & CiteSee badges (WB3 FI2–FI4).

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/reader/flow_scaffolds.py](../../../../../../src/learnloop/reader/flow_scaffolds.py) |
| Source lines | 832 |
| Owning package | [[Reference/Modules/learnloop/reader/_package|learnloop.reader]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `get_or_build_section_bridge(repository: Any, extraction_id: str, section_id: str, *, vault: Any=None, spans: Sequence[Any] | None=None, demonstrated_los: Sequence[Mapping[str, Any]] | None=None, llm_builder: Callable[[list[dict[str, Any]], list[dict[str, Any]]], Mapping[str, Any] | None] | None=None, clock: Clock | None=None, apply_veil: bool=True) -> dict[str, Any]` ([source](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 330) — Build and cache a 1–2 line PaperWeaver bridge grounded in demonstrated ``●`` LOs.
- `get_or_build_skim_facets(repository: Any, extraction_id: str, section_id: str, *, spans: Sequence[Any] | None=None, llm_tagger: Callable[[list[dict[str, Any]]], Mapping[str, Any] | None] | None=None, clock: Clock | None=None, apply_veil: bool=True) -> dict[str, Any]` ([source](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 447) — Tag section spans into Scim facets and cache in ``source_section_scaffolds``.
- `resolve_fluid_peek(repository: Any, extraction_id: str, *, target_span_id: str | None=None, target_ref: str | None=None, lo_id: str | None=None, vault: Any=None, apply_veil: bool=True) -> dict[str, Any]` ([source](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 637) — Resolve an inline Fluid Documents interline peek for a span or cross-reference.
- `resolve_citesee_badges(repository: Any, extraction_id: str, section_id: str, *, spans: Sequence[Any] | None=None, explicit_refs: Sequence[Mapping[str, Any]] | None=None, vault: Any=None, apply_veil: bool=True) -> dict[str, Any]` ([source](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 720) — Resolve CiteSee inline ``○ / ◌ / ●`` personal provenance badges for cross-references.

### Module constants

- `SKIM_FACET_KINDS` ([src/learnloop/reader/flow_scaffolds.py](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 34)
- `PROVENANCE_DOTS` ([src/learnloop/reader/flow_scaffolds.py](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 41)
- `_FACET_PATTERNS` ([src/learnloop/reader/flow_scaffolds.py](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 47)
- `_CROSS_REF_RE` ([src/learnloop/reader/flow_scaffolds.py](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 75)
- `_STOPWORDS` ([src/learnloop/reader/flow_scaffolds.py](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 83)

### Explicit exports

`__all__` declares:

- `PROVENANCE_DOTS`
- `SKIM_FACET_KINDS`
- `get_or_build_section_bridge`
- `get_or_build_skim_facets`
- `resolve_citesee_badges`
- `resolve_fluid_peek`

## Internal implementation anchors

- `_span_dict(span: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 90)
- `_spans_for_section(repository: Any, extraction_id: str, section_id: str) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 108)
- `_load_cached_scaffold(repository: Any, extraction_id: str, section_id: str, kind: str, fingerprint: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 126)
- `_save_scaffold(repository: Any, extraction_id: str, section_id: str, kind: str, fingerprint: str, payload: Mapping[str, Any], *, judgment_ref: str | None=None, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 151)
- `_keywords(text: str) -> set[str]` ([source](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 188)
- `_demonstrated_los_from_vault(vault: Any, repository: Any) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 193)
- `_bridge_fingerprint(content_hash: str, demonstrated_los: Sequence[Mapping[str, Any]]) -> str` ([source](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 220)
- `_build_bridge_deterministic(spans: Sequence[Mapping[str, Any]], demonstrated_los: Sequence[Mapping[str, Any]], *, section_title: str | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 226)
- `_apply_veil_to_bridge(payload: Mapping[str, Any], protection: VeilProtection, *, extraction_id: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 289)
- `_classify_span_facets_deterministic(span: Mapping[str, Any]) -> list[str]` ([source](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 403)
- `_build_skim_facets_deterministic(spans: Sequence[Mapping[str, Any]]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 418)
- `_touched_provenance_sets(repository: Any, extraction_id: str) -> tuple[set[str], set[str]]` ([source](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 533) — Return ``(annotated_span_ids, read_section_ids)`` from standing reading & annotation tables.
- `_section_id_for_span(ir: Any, span_id: str | None) -> str | None` ([source](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 573)
- `_provenance_for_target(repository: Any, extraction_id: str, span_id: str | None, *, section_id: str | None=None, lo_id: str | None=None, vault: Any=None, touched: tuple[set[str], set[str]] | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 582)
- `_resolve_block_by_ref(ir: Any, target_ref: str) -> Any | None` ([source](../../../../../../src/learnloop/reader/flow_scaffolds.py), line 620)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/source_flow|learnloop_sidecar.handlers.source_flow]] — imports `module`; statically calls `get_or_build_section_bridge`, `get_or_build_skim_facets`, `resolve_citesee_badges`, `resolve_fluid_peek`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/goals/goal_certification|learnloop.goals.goal_certification]] — imports `lo_certification`; calls `lo_certification`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/reader/formula_dag|learnloop.reader.formula_dag]] — imports `VEILED_GLOSS_PLACEHOLDER`, `VeilProtection`, `active_veil_protection`, `compute_section_content_hash`; calls `VeilProtection`, `active_veil_protection`, `compute_section_content_hash`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `hashlib`, `json`, `re`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Reader to Practice Workflow]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/source_flow|learnloop_sidecar.handlers.source_flow]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_source_flow.py](../../../../../../tests/test_wb3_source_flow.py) — direct import
  - `test_fluid_peek_and_citesee_badges_provenance_and_veiling`
  - `test_paperweaver_bridge_and_scim_facets_caching_and_veiling`

## Modification guidance

- Change flow scaffolds policy here when reader owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/reader/flow_scaffolds.py](../../../../../../src/learnloop/reader/flow_scaffolds.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
