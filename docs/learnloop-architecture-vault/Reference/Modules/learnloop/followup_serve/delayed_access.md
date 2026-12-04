---
title: "learnloop.followup_serve.delayed_access"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/followup_serve/delayed_access.py"
source_paths:
  - "src/learnloop/followup_serve/delayed_access.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.followup_serve"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.followup_serve.delayed_access module"
  - "src/learnloop/followup_serve/delayed_access.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-followup-serve"
---

# `learnloop.followup_serve.delayed_access`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/followup_serve/_package|learnloop.followup_serve]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.followup_serve.delayed_access` exists within [[Reference/Modules/learnloop/followup_serve/_package|learnloop.followup_serve]] to own the behavior summarized by its module contract: A lesson's generated delayed check at its own door: its lifecycle state (teacher TE6; FG1 §4.2's ``lesson_delayed`` row; spec_teacher_v2 §7.2).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/followup_serve/delayed_access.py](../../../../../../src/learnloop/followup_serve/delayed_access.py) |
| Source lines | 37 |
| Owning package | [[Reference/Modules/learnloop/followup_serve/_package|learnloop.followup_serve]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `access(repository: Any, item_id: str) -> str | None` ([source](../../../../../../src/learnloop/followup_serve/delayed_access.py), line 30) — The item's state, or None when it is not a lesson's delayed check.

### Module constants

- `SOURCE` ([src/learnloop/followup_serve/delayed_access.py](../../../../../../src/learnloop/followup_serve/delayed_access.py), line 26)

### Explicit exports

`__all__` declares:

- `ANSWERED`
- `RESERVED`
- `SERVED`
- `SOURCE`
- `WITHDRAWN`
- `access`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/followup_serve/identity|learnloop.followup_serve.identity]] — imports `module`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]] — imports `module`; statically calls `access`
- [[Reference/Modules/learnloop_sidecar/assessment_doors|learnloop_sidecar.assessment_doors]] — imports `module`; statically calls `access`
- [[Reference/Modules/learnloop_sidecar/serving|learnloop_sidecar.serving]] — imports `module`; statically calls `access`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/db/stores/assessment_hold|learnloop.db.stores.assessment_hold]] — imports `module`; calls `delayed_check_states`

### Platform and third-party dependencies

- Standard library: `__future__`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/followup_serve/identity|learnloop.followup_serve.identity]], [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]], [[Reference/Modules/learnloop_sidecar/assessment_doors|learnloop_sidecar.assessment_doors]], [[Reference/Modules/learnloop_sidecar/serving|learnloop_sidecar.serving]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_assessment_hold_readers.py](../../../../../../tests/test_assessment_hold_readers.py) — direct import
  - `test_a_pending_import_check_on_an_item_held_for_good_ends_not_verified`
- [tests/test_teacher_te6_content_access.py](../../../../../../tests/test_teacher_te6_content_access.py) — direct import
  - `test_the_decision_names_each_state`

## Modification guidance

- Make changes here when the responsibility remains delayed access within learnloop.followup_serve; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/followup_serve/delayed_access.py](../../../../../../src/learnloop/followup_serve/delayed_access.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
