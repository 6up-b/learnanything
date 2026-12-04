---
title: "learnloop.scheduling.serving_exclusions"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/scheduling/serving_exclusions.py"
source_paths:
  - "src/learnloop/scheduling/serving_exclusions.py"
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
  - "learnloop.scheduling.serving_exclusions module"
  - "src/learnloop/scheduling/serving_exclusions.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-scheduling"
---

# `learnloop.scheduling.serving_exclusions`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.scheduling.serving_exclusions` exists within [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] to own the behavior summarized by its module contract: Items routine serving never offers, shared by Today's queue, the quick check and ``find_practice``.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/scheduling/serving_exclusions.py](../../../../../../src/learnloop/scheduling/serving_exclusions.py) |
| Source lines | 479 |
| Owning package | [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class ServingExclusions` ([source](../../../../../../src/learnloop/scheduling/serving_exclusions.py), line 88)
  - `item_ids(self) -> frozenset[str]` (line 118; public) — What routine serving never offers.
  - `out_of_timing_item_ids(self) -> frozenset[str]` (line 126; public) — What a selector outside the scheduler's timing never offers.
- `routine_serving_exclusions(vault: Any, repository: Repository, *, now: datetime) -> ServingExclusions` ([source](../../../../../../src/learnloop/scheduling/serving_exclusions.py), line 132) — The shared exclusion sets, each read once at the caller's instant.
- `learner_deferred_item_ids(connection: sqlite3.Connection, *, now_iso: str) -> frozenset[str]` ([source](../../../../../../src/learnloop/scheduling/serving_exclusions.py), line 175) — Items whose latest "Not right now" deferral is still inside its backoff at ``now_iso``, with no attempt since it.
- `learner_deferrals(connection: sqlite3.Connection, *, now_iso: str) -> dict[str, str]` ([source](../../../../../../src/learnloop/scheduling/serving_exclusions.py), line 182) — :func:`learner_deferred_item_ids` with each item's deferral time (its latest deferral's ``created_at``).
- `hold_deferred_followups(pending: list[dict[str, Any]], exclusions: ServingExclusions, withheld: Callable[[str, str], None]) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/scheduling/serving_exclusions.py), line 206) — The follow-up door's "Not right now": a deferred item's follow-up is withheld for the backoff, except a cold measurement (a cold retry, a certification check).
- `routine_withhold_reason(vault: Any, item: Any, state: Any, exclusions: ServingExclusions, *, own_check: bool=False) -> str | None` ([source](../../../../../../src/learnloop/scheduling/serving_exclusions.py), line 236) — Why routine serving never offers ``item`` now, or None.
- `reachable_withhold_reason(vault: Any, item: Any, state: Any, exclusions: ServingExclusions) -> str | None` ([source](../../../../../../src/learnloop/scheduling/serving_exclusions.py), line 305) — The routine gate as the build's reachable set asks it: a due generated delayed check (teacher TE6) passes its reservation and parking here, so it reaches the admission, which serves it only as its own Check once (a request) and refuses it to every routine path.
- `class BuildGates(Protocol)` ([source](../../../../../../src/learnloop/scheduling/serving_exclusions.py), line 359) — The build's per-item gates after the routine one.
  - `freshness_gate(self, item: Any, state: Any) -> str | None` (line 364; public) — A diagnostic_probe surface outside an in-progress, unblocked episode.
  - `device_gate(self, item: Any, state: Any) -> str | None` (line 367; public) — An item this build's device cannot answer (mobile PR-6, a phone's build).
  - `placement_gate(self, item: Any, state: Any) -> str | None` (line 370; public) — Placement's withholding of an unrequested item (assumed, maintained).
  - `cold_start_gate(self, item: Any, state: Any) -> str | None` (line 373; public) — An unrequested item on a never-practised LO with nothing to start it.
  - `probe_gate(self, item: Any, state: Any) -> str | None` (line 376; public) — A diagnostic_probe surface of an in-progress episode that is not a probe this build (surface seen, no binding, its value below its minutes, no information).
- `admission_reason(vault: Any, item: Any, state: Any, exclusions: ServingExclusions, gates: BuildGates | None, *, requested: bool, intent_gate: Any=None) -> str | None` ([source](../../../../../../src/learnloop/scheduling/serving_exclusions.py), line 382) — Why the build does not serve ``item`` now, or None: THE per-item admission predicate (orchestrator ruling R1).
- `out_of_timing_serving_exclusions(vault: Any, repository: Repository, *, cold_followup_kinds: Iterable[str], reveal_window: timedelta, clock: Clock, exclude_reveal_ids: Iterable[str] | None=None) -> ServingExclusions` ([source](../../../../../../src/learnloop/scheduling/serving_exclusions.py), line 436) — The routine sets plus the items reserved by unexpired open cold follow-up tasks of ``cold_followup_kinds`` and the items revealed within ``reveal_window`` (the cold retrieval delay), read once at the caller's clock.

### Module constants

- `ROUTINE_GATES` ([src/learnloop/scheduling/serving_exclusions.py](../../../../../../src/learnloop/scheduling/serving_exclusions.py), line 315)
- `DEVICE_INELIGIBLE` ([src/learnloop/scheduling/serving_exclusions.py](../../../../../../src/learnloop/scheduling/serving_exclusions.py), line 335)
- `BUILD_GATES` ([src/learnloop/scheduling/serving_exclusions.py](../../../../../../src/learnloop/scheduling/serving_exclusions.py), line 338)
- `ADMISSION_GATES` ([src/learnloop/scheduling/serving_exclusions.py](../../../../../../src/learnloop/scheduling/serving_exclusions.py), line 353)
- `PROBE_RESERVED_GATES` ([src/learnloop/scheduling/serving_exclusions.py](../../../../../../src/learnloop/scheduling/serving_exclusions.py), line 356)

## Internal implementation anchors

- `_learner_deferred(vault: Any, repository: Repository, now: datetime) -> frozenset[str]` ([source](../../../../../../src/learnloop/scheduling/serving_exclusions.py), line 166)
- `_lesson_delayed_due(repository: Repository, now: datetime) -> frozenset[str]` ([source](../../../../../../src/learnloop/scheduling/serving_exclusions.py), line 224) — Teacher TE6's due generated checks (``scheduling.lesson_delayed.due_items``), read at the caller's instant.
- `_iso(value: Any) -> str` ([source](../../../../../../src/learnloop/scheduling/serving_exclusions.py), line 432)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/adherence/deferrals|learnloop.daily_plan.adherence.deferrals]] — imports `learner_deferred_item_ids`; statically calls `learner_deferred_item_ids`
- [[Reference/Modules/learnloop/daily_plan/objective_inputs|learnloop.daily_plan.objective_inputs]] — imports `routine_serving_exclusions`; statically calls `routine_serving_exclusions`
- [[Reference/Modules/learnloop/daily_plan/put_off|learnloop.daily_plan.put_off]] — imports `learner_deferrals`; statically calls `learner_deferrals`
- [[Reference/Modules/learnloop/daily_plan/slot_facts|learnloop.daily_plan.slot_facts]] — imports `out_of_timing_serving_exclusions`; statically calls `out_of_timing_serving_exclusions`
- [[Reference/Modules/learnloop/diagnosis/quick_check|learnloop.diagnosis.quick_check]] — imports `out_of_timing_serving_exclusions`; statically calls `out_of_timing_serving_exclusions`
- [[Reference/Modules/learnloop/practice_index/admission|learnloop.practice_index.admission]] — imports `out_of_timing_serving_exclusions`; statically calls `out_of_timing_serving_exclusions`
- [[Reference/Modules/learnloop/scheduling/scheduler|learnloop.scheduling.scheduler]] — imports `DEVICE_INELIGIBLE`, `PROBE_RESERVED_GATES`, `admission_reason`, `module`, `out_of_timing_serving_exclusions`, `reachable_withhold_reason`, `routine_serving_exclusions`; statically calls `admission_reason`, `hold_deferred_followups`, `out_of_timing_serving_exclusions`, `reachable_withhold_reason`, `routine_serving_exclusions`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `not_right_now_on`, `untaken_episode_end_on`; calls `not_right_now_on`, `untaken_episode_end_on`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`
- [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]] — imports `held_out_items`, `held_out_selection_active`; calls `held_out_items`, `held_out_selection_active`
- [[Reference/Modules/learnloop/db/connection|learnloop.db.connection]] — imports `connect`; calls `connect`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/db/stores/practice_index|learnloop.db.stores.practice_index]] — imports `items_revealed_between`; calls `items_revealed_between`
- [[Reference/Modules/learnloop/followup_serve/identity|learnloop.followup_serve.identity]] — imports `LESSON_DELAYED_SOURCE`, `door_sets`, `generated_probe_ids`, `ids_of_source`; calls `door_sets`, `generated_probe_ids`, `ids_of_source`
- [[Reference/Modules/learnloop/goals/exam_pool|learnloop.goals.exam_pool]] — imports `reserved_item_ids`; calls `reserved_item_ids`
- [[Reference/Modules/learnloop/scheduling/controller_ownership|learnloop.scheduling.controller_ownership]] — imports `module`; calls `staged_owned_practice_item_ids`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed|learnloop.scheduling.lesson_delayed]] — imports `due_items`; calls `due_items`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `COLD_FOLLOWUP_TASK_KINDS`, `FollowupTask`
- [[Reference/Modules/learnloop/substrate/instrument_serving|learnloop.substrate.instrument_serving]] — imports `unservable_reason`; calls `unservable_reason`
- [[Reference/Modules/learnloop/vault/lifecycle|learnloop.vault.lifecycle]] — imports `practice_item_servable`; calls `practice_item_servable`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `dataclasses`, `datetime`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Start a Learning Cycle]]
- [[Continue a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/adherence/deferrals|learnloop.daily_plan.adherence.deferrals]], [[Reference/Modules/learnloop/daily_plan/objective_inputs|learnloop.daily_plan.objective_inputs]], [[Reference/Modules/learnloop/daily_plan/put_off|learnloop.daily_plan.put_off]], [[Reference/Modules/learnloop/daily_plan/slot_facts|learnloop.daily_plan.slot_facts]], [[Reference/Modules/learnloop/diagnosis/quick_check|learnloop.diagnosis.quick_check]] and 2 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_ad23_inversion.py](../../../../../../tests/test_ad23_inversion.py) — direct import
  - `test_the_codes_vocabulary_covers_the_incumbents_reasons`
- [tests/test_ad2_serving.py](../../../../../../tests/test_ad2_serving.py) — direct import
- [tests/test_attempt_content_state_successor.py](../../../../../../tests/test_attempt_content_state_successor.py) — direct import
- [tests/test_certification_serving_reservation.py](../../../../../../tests/test_certification_serving_reservation.py) — direct import
  - `test_read_queue_withholds_the_reserved_question_and_names_why`
  - `test_reservation_uses_the_callers_pinned_date`
- [tests/test_device_eligibility.py](../../../../../../tests/test_device_eligibility.py) — direct import
  - `test_a_check_once_asks_the_same_gate`
- [tests/test_exam_protection_review.py](../../../../../../tests/test_exam_protection_review.py) — direct import
  - `test_an_item_marked_held_out_after_its_import_leaves_routine_practice`
  - `test_with_the_switch_off_routine_practice_serves_held_out_material_as_before`
- [tests/test_followup_single_use.py](../../../../../../tests/test_followup_single_use.py) — direct import
  - `test_a_request_never_gets_one_even_unserved`
  - `test_the_gates_are_named`
- [tests/test_intent_codex_rereview.py](../../../../../../tests/test_intent_codex_rereview.py) — direct import
  - `test_f11_a_held_out_cold_sibling_never_suppresses_the_servable_candidate`
- [tests/test_intent_exclusion.py](../../../../../../tests/test_intent_exclusion.py) — direct import
- [tests/test_intent_fix_round6.py](../../../../../../tests/test_intent_fix_round6.py) — direct import
- [tests/test_intent_orchestrator_rulings.py](../../../../../../tests/test_intent_orchestrator_rulings.py) — direct import
  - `test_r1_every_gate_of_the_build_is_the_admission_predicates`
- [tests/test_k1_remediation_cold_reservation.py](../../../../../../tests/test_k1_remediation_cold_reservation.py) — direct import
  - `test_a_cold_item_chosen_for_a_treatment_is_reserved_before_its_task_exists`
  - `test_the_learner_initiated_selectors_keep_the_wider_reservation`
- [tests/test_placement_fixture_copies.py](../../../../../../tests/test_placement_fixture_copies.py) — direct import
- [tests/test_protection_surface_matrix.py](../../../../../../tests/test_protection_surface_matrix.py) — direct import
- [tests/test_ro5_checks.py](../../../../../../tests/test_ro5_checks.py) — direct import
  - `test_no_protected_or_exam_reserved_item_is_ever_eligible`
- [tests/test_router_r2a_landing.py](../../../../../../tests/test_router_r2a_landing.py) — direct import
- [tests/test_teacher_te2_probes.py](../../../../../../tests/test_teacher_te2_probes.py) — direct import
  - `test_a_probe_is_generated_once_served_cold_and_never_again`
- [tests/test_teacher_te6_delayed_doors.py](../../../../../../tests/test_teacher_te6_delayed_doors.py) — direct import
- [tests/test_ux_phase4_feedback.py](../../../../../../tests/test_ux_phase4_feedback.py) — direct import

## Modification guidance

- Change serving exclusions policy here when scheduling owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/scheduling/serving_exclusions.py](../../../../../../src/learnloop/scheduling/serving_exclusions.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
