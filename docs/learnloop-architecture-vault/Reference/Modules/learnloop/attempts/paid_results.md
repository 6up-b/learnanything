---
title: "learnloop.attempts.paid_results"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/attempts/paid_results.py"
source_paths:
  - "src/learnloop/attempts/paid_results.py"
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
  - "learnloop.attempts.paid_results module"
  - "src/learnloop/attempts/paid_results.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-attempts"
---

# `learnloop.attempts.paid_results`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.attempts.paid_results` exists within [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] to own the behavior summarized by its module contract: A paid grading result that outlives a failed publication: one mechanism for every grading door.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/attempts/paid_results.py](../../../../../../src/learnloop/attempts/paid_results.py) |
| Source lines | 211 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class Operation` ([source](../../../../../../src/learnloop/attempts/paid_results.py), line 45) — What one retry of a door names.
  - `prefix(self) -> str` (line 52; public)
  - `owns(self, stored: Mapping[str, Any]) -> bool` (line 55; public)
- `class Paid` ([source](../../../../../../src/learnloop/attempts/paid_results.py), line 61) — One paid call's row: its key and what is stored under it.
  - `result(self) -> dict[str, Any]` (line 68; public)
  - `binding(self) -> dict[str, Any]` (line 72; public) — The ids the door minted for the paid request (the attempt, the run): a restore publishes under them.
  - `admission(self) -> dict[str, Any]` (line 77; public)
  - `state(self) -> str` (line 81; public)
- `request_hash(*, prompt: str, schema: Any, sample_count: int, route: Mapping[str, Any], revisions: Mapping[str, Any]) -> str` ([source](../../../../../../src/learnloop/attempts/paid_results.py), line 85) — The identity of one complete grading request.
- `restorable(repository: Any, operation: Operation, request_now: Callable[[Mapping[str, Any]], str]) -> Paid | None` ([source](../../../../../../src/learnloop/attempts/paid_results.py), line 100) — The operation's validated result whose request is the one the door would send now, oldest first, if any.
- `awaiting(repository: Any, operation: Operation) -> bool` ([source](../../../../../../src/learnloop/attempts/paid_results.py), line 120) — Whether the operation holds a validated result awaiting publication.
- `retain(repository: Any, operation: Operation, *, request: str, binding: Mapping[str, Any], result: Mapping[str, Any], admission: Mapping[str, Any] | None=None) -> Paid` ([source](../../../../../../src/learnloop/attempts/paid_results.py), line 127) — Keep a response the door has not validated yet.
- `keep_validated(repository: Any, operation: Operation, *, request: str, binding: Mapping[str, Any], result: Mapping[str, Any], observed_at: str, admission: Mapping[str, Any] | None=None) -> Paid` ([source](../../../../../../src/learnloop/attempts/paid_results.py), line 135) — Keep a response the door validated as it returned, awaiting publication.
- `validated(repository: Any, paid: Paid | None, *, observed_at: str) -> Paid | None` ([source](../../../../../../src/learnloop/attempts/paid_results.py), line 143) — The retained response passed the door's validation: restorable until it is published.
- `reject(repository: Any, paid: Paid | None, *, reason: str) -> None` ([source](../../../../../../src/learnloop/attempts/paid_results.py), line 151) — The door's validation refused the response: kept as evidence, never restored.
- `published(connection: Any, operation: Operation | None) -> None` ([source](../../../../../../src/learnloop/attempts/paid_results.py), line 159) — Mark the operation's validated results published, on the publication's own connection inside its transaction: the mark commits with the rows it published or not at all, so a committed result is never restored again.
- `publication_clock(repository: Any, paid: Paid | None, clock: Clock | None) -> tuple[Clock | None, bool]` ([source](../../../../../../src/learnloop/attempts/paid_results.py), line 171) — The clock a restored result publishes under, and whether it is the first admission's.

### Module constants

- `PURPOSE` ([src/learnloop/attempts/paid_results.py](../../../../../../src/learnloop/attempts/paid_results.py), line 40)

### Explicit exports

`__all__` declares:

- `Operation`
- `PUBLISHED`
- `awaiting`
- `PURPOSE`
- `Paid`
- `REJECTED`
- `RETAINED`
- `SUPERSEDED`
- `VALIDATED`
- `keep_validated`
- `publication_clock`
- `published`
- `reject`
- `request_hash`
- `restorable`
- `retain`
- `validated`

## Internal implementation anchors

- `_rows(rows: list[dict[str, Any]], operation: Operation) -> list[Paid]` ([source](../../../../../../src/learnloop/attempts/paid_results.py), line 96)
- `_insert(repository: Any, operation: Operation, state: str, *, request: str, binding: Mapping[str, Any], result: Mapping[str, Any], admission: Mapping[str, Any] | None, observed_at: str | None=None) -> Paid` ([source](../../../../../../src/learnloop/attempts/paid_results.py), line 190)
- `_move(repository: Any, paid: Paid, state: str, **fields: Any) -> Paid` ([source](../../../../../../src/learnloop/attempts/paid_results.py), line 201)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `module`; statically calls `reject`, `validated`
- [[Reference/Modules/learnloop/attempts/grading_support|learnloop.attempts.grading_support]] — imports `module`; statically calls `keep_validated`, `publication_clock`, `request_hash`, `restorable`, `retain`
- [[Reference/Modules/learnloop/attempts/input_capture|learnloop.attempts.input_capture]] — imports `published`; statically calls `published`
- [[Reference/Modules/learnloop/attempts/paid_grades|learnloop.attempts.paid_grades]] — imports `Operation`, `module`; statically calls `Operation`
- [[Reference/Modules/learnloop/attempts/regrade|learnloop.attempts.regrade]] — imports `module`; statically calls `publication_clock`, `published`, `reject`
- [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]] — imports `module`; statically calls `Operation`, `awaiting`
- [[Reference/Modules/learnloop/diagnosis/offline_review/runner|learnloop.diagnosis.offline_review.runner]] — imports `module`; statically calls `published`, `reject`
- [[Reference/Modules/learnloop/teacher/checks|learnloop.teacher.checks]] — imports `module`; statically calls `publication_clock`, `published`, `reject`
- [[Reference/Modules/learnloop/teacher/probes|learnloop.teacher.probes]] — imports `module`; statically calls `published`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `FrozenClock`, `parse_utc`; calls `FrozenClock`, `parse_utc`
- [[Reference/Modules/learnloop/db/stores/model_calls|learnloop.db.stores.model_calls]] — imports `checkpoints_under`, `update_checkpoint`; calls `checkpoints_under`, `update_checkpoint`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`

### Platform and third-party dependencies

- Standard library: `__future__`, `dataclasses`, `hashlib`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/attempts/grading_support|learnloop.attempts.grading_support]], [[Reference/Modules/learnloop/attempts/input_capture|learnloop.attempts.input_capture]], [[Reference/Modules/learnloop/attempts/paid_grades|learnloop.attempts.paid_grades]], [[Reference/Modules/learnloop/attempts/regrade|learnloop.attempts.regrade]] and 4 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/ad23_contract_helpers.py](../../../../../../tests/ad23_contract_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/ad23_fakes.py](../../../../../../tests/ad23_fakes.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/assumed_known_helpers.py](../../../../../../tests/assumed_known_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/causal_cold_outcomes_helpers.py](../../../../../../tests/causal_cold_outcomes_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/causal_factor_deferral_helpers.py](../../../../../../tests/causal_factor_deferral_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/causal_p2_acceptance_helpers.py](../../../../../../tests/causal_p2_acceptance_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/certification_cold_probe_helpers.py](../../../../../../tests/certification_cold_probe_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/cold_retry_reschedule_helpers.py](../../../../../../tests/cold_retry_reschedule_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/diagnosis_journey_helpers.py](../../../../../../tests/diagnosis_journey_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/diagnosis_split_helpers.py](../../../../../../tests/diagnosis_split_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/diagnostic_augmentation_helpers.py](../../../../../../tests/diagnostic_augmentation_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/diagnostic_probe_single_use_helpers.py](../../../../../../tests/diagnostic_probe_single_use_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]

## Modification guidance

- Change paid results policy here when attempts owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/attempts/paid_results.py](../../../../../../src/learnloop/attempts/paid_results.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
