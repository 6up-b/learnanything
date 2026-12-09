---
title: "learnloop.goals.certification_cold_probe"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/goals/certification_cold_probe.py"
source_paths:
  - "src/learnloop/goals/certification_cold_probe.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.goals"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Goals Exams and Certification Workflow"
aliases:
  - "learnloop.goals.certification_cold_probe module"
  - "src/learnloop/goals/certification_cold_probe.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-goals"
---

# `learnloop.goals.certification_cold_probe`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/goals/_package|learnloop.goals]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.goals.certification_cold_probe` exists within [[Reference/Modules/learnloop/goals/_package|learnloop.goals]] to own the behavior summarized by its module contract: Delayed cold probe per certified LO, and `false_certification_rate`.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/goals/certification_cold_probe.py](../../../../../../src/learnloop/goals/certification_cold_probe.py) |
| Source lines | 1983 |
| Owning package | [[Reference/Modules/learnloop/goals/_package|learnloop.goals]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `cold_probe_policy_version(config: Any) -> str` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 125) — The verdict rule a probe answered on a vault with ``config`` is scored under: v2 from the evidence reading fixes (mvp-0.61), v1 below them.
- `class ColdProbeParameters` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 231) — Resolved probe knobs plus their provenance.
  - `__getitem__(self, key: str) -> float` (line 244; internal)
  - `horizon_days(self) -> float` (line 248; public)
  - `window_days(self) -> float` (line 252; public)
  - `success_correctness(self) -> float` (line 256; public)
  - `manifest(self) -> dict[str, Any]` (line 259; public)
- `resolve_cold_probe_parameters(repository: Repository | None) -> ColdProbeParameters` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 269) — Active fitted cold-probe knobs, else the pinned heuristic defaults.
- `class CertifiedCell` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 291) — One (facet, capability) cell the certificate rests on.
  - `as_dict(self) -> dict[str, Any]` (line 310; public)
- `class Certificate` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 323) — A derived §5.3 certificate: LO + satisfying recipe + the cells it rests on.
  - `certificate_id(self) -> str` (line 334; public) — Content hash over the certificate's identity.
  - `integration_cell(self) -> CertifiedCell | None` (line 359; public)
  - `used_surface_groups(self) -> tuple[str, ...]` (line 362; public) — Every surface group the certifying evidence came from.
  - `as_receipt(self) -> dict[str, Any]` (line 373; public) — The §5.3 receipt: which cells, at what credit, from which surfaces.
- `current_certificate(vault: LoadedVault, repository: Repository, learning_object: LearningObject) -> Certificate | None` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 395) — The certificate this LO currently holds, or None if it holds none.
- `class HeldOutSelection` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 536) — The chosen probe item, or the typed reason there is none.
  - `as_dict(self) -> dict[str, Any]` (line 560; public)
- `select_held_out_probe_item(vault: LoadedVault, repository: Repository, certificate: Certificate) -> HeldOutSelection` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 598) — Pick one active item that observes a certified cell on an unused surface.
- `class ScheduleDecision` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 761) — What the scheduler did (or declined to do) for one LO.
  - `as_dict(self) -> dict[str, Any]` (line 774; public)
- `class ScheduleReport` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 789)
  - `counts(self) -> dict[str, int]` (line 794; public)
  - `as_dict(self) -> dict[str, Any]` (line 800; public)
- `schedule_certification_cold_probes(vault: LoadedVault, repository: Repository, *, learning_object_id: str | None=None, clock: Clock | None=None) -> ScheduleReport` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 810) — Queue one delayed cold probe per certified LO.
- `probe_window(certified_at: str | None, parameters: ColdProbeParameters, *, clock: Clock | None=None) -> tuple[str, str]` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1134) — ``(not_before, expires_at)`` for a certificate earned at ``certified_at``.
- `record_certification_cold_probe_attempt(vault: LoadedVault, repository: Repository, attempt: Mapping[str, Any], *, grading_source: str | None=None, grading_agent_run_id: str | None=None, grade_held_for_review: bool=False, clock: Clock | None=None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1234) — Consume a due probe and record whether the certificate held.
- `class FalseCertificationRate` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1559) — `false_certification_rate` with its denominator and availability arm.
  - `available(self) -> bool` (line 1598; public)
  - `keys(self) -> tuple[str, ...]` (line 1610; public)
  - `__getitem__(self, key: str) -> Any` (line 1613; internal)
  - `as_dict(self) -> dict[str, Any]` (line 1616; public) — The §3 B5 scoreboard entry.
- `effective_cold_probe_outcomes(repository: Repository) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1656) — The outcome store as every reader takes it NOW (held-grade-evidence, review F2).
- `false_certification_rate(repository: Repository, *, clock: Clock | None=None) -> FalseCertificationRate` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1703) — Certified-then-failed over certified-and-probed (§5.7, §3 B5).
- `cold_outcome_labels(repository: Repository) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1795) — The certification lane's cold-outcome labels, in the causal P4 shape.
- `certification_cold_probe_report(vault: LoadedVault, repository: Repository, *, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1844) — `false_certification_rate` plus the coverage of the probe lane itself.

### Module constants

- `COLD_PROBE_STORE_VERSION` ([src/learnloop/goals/certification_cold_probe.py](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 106)
- `COLD_PROBE_POLICY_VERSION` ([src/learnloop/goals/certification_cold_probe.py](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 120)
- `COLD_PROBE_POLICY_VERSION_V1` ([src/learnloop/goals/certification_cold_probe.py](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 122)
- `COLD_PROBE_TASK_KIND` ([src/learnloop/goals/certification_cold_probe.py](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 134)
- `COLD_PROBE_CASE_KIND` ([src/learnloop/goals/certification_cold_probe.py](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 136)
- `COLD_PROBE_CONTEXT_KIND` ([src/learnloop/goals/certification_cold_probe.py](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 138)
- `PROBE_VERDICTS` ([src/learnloop/goals/certification_cold_probe.py](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 144)
- `SCORED_VERDICTS` ([src/learnloop/goals/certification_cold_probe.py](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 146)
- `INDETERMINATE_REASONS` ([src/learnloop/goals/certification_cold_probe.py](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 151)
- `SCHEDULE_DECISIONS` ([src/learnloop/goals/certification_cold_probe.py](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 163)
- `HELD_OUT_BASES` ([src/learnloop/goals/certification_cold_probe.py](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 181)
- `_BASE_AVOIDED_AFFORDANCES` ([src/learnloop/goals/certification_cold_probe.py](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 190)
- `COLD_PROBE_POLICY_DEFAULTS` ([src/learnloop/goals/certification_cold_probe.py](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 209)
- `_COLD_PROBE_POLICY_BOUNDS` ([src/learnloop/goals/certification_cold_probe.py](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 221)

### Explicit exports

`__all__` declares:

- `COLD_PROBE_CASE_KIND`
- `COLD_PROBE_CONTEXT_KIND`
- `COLD_PROBE_POLICY_DEFAULTS`
- `COLD_PROBE_POLICY_VERSION`
- `COLD_PROBE_POLICY_VERSION_V1`
- `COLD_PROBE_STORE_VERSION`
- `COLD_PROBE_TASK_KIND`
- `Certificate`
- `CertifiedCell`
- `ColdProbeParameters`
- `FalseCertificationRate`
- `HELD_OUT_BASES`
- `HeldOutSelection`
- `INDETERMINATE_REASONS`
- `PROBE_VERDICTS`
- `SCHEDULE_DECISIONS`
- `SCORED_VERDICTS`
- `ScheduleDecision`
- `ScheduleReport`
- `certification_cold_probe_report`
- `cold_outcome_labels`
- `cold_probe_policy_version`
- `current_certificate`
- `effective_cold_probe_outcomes`
- `false_certification_rate`
- `probe_window`
- `record_certification_cold_probe_attempt`
- `resolve_cold_probe_parameters`
- `schedule_certification_cold_probes`
- `select_held_out_probe_item`

## Internal implementation anchors

- `_recipe(learning_object: LearningObject, blueprint_id: str, recipe_id: str)` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 480)
- `_certified_components(vault: LoadedVault, recipe, gaps) -> list[tuple[Any, str]]` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 490) — The components `recipe_gaps` actually gated on, with their roles.
- `_unverified_imports(vault: LoadedVault, repository: Repository) -> set[str]` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 577)
- `_shown_items(vault: LoadedVault, repository: Repository, item_ids: Any) -> set[str]` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 587) — Candidates that are no longer an independent check (exam protection): the learner has already been shown their own material, ever (owner default 2026-10-13), or they are made from held-out material, which a cold probe would put in front of the learner (Codex review F1).
- `_selection_inventory_trigger(vault: LoadedVault, repository: Repository, certificate: Certificate) -> str` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1056) — Stable pre-selection identity for the currently available item pool.
- `_target_learning_objects(vault: LoadedVault, learning_object_id: str | None) -> list[LearningObject]` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1102)
- `_cancel_stale_probes(repository: Repository, learning_object_id: str, *, clock: Clock | None=None) -> ScheduleDecision` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1111) — Retire probes for an LO that is no longer certified.
- `_probe_context(certificate: Certificate, selection: HeldOutSelection, parameters: ColdProbeParameters, not_before: str, expires_at: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1158) — Everything the consume side will need, resolved NOW (migration 124's rule).
- `_avoided_affordances(certificate: Certificate, selection: HeldOutSelection) -> tuple[str, ...]` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1208) — What the probe gives up relative to the certifying evidence.
- `_record_probe_outcome(vault: LoadedVault, repository: Repository, attempt: Mapping[str, Any], *, grading_source: str | None, grading_agent_run_id: str | None, grade_held_for_review: bool=False, clock: Clock | None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1283)
- `_nothing_assessed(vault: LoadedVault, repository: Repository, attempt_id: str) -> bool` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1469) — At the evidence reading fixes (mvp-0.61), whether every current criterion row of the probe answer is marked unassessed (``held_grades.pfc_assessments``: PF-c's nothing-assessed state); always False below them, where such an answer is scored from its correctness (refactor bug led…
- `_attempt_is_assisted(attempt: Mapping[str, Any]) -> bool` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1485) — The shared assistance test, not a local re-derivation.
- `_certificate_state_at_probe(vault: LoadedVault, repository: Repository, learning_object_id: str, certificate_id: str) -> str` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1503) — ``active`` iff the LO still holds the exact certificate being probed.
- `_grader_stamp(repository: Repository, attempt_id: str, *, grading_source: str | None, grading_agent_run_id: str | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1520) — Grader provenance for the label, following `diagnosis_adjudication`.
- `_rate(bucket: Mapping[str, int]) -> float | None` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1783)
- `_horizon_key(value: Any) -> str` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1788)
- `_carried(context: Mapping[str, Any], key: str, fallback: float) -> float` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1927) — A numeric knob carried on the task, else the live default.
- `_content_id(prefix: str, value: Any) -> str` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1943)
- `_iso(value) -> str` ([source](../../../../../../src/learnloop/goals/certification_cold_probe.py), line 1948)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `record_certification_cold_probe_attempt`; statically calls `record_certification_cold_probe_attempt`
- [[Reference/Modules/learnloop/attempts/post_attempt|learnloop.attempts.post_attempt]] — imports `schedule_certification_cold_probes`; statically calls `schedule_certification_cold_probes`
- [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]] — imports `certification_cold_probe_report`, `schedule_certification_cold_probes`; statically calls `certification_cold_probe_report`, `schedule_certification_cold_probes`
- [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]] — imports `schedule_certification_cold_probes`; statically calls `schedule_certification_cold_probes`
- [[Reference/Modules/learnloop_sidecar/handlers/measurement|learnloop_sidecar.handlers.measurement]] — imports `certification_cold_probe_report`, `schedule_certification_cold_probes`; statically calls `certification_cold_probe_report`, `schedule_certification_cold_probes`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `evidence_reading_fixes_on`; calls `evidence_reading_fixes_on`
- [[Reference/Modules/learnloop/attempts/coldness_receipt|learnloop.attempts.coldness_receipt]] — imports `LANE_CERTIFICATION_COLD_PROBE`, `evaluate_final_coldness`, `record_final_receipt`, `record_schedule_refusal_receipt`; calls `evaluate_final_coldness`, `record_final_receipt`, `record_schedule_refusal_receipt`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `SystemClock`, `parse_utc`, `utc_now_iso`; calls `SystemClock`, `parse_utc`, `utc_now_iso`
- [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]] — imports `exposed_items`; calls `exposed_items`
- [[Reference/Modules/learnloop/db/connection|learnloop.db.connection]] — imports `connect`; calls `connect`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/db/stores/source_service|learnloop.db.stores.source_service]] — imports `unverified_import_ids`; calls `unverified_import_ids`
- [[Reference/Modules/learnloop/diagnosis/causal_activity_policy|learnloop.diagnosis.causal_activity_policy]] — imports `attempt_counts_as_assisted`; calls `attempt_counts_as_assisted`
- [[Reference/Modules/learnloop/goals/goal_certification|learnloop.goals.goal_certification]] — imports `lo_certification`, `recipe_gaps`; calls `lo_certification`, `recipe_gaps`
- [[Reference/Modules/learnloop/held_grades|learnloop.held_grades]] — imports `held_attempt_ids`, `pfc_assessments`; calls `held_attempt_ids`, `pfc_assessments`
- [[Reference/Modules/learnloop/learner/contract_reachability|learnloop.learner.contract_reachability]] — imports `CONTRACT_MODALITIES`, `build_instrument_pool`; calls `build_instrument_pool`
- [[Reference/Modules/learnloop/outcome_contract|learnloop.outcome_contract]] — imports `GRADE_HELD_FOR_REVIEW`, `PFC_NOTHING_ASSESSED`
- [[Reference/Modules/learnloop/params/fitted_params|learnloop.params.fitted_params]] — imports `CERTIFICATION_COLD_PROBE_SCOPE`, `resolve_bounded_knobs`; calls `resolve_bounded_knobs`
- [[Reference/Modules/learnloop/substrate/canonical_projection|learnloop.substrate.canonical_projection]] — imports `surface_group_id`; calls `surface_group_id`
- [[Reference/Modules/learnloop/substrate/instrument_serving|learnloop.substrate.instrument_serving]] — imports `unservable_reason`; calls `unservable_reason`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `LearningObject`, `LoadedVault`

### Platform and third-party dependencies

- Standard library: `__future__`, `contextlib`, `dataclasses`, `datetime`, `hashlib`, `json`, `logging`, `math`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Goals Exams and Certification Workflow]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/attempts/post_attempt|learnloop.attempts.post_attempt]], [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]], [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]], [[Reference/Modules/learnloop_sidecar/handlers/measurement|learnloop_sidecar.handlers.measurement]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/certification_cold_probe_helpers.py](../../../../../../tests/certification_cold_probe_helpers.py) — direct import
- [tests/test_certification_cold_probe.py](../../../../../../tests/test_certification_cold_probe.py) — direct import
  - `test_a_fresh_diagnostic_surface_remains_selectable_for_the_probe`
  - `test_a_queued_probe_refuses_an_assisted_attempt`
  - `test_a_superseded_certificate_has_its_probe_cancelled_and_a_fresh_one_queued`
  - `test_abstained_probes_are_not_training_labels`
  - `test_an_uncertified_lo_schedules_nothing`
  - `test_certificate_id_and_selection_are_deterministic`
  - `test_cli_schedules_and_reports_the_unavailable_arm`
  - `test_cold_outcome_labels_expose_the_causal_p4_shape`
  - `test_new_inventory_creates_a_fresh_opportunity_after_structural_refusal`
  - `test_no_active_instrument_at_all_reports_no_candidate`
  - `test_one_probe_per_certified_lo_idempotently`
  - `test_only_administered_diagnostic_candidates_means_no_held_out_surface`
  - `test_outcome_rows_are_append_only`
  - `test_probe_against_a_withdrawn_certificate_abstains_rather_than_failing`
  - `test_probe_is_due_at_the_horizon_and_invisible_before_it`
  - `test_probe_prefers_the_whole_task_item_that_covers_integration`
  - `test_probe_records_a_durable_versioned_label`
  - `test_rate_is_correct_over_a_mix_of_held_and_failed_certificates`
  - `test_rate_over_zero_probes_is_unavailable_not_zero`
  - `test_selected_surface_is_never_one_the_certificate_used`
  - `test_selection_never_picks_an_administered_diagnostic_surface`
  - `test_shared_surface_group_makes_the_certificate_unmeasurable`
  - `test_the_only_instrument_being_the_certifying_one_is_unmeasurable`
  - `test_withdrawn_certificate_schedules_nothing_and_cancels_a_queued_probe`
- [tests/test_certification_serving_reservation.py](../../../../../../tests/test_certification_serving_reservation.py) — direct import
  - `test_dead_by_date_matches_the_no_reservation_rows`
- [tests/test_evidence_reading_successor.py](../../../../../../tests/test_evidence_reading_successor.py) — direct import
  - `test_k5_3_a_probe_answer_with_every_criterion_unassessed_abstains`
- [tests/test_exam_protection.py](../../../../../../tests/test_exam_protection.py) — direct import
  - `test_an_exposed_import_never_becomes_a_certification_cold_probe`
- [tests/test_exam_protection_review.py](../../../../../../tests/test_exam_protection_review.py) — direct import
  - `test_with_the_switch_off_shown_material_is_selected_as_before`
- [tests/test_goal_certification_any_of.py](../../../../../../tests/test_goal_certification_any_of.py) — direct import
  - `test_all_of_only_recipe_behaviour_is_unchanged`
  - `test_any_of_only_recipe_does_not_certify_without_evidence`
  - `test_certificate_cells_include_the_satisfying_alternative`
  - `test_certificate_id_tracks_which_alternative_certified`
  - `test_recipe_with_no_contract_component_never_certifies`
- [tests/test_held_grade_evidence.py](../../../../../../tests/test_held_grade_evidence.py) — direct import
  - `test_f3_a_held_cold_probe_abstains_from_certification_validation`
  - `test_review_f2_a_scored_cold_probe_regraded_into_a_hold_abstains`
- [tests/test_instrument_servability_journeys.py](../../../../../../tests/test_instrument_servability_journeys.py) — direct import
  - `test_the_certification_cold_probe_selects_an_instrument_as_its_held_out_item`
- [tests/test_lesson_steps_ls6a_measurement.py](../../../../../../tests/test_lesson_steps_ls6a_measurement.py) — direct import
  - `test_a_fault_that_rolls_the_attempt_back_leaves_no_disposition`
- [tests/test_scoreboard.py](../../../../../../tests/test_scoreboard.py) — direct import
  - `test_false_certification_rate_is_composed_from_item_4_2`
- [tests/test_sidecar_contract.py](../../../../../../tests/test_sidecar_contract.py) — direct import
  - `test_sidecar_submission_schedules_certification_cold_probe`

## Modification guidance

- Change certification cold probe policy here when goals owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/goals/certification_cold_probe.py](../../../../../../src/learnloop/goals/certification_cold_probe.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
