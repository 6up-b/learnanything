---
title: "learnloop.diagnosis.causal_probe_coherence"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/diagnosis/causal_probe_coherence.py"
source_paths:
  - "src/learnloop/diagnosis/causal_probe_coherence.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.diagnosis"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Process Model Output"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.diagnosis.causal_probe_coherence module"
  - "src/learnloop/diagnosis/causal_probe_coherence.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-diagnosis"
---

# `learnloop.diagnosis.causal_probe_coherence`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.diagnosis.causal_probe_coherence` exists within [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] to own the behavior summarized by its module contract: Causal probe coherence.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/diagnosis/causal_probe_coherence.py](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py) |
| Source lines | 1917 |
| Owning package | [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class CausalProbeParameters` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 120) — Resolved probe-policy knobs plus their provenance.
  - `__getitem__(self, key: str) -> float` (line 133; internal)
  - `recent_diagnostic_limit(self) -> int` (line 137; public)
  - `manifest(self) -> dict[str, Any]` (line 140; public)
- `resolve_causal_probe_parameters(repository: Repository | None) -> CausalProbeParameters` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 150) — Active fitted probe-policy knobs, else the pinned heuristic defaults.
- `class BundleFeatureRow` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 190) — One declared prediction row.
  - `matches(self, observed_features: Mapping[str, Any]) -> bool` (line 202; public)
  - `as_record(self) -> dict[str, Any]` (line 212; public)
- `class BundleFeatureRowReport` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 217)
  - `usable(self) -> bool` (line 222; public)
- `bundle_feature_row_report(predictions: Mapping[str, Any] | None) -> BundleFeatureRowReport` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 254) — Parse every declared feature row plus the typed reasons for the rest.
- `parse_bundle_feature_rows(predictions: Mapping[str, Any]) -> list[BundleFeatureRow]` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 311) — The single parser used by generation, discrimination, and classification.
- `rows_are_separable(left: Sequence[BundleFeatureRow], right: Sequence[BundleFeatureRow]) -> bool` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 344) — True iff some observation can match exactly one of the two row sets.
- `class ProbeDecision` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 365)
  - `as_dict(self) -> dict[str, Any]` (line 379; public)
- `decide_probe(*, repair_class_ids: Sequence[str | None], common_repair_covers: bool, expected_information_gain: float, probability_information_changes_repair: float, probe_burden_minutes: float, avoided_overteaching_minutes: float, pending_machine_checks: Sequence[str]=(), session_budget_minutes: float | None=None, learner_preference: str='allow', recent_diagnostic_burden: int=0, repository: Repository | None=None, parameters: CausalProbeParameters | None=None) -> ProbeDecision` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 386) — Apply the EVSI-flavoured, action-relative probe rule.
- `repair_class_need_for_factor(repository: Repository, factor_id: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 441)
- `rung_divergence_gate(repository: Repository, hypotheses: Sequence[Mapping[str, Any]]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 485) — Golden-path cause → repair-rung gate, tri-state.
- `class CausalHypothesisSetPlan` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 575) — An unlocked set plus the provenance of its prior.
  - `as_hypothesis_set(self, set_id: str | None=None) -> HypothesisSet` (line 589; public)
- `build_causal_hypothesis_set(repository: Repository, factor_id: str, *, support_scores: Mapping[str, float | None] | None=None) -> CausalHypothesisSetPlan` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 615) — Build the hypothesis-set plan from causal hypothesis ids, always with H_OTHER.
- `lock_causal_hypothesis_set(repository: Repository, factor_id: str, *, probe_phase_id: str | None, algorithm_version: str, support_scores: Mapping[str, float | None] | None=None, clock: Clock | None=None) -> HypothesisSet` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 721)
- `class BlindGenerationInput` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 770) — The ONLY thing a blind prediction generator ever sees.
  - `as_payload(self) -> dict[str, Any]` (line 791; public)
- `generate_blind_prediction_bundle(repository: Repository, *, hypothesis_id: str, item: PracticeItem | Mapping[str, Any], rubric: Any, trace_contract: Any, generator: Callable[[dict[str, Any]], Mapping[str, Any]], model_revision: str, outcome_schema_version: str, generation_agent_run_id: str | None=None, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 835) — Generate and persist a bundle from a typed, allowlisted blind input.
- `blind_bundle_discrimination(repository: Repository, *, hypothesis_ids: Sequence[str], practice_item_id: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 947) — Assess discrimination using only stamped blind bundles.
- `classify_against_blind_bundles(repository: Repository, *, hypothesis_set_id: str, practice_item_id: str, blind_bundle_ids: Sequence[str], observed_features: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 1051) — Classify an administered probe against the bundles PINNED to the probe.
- `audit_manipulation_contract(repository: Repository, *, source_item: PracticeItem | Mapping[str, Any], candidate_item: PracticeItem | Mapping[str, Any], source_kind: str, adversarial_review: Mapping[str, Any] | None, generation_agent_run_id: str | None=None, reviewer_agent_run_id: str | None=None, require_adversarial: bool=True, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 1308) — Run the shared probe/rung structural diff plus independent review.
- `validate_independent_measurement_contract(measurement_contract: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 1400) — Reject parent-weight inheritance and require recompilation or abstention.
- `create_probe_candidate(repository: Repository, *, factor_id: str, practice_item_id: str, hypothesis_set_id: str, manipulation_audit_id: str, measurement_contract: Mapping[str, Any], clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 1423) — Mint a candidate only after blind discrimination and the diff audit.
- `candidate_has_current_blind_input_contract(candidate: Mapping[str, Any]) -> bool` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 1483) — Whether a candidate was minted from the observation-free v2 input.
- `order_probe_candidates(candidates: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 1513) — THE deterministic candidate order, shared by every consumer.
- `transition_probe_candidate(repository: Repository, candidate_id: str, *, to_status: str, reviewer: str | None=None, reason: str | None=None, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 1538) — Enforce candidate → registered → reviewed → active.
- `classify_causal_activity(repository: Repository, *, attempt_id: str, contamination_class: str, near_clone: bool=False, near_clone_basis: str | None=None, source: str='causal_probe_coherence', detail: Mapping[str, Any] | None=None, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 1612) — Persist the contamination classification for one attempt.
- `class ColdVerificationPrecondition(ValueError)` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 1665) — A cold-verification precondition failed, with the typed disposition it maps to.
  - `__init__(self, reason: str, message: str, *, detail: Mapping[str, Any] | None=None)` (line 1672; internal)
- `record_causal_cold_outcome(repository: Repository, *, outcome: str, followup_task_id: str | None=None, remediation_episode_id: str | None=None, case_kind: str | None=None, case_ref: str | None=None, source_attempt_id: str | None=None, cold_attempt_id: str | None=None, repair_class_id: str | None=None, hypothesis_ids: Sequence[str]=(), cold_verification_id: str | None=None, servable_opportunity: bool, detail: Mapping[str, Any] | None=None, scheduled_not_before: str | None=None, scheduled_expires_at: str | None=None, clock: Clock | None=None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 1678) — Write one typed terminal disposition.
- `record_delayed_cold_verification(vault: LoadedVault, repository: Repository, *, source_attempt_id: str, cold_attempt_id: str, repair_class_id: str, hypothesis_ids: Sequence[str], avoided_affordances: Sequence[str], diagnosis_support_update: Mapping[str, Any] | None=None, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 1740) — Record three separate cold-outcome channels.

### Module constants

- `PROBE_REVIEW_TRANSITIONS` ([src/learnloop/diagnosis/causal_probe_coherence.py](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 47)
- `BLIND_INPUT_CONTRACT_VERSION` ([src/learnloop/diagnosis/causal_probe_coherence.py](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 60)
- `FEATURE_ROW_SKIP_REASONS` ([src/learnloop/diagnosis/causal_probe_coherence.py](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 65)
- `CLASSIFICATION_OUTCOMES` ([src/learnloop/diagnosis/causal_probe_coherence.py](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 75)
- `RUNG_GATE_STATES` ([src/learnloop/diagnosis/causal_probe_coherence.py](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 84)
- `CAUSAL_PROBE_POLICY_DEFAULTS` ([src/learnloop/diagnosis/causal_probe_coherence.py](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 94)
- `_CAUSAL_PROBE_POLICY_BOUNDS` ([src/learnloop/diagnosis/causal_probe_coherence.py](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 108)
- `_RUBRIC_CRITERION_FIELDS` ([src/learnloop/diagnosis/causal_probe_coherence.py](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 758)
- `CANDIDATE_STATUS_RANK` ([src/learnloop/diagnosis/causal_probe_coherence.py](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 1496)
- `CAUSAL_COLD_OUTCOME_STORE_VERSION` ([src/learnloop/diagnosis/causal_probe_coherence.py](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 1662)

## Internal implementation anchors

- `_jsonable(value: Any) -> Any` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 170)
- `_canonical(value: Any) -> str` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 180)
- `_feature_row_from_mapping(source: str, raw: Any) -> tuple[BundleFeatureRow | None, dict[str, Any] | None]` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 226) — Build one row, or a typed skip record.
- `_rows_conflict(left: BundleFeatureRow, right: BundleFeatureRow) -> bool` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 322) — True iff the rows disagree on a key they BOTH declare.
- `_discriminating_row(row: BundleFeatureRow, others: Sequence[BundleFeatureRow]) -> bool` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 338)
- `_hypothesis_prior_weight(hypothesis: Mapping[str, Any]) -> float` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 598) — The grader's normalized verbalized prior for one hypothesis, or 0.0.
- `_rubric_criteria(rubric: Any) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 808)
- `_optional_mapping(value: Any) -> dict | None` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 830)
- `_cohort_of(bundle: Mapping[str, Any]) -> tuple[str, str]` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 924)
- `_cohort_record(cohort: tuple[str, str]) -> dict[str, str]` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 931)
- `_single_cohort(bundles: Iterable[Mapping[str, Any]]) -> tuple[tuple[str, str] | None, list[dict[str, str]]]` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 938)
- `_item_diff(source: Mapping[str, Any], candidate: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 1236)
- `_candidate_separable_pairs(candidate: Mapping[str, Any]) -> int` ([source](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py), line 1505)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]] — imports `transition_probe_candidate`; statically calls `transition_probe_candidate`
- [[Reference/Modules/learnloop/cli/data_capture|learnloop.cli.data_capture]] — imports `resolve_causal_probe_parameters`; statically calls `resolve_causal_probe_parameters`
- [[Reference/Modules/learnloop/content/authoring/rung_variants|learnloop.content.authoring.rung_variants]] — imports `audit_manipulation_contract`; statically calls `audit_manipulation_contract`
- [[Reference/Modules/learnloop/diagnosis/causal_cold_verification|learnloop.diagnosis.causal_cold_verification]] — imports `ColdVerificationPrecondition`, `candidate_has_current_blind_input_contract`, `record_causal_cold_outcome`, `record_delayed_cold_verification`; statically calls `candidate_has_current_blind_input_contract`, `record_causal_cold_outcome`, `record_delayed_cold_verification`
- [[Reference/Modules/learnloop/diagnosis/causal_diagnostic_selector|learnloop.diagnosis.causal_diagnostic_selector]] — imports `BLIND_INPUT_CONTRACT_VERSION`, `bundle_feature_row_report`; statically calls `bundle_feature_row_report`
- [[Reference/Modules/learnloop/diagnosis/causal_discrimination|learnloop.diagnosis.causal_discrimination]] — imports `bundle_feature_row_report`, `candidate_has_current_blind_input_contract`, `classify_against_blind_bundles`; statically calls `bundle_feature_row_report`, `candidate_has_current_blind_input_contract`, `classify_against_blind_bundles`
- [[Reference/Modules/learnloop/diagnosis/causal_health|learnloop.diagnosis.causal_health]] — imports `BLIND_INPUT_CONTRACT_VERSION`, `bundle_feature_row_report`; statically calls `bundle_feature_row_report`
- [[Reference/Modules/learnloop/diagnosis/causal_orchestrator|learnloop.diagnosis.causal_orchestrator]] — imports `ProbeDecision`, `candidate_has_current_blind_input_contract`, `decide_probe`, `order_probe_candidates`, `repair_class_need_for_factor`, `resolve_causal_probe_parameters`; statically calls `candidate_has_current_blind_input_contract`, `decide_probe`, `order_probe_candidates`, `repair_class_need_for_factor`, `resolve_causal_probe_parameters`
- [[Reference/Modules/learnloop/diagnosis/causal_probe_commissioning|learnloop.diagnosis.causal_probe_commissioning]] — imports `audit_manipulation_contract`, `blind_bundle_discrimination`, `build_causal_hypothesis_set`, `candidate_has_current_blind_input_contract`, `create_probe_candidate`, `generate_blind_prediction_bundle`, `lock_causal_hypothesis_set`, `repair_class_need_for_factor`, `transition_probe_candidate`; statically calls `audit_manipulation_contract`, `blind_bundle_discrimination`, `build_causal_hypothesis_set`, `candidate_has_current_blind_input_contract`, `create_probe_candidate`, `generate_blind_prediction_bundle`, `lock_causal_hypothesis_set`, `repair_class_need_for_factor`, `transition_probe_candidate`
- [[Reference/Modules/learnloop/diagnosis/forecast_receipts|learnloop.diagnosis.forecast_receipts]] — imports `resolve_causal_probe_parameters`; statically calls `resolve_causal_probe_parameters`
- [[Reference/Modules/learnloop/diagnosis/machine_checks|learnloop.diagnosis.machine_checks]] — imports `candidate_has_current_blind_input_contract`; statically calls `candidate_has_current_blind_input_contract`
- [[Reference/Modules/learnloop/diagnosis/probe_episodes|learnloop.diagnosis.probe_episodes]] — imports `lock_causal_hypothesis_set`; statically calls `lock_causal_hypothesis_set`
- [[Reference/Modules/learnloop/diagnosis/probe_offer|learnloop.diagnosis.probe_offer]] — imports `candidate_has_current_blind_input_contract`, `order_probe_candidates`; statically calls `candidate_has_current_blind_input_contract`, `order_probe_candidates`
- [[Reference/Modules/learnloop/diagnosis/remediation|learnloop.diagnosis.remediation]] — imports `record_causal_cold_outcome`; statically calls `record_causal_cold_outcome`
- [[Reference/Modules/learnloop/diagnosis/scoreboard|learnloop.diagnosis.scoreboard]] — imports `resolve_causal_probe_parameters`; statically calls `resolve_causal_probe_parameters`
- [[Reference/Modules/learnloop/followup_run/admission|learnloop.followup_run.admission]] — imports `build_causal_hypothesis_set`, `transition_probe_candidate`; statically calls `build_causal_hypothesis_set`, `transition_probe_candidate`
- [[Reference/Modules/learnloop/followup_run/router|learnloop.followup_run.router]] — imports `repair_class_need_for_factor`; statically calls `repair_class_need_for_factor`
- [[Reference/Modules/learnloop_sidecar/handlers/measurement|learnloop_sidecar.handlers.measurement]] — imports `candidate_has_current_blind_input_contract`, `transition_probe_candidate`; statically calls `candidate_has_current_blind_input_contract`, `transition_probe_candidate`

### Repository tooling consumers

- [scripts/probe_router_report.py](../../../../../../scripts/probe_router_report.py)

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `parse_utc`; calls `parse_utc`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/diagnosis/causal_activity_policy|learnloop.diagnosis.causal_activity_policy]] — imports `NEAR_CLONE_BASES`, `assess_near_clone`, `policy_for_class`; calls `assess_near_clone`, `policy_for_class`
- [[Reference/Modules/learnloop/diagnosis/causal_attribution|learnloop.diagnosis.causal_attribution]] — imports `CAUSAL_DECISION_POLICY_VERSION`, `OPEN_SET_CAUSE_ID`, `SUPPORT_BASIS_AUTHORITY`
- [[Reference/Modules/learnloop/diagnosis/causal_factor_deferral|learnloop.diagnosis.causal_factor_deferral]] — imports `apply_cold_verification_to_factors`; calls `apply_cold_verification_to_factors`
- [[Reference/Modules/learnloop/diagnosis/content_ids|learnloop.diagnosis.content_ids]] — imports `content_id`; calls `content_id`
- [[Reference/Modules/learnloop/diagnosis/probe_facts|learnloop.diagnosis.probe_facts]] — imports `probe_facts`, `probe_verdict`; calls `probe_facts`, `probe_verdict`
- [[Reference/Modules/learnloop/diagnosis/probe_hypotheses|learnloop.diagnosis.probe_hypotheses]] — imports `H_OTHER`
- [[Reference/Modules/learnloop/diagnosis/probes|learnloop.diagnosis.probes]] — imports `Hypothesis`, `HypothesisSet`; calls `Hypothesis`, `HypothesisSet`
- [[Reference/Modules/learnloop/params/fitted_params|learnloop.params.fitted_params]] — imports `CAUSAL_PROBE_POLICY_SCOPE`, `resolve_bounded_knobs`; calls `resolve_bounded_knobs`
- [[Reference/Modules/learnloop/substrate/canonical_projection|learnloop.substrate.canonical_projection]] — imports `surface_group_id`, `unassessed_evidence_row`; calls `surface_group_id`, `unassessed_evidence_row`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `LoadedVault`, `PracticeItem`

### Platform and third-party dependencies

- Standard library: `__future__`, `dataclasses`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]], [[Reference/Modules/learnloop/cli/data_capture|learnloop.cli.data_capture]], [[Reference/Modules/learnloop/content/authoring/rung_variants|learnloop.content.authoring.rung_variants]], [[Reference/Modules/learnloop/diagnosis/causal_cold_verification|learnloop.diagnosis.causal_cold_verification]], [[Reference/Modules/learnloop/diagnosis/causal_diagnostic_selector|learnloop.diagnosis.causal_diagnostic_selector]] and 13 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/causal_orchestrator_helpers.py](../../../../../../tests/causal_orchestrator_helpers.py) — direct import
- [tests/causal_p2_acceptance_helpers.py](../../../../../../tests/causal_p2_acceptance_helpers.py) — direct import
- [tests/diagnosis_identity_helpers.py](../../../../../../tests/diagnosis_identity_helpers.py) — direct import
- [tests/test_causal_attribution_p2.py](../../../../../../tests/test_causal_attribution_p2.py) — direct import
  - `test_all_bundles_matched_is_not_open_set_evidence`
  - `test_blind_bundles_diff_audit_and_review_ladder`
  - `test_bundles_from_different_cohorts_never_compare`
  - `test_classification_is_pinned_and_survives_a_newer_bundle`
  - `test_cold_success_updates_repair_effect_not_diagnosis`
  - `test_empty_feature_row_is_rejected_at_generation_and_skipped_at_read`
  - `test_evsi_rule_is_action_relative_and_budgeted`
  - `test_repair_class_divergence_locks_existing_hypothesis_set_with_other`
  - `test_rung_divergence_gate_defers_instead_of_buying_learner_effort`
  - `test_subset_rows_without_a_conflicting_shared_key_are_inseparable`
- [tests/test_causal_factor_deferral.py](../../../../../../tests/test_causal_factor_deferral.py) — direct import
  - `test_a_primed_attempt_can_never_resolve_a_factor`
  - `test_an_auto_primed_attempt_can_never_resolve_a_factor`
- [tests/test_causal_orchestrator.py](../../../../../../tests/test_causal_orchestrator.py) — direct import
  - `test_accepting_the_offer_enters_a_factor_aware_episode_with_pinned_bundles`
- [tests/test_causal_p2_acceptance.py](../../../../../../tests/test_causal_p2_acceptance.py) — direct import
  - `test_diagnosis_support_moves_only_on_independent_discriminating_evidence`
  - `test_one_authored_cause_is_unioned_with_the_synthesized_arms`
- [tests/test_causal_probe_commissioning.py](../../../../../../tests/test_causal_probe_commissioning.py) — direct import
  - `test_commissioning_lights_the_lane_end_to_end`
  - `test_commissioning_makes_the_orchestrator_see_an_instrument`
  - `test_obsolete_observation_exposed_candidate_cannot_advance`
- [tests/test_causal_repair_mapping_p2.py](../../../../../../tests/test_causal_repair_mapping_p2.py) — direct import
  - `test_cold_verification_records_its_near_clone_basis`
  - `test_open_set_cause_id_and_probe_label_are_distinct_namespaces`
- [tests/test_causal_repair_sidecar_rpcs.py](../../../../../../tests/test_causal_repair_sidecar_rpcs.py) — direct import
  - `test_serving_the_pinned_probe_reuses_its_presentation`
- [tests/test_dialogue_causal_join.py](../../../../../../tests/test_dialogue_causal_join.py) — direct import
  - `test_hypothesis_set_prior_seeds_from_verbalized_weights`
  - `test_hypothesis_set_prior_stays_uniform_without_weights`
- [tests/test_evsi_fail_closed.py](../../../../../../tests/test_evsi_fail_closed.py) — direct import
  - `test_order_probe_candidates_is_status_first_then_discrimination_then_age`
- [tests/test_km2_write_path.py](../../../../../../tests/test_km2_write_path.py) — direct import
  - `test_open_set_arm_survives_apply_attempt_into_the_probe_path`
- [tests/test_pfc_unassessed_readers.py](../../../../../../tests/test_pfc_unassessed_readers.py) — direct import
  - `test_the_cold_verification_guard_refuses_an_unassessed_attempt_directly`
- [tests/test_probe_facts.py](../../../../../../tests/test_probe_facts.py) — direct import
  - `test_the_verdict_reads_the_facts_in_the_ladders_order`
- [tests/test_probe_proposal_reads.py](../../../../../../tests/test_probe_proposal_reads.py) — direct import
  - `test_gathering_writes_nothing_and_the_verdict_on_its_facts_is_the_statuss`
- [tests/test_probe_router_decision_integrity.py](../../../../../../tests/test_probe_router_decision_integrity.py) — direct import
  - `test_r3_a_selection_whose_candidate_was_rejected_is_refused_and_never_substituted`
- [tests/test_probe_router_fixes_mvp077.py](../../../../../../tests/test_probe_router_fixes_mvp077.py) — direct import
  - `test_r31_the_episode_administers_the_support_weighted_lock_its_offer_was_valued_on`
- [tests/test_refusal_records.py](../../../../../../tests/test_refusal_records.py) — direct import
  - `test_a_value_check_that_fails_is_named_on_the_gates_record`
- [tests/test_serve_eligibility_review.py](../../../../../../tests/test_serve_eligibility_review.py) — direct import
  - `test_f5_a_withdrawal_racing_a_consume_leaves_the_consume_time_disposition_free`

## Modification guidance

- Change causal probe coherence policy here when diagnosis owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/diagnosis/causal_probe_coherence.py](../../../../../../src/learnloop/diagnosis/causal_probe_coherence.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
