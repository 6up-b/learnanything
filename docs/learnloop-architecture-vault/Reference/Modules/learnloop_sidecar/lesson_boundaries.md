---
title: "learnloop_sidecar.lesson_boundaries"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop_sidecar/lesson_boundaries.py"
source_paths:
  - "src/learnloop_sidecar/lesson_boundaries.py"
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
  - "learnloop_sidecar.lesson_boundaries module"
  - "src/learnloop_sidecar/lesson_boundaries.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/adapter"
  - "package/learnloop-sidecar"
---

# `learnloop_sidecar.lesson_boundaries`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop_sidecar.lesson_boundaries` exists within [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] to own the behavior summarized by its module contract: Teacher v2 TE8a: the desktop boundaries at which open lessons leave partial receipts (``teacher.open_lessons``).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop_sidecar/lesson_boundaries.py](../../../../../src/learnloop_sidecar/lesson_boundaries.py) |
| Source lines | 55 |
| Owning package | [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `at_boundary(ctx: Any, vault: Any, repository: Any, boundary: str, *, clock: Any=None) -> None` ([source](../../../../../src/learnloop_sidecar/lesson_boundaries.py), line 22) — The open lessons' partial receipts at ``boundary`` (``open_lessons.BOUNDARIES``), after the operation's response is built; never raises.

### Module constants

- `LOG` ([src/learnloop_sidecar/lesson_boundaries.py](../../../../../src/learnloop_sidecar/lesson_boundaries.py), line 19)

### Explicit exports

`__all__` declares:

- `at_boundary`

## Internal implementation anchors

- `_waiter_spawner(ctx: Any) -> Any` ([source](../../../../../src/learnloop_sidecar/lesson_boundaries.py), line 40) — How a boundary that met a running lesson step starts its debt's waiter: a job of this context, so closing the context stops the wait (the debt stays in the database for the next admission or boundary).

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]] — imports `at_boundary`; statically calls `at_boundary`
- [[Reference/Modules/learnloop_sidecar/handlers/daily_plan|learnloop_sidecar.handlers.daily_plan]] — imports `at_boundary`; statically calls `at_boundary`
- [[Reference/Modules/learnloop_sidecar/handlers/sessions|learnloop_sidecar.handlers.sessions]] — imports `at_boundary`; statically calls `at_boundary`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/db/writer_fence|learnloop.db.writer_fence]] — imports `module`
- [[Reference/Modules/learnloop/teacher/open_lessons|learnloop.teacher.open_lessons]] — imports `module`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; calls `partial_receipts_at`
- [[Reference/Modules/learnloop_sidecar/background_jobs|learnloop_sidecar.background_jobs]] — imports `background_jobs`; calls `background_jobs`

### Platform and third-party dependencies

- Standard library: `__future__`, `logging`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]
- [[Import Canonical Sources]]
- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]], [[Reference/Modules/learnloop_sidecar/handlers/daily_plan|learnloop_sidecar.handlers.daily_plan]], [[Reference/Modules/learnloop_sidecar/handlers/sessions|learnloop_sidecar.handlers.sessions]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_teacher_te8a_sidecar_boundaries.py](../../../../../tests/test_teacher_te8a_sidecar_boundaries.py) — direct import
  - `test_the_hooks_write_for_real_and_a_phones_request_writes_nothing`

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop_sidecar/lesson_boundaries.py](../../../../../src/learnloop_sidecar/lesson_boundaries.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
