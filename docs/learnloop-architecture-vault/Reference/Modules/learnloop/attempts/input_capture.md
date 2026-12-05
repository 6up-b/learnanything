---
title: "learnloop.attempts.input_capture"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/attempts/input_capture.py"
source_paths:
  - "src/learnloop/attempts/input_capture.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.attempts"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Process Model Output"
  - "Inspect Persistent State"
aliases:
  - "learnloop.attempts.input_capture module"
  - "src/learnloop/attempts/input_capture.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-attempts"
---

# `learnloop.attempts.input_capture`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.attempts.input_capture` exists within [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] to own the behavior summarized by its module contract: A grade request's exact input, bound to the epoch only in publication.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/attempts/input_capture.py](../../../../../../src/learnloop/attempts/input_capture.py) |
| Source lines | 112 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class GradeRequest` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 16)
- `grade_request(vault, repository, context, *, request_id, clock=None, owner_guard=lambda: None, render, history_stamps=None, assessment_contract_version_id=None, rubric=None)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 25)
- `publish(repository, captured, *, attempt_id, request_id, clock=None)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 73)
- `record_published_grade(repository, captured, *, attempt_id, request_id, clock=None, operation=None)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 103) — What this (learner-blind) grader read, recorded with the grade, and its paid result marked published (:func:`learnloop.attempts.paid_results.published`), all in the publication's transaction.

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `module`; statically calls `record_published_grade`
- [[Reference/Modules/learnloop/attempts/grading_support|learnloop.attempts.grading_support]] — imports `grade_request`; statically calls `grade_request`
- [[Reference/Modules/learnloop/attempts/paid_grades|learnloop.attempts.paid_grades]] — imports `GradeRequest`; statically calls `GradeRequest`
- [[Reference/Modules/learnloop/attempts/regrade|learnloop.attempts.regrade]] — imports `grade_request`, `publish`; statically calls `grade_request`, `publish`
- [[Reference/Modules/learnloop/diagnosis/diagnostic_augmentation|learnloop.diagnosis.diagnostic_augmentation]] — imports `grade_request`; statically calls `grade_request`
- [[Reference/Modules/learnloop/diagnosis/offline_review/runner|learnloop.diagnosis.offline_review.runner]] — imports `grade_request`; statically calls `grade_request`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/input_capture|learnloop.ai.input_capture]] — imports `CapturedFragment`, `Fragment`, `IdentityFragment`, `capture_context`, `capture_requests`, `module`; calls `CapturedFragment`, `Fragment`, `IdentityFragment`, `capture_context`, `capture_requests`, `enabled`
- [[Reference/Modules/learnloop/attempts/paid_results|learnloop.attempts.paid_results]] — imports `published`; calls `published`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]] — imports `CaptureIntegrityError`, `canonical`, `digest`, `require`; calls `CaptureIntegrityError`, `canonical`, `digest`, `require`
- [[Reference/Modules/learnloop/db/stores/write_provenance|learnloop.db.stores.write_provenance]] — imports `Inputs`, `WriteRecord`, `answer_inputs`, `record_grading`; calls `WriteRecord`, `answer_inputs`, `record_grading`
- [[Reference/Modules/learnloop/grading_epochs|learnloop.grading_epochs]] — imports `current_epoch`; calls `current_epoch`
- [[Reference/Modules/learnloop/learner/assessment_contracts|learnloop.learner.assessment_contracts]] — imports `snapshot_for_presentation`; calls `snapshot_for_presentation`

### Platform and third-party dependencies

- Standard library: `contextlib`, `dataclasses`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/attempts/grading_support|learnloop.attempts.grading_support]], [[Reference/Modules/learnloop/attempts/paid_grades|learnloop.attempts.paid_grades]], [[Reference/Modules/learnloop/attempts/regrade|learnloop.attempts.regrade]], [[Reference/Modules/learnloop/diagnosis/diagnostic_augmentation|learnloop.diagnosis.diagnostic_augmentation]] and 1 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_grading_capture.py](../../../../../../tests/test_grading_capture.py) — direct import
  - `test_paid_grade_survives_interrupted_publication`
- [tests/test_paid_grade_door_retries.py](../../../../../../tests/test_paid_grade_door_retries.py) — direct import
- [tests/test_paid_result_recovery.py](../../../../../../tests/test_paid_result_recovery.py) — direct import
  - `test_a_regrade_interrupted_twice_across_a_rubric_edit_recovers_the_new_grade_without_a_third_payment`
  - `test_a_retry_after_the_provider_s_output_cap_changed_pays_once_more_and_supersedes`
  - `test_a_retry_after_the_rubric_changed_under_the_same_ids_pays_once_for_the_new_request`
  - `test_a_retry_under_another_reasoning_effort_pays_once_more_and_supersedes_the_kept_grade`
  - `test_an_answer_revealed_between_the_failure_and_the_retry_primes_the_retry`
  - `test_an_unchanged_retry_pays_once_and_publishes_the_retry_s_own_timing_and_instant`
  - `test_restoring_a_paid_grade_keeps_the_tokens_its_run_recorded`
  - `test_two_retries_that_restored_one_regrade_publish_it_once`
- [tests/test_teach_back_paid_grade_recovery.py](../../../../../../tests/test_teach_back_paid_grade_recovery.py) — direct import
  - `test_a_retried_teach_back_regrade_publishes_the_proposal_it_paid_for`

## Modification guidance

- Change input capture policy here when attempts owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/attempts/input_capture.py](../../../../../../src/learnloop/attempts/input_capture.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
