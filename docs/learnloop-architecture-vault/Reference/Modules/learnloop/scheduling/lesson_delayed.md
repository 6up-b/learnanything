---
title: "learnloop.scheduling.lesson_delayed"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/scheduling/lesson_delayed.py"
source_paths:
  - "src/learnloop/scheduling/lesson_delayed.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.scheduling"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Start a Learning Cycle"
  - "Continue a Learning Cycle"
aliases:
  - "learnloop.scheduling.lesson_delayed module"
  - "src/learnloop/scheduling/lesson_delayed.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-scheduling"
---

# `learnloop.scheduling.lesson_delayed`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.scheduling.lesson_delayed` exists within [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] to own the behavior summarized by its module contract: Teacher TE6's delayed-check ledger as the serving doors read it (spec_teacher_v2 §7.2; migration 278).

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/scheduling/lesson_delayed.py](../../../../../../src/learnloop/scheduling/lesson_delayed.py) |
| Source lines | 228 |
| Owning package | [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class DelayedCheck` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 36) — One check's events folded: its source, draw, question, commitment and date.
  - `item_id(self) -> str | None` (line 48; public)
  - `commitment_id(self) -> str | None` (line 55; public)
  - `due(self) -> str | None` (line 60; public)
  - `ready_at(self) -> str | None` (line 65; public)
  - `recorded_state(self) -> tuple[str, str | None]` (line 69; public) — The state the events alone say, with its reason (``answered`` needs the attempt ledger: :func:`state`).
- `checks(repository: Any, lesson_id: str | None=None, *, item_id: str | None=None, until: str | None=None) -> dict[tuple[str, str, str], DelayedCheck]` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 80) — Every check's events folded, by ``(lesson, node, purpose)``, as recorded by ``until`` (all when None); {} before migration 278.
- `check_of(repository: Any, lesson_id: str, node_id: str, purpose: str=PURPOSE) -> DelayedCheck | None` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 103)
- `write_event(repository: Any, *, algorithm_version: str, lesson_id: str, node_id: str, learning_object_id: str, event: str, source: str, item_id: str | None=None, commitment_id: str | None=None, job_id: str | None=None, due: str | None=None, reason: str | None=None, detail: Mapping[str, Any] | None=None, clock: Clock | None=None) -> bool` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 107) — One event, at most once per kind and check (a retried write is a no-op, False).
- `answer_after(repository: Any, item_id: str, after: str | None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 121) — The question's first attempt at or after ``after`` (its one administration's answer), or None.
- `past(due: str, now: str) -> bool` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 132) — The check's day has ended: ``due`` is a date (the first day it may be served).
- `state(repository: Any, check: DelayedCheck, *, due: str | None=None, now: str | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 140) — What a reader shows: the state and its reason, the question, the commitment, the date and the answer.
- `exposure_since(repository: Any, check: DelayedCheck, *, now: str) -> str | None` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 157) — Why a ready check can no longer be taken cold, or None (the module docstring).
- `due_items(repository: Any, *, now: str) -> frozenset[str]` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 178) — The generated questions whose own Check once may serve them now: ready, on or after the date, unanswered and not exposed.
- `serve_refusal(repository: Any, item_id: str, *, clock: Clock | None=None) -> str | None` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 194) — A door's verdict for a generated delayed check: None when its own Check once may serve it now (the caller then takes FG1's first-serve claim, which decides a re-open), else why not.

### Module constants

- `PURPOSE` ([src/learnloop/scheduling/lesson_delayed.py](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 26)
- `STATES` ([src/learnloop/scheduling/lesson_delayed.py](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 30)
- `NOT_WRITTEN_BY_ITS_DATE` ([src/learnloop/scheduling/lesson_delayed.py](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 32)

### Explicit exports

`__all__` declares:

- `ADMITTED`
- `ANSWERED`
- `BEING_WRITTEN`
- `COMMITTED`
- `DelayedCheck`
- `EXPOSED`
- `GENERATED`
- `MISSING`
- `NOT_WRITTEN_BY_ITS_DATE`
- `PURPOSE`
- `READY`
- `STATES`
- `VAULT`
- `answer_after`
- `check_of`
- `checks`
- `due_items`
- `exposure_since`
- `past`
- `serve_refusal`
- `state`
- `write_event`

## Internal implementation anchors

- `_due_now(check: DelayedCheck, now: str) -> bool` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 174)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/check_delivery|learnloop.daily_plan.check_delivery]] — imports `module`; statically calls `checks`, `state`
- [[Reference/Modules/learnloop/scheduling/frame_constraints|learnloop.scheduling.frame_constraints]] — imports `due_items`; statically calls `due_items`
- [[Reference/Modules/learnloop/scheduling/serving_exclusions|learnloop.scheduling.serving_exclusions]] — imports `due_items`; statically calls `due_items`
- [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]] — imports `ADMITTED`, `ANSWERED`, `BEING_WRITTEN`, `COMMITTED`, `DelayedCheck`, `EXPOSED`, `GENERATED`, `MISSING`, `PURPOSE`, `READY`, `STATES`, `VAULT`, `check_of`, `checks`, `past`, `state`, `write_event`; statically calls `check_of`, `state`, `write_event`
- [[Reference/Modules/learnloop_sidecar/serving|learnloop_sidecar.serving]] — imports `serve_refusal`; statically calls `serve_refusal`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/attempts/reveal_ledger|learnloop.attempts.reveal_ledger]] — imports `production_admissibility`; calls `production_admissibility`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `parse_utc`, `utc_now_iso`; calls `parse_utc`, `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; calls `delayed_events`, `insert_delayed_event`
- [[Reference/Modules/learnloop/followup_serve/identity|learnloop.followup_serve.identity]] — imports `module`; calls `closed_probe_ids`, `withdraw`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `datetime`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Start a Learning Cycle]]
- [[Continue a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/check_delivery|learnloop.daily_plan.check_delivery]], [[Reference/Modules/learnloop/scheduling/frame_constraints|learnloop.scheduling.frame_constraints]], [[Reference/Modules/learnloop/scheduling/serving_exclusions|learnloop.scheduling.serving_exclusions]], [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]], [[Reference/Modules/learnloop_sidecar/serving|learnloop_sidecar.serving]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/teacher_te6_helpers.py](../../../../../../tests/teacher_te6_helpers.py) — direct import
- [tests/test_teacher_te6_delayed_doors.py](../../../../../../tests/test_teacher_te6_delayed_doors.py) — direct import
  - `test_after_its_answer_it_is_closed_everywhere_and_stays_closed_after_sync_and_rebuild`
  - `test_an_exposure_since_it_was_ready_withdraws_it_unserved`
  - `test_before_its_date_every_door_refuses_it`
- [tests/test_teacher_te6_delayed_evidence.py](../../../../../../tests/test_teacher_te6_delayed_evidence.py) — direct import
  - `test_a_missing_generated_check_is_a_delivery_failure`
  - `test_the_routers_population_sees_a_generated_check_once_it_is_ready`
- [tests/test_teacher_te6_delayed_generated.py](../../../../../../tests/test_teacher_te6_delayed_generated.py) — direct import
  - `test_a_blank_criterion_id_twice_leaves_the_check_missing_with_its_reason`
  - `test_a_generated_check_is_committed_at_landing_written_screened_at_close_and_ready`
  - `test_a_question_still_unwritten_after_its_date_reads_missing`
  - `test_a_question_the_lesson_gave_away_is_refused_and_the_check_is_missing`
  - `test_a_question_written_after_the_close_is_screened_as_it_lands`
  - `test_a_vault_draw_commits_the_vault_item_and_records_it`
  - `test_an_empty_question_is_corrected_once_through_the_shared_contract_step`
  - `test_teaching_after_the_question_exists_may_not_give_its_answer_away`
  - `test_with_the_plan_route_down_the_job_waits_without_spending_a_run_until_the_date`

## Modification guidance

- Change lesson delayed policy here when scheduling owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/scheduling/lesson_delayed.py](../../../../../../src/learnloop/scheduling/lesson_delayed.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
