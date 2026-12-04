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
| Source lines | 282 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class GradeRequest` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 16)
- `grade_request(vault, repository, context, *, request_id, clock=None, owner_guard=lambda: None, history_stamps=None, assessment_contract_version_id=None, rubric=None)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 34)
- `publish(repository, captured, *, attempt_id, request_id, clock=None)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 82)
- `live_checkpoint(vault, repository, draft)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 130) — A submission id owns paid work; equal answer text alone never permits reuse.
- `restore_live(repository, saved, context, draft, *, sample_count)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 143) — A live grade's paid run, its request, and the draft it publishes (:func:`first_admission`).
- `first_admission(draft, saved)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 150) — The draft a recovered grade publishes: the retry's, with the submission's first admission stamp (the one the paid grade answered) in place of the one this try stamped again.
- `restore_run(repository, saved, context, *, sample_count)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 176)
- `restore_proposal(repository, saved, context)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 193) — A non-practice grade's paid proposal (the vault door: teach-back), restored as :func:`restore_run` restores a practice grade's run.
- `save_run(repository, draft, run, captured, *, sample_count)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 217) — The paid response, retained before it is validated or published: a crash or a failed publication leaves it for the same submission's retry.
- `reject_run(repository, draft, run, captured, *, sample_count, reason)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 230) — A retained response the grade's validation rejected (schema-valid, domain-invalid): kept as evidence under its own request, and released from the submission, so the same submission's retry asks again under a new request and its own capture, and the call fails as it failed before…
- `regrade_key(repository, attempt_id, purpose)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 248) — A regrade's paid work belongs to the attempt's grading epoch it regrades: a retry after its publication failed finds it; once a regrade publishes, the epoch moves and a later regrade is a new request.
- `saved_regrade(vault, repository, key)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 256)
- `save_regrade(repository, key, run, captured, *, sample_count)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 267)
- `save_regrade_proposal(repository, key, proposal, captured)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 275) — The vault door's validated proposal, under the same epoch key as a practice regrade's run.

## Internal implementation anchors

- `_prompt(context)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 24)
- `_grading_identity(draft)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 112) — What owns a paid grade and what it was graded from: the submission, and the draft's inputs to the grader's request (its item, the answer, the contract it was presented under, the stuck rule).
- `_admitted_at(draft)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 125)
- `_restored_request(repository, saved, context)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 162) — The request a paid grade was sent, when it is still this grade's: its capture belongs to the same attempt and request under the same tag, and the request it rendered is the one this context renders now.
- `_run_values(run)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 203)
- `_live_key(draft, captured)` ([source](../../../../../../src/learnloop/attempts/input_capture.py), line 213)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `live_checkpoint`, `module`; statically calls `grade_request`, `live_checkpoint`, `publish`, `reject_run`, `restore_live`, `save_run`
- [[Reference/Modules/learnloop/attempts/regrade|learnloop.attempts.regrade]] — imports `grade_request`, `publish`, `regrade_key`, `restore_proposal`, `restore_run`, `save_regrade`, `save_regrade_proposal`, `saved_regrade`; statically calls `grade_request`, `publish`, `regrade_key`, `restore_proposal`, `restore_run`, `save_regrade`, `save_regrade_proposal`, `saved_regrade`
- [[Reference/Modules/learnloop/diagnosis/diagnostic_augmentation|learnloop.diagnosis.diagnostic_augmentation]] — imports `grade_request`; statically calls `grade_request`
- [[Reference/Modules/learnloop/diagnosis/offline_review/runner|learnloop.diagnosis.offline_review.runner]] — imports `grade_request`; statically calls `grade_request`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/attempts/ai_contracts|learnloop.attempts.ai_contracts]] — imports `GradingProposal`, `grading_prompt`, `grading_prompt_version`; calls `grading_prompt`, `grading_prompt_version`
- [[Reference/Modules/learnloop/attempts/blind_grading|learnloop.attempts.blind_grading]] — imports `BlindGradingContext`, `BlindGradingProposal`, `blind_grading_prompt`, `blind_prompt_version`; calls `blind_grading_prompt`, `blind_prompt_version`
- [[Reference/Modules/learnloop/attempts/grading_support|learnloop.attempts.grading_support]] — imports `BlindGradingRun`; calls `BlindGradingRun`
- [[Reference/Modules/learnloop/attempts/stuck|learnloop.attempts.stuck]] — imports `StuckReading`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]] — imports `CaptureIntegrityError`, `canonical`, `digest`, `require`; calls `CaptureIntegrityError`, `canonical`, `digest`, `require`
- [[Reference/Modules/learnloop/db/stores/write_provenance|learnloop.db.stores.write_provenance]] — imports `Inputs`, `WriteRecord`, `answer_inputs`; calls `WriteRecord`, `answer_inputs`
- [[Reference/Modules/learnloop/grading_epochs|learnloop.grading_epochs]] — imports `current_epoch`; calls `current_epoch`
- [[Reference/Modules/learnloop/input_capture|learnloop.input_capture]] — imports `CapturedFragment`, `Fragment`, `IdentityFragment`, `capture_context`, `capture_requests`, `module`; calls `CapturedFragment`, `Fragment`, `IdentityFragment`, `capture_context`, `capture_requests`, `enabled`
- [[Reference/Modules/learnloop/learner/assessment_contracts|learnloop.learner.assessment_contracts]] — imports `snapshot_for_presentation`; calls `snapshot_for_presentation`

### Platform and third-party dependencies

- Standard library: `contextlib`, `dataclasses`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/attempts/regrade|learnloop.attempts.regrade]], [[Reference/Modules/learnloop/diagnosis/diagnostic_augmentation|learnloop.diagnosis.diagnostic_augmentation]], [[Reference/Modules/learnloop/diagnosis/offline_review/runner|learnloop.diagnosis.offline_review.runner]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_grading_capture.py](../../../../../../tests/test_grading_capture.py) — direct import
  - `test_paid_grade_survives_interrupted_publication`
- [tests/test_paid_grade_door_retries.py](../../../../../../tests/test_paid_grade_door_retries.py) — direct import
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
