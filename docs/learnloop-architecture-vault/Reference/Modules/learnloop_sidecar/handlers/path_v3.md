---
title: "learnloop_sidecar.handlers.path_v3"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop_sidecar/handlers/path_v3.py"
source_paths:
  - "src/learnloop_sidecar/handlers/path_v3.py"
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
  - "learnloop_sidecar.handlers.path_v3 module"
  - "src/learnloop_sidecar/handlers/path_v3.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/adapter"
  - "package/learnloop-sidecar-handlers"
---

# `learnloop_sidecar.handlers.path_v3`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop_sidecar.handlers.path_v3` exists within [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] to own the behavior summarized by its module contract: Reading Path v3 & Goal Posture RPCs (spec §2, §9, WB3-1).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop_sidecar/handlers/path_v3.py](../../../../../../src/learnloop_sidecar/handlers/path_v3.py) |
| Source lines | 182 |
| Owning package | [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `class DeskSetPostureInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/path_v3.py), line 44)
- `class GoalSetPostureInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/path_v3.py), line 49)
- `class AssembleForIntentInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/path_v3.py), line 54)
- `class DependencyTraceInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/path_v3.py), line 66)
- `class PassStateInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/path_v3.py), line 71)
- `class CompletePass1Input(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/path_v3.py), line 77)
- `desk_set_posture_handler(ctx: SidecarContext, params: DeskSetPostureInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/path_v3.py), line 86) — Toggle a desk's workbench posture ('syllabus' | 'quest').
- `goal_set_posture_handler(ctx: SidecarContext, params: GoalSetPostureInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/path_v3.py), line 102) — Persist a goal's workbench posture ('syllabus' | 'quest') in ``goals.yaml`` and reload.
- `desk_assemble_for_intent_handler(ctx: SidecarContext, params: AssembleForIntentInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/path_v3.py), line 117) — Auto-materialize or focus a Desk strip for a Goal LO, Quest milestone, or Today reading block.
- `path_dependency_trace_handler(ctx: SidecarContext, params: DependencyTraceInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/path_v3.py), line 145) — Return Marimo asymmetric upstream blockers and downstream unlocks for a target LO.
- `path_pass_state_handler(ctx: SidecarContext, params: PassStateInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/path_v3.py), line 155) — Read Timeful Pass-1 / Pass-2 state and Pass-2 eligibility for a section.
- `path_complete_pass1_handler(ctx: SidecarContext, params: CompletePass1Input) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/path_v3.py), line 165) — Record Pass-1 completion and optional pre-questions for a section.

### Module constants

- `PATH_V3_RPCS` ([src/learnloop_sidecar/handlers/path_v3.py](../../../../../../src/learnloop_sidecar/handlers/path_v3.py), line 34)

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]] — imports `module`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/curriculum/path_v3|learnloop.curriculum.path_v3]] — imports `dependency_trace`, `get_pass_state`, `record_pass1_complete`; calls `dependency_trace`, `get_pass_state`, `record_pass1_complete`
- [[Reference/Modules/learnloop/desks/posture|learnloop.desks.posture]] — imports `assemble_for_intent`, `set_desk_posture`, `set_goal_posture`; calls `assemble_for_intent`, `set_desk_posture`, `set_goal_posture`
- [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/dto|learnloop_sidecar.dto]] — imports `ParamsModel`, `Verbatim`, `versioned`; calls `Verbatim`, `versioned`
- [[Reference/Modules/learnloop_sidecar/errors|learnloop_sidecar.errors]] — imports `SidecarError`; calls `SidecarError`
- [[Reference/Modules/learnloop_sidecar/registry|learnloop_sidecar.registry]] — imports `method`; calls `method`

### Platform and third-party dependencies

- Standard library: `__future__`, `typing`
- Third party: `pydantic`

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]
- [[Import Canonical Sources]]
- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_path_and_km.py](../../../../../../tests/test_wb3_path_and_km.py) — direct import
  - `test_path_v3_sidecar_rpcs_registered_and_callable`

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop_sidecar/handlers/path_v3.py](../../../../../../src/learnloop_sidecar/handlers/path_v3.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
