---
title: "learnloop.teacher.open_lessons"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/teacher/open_lessons.py"
source_paths:
  - "src/learnloop/teacher/open_lessons.py"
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
  - "learnloop.teacher.open_lessons module"
  - "src/learnloop/teacher/open_lessons.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-teacher"
---

# `learnloop.teacher.open_lessons`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.teacher.open_lessons` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: Teacher v2 TE8a: a lesson left open leaves a partial record at each desktop boundary (spec_teacher_v2 §8.3 D, §7.2 step 1; docs/reviews/teacher-te8a.md).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py) |
| Source lines | 142 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `lesson_on(lesson: Mapping[str, Any] | None) -> bool` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 66) — Whether the lesson leaves partial receipts: opened at the open-lessons tag or later, and still open.
- `may_write(vault: Any, repository: Any, origin: str | None) -> bool` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 74) — Whether a partial receipt may be written now (module docstring): the desktop's origin, at the tag, on a writable repository and outside every other transaction.
- `last_activity(connection: Any, lesson_id: str) -> tuple[int, str] | None` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 84) — The lesson's last turn's ``seq`` and its last journalled activity (that turn, or the lesson screen's last foreground interval when it ended later), or None (no turn).
- `write_at_boundary(vault: Any, repository: Any, *, origin: str | None, boundary: str, writer: Callable[..., bool], clock: Clock | None=None) -> list[str]` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 115) — Write, by ``writer(vault, repository, lesson_id, boundary=..., origin=..., clock=...)`` (``teacher.service.write_partial_receipt``), the partial receipt of every open lesson opened at the tag that landed a node since its last one; returns the lessons written.

### Module constants

- `LOG` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 52)
- `PARTIAL_RECEIPT_VERSION` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 55)
- `DESKTOP` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 57)
- `AT_SESSION_END` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 59)
- `AT_SESSION_START` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 60)
- `AT_OPEN` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 61)
- `AT_NEW_DAY` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 62)
- `BOUNDARIES` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 63)

### Explicit exports

`__all__` declares:

- `AT_NEW_DAY`
- `AT_OPEN`
- `AT_SESSION_END`
- `AT_SESSION_START`
- `BOUNDARIES`
- `DESKTOP`
- `PARTIAL_RECEIPT_VERSION`
- `last_activity`
- `lesson_on`
- `may_write`
- `write_at_boundary`

## Internal implementation anchors

- `_stamp(value: Any) -> str | None` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 105) — An instant in the ledger's own form (``clock.utc_now_iso``'s), so stamps compare as text in SQL too.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/teacher/boundary_debts|learnloop.teacher.boundary_debts]] — imports `module`; statically calls `lesson_on`, `may_write`, `write_at_boundary`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `lesson_on`, `module`; statically calls `last_activity`, `lesson_on`, `may_write`
- [[Reference/Modules/learnloop_sidecar/lesson_boundaries|learnloop_sidecar.lesson_boundaries]] — imports `module`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `open_lessons_on`; calls `open_lessons_on`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `parse_utc`; calls `parse_utc`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `logging`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/teacher/boundary_debts|learnloop.teacher.boundary_debts]], [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]], [[Reference/Modules/learnloop_sidecar/lesson_boundaries|learnloop_sidecar.lesson_boundaries]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/lesson_steps_ls6a_helpers.py](../../../../../../tests/lesson_steps_ls6a_helpers.py) — direct import
- [tests/teacher_te8a_helpers.py](../../../../../../tests/teacher_te8a_helpers.py) — direct import
- [tests/test_lesson_steps_ls5.py](../../../../../../tests/test_lesson_steps_ls5.py) — direct import
  - `test_ls5_6_every_boundary_reads_a_view_refreshed_on_its_own_path_after_the_last_answer`
  - `test_ls5_8_a_candidate_deleted_before_a_desktop_partial_receipt_is_not_committed`
- [tests/test_lesson_steps_ls6a_debts.py](../../../../../../tests/test_lesson_steps_ls6a_debts.py) — direct import
  - `test_a_boundary_beside_a_step_records_a_debt_its_waiter_repays_when_the_step_lets_go`
  - `test_a_boundary_inside_the_vault_lock_leaves_its_receipts_to_a_waiter`
  - `test_a_debt_outlives_the_process_that_recorded_it`
  - `test_a_drain_whose_marks_change_no_row_writes_nothing`
  - `test_a_later_admission_in_another_process_repays_the_debt_before_its_first_write`
  - `test_a_rebuild_repays_no_debt`
  - `test_a_waiter_stopped_with_its_context_leaves_the_debt_for_the_next_vault_opening`
  - `test_an_admission_waits_for_a_boundary_caught_between_its_failed_attempt_and_its_debt`
  - `test_every_partial_receipt_is_written_while_the_lesson_lock_is_held`
  - `test_two_waiters_released_together_write_the_receipts_once`
- [tests/test_lesson_steps_ls6a_edges.py](../../../../../../tests/test_lesson_steps_ls6a_edges.py) — direct import
  - `test_a_boundary_whose_lock_cannot_be_opened_keeps_a_debt_and_writes_no_receipt`
  - `test_a_lesson_whose_receipt_keeps_failing_keeps_its_debt_while_the_others_receipts_commit`
  - `test_a_process_killed_inside_the_drains_transaction_leaves_the_debt_and_writes_no_receipt`
  - `test_a_receipt_that_fails_after_the_claim_leaves_the_debt_outstanding`
- [tests/test_teacher_te8a_boundaries.py](../../../../../../tests/test_teacher_te8a_boundaries.py) — direct import
  - `test_a_receipt_while_the_learner_is_still_in_the_lesson_is_harmless`
  - `test_only_the_desktop_writes_a_partial_receipt`
- [tests/test_teacher_te8a_open_lessons.py](../../../../../../tests/test_teacher_te8a_open_lessons.py) — direct import
  - `test_a_boundary_writes_only_when_a_node_landed_since_the_last_receipt`
  - `test_a_lesson_left_open_writes_one_partial_receipt_with_its_landed_node_and_its_check`
- [tests/test_teacher_te8a_sidecar_boundaries.py](../../../../../../tests/test_teacher_te8a_sidecar_boundaries.py) — direct import
  - `test_end_session_returns_its_summary_when_its_boundary_meets_the_fence`
  - `test_opening_the_vault_completes_when_its_boundary_meets_the_fence`
  - `test_start_session_returns_its_session_when_its_boundary_meets_the_fence`
  - `test_the_days_first_plan_returns_its_plan_when_its_boundary_meets_the_fence`
  - `test_the_hooks_write_for_real_and_a_phones_request_writes_nothing`

## Modification guidance

- Make changes here when the responsibility remains open lessons within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
