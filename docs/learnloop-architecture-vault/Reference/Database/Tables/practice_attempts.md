---
title: "practice_attempts"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite practice_attempts"
  - "table practice_attempts"
table_name: "practice_attempts"
table_role: "raw_ledger"
functionality_status: "active"
domain_family: "attempts-and-measurement"
introduced_in: "001_initial.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/001_initial.sql"
  - "src/learnloop/adaptive_difficulty/column_classes.py"
  - "src/learnloop/adaptive_difficulty/data_check.py"
  - "src/learnloop/adaptive_difficulty/history_card.py"
  - "src/learnloop/adaptive_difficulty/material_view.py"
  - "src/learnloop/adaptive_difficulty/protected_tables.py"
  - "src/learnloop/adaptive_difficulty/scoring.py"
  - "src/learnloop/adaptive_difficulty/surprise_forecast.py"
  - "src/learnloop/algorithm_versions.py"
  - "src/learnloop/attempts/attempt_trace.py"
  - "src/learnloop/attempts/attempts.py"
  - "src/learnloop/attempts/calibration_streams.py"
  - "src/learnloop/attempts/clarification.py"
  - "src/learnloop/attempts/coldness_receipt.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/raw-ledger"
  - "learnloop/status/active"
  - "learnloop/domain/attempts-and-measurement"
---

# `practice_attempts`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Stores the authoritative learner-attempt ledger used by grading, replay, diagnosis, and scheduling. It supplies replay-stable input rather than a disposable cache. Rows bind `practice_item_id`, `learning_object_id`, `session_id`, making the operational relationship explicit. ^table-purpose

It belongs to the **attempts and measurement** navigation family. The family context lives in [[Database Catalog#Attempts And Measurement]]. Its persistence behavior follows [[Table Roles#Raw Ledger]].

## Persistence and lifecycle contract

- **Role:** `raw_ledger` — Authoritative replay input or mixed authoritative state. The rebuild umbrella preserves it.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/001_initial.sql`.
- **Schema touched by:** `001_initial.sql`, `004_allow_open_text_attempt_type.sql`, `005_attempt_feedback_metadata.sql`, `006_ai_provider_metadata.sql`, `007_recall_coverage_interventions.sql`, `008_ability_transition_events.sql`, `010_scheduler_training_logs.sql`, `011_training_dataset_logging.sql`, `012_facet_diagnostic_state.sql`, `017_followup_ratings.sql`, `018_exam_evidence_attempt_type.sql`, `020_teach_back_attempt_type.sql`, `021_primed_attempts.sql`, `022_exam_attempt_type.sql`, `028_probe_episodes.sql`, `031_block_end_and_longform.sql`, `053_attempt_submission_idempotency.sql`, `058_remediation_episodes.sql`, `111_deterministic_grading_source.sql`, `139_certification_cold_probes.sql`, `141_conjunctive_instruments.sql`, `142_grading_clarifications.sql`, `143_instrument_classes.sql`, `144_diagnostic_augmentation.sql`, `151_cold_measurement_opportunities.sql`, `153_variable_rubric_scales.sql`, `159_attempt_completion_work.sql`, `161_collection_contract.sql`, `162_false_remediation_adjudications.sql`, `164_item_snapshots_and_adjudication_fk.sql`, `170_blind_grading_diagnosis_split.sql`, `172_placement_assumptions.sql`, `176_recurrence_groups.sql`, `178_stuck_prompt.sql`, `181_router_decisions.sql`, `182_learner_text_gaps.sql`, `186_route_check_clarification_trigger.sql`, `188_source_exercise_imports.sql`, `201_followup_value_decisions.sql`, `202_router_staged_frame.sql`, `207_workbench.sql`, `208_learner_text_source_kinds.sql`, `210_help_assists.sql`, `212_hint_feedback_source_kind.sql`, `213_adaptive_difficulty_receipts.sql`, `231_learner_note_source_kind.sql`, `232_help_assist_figures.sql`, `234_teacher_lessons.sql`, `241_followup_generate_serve.sql`, `244_availability_time.sql`, `248_teacher_te2_sources.sql`, `250_help_assists_phone_surface.sql`, `252_attempt_active_seconds.sql`, `261_attempt_application_order.sql`, `263_attempt_lifecycle_inputs.sql`, `266_reader_workbench_pads.sql`, `274_attempt_grade_curves.sql`, `275_writer_fence.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `id` | `TEXT` | no | — | PRIMARY KEY | Stored value |
| `practice_item_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `learning_object_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `subject` | `TEXT` | no | — | — | Stored value |
| `concept` | `TEXT` | no | — | — | Stored value |
| `practice_mode` | `TEXT` | yes | — | — | Stored value |
| `attempt_type` | `TEXT` | yes | — | — | Stored value |
| `learner_answer_md` | `TEXT` | no | — | — | Stored value |
| `evidence_facets_json` | `TEXT` | no | — | — | JSON-encoded structured payload |
| `evidence_weights_json` | `TEXT` | no | — | — | JSON-encoded structured payload |
| `rubric_score` | `INTEGER` | no | — | — | Stored value |
| `correctness` | `REAL` | no | — | — | Stored value |
| `confidence` | `INTEGER` | no | — | — | Stored value |
| `latency_seconds` | `INTEGER` | no | — | — | Stored value |
| `hints_used` | `INTEGER` | yes | `0` | — | Stored value |
| `error_type` | `TEXT` | no | — | — | Stored value |
| `grader_confidence` | `REAL` | no | — | — | Stored value |
| `manual_review` | `INTEGER` | yes | `0` | — | Stored value |
| `manual_review_reason` | `TEXT` | no | — | — | Stored value |
| `created_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |
| `updated_at` | `TEXT` | no | — | — | Timestamp (ISO-8601 UTC text) |
| `session_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `scheduler_slate_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `scheduler_candidate_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `primed` | `INTEGER` | yes | `0` | — | Stored value |
| `probe_presentation_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `answer_confidence` | `INTEGER` | no | — | — | Stored value |
| `submission_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `declared_dont_know` | `INTEGER` | yes | `0` | — | Stored value |
| `collection_version` | `TEXT` | yes | `'legacy-unversioned'` | — | Stored value |
| `entry_surface` | `TEXT` | yes | `'unknown'` | — | Stored value |
| `evidence_origin` | `TEXT` | yes | `'unknown'` | — | Stored value |
| `declared_stuck` | `INTEGER` | yes | `0` | — | Stored value |
| `reference_status` | `TEXT` | yes | `'not_applicable'` | — | Stored value |
| `plan_presentation_id` | `TEXT` | no | — | FK → [[Reference/Database/Tables/plan_presentations\|plan_presentations.id]] | Stored value |
| `difficulty_rating` | `TEXT` | no | — | — | Stored value |
| `first_hint_progress` | `TEXT` | no | — | — | Stored value |
| `received_at` | `TEXT` | no | — | — | Timestamp (ISO-8601 UTC text) |
| `received_at_source` | `TEXT` | no | — | — | Stored value |
| `active_seconds` | `INTEGER` | no | — | — | Stored value |

## Relationships and access paths

Declared SQLite foreign keys:

- `plan_presentation_id` → [[Reference/Database/Tables/plan_presentations|`plan_presentations.id`]]; on delete `NO ACTION`, on update `NO ACTION`.

Indexes and uniqueness:

- `practice_attempts_plan_presentation` on `plan_presentation_id` (unique).
- `idx_practice_attempts_item_created` on `practice_item_id`, `created_at`, `id`.
- `idx_practice_attempts_created` on `created_at`, `id`.
- `idx_practice_attempts_submission_id` on `submission_id` (unique).
- `idx_attempts_probe_presentation` on `probe_presentation_id` (unique).
- `idx_attempts_item_time` on `practice_item_id`, `created_at`.
- `idx_attempts_lo_time` on `learning_object_id`, `created_at`.
- `sqlite_autoindex_practice_attempts_1` on `id` (unique).

Database triggers:

- `writer_fence_practice_attempts_insert` — schema-enforced lifecycle or immutability constraint.

## Who calls it

### Repository access surface

- `Repository._insert_learning_outcome_labels()`
- `Repository._insert_practice_attempt()`
- `Repository._link_attempt_to_scheduler_candidate()`
- `Repository._projected_causal_candidates()`
- `Repository.answer_confidence_presence()`
- `Repository.answer_grade_records()`
- `Repository.attempt_count()`
- `Repository.attempt_count_for_learning_objects()`
- `Repository.attempt_innovation_samples()`
- `Repository.attempt_of_type_on_date()`
- `Repository.attempt_regrade_marker()`
- `Repository.attempted_practice_item_ids()`
- `Repository.attempts_pending_clarification_review()`
- `Repository.attempts_with_feedback_shown_between()`
- `Repository.calibration_duel_pairs()`
- `Repository.chosen_candidate_outcomes()`
- `Repository.clean_attempt_ids_since()`
- `Repository.count_attempts_with_error_type()`
- `Repository.count_clean_attempts_since()`
- `Repository.daily_qualifying_attempt_counts_for_learning_objects()`
- `Repository.fetch_practice_attempt()`
- `Repository.find_attempt_id_by_evidence_agent_run()`
- `Repository.find_record()`
- `Repository.first_live_observation_by_attempt_type()`
- `Repository.followup_source_attempt()`
- `Repository.insert_blind_grade_record()`
- `Repository.is_score_only_exam_import()`
- `Repository.item_attempt_history()`
- `Repository.learning_object_ids_with_attempts()`
- `Repository.list_all_attempts()`
- `Repository.list_attempt_history()`
- `Repository.list_attempts_by_learning_object()`
- `Repository.list_recent_attempts_by_learning_objects()`
- `Repository.list_recent_attempts_by_practice_item()`
- `Repository.live_diagnosis_jobs_for_session()`
- `Repository.median_attempt_latency_seconds()`
- `Repository.most_recent_ended_at()`
- `Repository.ordinary_practice_attempt_count()`
- `Repository.pending_followup_practice_items()`
- `Repository.pending_live_diagnoses_for_session()`
- `Repository.pending_self_grade_regrade_attempts()`
- `Repository.practice_attempt_by_submission_id()`
- `Repository.practice_attempt_outcomes_for_items()`
- `Repository.practice_attempts_between()`
- `Repository.practice_attempts_for_items_before()`
- `Repository.prediction_interval_rows()`
- `Repository.primed_attempt_exists_for_learning_object()`
- `Repository.probe_observations_for_episode()`
- `Repository.qualifying_probe_observation_attempt_ids()`
- `Repository.qualifying_probe_observation_count_for_session()`
- `Repository.real_attempt_trace_rows()`
- `Repository.record_deferred_regrade()`
- `Repository.record_false_remediation()`
- `Repository.record_learner_claim_application()`
- `Repository.regrade_epoch_transitions()`
- `Repository.replace_attempt_derived_outcome()`
- `Repository.requested_practice_item_ids()`
- `Repository.reset_learning_object_derived_state()`
- `Repository.retention_label_rows()`
- `Repository.review_session_rows()`
- `Repository.session_attempt_counts()`
- `Repository.session_attempt_rows()`
- `Repository.session_learner_answers()`
- `Repository.submission_offer_answered_elsewhere()`
- `Repository.update_attempt_grade()`

### Direct SQL readers

- `src/learnloop/adaptive_difficulty/data_check.py`
- `src/learnloop/adaptive_difficulty/material_view.py`
- `src/learnloop/adaptive_difficulty/surprise_forecast.py`
- `src/learnloop/attempts/reactions.py`
- `src/learnloop/attempts/reveal_verdict_job.py`
- `src/learnloop/attempts/stuck.py`
- `src/learnloop/capture/report.py`
- `src/learnloop/companion/hunch.py`
- `src/learnloop/confidence_events.py`
- `src/learnloop/content/proposals/method_phrasing.py`
- `src/learnloop/curriculum/knowledge_map_transparency.py`
- `src/learnloop/curriculum/path_v3.py`
- `src/learnloop/daily_plan/adherence/deferrals.py`
- `src/learnloop/daily_plan/adherence/pause_days.py`
- `src/learnloop/daily_plan/adherence/rings.py`
- `src/learnloop/daily_plan/adherence/wrap_up.py`
- `src/learnloop/daily_plan/check_delivery.py`
- `src/learnloop/daily_plan/check_inputs.py`
- `src/learnloop/daily_plan/engine.py`
- `src/learnloop/daily_plan/estimates.py`
- `src/learnloop/daily_plan/measurement.py`
- `src/learnloop/daily_plan/objective_chooser.py`
- `src/learnloop/daily_plan/objective_inputs.py`
- `src/learnloop/daily_plan/router_card.py`
- `src/learnloop/daily_plan/router_chooser.py`
- `src/learnloop/daily_plan/router_retrieval.py`
- `src/learnloop/daily_plan/router_teach_back.py`
- `src/learnloop/db/repositories.py`
- `src/learnloop/db/stores/activity.py`
- `src/learnloop/db/stores/answered_revision.py`
- `src/learnloop/db/stores/assessment_hold.py`
- `src/learnloop/db/stores/attempts.py`
- `src/learnloop/db/stores/causal.py`
- `src/learnloop/db/stores/collection.py`
- `src/learnloop/db/stores/daily_plans.py`
- `src/learnloop/db/stores/diagnoses.py`
- `src/learnloop/db/stores/evidence_submissions.py`
- `src/learnloop/db/stores/help_assists.py`
- `src/learnloop/db/stores/hypothesis_marks.py`
- `src/learnloop/db/stores/intent_reads.py`
- `src/learnloop/db/stores/legacy_captures.py`
- `src/learnloop/db/stores/lessons.py`
- `src/learnloop/db/stores/observation_ledger.py`
- `src/learnloop/db/stores/plan_presentations.py`
- `src/learnloop/db/stores/practice_index.py`
- `src/learnloop/db/stores/practice_state.py`
- `src/learnloop/db/stores/probes.py`
- `src/learnloop/db/stores/remediation.py`
- `src/learnloop/db/stores/router_suggestions.py`
- `src/learnloop/db/stores/session_ownership.py`
- `src/learnloop/db/stores/source_service.py`
- `src/learnloop/db/stores/write_provenance.py`
- `src/learnloop/delayed_checks.py`
- `src/learnloop/diagnosis/claims.py`
- `src/learnloop/diagnosis/forecast_receipts.py`
- `src/learnloop/diagnosis/offline_review/report.py`
- `src/learnloop/diagnosis/offline_review/runner.py`
- `src/learnloop/diagnosis/offline_review/spot_check.py`
- `src/learnloop/diagnosis/probes.py`
- `src/learnloop/diagnosis/quick_check.py`
- `src/learnloop/diagnosis/recurrence/kind.py`
- `src/learnloop/diagnosis/recurrence/report.py`
- `src/learnloop/diagnosis/scoreboard.py`
- `src/learnloop/diagnosis/split/history.py`
- `src/learnloop/diagnosis/split/live.py`
- `src/learnloop/diagnosis/split/prior_analysis.py`
- `src/learnloop/diagnosis/split/reports.py`
- `src/learnloop/diagnosis/voi_stopping.py`
- `src/learnloop/evsi_calibration/forecast_report.py`
- `src/learnloop/evsi_calibration/live_report.py`
- `src/learnloop/field/claim_attempts.py`
- `src/learnloop/field/outcomes.py`
- `src/learnloop/field/probability_states.py`
- `src/learnloop/field/signals.py`
- `src/learnloop/field/workbench_signals.py`
- `src/learnloop/figures/help.py`
- `src/learnloop/figures/learner_state.py`
- `src/learnloop/goals/goal_series.py`
- `src/learnloop/held_grades.py`
- `src/learnloop/hints/map_report.py`
- `src/learnloop/hints/map_seeds.py`
- `src/learnloop/hints/outcome.py`
- `src/learnloop/hints/report.py`
- `src/learnloop/hints/report_adaptive.py`
- `src/learnloop/instructional/exposure.py`
- `src/learnloop/instructional/interventions.py`
- `src/learnloop/instructional/policy.py`
- `src/learnloop/instructional/reader_followups.py`
- `src/learnloop/instructional/valuation.py`
- `src/learnloop/intent/inline_administration.py`
- `src/learnloop/learner/lesson_weight.py`
- `src/learnloop/learner_context.py`
- `src/learnloop/learner_protection.py`
- `src/learnloop/ops/capture_report.py`
- `src/learnloop/ops/contamination/detectors.py`
- `src/learnloop/ops/pf_generation.py`
- `src/learnloop/ops/pf_reports.py`
- `src/learnloop/placement/decisions.py`
- `src/learnloop/placement/report.py`
- `src/learnloop/placement/state.py`
- `src/learnloop/practice_index/retrieval.py`
- `src/learnloop/reader/reader_report.py`
- `src/learnloop/reader/recap.py`
- `src/learnloop/reader_learner_state.py`
- `src/learnloop/recognition/ledger.py`
- `src/learnloop/remote/views.py`
- `src/learnloop/router/outcomes.py`
- `src/learnloop/router_objective/checks.py`
- `src/learnloop/router_objective/combiner_data.py`
- `src/learnloop/router_objective/decision_state.py`
- `src/learnloop/router_objective/goal_read.py`
- `src/learnloop/router_objective/miss_cause.py`
- `src/learnloop/router_objective/offer_report.py`
- `src/learnloop/router_objective/picks.py`
- `src/learnloop/router_objective/preference_report.py`
- `src/learnloop/router_objective/preferences.py`
- `src/learnloop/router_objective/price.py`
- `src/learnloop/router_objective/scores.py`
- `src/learnloop/router_objective/trajectory.py`
- `src/learnloop/scheduling/intent/followup_gate.py`
- `src/learnloop/scheduling/lesson_delayed.py`
- `src/learnloop/scheduling/serving_exclusions.py`
- `src/learnloop/scheduling/unresolved_cost.py`
- `src/learnloop/source_retrieval/deliverable_path.py`
- `src/learnloop/substrate/data_quality.py`
- `src/learnloop/substrate/intervention_outcomes.py`
- `src/learnloop/substrate/rebuild_orchestrator.py`
- `src/learnloop/teacher/actions.py`
- `src/learnloop/teacher/brief.py`
- `src/learnloop/teacher/cold_report.py`
- `src/learnloop/teacher/diagnosed_sources.py`
- `src/learnloop/teacher/lesson_reply_report.py`
- `src/learnloop/teacher/report.py`
- `src/learnloop/teacher/service.py`
- `src/learnloop/why/outcomes_now.py`
- `src/learnloop/workbench/compare_methods.py`
- `src/learnloop/workbench/help_outcomes.py`
- `src/learnloop_sidecar/handlers/daily_plan.py`
- `src/learnloop_sidecar/handlers/figures.py`
- `src/learnloop_sidecar/handlers/goals.py`
- `src/learnloop_sidecar/handlers/sessions.py`
- `src/learnloop_sidecar/lesson_reply_line.py`

### Direct SQL writers

- `src/learnloop/db/repositories.py`
- `src/learnloop/db/stores/attempts.py`
- `src/learnloop/db/stores/source_service.py`

### Upstream callers of the repository access surface

- `src/learnloop/attempts/attempt_trace.py`
- `src/learnloop/attempts/attempts.py`
- `src/learnloop/attempts/calibration_streams.py`
- `src/learnloop/attempts/clarification.py`
- `src/learnloop/attempts/coldness_receipt.py`
- `src/learnloop/attempts/grade_resolution.py`
- `src/learnloop/attempts/grading.py`
- `src/learnloop/attempts/measurement_corrections.py`
- `src/learnloop/attempts/post_attempt.py`
- `src/learnloop/attempts/regrade.py`
- `src/learnloop/attempts/reveal_verdict_job.py`
- `src/learnloop/capture/jobs.py`
- `src/learnloop/cli/ai_compare.py`
- `src/learnloop/cli/app.py`
- `src/learnloop/cli/data.py`
- `src/learnloop/cli/grading.py`
- `src/learnloop/content/authoring/contract_commissioning.py`
- `src/learnloop/content/authoring/laddered_stems.py`
- `src/learnloop/content/authoring/persona_realism.py`
- `src/learnloop/content/proposals/proposals.py`

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/ad1_codex_rereview_fixes_helpers.py`
- `tests/ad1_migration_helpers.py`
- `tests/ad23_contract_helpers.py`
- `tests/ad_denial_log_helpers.py`
- `tests/ad_guard_helpers.py`
- `tests/ad_guard_offer_receipts_helpers.py`
- `tests/approach_map_fakes.py`
- `tests/assumed_known_helpers.py`
- `tests/attempt_facts_helpers.py`
- `tests/check_credit_report_helpers.py`
- `tests/claim_card_helpers.py`
- `tests/daily_plan_fakes.py`
- `tests/data_capture_a2_measurement_helpers.py`
- `tests/data_capture_a3_time_metric_helpers.py`
- `tests/diagnosis_input_provenance_helpers.py`
- `tests/due_queue_helpers.py`
- `tests/figure_fixtures.py`
- `tests/figures_help_helpers.py`
- `tests/followup_router_helpers.py`
- `tests/help_outcomes_helpers.py`

Always include `tests/test_migrations.py` and `tests/test_table_roles.py` when changing its schema or role. DERIVED-table changes also require `tests/test_rebuild_orchestrator.py` and `tests/test_shadow_rebuild.py`.

## Extension and modification guidance

1. Put schema evolution in a new numbered file under `migrations/`; never edit the meaning of an already-applied migration for existing vaults.
2. Update `src/learnloop/db/table_roles.py` in the same change. A new table without a role fails the migration-head registry test.
3. Keep SQL access at the repository/store boundary; put policy in the domain callers listed above.
4. Preserve append-only triggers and historical rows. Do not infer that an empty fixture table is safe to drop.

## Live schema DDL

> [!tip] Why keep the DDL here?
> It captures CHECK constraints and defaults that a column summary can hide. The migration files remain authoritative.

```sql
CREATE TABLE "practice_attempts" (
  id TEXT PRIMARY KEY,
  practice_item_id TEXT NOT NULL,
  learning_object_id TEXT NOT NULL,
  subject TEXT,
  concept TEXT,
  practice_mode TEXT NOT NULL,
  attempt_type TEXT NOT NULL CHECK (
    attempt_type IN (
      'independent_attempt',
      'hinted_attempt',
      'dont_know',
      'diagnostic_probe',
      'guided_walkthrough',
      'reconstruction_after_walkthrough',
      'skip',
      'self_report',
      'open_text',
      'exam_evidence',
      'teach_back',
      'exam_attempt'
    )
  ),
  learner_answer_md TEXT,
  evidence_facets_json TEXT,
  evidence_weights_json TEXT,
  rubric_score INTEGER CHECK (rubric_score IS NULL OR rubric_score >= 0),
  correctness REAL CHECK (correctness IS NULL OR (correctness >= 0.0 AND correctness <= 1.0)),
  confidence INTEGER CHECK (confidence IS NULL OR confidence BETWEEN 1 AND 5),
  latency_seconds INTEGER CHECK (latency_seconds IS NULL OR latency_seconds >= 0),
  hints_used INTEGER NOT NULL DEFAULT 0 CHECK (hints_used >= 0),
  error_type TEXT,
  grader_confidence REAL CHECK (
    grader_confidence IS NULL OR (grader_confidence >= 0.0 AND grader_confidence <= 1.0)
  ),
  manual_review INTEGER NOT NULL DEFAULT 0 CHECK (manual_review IN (0, 1)),
  manual_review_reason TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT,
  session_id TEXT,
  scheduler_slate_id TEXT,
  scheduler_candidate_id TEXT,
  primed INTEGER NOT NULL DEFAULT 0,
  probe_presentation_id TEXT,
  answer_confidence INTEGER,
  submission_id TEXT,
  declared_dont_know INTEGER NOT NULL DEFAULT 0
, collection_version TEXT NOT NULL DEFAULT 'legacy-unversioned', entry_surface TEXT NOT NULL DEFAULT 'unknown', evidence_origin TEXT NOT NULL DEFAULT 'unknown', declared_stuck INTEGER NOT NULL DEFAULT 0
  CHECK (declared_stuck IN (0, 1)), reference_status TEXT NOT NULL DEFAULT 'not_applicable'
  CHECK (reference_status IN ('not_applicable', 'verified', 'unverified')), plan_presentation_id TEXT REFERENCES plan_presentations(id), difficulty_rating TEXT
  CHECK (difficulty_rating IS NULL OR difficulty_rating IN ('easy', 'about_right', 'hard')), first_hint_progress TEXT
  CHECK (first_hint_progress IS NULL OR first_hint_progress IN ('no_draft', 'draft_started')), received_at TEXT, received_at_source TEXT
  CHECK (received_at_source IS NULL OR received_at_source IN ('recorded', 'inferred')), active_seconds INTEGER
  CHECK (active_seconds IS NULL OR active_seconds >= 0));
```

## Related notes

- [[Database Catalog#Attempts And Measurement|Sibling tables in this family]]
- [[Table Roles#Raw Ledger|raw_ledger policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
