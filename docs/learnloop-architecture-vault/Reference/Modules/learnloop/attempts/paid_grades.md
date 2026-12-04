---
title: "learnloop.attempts.paid_grades"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/attempts/paid_grades.py"
source_paths:
  - "src/learnloop/attempts/paid_grades.py"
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
  - "learnloop.attempts.paid_grades module"
  - "src/learnloop/attempts/paid_grades.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-attempts"
---

# `learnloop.attempts.paid_grades`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.attempts.paid_grades` exists within [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] to own the behavior summarized by its module contract: The grading doors' paid results (:mod:`learnloop.attempts.paid_results`): what a grading request is, and the practice door's, a regrade's and the vault door's use of the one mechanism.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/attempts/paid_grades.py](../../../../../../src/learnloop/attempts/paid_grades.py) |
| Source lines | 212 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `route(client: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 26) — The model route a request is sent on: another provider or model answers another request.
- `grading_request(context: Any, *, sample_count: int, client: Any, revisions: Mapping[str, Any], prompt: str | None=None) -> str` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 33) — The hash of the complete request a grading context sends (``prompt``: the rendered request when it is in hand, else rendered here exactly as the capture renders it).
- `vault_request_context(context: Any) -> Any` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 49) — The context the vault door (``grading.request_vault_grading_proposal``) renders its request from.
- `revisions(vault: Any, contract_version_id: str | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 57)
- `operation(vault: Any, door: str, name: str | None) -> Operation | None` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 61) — The door's operation at the capture tag; None below it, or when the door names no operation (a submit whose client sent no submission id: nothing a retry could name).
- `find(repository: Any, op: Operation | None, context_for: Callable[[Mapping[str, Any]], Any], *, sample_count: int, client: Any, revisions: Mapping[str, Any]) -> paid_results.Paid | None` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 68) — The operation's restorable result for the request the door would send now (``context_for`` renders the door's context for a row's binding).
- `captured_request(repository: Any, paid: paid_results.Paid, context: Any) -> GradeRequest | None` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 79) — The request capture a restored result was paid under: it must belong to the same attempt and request under this tag (the request text itself is in the key's hash).
- `run_values(run: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 96)
- `restored_run(paid: paid_results.Paid) -> Any` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 104)
- `restored_proposal(paid: paid_results.Paid) -> Any` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 118)
- `admission(draft: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 127) — What the submission's first admission sent and was stamped with: the attempt publishes these.
- `practice_start(vault: Any, repository: Any, draft: Any, client: Any, *, plan: Callable[[str], Any], new_id: Callable[[], str], sample_count: int) -> tuple[paid_results.Paid | None, str, Any]` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 135) — The submission's restorable grade, the attempt id it publishes under, and the blind plan for that id.
- `practice_run(vault: Any, repository: Any, draft: Any, context: Any, client: Any, *, paid, request_id: str, rubric: Any, sample_count: int, request_run: Callable[..., Any], clock: Clock | None=None)` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 146) — ``(run, captured, kept, draft, clock)``: a restored grade with the first admission's draft and the clock it publishes under (:func:`paid_results.publication_clock`), or a newly paid one, retained before validation.
- `practice_operation(vault: Any, draft: Any) -> Operation | None` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 179)
- `regrade_operation(vault: Any, repository: Any, attempt_id: str, purpose: str, *, blind: bool) -> Operation | None` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 186) — A regrade's operation: the attempt, the purpose and the grading epoch it regrades, through the practice door's blind run or the vault door's proposal (a teach-back).
- `keep(repository: Any, op: Operation | None, *, context: Any, client: Any, revisions: Mapping[str, Any], binding: Mapping[str, Any], result: Mapping[str, Any], sample_count: int=1, prompt: str | None=None, clock: Clock | None=None, admission: Mapping[str, Any] | None=None) -> paid_results.Paid | None` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 196) — Keep a result the door validated as it returned, awaiting publication.

### Module constants

- `PRACTICE` ([src/learnloop/attempts/paid_grades.py](../../../../../../src/learnloop/attempts/paid_grades.py), line 23)

### Explicit exports

`__all__` declares:

- `PRACTICE`
- `admission`
- `captured_request`
- `find`
- `grading_request`
- `keep`
- `operation`
- `practice_operation`
- `practice_run`
- `practice_start`
- `regrade_operation`
- `restored_proposal`
- `restored_run`
- `revisions`
- `route`
- `run_values`
- `vault_request_context`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `module`; statically calls `practice_operation`, `practice_run`, `practice_start`
- [[Reference/Modules/learnloop/attempts/regrade|learnloop.attempts.regrade]] — imports `module`; statically calls `captured_request`, `find`, `keep`, `regrade_operation`, `restored_proposal`, `restored_run`, `revisions`, `run_values`
- [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]] — imports `PRACTICE`
- [[Reference/Modules/learnloop/diagnosis/offline_review/runner|learnloop.diagnosis.offline_review.runner]] — imports `module`; statically calls `captured_request`, `find`, `keep`, `operation`, `revisions`
- [[Reference/Modules/learnloop/teacher/checks|learnloop.teacher.checks]] — imports `module`; statically calls `find`, `keep`, `operation`, `restored_proposal`, `revisions`, `vault_request_context`
- [[Reference/Modules/learnloop/teacher/probes|learnloop.teacher.probes]] — imports `module`; statically calls `operation`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/input_capture|learnloop.ai.input_capture]] — imports `module`; calls `enabled`
- [[Reference/Modules/learnloop/attempts/ai_contracts|learnloop.attempts.ai_contracts]] — imports `GradingProposal`
- [[Reference/Modules/learnloop/attempts/blind_grading|learnloop.attempts.blind_grading]] — imports `BlindGradingContext`, `BlindGradingProposal`, `blind_context_from_grading_context`; calls `blind_context_from_grading_context`
- [[Reference/Modules/learnloop/attempts/grading_support|learnloop.attempts.grading_support]] — imports `BlindGradingRun`, `blind_result_model`, `capture_prompt`; calls `BlindGradingRun`, `blind_result_model`, `capture_prompt`
- [[Reference/Modules/learnloop/attempts/input_capture|learnloop.attempts.input_capture]] — imports `GradeRequest`, `grade_request`; calls `GradeRequest`, `grade_request`
- [[Reference/Modules/learnloop/attempts/paid_results|learnloop.attempts.paid_results]] — imports `Operation`, `module`; calls `Operation`, `keep_validated`, `publication_clock`, `request_hash`, `restorable`, `retain`
- [[Reference/Modules/learnloop/attempts/stuck|learnloop.attempts.stuck]] — imports `StuckReading`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]] — imports `CaptureIntegrityError`, `require`; calls `CaptureIntegrityError`, `require`
- [[Reference/Modules/learnloop/grading_epochs|learnloop.grading_epochs]] — imports `current_epoch`; calls `current_epoch`

### Platform and third-party dependencies

- Standard library: `__future__`, `dataclasses`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/attempts/regrade|learnloop.attempts.regrade]], [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]], [[Reference/Modules/learnloop/diagnosis/offline_review/runner|learnloop.diagnosis.offline_review.runner]], [[Reference/Modules/learnloop/teacher/checks|learnloop.teacher.checks]] and 1 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/identity_pins_helpers.py](../../../../../../tests/identity_pins_helpers.py) — direct import

## Modification guidance

- Change paid grades policy here when attempts owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/attempts/paid_grades.py](../../../../../../src/learnloop/attempts/paid_grades.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
