---
title: "learnloop.adaptive_difficulty.priors"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/adaptive_difficulty/priors.py"
source_paths:
  - "src/learnloop/adaptive_difficulty/priors.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.adaptive_difficulty"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.adaptive_difficulty.priors module"
  - "src/learnloop/adaptive_difficulty/priors.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-adaptive-difficulty"
---

# `learnloop.adaptive_difficulty.priors`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/adaptive_difficulty/_package|learnloop.adaptive_difficulty]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.adaptive_difficulty.priors` exists within [[Reference/Modules/learnloop/adaptive_difficulty/_package|learnloop.adaptive_difficulty]] to own the behavior summarized by its module contract: AD's a-priori, versioned constants (A5).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py) |
| Source lines | 394 |
| Owning package | [[Reference/Modules/learnloop/adaptive_difficulty/_package|learnloop.adaptive_difficulty]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class HyperPoint` ([source](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 63)
  - `uniform(self) -> bool` (line 69; public)
  - `key(self) -> str` (line 72; public)
  - `as_dict(self) -> dict[str, float]` (line 75; public)
- `hyper_grid(version: str=HYPER_VERSION) -> tuple[HyperPoint, ...]` ([source](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 79) — The grid in its fixed order (split, then coupling, then implication).
- `uniform_points(grid: Iterable[HyperPoint]) -> tuple[HyperPoint, ...]` ([source](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 92)
- `offset_variance(split: float) -> float` ([source](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 99) — The facet and cell offsets' prior variance: the cold-start variance's remainder, halved.
- `alpha_priors() -> tuple[tuple[str, float, float], ...]` ([source](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 152) — The signal weights' priors: v1's, less the label's weight (the label is no signal).
- `base_signals() -> tuple[str, ...]` ([source](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 158) — The signals a view reads (``z_v1`` joins only in the outside arm).
- `priors_version() -> str` ([source](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 164)
- `lesson_coordinate(subkind: str, m: int) -> str` ([source](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 232)
- `feature_coding(features: Mapping[str, Any] | None) -> dict[str, float]` ([source](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 280) — ``φ(x)``: the β coordinates with coefficient 1 for this tuple (relative to ``x_ref``).
- `features_complete(features: Mapping[str, Any] | None) -> bool` ([source](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 318)
- `prior_demand(features: Mapping[str, Any] | None) -> float` ([source](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 324) — ``β̄·φ(x)`` at the prior means (display and sims only; never certification, A11).
- `versions() -> dict[str, str]` ([source](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 331)

### Module constants

- `PRIORS_VERSION` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 26)
- `LABEL_FREE_PRIORS_VERSION` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 29)
- `HYPER_VERSION` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 30)
- `HYPER_FINE_VERSION` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 31)
- `FEATURE_SCHEMA` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 32)
- `CAPABILITIES` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 34)
- `A` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 38)
- `LAPSE` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 39)
- `KAPPA` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 40)
- `TAU0` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 41)
- `SIGMA_LATENCY` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 42)
- `WARMTH_HOURS` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 43)
- `DRIFT_PER_DAY` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 44)
- `MAX_LOADINGS` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 45)
- `MAX_COUPLED` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 46)
- `DOSE_SCALES` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 47)
- `COLD_START_VARIANCE` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 48)
- `LO_VIEW_SPLIT` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 49)
- `SUCCESS` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 52)
- `PARTIAL` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 53)
- `SPLITS` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 57)
- `COUPLINGS` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 58)
- `IMPLICATIONS` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 59)
- `LO_VIEW_POINT` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 96)
- `PSI_PRIORS` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 107)
- `BETA_PRIORS` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 116)
- `BETA_NAMES` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 136)
- `ALPHA_PRIORS` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 139)
- `ALPHA_V1_PRIOR` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 144)
- `BASE_SIGNALS` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 145)
- `LABEL_SIGNAL` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 149)
- `GAMMA_PRIOR` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 167)
- `ZETA_PRIOR` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 168)
- `READING_KINDS` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 170)
- `READING_PRIORS` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 172)
- `VERDICT_PRIORS` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 177)
- `VERDICT_CLASSES` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 181)
- `LESSON_PRIORS_VERSION` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 191)
- `LESSON_KIND` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 192)
- `LESSON_SUBKINDS` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 194)
- `LESSON_CHECK_MASS_PRIOR` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 199)
- `LESSON_PRIORS` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 228)
- `LESSON_NAMES` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 229)
- `RATING_PRIORS` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 236)
- `TIMING_PRIORS` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 241)
- `RATINGS` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 245)
- `REFERENCE_TUPLE` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 249)
- `TRANSFER_ORDER` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 257)
- `SPAN_ORDER` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 258)
- `SCAFFOLDING_VALUES` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 259)
- `RESPONSE_VALUES` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 260)
- `MODELLED_DIMENSIONS` ([src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 261)

### Explicit exports

`__all__` declares:

- `A`
- `ALPHA_PRIORS`
- `ALPHA_V1_PRIOR`
- `BASE_SIGNALS`
- `BETA_NAMES`
- `BETA_PRIORS`
- `CAPABILITIES`
- `COLD_START_VARIANCE`
- `DOSE_SCALES`
- `DRIFT_PER_DAY`
- `FEATURE_SCHEMA`
- `GAMMA_PRIOR`
- `HYPER_FINE_VERSION`
- `HYPER_VERSION`
- `HyperPoint`
- `KAPPA`
- `LABEL_FREE_PRIORS_VERSION`
- `LABEL_SIGNAL`
- `LAPSE`
- `LESSON_CHECK_MASS_PRIOR`
- `LESSON_KIND`
- `LESSON_NAMES`
- `LESSON_PRIORS`
- `LESSON_PRIORS_VERSION`
- `LESSON_SUBKINDS`
- `LO_VIEW_POINT`
- `LO_VIEW_SPLIT`
- `MAX_COUPLED`
- `MAX_LOADINGS`
- `MODELLED_DIMENSIONS`
- `PARTIAL`
- `PRIORS_VERSION`
- `PSI_PRIORS`
- `RATINGS`
- `RATING_PRIORS`
- `READING_KINDS`
- `READING_PRIORS`
- `REFERENCE_TUPLE`
- `SIGMA_LATENCY`
- `SUCCESS`
- `TAU0`
- `TIMING_PRIORS`
- `VERDICT_CLASSES`
- `VERDICT_PRIORS`
- `WARMTH_HOURS`
- `ZETA_PRIOR`
- `alpha_priors`
- `base_signals`
- `feature_coding`
- `features_complete`
- `hyper_grid`
- `lesson_coordinate`
- `offset_variance`
- `prior_demand`
- `priors_version`
- `uniform_points`
- `versions`

## Internal implementation anchors

- `_lesson_priors() -> tuple[tuple[str, float, float], ...]` ([source](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 202) — ``ad_lesson_priors_v1``: each subkind's two coefficients, independent, with the same prior for both subkinds (the data separate them; no hand-set ratio).
- `_complexity(value: Any) -> int | None` ([source](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 264)
- `_tools(value: Any) -> set[str]` ([source](../../../../../../src/learnloop/adaptive_difficulty/priors.py), line 272)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/adaptive_difficulty/arms|learnloop.adaptive_difficulty.arms]] — imports `module`; statically calls `feature_coding`
- [[Reference/Modules/learnloop/adaptive_difficulty/dose_report|learnloop.adaptive_difficulty.dose_report]] — imports `module`; statically calls `lesson_coordinate`
- [[Reference/Modules/learnloop/adaptive_difficulty/grade_forecast|learnloop.adaptive_difficulty.grade_forecast]] — imports `module`
- [[Reference/Modules/learnloop/adaptive_difficulty/lessons|learnloop.adaptive_difficulty.lessons]] — imports `module`
- [[Reference/Modules/learnloop/adaptive_difficulty/material_view|learnloop.adaptive_difficulty.material_view]] — imports `LESSON_KIND`
- [[Reference/Modules/learnloop/adaptive_difficulty/model|learnloop.adaptive_difficulty.model]] — imports `module`; statically calls `alpha_priors`
- [[Reference/Modules/learnloop/adaptive_difficulty/outcomes|learnloop.adaptive_difficulty.outcomes]] — imports `module`
- [[Reference/Modules/learnloop/adaptive_difficulty/predict|learnloop.adaptive_difficulty.predict]] — imports `module`
- [[Reference/Modules/learnloop/adaptive_difficulty/readiness|learnloop.adaptive_difficulty.readiness]] — imports `module`; statically calls `lesson_coordinate`
- [[Reference/Modules/learnloop/adaptive_difficulty/relatedness|learnloop.adaptive_difficulty.relatedness]] — imports `module`
- [[Reference/Modules/learnloop/adaptive_difficulty/repeat_receipts|learnloop.adaptive_difficulty.repeat_receipts]] — imports `module`; statically calls `priors_version`, `versions`
- [[Reference/Modules/learnloop/adaptive_difficulty/replay|learnloop.adaptive_difficulty.replay]] — imports `module`; statically calls `base_signals`, `hyper_grid`, `priors_version`, `uniform_points`, `versions`
- [[Reference/Modules/learnloop/adaptive_difficulty/report|learnloop.adaptive_difficulty.report]] — imports `module`; statically calls `alpha_priors`
- [[Reference/Modules/learnloop/adaptive_difficulty/serving|learnloop.adaptive_difficulty.serving]] — imports `module`
- [[Reference/Modules/learnloop/adaptive_difficulty/snapshot_parts|learnloop.adaptive_difficulty.snapshot_parts]] — imports `module`
- [[Reference/Modules/learnloop/adaptive_difficulty/state|learnloop.adaptive_difficulty.state]] — imports `module`; statically calls `feature_coding`, `lesson_coordinate`
- [[Reference/Modules/learnloop/daily_plan/objective_inputs|learnloop.daily_plan.objective_inputs]] — imports `COLD_START_VARIANCE`, `DOSE_SCALES`, `GAMMA_PRIOR`, `READING_PRIORS`, `module`
- [[Reference/Modules/learnloop/sim/ad_gates|learnloop.sim.ad_gates]] — imports `module`; statically calls `hyper_grid`
- [[Reference/Modules/learnloop/sim/ad_memory_synthetic|learnloop.sim.ad_memory_synthetic]] — imports `module`; statically calls `hyper_grid`, `uniform_points`
- [[Reference/Modules/learnloop/sim/ad_synthetic|learnloop.sim.ad_synthetic]] — imports `module`; statically calls `alpha_priors`, `feature_coding`, `hyper_grid`, `offset_variance`, `uniform_points`

## Dependencies

### LearnLoop dependencies

No internal Python dependency was found by static analysis.

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `math`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/adaptive_difficulty/arms|learnloop.adaptive_difficulty.arms]], [[Reference/Modules/learnloop/adaptive_difficulty/dose_report|learnloop.adaptive_difficulty.dose_report]], [[Reference/Modules/learnloop/adaptive_difficulty/grade_forecast|learnloop.adaptive_difficulty.grade_forecast]], [[Reference/Modules/learnloop/adaptive_difficulty/lessons|learnloop.adaptive_difficulty.lessons]], [[Reference/Modules/learnloop/adaptive_difficulty/material_view|learnloop.adaptive_difficulty.material_view]] and 15 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/ad_interface_helpers.py](../../../../../../tests/ad_interface_helpers.py) — direct import
- [tests/rospeed_ad_link_helpers.py](../../../../../../tests/rospeed_ad_link_helpers.py) — direct import
- [tests/test_ad23_sim.py](../../../../../../tests/test_ad23_sim.py) — direct import
  - `test_hyperparameters_learned_on_synthetic_vaults`
- [tests/test_ad23_sim_smoke.py](../../../../../../tests/test_ad23_sim_smoke.py) — direct import
- [tests/test_ad2_model.py](../../../../../../tests/test_ad2_model.py) — direct import
  - `test_joint_attempt_factor_integrates_residual_once`
  - `test_overclaimed_features_do_not_lower_demand_estimate`
  - `test_rating_subarm_off_is_identical_to_base`
  - `test_trivial_success_barely_moves_ability`
- [tests/test_ad3_6_registered_truth.py](../../../../../../tests/test_ad3_6_registered_truth.py) — direct import
- [tests/test_ad3_dose_arm.py](../../../../../../tests/test_ad3_dose_arm.py) — direct import
  - `test_cant_tell_exactly_when_the_interval_is_wide_or_minutes_unknown`
  - `test_no_line_is_labelled_tested_by_randomized_offers`
  - `test_recommendations_never_act`
- [tests/test_ad3_reading.py](../../../../../../tests/test_ad3_reading.py) — direct import
  - `test_each_kind_raises_the_next_draw_by_its_next_increment`
  - `test_reading_reaches_loading_items_and_coupled_topics`
  - `test_reading_self_check_switch_restores_d20_and_is_moot_without_reading`
  - `test_self_check_verdict_shifts_prediction_never_evidence`
- [tests/test_ad3_subject_view.py](../../../../../../tests/test_ad3_subject_view.py) — direct import
  - `test_a_proposal_recorded_after_a_coordinate_exists_changes_no_earlier_state`
  - `test_coupling_is_prediction_only`
  - `test_hyperparameters_learned_and_replayable`
  - `test_subject_view_mixture_keeps_propensities_exact`
- [tests/test_ad_label_signal_retired.py](../../../../../../tests/test_ad_label_signal_retired.py) — direct import
  - `test_a_serve_input_row_frozen_before_the_retirement_keeps_its_label_and_replay_skips_it`
  - `test_a_serve_records_the_label_signal_as_retired_and_the_receipts_name_the_label_free_priors`
  - `test_the_replay_reads_no_label_and_its_banks_hold_no_weight_for_it`
- [tests/test_ad_memory_simulation.py](../../../../../../tests/test_ad_memory_simulation.py) — direct import
  - `test_no_configuration_or_global_prior_mutation`
  - `test_residual_seam_default_is_bit_identical`
  - `test_residual_seam_rejects_invalid_values_without_mutating_state`
  - `test_same_item_joint_variance_floor`
- [tests/test_epp_repeat_receipts.py](../../../../../../tests/test_epp_repeat_receipts.py) — direct import
  - `test_the_inputs_state_signals_with_availability_and_the_memory_context`
- [tests/test_modelling_findings_ad_model.py](../../../../../../tests/test_modelling_findings_ad_model.py) — direct import
  - `test_09_the_matching_is_symmetric_and_capped_and_keeps_the_strongest_pairs`
  - `test_09_the_prior_correlation_of_two_coupled_facets_does_not_depend_on_creation_order`
  - `test_c5_two_new_coupled_facets_on_one_item_carry_their_mutual_covariance`
- [tests/test_ro5_calibration.py](../../../../../../tests/test_ro5_calibration.py) — direct import
  - `test_the_rollouts_read_ads_fitted_learning_posterior_at_the_tag_and_priors_otherwise`
- [tests/test_rofu_ad_latent.py](../../../../../../tests/test_rofu_ad_latent.py) — direct import
- [tests/test_rofu_ad_link.py](../../../../../../tests/test_rofu_ad_link.py) — direct import
  - `test_the_link_is_ads_own_predictive_and_inverts_it`
- [tests/test_rofu_ad_stable.py](../../../../../../tests/test_rofu_ad_stable.py) — direct import
- [tests/test_te3a_lesson_opportunity.py](../../../../../../tests/test_te3a_lesson_opportunity.py) — direct import
  - `test_a_probe_closes_the_lesson_window_on_the_held_link_too`
  - `test_at_the_seeded_prior_the_lesson_q_bar_equals_ro4s_placeholder`
  - `test_codex_f2_with_fitted_practice_parameters_the_untouched_lesson_curve_moves_no_decision`
  - `test_codex_f3_rollouts_carry_the_lesson_window_as_ads_transition_does`
  - `test_replay_equivalence_live_fresh_and_rebuilt`
  - `test_the_objective_reads_the_curve_through_ads_entry_only_at_the_tag_with_the_switch_on`
  - `test_the_prior_is_centred_and_spread_on_ro4s_placeholder_with_ads_shape`
  - `test_the_reports_lesson_row_at_the_prior_and_after_lessons`
  - `test_the_view_gate_applies_each_subkinds_curve_and_off_is_the_predecessor_exactly`

## Modification guidance

- Make changes here when the responsibility remains priors within learnloop.adaptive_difficulty; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/adaptive_difficulty/priors.py](../../../../../../src/learnloop/adaptive_difficulty/priors.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
