---
title: "learnloop_sidecar.delayed_check_doors"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop_sidecar/delayed_check_doors.py"
source_paths:
  - "src/learnloop_sidecar/delayed_check_doors.py"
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
  - "learnloop_sidecar.delayed_check_doors module"
  - "src/learnloop_sidecar/delayed_check_doors.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/adapter"
  - "package/learnloop-sidecar"
---

# `learnloop_sidecar.delayed_check_doors`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop_sidecar.delayed_check_doors` exists within [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] to own the behavior summarized by its module contract: The sidecar's refusal of a lesson's delayed check at every method that takes an item id (teacher TE6).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop_sidecar/delayed_check_doors.py](../../../../../src/learnloop_sidecar/delayed_check_doors.py) |
| Source lines | 76 |
| Owning package | [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `delayed_check_refusal(repository: Any, method: str, params: Any) -> str | None` ([source](../../../../../src/learnloop_sidecar/delayed_check_doors.py), line 46) — The refusal a method gets for an item id naming a withheld delayed check, or None (not such a check, or a method open to it).
- `refuse_withheld_delayed_check(ctx: Any, method: str, params: Any) -> None` ([source](../../../../../src/learnloop_sidecar/delayed_check_doors.py), line 69) — Every registered method that takes an item id runs this before its handler (``registry.method``): see :data:`DELAYED_CHECK_OPEN_METHODS`.

### Module constants

- `ITEM_ID_FIELDS` ([src/learnloop_sidecar/delayed_check_doors.py](../../../../../src/learnloop_sidecar/delayed_check_doors.py), line 17)
- `DELAYED_CHECK_OPEN_METHODS` ([src/learnloop_sidecar/delayed_check_doors.py](../../../../../src/learnloop_sidecar/delayed_check_doors.py), line 22)
- `DELAYED_CHECK_OPENED_METHODS` ([src/learnloop_sidecar/delayed_check_doors.py](../../../../../src/learnloop_sidecar/delayed_check_doors.py), line 40)

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/registry|learnloop_sidecar.registry]] — imports `ITEM_ID_FIELDS`, `refuse_withheld_delayed_check`; statically calls `refuse_withheld_delayed_check`

## Dependencies

### LearnLoop dependencies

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

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/registry|learnloop_sidecar.registry]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_teacher_te6_published_doors.py](../../../../../tests/test_teacher_te6_published_doors.py) — direct import
  - `test_every_method_that_takes_an_item_is_refused_a_withheld_check_unless_reviewed`

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop_sidecar/delayed_check_doors.py](../../../../../src/learnloop_sidecar/delayed_check_doors.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
