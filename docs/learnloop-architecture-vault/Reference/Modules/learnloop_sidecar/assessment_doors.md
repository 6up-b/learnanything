---
title: "learnloop_sidecar.assessment_doors"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop_sidecar/assessment_doors.py"
source_paths:
  - "src/learnloop_sidecar/assessment_doors.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop_sidecar"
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
  - "learnloop_sidecar.assessment_doors module"
  - "src/learnloop_sidecar/assessment_doors.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/adapter"
  - "package/learnloop-sidecar"
---

# `learnloop_sidecar.assessment_doors`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop_sidecar.assessment_doors` exists within [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] to own the behavior summarized by its module contract: The sidecar's door for items an assessment holds: every method that takes an item id refuses a held one unless it administers it (owner, 2026-12-03: a lesson's delayed check is held as an exam item is, so all help is refused).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop_sidecar/assessment_doors.py](../../../../../src/learnloop_sidecar/assessment_doors.py) |
| Source lines | 130 |
| Owning package | [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `held_refusal(repository: Any, method: str, params: Any) -> tuple[str, str] | None` ([source](../../../../../src/learnloop_sidecar/assessment_doors.py), line 64) — ``(code, message)`` for a method naming a held item it does not administer, or None.
- `held_attempt_refusal(repository: Any, method: str, params: Any) -> tuple[str, str] | None` ([source](../../../../../src/learnloop_sidecar/assessment_doors.py), line 91) — ``(code, message)`` for a method naming an attempt on a held item it does not show safely, or None.
- `refuse_held_attempt(ctx: Any, method: str, params: Any) -> None` ([source](../../../../../src/learnloop_sidecar/assessment_doors.py), line 115) — Every registered method that takes an attempt id runs this before its handler (``registry.method``): see :data:`HELD_ATTEMPT_METHODS`.
- `refuse_held_item(ctx: Any, method: str, params: Any) -> None` ([source](../../../../../src/learnloop_sidecar/assessment_doors.py), line 124) — Every registered method that takes an item id runs this before its handler (``registry.method``): see :data:`ADMINISTRATION_METHODS`.

### Module constants

- `ITEM_ID_FIELDS` ([src/learnloop_sidecar/assessment_doors.py](../../../../../src/learnloop_sidecar/assessment_doors.py), line 20)
- `ASSESSMENT_HELD` ([src/learnloop_sidecar/assessment_doors.py](../../../../../src/learnloop_sidecar/assessment_doors.py), line 22)
- `ADMINISTRATION_METHODS` ([src/learnloop_sidecar/assessment_doors.py](../../../../../src/learnloop_sidecar/assessment_doors.py), line 26)
- `OPENED_CHECK_METHODS` ([src/learnloop_sidecar/assessment_doors.py](../../../../../src/learnloop_sidecar/assessment_doors.py), line 45)
- `WITHDRAWN_MESSAGE` ([src/learnloop_sidecar/assessment_doors.py](../../../../../src/learnloop_sidecar/assessment_doors.py), line 50)
- `ATTEMPT_ID_FIELDS` ([src/learnloop_sidecar/assessment_doors.py](../../../../../src/learnloop_sidecar/assessment_doors.py), line 53)
- `HELD_ATTEMPT_METHODS` ([src/learnloop_sidecar/assessment_doors.py](../../../../../src/learnloop_sidecar/assessment_doors.py), line 57)

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/inspector|learnloop_sidecar.handlers.inspector]] — imports `refuse_held_attempt`; statically calls `refuse_held_attempt`
- [[Reference/Modules/learnloop_sidecar/handlers/practice|learnloop_sidecar.handlers.practice]] — imports `ASSESSMENT_HELD`
- [[Reference/Modules/learnloop_sidecar/handlers/workbench_help|learnloop_sidecar.handlers.workbench_help]] — imports `ASSESSMENT_HELD`
- [[Reference/Modules/learnloop_sidecar/registry|learnloop_sidecar.registry]] — imports `ATTEMPT_ID_FIELDS`, `ITEM_ID_FIELDS`, `refuse_held_attempt`, `refuse_held_item`; statically calls `refuse_held_attempt`, `refuse_held_item`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]] — imports `HELD_CHECK`, `HELD_REFUSALS`, `held_items`; calls `held_items`
- [[Reference/Modules/learnloop/followup_serve/delayed_access|learnloop.followup_serve.delayed_access]] — imports `module`; calls `access`
- [[Reference/Modules/learnloop/followup_serve/identity|learnloop.followup_serve.identity]] — imports `module`
- [[Reference/Modules/learnloop_sidecar/errors|learnloop_sidecar.errors]] — imports `SidecarError`; calls `SidecarError`

### Platform and third-party dependencies

- Standard library: `__future__`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]
- [[Import Canonical Sources]]
- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/inspector|learnloop_sidecar.handlers.inspector]], [[Reference/Modules/learnloop_sidecar/handlers/practice|learnloop_sidecar.handlers.practice]], [[Reference/Modules/learnloop_sidecar/handlers/workbench_help|learnloop_sidecar.handlers.workbench_help]], [[Reference/Modules/learnloop_sidecar/registry|learnloop_sidecar.registry]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_assessment_hold_census.py](../../../../../tests/test_assessment_hold_census.py) — direct import
  - `test_every_method_that_takes_an_attempt_refuses_one_on_a_held_item_unless_it_shows_only_the_submission`
  - `test_every_method_that_takes_an_item_refuses_a_held_one_unless_it_administers_it`
- [tests/test_check_view_veil.py](../../../../../tests/test_check_view_veil.py) — direct import
  - `test_the_door_runs_inside_the_held_item_door`

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop_sidecar/assessment_doors.py](../../../../../src/learnloop_sidecar/assessment_doors.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
