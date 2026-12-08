---
title: "learnloop.teacher.paid_work"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/teacher/paid_work.py"
source_paths:
  - "src/learnloop/teacher/paid_work.py"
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
  - "learnloop.teacher.paid_work module"
  - "src/learnloop/teacher/paid_work.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-teacher"
---

# `learnloop.teacher.paid_work`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.teacher.paid_work` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: A lesson step's paid results (spec_lesson_steps_background_v1 §8, stage LS4).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/paid_work.py](../../../../../../src/learnloop/teacher/paid_work.py) |
| Source lines | 130 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `turn_work(row_id: Any) -> str | None` ([source](../../../../../../src/learnloop/teacher/paid_work.py), line 50)
- `answer_work(attempt_id: Any) -> str` ([source](../../../../../../src/learnloop/teacher/paid_work.py), line 54)
- `input_work(request_id: Any) -> str` ([source](../../../../../../src/learnloop/teacher/paid_work.py), line 58)
- `opening_work(lesson_id: Any) -> str` ([source](../../../../../../src/learnloop/teacher/paid_work.py), line 62)
- `lesson_action(lesson_id: str | None) -> Iterator[None]` ([source](../../../../../../src/learnloop/teacher/paid_work.py), line 67) — Every root receipt started inside names the lesson (an opening's: the id minted for it).
- `working_on(key: str | None)` ([source](../../../../../../src/learnloop/teacher/paid_work.py), line 74) — Every root receipt started inside names the logical work ``key`` (the innermost one wins).
- `turn_capture(repository: Any, key: str, purpose: str, *, window_s: float) -> MC.PaidCapture` ([source](../../../../../../src/learnloop/teacher/paid_work.py), line 80) — The capture of one teacher request's turn: the wire turn as returned, under the turn checkpoint's ``key``.
- `latest_attempts(repository: Any, lesson_id: str, works: Sequence[str]) -> dict[str, dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/paid_work.py), line 87) — The newest root receipt naming each of ``works`` for this lesson (absent: none names it).
- `continue_note(repository: Any, lesson_id: str, works: Sequence[str]) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/paid_work.py), line 107) — What *Continue* (or a resend) would meet for the lesson's unresolved ``works``, the first that says anything: ``{"kind": outcome_unknown | may_be_paid_again, "work", "purpose"}``, or None (every attempt finished, or nothing is unresolved).

### Module constants

- `LESSON_KEY` ([src/learnloop/teacher/paid_work.py](../../../../../../src/learnloop/teacher/paid_work.py), line 34)
- `WORK_KEY` ([src/learnloop/teacher/paid_work.py](../../../../../../src/learnloop/teacher/paid_work.py), line 35)
- `OUTCOME_UNKNOWN` ([src/learnloop/teacher/paid_work.py](../../../../../../src/learnloop/teacher/paid_work.py), line 37)
- `MAY_BE_PAID_AGAIN` ([src/learnloop/teacher/paid_work.py](../../../../../../src/learnloop/teacher/paid_work.py), line 38)
- `_FAILED` ([src/learnloop/teacher/paid_work.py](../../../../../../src/learnloop/teacher/paid_work.py), line 40)
- `RESULT_UNSAVED` ([src/learnloop/teacher/paid_work.py](../../../../../../src/learnloop/teacher/paid_work.py), line 43)
- `RESULT_UNSAVED_LINE` ([src/learnloop/teacher/paid_work.py](../../../../../../src/learnloop/teacher/paid_work.py), line 44)
- `GRADE_UNSAVED_LINE` ([src/learnloop/teacher/paid_work.py](../../../../../../src/learnloop/teacher/paid_work.py), line 46)

### Explicit exports

`__all__` declares:

- `GRADE_UNSAVED_LINE`
- `LESSON_KEY`
- `MAY_BE_PAID_AGAIN`
- `OUTCOME_UNKNOWN`
- `RESULT_UNSAVED`
- `RESULT_UNSAVED_LINE`
- `WORK_KEY`
- `answer_work`
- `continue_note`
- `input_work`
- `latest_attempts`
- `lesson_action`
- `opening_work`
- `turn_capture`
- `turn_work`
- `working_on`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `answer_work`, `continue_note`, `input_work`, `lesson_action`, `opening_work`, `turn_capture`, `turn_work`, `working_on`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/execution|learnloop.ai.execution]] — imports `annotate_calls`; calls `annotate_calls`
- [[Reference/Modules/learnloop/db/stores/model_calls|learnloop.db.stores.model_calls]] — imports `module`; calls `PaidCapture`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_lesson_steps_ls4.py](../../../../../../tests/test_lesson_steps_ls4.py) — direct import
  - `test_ls4_1_a_busy_capture_is_retried_within_its_window_and_only_then_reported_unsaved`
  - `test_ls4_5_a_capture_failure_during_stop_leaves_the_lesson_open_and_the_error_typed`
  - `test_ls4_5_a_grade_whose_capture_fails_is_not_reported_as_grading_unavailable`
  - `test_ls4_6_a_started_receipt_makes_its_unresolved_work_unknown_until_continue_resolves_it`
  - `test_ls4_6_a_transport_failure_reads_may_be_paid_again_and_later_steps_resolve_unknown_work`
  - `test_ls4_6_the_note_is_read_only_and_absent_while_a_step_holds_the_lock`
  - `test_ls4_7_a_result_returning_after_an_activation_is_refused_at_capture_and_leaves_the_work_unknown`
  - `test_ls4_8_an_opening_killed_in_its_first_request_has_its_receipt_linked_to_the_minted_lesson`
  - `test_ls4_receipts_name_the_lesson_and_work_of_every_phase_they_serve`

## Modification guidance

- Make changes here when the responsibility remains paid work within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/paid_work.py](../../../../../../src/learnloop/teacher/paid_work.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
