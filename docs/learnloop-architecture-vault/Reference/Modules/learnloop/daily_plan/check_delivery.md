---
title: "learnloop.daily_plan.check_delivery"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/daily_plan/check_delivery.py"
source_paths:
  - "src/learnloop/daily_plan/check_delivery.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.daily_plan"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.daily_plan.check_delivery module"
  - "src/learnloop/daily_plan/check_delivery.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-daily-plan"
---

# `learnloop.daily_plan.check_delivery`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/daily_plan/_package|learnloop.daily_plan]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.daily_plan.check_delivery` exists within [[Reference/Modules/learnloop/daily_plan/_package|learnloop.daily_plan]] to own the behavior summarized by its module contract: How often a lesson's planned delayed check is actually answered cold: the receipts classified as of a decision, and the one-trial seed's Beta posterior over that completion probability (spec_teacher_v2 §7.4).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py) |
| Source lines | 497 |
| Owning package | [[Reference/Modules/learnloop/daily_plan/_package|learnloop.daily_plan]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class Trial` ([source](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 103) — One planned delayed-check entry, classified as of the read.
- `class DeliveryCounts` ([source](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 120) — The sufficient statistics for one purpose and regime as of ``as_of``.
  - `censored(self) -> int` (line 133; public)
- `class DeliveryPosterior` ([source](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 138) — ``Beta(alpha, beta)`` over the cold-completion probability of one committed check, or its limiting point mass at an endpoint (``alpha = 0``: exactly 0; ``beta = 0``: exactly 1).
  - `predictive_mean(self) -> float` (line 152; public)
  - `endpoint(self) -> float | None` (line 156; public) — The point mass at an endpoint, or None when both shapes are positive.
  - `as_dict(self) -> dict[str, Any]` (line 165; public)
- `posterior(counts: DeliveryCounts, *, eligible_now: bool) -> DeliveryPosterior` ([source](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 175) — The one-trial seed updated by the resolved trials: ``alpha = e + S``, ``beta = (1 − e) + F``.
- `counts(trials: Iterable[Trial], *, purpose: str, as_of: str, regime: str=LEGACY_REGIME) -> DeliveryCounts` ([source](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 183) — One purpose's and regime's statistics over classified trials (another purpose's never pooled in).
- `classify(repository: Any, *, as_of: str, config: Any=None) -> tuple[Trial, ...]` ([source](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 411) — Every planned delayed-check entry of every lesson receipt recorded by ``as_of``, classified as of then.
- `statistics(repository: Any, *, as_of: str, config: Any=None, purposes: Sequence[str]=PURPOSES) -> dict[str, DeliveryCounts]` ([source](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 484) — Each purpose's counts as of ``as_of`` (the legacy regime's).

### Module constants

- `DELIVERY_POLICY_VERSION` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 64)
- `PRIORS_VERSION` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 66)
- `SEED_BASIS` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 67)
- `SEED_TRIALS` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 70)
- `LEGACY_REGIME` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 72)
- `GENERATED_REGIME` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 74)
- `PURPOSES` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 75)
- `SUCCESS` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 77)
- `FAILURE` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 78)
- `CENSORED` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 79)
- `NOT_A_TRIAL` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 80)
- `MISSING` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 83)
- `ANSWERED_COLD` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 84)
- `SETTLED` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 85)
- `STOPPED` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 86)
- `WITHDRAWN_SHOWN_IN_LESSON` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 89)
- `REPLACED` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 90)
- `NOT_YET_DUE` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 91)
- `PAUSED` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 92)
- `NOT_PENDING` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 93)
- `UNGRADED` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 94)
- `PENDING` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 95)
- `NO_COMMITMENT` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 96)
- `UNKNOWN_COMMITMENT` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 97)
- `_SERVE` ([src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 99)

### Explicit exports

`__all__` declares:

- `ANSWERED_COLD`
- `CENSORED`
- `DELIVERY_POLICY_VERSION`
- `DeliveryCounts`
- `DeliveryPosterior`
- `FAILURE`
- `GENERATED_REGIME`
- `LEGACY_REGIME`
- `MISSING`
- `NOT_A_TRIAL`
- `NOT_PENDING`
- `NOT_YET_DUE`
- `PAUSED`
- `PENDING`
- `PRIORS_VERSION`
- `PURPOSES`
- `REPLACED`
- `SEED_BASIS`
- `SEED_TRIALS`
- `SETTLED`
- `STOPPED`
- `SUCCESS`
- `Trial`
- `UNGRADED`
- `classify`
- `counts`
- `posterior`
- `statistics`

## Internal implementation anchors

- `_table(connection: Any, name: str) -> bool` ([source](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 204)
- `_snapshots_as_of(connection: Any, as_of: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 209) — Every commitment as it stood at ``as_of``: created by then, its head the latest version by then, its events those recorded by then, folded by the intent resolver's own fold.
- `_satisfied_by(connection: Any, commitment_id: str, as_of: str) -> list[str]` ([source](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 240) — The administrations settlement recorded as satisfying the commitment by ``as_of`` (attempt ids; may be empty strings for a satisfaction recorded without one).
- `_settled_answer(connection: Any, commitment_id: str, as_of: str, *, derived: Mapping[str, Any] | None) -> str | None` ([source](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 257) — A satisfaction recorded by ``as_of`` whose answer counts: the administration's attempt id when its grade is usable then, ``""`` for a satisfaction that names no attempt this store holds (the event is the evidence), or None (no satisfaction, or only ones whose answer was not grad…
- `_grade_usable(connection: Any, attempt: Mapping[str, Any], as_of: str) -> bool` ([source](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 275) — The attempt's grade could be used at ``as_of``: it has a correctness, and it was not held for review then.
- `_answer(repository: Any, connection: Any, snapshot: Any, *, item_id: str, learning_object_id: str | None, as_of: str, default_days: int, known: str) -> tuple[Mapping[str, Any] | None, Any]` ([source](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 313) — The attempt that answers the check by ``as_of`` (the intent resolver's rule over the entry's own item), and the check's effective date then.
- `_replaced(snapshots: Mapping[str, Any], snapshot: Any, item_id: str, learning_object_id: str | None) -> bool` ([source](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 352) — Another commitment decides the check's item as of the read (the intent resolver's F21 rule for an item-level check).
- `_outcome(repository: Any, connection: Any, entry: Mapping[str, Any], snapshots: Mapping[str, Any], *, as_of: str, cutoff: Any, default_days: int, known: str) -> tuple[str, str, str | None]` ([source](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 362) — One entry's ``(outcome, reason, answering attempt)`` as of ``as_of`` (the module's table, in its order).
- `_shown_in_lesson(connection: Any, commitment_id: str) -> bool` ([source](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 400) — TE8a: the commitment was retired because its own lesson showed its item (the delayed-check ledger's ``exposed`` with the lesson's reason).
- `_generated_entry(repository: Any, entry: Mapping[str, Any], lesson_id: str, *, as_of: str, known: str) -> tuple[dict[str, Any], tuple[str, str] | None]` ([source](../../../../../../src/learnloop/daily_plan/check_delivery.py), line 463) — A generated check's entry as of ``as_of`` (its question and commitment from the ledger), and its settled ``(outcome, reason)`` when the ledger alone decides it: missing or exposed is a failure, still being written is censored.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/check_inputs|learnloop.daily_plan.check_inputs]] — imports `LEGACY_REGIME`, `module`; statically calls `counts`, `posterior`
- [[Reference/Modules/learnloop/daily_plan/lesson_offer|learnloop.daily_plan.lesson_offer]] — imports `classify`; statically calls `classify`

### Repository tooling consumers

- [scripts/check_credit_report.py](../../../../../../scripts/check_credit_report.py); calls `_answer`, `_snapshots_as_of`, `classify`, `counts`, `posterior`, `statistics`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `parse_utc`; calls `parse_utc`
- [[Reference/Modules/learnloop/db/attempt_availability|learnloop.db.attempt_availability]] — imports `attempt_time_sql`; calls `attempt_time_sql`
- [[Reference/Modules/learnloop/db/stores/check_administrations|learnloop.db.stores.check_administrations]] — imports `module`; calls `held_windows`
- [[Reference/Modules/learnloop/db/stores/intent_reads|learnloop.db.stores.intent_reads]] — imports `module`; calls `commitment_tables_present`, `events_for`, `head_targets_for`, `versions_for`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `receipt_check_entries`; calls `receipt_check_entries`
- [[Reference/Modules/learnloop/held_grades|learnloop.held_grades]] — imports `held_for_review_attempts`; calls `held_for_review_attempts`
- [[Reference/Modules/learnloop/outcome_contract|learnloop.outcome_contract]] — imports `grade_held_for_review`; calls `grade_held_for_review`
- [[Reference/Modules/learnloop/scheduling/intent/resolution|learnloop.scheduling.intent.resolution]] — imports `Resolution`, `snapshot_from_rows`; calls `Resolution`, `snapshot_from_rows`
- [[Reference/Modules/learnloop/scheduling/intent/serving|learnloop.scheduling.intent.serving]] — imports `check_date`, `held_by_inline`, `on_your_own`; calls `check_date`, `held_by_inline`, `on_your_own`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed|learnloop.scheduling.lesson_delayed]] — imports `module`; calls `checks`, `current_state`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `check_once_at_attempt`; calls `check_once_at_attempt`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `datetime`, `hashlib`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/check_inputs|learnloop.daily_plan.check_inputs]], [[Reference/Modules/learnloop/daily_plan/lesson_offer|learnloop.daily_plan.lesson_offer]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_check_credit_activation.py](../../../../../../tests/test_check_credit_activation.py) — direct import
- [tests/test_check_delivery.py](../../../../../../tests/test_check_delivery.py) — direct import
  - `test_a_later_decision_sees_the_late_grade_and_the_redated_answer`
  - `test_a_settled_answer_counts_once_before_and_after_its_settlement`
  - `test_an_answer_held_by_an_inline_check_answers_nothing_in_the_delivery_read`
  - `test_an_empty_vault_predicts_exactly_the_availability`
  - `test_before_its_answer_is_known_nothing_counts`
  - `test_every_class_as_of_a_decision`
  - `test_resolved_checks_move_the_seed`
  - `test_retention_and_transfer_are_pooled_apart`
- [tests/test_teacher_te6_delayed_evidence.py](../../../../../../tests/test_teacher_te6_delayed_evidence.py) — direct import
  - `test_a_missing_generated_check_is_a_delivery_failure`
  - `test_the_delivery_reader_pools_generated_checks_apart`
- [tests/test_teacher_te6_lifecycle.py](../../../../../../tests/test_teacher_te6_lifecycle.py) — direct import
  - `test_an_exposure_is_recorded_by_the_worker_and_delivery_stops_counting_it_pending`
- [tests/test_teacher_te6_retry_and_exposure.py](../../../../../../tests/test_teacher_te6_retry_and_exposure.py) — direct import
  - `test_a_later_answer_never_changes_an_earlier_delivery_reading`
- [tests/test_teacher_te8a_open_lessons.py](../../../../../../tests/test_teacher_te8a_open_lessons.py) — direct import
  - `test_the_delivery_reader_counts_a_partial_receipts_check_as_one_trial`
- [tests/test_teacher_te8a_sittings.py](../../../../../../tests/test_teacher_te8a_sittings.py) — direct import
  - `test_a_check_withdrawn_because_its_lesson_showed_it_is_a_delivery_failure_named_as_such`

## Modification guidance

- Make changes here when the responsibility remains check delivery within learnloop.daily_plan; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/daily_plan/check_delivery.py](../../../../../../src/learnloop/daily_plan/check_delivery.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
