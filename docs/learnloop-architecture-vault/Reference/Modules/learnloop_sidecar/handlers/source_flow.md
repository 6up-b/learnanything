---
title: "learnloop_sidecar.handlers.source_flow"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop_sidecar/handlers/source_flow.py"
source_paths:
  - "src/learnloop_sidecar/handlers/source_flow.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop_sidecar.handlers"
layer: "adapter"
concepts:
  - "Architecture Overview"
workflows:
  - "Import Canonical Sources"
  - "Build a Study Map"
aliases:
  - "learnloop_sidecar.handlers.source_flow module"
  - "src/learnloop_sidecar/handlers/source_flow.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/adapter"
  - "package/learnloop-sidecar-handlers"
---

# `learnloop_sidecar.handlers.source_flow`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop_sidecar.handlers.source_flow` exists within [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] to own the behavior summarized by its module contract: Reader Workbench v3 RPCs for In-Text Flow Instruments & FormulaDAG (FI1–FI4).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop_sidecar/handlers/source_flow.py](../../../../../../src/learnloop_sidecar/handlers/source_flow.py) |
| Source lines | 274 |
| Owning package | [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `class EnsureSymbolsInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 50)
- `class SymbolJobInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 56)
- `class GetSymbolsInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 60)
- `class SectionBridgeInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 65)
- `class SkimFacetsInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 70)
- `class FluidPeekInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 75)
- `class CiteSeeBadgesInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 82)
- `source_flow_ensure_symbols(ctx: SidecarContext, params: EnsureSymbolsInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 132) — Ensure symbol definitions and FormulaDAGs exist for a section (polled job on miss).
- `source_flow_symbol_job(ctx: SidecarContext, params: SymbolJobInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 186) — Non-blocking poll of a ``source.flow.ensure_symbols`` job.
- `source_flow_get_symbols(ctx: SidecarContext, params: GetSymbolsInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 200) — Instant cached read of symbols, glosses, and FormulaDAGs for an active section.
- `source_flow_section_bridge(ctx: SidecarContext, params: SectionBridgeInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 213) — Return cached or freshly built PaperWeaver bridge for a section.
- `source_flow_skim_facets(ctx: SidecarContext, params: SkimFacetsInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 227) — Return cached or freshly extracted Scim faceted skim tags for a section.
- `source_flow_fluid_peek(ctx: SidecarContext, params: FluidPeekInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 240) — Resolve an inline Fluid Documents peek for a span or cross-reference (veil-aware).
- `source_flow_citesee_badges(ctx: SidecarContext, params: CiteSeeBadgesInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 261) — Resolve CiteSee inline personal provenance badges for a section (veil-aware).

### Module constants

- `SOURCE_FLOW_RPCS` ([src/learnloop_sidecar/handlers/source_flow.py](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 35)
- `KIND` ([src/learnloop_sidecar/handlers/source_flow.py](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 45)
- `_REGISTRY` ([src/learnloop_sidecar/handlers/source_flow.py](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 46)
- `MAX_RUNNING_FLOW_JOBS` ([src/learnloop_sidecar/handlers/source_flow.py](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 47)

### Explicit exports

`__all__` declares:

- `SOURCE_FLOW_RPCS`

## Internal implementation anchors

- `_jobs(ctx: SidecarContext) -> PJ.PolledJobs` ([source](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 87)
- `_job_payload(job_id: str, state: dict[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 91)
- `_known_payload(known: PJ.PolledJob | PJ.Receipt) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/source_flow.py), line 115)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]] — imports `module`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/reader/flow_scaffolds|learnloop.reader.flow_scaffolds]] — imports `module`; calls `get_or_build_section_bridge`, `get_or_build_skim_facets`, `resolve_citesee_badges`, `resolve_fluid_peek`
- [[Reference/Modules/learnloop/reader/formula_dag|learnloop.reader.formula_dag]] — imports `module`; calls `ensure_section_symbols_and_dags`, `get_section_symbols_and_dags`
- [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/dto|learnloop_sidecar.dto]] — imports `ParamsModel`, `versioned`; calls `versioned`
- [[Reference/Modules/learnloop_sidecar/errors|learnloop_sidecar.errors]] — imports `SidecarError`; calls `SidecarError`
- [[Reference/Modules/learnloop_sidecar/polled_jobs|learnloop_sidecar.polled_jobs]] — imports `module`; calls `registry`, `vault_key`
- [[Reference/Modules/learnloop_sidecar/registry|learnloop_sidecar.registry]] — imports `method`; calls `method`

### Platform and third-party dependencies

- Standard library: `__future__`, `typing`
- Third party: `pydantic`

## Larger workflow participation

Use this module in context through:

- [[Import Canonical Sources]]
- [[Build a Study Map]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_source_flow.py](../../../../../../tests/test_wb3_source_flow.py) — direct import
  - `test_sidecar_source_flow_handlers_end_to_end`

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop_sidecar/handlers/source_flow.py](../../../../../../src/learnloop_sidecar/handlers/source_flow.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
