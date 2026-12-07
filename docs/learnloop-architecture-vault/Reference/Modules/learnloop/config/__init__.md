---
title: "learnloop.config"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/config/__init__.py"
source_paths:
  - "src/learnloop/config/__init__.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.config"
layer: "infrastructure"
concepts:
  - "Configuration"
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
aliases:
  - "learnloop.config module"
  - "src/learnloop/config/__init__.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-config"
---

# `learnloop.config`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/config/_package|learnloop.config]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.config` exists within [[Reference/Modules/learnloop/config/_package|learnloop.config]] to own the behavior summarized by its module contract: Typed configuration, compatibility normalization, templates, and loading.

The authoritative system-level explanation remains in [[Configuration]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/config/__init__.py](../../../../../../src/learnloop/config/__init__.py) |
| Source lines | 6 |
| Owning package | [[Reference/Modules/learnloop/config/_package|learnloop.config]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

No public top-level function or class definition is declared in this file.

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/ai/chatgpt_plan/routes|learnloop.ai.chatgpt_plan.routes]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/ai/client|learnloop.ai.client]] — imports `AIProviderConfig`, `LearnLoopConfig`
- [[Reference/Modules/learnloop/ai/disclosures|learnloop.ai.disclosures]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/ai/multimodal|learnloop.ai.multimodal]] — imports `AIProviderConfig`
- [[Reference/Modules/learnloop/ai/plan_fallback|learnloop.ai.plan_fallback]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/ai/providers/chatgpt_plan|learnloop.ai.providers.chatgpt_plan]] — imports `AIProviderConfig`
- [[Reference/Modules/learnloop/ai/providers/decider|learnloop.ai.providers.decider]] — imports `AIProviderConfig`
- [[Reference/Modules/learnloop/ai/providers/openai_chat|learnloop.ai.providers.openai_chat]] — imports `AIProviderConfig`
- [[Reference/Modules/learnloop/ai/providers/openai_embedding|learnloop.ai.providers.openai_embedding]] — imports `AIProviderConfig`
- [[Reference/Modules/learnloop/ai/providers/openrouter_video|learnloop.ai.providers.openrouter_video]] — imports `AIProviderConfig`
- [[Reference/Modules/learnloop/ai/providers/voyage_contextual|learnloop.ai.providers.voyage_contextual]] — imports `AIProviderConfig`
- [[Reference/Modules/learnloop/ai/routing|learnloop.ai.routing]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/ai/runtime|learnloop.ai.runtime]] — imports `AIProviderConfig`, `LearnLoopConfig`
- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/attempts/evidence|learnloop.attempts.evidence]] — imports `EvidenceConfig`; statically calls `EvidenceConfig`
- [[Reference/Modules/learnloop/attempts/grading|learnloop.attempts.grading]] — imports `EvidenceConfig`
- [[Reference/Modules/learnloop/attempts/surprise|learnloop.attempts.surprise]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/bootstrap|learnloop.bootstrap]] — imports `global_ai_defaults_path`, `load_config`; statically calls `global_ai_defaults_path`, `load_config`
- [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]] — imports `load_config`; statically calls `load_config`
- [[Reference/Modules/learnloop/cli/project|learnloop.cli.project]] — imports `LearnLoopConfig`, `load_config`; statically calls `load_config`
- [[Reference/Modules/learnloop/cli/runtime|learnloop.cli.runtime]] — imports `CODEX_PROVIDER_NAMES`, `ConfigLoadError`, `load_config`; statically calls `load_config`
- [[Reference/Modules/learnloop/cli/success_head|learnloop.cli.success_head]] — imports `MasteryConfig`
- [[Reference/Modules/learnloop/content/pipeline/acquisition_preview|learnloop.content.pipeline.acquisition_preview]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/content/pipeline/add_source|learnloop.content.pipeline.add_source]] — imports `CODEX_PROVIDER_NAMES`
- [[Reference/Modules/learnloop/content/pipeline/build_plan|learnloop.content.pipeline.build_plan]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/content/pipeline/import_jobs|learnloop.content.pipeline.import_jobs]] — imports `AudioIngestConfig`; statically calls `AudioIngestConfig`
- [[Reference/Modules/learnloop/content/pipeline/source_ingestion|learnloop.content.pipeline.source_ingestion]] — imports `PdfIngestConfig`
- [[Reference/Modules/learnloop/content/sources/pdf_extraction|learnloop.content.sources.pdf_extraction]] — imports `PdfIngestConfig`; statically calls `PdfIngestConfig`
- [[Reference/Modules/learnloop/content/synthesis/jobs|learnloop.content.synthesis.jobs]] — imports `IngestBudgetsConfig`; statically calls `IngestBudgetsConfig`
- [[Reference/Modules/learnloop/diagnosis/gate_fit|learnloop.diagnosis.gate_fit]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/diagnosis/predictive_eig|learnloop.diagnosis.predictive_eig]] — imports `ProbeIRTConfig`
- [[Reference/Modules/learnloop/diagnosis/probe_hypotheses|learnloop.diagnosis.probe_hypotheses]] — imports `ProbeIRTConfig`; statically calls `ProbeIRTConfig`
- [[Reference/Modules/learnloop/diagnosis/probes|learnloop.diagnosis.probes]] — imports `ProbeIRTConfig`, `ProbeSelfTagConfig`; statically calls `ProbeIRTConfig`, `ProbeSelfTagConfig`
- [[Reference/Modules/learnloop/diagnosis/signal_quantiles|learnloop.diagnosis.signal_quantiles]] — imports `SchedulerFollowupConfig`
- [[Reference/Modules/learnloop/experiments/contextual_embeddings/callers|learnloop.experiments.contextual_embeddings.callers]] — imports `AIProviderConfig`
- [[Reference/Modules/learnloop/field/evaluation|learnloop.field.evaluation]] — imports `MasteryConfig`
- [[Reference/Modules/learnloop/field/predictors|learnloop.field.predictors]] — imports `MasteryConfig`; statically calls `MasteryConfig`
- [[Reference/Modules/learnloop/ingest/transcription|learnloop.ingest.transcription]] — imports `AudioIngestConfig`
- [[Reference/Modules/learnloop/learner/facet_diagnostics|learnloop.learner.facet_diagnostics]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/learner/mastery|learnloop.learner.mastery]] — imports `MasteryConfig`
- [[Reference/Modules/learnloop/learner/recall_calibration|learnloop.learner.recall_calibration]] — imports `SeverityExampleConfig`, `default_severity_examples`; statically calls `default_severity_examples`
- [[Reference/Modules/learnloop/learner/recall_coverage|learnloop.learner.recall_coverage]] — imports `EvidenceConfig`, `LearnLoopConfig`
- [[Reference/Modules/learnloop/ops/doctor|learnloop.ops.doctor]] — imports `CODEX_PROVIDER_NAMES`, `LearnLoopConfig`, `OPENROUTER_TRANSCRIPTION_PROVIDER`, `load_config`; statically calls `load_config`
- [[Reference/Modules/learnloop/ops/plan_transport|learnloop.ops.plan_transport]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/ops/settings_store|learnloop.ops.settings_store]] — imports `AIProviderConfig`, `CODEX_PROVIDER_NAMES`, `ENV_KEY_RE`
- [[Reference/Modules/learnloop/ops/startup|learnloop.ops.startup]] — imports `CODEX_PROVIDER_NAMES`
- [[Reference/Modules/learnloop/ops/upgrades|learnloop.ops.upgrades]] — imports `load_config`; statically calls `load_config`
- [[Reference/Modules/learnloop/params/parameter_registry|learnloop.params.parameter_registry]] — imports `LearnLoopConfig`; statically calls `LearnLoopConfig`
- [[Reference/Modules/learnloop/projects/ai_runtime|learnloop.projects.ai_runtime]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/projects/capture|learnloop.projects.capture]] — imports `LearnLoopConfig`, `load_config`; statically calls `load_config`
- [[Reference/Modules/learnloop/projects/probes|learnloop.projects.probes]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/projects/report|learnloop.projects.report]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/scheduling/fsrs_fitting|learnloop.scheduling.fsrs_fitting]] — imports `FsrsFittingConfig`
- [[Reference/Modules/learnloop/scheduling/scheduler|learnloop.scheduling.scheduler]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/sim/ad_memory_experiment|learnloop.sim.ad_memory_experiment]] — imports `MasteryConfig`; statically calls `MasteryConfig`
- [[Reference/Modules/learnloop/sim/ad_synthetic|learnloop.sim.ad_synthetic]] — imports `MasteryConfig`; statically calls `MasteryConfig`
- [[Reference/Modules/learnloop/sim/runner|learnloop.sim.runner]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/substrate/activities|learnloop.substrate.activities]] — imports `LearnLoopConfig`; statically calls `LearnLoopConfig`
- [[Reference/Modules/learnloop/substrate/shadow_rebuild|learnloop.substrate.shadow_rebuild]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/tui/screens/feedback|learnloop.tui.screens.feedback]] — imports `CODEX_PROVIDER_NAMES`
- [[Reference/Modules/learnloop/tutor/question_signal|learnloop.tutor.question_signal]] — imports `TutorPromotionConfig`, `TutorQAConfig`
- [[Reference/Modules/learnloop/tutor/teach_back|learnloop.tutor.teach_back]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/vault/loader|learnloop.vault.loader]] — imports `load_config`, `write_default_config`; statically calls `load_config`, `write_default_config`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/vault/paths|learnloop.vault.paths]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/vault/writer|learnloop.vault.writer]] — imports `load_config`; statically calls `load_config`
- [[Reference/Modules/learnloop_sidecar/__main__|learnloop_sidecar.__main__]] — imports `load_dotenv`; statically calls `load_dotenv`
- [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]] — imports `CODEX_PROVIDER_NAMES`
- [[Reference/Modules/learnloop_sidecar/handlers/ai_providers|learnloop_sidecar.handlers.ai_providers]] — imports `CODEX_PROVIDER_NAMES`
- [[Reference/Modules/learnloop_sidecar/handlers/first_run|learnloop_sidecar.handlers.first_run]] — imports `global_ai_defaults_path`; statically calls `global_ai_defaults_path`
- [[Reference/Modules/learnloop_sidecar/handlers/practice|learnloop_sidecar.handlers.practice]] — imports `CODEX_PROVIDER_NAMES`
- [[Reference/Modules/learnloop_sidecar/handlers/settings|learnloop_sidecar.handlers.settings]] — imports `CODEX_PROVIDER_NAMES`, `global_ai_defaults_path`, `global_settings_path`; statically calls `global_ai_defaults_path`, `global_settings_path`

### Repository tooling consumers

- [scripts/reveal_adjudication_stored.py](../../../../../../scripts/reveal_adjudication_stored.py); calls `load_config`
- [scripts/reveal_verdict_agreement.py](../../../../../../scripts/reveal_verdict_agreement.py); calls `load_config`
- [scripts/ux_walk/route_check.py](../../../../../../scripts/ux_walk/route_check.py); calls `load_config`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/config/compat|learnloop.config.compat]] — imports `module`
- [[Reference/Modules/learnloop/config/loader|learnloop.config.loader]] — imports `module`
- [[Reference/Modules/learnloop/config/schema|learnloop.config.schema]] — imports `module`
- [[Reference/Modules/learnloop/config/template|learnloop.config.template]] — imports `module`

### Platform and third-party dependencies

- Standard library: none imported directly
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]

Static participation evidence comes from [[Reference/Modules/learnloop/ai/chatgpt_plan/routes|learnloop.ai.chatgpt_plan.routes]], [[Reference/Modules/learnloop/ai/client|learnloop.ai.client]], [[Reference/Modules/learnloop/ai/disclosures|learnloop.ai.disclosures]], [[Reference/Modules/learnloop/ai/multimodal|learnloop.ai.multimodal]], [[Reference/Modules/learnloop/ai/plan_fallback|learnloop.ai.plan_fallback]] and 67 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/followup_contract_baseline_helpers.py](../../../../../../tests/followup_contract_baseline_helpers.py) — direct import
- [tests/helpers.py](../../../../../../tests/helpers.py) — direct import
- [tests/live_dialogue_contract_helpers.py](../../../../../../tests/live_dialogue_contract_helpers.py) — direct import
- [tests/plan_first_transport_offer_grants_helpers.py](../../../../../../tests/plan_first_transport_offer_grants_helpers.py) — direct import
- [tests/project_contract_helpers.py](../../../../../../tests/project_contract_helpers.py) — direct import
- [tests/test_ad23_successor.py](../../../../../../tests/test_ad23_successor.py) — direct import
  - `test_every_new_key_is_a_classified_config_leaf`
  - `test_the_switches_compose`
- [tests/test_ad_memory_simulation.py](../../../../../../tests/test_ad_memory_simulation.py) — direct import
  - `test_no_configuration_or_global_prior_mutation`
- [tests/test_agent_run_tokens.py](../../../../../../tests/test_agent_run_tokens.py) — direct import
- [tests/test_ai_config.py](../../../../../../tests/test_ai_config.py) — direct import
  - `test_ai_provider_profiles_load_openai_chat`
  - `test_animation_config_and_routing_parity`
  - `test_canonical_ingest_retry_defaults_to_the_medium_tier`
  - `test_canonical_ingest_retry_follows_ingest_for_non_codex`
  - `test_codex_checkout_path_env_override_applies_to_codex_and_ai_provider`
  - `test_codex_checkout_path_loaded_from_global_settings_file`
  - `test_default_config_contains_ai_codex_profile`
  - `test_default_config_contains_audio_and_native_ingest`
  - `test_default_config_contains_recall_error_impacts`
  - `test_default_config_seeds_openrouter_profile`
  - `test_default_config_ships_blank_codex_checkout_path`
  - `test_error_impacts_max_sharpening_maps_to_recall_coverage_runtime_field`
  - `test_in_memory_defaults_match_persisted_algorithm_and_codex_profile`
  - `test_legacy_codex_config_maps_to_ai_profile`
  - `test_legacy_codex_routes_upgrade_to_workload_specific_effort_profiles`
  - `test_pdf_native_engine_and_input_modalities_parse`
  - `test_shell_env_wins_over_global_settings_file`
- [tests/test_ai_runtime.py](../../../../../../tests/test_ai_runtime.py) — direct import
  - `test_ai_runtime_reports_missing_provider`
  - `test_openai_chat_runtime_uses_vault_dotenv`
  - `test_openrouter_runtime_defaults_to_openrouter_key_env`
  - `test_openrouter_runtime_ready_with_api_key`
  - `test_openrouter_runtime_requires_api_key`
  - `test_vault_dotenv_does_not_override_shell_env`
- [tests/test_ai_single_request.py](../../../../../../tests/test_ai_single_request.py) — direct import
  - `test_openai_single_request_disables_retry_and_repair_only_in_scope`
- [tests/test_ai_tool_isolation.py](../../../../../../tests/test_ai_tool_isolation.py) — direct import
  - `test_project_routes_give_a_confinable_agent_the_vault_and_repos_as_hidden`
  - `test_project_routes_mark_an_unconfinable_agent_not_ready`
- [tests/test_append_split_passes.py](../../../../../../tests/test_append_split_passes.py) — direct import
  - `test_update_preview_prices_split_passes_and_their_possible_span_calls`
- [tests/test_blueprint_projection.py](../../../../../../tests/test_blueprint_projection.py) — direct import
- [tests/test_characterization_mastery_reliability.py](../../../../../../tests/test_characterization_mastery_reliability.py) — direct import
  - `test_error_impact_turns_reliability_into_observation_weight`
- [tests/test_chat_total_transport_deadline.py](../../../../../../tests/test_chat_total_transport_deadline.py) — direct import
- [tests/test_chatgpt_plan_deadline.py](../../../../../../tests/test_chatgpt_plan_deadline.py) — direct import
  - `test_job_override_preserves_original_profile_as_idle_window`
- [tests/test_chatgpt_plan_provider.py](../../../../../../tests/test_chatgpt_plan_provider.py) — direct import
  - `test_base_url_may_only_be_openai_or_loopback`
  - `test_readiness_reads_local_state_only`
  - `test_usage_limit_mid_stream_pauses_the_plan_and_routes_fall_back`
- [tests/test_chatgpt_plan_workspace.py](../../../../../../tests/test_chatgpt_plan_workspace.py) — direct import
  - `test_a_paused_plan_never_falls_back_to_codex`
  - `test_disclosures_name_the_plan_when_it_is_the_active_provider`
  - `test_the_plan_serves_a_workspace_and_takes_the_callers_deadline`
- [tests/test_codex_transport_retired.py](../../../../../../tests/test_codex_transport_retired.py) — direct import
  - `test_a_legacy_codex_table_loads_to_the_profile_it_did_at_the_base`
- [tests/test_cold_start_revision.py](../../../../../../tests/test_cold_start_revision.py) — direct import
  - `test_channel_doubt_never_inverts_direction_on_easy_items`
  - `test_interpretation_variance_broadens_not_blocks`
  - `test_soft_score_replaces_raw_fraction`
- [tests/test_compare_contracts.py](../../../../../../tests/test_compare_contracts.py) — direct import
  - `test_subscription_schema_repair_keeps_its_own_slot_at_session_cap`
- [tests/test_config_refactor.py](../../../../../../tests/test_config_refactor.py) — direct import
  - `test_canonical_transcription_route_wins_over_legacy_audio_input`
  - `test_config_responsibilities_have_canonical_module_owners`
  - `test_each_plan_tier_runs_its_codex_tiers_model_and_effort`
  - `test_endpoint_audio_config_does_not_create_a_chat_route`
  - `test_generated_template_is_decision_only_schema_v2`
  - `test_legacy_codex_is_input_only_and_sidecar_does_not_reexport_it`
  - `test_legacy_native_gates_normalize_to_audio_mode`
  - `test_legacy_openrouter_audio_becomes_a_dedicated_transcription_route`
  - `test_new_vaults_start_at_the_latest_algorithm_version`
  - `test_provider_profiles_use_discriminated_types_and_ignore_retired_auth`
  - `test_provider_without_type_keeps_codex_sdk_compatibility`
  - `test_retired_keys_parse_and_are_ignored`
  - `test_schema_v1_is_accepted_but_v2_is_generated`
  - `test_the_template_renders_at_every_tag_by_its_label_alone`
  - `test_tracked_fixture_config_corpus_is_compatibly_normalized`
- [tests/test_conjunctive_instruments.py](../../../../../../tests/test_conjunctive_instruments.py) — direct import
  - `test_a_no_reliable_decomposition_contract_does_not_suppress_elicitation`
  - `test_an_item_with_an_available_trace_contract_is_self_documenting`
  - `test_default_config_share_is_one_half`
  - `test_disabling_elicitation_wins_over_every_other_arm`
  - `test_method_selection_without_a_contract_is_elicited_with_a_decision_prompt`
  - `test_procedure_execution_shows_its_work`
  - `test_schema_interpretation_gets_the_applicability_prompt`
  - `test_the_session_budget_is_hard`
- [tests/test_diagnose_review_spend.py](../../../../../../tests/test_diagnose_review_spend.py) — direct import
  - `test_transport_retries_are_admitted_too`
- [tests/test_difficulty_kinds_apart.py](../../../../../../tests/test_difficulty_kinds_apart.py) — direct import
- [tests/test_e0_review_round3.py](../../../../../../tests/test_e0_review_round3.py) — direct import
  - `test_f21_omitted_embedding_usage_keeps_the_reservation_through_the_real_wrapper`
- [tests/test_embedding_route_isolation.py](../../../../../../tests/test_embedding_route_isolation.py) — direct import
  - `test_sidecar_never_offers_or_persists_an_embedding_profile_for_generation`
- [tests/test_evidence_config.py](../../../../../../tests/test_evidence_config.py) — direct import
  - `test_default_config_text_round_trips_canonical_values`
  - `test_override_flows_through_resolvers`
  - `test_partial_toml_override_keeps_other_types_at_defaults`
- [tests/test_field_priors.py](../../../../../../tests/test_field_priors.py) — direct import
  - `test_claim_priors_use_only_preexisting_historical_scopes`
  - `test_empty_log_does_not_backdate_current_claims`
- [tests/test_figure_region.py](../../../../../../tests/test_figure_region.py) — direct import
  - `test_the_openai_chat_transport_sends_image_parts_only_for_an_image_profile`
- [tests/test_first_questions_arrive.py](../../../../../../tests/test_first_questions_arrive.py) — direct import
- [tests/test_fsrs_fitting.py](../../../../../../tests/test_fsrs_fitting.py) — direct import
  - `test_bounds_and_ordering_projection`
  - `test_deterministic`
  - `test_recoverability_beats_defaults_on_perturbed_weights`
  - `test_refuses_below_min_reviews`
  - `test_shrinkage_dominates_at_tiny_n`
- [tests/test_gate_fit.py](../../../../../../tests/test_gate_fit.py) — direct import
  - `test_label_assembly`
  - `test_label_assembly_excludes_old_feature_semantics`
- [tests/test_gate_score.py](../../../../../../tests/test_gate_score.py) — direct import
- [tests/test_generated_content_contracts.py](../../../../../../tests/test_generated_content_contracts.py) — direct import
  - `test_provider_schema_repairs_keep_their_own_rule_and_original_budget`
- [tests/test_glm_ocr.py](../../../../../../tests/test_glm_ocr.py) — direct import
  - `test_r2_f3_the_z_ai_ok_names_only_z_ai`
  - `test_r2_f9_a_scan_offers_text_recognition_or_where_to_set_it_up`
  - `test_r3_f14_the_cards_details_are_plain_words`
  - `test_settings_save_the_key_and_report_it`
  - `test_the_daily_gate_prices_glm_receipts_and_local_runs_cost_nothing`
- [tests/test_grade_application_core.py](../../../../../../tests/test_grade_application_core.py) — direct import
- [tests/test_ih6_workbench_open_item.py](../../../../../../tests/test_ih6_workbench_open_item.py) — direct import
  - `test_the_config_loads_the_key_at_every_version`
- [tests/test_ih7_lesson_sources_follow_diagnosis.py](../../../../../../tests/test_ih7_lesson_sources_follow_diagnosis.py) — direct import
  - `test_the_switch_is_registered_as_an_operational_kill_switch`
  - `test_the_switch_needs_the_tag_and_defaults_on`
- [tests/test_ih_lesson_candidate_after_cold_miss.py](../../../../../../tests/test_ih_lesson_candidate_after_cold_miss.py) — direct import
  - `test_the_switch_needs_the_tag_defaults_on_and_is_registered`
- [tests/test_ingest_m3.py](../../../../../../tests/test_ingest_m3.py) — direct import
  - `test_acquisition_preview_audio_is_always_external`
  - `test_acquisition_preview_flags_potential_external_consent`
  - `test_acquisition_preview_pdf_native_engine_is_external`
  - `test_acquisition_preview_reports_recognition_dupes_and_existing`
  - `test_build_plan_warns_when_provider_has_no_configured_context_limit`
  - `test_legacy_openrouter_audio_translation_preserves_consent_surface`
- [tests/test_ingest_runner.py](../../../../../../tests/test_ingest_runner.py) — direct import
  - `test_default_synthesis_client_resolves_openrouter_in_inherited_new_vault`
  - `test_openrouter_transcription_setting_routes_audio_via_chat`
- [tests/test_ingest_transcription.py](../../../../../../tests/test_ingest_transcription.py) — direct import
- [tests/test_ingestion_checkpoints.py](../../../../../../tests/test_ingestion_checkpoints.py) — direct import
  - `test_retry_policy_records_each_failed_request_with_unknown_usage`
  - `test_truncation_or_exhausted_repair_budget_records_usage_without_repaying`
- [tests/test_irt_difficulty.py](../../../../../../tests/test_irt_difficulty.py) — direct import
  - `test_conditional_masses_match_spec_table_at_b_zero`
  - `test_default_step_cap_leaves_normal_attempts_untouched`
  - `test_difficulty_defaults_to_zero_when_unset`
  - `test_difficulty_falls_back_to_learning_object_prior`
  - `test_difficulty_from_prior_toggle_pins_b_to_default`
  - `test_difficulty_is_clamped_to_b_abs_max`
  - `test_difficulty_resolves_practice_item_first`
  - `test_eig_prefers_boundary_items_over_trivial_and_impossible`
  - `test_enabled_ekf_differs_from_legacy_on_target`
  - `test_every_conditional_is_normalized`
  - `test_kalman_gain_well_defined_at_extreme_difficulty`
  - `test_misconception_overlay_routes_error_fractions_exactly`
  - `test_mu_clamp_bounds_the_mean`
  - `test_step_cap_limits_overshoot_on_broad_prior`
  - `test_sustained_brutal_corrects_do_not_drift_past_mu_abs_max`
- [tests/test_item_parameters.py](../../../../../../tests/test_item_parameters.py) — direct import
  - `test_resolver_uses_posterior_only_when_enabled`
- [tests/test_judge_routes.py](../../../../../../tests/test_judge_routes.py) — direct import
  - `test_an_explicit_vault_profile_stays_authoritative`
  - `test_profiles_come_from_code_defaults_for_configs_that_predate_them`
- [tests/test_marker_pdfium_worker.py](../../../../../../tests/test_marker_pdfium_worker.py) — direct import
  - `test_marker_never_enters_pdfium_in_this_process_while_the_reader_renders`
  - `test_the_legacy_one_shot_path_reports_a_marker_worker_crash_as_its_error`
- [tests/test_mastery.py](../../../../../../tests/test_mastery.py) — direct import
  - `test_drift_increases_movement_after_long_gap`
  - `test_hint_dampening_reduces_update`
  - `test_low_confidence_moves_mean_less_than_high_confidence`
  - `test_positive_score_raises_mean`
  - `test_zero_score_does_not_raise_mean`
- [tests/test_model_usage_report.py](../../../../../../tests/test_model_usage_report.py) — direct import
- [tests/test_multimodal_client.py](../../../../../../tests/test_multimodal_client.py) — direct import
  - `test_openrouter_inherits_media_methods_with_headers`
  - `test_supports_input_modality_and_audio_format_helpers`
- [tests/test_one_ai_ok.py](../../../../../../tests/test_one_ai_ok.py) — direct import
  - `test_a_fallback_provider_is_held_to_the_same_ok`
  - `test_jobs_wait_for_the_ok_and_saying_it_resumes_each_once`
  - `test_the_ok_is_read_live_from_the_library_and_from_this_computer`
  - `test_the_video_adapter_asks_for_the_ok_too`
- [tests/test_openai_chat_client.py](../../../../../../tests/test_openai_chat_client.py) — direct import
- [tests/test_openai_embedding_client.py](../../../../../../tests/test_openai_embedding_client.py) — direct import
  - `test_custom_key_and_endpoint`
  - `test_embedding_route_defaults_but_a_vault_that_never_enables_embeddings_sends_nothing`
  - `test_explicit_embedding_route_never_uses_env_active_or_fallback`
  - `test_readiness_factory_and_authoritative_embedding_model`
  - `test_template_keeps_ai_comments_on_ai_and_no_project_jargon`
- [tests/test_openrouter_client.py](../../../../../../tests/test_openrouter_client.py) — direct import
- [tests/test_output_budget.py](../../../../../../tests/test_output_budget.py) — direct import
- [tests/test_paid_guard_contracts.py](../../../../../../tests/test_paid_guard_contracts.py) — direct import
  - `test_subscription_correction_keeps_its_provider_schema_repair`
- [tests/test_path_contracts.py](../../../../../../tests/test_path_contracts.py) — direct import
  - `test_provider_schema_repairs_remain_separate_on_subscription`
- [tests/test_pdf_extraction.py](../../../../../../tests/test_pdf_extraction.py) — direct import
  - `test_cache_key_excludes_api_key`
  - `test_explicit_marker_engine_requires_marker`
  - `test_marker_empty_output_raises`
  - `test_marker_engine_converts_and_caches`
  - `test_marker_llm_options_map_to_openai_service`
  - `test_marker_pdftext_worker_override_is_preserved`
  - `test_marker_torch_device_pin_sets_env`
  - `test_marker_upgrade_changes_cache_key`
  - `test_native_engine_is_rejected_by_legacy_extractor`
  - `test_resolved_pdf_config_overrides_and_validates`
- [tests/test_plan_first_transport.py](../../../../../../tests/test_plan_first_transport.py) — direct import
  - `test_a_harness_profile_raises_before_any_process`
  - `test_a_plan_call_that_fails_for_availability_offers_openrouter_for_that_route`
  - `test_an_old_opt_in_still_loads_and_admits_nothing`
  - `test_code_defaults_name_the_plan_tiers_with_the_codex_efforts_and_slugs`
  - `test_doctor_reports_each_pinned_codex_setting_and_fix_rewrites_it`
  - `test_every_fallback_provider_and_env_override_never_resolves_to_codex`
  - `test_every_routing_value_for_every_task_never_resolves_to_codex`
  - `test_every_task_under_code_defaults_resolves_tool_free_and_never_codex`
  - `test_f1_a_configured_metered_fallback_provider_is_never_used_silently_for_a_plan_route`
  - `test_f2_openrouter_is_offered_only_when_the_feature_could_use_it`
  - `test_f3_the_question_build_asks_and_a_grant_serves_it_priced_as_metered`
  - `test_f4_grants_are_per_vault_per_offer_and_the_env_grant_is_the_cli_commands_only`
  - `test_f5_doctor_fix_keeps_the_tier_of_a_legacy_codex_route_value`
  - `test_f6_codex_is_never_a_fallback_through_the_direct_readers`
  - `test_f7_an_explicit_inline_never_sends_tools_and_a_tools_turn_caps_its_resent_input`
  - `test_fix_l2_a_quiet_status_read_never_points_at_an_offer_it_did_not_make`
  - `test_readiness_of_a_codex_profile_is_the_refusal`
  - `test_rr_f2_a_feature_that_needs_its_own_price_is_not_served_by_another_features_grant`
  - `test_the_cli_json_carries_the_hint`
  - `test_unavailable_offers_openrouter_only_when_configured_and_sends_nothing_unasked`
- [tests/test_plan_first_transport_grant_scope.py](../../../../../../tests/test_plan_first_transport_grant_scope.py) — direct import
- [tests/test_plan_first_transport_offer_grants.py](../../../../../../tests/test_plan_first_transport_offer_grants.py) — direct import
  - `test_p3_a_batch_asks_on_its_own_and_its_answer_tokens_it`
- [tests/test_plan_first_transport_offer_grants_r5.py](../../../../../../tests/test_plan_first_transport_offer_grants_r5.py) — direct import
- [tests/test_practice_index_paid.py](../../../../../../tests/test_practice_index_paid.py) — direct import
- [tests/test_prefetch_contracts.py](../../../../../../tests/test_prefetch_contracts.py) — direct import
  - `test_prefetch_keeps_both_provider_schema_repairs_inside_two_operations`
- [tests/test_primed_attempts.py](../../../../../../tests/test_primed_attempts.py) — direct import
  - `test_cold_attempt_advances_last_evidence_at`
  - `test_primed_attempt_keeps_last_evidence_at_ekf`
  - `test_primed_attempt_keeps_last_evidence_at_legacy`
  - `test_primed_failure_moves_mean_more_than_cold_failure`
  - `test_primed_success_moves_mean_less_than_cold_success`
  - `test_primed_success_shrinks_variance_less`
- [tests/test_project_atomicity.py](../../../../../../tests/test_project_atomicity.py) — direct import
- [tests/test_project_blindness.py](../../../../../../tests/test_project_blindness.py) — direct import
  - `test_rendered_prompts_carry_no_provenance_declaration_or_closed_book_origin`
- [tests/test_project_capture.py](../../../../../../tests/test_project_capture.py) — direct import
  - `test_budget_truncation_is_honest`
  - `test_context_extends_to_the_enclosing_scope_within_budget`
  - `test_enroll_rejects_a_non_repo`
- [tests/test_project_cli.py](../../../../../../tests/test_project_cli.py) — direct import
  - `test_grading_effort_leaves_chat_profiles_without_an_effort_alone`
  - `test_metered_output_limit_reaches_the_provider_request_and_its_repair`
  - `test_project_grading_runs_at_high_effort_by_default`
  - `test_project_route_defaults_to_grading_then_active`
- [tests/test_project_contracts.py](../../../../../../tests/test_project_contracts.py) — direct import
  - `test_schema_repair_remains_independent_and_receipted`
- [tests/test_project_hooks.py](../../../../../../tests/test_project_hooks.py) — direct import
  - `test_auto_sweep_is_throttled_at_plan_build`
  - `test_auto_sweep_never_raises`
  - `test_auto_sweep_survives_a_locked_store`
  - `test_linked_worktrees_sharing_a_hook_each_log_their_own_commits`
- [tests/test_project_probes.py](../../../../../../tests/test_project_probes.py) — direct import
  - `test_selection_is_seeded_and_reproducible`
- [tests/test_project_redaction.py](../../../../../../tests/test_project_redaction.py) — direct import
  - `test_capture_never_stores_secret_files_or_lines`
  - `test_hunk_header_secrets_never_reach_the_store`
- [tests/test_project_report.py](../../../../../../tests/test_project_report.py) — direct import
- [tests/test_provider_resolution_parity.py](../../../../../../tests/test_provider_resolution_parity.py) — direct import
  - `test_composition_root_uses_fallback_and_preserves_requested_selection`
  - `test_config_matrix_executes_all_six_production_resolution_paths`
  - `test_explicit_and_environment_selections_suppress_fallback`
  - `test_manual_is_a_typed_no_client_outcome`
  - `test_provider_resolution_config_matrix_is_uniform`
- [tests/test_reader_dialogue.py](../../../../../../tests/test_reader_dialogue.py) — direct import
  - `test_reader_enabled_by_default`
- [tests/test_reader_ink_glm_ocr.py](../../../../../../tests/test_reader_ink_glm_ocr.py) — direct import
  - `test_the_retired_vision_route_keeps_whole_config_bytes`
- [tests/test_recall_calibration.py](../../../../../../tests/test_recall_calibration.py) — direct import
  - `test_recall_calibration_examples_are_config_backed`
- [tests/test_registry_audit.py](../../../../../../tests/test_registry_audit.py) — direct import
- [tests/test_router_r2b_serving.py](../../../../../../tests/test_router_r2b_serving.py) — direct import
  - `test_a_json_repair_is_admitted_as_its_own_request`
- [tests/test_scheduler.py](../../../../../../tests/test_scheduler.py) — direct import
- [tests/test_self_attributed_misconceptions.py](../../../../../../tests/test_self_attributed_misconceptions.py) — direct import
- [tests/test_settings_sidecar.py](../../../../../../tests/test_settings_sidecar.py) — direct import
  - `test_detect_provider_capabilities_network_cache_and_unavailable`
  - `test_get_settings_reports_the_daily_spending_limit_read_only`
  - `test_new_vault_inherits_ai_routes_but_existing_vault_is_untouched`
  - `test_update_ai_settings_materializes_openrouter_grading_profile`
  - `test_update_ai_settings_materializes_openrouter_video_profile`
  - `test_update_ai_settings_openrouter_ingest_profile_uses_cached_catalog`
  - `test_update_ai_settings_rejects_unknown_values_without_persisting`
  - `test_update_animation_settings_persists_and_rejects_bad_values`
  - `test_update_ingest_settings_native_adopts_cached_catalog_modalities`
  - `test_update_ingest_settings_persists_budgets_and_provider_limits`
  - `test_update_ingest_settings_rejects_bad_budgets_without_persisting`
  - `test_update_ingest_settings_sets_per_modality_authorities`
  - `test_update_provider_modalities_materializes_a_compat_derived_profile`
  - `test_update_provider_modalities_validates_and_persists`
- [tests/test_settings_store.py](../../../../../../tests/test_settings_store.py) — direct import
  - `test_apply_config_updates_creates_missing_tables`
  - `test_apply_config_updates_preserves_comments_and_unrelated_lines`
  - `test_copy_ai_settings_copies_routing_and_materialized_profiles`
  - `test_copy_ai_settings_default_source_is_semantic_noop`
  - `test_copy_ai_settings_errors_on_missing_or_invalid_source`
  - `test_openrouter_task_profile_values_prefers_explicit_modalities`
  - `test_openrouter_task_profile_values_round_trip`
  - `test_save_ai_settings_to_creates_target_and_seeds_new_vault`
- [tests/test_sidecar_contract.py](../../../../../../tests/test_sidecar_contract.py) — direct import
  - `test_sidecar_create_vault_inherits_ai_settings_from_active_vault`
  - `test_sidecar_create_vault_reopen_does_not_touch_existing_ai_settings`
  - `test_update_ai_settings_persists_openrouter_grading_route`
  - `test_update_ai_settings_rejects_unknown_provider_use_case_and_slug`
  - `test_update_ingest_settings_toggles_native_and_transcription`
  - `test_update_ingest_settings_transcription_provider_switch`
- [tests/test_signal_quantiles.py](../../../../../../tests/test_signal_quantiles.py) — direct import
  - `test_absolute_fallback_below_min_samples`
  - `test_absolute_mode_disables_quantiles`
  - `test_current_attempt_excluded`
  - `test_positive_direction_rows_do_not_count`
  - `test_quantile_resolution_with_enough_samples`
  - `test_severity_quantile_reads_gate_diagnostics`
  - `test_window_limits_history`
- [tests/test_sim_teach_back.py](../../../../../../tests/test_sim_teach_back.py) — direct import
  - `test_teach_back_config_overrides_round_trip`
- [tests/test_simulation.py](../../../../../../tests/test_simulation.py) — direct import
  - `test_config_overrides_apply_in_memory_only`
- [tests/test_source_ingestion_adapters.py](../../../../../../tests/test_source_ingestion_adapters.py) — direct import
  - `test_pdf_source_is_normalized_to_markdown`
  - `test_pdf_without_text_layer_raises`
- [tests/test_source_retrieval_rereview_cost.py](../../../../../../tests/test_source_retrieval_rereview_cost.py) — direct import
  - `test_the_openai_embedding_client_sends_the_request_timeout`
- [tests/test_structured_contracts.py](../../../../../../tests/test_structured_contracts.py) — direct import
- [tests/test_structured_transport_parity.py](../../../../../../tests/test_structured_transport_parity.py) — direct import
  - `test_chat_transport_executes_every_feature_operation`
- [tests/test_summary_contracts.py](../../../../../../tests/test_summary_contracts.py) — direct import
  - `test_schema_repairs_have_their_own_rule_inside_the_same_guard`
- [tests/test_surprise.py](../../../../../../tests/test_surprise.py) — direct import
  - `test_fsrs_interval_factor_within_bounds`
- [tests/test_surprise_forecast_scoring.py](../../../../../../tests/test_surprise_forecast_scoring.py) — direct import
- [tests/test_t6_followup_composition.py](../../../../../../tests/test_t6_followup_composition.py) — direct import
  - `test_pf_caller_prices_a_truncation_retry_at_its_doubled_output_budget`
- [tests/test_t6_followup_review.py](../../../../../../tests/test_t6_followup_review.py) — direct import
- [tests/test_ux_phase1_connect_ai.py](../../../../../../tests/test_ux_phase1_connect_ai.py) — direct import
  - `test_continue_with_chatgpt_routes_every_use_case_to_the_plan`
  - `test_one_ok_records_consent_for_the_connected_provider`
- [tests/test_ux_phase1_review_fixes.py](../../../../../../tests/test_ux_phase1_review_fixes.py) — direct import
- [tests/test_ux_walk_harness.py](../../../../../../tests/test_ux_walk_harness.py) — direct import
  - `test_the_perplexity_decider_is_written_and_its_routes_classified`

## Modification guidance

- Change this file when intentionally adding or removing a package-level re-export; keep implementation logic in the owning module.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/config/__init__.py](../../../../../../src/learnloop/config/__init__.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
