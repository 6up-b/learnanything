---
title: "learnloop.substrate.rebuild_orchestrator"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/substrate/rebuild_orchestrator.py"
source_paths:
  - "src/learnloop/substrate/rebuild_orchestrator.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.substrate"
layer: "domain"
concepts:
  - "Learning System"
  - "State and Persistence"
workflows:
  - "Rebuild and Shadow Compare"
aliases:
  - "learnloop.substrate.rebuild_orchestrator module"
  - "src/learnloop/substrate/rebuild_orchestrator.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-substrate"
---

# `learnloop.substrate.rebuild_orchestrator`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/substrate/_package|learnloop.substrate]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.substrate.rebuild_orchestrator` exists within [[Reference/Modules/learnloop/substrate/_package|learnloop.substrate]] to own the behavior summarized by its module contract: The umbrella for rebuilding every declared derived-state family.

The authoritative system-level explanation remains in [[Learning System]], [[State and Persistence]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/substrate/rebuild_orchestrator.py](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py) |
| Source lines | 917 |
| Owning package | [[Reference/Modules/learnloop/substrate/_package|learnloop.substrate]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class DerivedStateReplayer` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 43) — One ordered replay unit and the derived tables it exclusively owns.
- `class ReplayerResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 52) — Observable accounting from one replay unit.
  - `as_dict(self) -> dict[str, Any]` (line 61; public)
- `class OrchestratedRebuildResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 72) — Whole-vault rebuild result plus the completeness evidence.
  - `as_dict(self) -> dict[str, Any]` (line 85; public)
- `class ReplayerRegistryError(ValueError)` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 101) — The declarative replayer registry is incomplete or ambiguous.
- `class ReplayCompletenessError(RuntimeError)` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 105) — At least one raw attempt was not observed by any registered replayer.
  - `__init__(self, attempt_ids: Sequence[str])` (line 108; internal)
- `derived_table_owners(replayers: Sequence[DerivedStateReplayer]=DERIVED_STATE_REPLAYERS) -> dict[str, tuple[str, ...]]` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 240) — Return all declared owners, retaining duplicates for validation.
- `validate_replayer_registry(replayers: Sequence[DerivedStateReplayer]=DERIVED_STATE_REPLAYERS) -> None` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 252) — Require exact, unique DERIVED ownership and valid dependency order.
- `rebuild_all_derived_state(vault: LoadedVault, repository: Repository, *, learning_object_ids: list[str] | None=None, clock: Clock | None=None, require_complete_attempt_coverage: bool=True) -> OrchestratedRebuildResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 755) — Run all registered replayers and append exactly one rebuild receipt.
- `rebuild_live_derived_state(vault: LoadedVault, repository: Repository, *, learning_object_ids: list[str] | None=None, clock: Clock | None=None) -> OrchestratedRebuildResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 874) — Rebuild a vault's live database, then truncate the WAL it grew.

### Module constants

- `COLD_MASTERY_BASELINE_AT` ([src/learnloop/substrate/rebuild_orchestrator.py](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 118)
- `DERIVED_STATE_REPLAYERS` ([src/learnloop/substrate/rebuild_orchestrator.py](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 124)
- `REPLAYER_REGISTRY` ([src/learnloop/substrate/rebuild_orchestrator.py](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 237)
- `_RUNNERS` ([src/learnloop/substrate/rebuild_orchestrator.py](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 702)
- `MAX_RECURRENCE_RECONCILIATION_PASSES` ([src/learnloop/substrate/rebuild_orchestrator.py](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 729)

### Explicit exports

`__all__` declares:

- `DERIVED_STATE_REPLAYERS`
- `REPLAYER_REGISTRY`
- `DerivedStateReplayer`
- `OrchestratedRebuildResult`
- `ReplayCompletenessError`
- `ReplayerRegistryError`
- `ReplayerResult`
- `derived_table_owners`
- `rebuild_all_derived_state`
- `rebuild_derived_state_umbrella`
- `rebuild_live_derived_state`
- `validate_replayer_registry`

## Internal implementation anchors

- `class _ReplayContext` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 296)
- `_rows_in(repository: Repository, table_names: Sequence[str]) -> int` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 304)
- `_clear_tables(repository: Repository, table_names: Sequence[str]) -> dict[str, int]` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 312) — Delete a replayer's whole declared projection family atomically.
- `_run_activity_substrate(spec: DerivedStateReplayer, context: _ReplayContext) -> ReplayerResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 320) — Backfill the authoritative activity ledger before learner replay.
- `_run_recurrence_groups(spec: DerivedStateReplayer, context: _ReplayContext) -> ReplayerResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 359) — Clear and recompute the recurrence-group projection (no model call).
- `_run_learning_state(spec: DerivedStateReplayer, context: _ReplayContext) -> ReplayerResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 381)
- `_seed_attempt_free(context: _ReplayContext, learning_object_id: str) -> None` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 450) — An attempt-free learning object's row at mvp-0.67: the seed recorded where it was first persisted, then every re-anchoring claim made after it at its own point, as live applied them (the same claim stream the attempts' replay opens).
- `_run_canonical_projection(spec: DerivedStateReplayer, context: _ReplayContext) -> ReplayerResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 474)
- `_run_identifiability(spec: DerivedStateReplayer, context: _ReplayContext) -> ReplayerResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 494)
- `_run_field_outcomes(spec, context)` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 524)
- `_run_family_memory(spec: DerivedStateReplayer, context: _ReplayContext) -> ReplayerResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 534)
- `_run_item_fingerprints(spec: DerivedStateReplayer, context: _ReplayContext) -> ReplayerResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 561)
- `_run_source_block_fts(spec: DerivedStateReplayer, context: _ReplayContext) -> ReplayerResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 572)
- `_run_router_outcomes(spec: DerivedStateReplayer, context: _ReplayContext) -> ReplayerResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 584)
- `_run_retrieval_intervention_outcomes(spec: DerivedStateReplayer, context: _ReplayContext) -> ReplayerResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 632)
- `_run_adaptive_difficulty(spec: DerivedStateReplayer, context: _ReplayContext) -> ReplayerResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 642)
- `_run_item_forecast_scores(spec: DerivedStateReplayer, context: _ReplayContext) -> ReplayerResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 652)
- `_run_retrieval_fusion_posteriors(spec: DerivedStateReplayer, context: _ReplayContext) -> ReplayerResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 662)
- `_run_lesson_weight(spec: DerivedStateReplayer, context: _ReplayContext) -> ReplayerResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 673)
- `_run_question_event_spans(spec: DerivedStateReplayer, context: _ReplayContext) -> ReplayerResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 681)
- `_run_learner_text_gap_spans(spec: DerivedStateReplayer, context: _ReplayContext) -> ReplayerResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 692)
- `_run_replayers(context: _ReplayContext) -> list[ReplayerResult]` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 732)
- `_reconcile_recurrence_groups(context: _ReplayContext) -> bool` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 736) — Refresh the recurrence projection on the inputs learner replay left.
- `_rebuild_all_derived_state(vault: LoadedVault, repository: Repository, *, learning_object_ids: list[str] | None, clock: Clock | None, require_complete_attempt_coverage: bool) -> OrchestratedRebuildResult` ([source](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py), line 792)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/cli/runtime|learnloop.cli.runtime]] — imports `rebuild_all_derived_state`, `rebuild_live_derived_state`
- [[Reference/Modules/learnloop/ops/calibration|learnloop.ops.calibration]] — imports `rebuild_all_derived_state`; statically calls `rebuild_all_derived_state`
- [[Reference/Modules/learnloop/ops/upgrades|learnloop.ops.upgrades]] — imports `rebuild_all_derived_state`; statically calls `rebuild_all_derived_state`
- [[Reference/Modules/learnloop/substrate/shadow_rebuild|learnloop.substrate.shadow_rebuild]] — imports `OrchestratedRebuildResult`, `rebuild_all_derived_state`; statically calls `rebuild_all_derived_state`

### Repository tooling consumers

- [scripts/benchmark_sqlite_concurrency.py](../../../../../../scripts/benchmark_sqlite_concurrency.py); calls `rebuild_all_derived_state`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/adaptive_difficulty/replay|learnloop.adaptive_difficulty.replay]] — imports `rebuild`; calls `rebuild`
- [[Reference/Modules/learnloop/adaptive_difficulty/scoring|learnloop.adaptive_difficulty.scoring]] — imports `rebuild`; calls `rebuild`
- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION`, `mastery_seed_on`, `successors_from`; calls `mastery_seed_on`, `successors_from`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/data_capture/reading_exposures|learnloop.data_capture.reading_exposures]] — imports `module`; calls `for_version`
- [[Reference/Modules/learnloop/db/checkpoint|learnloop.db.checkpoint]] — imports `checkpoint_wal`; calls `checkpoint_wal`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `REBUILD_STAMPED_TABLES`, `Repository`
- [[Reference/Modules/learnloop/db/scopes|learnloop.db.scopes]] — imports `atomic_repository_call`
- [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]] — imports `integrity_problems`, `validate_references`; calls `integrity_problems`, `validate_references`
- [[Reference/Modules/learnloop/db/stores/source_block_fts|learnloop.db.stores.source_block_fts]] — imports `rebuild_source_block_fts`; calls `rebuild_source_block_fts`
- [[Reference/Modules/learnloop/db/stores/write_provenance|learnloop.db.stores.write_provenance]] — imports `no_provenance_writes`; calls `no_provenance_writes`
- [[Reference/Modules/learnloop/db/table_roles|learnloop.db.table_roles]] — imports `TableRole`, `tables_for_role`; calls `tables_for_role`
- [[Reference/Modules/learnloop/field/outcomes|learnloop.field.outcomes]] — imports `fsrs_predicted_retrievability`, `load_effective_replay_rows`, `rebuild_outcome_view`; calls `fsrs_predicted_retrievability`, `load_effective_replay_rows`, `rebuild_outcome_view`
- [[Reference/Modules/learnloop/learner/facet_diagnostics|learnloop.learner.facet_diagnostics]] — imports `coverage_denominator_version`; calls `coverage_denominator_version`
- [[Reference/Modules/learnloop/learner/identifiability|learnloop.learner.identifiability]] — imports `graph_identifiability_report`; calls `graph_identifiability_report`
- [[Reference/Modules/learnloop/learner/lesson_weight|learnloop.learner.lesson_weight]] — imports `rebuild_lesson_weight_state`; calls `rebuild_lesson_weight_state`
- [[Reference/Modules/learnloop/learner/mastery|learnloop.learner.mastery]] — imports `initial_mastery_state_for_learning_object`, `live_seed_inputs`, `recorded_seed_state`, `seed_for_learning_object`; calls `initial_mastery_state_for_learning_object`, `live_seed_inputs`, `recorded_seed_state`, `seed_for_learning_object`
- [[Reference/Modules/learnloop/learner/mastery_seed|learnloop.learner.mastery_seed]] — imports `recorded_seed_for_replay`; calls `recorded_seed_for_replay`
- [[Reference/Modules/learnloop/local_embeddings/fusion|learnloop.local_embeddings.fusion]] — imports `refit_posteriors`; calls `refit_posteriors`
- [[Reference/Modules/learnloop/router/outcomes|learnloop.router.outcomes]] — imports `outcome_version_for`, `rebuild_router_outcomes`, `servable_items_by_learning_object`; calls `outcome_version_for`, `rebuild_router_outcomes`, `servable_items_by_learning_object`
- [[Reference/Modules/learnloop/substrate/canonical_projection|learnloop.substrate.canonical_projection]] — imports `CANONICAL_PROJECTION_VERSION`, `held_for_review_attempts`, `pfc_assessments`, `project_canonical_facet_state`; calls `held_for_review_attempts`, `pfc_assessments`, `project_canonical_facet_state`
- [[Reference/Modules/learnloop/substrate/compat/activity_backfill|learnloop.substrate.compat.activity_backfill]] — imports `answers_without_grade_record`, `backfill_activity_substrate`; calls `answers_without_grade_record`, `backfill_activity_substrate`
- [[Reference/Modules/learnloop/substrate/family_memory|learnloop.substrate.family_memory]] — imports `PROJECTION_LEGACY_FALLBACK`, `rebuild_family_memory`; calls `rebuild_family_memory`
- [[Reference/Modules/learnloop/substrate/intervention_outcomes|learnloop.substrate.intervention_outcomes]] — imports `rebuild_intervention_outcomes`; calls `rebuild_intervention_outcomes`
- [[Reference/Modules/learnloop/substrate/item_fingerprints|learnloop.substrate.item_fingerprints]] — imports `rebuild_item_fingerprints`; calls `rebuild_item_fingerprints`
- [[Reference/Modules/learnloop/substrate/passage_spans|learnloop.substrate.passage_spans]] — imports `rebuild_learner_text_gap_spans`, `rebuild_question_event_spans`; calls `rebuild_learner_text_gap_spans`, `rebuild_question_event_spans`
- [[Reference/Modules/learnloop/substrate/projection_switches|learnloop.substrate.projection_switches]] — imports `projection_switches`; calls `projection_switches`
- [[Reference/Modules/learnloop/substrate/recurrence_groups|learnloop.substrate.recurrence_groups]] — imports `active_group_map`, `refresh_recurrence_groups`; calls `active_group_map`, `refresh_recurrence_groups`
- [[Reference/Modules/learnloop/substrate/replay|learnloop.substrate.replay]] — imports `_ClaimStream`, `rebuild_derived_state`; calls `rebuild_derived_state`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `LoadedVault`

### Platform and third-party dependencies

- Standard library: `__future__`, `dataclasses`, `logging`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Rebuild and Shadow Compare]]

Static participation evidence comes from [[Reference/Modules/learnloop/cli/runtime|learnloop.cli.runtime]], [[Reference/Modules/learnloop/ops/calibration|learnloop.ops.calibration]], [[Reference/Modules/learnloop/ops/upgrades|learnloop.ops.upgrades]], [[Reference/Modules/learnloop/substrate/shadow_rebuild|learnloop.substrate.shadow_rebuild]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/lp_claim_fixes_review_helpers.py](../../../../../../tests/lp_claim_fixes_review_helpers.py) — direct import
- [tests/rebuild_equivalence_review_helpers.py](../../../../../../tests/rebuild_equivalence_review_helpers.py) — direct import
- [tests/regrade_contract_successor_helpers.py](../../../../../../tests/regrade_contract_successor_helpers.py) — direct import
- [tests/route_rules_in_grader_helpers.py](../../../../../../tests/route_rules_in_grader_helpers.py) — direct import
- [tests/test_ad23_fix_r5.py](../../../../../../tests/test_ad23_fix_r5.py) — direct import
  - `test_an_item_that_landed_before_expiry_gets_its_receipt_at_a_later_serve`
- [tests/test_ad23_fix_r6.py](../../../../../../tests/test_ad23_fix_r6.py) — direct import
  - `test_one_owner_at_equal_timestamps_and_the_first_attribution_is_final`
- [tests/test_ad23_successor.py](../../../../../../tests/test_ad23_successor.py) — direct import
  - `test_below_the_tag_a_rebuild_writes_no_ad_state`
- [tests/test_ad2_model.py](../../../../../../tests/test_ad2_model.py) — direct import
  - `test_zero_model_calls`
- [tests/test_ad_guard_offer_receipts.py](../../../../../../tests/test_ad_guard_offer_receipts.py) — direct import
  - `test_rebuild_derived_state_over_a_learner_pick_runs_with_zero_denials`
- [tests/test_ad_guard_reachable_reads.py](../../../../../../tests/test_ad_guard_reachable_reads.py) — direct import
- [tests/test_adaptive_difficulty_ad1.py](../../../../../../tests/test_adaptive_difficulty_ad1.py) — direct import
  - `test_replay_reads_receipts_zero_model_calls`
- [tests/test_answer_door_sessions.py](../../../../../../tests/test_answer_door_sessions.py) — direct import
  - `test_a_restored_drafts_checkpoint_wins_over_an_older_presentation_it_sends`
  - `test_another_sessions_presentation_binds_only_once_that_session_has_ended`
- [tests/test_approach_map_replay.py](../../../../../../tests/test_approach_map_replay.py) — direct import
  - `test_rebuild_and_replay_call_no_model_and_never_read_approach_maps`
- [tests/test_assumed_known.py](../../../../../../tests/test_assumed_known.py) — direct import
  - `test_placement_receipts_survive_rebuild_with_zero_model_calls`
- [tests/test_attempt_chain_records.py](../../../../../../tests/test_attempt_chain_records.py) — direct import
  - `test_replay_writes_no_grade_record`
- [tests/test_calibration_import_rebuild.py](../../../../../../tests/test_calibration_import_rebuild.py) — direct import
  - `test_import_leaves_history_equal_to_a_second_rebuild_and_reports_stored_rows`
  - `test_import_with_a_lesson_on_record_moves_mastery_and_reports_the_fit_unmoved`
  - `test_late_rebuild_failure_rolls_back_models_and_every_stored_row`
- [tests/test_capture_tag_activation.py](../../../../../../tests/test_capture_tag_activation.py) — direct import
  - `test_a_missing_mandatory_capture_is_reported_and_never_reconstructed`
  - `test_a_vault_at_the_tag_without_its_activation_is_refused_rather_than_backfilled`
  - `test_the_head_fixture_upgraded_to_the_tag_rebuilds_deterministically_and_writes_no_raw_rows`
- [tests/test_check_end_records.py](../../../../../../tests/test_check_end_records.py) — direct import
  - `test_rebuild_replay_shadow_migration_and_upgrade_end_no_check_and_write_no_record`
- [tests/test_daily_plan_composition.py](../../../../../../tests/test_daily_plan_composition.py) — direct import
  - `test_an_empty_stuck_answer_on_a_plan_item_is_done_and_labelled_daily_plan`
- [tests/test_daily_plan_replay.py](../../../../../../tests/test_daily_plan_replay.py) — direct import
  - `test_rebuild_ignores_the_plan_and_calls_no_model`
- [tests/test_data_capture_landing_review.py](../../../../../../tests/test_data_capture_landing_review.py) — direct import
  - `test_f1_a_rebuild_with_no_decisions_needs_no_read`
  - `test_f1_a_rebuild_with_no_sweep_cannot_bring_back_the_cold_label`
- [tests/test_data_capture_successor.py](../../../../../../tests/test_data_capture_successor.py) — direct import
  - `test_the_outcomes_cache_is_rebuilt_as_version_3_at_any_tag`
- [tests/test_deferred_regrade.py](../../../../../../tests/test_deferred_regrade.py) — direct import
  - `test_regrade_projects_new_exercised_supporting_facet`
- [tests/test_diagnosis_input_provenance.py](../../../../../../tests/test_diagnosis_input_provenance.py) — direct import
  - `test_f5_replay_never_reads_the_switch_or_the_records`
- [tests/test_diagnosis_replay.py](../../../../../../tests/test_diagnosis_replay.py) — direct import
  - `test_joint_fixture_rebuild_is_identical_at_the_previous_version`
  - `test_replay_makes_zero_model_and_embedding_calls`
  - `test_split_vault_rebuild_is_a_fixed_point_and_keeps_diagnosis_sourced_causes`
- [tests/test_embedding_store.py](../../../../../../tests/test_embedding_store.py) — direct import
  - `test_replay_preserves_paid_inputs_without_models`
- [tests/test_evidence_reading_successor.py](../../../../../../tests/test_evidence_reading_successor.py) — direct import
  - `test_k5_8_a_quarantined_answer_kept_its_review_live_and_keeps_it_on_replay`
  - `test_the_upgrade_moves_every_case_once_and_a_second_rebuild_moves_nothing`
- [tests/test_evsi_router_composition.py](../../../../../../tests/test_evsi_router_composition.py) — direct import
- [tests/test_exam_protection_review.py](../../../../../../tests/test_exam_protection_review.py) — direct import
  - `test_replay_never_reads_the_switch`
- [tests/test_facet_belief_successor.py](../../../../../../tests/test_facet_belief_successor.py) — direct import
  - `test_a_whole_vault_rebuild_reproduces_the_belief_and_the_uncertainty`
  - `test_doctor_warns_when_the_switch_moved_after_the_last_whole_vault_rebuild`
  - `test_the_uncertainty_table_is_derived_and_learner_replay_owns_it`
  - `test_uncertainty_is_written_under_the_merged_facets_survivor`
- [tests/test_facet_belief_successor_derivation.py](../../../../../../tests/test_facet_belief_successor_derivation.py) — direct import
  - `test_s1_a_rebuild_after_the_items_mapping_changed_keeps_the_uncertainty_where_the_contract_put_it`
  - `test_s1_explicit_criterion_targets_place_the_uncertainty_without_an_items_map`
  - `test_s3_after_an_alias_the_next_answer_updates_the_row_it_had_and_a_rebuild_agrees`
  - `test_s5_doctor_still_warns_after_the_switch_went_off_and_back_on_with_answers_between`
- [tests/test_family_memory_projection.py](../../../../../../tests/test_family_memory_projection.py) — direct import
  - `test_rebuild_and_evaluation_fold_the_same_leak_aware_rows`
  - `test_registry_has_exactly_one_owner_on_the_outcome_view`
- [tests/test_figure_requests_migration.py](../../../../../../tests/test_figure_requests_migration.py) — direct import
  - `test_no_replayer_reads_the_request_ledger`
- [tests/test_figures_migration.py](../../../../../../tests/test_figures_migration.py) — direct import
  - `test_no_replayer_reads_the_figure_tables`
- [tests/test_forecast_receipts.py](../../../../../../tests/test_forecast_receipts.py) — direct import
  - `test_replay_neither_reads_nor_writes_forecast_receipts`
- [tests/test_gate_records_survive_replay.py](../../../../../../tests/test_gate_records_survive_replay.py) — direct import
  - `test_a_whole_vault_rebuild_keeps_the_gates_records`
  - `test_what_history_shows_reads_the_same_after_a_rebuild`
- [tests/test_grade_application_core.py](../../../../../../tests/test_grade_application_core.py) — direct import
  - `test_forgetting_clock_live_and_rebuilt`
- [tests/test_grade_application_golden.py](../../../../../../tests/test_grade_application_golden.py) — direct import
- [tests/test_grading_cli.py](../../../../../../tests/test_grading_cli.py) — direct import
  - `test_a_confirmation_of_an_adjudicated_grade_stays_the_head`
  - `test_adjudicate_replays_before_commit`
- [tests/test_held_grade_composition.py](../../../../../../tests/test_held_grade_composition.py) — direct import
  - `test_router_never_scores_a_held_attempt_and_its_fold_applies_no_review`
- [tests/test_held_grade_evidence.py](../../../../../../tests/test_held_grade_evidence.py) — direct import
  - `test_f2_a_regrade_that_validates_nothing_keeps_the_hold`
  - `test_f4_a_validating_regrade_leaves_no_stale_unassessed_row`
  - `test_f5_an_adjudication_releases_the_follow_up_suppression`
  - `test_f9_f10_held_grades_build_no_failure_streak_and_move_no_item_quality`
  - `test_review_f1_a_regrade_into_a_hold_supersedes_the_assessed_grade_it_replaces`
  - `test_review_f1_the_ledger_reads_the_evidence_as_the_attempt_step_does`
- [tests/test_hint_telemetry.py](../../../../../../tests/test_hint_telemetry.py) — direct import
  - `test_rebuild_with_help_assists_populated_calls_no_model_and_never_reads_it`
- [tests/test_input_capture_rebuild.py](../../../../../../tests/test_input_capture_rebuild.py) — direct import
  - `test_live_diagnosis_rebuild_preserves_authoritative_provenance_twice`
  - `test_rebuild_reports_missing_capture_before_projection_writes`
- [tests/test_intervention_outcomes_replayer.py](../../../../../../tests/test_intervention_outcomes_replayer.py) — direct import
  - `test_the_replayer_is_registered_deterministic_and_calls_nothing`
- [tests/test_item_fingerprints.py](../../../../../../tests/test_item_fingerprints.py) — direct import
  - `test_a_published_item_later_used_as_the_parent_rebuilds`
  - `test_a_vault_without_families_has_no_fingerprint_rows`
  - `test_rebuild_recomputes_fingerprints_without_any_model_or_generator`
  - `test_skeletons_from_one_model_at_two_prompt_versions_rebuild_without_a_key_collision`
- [tests/test_learner_report_superseded.py](../../../../../../tests/test_learner_report_superseded.py) — direct import
  - `test_a_new_starting_level_keeps_the_old_one_for_an_lo_first_practised_under_it`
  - `test_random_attempts_and_learner_reports_rebuild_to_live`
  - `test_two_rung_requests_on_a_cold_lo_then_an_attempt_rebuild_to_live`
- [tests/test_lesson_reply_priming.py](../../../../../../tests/test_lesson_reply_priming.py) — direct import
  - `test_replay_carries_the_recorded_priming_facts_verbatim`
- [tests/test_lesson_steps_ls6a_debts.py](../../../../../../tests/test_lesson_steps_ls6a_debts.py) — direct import
  - `test_a_rebuild_repays_no_debt`
- [tests/test_lesson_steps_ls6a_measurement.py](../../../../../../tests/test_lesson_steps_ls6a_measurement.py) — direct import
  - `test_the_preflight_replay_and_a_rebuild_write_nothing`
- [tests/test_lesson_weight_facts.py](../../../../../../tests/test_lesson_weight_facts.py) — direct import
  - `test_a_grade_at_a_fractional_second_reads_the_same_live_and_after_a_rebuild`
  - `test_a_regraded_check_is_scored_with_its_current_grade_in_the_first_order_form`
- [tests/test_lesson_weight_facts_integration.py](../../../../../../tests/test_lesson_weight_facts_integration.py) — direct import
  - `test_an_exam_finish_retried_under_its_one_attempt_id_observes_at_the_attempts_second`
  - `test_the_mastery_record_is_what_mastery_applied_whichever_forecast_scored_surprise`
- [tests/test_lesson_weight_fit_reads.py](../../../../../../tests/test_lesson_weight_fit_reads.py) — direct import
  - `test_a_regrade_leaves_the_lesson_weight_tables_as_a_rebuild_would`
- [tests/test_lp_claim_fixes.py](../../../../../../tests/test_lp_claim_fixes.py) — direct import
  - `test_off_is_the_predecessor_on_a_tracked_fixture_copy`
  - `test_owner_copies_off_is_the_predecessor_and_on_reports_the_mastery_deltas`
- [tests/test_mastery_seed_replay.py](../../../../../../tests/test_mastery_seed_replay.py) — direct import
  - `test_a_reanchoring_claim_that_materializes_the_row_is_in_its_seed_and_never_applied_again`
  - `test_an_lo_no_writer_materialized_is_materialized_and_recorded_by_the_rebuild`
  - `test_the_golden_values_live_and_rebuilt`
- [tests/test_mvp017_route_check_replay.py](../../../../../../tests/test_mvp017_route_check_replay.py) — direct import
  - `test_an_mvp017_history_at_the_floor_replays_its_grades_and_then_changes_nothing`
  - `test_the_bounded_replay_corrects_the_copy_in_one_rebuild_and_then_changes_nothing`
- [tests/test_one_instant_per_grade.py](../../../../../../tests/test_one_instant_per_grade.py) — direct import
  - `test_a_grade_reads_the_clock_once_for_its_instant_and_a_rebuild_reproduces_it`
  - `test_exam_finish_dates_no_answer_ahead_of_now_and_replay_orders_them_as_applied`
- [tests/test_pfc_unassessed_readers.py](../../../../../../tests/test_pfc_unassessed_readers.py) — direct import
  - `test_a_record_written_before_the_rule_keeps_its_interpretation_until_regraded`
  - `test_an_ordinary_item_gives_the_unverified_criterion_s_facet_nothing`
- [tests/test_pfc_unverified_unassessed.py](../../../../../../tests/test_pfc_unverified_unassessed.py) — direct import
  - `test_joint_fixture_replays_through_the_unchanged_path`
  - `test_joint_grades_replay_untouched_beside_blind_unverified_ones`
  - `test_split_vault_replay_and_rebuild_keep_unverified_criteria_unassessed`
- [tests/test_placement_unevidenced_return.py](../../../../../../tests/test_placement_unevidenced_return.py) — direct import
  - `test_a_shadow_rebuild_reports_nothing_moved_for_the_shape`
  - `test_a_whole_vault_rebuild_writes_the_same_state_at_both_tags`
- [tests/test_plan_determinism.py](../../../../../../tests/test_plan_determinism.py) — direct import
  - `test_replay_never_reads_the_switch`
- [tests/test_plan_follows_path.py](../../../../../../tests/test_plan_follows_path.py) — direct import
  - `test_g47_a_rebuild_shows_zero_projection_deltas_and_never_reads_a_path`
- [tests/test_practice_index_dossiers.py](../../../../../../tests/test_practice_index_dossiers.py) — direct import
  - `test_rebuild_preserves_dossiers_and_calls_no_model`
- [tests/test_probe_held_release.py](../../../../../../tests/test_probe_held_release.py) — direct import
- [tests/test_probe_instance_generation.py](../../../../../../tests/test_probe_instance_generation.py) — direct import
  - `test_approving_an_answered_probe_keeps_its_scheduling_state`
- [tests/test_probe_router_continuation.py](../../../../../../tests/test_probe_router_continuation.py) — direct import
  - `test_a_rebuild_after_a_router_stop_reproduces_the_live_rows_and_writes_no_ledger`
- [tests/test_probe_router_replay.py](../../../../../../tests/test_probe_router_replay.py) — direct import
  - `test_a_predecessor_decisions_pin_answered_after_activation_rebuilds_to_the_live_rows`
- [tests/test_projection_timeline_agreement.py](../../../../../../tests/test_projection_timeline_agreement.py) — direct import
  - `test_a_held_regrade_that_kept_its_marks_takes_its_credit_off_the_curve`
  - `test_a_measurement_correction_that_reinterprets_history_reaches_the_curve`
  - `test_a_regrade_under_a_retargeted_item_takes_the_old_facets_credit_off_the_curve`
  - `test_a_trace_observation_recorded_under_a_facet_alias_licenses_the_supporting_credit_in_both`
- [tests/test_provenance.py](../../../../../../tests/test_provenance.py) — direct import
  - `test_a_rebuild_never_calls_the_record_and_keeps_its_rows`
- [tests/test_reader_rd0_migration.py](../../../../../../tests/test_reader_rd0_migration.py) — direct import
  - `test_every_table_has_the_specs_role_and_each_derived_one_a_single_replayer`
- [tests/test_reader_rd0_spans.py](../../../../../../tests/test_reader_rd0_spans.py) — direct import
  - `test_the_umbrella_rebuild_runs_both_replayers`
- [tests/test_reader_rd6a_goal_lens.py](../../../../../../tests/test_reader_rd6a_goal_lens.py) — direct import
  - `test_the_replies_are_equal_after_a_rebuild_of_derived_state`
- [tests/test_reader_recap_review_r3.py](../../../../../../tests/test_reader_recap_review_r3.py) — direct import
- [tests/test_reader_workbench_rw2a.py](../../../../../../tests/test_reader_workbench_rw2a.py) — direct import
  - `test_an_abandoned_session_writes_no_attempt_and_a_rebuild_leaves_the_workbench_alone`
  - `test_round4_f2_held_assistance_on_an_independent_only_item_is_assisted_on_every_submit_path_and_after_replay`
- [tests/test_reading_step_switch.py](../../../../../../tests/test_reading_step_switch.py) — direct import
  - `test_replay_never_reads_the_switch`
- [tests/test_rebuild_closed_row_answer.py](../../../../../../tests/test_rebuild_closed_row_answer.py) — direct import
  - `test_a_reconstructed_reading_stands_and_a_reopened_sibling_reaches_only_new_answers`
  - `test_a_regrade_reuses_the_original_capture`
  - `test_a_sibling_removed_from_the_vault_between_answers_rebuilds_to_live`
  - `test_an_attempt_applied_at_the_tag_without_its_capture_refuses_to_replay`
  - `test_an_attempted_sibling_closed_between_answers_rebuilds_to_live`
  - `test_below_the_tag_nothing_is_recorded_and_replay_reads_todays_flags`
  - `test_each_answer_records_the_set_it_read_and_coverage_and_breadth_both_count_it`
- [tests/test_rebuild_equivalence.py](../../../../../../tests/test_rebuild_equivalence.py) — direct import
  - `test_a_full_sync_after_a_rebuild_keeps_retired_items_retired`
  - `test_a_retired_item_stays_inactive_through_a_primary_load_and_a_rebuild`
  - `test_a_two_attempt_history_without_claims_rebuilds_to_live_mastery`
  - `test_content_sync_nests_inside_a_rebuild_transaction_and_rolls_back_with_it`
  - `test_random_attempt_histories_rebuild_to_live_state_exactly`
  - `test_random_histories_with_claims_after_attempts_and_too_easy_retirements_rebuild_to_live`
  - `test_replay_reads_no_attempt_recorded_after_the_one_it_recomputes`
- [tests/test_rebuild_equivalence_review.py](../../../../../../tests/test_rebuild_equivalence_review.py) — direct import
  - `test_two_same_second_attempts_committed_in_reverse_id_order_rebuild_to_live`
- [tests/test_rebuild_history_appends.py](../../../../../../tests/test_rebuild_history_appends.py) — direct import
  - `test_a_contest_flag_survives_rebuilds`
  - `test_a_projection_version_change_reinterprets_once`
  - `test_a_regrade_appends_its_grade_once_and_rebuilds_add_nothing`
  - `test_a_second_rebuild_appends_no_history_row`
  - `test_an_adjudication_survives_rebuilds`
  - `test_an_adjudication_that_flips_the_grade_is_not_taken_for_a_regrade`
  - `test_below_the_tag_every_rebuild_re_mints_each_answers_chain`
  - `test_the_first_rebuild_of_a_vault_written_at_the_head_appends_no_grade_channel_row`
  - `test_the_observation_of_an_attempt_is_the_newest_whatever_the_query_plan`
  - `test_the_review_queue_lists_a_flagged_grade_once_after_rebuilds`
- [tests/test_rebuild_orchestrator.py](../../../../../../tests/test_rebuild_orchestrator.py) — direct import
  - `test_golden_projection_survives_one_umbrella_rebuild_exactly_and_stale_rows_clear`
  - `test_live_rebuild_completeness_failure_publishes_nothing`
  - `test_live_rebuild_failure_preserves_all_published_state`
  - `test_replayer_registry_owns_each_derived_table_exactly_once`
  - `test_same_version_full_rebuild_is_semantically_idempotent_on_golden_fixture`
  - `test_umbrella_accounts_for_every_raw_attempt_and_records_one_receipt`
- [tests/test_rebuild_writes_no_grade_record.py](../../../../../../tests/test_rebuild_writes_no_grade_record.py) — direct import
  - `test_a_rebuild_leaves_a_degraded_grade_unrecorded_and_doctor_repairs_it`
- [tests/test_recurrence_commands.py](../../../../../../tests/test_recurrence_commands.py) — direct import
  - `test_a_vault_with_no_merges_rebuilds_with_an_empty_projection`
  - `test_rebuild_makes_no_model_call_and_is_a_fixed_point`
- [tests/test_recurrence_live.py](../../../../../../tests/test_recurrence_live.py) — direct import
  - `test_a_verdict_after_a_promotion_moves_only_the_group_projection_and_rebuild_matches_live`
- [tests/test_regrade_contract_replay.py](../../../../../../tests/test_regrade_contract_replay.py) — direct import
  - `test_case1_a_model_grade_regraded_above_its_original_maximum_is_saved`
  - `test_case2_a_model_grade_regraded_within_its_original_maximum_replays_its_own_maximum`
  - `test_case3_a_lowered_rubric_that_still_fits_never_rescores_the_regrade`
  - `test_case3_lowering_the_rubric_after_a_regrade_never_fails_the_rebuild`
- [tests/test_replay_keeps_diagnosis_ids.py](../../../../../../tests/test_replay_keeps_diagnosis_ids.py) — direct import
  - `test_a_promoted_hypothesis_stays_promoted_and_its_receipt_keeps_its_id`
  - `test_a_rebuild_keeps_every_hypothesis_and_receipt_id`
- [tests/test_replay_writes_no_ledger.py](../../../../../../tests/test_replay_writes_no_ledger.py) — direct import
  - `test_history_from_before_the_substrate_is_backfilled_once`
- [tests/test_required_method_authority.py](../../../../../../tests/test_required_method_authority.py) — direct import
  - `test_a_live_answer_its_regrade_and_replay_are_graded_under_the_frozen_field`
- [tests/test_required_method_grading.py](../../../../../../tests/test_required_method_grading.py) — direct import
  - `test_a_regrade_grades_the_statement_and_rubric_its_method_was_frozen_with`
  - `test_grades_recorded_at_the_predecessor_replay_unchanged_at_the_successor`
  - `test_replay_reproduces_method_grades_without_a_model`
- [tests/test_retrieval_spaces_migration.py](../../../../../../tests/test_retrieval_spaces_migration.py) — direct import
  - `test_table_roles_and_the_one_replayer`
- [tests/test_ro0_gate.py](../../../../../../tests/test_ro0_gate.py) — direct import
  - `test_rebuild_leaves_the_receipts_alone`
- [tests/test_ro1_projection.py](../../../../../../tests/test_ro1_projection.py) — direct import
- [tests/test_robust_completion_gate.py](../../../../../../tests/test_robust_completion_gate.py) — direct import
  - `test_the_upgrade_to_the_fix_does_not_re_decide_a_recorded_episode`
- [tests/test_route_rules_in_grader.py](../../../../../../tests/test_route_rules_in_grader.py) — direct import
  - `test_f4_the_graders_route_verdict_reaches_the_judgment_ledger_and_regrades_supersede_it`
  - `test_f5_a_regrade_without_the_rules_supersedes_the_held_verdict`
  - `test_live_an_adjudication_releases_a_hold_on_replay`
  - `test_live_nothing_located_and_nothing_validated_is_held`
  - `test_replay_reproduces_ruled_grades_without_a_model`
- [tests/test_router_coldness_covariates.py](../../../../../../tests/test_router_coldness_covariates.py) — direct import
  - `test_the_replayer_records_the_fsrs_predicted_retrievability`
- [tests/test_router_outcomes.py](../../../../../../tests/test_router_outcomes.py) — direct import
  - `test_router_tables_survive_rebuild_under_production_pragmas`
  - `test_the_replayer_rebuilds_router_outcomes_deterministically_with_no_model_call`
- [tests/test_router_r1_composition.py](../../../../../../tests/test_router_r1_composition.py) — direct import
  - `test_plan_block_decisions_get_router_decision_ids_end_to_end`
- [tests/test_router_r2a_serving.py](../../../../../../tests/test_router_r2a_serving.py) — direct import
  - `test_presentations_and_cards_survive_production_pragmas`
  - `test_router_outcomes_replay_twice_with_no_model_call`
- [tests/test_same_second_order.py](../../../../../../tests/test_same_second_order.py) — direct import
  - `test_a_replay_and_a_regrade_keep_the_attempts_sequence`
  - `test_below_the_tag_no_sequence_is_reserved_and_a_reversed_pair_rebuilds_in_id_order`
  - `test_two_connections_with_reversed_allocation_and_completion_rebuild_to_live`
- [tests/test_section_end.py](../../../../../../tests/test_section_end.py) — direct import
  - `test_the_upgrade_finishes_nothing_recorded_before_it_and_a_new_end_finishes_once`
- [tests/test_selected_forecast.py](../../../../../../tests/test_selected_forecast.py) — direct import
  - `test_a_bound_answer_without_a_grade_receipt_reads_mastery_live_and_after_a_rebuild`
  - `test_a_regrade_does_not_make_an_old_inline_forecast_eligible`
  - `test_an_answer_to_its_own_presentation_after_an_edit_keeps_the_link_and_reads_mastery`
  - `test_another_sessions_presentation_is_left_for_its_answer`
  - `test_selection_view_and_missing_selection_live_and_rebuilt`
  - `test_surprise_uses_the_probability_from_the_actual_plan_draw`
  - `test_upgrade_rejects_a_historical_serve_at_a_different_revision`
- [tests/test_serving_draft_exemption.py](../../../../../../tests/test_serving_draft_exemption.py) — direct import
  - `test_the_serves_reading_of_its_own_draft_is_never_replayed`
- [tests/test_source_block_fts.py](../../../../../../tests/test_source_block_fts.py) — direct import
  - `test_the_index_is_derived_with_one_owner_and_its_shadow_tables_are_not_tables`
  - `test_the_umbrella_rebuild_restores_the_index_without_any_model_or_embedding_call`
- [tests/test_source_space_resolver.py](../../../../../../tests/test_source_space_resolver.py) — direct import
  - `test_signals_join_their_delivery_and_the_posterior_replays_byte_identically`
- [tests/test_sqlite_wal_lifecycle.py](../../../../../../tests/test_sqlite_wal_lifecycle.py) — direct import
  - `test_live_rebuild_truncates_the_wal_it_grew`
- [tests/test_stuck_prompt.py](../../../../../../tests/test_stuck_prompt.py) — direct import
  - `test_an_empty_stuck_answer_is_a_bare_zero_with_no_error_tag`
- [tests/test_stuck_prompt_replay.py](../../../../../../tests/test_stuck_prompt_replay.py) — direct import
  - `test_a_joint_stuck_reading_survives_rebuild_with_no_model_call`
  - `test_a_recorded_stuck_answer_replays_as_stuck_under_an_older_tag`
  - `test_a_stuck_vault_rebuilds_to_a_fixed_point_with_no_model_call`
  - `test_an_attempt_an_older_tag_wrote_replays_with_no_stuck_declaration_at_the_head`
  - `test_historical_dont_know_rows_replay_unchanged_under_the_successor`
- [tests/test_surprise_reads_ad_forecast.py](../../../../../../tests/test_surprise_reads_ad_forecast.py) — direct import
  - `test_a_grade_receipt_that_fails_to_write_leaves_the_mastery_fallback_and_its_source`
  - `test_a_rebuild_reproduces_every_surprise_row_and_writes_no_receipt`
  - `test_a_writer_committing_between_the_read_and_the_write_leaves_the_recorded_forecast_standing`
  - `test_ads_trace_records_the_kl_of_its_posterior`
  - `test_history_before_the_tag_falls_back_to_mastery_marked`
  - `test_the_label_does_not_move_mastery`
- [tests/test_teacher_te1_review_fixes.py](../../../../../../tests/test_teacher_te1_review_fixes.py) — direct import
  - `test_f6_the_trajectory_at_the_recorded_mass_reproduces_the_outcomes_recorded_prior`
- [tests/test_teacher_te1_successor.py](../../../../../../tests/test_teacher_te1_successor.py) — direct import
  - `test_a_shadow_rebuild_after_a_lesson_has_zero_projection_deltas`
  - `test_the_whole_rebuild_owns_the_lesson_weight_tables_and_reproduces_them`
- [tests/test_teacher_te2_landing_r1.py](../../../../../../tests/test_teacher_te2_landing_r1.py) — direct import
  - `test_a_lesson_probe_graded_jointly_then_regraded_blind_carries_the_blind_calibration`
  - `test_a_lesson_probe_regraded_blind_under_a_newer_prompt_carries_the_newer_calibration`
  - `test_an_ordinary_practice_regrade_already_carries_the_newer_calibration`
  - `test_fg1s_presentation_path_stamps_the_submissions_identity_and_its_regrade_the_replacements`
- [tests/test_teacher_te2_lessons.py](../../../../../../tests/test_teacher_te2_lessons.py) — direct import
  - `test_rebuild_equivalence_on_a_lesson_with_a_probe`
- [tests/test_teacher_te2_probes.py](../../../../../../tests/test_teacher_te2_probes.py) — direct import
  - `test_a_probe_is_generated_once_served_cold_and_never_again`
- [tests/test_teacher_te2_review_fixes.py](../../../../../../tests/test_teacher_te2_review_fixes.py) — direct import
  - `test_f1_a_probe_answer_carries_reliable_canonical_mass_live_and_after_a_rebuild`
  - `test_f7_a_blind_lesson_probe_grade_keeps_the_blind_calibration_identity`
- [tests/test_teacher_te5_grade_curves.py](../../../../../../tests/test_teacher_te5_grade_curves.py) — direct import
  - `test_measured_difficulty_stays_off_at_the_curves_tag_and_an_edit_moves_no_curve`
  - `test_regrade_adds_a_curve_for_only_the_new_epoch`
  - `test_the_lesson_fit_reads_the_curves_the_upgrade_froze`
- [tests/test_teacher_te6_delayed_doors.py](../../../../../../tests/test_teacher_te6_delayed_doors.py) — direct import
  - `test_after_its_answer_it_is_closed_everywhere_and_stays_closed_after_sync_and_rebuild`
- [tests/test_teacher_te6_delayed_evidence.py](../../../../../../tests/test_teacher_te6_delayed_evidence.py) — direct import
  - `test_a_rebuild_neither_publishes_a_sealed_check_early_nor_loses_a_served_one`
- [tests/test_upgrades.py](../../../../../../tests/test_upgrades.py) — direct import
- [tests/test_voi_stopping.py](../../../../../../tests/test_voi_stopping.py) — direct import
- [tests/test_workbench_assistance.py](../../../../../../tests/test_workbench_assistance.py) — direct import
  - `test_an_abandoned_problem_writes_no_attempt_and_a_rebuild_leaves_the_evidence`

## Modification guidance

- Change rebuild orchestrator policy here when substrate owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/substrate/rebuild_orchestrator.py](../../../../../../src/learnloop/substrate/rebuild_orchestrator.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
