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

`learnloop.attempts.paid_grades` exists within [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] to own the behavior summarized by its module contract: The grading doors' side of the paid results (:mod:`learnloop.attempts.paid_results`): each door's operation, the route and revisions a request carries, and a restored result's request capture.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/attempts/paid_grades.py](../../../../../../src/learnloop/attempts/paid_grades.py) |
| Source lines | 108 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `route(client: Any, *, allowance: int | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 27) — The route and generation settings a request is sent under (``ai.transport.generation_settings``, what the transport sends): another provider, model, effort, output limit or response format answers another request.
- `revisions(vault: Any, contract_version_id: str | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 34)
- `operation(vault: Any, door: str, name: str | None) -> Operation | None` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 38) — The door's operation at the capture tag; None below it, or when the door names no operation (a submit whose client sent no submission id: nothing a retry could name).
- `captured_request(repository: Any, paid: paid_results.Paid, context: Any) -> GradeRequest | None` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 45) — The request capture a restored result was paid under: it must belong to the same attempt and request under this tag (the request text itself is in the key's hash).
- `serialized_run(run: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 62)
- `restored_proposal(paid: paid_results.Paid) -> Any` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 70)
- `practice_operation(vault: Any, draft: Any) -> Operation | None` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 79)
- `regrade_operation(vault: Any, repository: Any, attempt_id: str, purpose: str, *, blind: bool) -> Operation | None` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 86) — A regrade's operation: the attempt, the purpose and the grading epoch it regrades, through the practice door's blind run or the vault door's proposal (a teach-back).
- `require_epoch(vault: Any, repository: Any, attempt_id: str, purpose: str, expected: Operation | None, *, blind: bool) -> None` ([source](../../../../../../src/learnloop/attempts/paid_grades.py), line 96) — Inside a regrade's publication: the attempt is still at the grading epoch its kept result was paid for, else another regrade published since and this one publishes nothing (``paid_results.AlreadyPublished``).

### Module constants

- `PRACTICE` ([src/learnloop/attempts/paid_grades.py](../../../../../../src/learnloop/attempts/paid_grades.py), line 24)

### Explicit exports

`__all__` declares:

- `PRACTICE`
- `captured_request`
- `operation`
- `practice_operation`
- `regrade_operation`
- `require_epoch`
- `restored_proposal`
- `revisions`
- `route`
- `serialized_run`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `module`; statically calls `practice_operation`
- [[Reference/Modules/learnloop/attempts/grading_support|learnloop.attempts.grading_support]] — imports `module`; statically calls `captured_request`, `operation`, `revisions`, `route`, `serialized_run`
- [[Reference/Modules/learnloop/attempts/regrade|learnloop.attempts.regrade]] — imports `module`; statically calls `captured_request`, `regrade_operation`, `require_epoch`, `restored_proposal`, `revisions`, `serialized_run`
- [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]] — imports `PRACTICE`
- [[Reference/Modules/learnloop/diagnosis/offline_review/runner|learnloop.diagnosis.offline_review.runner]] — imports `module`; statically calls `captured_request`, `operation`, `revisions`
- [[Reference/Modules/learnloop/teacher/checks|learnloop.teacher.checks]] — imports `module`; statically calls `operation`, `restored_proposal`, `revisions`
- [[Reference/Modules/learnloop/teacher/probes|learnloop.teacher.probes]] — imports `module`; statically calls `operation`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/input_capture|learnloop.ai.input_capture]] — imports `module`; calls `enabled`
- [[Reference/Modules/learnloop/ai/transport|learnloop.ai.transport]] — imports `generation_settings`; calls `generation_settings`
- [[Reference/Modules/learnloop/attempts/ai_contracts|learnloop.attempts.ai_contracts]] — imports `GradingProposal`
- [[Reference/Modules/learnloop/attempts/input_capture|learnloop.attempts.input_capture]] — imports `GradeRequest`; calls `GradeRequest`
- [[Reference/Modules/learnloop/attempts/paid_results|learnloop.attempts.paid_results]] — imports `Operation`, `module`; calls `AlreadyPublished`, `Operation`
- [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]] — imports `CaptureIntegrityError`, `require`; calls `CaptureIntegrityError`, `require`
- [[Reference/Modules/learnloop/grading_epochs|learnloop.grading_epochs]] — imports `current_epoch`; calls `current_epoch`

### Platform and third-party dependencies

- Standard library: `__future__`, `dataclasses`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/attempts/grading_support|learnloop.attempts.grading_support]], [[Reference/Modules/learnloop/attempts/regrade|learnloop.attempts.regrade]], [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]], [[Reference/Modules/learnloop/diagnosis/offline_review/runner|learnloop.diagnosis.offline_review.runner]] and 2 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/ad23_contract_helpers.py](../../../../../../tests/ad23_contract_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/ad23_fakes.py](../../../../../../tests/ad23_fakes.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/assessment_hold_helpers.py](../../../../../../tests/assessment_hold_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/assumed_known_helpers.py](../../../../../../tests/assumed_known_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/causal_cold_outcomes_helpers.py](../../../../../../tests/causal_cold_outcomes_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/causal_factor_deferral_helpers.py](../../../../../../tests/causal_factor_deferral_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/causal_p2_acceptance_helpers.py](../../../../../../tests/causal_p2_acceptance_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/certification_cold_probe_helpers.py](../../../../../../tests/certification_cold_probe_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/cold_retry_reschedule_helpers.py](../../../../../../tests/cold_retry_reschedule_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/diagnosis_journey_helpers.py](../../../../../../tests/diagnosis_journey_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/diagnosis_split_helpers.py](../../../../../../tests/diagnosis_split_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/diagnostic_augmentation_helpers.py](../../../../../../tests/diagnostic_augmentation_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]

## Modification guidance

- Change paid grades policy here when attempts owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/attempts/paid_grades.py](../../../../../../src/learnloop/attempts/paid_grades.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
