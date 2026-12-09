---
title: "learnloop.vault.paths"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/vault/paths.py"
source_paths:
  - "src/learnloop/vault/paths.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.vault"
layer: "infrastructure"
concepts:
  - "State and Persistence"
workflows:
  - "Initialize a Vault"
aliases:
  - "learnloop.vault.paths module"
  - "src/learnloop/vault/paths.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-vault"
---

# `learnloop.vault.paths`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/vault/_package|learnloop.vault]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

This module keeps paths behavior inside its owning package, [[Reference/Modules/learnloop/vault/_package|learnloop.vault]]. Its public surface centers on `VaultPaths`, `animation_video_path`, `find_vault_root`.

The authoritative system-level explanation remains in [[State and Persistence]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/vault/paths.py](../../../../../../src/learnloop/vault/paths.py) |
| Source lines | 126 |
| Owning package | [[Reference/Modules/learnloop/vault/_package|learnloop.vault]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `class VaultPaths` ([source](../../../../../../src/learnloop/vault/paths.py), line 11)
  - `config_path(self) -> Path` (line 16; public)
  - `sqlite_path(self) -> Path` (line 20; public)
  - `concepts_path(self) -> Path` (line 24; public)
  - `relations_path(self) -> Path` (line 28; public)
  - `goals_path(self) -> Path` (line 32; public)
  - `learner_path(self) -> Path` (line 36; public)
  - `error_types_path(self) -> Path` (line 40; public)
  - `facets_path(self) -> Path` (line 44; public)
  - `subject_dir(self, subject_id: str) -> Path` (line 47; public)
  - `subject_markdown_path(self, subject_id: str) -> Path` (line 50; public)
  - `subject_graph_path(self, subject_id: str) -> Path` (line 53; public)
  - `learning_object_path(self, subject_id: str, learning_object_id: str) -> Path` (line 56; public)
  - `practice_item_path(self, subject_id: str, practice_item_id: str) -> Path` (line 59; public)
  - `activity_family_path(self, subject_id: str, family_id: str) -> Path` (line 62; public)
  - `note_path(self, subject_id: str, note_id: str) -> Path` (line 65; public)
  - `sources_dir(self) -> Path` (line 73; public)
  - `source_sets_path(self) -> Path` (line 77; public)
  - `source_dir(self, source_id: str) -> Path` (line 82; public)
  - `source_markdown_path(self, source_id: str) -> Path` (line 85; public)
  - `source_revision_path(self, source_id: str, revision_id: str) -> Path` (line 89; public)
  - `canonical_source_raw_path(self, asset_hash: str) -> Path` (line 93; public)
  - `source_extraction_cache_dir(self, extraction_id: str) -> Path` (line 97; public)
  - `animations_dir(self) -> Path` (line 102; public)
- `animation_video_path(root: Path, video_hash: str) -> Path` ([source](../../../../../../src/learnloop/vault/paths.py), line 107) — Content-addressed animation mp4 path; config-free like the raw store.
- `find_vault_root(start: Path) -> Path` ([source](../../../../../../src/learnloop/vault/paths.py), line 119)

## Internal implementation anchors

- `_sanitize_hash(asset_hash: str) -> str` ([source](../../../../../../src/learnloop/vault/paths.py), line 113)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/bootstrap|learnloop.bootstrap]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/ad|learnloop.cli.ad]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/ai|learnloop.cli.ai]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/ai_compare|learnloop.cli.ai_compare]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/curriculum|learnloop.cli.curriculum]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/data|learnloop.cli.data]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/data_capture|learnloop.cli.data_capture]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/decider|learnloop.cli.decider]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/diagnose|learnloop.cli.diagnose]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/embeddings|learnloop.cli.embeddings]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/facets|learnloop.cli.facets]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/families|learnloop.cli.families]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/field|learnloop.cli.field]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/field_classification|learnloop.cli.field_classification]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/gaps|learnloop.cli.gaps]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/hints|learnloop.cli.hints]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/mcp|learnloop.cli.mcp]] — imports `find_vault_root`; statically calls `find_vault_root`
- [[Reference/Modules/learnloop/cli/placement|learnloop.cli.placement]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/plan|learnloop.cli.plan]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/practice_index|learnloop.cli.practice_index]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/probability_arms|learnloop.cli.probability_arms]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/project|learnloop.cli.project]] — imports `find_vault_root`; statically calls `find_vault_root`
- [[Reference/Modules/learnloop/cli/reader|learnloop.cli.reader]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/receipts|learnloop.cli.receipts]] — imports `VaultPaths`, `find_vault_root`; statically calls `VaultPaths`, `find_vault_root`
- [[Reference/Modules/learnloop/cli/recurrence|learnloop.cli.recurrence]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/router|learnloop.cli.router]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/runtime|learnloop.cli.runtime]] — imports `VaultPaths`, `find_vault_root`; statically calls `VaultPaths`, `find_vault_root`
- [[Reference/Modules/learnloop/cli/sources|learnloop.cli.sources]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/success_head|learnloop.cli.success_head]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/cli/teacher|learnloop.cli.teacher]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/content/authoring/concept_animation|learnloop.content.authoring.concept_animation]] — imports `VaultPaths`, `animation_video_path`; statically calls `VaultPaths`, `animation_video_path`
- [[Reference/Modules/learnloop/content/authoring/practice_generation|learnloop.content.authoring.practice_generation]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/content/authoring/rung_variants|learnloop.content.authoring.rung_variants]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/content/facet_identity/actions|learnloop.content.facet_identity.actions]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/content/facet_identity/authority|learnloop.content.facet_identity.authority]] — imports `VaultPaths`
- [[Reference/Modules/learnloop/content/facet_identity/dedupe|learnloop.content.facet_identity.dedupe]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/content/pipeline/quick_add|learnloop.content.pipeline.quick_add]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/content/pipeline/revision_refresh|learnloop.content.pipeline.revision_refresh]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/content/pipeline/source_ingestion|learnloop.content.pipeline.source_ingestion]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/content/proposals/method_phrasing|learnloop.content.proposals.method_phrasing]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/content/proposals/patches|learnloop.content.proposals.patches]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/content/proposals/proposals|learnloop.content.proposals.proposals]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/content/sources/source_deletion|learnloop.content.sources.source_deletion]] — imports `canonical_source_raw_path`; statically calls `canonical_source_raw_path`
- [[Reference/Modules/learnloop/content/synthesis/graph_nomination|learnloop.content.synthesis.graph_nomination]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/content/synthesis/source_append|learnloop.content.synthesis.source_append]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/content/synthesis/source_set_synthesis|learnloop.content.synthesis.source_set_synthesis]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/curriculum/concepts|learnloop.curriculum.concepts]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/curriculum/golden_path_fixture|learnloop.curriculum.golden_path_fixture]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/curriculum/graph_edit_proposals|learnloop.curriculum.graph_edit_proposals]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/curriculum/integration_backfill|learnloop.curriculum.integration_backfill]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/diagnosis/grading_hardcases|learnloop.diagnosis.grading_hardcases]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/diagnosis/offline_review/planted|learnloop.diagnosis.offline_review.planted]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/diagnosis/recurrence/benchmarks|learnloop.diagnosis.recurrence.benchmarks]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/diagnosis/split/embeddings|learnloop.diagnosis.split.embeddings]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/actions|learnloop.diagnosis.text_gaps.actions]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/evsi_calibration/forecast_report|learnloop.evsi_calibration.forecast_report]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/evsi_calibration/live_report|learnloop.evsi_calibration.live_report]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/experiments/contextual_embeddings/records|learnloop.experiments.contextual_embeddings.records]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/experiments/contextual_embeddings/system_arms|learnloop.experiments.contextual_embeddings.system_arms]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/goals/goal_contracts|learnloop.goals.goal_contracts]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/intent/deadline|learnloop.intent.deadline]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/learner/learner_profile|learnloop.learner.learner_profile]] — imports `VaultPaths`
- [[Reference/Modules/learnloop/learner/recall_calibration|learnloop.learner.recall_calibration]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/ops/contamination/recipes|learnloop.ops.contamination.recipes]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/ops/contamination/report|learnloop.ops.contamination.report]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/ops/debug_time|learnloop.ops.debug_time]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/ops/doctor|learnloop.ops.doctor]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/ops/embedding_backfill|learnloop.ops.embedding_backfill]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/ops/embedding_compare|learnloop.ops.embedding_compare]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/ops/family_proposals|learnloop.ops.family_proposals]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/ops/graph_nomination_report|learnloop.ops.graph_nomination_report]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/ops/pf_generation|learnloop.ops.pf_generation]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/ops/pf_reports|learnloop.ops.pf_reports]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/ops/upgrades|learnloop.ops.upgrades]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/practice_index/dossiers|learnloop.practice_index.dossiers]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/practice_index/evaluation|learnloop.practice_index.evaluation]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]] — imports `VaultPaths`
- [[Reference/Modules/learnloop/reader/part_read|learnloop.reader.part_read]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/reader/phone_media|learnloop.reader.phone_media]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/reader/reader_progression|learnloop.reader.reader_progression]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/remote/runtime|learnloop.remote.runtime]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/sim/diagnostic_validation|learnloop.sim.diagnostic_validation]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/sim/runner|learnloop.sim.runner]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/source_retrieval/bench|learnloop.source_retrieval.bench]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/source_retrieval/recipes|learnloop.source_retrieval.recipes]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/source_retrieval/source_vectors|learnloop.source_retrieval.source_vectors]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/substrate/families|learnloop.substrate.families]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/substrate/shadow_rebuild|learnloop.substrate.shadow_rebuild]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/teacher/inventory|learnloop.teacher.inventory]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/tui/state|learnloop.tui.state]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/tutor/promotions|learnloop.tutor.promotions]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/vault/copy_locators|learnloop.vault.copy_locators]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/vault/embedding_recipes|learnloop.vault.embedding_recipes]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/vault/loader|learnloop.vault.loader]] — imports `VaultPaths`, `find_vault_root`; statically calls `VaultPaths`, `find_vault_root`
- [[Reference/Modules/learnloop/vault/repository|learnloop.vault.repository]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop/vault/writer|learnloop.vault.writer]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop_sidecar/handlers/goals|learnloop_sidecar.handlers.goals]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop_sidecar/handlers/library|learnloop_sidecar.handlers.library]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop_sidecar/handlers/router_objective|learnloop_sidecar.handlers.router_objective]] — imports `VaultPaths`; statically calls `VaultPaths`
- [[Reference/Modules/learnloop_sidecar/handlers/vault|learnloop_sidecar.handlers.vault]] — imports `VaultPaths`; statically calls `VaultPaths`

### Repository tooling consumers

- [scripts/ad_surprise_kl.py](../../../../../../scripts/ad_surprise_kl.py); calls `VaultPaths`
- [scripts/benchmark_sqlite_concurrency.py](../../../../../../scripts/benchmark_sqlite_concurrency.py); calls `VaultPaths`
- [scripts/difficulty_four_way.py](../../../../../../scripts/difficulty_four_way.py); calls `VaultPaths`
- [scripts/difficulty_receipt_coverage.py](../../../../../../scripts/difficulty_receipt_coverage.py); calls `VaultPaths`
- [scripts/exam_pool_strata_compare.py](../../../../../../scripts/exam_pool_strata_compare.py); calls `VaultPaths`
- [scripts/label_retirement_counts.py](../../../../../../scripts/label_retirement_counts.py); calls `VaultPaths`
- [scripts/offline_policy_readiness.py](../../../../../../scripts/offline_policy_readiness.py); calls `VaultPaths`
- [scripts/reveal_adjudication_stored.py](../../../../../../scripts/reveal_adjudication_stored.py); calls `VaultPaths`
- [scripts/voi_cap_report.py](../../../../../../scripts/voi_cap_report.py); calls `VaultPaths`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/config/__init__|learnloop.config]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/ingest/originals|learnloop.ingest.originals]] — imports `canonical_source_raw_path`; calls `canonical_source_raw_path`

### Platform and third-party dependencies

- Standard library: `__future__`, `dataclasses`, `pathlib`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]

Static participation evidence comes from [[Reference/Modules/learnloop/bootstrap|learnloop.bootstrap]], [[Reference/Modules/learnloop/cli/ad|learnloop.cli.ad]], [[Reference/Modules/learnloop/cli/ai|learnloop.cli.ai]], [[Reference/Modules/learnloop/cli/ai_compare|learnloop.cli.ai_compare]], [[Reference/Modules/learnloop/cli/curriculum|learnloop.cli.curriculum]] and 97 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/ad1_fix_round4_helpers.py](../../../../../../tests/ad1_fix_round4_helpers.py) — direct import
- [tests/apply_write_ahead_helpers.py](../../../../../../tests/apply_write_ahead_helpers.py) — direct import
- [tests/daily_loop_reader_authored_practice_helpers.py](../../../../../../tests/daily_loop_reader_authored_practice_helpers.py) — direct import
- [tests/daily_plan_fakes.py](../../../../../../tests/daily_plan_fakes.py) — direct import
- [tests/deliverable_fixtures.py](../../../../../../tests/deliverable_fixtures.py) — direct import
- [tests/diagnosis_split_helpers.py](../../../../../../tests/diagnosis_split_helpers.py) — direct import
- [tests/difficulty_replay_helpers.py](../../../../../../tests/difficulty_replay_helpers.py) — direct import
- [tests/due_queue_helpers.py](../../../../../../tests/due_queue_helpers.py) — direct import
- [tests/e0_fakes.py](../../../../../../tests/e0_fakes.py) — direct import
- [tests/exam_protection_review_helpers.py](../../../../../../tests/exam_protection_review_helpers.py) — direct import
- [tests/exam_scope_fixtures.py](../../../../../../tests/exam_scope_fixtures.py) — direct import
- [tests/facet_identity_helpers.py](../../../../../../tests/facet_identity_helpers.py) — direct import
- [tests/goal_lens_helpers.py](../../../../../../tests/goal_lens_helpers.py) — direct import
- [tests/helpers.py](../../../../../../tests/helpers.py) — direct import
- [tests/hypothesis_marks_context_helpers.py](../../../../../../tests/hypothesis_marks_context_helpers.py) — direct import
- [tests/identity_pins_helpers.py](../../../../../../tests/identity_pins_helpers.py) — direct import
- [tests/intent_fakes.py](../../../../../../tests/intent_fakes.py) — direct import
- [tests/mcp_world.py](../../../../../../tests/mcp_world.py) — direct import
- [tests/plan_first_transport_offer_grants_helpers.py](../../../../../../tests/plan_first_transport_offer_grants_helpers.py) — direct import
- [tests/practice_index_fakes.py](../../../../../../tests/practice_index_fakes.py) — direct import
- [tests/protection_matrix_helpers.py](../../../../../../tests/protection_matrix_helpers.py) — direct import
- [tests/reader_rd10_helpers.py](../../../../../../tests/reader_rd10_helpers.py) — direct import
- [tests/reader_recap_review_r2_helpers.py](../../../../../../tests/reader_recap_review_r2_helpers.py) — direct import
- [tests/reading_path_fixtures.py](../../../../../../tests/reading_path_fixtures.py) — direct import
- [tests/reading_request_sweep_helpers.py](../../../../../../tests/reading_request_sweep_helpers.py) — direct import
- [tests/ro1_availability_reads_helpers.py](../../../../../../tests/ro1_availability_reads_helpers.py) — direct import
- [tests/section_coverage_fixtures.py](../../../../../../tests/section_coverage_fixtures.py) — direct import
- [tests/section_question_parts_helpers.py](../../../../../../tests/section_question_parts_helpers.py) — direct import
- [tests/sim_probe_validation_helpers.py](../../../../../../tests/sim_probe_validation_helpers.py) — direct import
- [tests/simulation_helpers.py](../../../../../../tests/simulation_helpers.py) — direct import
- [tests/source_retrieval_fakes.py](../../../../../../tests/source_retrieval_fakes.py) — direct import
- [tests/source_service_fakes.py](../../../../../../tests/source_service_fakes.py) — direct import
- [tests/source_set_synthesis_helpers.py](../../../../../../tests/source_set_synthesis_helpers.py) — direct import
- [tests/teacher_fakes.py](../../../../../../tests/teacher_fakes.py) — direct import
- [tests/test_ad23_t1_routes.py](../../../../../../tests/test_ad23_t1_routes.py) — direct import
  - `test_inside_an_ad_operation_no_route_asks_and_no_grant_serves`
- [tests/test_ad_label_signal_retired.py](../../../../../../tests/test_ad_label_signal_retired.py) — direct import
- [tests/test_ai_compare.py](../../../../../../tests/test_ai_compare.py) — direct import
  - `test_a_diagnosis_whose_item_became_held_after_planning_is_not_sent`
  - `test_a_draft_the_tutor_would_reject_is_invalid`
  - `test_a_dry_run_may_make_the_copy_and_copy_from_needs_a_new_directory`
  - `test_a_json_repair_carries_the_budget_of_the_request_it_repairs`
  - `test_a_live_vault_moved_out_of_git_is_still_refused_and_its_copy_is_compared`
  - `test_a_run_on_a_copy_reports_agreement_validity_latency_tokens_and_allowance`
  - `test_a_vault_whose_database_lies_outside_it_is_refused`
  - `test_a_working_vault_is_refused`
  - `test_copy_from_backs_up_a_wal_database_not_named_sqlite`
  - `test_copy_from_backs_up_the_database_a_symlinked_path_opens`
  - `test_copy_from_relocates_a_database_configured_outside_the_vault`
  - `test_each_request_carries_the_output_budget_its_estimate_reports`
- [tests/test_apply_recovery.py](../../../../../../tests/test_apply_recovery.py) — direct import
- [tests/test_apply_write_ahead.py](../../../../../../tests/test_apply_write_ahead.py) — direct import
- [tests/test_batch3_landing.py](../../../../../../tests/test_batch3_landing.py) — direct import
  - `test_iii_a_figure_grant_never_meters_an_ask_and_an_ask_grant_meters_it_under_the_cap`
- [tests/test_chatgpt_plan_provider.py](../../../../../../tests/test_chatgpt_plan_provider.py) — direct import
  - `test_t6_rewrite_runs_on_the_plan_with_receipts`
- [tests/test_cli_attempt.py](../../../../../../tests/test_cli_attempt.py) — direct import
  - `test_cli_show_attempt_includes_evidence_and_surprise`
- [tests/test_cli_json.py](../../../../../../tests/test_cli_json.py) — direct import
  - `test_proposals_json_contract`
- [tests/test_concept_animation_service.py](../../../../../../tests/test_concept_animation_service.py) — direct import
- [tests/test_concept_animation_store.py](../../../../../../tests/test_concept_animation_store.py) — direct import
  - `test_animation_video_path_is_content_addressed`
- [tests/test_daily_loop_lo_lifecycle_serving.py](../../../../../../tests/test_daily_loop_lo_lifecycle_serving.py) — direct import
- [tests/test_daily_plan_review_regressions.py](../../../../../../tests/test_daily_plan_review_regressions.py) — direct import
- [tests/test_deliverable_scope.py](../../../../../../tests/test_deliverable_scope.py) — direct import
  - `test_ux7_add_it_in_a_library_with_no_subject_yet_files_the_topic_under_a_first_subject`
- [tests/test_diagnostic_generation.py](../../../../../../tests/test_diagnostic_generation.py) — direct import
- [tests/test_diagnostic_pack.py](../../../../../../tests/test_diagnostic_pack.py) — direct import
- [tests/test_difficulty_four_way.py](../../../../../../tests/test_difficulty_four_way.py) — direct import
  - `test_arm_a_equals_a_plain_shadow_rebuild`
  - `test_the_prefix_replay_predicts_as_ads_own_observer_does`
- [tests/test_evidence_reading_successor.py](../../../../../../tests/test_evidence_reading_successor.py) — direct import
- [tests/test_exam_protection.py](../../../../../../tests/test_exam_protection.py) — direct import
- [tests/test_facet_authority.py](../../../../../../tests/test_facet_authority.py) — direct import
  - `test_an_ingest_consolidation_keeps_exam_only_meaning_out_and_its_undo_cannot_mint_it`
  - `test_the_registry_writer_refuses_exam_only_meaning_whatever_the_caller_declares`
- [tests/test_facet_authority_review.py](../../../../../../tests/test_facet_authority_review.py) — direct import
  - `test_recovery_settles_an_undo_intent_the_authority_rule_refuses`
- [tests/test_facet_identity_ingest.py](../../../../../../tests/test_facet_identity_ingest.py) — direct import
  - `test_a_candidate_matching_a_registered_facet_becomes_its_alias`
  - `test_a_duplicate_candidate_is_merged_before_the_gates_and_undo_re_mints_it`
- [tests/test_facet_mint_gate.py](../../../../../../tests/test_facet_mint_gate.py) — direct import
  - `test_ingest_aliases_a_collapsing_candidate_into_a_registered_facet`
- [tests/test_facet_registry_v2.py](../../../../../../tests/test_facet_registry_v2.py) — direct import
- [tests/test_facet_reword_paths.py](../../../../../../tests/test_facet_reword_paths.py) — direct import
  - `test_an_append_facet_restructure_applies_as_a_facet_version_with_undo`
- [tests/test_figure_rich_job.py](../../../../../../tests/test_figure_rich_job.py) — direct import
  - `test_the_quick_figure_shows_first_and_the_fuller_one_lands_under_it`
- [tests/test_followup_fg1c_codex_review.py](../../../../../../tests/test_followup_fg1c_codex_review.py) — direct import
  - `test_f4_a_later_success_disagrees_with_a_named_gap_and_the_plain_report_says_what_came_after`
- [tests/test_forecast_receipts.py](../../../../../../tests/test_forecast_receipts.py) — direct import
  - `test_f3_a_cold_success_whose_grade_is_now_held_is_not_measured`
- [tests/test_goal_scope_material.py](../../../../../../tests/test_goal_scope_material.py) — direct import
- [tests/test_golden_path_fixture.py](../../../../../../tests/test_golden_path_fixture.py) — direct import
  - `test_fixture_blueprint_is_active_after_confirmation`
  - `test_fixture_bootstrap_confirms_a_certifying_run`
- [tests/test_grading_hardcases.py](../../../../../../tests/test_grading_hardcases.py) — direct import
- [tests/test_held_grade_evidence.py](../../../../../../tests/test_held_grade_evidence.py) — direct import
  - `test_review_f3_diagnostic_observations_held_by_a_regrade_qualify_nothing`
- [tests/test_hypothesis_marks.py](../../../../../../tests/test_hypothesis_marks.py) — direct import
- [tests/test_hypothesis_marks_context.py](../../../../../../tests/test_hypothesis_marks_context.py) — direct import
  - `test_the_whole_report_carries_the_section_in_json_and_in_words`
- [tests/test_import_split_parity.py](../../../../../../tests/test_import_split_parity.py) — direct import
  - `test_author_then_write_writes_what_import_exercises_writes`
- [tests/test_intent_codex_review.py](../../../../../../tests/test_intent_codex_review.py) — direct import
  - `test_f9_concurrent_writers_publish_one_goal_and_one_link`
- [tests/test_intent_fix_round4.py](../../../../../../tests/test_intent_fix_round4.py) — direct import
- [tests/test_intent_fix_round5.py](../../../../../../tests/test_intent_fix_round5.py) — direct import
- [tests/test_intent_fix_round6.py](../../../../../../tests/test_intent_fix_round6.py) — direct import
- [tests/test_intent_fix_round7.py](../../../../../../tests/test_intent_fix_round7.py) — direct import
- [tests/test_intent_plan.py](../../../../../../tests/test_intent_plan.py) — direct import
- [tests/test_intent_planner.py](../../../../../../tests/test_intent_planner.py) — direct import
- [tests/test_km5_sim_gates.py](../../../../../../tests/test_km5_sim_gates.py) — direct import
  - `test_shadow_intent_logs_practice_integration_at_the_right_moment`
- [tests/test_learner_read_model_pinning.py](../../../../../../tests/test_learner_read_model_pinning.py) — direct import
- [tests/test_originals_store.py](../../../../../../tests/test_originals_store.py) — direct import
  - `test_failed_original_write_leaves_no_temporary_file`
  - `test_resolve_prefers_store_then_original_uri`
- [tests/test_p2_acceptance.py](../../../../../../tests/test_p2_acceptance.py) — direct import
- [tests/test_p2_leakage_suite.py](../../../../../../tests/test_p2_leakage_suite.py) — direct import
- [tests/test_part_read_first_set.py](../../../../../../tests/test_part_read_first_set.py) — direct import
- [tests/test_persona_gate.py](../../../../../../tests/test_persona_gate.py) — direct import
  - `test_gate_precision_reports_no_data_before_any_prediction`
- [tests/test_plan_first_transport_grant_scope.py](../../../../../../tests/test_plan_first_transport_grant_scope.py) — direct import
- [tests/test_planted_misgrade.py](../../../../../../tests/test_planted_misgrade.py) — direct import
- [tests/test_practice_information.py](../../../../../../tests/test_practice_information.py) — direct import
- [tests/test_primed_sibling_clock.py](../../../../../../tests/test_primed_sibling_clock.py) — direct import
  - `test_a_sibling_answered_minutes_ago_by_the_given_clock_ranks_last`
- [tests/test_probe_held_release.py](../../../../../../tests/test_probe_held_release.py) — direct import
  - `test_a_writer_bound_to_another_tag_cannot_commit_a_revisions_marginals`
- [tests/test_probe_orchestration_remainder.py](../../../../../../tests/test_probe_orchestration_remainder.py) — direct import
- [tests/test_probe_policy.py](../../../../../../tests/test_probe_policy.py) — direct import
  - `test_family_redundancy_penalty_after_observation_below_mvp_077`
- [tests/test_probe_router_fixes_mvp077.py](../../../../../../tests/test_probe_router_fixes_mvp077.py) — direct import
  - `test_r33_an_observed_family_is_ranked_on_its_information_not_a_hand_set_multiplier`
- [tests/test_probe_router_replay.py](../../../../../../tests/test_probe_router_replay.py) — direct import
  - `test_a_predecessor_decisions_pin_answered_after_activation_rebuilds_to_the_live_rows`
- [tests/test_re0_capture.py](../../../../../../tests/test_re0_capture.py) — direct import
  - `test_migration_252_adds_one_nullable_checked_column_to_a_ledger_table`
- [tests/test_reader_dialogue.py](../../../../../../tests/test_reader_dialogue.py) — direct import
  - `test_golden_path_completes_with_reader_never_invoked`
- [tests/test_reader_progression.py](../../../../../../tests/test_reader_progression.py) — direct import
  - `test_reader_source_refs_preserve_bounded_span_context`
- [tests/test_reader_recap_review_r3.py](../../../../../../tests/test_reader_recap_review_r3.py) — direct import
- [tests/test_reader_reconnect.py](../../../../../../tests/test_reader_reconnect.py) — direct import
  - `test_a_landed_inquiry_check_names_its_model_and_prompt_version`
  - `test_inquiry_question_action_rpc_records_the_self_check`
  - `test_the_quick_check_read_reports_its_durable_jobs_state`
- [tests/test_reader_report.py](../../../../../../tests/test_reader_report.py) — direct import
  - `test_the_passage_quick_check_is_a_model_backed_action_in_the_funnel`
- [tests/test_recall_coverage_interventions.py](../../../../../../tests/test_recall_coverage_interventions.py) — direct import
- [tests/test_rerun_proposals.py](../../../../../../tests/test_rerun_proposals.py) — direct import
  - `test_an_append_resolves_its_brief_and_inherits_the_learners_level`
- [tests/test_reveal_read_identity.py](../../../../../../tests/test_reveal_read_identity.py) — direct import
- [tests/test_ro0_report.py](../../../../../../tests/test_ro0_report.py) — direct import
  - `test_each_row_reports_what_was_written_and_measured_bytes`
- [tests/test_ro1_availability.py](../../../../../../tests/test_ro1_availability.py) — direct import
- [tests/test_ro1_projection.py](../../../../../../tests/test_ro1_projection.py) — direct import
  - `test_availability_moves_no_due_date_or_mastery`
- [tests/test_ro1_self_report.py](../../../../../../tests/test_ro1_self_report.py) — direct import
- [tests/test_ro6_tail_data.py](../../../../../../tests/test_ro6_tail_data.py) — direct import
- [tests/test_robust_completion_gate.py](../../../../../../tests/test_robust_completion_gate.py) — direct import
  - `test_the_upgrade_to_the_fix_does_not_re_decide_a_recorded_episode`
- [tests/test_rofu_weeks.py](../../../../../../tests/test_rofu_weeks.py) — direct import
- [tests/test_rospeed_join.py](../../../../../../tests/test_rospeed_join.py) — direct import
- [tests/test_router_r2a_landing.py](../../../../../../tests/test_router_r2a_landing.py) — direct import
- [tests/test_router_r2bc_landing.py](../../../../../../tests/test_router_r2bc_landing.py) — direct import
  - `test_router_embeddings_and_the_source_backfill_each_answer_to_their_own_guard`
- [tests/test_scheduler.py](../../../../../../tests/test_scheduler.py) — direct import
  - `test_scheduler_scores_due_goal_item`
- [tests/test_secondary_attach.py](../../../../../../tests/test_secondary_attach.py) — direct import
  - `test_load_secondary_writes_nothing_where_load_writes`
- [tests/test_sg_slip_vs_gap.py](../../../../../../tests/test_sg_slip_vs_gap.py) — direct import
- [tests/test_sidecar_append.py](../../../../../../tests/test_sidecar_append.py) — direct import
  - `test_list_source_conflicts_enriches_extraction_ids`
- [tests/test_sidecar_contract.py](../../../../../../tests/test_sidecar_contract.py) — direct import
  - `test_sidecar_get_facet_mastery_shape_on_fixture_vault`
- [tests/test_sidecar_reader.py](../../../../../../tests/test_sidecar_reader.py) — direct import
  - `test_reader_ask_history_rpc_returns_durable_exchanges`
- [tests/test_sim_teach_back.py](../../../../../../tests/test_sim_teach_back.py) — direct import
  - `test_a_split_vault_grades_the_simulated_teach_back_blind`
  - `test_runner_completes_session_with_teach_back_item`
- [tests/test_source_deletion.py](../../../../../../tests/test_source_deletion.py) — direct import
  - `test_delete_keeps_stored_bytes_another_source_still_shares`
- [tests/test_source_set_synthesis.py](../../../../../../tests/test_source_set_synthesis.py) — direct import
  - `test_a_vault_whose_facets_used_to_be_locked_still_bootstraps`
- [tests/test_sqlite_wal_lifecycle.py](../../../../../../tests/test_sqlite_wal_lifecycle.py) — direct import
  - `test_wal_stays_bounded_across_twenty_queue_builds_on_a_fixture_copy`
- [tests/test_surprise_reads_ad_forecast.py](../../../../../../tests/test_surprise_reads_ad_forecast.py) — direct import
  - `test_a_later_regrade_never_enters_an_earlier_forecast`
  - `test_the_diagnosis_receipt_switch_does_not_discard_the_grade_time_forecast`
- [tests/test_synthesis_criterion_dependencies.py](../../../../../../tests/test_synthesis_criterion_dependencies.py) — direct import
  - `test_fix_content_skips_unparseable_items_and_reports_them`
- [tests/test_t6_followup_composition.py](../../../../../../tests/test_t6_followup_composition.py) — direct import
  - `test_pf_caller_prices_a_truncation_retry_at_its_doubled_output_budget`
- [tests/test_te3b_population.py](../../../../../../tests/test_te3b_population.py) — direct import
- [tests/test_teacher_te1_review_fixes.py](../../../../../../tests/test_teacher_te1_review_fixes.py) — direct import
  - `test_r3_f4_unreadable_protection_ends_the_lesson`
- [tests/test_today_surfaces.py](../../../../../../tests/test_today_surfaces.py) — direct import
  - `test_overconfidence_probe_origin_survives_target_selection`
  - `test_overconfidence_probe_records_origin`
  - `test_probe_episode_without_origin_is_null`
- [tests/test_upgrades.py](../../../../../../tests/test_upgrades.py) — direct import
- [tests/test_ux_phase1_finish.py](../../../../../../tests/test_ux_phase1_finish.py) — direct import
- [tests/test_ux_phase1_usability_round1.py](../../../../../../tests/test_ux_phase1_usability_round1.py) — direct import
- [tests/test_version_floor.py](../../../../../../tests/test_version_floor.py) — direct import
- [tests/test_voi_forecasts.py](../../../../../../tests/test_voi_forecasts.py) — direct import
  - `test_followup_outcome_needs_the_frozen_facet_map`
- [tests/test_why_reader.py](../../../../../../tests/test_why_reader.py) — direct import
- [tests/test_why_real_cases.py](../../../../../../tests/test_why_real_cases.py) — direct import
- [tests/test_writer_fence_recovery.py](../../../../../../tests/test_writer_fence_recovery.py) — direct import
- [tests/test_writer_fence_scopes.py](../../../../../../tests/test_writer_fence_scopes.py) — direct import
  - `test_a_repository_opened_for_a_stale_vault_is_refused_after_another_thread_reloaded`
- [tests/ux_phase1_support.py](../../../../../../tests/ux_phase1_support.py) — direct import

## Modification guidance

- Make changes here when the responsibility remains paths within learnloop.vault; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/vault/paths.py](../../../../../../src/learnloop/vault/paths.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
