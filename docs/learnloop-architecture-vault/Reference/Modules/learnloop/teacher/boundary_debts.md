---
title: "learnloop.teacher.boundary_debts"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/teacher/boundary_debts.py"
source_paths:
  - "src/learnloop/teacher/boundary_debts.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.teacher"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.teacher.boundary_debts module"
  - "src/learnloop/teacher/boundary_debts.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-teacher"
---

# `learnloop.teacher.boundary_debts`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.teacher.boundary_debts` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: A desktop boundary that meets a running lesson step becomes a durable debt.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/boundary_debts.py](../../../../../../src/learnloop/teacher/boundary_debts.py) |
| Source lines | 215 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class Receipts` ([source](../../../../../../src/learnloop/teacher/boundary_debts.py), line 51) — How the lesson service writes partial receipts, handed in by it (``teacher.service.PARTIAL_RECEIPTS``) so this module never imports the service: ``owed(repository, lesson_id)``, read without a write transaction; ``write(vault, repository, lesson_id, boundary=, origin=, clock=)``…
- `outstanding(repository: Any) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/boundary_debts.py), line 62)
- `record(repository: Any, *, boundary: str, origin: str | None, clock: Clock | None=None) -> str` ([source](../../../../../../src/learnloop/teacher/boundary_debts.py), line 67) — One debt, in its own short transaction.
- `drain(vault: Any, repository: Any, *, by: str, receipts: Receipts, clock: Clock | None=None) -> list[str] | None` ([source](../../../../../../src/learnloop/teacher/boundary_debts.py), line 74) — Repay every outstanding debt: each open lesson's partial receipt and the debts' repaid marks, in one transaction.
- `at_boundary(vault: Any, repository: Any, *, boundary: str, origin: str | None, receipts: Receipts, clock: Clock | None=None, spawn: Callable[..., Any] | None=None) -> list[str]` ([source](../../../../../../src/learnloop/teacher/boundary_debts.py), line 125) — A desktop boundary's partial receipts (module docstring); the lessons written now.
- `wait_and_drain(vault: Any, repository: Any, *, receipts: Receipts, clock: Clock | None=None, cancelled: Callable[[], bool] | None=None) -> list[str] | None` ([source](../../../../../../src/learnloop/teacher/boundary_debts.py), line 171) — The waiter's work: block on the lesson lock held shared, holding nothing else, until the step that kept the boundary out lets go, then repay what is still outstanding (an admission or a boundary may have repaid it first).
- `start_waiter(vault: Any, repository: Any, *, receipts: Receipts, clock: Clock | None=None, spawn: Callable[..., Any] | None=None) -> Any` ([source](../../../../../../src/learnloop/teacher/boundary_debts.py), line 187) — Start :func:`wait_and_drain` in the background.

### Module constants

- `LOG` ([src/learnloop/teacher/boundary_debts.py](../../../../../../src/learnloop/teacher/boundary_debts.py), line 40)
- `BY_WAITER` ([src/learnloop/teacher/boundary_debts.py](../../../../../../src/learnloop/teacher/boundary_debts.py), line 43)
- `BY_ADMISSION` ([src/learnloop/teacher/boundary_debts.py](../../../../../../src/learnloop/teacher/boundary_debts.py), line 44)
- `BY_BOUNDARY` ([src/learnloop/teacher/boundary_debts.py](../../../../../../src/learnloop/teacher/boundary_debts.py), line 45)
- `HOLDER_KIND` ([src/learnloop/teacher/boundary_debts.py](../../../../../../src/learnloop/teacher/boundary_debts.py), line 47)

### Explicit exports

`__all__` declares:

- `BY_ADMISSION`
- `BY_BOUNDARY`
- `BY_WAITER`
- `HOLDER_KIND`
- `Receipts`
- `at_boundary`
- `drain`
- `outstanding`
- `record`
- `start_waiter`
- `wait_and_drain`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `Receipts`, `at_boundary`, `drain`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/lesson_boundary_debts|learnloop.db.stores.lesson_boundary_debts]] — imports `module`; calls `claim`, `insert`, `outstanding`, `unclaim`
- [[Reference/Modules/learnloop/db/writer_fence|learnloop.db.writer_fence]] — imports `module`; calls `current_scope`, `restored_scope`
- [[Reference/Modules/learnloop/teacher/inventory|learnloop.teacher.inventory]] — imports `module`; calls `at_boundary`
- [[Reference/Modules/learnloop/teacher/open_lessons|learnloop.teacher.open_lessons]] — imports `module`; calls `lesson_on`, `may_write`, `write_at_boundary`
- [[Reference/Modules/learnloop/teacher/step_lock|learnloop.teacher.step_lock]] — imports `module`; calls `acquire`, `admission`, `check_order`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `logging`, `threading`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_lesson_steps_ls6a_census.py](../../../../../../tests/test_lesson_steps_ls6a_census.py) — direct import
  - `test_the_export_carries_the_cold_submission_receipts_without_words_and_never_a_boundary_debt`
- [tests/test_lesson_steps_ls6a_debts.py](../../../../../../tests/test_lesson_steps_ls6a_debts.py) — direct import
  - `test_a_boundary_beside_a_step_records_a_debt_its_waiter_repays_when_the_step_lets_go`
  - `test_a_boundary_inside_the_vault_lock_leaves_its_receipts_to_a_waiter`
  - `test_a_debt_outlives_the_process_that_recorded_it`
  - `test_a_drain_whose_marks_change_no_row_writes_nothing`
  - `test_a_later_admission_in_another_process_repays_the_debt_before_its_first_write`
  - `test_a_rebuild_repays_no_debt`
  - `test_a_waiter_stopped_with_its_context_leaves_the_debt_for_the_next_vault_opening`
  - `test_an_admission_waits_for_a_boundary_caught_between_its_failed_attempt_and_its_debt`
  - `test_two_waiters_released_together_write_the_receipts_once`
- [tests/test_lesson_steps_ls6a_edges.py](../../../../../../tests/test_lesson_steps_ls6a_edges.py) — direct import
  - `test_a_lesson_whose_receipt_keeps_failing_keeps_its_debt_while_the_others_receipts_commit`
  - `test_a_process_killed_inside_the_drains_transaction_leaves_the_debt_and_writes_no_receipt`
  - `test_a_receipt_that_fails_after_the_claim_leaves_the_debt_outstanding`

## Modification guidance

- Make changes here when the responsibility remains boundary debts within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/boundary_debts.py](../../../../../../src/learnloop/teacher/boundary_debts.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
