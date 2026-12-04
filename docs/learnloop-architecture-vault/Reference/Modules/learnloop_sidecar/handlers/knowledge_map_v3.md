---
title: "learnloop_sidecar.handlers.knowledge_map_v3"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop_sidecar/handlers/knowledge_map_v3.py"
source_paths:
  - "src/learnloop_sidecar/handlers/knowledge_map_v3.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop_sidecar.handlers"
layer: "adapter"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
  - "Import Canonical Sources"
  - "Process Model Output"
  - "Inspect Persistent State"
aliases:
  - "learnloop_sidecar.handlers.knowledge_map_v3 module"
  - "src/learnloop_sidecar/handlers/knowledge_map_v3.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/adapter"
  - "package/learnloop-sidecar-handlers"
---

# `learnloop_sidecar.handlers.knowledge_map_v3`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop_sidecar.handlers.knowledge_map_v3` exists within [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] to own the behavior summarized by its module contract: Knowledge Map Transparency v3 RPCs (spec §5 KM, §9, WB3-6).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop_sidecar/handlers/knowledge_map_v3.py](../../../../../../src/learnloop_sidecar/handlers/knowledge_map_v3.py) |
| Source lines | 126 |
| Owning package | [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `class ProgressSummaryInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/knowledge_map_v3.py), line 36)
- `class DeltaSnapshotInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/knowledge_map_v3.py), line 41)
- `class CapabilityReceiptsInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/knowledge_map_v3.py), line 45)
  - `_require_target(self) -> CapabilityReceiptsInput` (line 50; internal)
  - `resolved_id(self) -> str` (line 56; public)
- `class DependencyConeInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/knowledge_map_v3.py), line 60)
- `certified_since(vault: Any, repository: Any) -> Callable[[str, Iterable[str]], dict[str, dict[str, Any]]]` ([source](../../../../../../src/learnloop_sidecar/handlers/knowledge_map_v3.py), line 64) — Certification crossings as the knowledge map and the wrap-up read them: the LOs demonstrated now that were not at ``after``, each dated by its certifying attempt, from a replay of the grading ledger as it stood (``reader.recap.demonstrated_since``), never from a ledger cell's la…
- `knowledge_map_progress_summary_handler(ctx: SidecarContext, params: ProgressSummaryInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/knowledge_map_v3.py), line 79) — Return ``Recently Moved to ●`` strip items and pending cold check count.
- `knowledge_map_delta_snapshot_handler(ctx: SidecarContext, params: DeltaSnapshotInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/knowledge_map_v3.py), line 92) — Return before-depth at ``now - window_days`` vs.
- `knowledge_map_capability_receipts_handler(ctx: SidecarContext, params: CapabilityReceiptsInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/knowledge_map_v3.py), line 105) — Return ordered capability receipt timeline for a facet or learning object.
- `knowledge_map_dependency_cone_handler(ctx: SidecarContext, params: DependencyConeInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/knowledge_map_v3.py), line 118) — Return upstream prerequisite cone and downstream unlock cone IDs.

### Module constants

- `KNOWLEDGE_MAP_V3_RPCS` ([src/learnloop_sidecar/handlers/knowledge_map_v3.py](../../../../../../src/learnloop_sidecar/handlers/knowledge_map_v3.py), line 28)

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]] — imports `module`
- [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]] — imports `certified_since`; statically calls `certified_since`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/curriculum/knowledge_map_transparency|learnloop.curriculum.knowledge_map_transparency]] — imports `capability_receipts`, `delta_snapshot`, `dependency_cone`, `progress_summary`; calls `capability_receipts`, `delta_snapshot`, `dependency_cone`, `progress_summary`
- [[Reference/Modules/learnloop/reader/recap|learnloop.reader.recap]] — imports `demonstrated_since`; calls `demonstrated_since`
- [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/dto|learnloop_sidecar.dto]] — imports `ParamsModel`, `versioned`; calls `versioned`
- [[Reference/Modules/learnloop_sidecar/registry|learnloop_sidecar.registry]] — imports `method`; calls `method`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `typing`
- Third party: `pydantic`

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]
- [[Import Canonical Sources]]
- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]], [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_path_and_km.py](../../../../../../tests/test_wb3_path_and_km.py) — direct import
  - `test_knowledge_map_v3_sidecar_rpcs`
- [tests/test_wrap_up_receipts_follow_certification_crossings.py](../../../../../../tests/test_wrap_up_receipts_follow_certification_crossings.py) — direct import
  - `test_an_answer_takes_no_credit_from_a_certification_made_in_a_later_session`

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop_sidecar/handlers/knowledge_map_v3.py](../../../../../../src/learnloop_sidecar/handlers/knowledge_map_v3.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
