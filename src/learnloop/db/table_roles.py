"""Persistent-table roles for migration-head ``state.sqlite``.

The registry is deliberately explicit.  A schema migration which adds or
removes a user table must make the corresponding policy decision here; table
names are not classified by naming convention.

``RAW_LEDGER`` includes authoritative authored definitions, captured
provider/source output, measured calibration artifacts, and authoritative
state whose only replay input is co-located in the same row.  Those rows are
inputs to later computation and must never be cleared by the rebuild umbrella.
``RECEIPT`` is reserved for historical audit/decision artifacts, while mutable
queues, sessions, leases, and other in-flight lifecycle state are
``WORKFLOW``, as is live overwritten state that rebuild must not clear
wholesale (``practice_item_state``).  Only state intended to be cleared and recomputed is
``DERIVED``.  ``COMPAT`` tables are frozen legacy or abandoned seams retained
for existing vaults.
"""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType


class TableRole(str, Enum):
    """The rebuild policy for one persistent user table."""

    RAW_LEDGER = "raw_ledger"
    DERIVED = "derived"
    RECEIPT = "receipt"
    WORKFLOW = "workflow"
    COMPAT = "compat"


# Rebuild roles do not expand the collection contract. Keep locked hypothesis
# sets out of the dataset's JSONL inventory and adjudication evidence, and a
# lesson's sealed delayed checks (teacher TE6): their questions travel with the
# database (a backup or the export's snapshot keeps them) but are never rendered.
# Likewise the lesson outbox (lesson steps LS3, §5.1): the learner's unsent and
# returned words travel with the database, never in the JSONL. A lesson's
# boundary debts are workflow state no consumer interprets: listed here as well
# as WORKFLOW, so no later capture list can export them by accident.
CAPTURE_EXCLUDED_TABLES = frozenset({"hypothesis_sets", "lesson_boundary_debts", "lesson_delayed_sealed",
                                     "lesson_inputs"})


# Keep this list alphabetical so schema diffs and review are mechanical.  An
# item list (rather than a dict literal) lets us reject an accidental duplicate
# instead of silently keeping the last declaration.
_TABLE_ROLE_ITEMS: tuple[tuple[str, TableRole], ...] = (
    ("ability_transition_events", TableRole.DERIVED),
    # Adaptive difficulty AD2+AD3 (migration 214; spec §5.6, §11.2): the AD
    # replayer's per-attempt trace in both views; cleared and rebuilt with zero
    # model calls.
    ("ad_attempt_trace", TableRole.DERIVED),
    # Adaptive difficulty AD2+AD3 (migration 214; spec §7.4): a landed
    # commission's re-forecast, append-only by trigger.
    ("ad_commission_results", TableRole.RECEIPT),
    # Adaptive difficulty AD2+AD3 (migration 214; spec §5.10 "As of"): each
    # adopted coupling version per subject, append-only. Replay reads which
    # relatedness proposal applies to the whole history from it.
    ("ad_coupling_versions", TableRole.RECEIPT),
    # Adaptive difficulty AD2+AD3 (migration 214; spec §5.12, D21): the
    # Reader's randomized dose offers and their uptake, append-only; the
    # draw's propensities are replay and report inputs.
    ("ad_dose_offers", TableRole.RAW_LEDGER),
    # Adaptive difficulty AD1 (migration 213; spec §5.11, D20, D22): reading
    # and other learning opportunities frozen per (opportunity, LO), authority
    # class salience_only, append-only by trigger. Nothing reads them until the
    # AD2+AD3 firewall carve-out; replay never writes or clears them.
    ("ad_reading_opportunities", TableRole.RECEIPT),
    # Adaptive difficulty AD2+AD3 (migration 214; spec §5.10): one row per
    # relatedness proposal run (the units it covered and the judgment_ledger
    # rows it appended), append-only.
    ("ad_relatedness_runs", TableRole.RECEIPT),
    # Adaptive difficulty AD2+AD3 (migration 214; spec §6.1, A7): every serve
    # and commission draw with its support, scores, exact propensities and
    # seed, written before the item is served; append-only by trigger.
    ("ad_selections", TableRole.RAW_LEDGER),
    # Adaptive difficulty AD2+AD3 (migration 214; spec §5.6, §11.2): the AD
    # replayer's current posterior per view; cleared and rebuilt with zero
    # model calls.
    ("ad_state", TableRole.DERIVED),
    # WB3 (migration 277): explicit Pause / Rest Day events preserving streak continuity honestly (append-only).
    ("adherence_pause_days", TableRole.RAW_LEDGER),
    ("activity_administrations", TableRole.RAW_LEDGER),
    ("activity_card_authoring", TableRole.RAW_LEDGER),
    # The scheduling head and its only historical review stream are co-located
    # in projection_head_json.  Until that stream has its own ledger this is
    # authoritative captured state, not a clearable projection.
    ("activity_card_state", TableRole.RAW_LEDGER),
    ("activity_card_versions", TableRole.RAW_LEDGER),
    ("activity_cards", TableRole.RAW_LEDGER),
    ("activity_exposure_events", TableRole.RAW_LEDGER),
    ("activity_families", TableRole.RAW_LEDGER),
    ("activity_family_authoring", TableRole.RAW_LEDGER),
    ("activity_family_versions", TableRole.RAW_LEDGER),
    ("activity_observations", TableRole.RAW_LEDGER),
    ("activity_pattern_versions", TableRole.RAW_LEDGER),
    ("activity_patterns", TableRole.RAW_LEDGER),
    ("activity_surface_authoring", TableRole.RAW_LEDGER),
    ("activity_surface_lifecycle_events", TableRole.RECEIPT),
    ("activity_surface_reservations", TableRole.WORKFLOW),
    ("activity_surfaces", TableRole.RAW_LEDGER),
    ("agent_runs", TableRole.RECEIPT),
    ("apply_intents", TableRole.WORKFLOW),
    # Adaptive hints H1: approach maps (migration 211), one immutable row per
    # map version. Paid output: never cleared, rebuilt or regenerated; replay
    # never reads it (G-H10).
    ("approach_maps", TableRole.WORKFLOW),
    ("assessment_contract_versions", TableRole.RAW_LEDGER),
    # Slice 1 M2: the validated diagnosis ledger (append-only; re-diagnosis
    # supersedes). Replay reads it and never calls the diagnoser (S7).
    ("attempt_diagnoses", TableRole.RAW_LEDGER),
    ("attempt_grade_curves", TableRole.RAW_LEDGER),
    # mvp-0.65 (migration 261): the order attempts were applied in, one row per
    # attempt, reserved inside apply_attempt's transaction or ranked by the
    # upgrade. Replay folds by it and never writes it.
    ("attempt_application_order", TableRole.RAW_LEDGER),
    # mvp-0.66 (migration 263): the required facet set each attempt's grade
    # application read, captured in the attempt's transaction or reconstructed
    # once by the upgrade. Replay reads it and never writes it.
    ("attempt_lifecycle_inputs", TableRole.RAW_LEDGER),
    ("attempt_completion_work", TableRole.WORKFLOW),
    # Carries immutable diagnosis/firewall receipts and recorded priming inputs
    # alongside the replay trace.  There is no external lossless source for the
    # receipt portion, so the table is an authoritative attempt artifact.
    ("attempt_debug_payloads", TableRole.RAW_LEDGER),
    ("attempt_feedback_metadata", TableRole.RAW_LEDGER),
    # WB3 (migration 277): 1-tap metacognitive friction chips (parroting / fuzzy_why / wall_of_text / already_solid);
    # tier-2 LLM context only, never numeric FSRS or blind grader.
    ("attempt_reactions", TableRole.RAW_LEDGER),
    ("attempt_submission_receipts", TableRole.RECEIPT),
    ("attempt_surprise", TableRole.DERIVED),
    ("attention_block_events", TableRole.RECEIPT),
    ("attention_blocks", TableRole.WORKFLOW),
    # Slice 1 M2: the validated learner-blind grade a diagnosis reads.
    ("blind_grade_records", TableRole.RAW_LEDGER),
    ("calibration_stream_samples", TableRole.RAW_LEDGER),
    ("canonical_mapping_proposals", TableRole.WORKFLOW),
    ("capability_aliases", TableRole.RAW_LEDGER),
    ("capability_residual_state", TableRole.DERIVED),
    ("capture_inbox", TableRole.RAW_LEDGER),
    ("capture_routes", TableRole.WORKFLOW),
    ("card_lineage_edges", TableRole.RAW_LEDGER),
    ("card_lineages", TableRole.RAW_LEDGER),
    # Reader workbench v2 scratchpads (migration 266; spec §10.12, §15.1): a question the learner
    # carries, with its latest label (WORKFLOW), and every carry, surfacing and label as an event
    # (append-only by trigger).
    ("carried_question_events", TableRole.RAW_LEDGER),
    ("carried_questions", TableRole.WORKFLOW),
    ("causal_activity_classification_events", TableRole.RAW_LEDGER),
    ("causal_attribution_reports", TableRole.RECEIPT),
    ("causal_blind_prediction_bundles", TableRole.RECEIPT),
    ("causal_cold_outcomes", TableRole.RAW_LEDGER),
    ("causal_cold_verifications", TableRole.RAW_LEDGER),
    ("causal_discriminating_observations", TableRole.RAW_LEDGER),
    ("causal_hypotheses", TableRole.RAW_LEDGER),
    ("causal_machine_checks", TableRole.RECEIPT),
    ("causal_mechanism_taxonomy_assignments", TableRole.RAW_LEDGER),
    ("causal_mechanism_taxonomy_retirements", TableRole.RAW_LEDGER),
    ("causal_mechanism_taxonomy_versions", TableRole.RAW_LEDGER),
    ("causal_probe_candidate_events", TableRole.RECEIPT),
    ("causal_probe_candidates", TableRole.WORKFLOW),
    ("causal_probe_decision_receipts", TableRole.RECEIPT),
    ("causal_probe_preference_events", TableRole.RAW_LEDGER),
    ("causal_repair_class_definitions", TableRole.RAW_LEDGER),
    ("causal_shadow_selection_receipts", TableRole.RECEIPT),
    ("certification_cold_probe_outcomes", TableRole.RAW_LEDGER),
    ("change_batches", TableRole.WORKFLOW),
    ("cold_measurement_opportunities", TableRole.RECEIPT),
    ("cold_measurement_opportunity_decisions", TableRole.RECEIPT),
    # Migration 284: each cold submission a grading door decided before grading (admitted or refused, with the reveal
    # rows its decision saw), and the one terminal disposition of each (the attempt recorded, or the refusal at
    # application written after its rollback, with the reveal rows committed meanwhile). Append-only audit no rule
    # reads; written by live doors only, never by replay, so neither has a replayer. Exported: ids, hashes and
    # reasons, no learner words.
    ("cold_submission_admissions", TableRole.RECEIPT),
    ("cold_submission_dispositions", TableRole.RECEIPT),
    ("coldness_receipts", TableRole.RECEIPT),
    ("commitment_arc_events", TableRole.RECEIPT),
    ("commitment_arc_versions", TableRole.RAW_LEDGER),
    ("commitment_arcs", TableRole.RAW_LEDGER),
    ("commitment_events", TableRole.RECEIPT),
    ("commitment_target_versions", TableRole.RAW_LEDGER),
    ("commitment_versions", TableRole.RAW_LEDGER),
    ("commitments", TableRole.RAW_LEDGER),
    # Reader workbench v2 (migration 262; spec §8.5, §15.1): where a tutor exchange was asked
    # (desk, surface, pad blocks), append-only by trigger. An exchange asked before desks has no row.
    ("companion_exchange_context", TableRole.RAW_LEDGER),
    ("composed_selector_telemetry_horizons", TableRole.WORKFLOW),
    ("concept_animations", TableRole.RAW_LEDGER),
    ("content_events", TableRole.RAW_LEDGER),
    ("contrast_pair_servings", TableRole.RECEIPT),
    ("controller_candidates", TableRole.WORKFLOW),
    ("controller_decisions", TableRole.RECEIPT),
    ("controller_ownership", TableRole.WORKFLOW),
    ("controller_ownership_events", TableRole.RECEIPT),
    ("controller_shadow_predictions", TableRole.RECEIPT),
    ("controller_snapshots", TableRole.RECEIPT),
    # Daily-loop DL1: the finite daily plan (workflow state; its block
    # decisions are attention_block_events receipts). Replay never reads it.
    ("daily_plans", TableRole.WORKFLOW),
    ("decision_features", TableRole.RECEIPT),
    # Refactor B1 (migration 253, ADR-017): why x and not y. Append-only; no rebuild,
    # replay or upgrade path reads or clears it (tests/test_provenance.py).
    ("decision_records", TableRole.RECEIPT),
    # Data capture A2 (migration 240): the objective frozen before a decision's
    # draw, and the states of the check that measures it (append-only).
    ("decision_measurement_events", TableRole.RECEIPT),
    # FG1 (migration 241): the durable follow-up workflow and its generation queue;
    # its moves, the single-use identity and burn ledger, and the router bindings.
    ("followup_generation_jobs", TableRole.WORKFLOW),
    ("followup_workflow_events", TableRole.RECEIPT),
    ("followup_workflows", TableRole.WORKFLOW),
    ("generated_probe_burns", TableRole.RAW_LEDGER),
    ("generated_probe_items", TableRole.RAW_LEDGER),
    ("router_decision_bindings", TableRole.RECEIPT),
    # FG1c (migration 242, spec §7; spec_router_objective_v1 §4 row 6): each display of a list of
    # possible causes, the later receipt when its probe was answered, and the learner's raw marks.
    ("hypothesis_exposure_probe_links", TableRole.RECEIPT),
    ("hypothesis_list_exposures", TableRole.RECEIPT),
    ("hypothesis_marks", TableRole.RAW_LEDGER),
    ("decision_objectives", TableRole.RECEIPT),
    # Router objective RO0 (migration 243; spec_router_objective_v1 §4): session availability and
    # end reasons, what the router believed at each decision, and goals' lifecycle seen at load.
    # Immutable, written behind [router_objective] receipts; replay and rebuild never touch them.
    ("session_receipts", TableRole.RECEIPT),
    ("decision_state_receipts", TableRole.RECEIPT),
    ("goal_lifecycle_events", TableRole.RECEIPT),
    ("reading_exposure_receipts", TableRole.RECEIPT),
    # WB3 (migration 277): Timeful multi-pass Reading Path state & Pass-1 pre-questions.
    ("reading_path_section_passes", TableRole.WORKFLOW),
    # Router objective RO2 (migration 245; spec_router_objective_v1 §6.3): the seeded draw of the
    # lower rung asked beside H3 per presentation, with its propensity and what each frozen card
    # holds. Immutable, written in the serve transaction; replay and rebuild never touch it.
    ("ad_history_forecast_draws", TableRole.RECEIPT),
    # Router objective RO4 (migration 246; spec_router_objective_v1 §8.8): one immutable trace per
    # decision (each sensor, the objective's terms, both policies, the mix, the evaluation's frozen
    # uses, the versions), written with the decision; replay and rebuild never touch it.
    ("router_objective_traces", TableRole.RECEIPT),
    # Deliverable curriculum C0b (migration 228): the learner's scope inputs
    # (their own words, append-only), the resolver's resolutions and the
    # curated path's rows with the learner's verdicts (paid outputs, never
    # re-run on rebuild); display only, replay never reads them.
    ("deliverable_path_sections", TableRole.WORKFLOW),
    ("deliverable_scope_inputs", TableRole.RAW_LEDGER),
    ("deliverable_scope_resolutions", TableRole.WORKFLOW),
    # Reader workbench v2 (migration 262; spec §3.4, §5.1, §15.1): the learner's desks and their
    # windows (views, never evidence; mutable, versioned per desk) and one stored reply per applied
    # write batch (append-only), so a retried batch returns what it returned.
    ("desk_op_receipts", TableRole.RECEIPT),
    ("desk_windows", TableRole.WORKFLOW),
    ("desks", TableRole.WORKFLOW),
    ("depth_edge_instances", TableRole.RAW_LEDGER),
    ("depth_edge_template_versions", TableRole.RAW_LEDGER),
    ("depth_edge_templates", TableRole.RAW_LEDGER),
    ("depth_envelope_versions", TableRole.RAW_LEDGER),
    ("depth_milestone_versions", TableRole.RAW_LEDGER),
    ("depth_policy_versions", TableRole.RAW_LEDGER),
    ("derived_state_rebuilds", TableRole.RECEIPT),
    ("diagnosis_adjudications", TableRole.RAW_LEDGER),
    ("diagnosis_context_receipts", TableRole.RECEIPT),
    # M2 diagnosis-card taps: eval-only learner reports, never evidence.
    ("diagnosis_feedback", TableRole.RAW_LEDGER),
    ("diagnosis_wait_receipts", TableRole.RECEIPT),
    ("diagnosis_would_merge_log", TableRole.RECEIPT),
    ("diagnostic_augmentation_receipts", TableRole.RECEIPT),
    ("diagnostic_eval_cases", TableRole.RAW_LEDGER),
    ("diagnostic_eval_runs", TableRole.RECEIPT),
    ("diagnostic_pack_cards", TableRole.RAW_LEDGER),
    ("diagnostic_pack_events", TableRole.RECEIPT),
    ("diagnostic_pack_pins", TableRole.RAW_LEDGER),
    ("diagnostic_packs", TableRole.RAW_LEDGER),
    ("diagnostic_surface_generation_needs", TableRole.WORKFLOW),
    ("discrimination_profile_matches", TableRole.RECEIPT),
    ("elicitation_events", TableRole.COMPAT),
    # Local contextual retrieval P1a (migration 220): each embedding space a
    # vault has used for source retrieval, its pins, status and canaries
    # (mutable: epoch_drift, retired; preserved across replay).
    ("embedding_spaces", TableRole.WORKFLOW),
    ("embedding_vectors", TableRole.WORKFLOW),
    ("entity_source_links", TableRole.RAW_LEDGER),
    # Q9 (migration 205): each event a regrade re-mints records the ids it
    # replaces, so a belief listing a replaced event stays resolvable.
    # Append-only; replay never reads or clears it.
    ("error_event_lineage", TableRole.RAW_LEDGER),
    # Normalized per-attempt evidence; replay consumes the structured
    # attribution stored here because older grading rows do not contain it.
    ("error_events", TableRole.RAW_LEDGER),
    ("error_hunt_outcomes", TableRole.RECEIPT),
    ("evidence_facet_recall_state", TableRole.COMPAT),
    ("exam_answers", TableRole.RAW_LEDGER),
    ("exam_pool_items", TableRole.WORKFLOW),
    ("exam_predictions", TableRole.RECEIPT),
    ("exam_sessions", TableRole.WORKFLOW),
    ("facet_capability_evidence", TableRole.DERIVED),
    # Paid practice-index dossiers (Slice 2 §5.9): persisted inputs keyed by
    # facet/source revision, model and prompt; never regenerated on rebuild.
    ("facet_dossiers", TableRole.WORKFLOW),
    # Facet identity: each applied merge/absorb and the facets.yaml entries
    # its undo restores (lifecycle state; the verdicts are judgment_ledger's).
    ("facet_identity_actions", TableRole.WORKFLOW),
    ("facet_merges", TableRole.RAW_LEDGER),
    ("facet_outcome_observations", TableRole.DERIVED),
    ("facet_recall_state", TableRole.DERIVED),
    # A Library save's write-ahead intent (lifecycle state; the owner's
    # manual-authority verdicts are judgment_ledger's).
    ("facet_registry_saves", TableRole.WORKFLOW),
    # Per-LO facet uncertainty: the legacy path's, and from the facet-belief
    # successor (mvp-0.59) a canonical vault's too. Learner replay clears and
    # rewrites it LO by LO (``reset_learning_object_derived_state``).
    ("facet_uncertainty", TableRole.DERIVED),
    ("failure_triage_events", TableRole.RECEIPT),
    ("failure_triage_routes", TableRole.RAW_LEDGER),
    ("false_remediation_adjudications", TableRole.RAW_LEDGER),
    ("familiarity_kernel_models", TableRole.RAW_LEDGER),
    # Reader workbench RW5a (migration 216; spec §8.4, W1): a learner's
    # prediction on a figure, its observed readout and the optional "what
    # changed?" text. Formative, never evidence; append-only by trigger (the
    # only update sets explanation_text once). Replay never reads it.
    ("figure_predictions", TableRole.RAW_LEDGER),
    # Reader RW5d P1 (migration 224; spec_reader_show_me_figures_v1 §13.1):
    # what a figure request asked (the learner's words or a tutor's goal, the
    # anchor, the derived policy, the grounding and its find_sources
    # manifest). Append-only by trigger (figure_id is set once); never
    # evidence, and replay never reads it.
    ("figure_requests", TableRole.RAW_LEDGER),
    # Reader RW5d P5 (migration 237; spec_reader_show_me_figures_v1 §13.2b):
    # the prefetch service's decisions (append-only; request_id, input_hash
    # and the outcome set once each) and the ChatGPT plan's usage-limit pauses
    # it observed (append-only). The decision model is recomputed from them at
    # decision time (no DERIVED table, no replayer); never evidence, and replay
    # never reads them.
    ("figure_prefetch_decisions", TableRole.RAW_LEDGER),
    # Reader RW5c P1 (migration 238): a code check of a figure's content, append-only.
    ("figure_source_checks", TableRole.RAW_LEDGER),
    ("plan_usage_pauses", TableRole.RAW_LEDGER),
    ("fitted_parameters", TableRole.RAW_LEDGER),
    ("followup_ratings", TableRole.RAW_LEDGER),
    ("followup_tasks", TableRole.WORKFLOW),
    # mvp-0.21 (migration 201): one immutable receipt per follow-up value
    # decision, keyed per decision with its source-attempt link.
    ("followup_value_decisions", TableRole.RECEIPT),
    # Saved diagnosis forecasts (migration 206; built as 230, a placeholder):
    # one append-only receipt per forecast, written in its decision's
    # transaction before the outcome; resolutions are derived at read time,
    # never replayed.
    ("forecast_receipts", TableRole.RECEIPT),
    ("forecasts", TableRole.WORKFLOW),
    ("goal_contract_drafts", TableRole.WORKFLOW),
    ("goal_contract_heads", TableRole.WORKFLOW),
    ("goal_contract_versions", TableRole.RAW_LEDGER),
    ("golden_path_artifacts", TableRole.RECEIPT),
    ("golden_path_run_events", TableRole.RECEIPT),
    ("golden_path_runs", TableRole.WORKFLOW),
    ("grade_adjudications", TableRole.RAW_LEDGER),
    ("grade_interpretations", TableRole.RAW_LEDGER),
    ("grader_calibration_alphas", TableRole.RAW_LEDGER),
    ("grader_calibration_models", TableRole.RAW_LEDGER),
    ("grading_clarification_responses", TableRole.RAW_LEDGER),
    ("grading_clarifications", TableRole.RAW_LEDGER),
    ("grading_evidence", TableRole.RAW_LEDGER),
    # Adaptive hints H0 (migration 210): every surface's assists (hints,
    # checks, discriminating answers, bridges), shared with the Reader
    # workbench. Never evidence; replay and rebuild never read it (G-H10).
    ("help_assists", TableRole.RAW_LEDGER),
    ("hypothesis_events", TableRole.RAW_LEDGER),
    # Slice 2 T1 (M3): recurrence groups, their review cases and the build
    # state, rebuilt from raw ledgers by the recurrence_groups replayer.
    ("hypothesis_recurrence_groups", TableRole.DERIVED),
    ("hypothesis_recurrence_review", TableRole.DERIVED),
    ("hypothesis_recurrence_state", TableRole.DERIVED),
    ("hypothesis_sets", TableRole.RAW_LEDGER),
    ("ingest_batches", TableRole.WORKFLOW),
    ("ingest_job_dependencies", TableRole.WORKFLOW),
    # What a running ingest job is doing, for a waiting screen (migration 258):
    # its step, counts and the times its streamed output arrived. Workflow, as
    # the job row beside it: operational, never evidence, never rebuilt.
    ("ingest_job_progress", TableRole.WORKFLOW),
    ("ingest_jobs", TableRole.WORKFLOW),
    # Reader workbench v2 pen and ink (migration 267; spec §10.10, §15.1): every ink save and erase
    # (the learner's own strokes, append-only by trigger, never cleared) and each reading of an
    # owner's standing strokes (a paid output kept so the same strokes are never read twice).
    ("ink_strokes", TableRole.RAW_LEDGER),
    ("ink_transcriptions", TableRole.RECEIPT),
    # Canonical sources S0: rendered proposals (append-only facts of what
    # reached the screen; never the activity_exposure_events burn boundary).
    ("instructional_impressions", TableRole.RAW_LEDGER),
    ("interaction_events", TableRole.RAW_LEDGER),
    # Reader workbench RW5a (migration 216; spec §8.5, W9): built figure
    # versions (the declarative spec, its verification, the reuse key). Paid
    # output: never re-run, cleared or replayed on rebuild.
    ("interactive_figures", TableRole.WORKFLOW),
    ("intervention_needs", TableRole.WORKFLOW),
    # A measured calibration artifact which may include provider trials and
    # observed evidence.  The deterministic backfill is not its full source.
    # Slice A Phase 5a (PF-b): deterministic symbolic fingerprints of family
    # items, rebuilt from vault content and persisted skeletons only.
    ("item_deferrals", TableRole.RAW_LEDGER),
    ("item_fingerprints", TableRole.DERIVED),
    # Adaptive difficulty AD1 (migration 213; spec §8.1): the raw requests and
    # responses of the paid outside forecasters (and the feature audit's LLM
    # fallback). Pruned after router.payload_retention_days; the receipts keep
    # the hash and replay never reads it.
    ("item_forecast_payloads", TableRole.WORKFLOW),
    # Adaptive difficulty AD2+AD3 (migration 214; spec §8.3): each valid item
    # forecast receipt joined to its bound attempt and scored; the forecast-score
    # replayer owns it.
    ("item_forecast_scores", TableRole.DERIVED),
    ("item_misconception_discrimination", TableRole.RAW_LEDGER),
    ("item_parameter_state", TableRole.DERIVED),
    # Adaptive difficulty AD1 (migration 213; spec §7.5): the features and
    # signals each presentation of a never-attempted item froze at its serve,
    # append-only by trigger. A later audit or item edit never rewrites them.
    ("item_serve_inputs", TableRole.RECEIPT),
    # Paid LLM-written solution skeletons; never regenerated on rebuild.
    ("item_skeletons", TableRole.WORKFLOW),
    ("judgment_ledger", TableRole.RAW_LEDGER),
    # Slice 2 T1: leases of the shared judge's in-flight pair questions.
    ("judgment_work_claims", TableRole.WORKFLOW),
    ("activity_family_membership_events", TableRole.RAW_LEDGER),
    ("family_proposals", TableRole.WORKFLOW),
    ("family_memory_state", TableRole.DERIVED),
    # Slice A Phase 6 (learner field F2): placement receipts and the quick
    # check's queue state. Never evidence; never cleared by replay.
    ("assumption_decisions", TableRole.RECEIPT),
    ("assumption_returns", TableRole.RECEIPT),
    # Reader workbench RW2d (migration 219): what the predecessor's field
    # derivation and placement rule would have decided where the workbench
    # signals changed a fast-track or quick-check decision. Append-only.
    ("field_signal_receipts", TableRole.RECEIPT),
    ("placement_quick_checks", TableRole.WORKFLOW),
    ("placement_quick_check_items", TableRole.WORKFLOW),
    ("learner_claims", TableRole.RAW_LEDGER),
    # Teacher TE1 (migration 234; spec_teacher_v1 §18.1): the lesson ledger
    # (lessons, their turns and plans: append-only, a lesson closes once), the
    # raw turn text (workflow, as router_decision_payloads), the check and
    # lesson receipts (append-only; replay reads each check's recorded mass),
    # and the learned weight's, the forecast pool's and the tap/hedge
    # recalibration's state with its trace (DERIVED: one replayer,
    # learner.lesson_weight, recomputes them in order from the receipts and
    # the attempt ledger).
    ("lessons", TableRole.RAW_LEDGER),
    ("lesson_turns", TableRole.RAW_LEDGER),
    ("lesson_turn_payloads", TableRole.WORKFLOW),
    ("lesson_plans", TableRole.RAW_LEDGER),
    ("lesson_checks", TableRole.RECEIPT),
    ("lesson_receipts", TableRole.RECEIPT),
    ("lesson_weight_state", TableRole.DERIVED),
    ("lesson_weight_trace", TableRole.DERIVED),
    ("confidence_calibration_state", TableRole.DERIVED),
    # Teacher TE2-log (migration 247; spec_teacher_v1 §11.6, §11.9, §18.1): item 5's
    # logging, behind teacher.episode_log at every version. One row per probe,
    # detour, gap or goal LO (inserted at its opening, its closing fields set
    # once), and the lesson screen's activity intervals (append-only). Ids and
    # numbers only; nothing serving, scheduling, certification or replay reads
    # them, so neither is DERIVED and neither has a replayer.
    ("lesson_episodes", TableRole.RECEIPT),
    ("lesson_activity_intervals", TableRole.RECEIPT),
    # Teacher v2 TE6 (migration 279; spec_teacher_v2 §7.2): each delayed check's commitment (the vault-or-generated
    # draw as the node lands) and what became of it, one append-only row per event. The receipt, the brief and
    # the delivery reader read it; replay never does, so it has no replayer.
    ("lesson_delayed_checks", TableRole.RECEIPT),
    # Teacher v2 TE6 (migration 279): a generated delayed check's content, sealed from its writing until its serve
    # makes it an ordinary item. Written once by the author; no rebuild can recreate a model's question, so it is an
    # input, never derived (a rebuild that cleared it would lose every check not served yet).
    ("lesson_delayed_sealed", TableRole.RAW_LEDGER),
    # Teacher v2 TE8a (spec_teacher_v2 §8.3 D): an open lesson's partial receipt at a desktop boundary, the nodes it
    # finished since its last one and the retention checks committed for them then. Append-only; AD's sweep reads its nodes, and
    # replay never does, so it has no replayer.
    ("lesson_partial_receipts", TableRole.RECEIPT),
    # Teacher v2 TE8a (migration 282): each screen of a partial receipt's generated check, made when it is served (the
    # lesson's latest turn it read, its verdict). Append-only; the serving build reads it, replay never does.
    ("lesson_delayed_screens", TableRole.RECEIPT),
    # Lesson steps LS3 (migration 283; spec_lesson_steps_background_v1 §5.1): the lesson's outbox, one row per input
    # keyed by the client's request id, with its terminal state and text-free tombstones. Transport state: a rebuild
    # never clears it, nothing replays it, and no rule or AD reader reads it.
    ("lesson_inputs", TableRole.WORKFLOW),
    # Migration 284: a desktop boundary that met a running lesson step owes the open lessons' partial receipts; the
    # row is that debt until a waiter, the next admission or the next boundary repays it (with the receipts, in one
    # transaction). Transport state: a rebuild never clears or drains it, nothing replays it, no rule reads it.
    ("lesson_boundary_debts", TableRole.WORKFLOW),
    # Deliverable curriculum C2 (migration 229): snapshots of the learner's
    # notes taken only when linked, and the link decisions (the model's
    # proposals, the learner's links and hides). Learner-voice records, never
    # a source, a generation input or evidence; replay never reads them.
    ("learner_note_links", TableRole.RAW_LEDGER),
    ("learner_notes", TableRole.RAW_LEDGER),
    # Learner-text gaps (implementation_handoffs §4, mvp-0.16): what each
    # learner text was read as and what was done (append-only, paid input
    # never re-asked), the learner's undo taps, the job queue, and the two
    # placement receipts (a sooner check, a created LO's light commitment).
    ("learner_gap_check_advances", TableRole.RECEIPT),
    ("learner_gap_commitments", TableRole.RECEIPT),
    # Reader workbench v2 (migration 262; spec §7.6): the passages each read learner text is tied
    # to, by its source's recipe, with the anchor's quality; cleared and rebuilt by the
    # learner_text_gap_spans replayer from the gap ledger and its sources (zero model calls).
    ("learner_text_gap_spans", TableRole.DERIVED),
    ("learner_text_gap_jobs", TableRole.WORKFLOW),
    ("learner_text_gap_reversals", TableRole.RAW_LEDGER),
    ("learner_text_gaps", TableRole.RAW_LEDGER),
    ("learner_state_beliefs", TableRole.COMPAT),
    ("learning_object_mastery", TableRole.DERIVED),
    # mvp-0.67 (migration 265): the claims each learning object's mastery
    # was first seeded from, captured in the transaction that persisted the
    # row or reconstructed once by the upgrade. Replay seeds from it.
    ("mastery_seed_inputs", TableRole.RAW_LEDGER),
    ("learning_outcome_labels", TableRole.DERIVED),
    # Reader workbench RW4a (migration 209): library questions, their
    # find_sources manifests and organizer lines (paid outputs, never re-run
    # on rebuild; replay never reads them).
    ("library_asks", TableRole.WORKFLOW),
    ("lo_probe_state", TableRole.COMPAT),
    ("maintenance_notices", TableRole.WORKFLOW),
    ("measurement_contract_corrections", TableRole.RAW_LEDGER),
    ("measurement_events", TableRole.RAW_LEDGER),
    ("misconception_candidates", TableRole.WORKFLOW),
    ("misconception_disposition_events", TableRole.RAW_LEDGER),
    ("misconception_transition_events", TableRole.RECEIPT),
    ("misconceptions", TableRole.WORKFLOW),
    ("mobile_devices", TableRole.WORKFLOW),
    ("mobile_jobs", TableRole.WORKFLOW),
    ("mobile_pairing_attempts", TableRole.WORKFLOW),
    ("mobile_pairing_guard", TableRole.WORKFLOW),
    ("mobile_pairings", TableRole.WORKFLOW),
    ("mobile_request_log", TableRole.WORKFLOW),
    ("missing_vocabulary_notes", TableRole.RAW_LEDGER),
    ("model_call_receipts", TableRole.RECEIPT),
    ("model_work_checkpoints", TableRole.WORKFLOW),
    ("notation_mappings", TableRole.RAW_LEDGER),
    ("observation_events", TableRole.RAW_LEDGER),
    ("observation_templates", TableRole.RAW_LEDGER),
    ("outcome_schema_versions", TableRole.RAW_LEDGER),
    ("outcome_schemas", TableRole.RAW_LEDGER),
    ("p2_ladder_policies", TableRole.RAW_LEDGER),
    ("p2_ladder_stages", TableRole.RAW_LEDGER),
    # Reader workbench v2 (migration 262; spec §10, §15.1): a pad's metadata (WORKFLOW), every
    # version of every block and every block-to-passage link event (append-only by trigger: the
    # learner's own writing, never cleared), and one stored reply per applied pad batch.
    ("pad_block_anchors", TableRole.RAW_LEDGER),
    # Migration 266 (spec §10.6, §10.9): each explicit submission of a block version as an attempt
    # or a teach-back (append-only by trigger), and each connection LearnLoop suggested for a
    # committed block version (a receipt, append-only by trigger).
    ("pad_block_submissions", TableRole.RAW_LEDGER),
    # WB3 (migration 277): synced / transcluded block references across Desks and /lens workflows.
    ("pad_block_syncs", TableRole.WORKFLOW),
    ("pad_block_versions", TableRole.RAW_LEDGER),
    ("pad_lenses", TableRole.WORKFLOW),
    ("pad_op_receipts", TableRole.RECEIPT),
    ("pad_proposals", TableRole.RECEIPT),
    ("pads", TableRole.WORKFLOW),
    ("parameter_bind_events", TableRole.RECEIPT),
    # Effective values are projectable, but promotions, lifecycle decisions,
    # and evidence links currently live only in this row.  Treat the mixed row
    # as authoritative until those decisions have a separate event ledger.
    ("parameter_registry", TableRole.RAW_LEDGER),
    ("parameter_registry_manifests", TableRole.RECEIPT),
    ("parameter_sensitivity_certificates", TableRole.RECEIPT),
    # Reader workbench RW3b (migration 215): the cue judge's picks per target
    # state and passage (paid outputs, never re-run on rebuild; replay never
    # reads them; append-only by trigger).
    ("passage_links", TableRole.WORKFLOW),
    ("persona_realism_runs", TableRole.RECEIPT),
    # PF-b generated candidates: pipeline state only; verdicts are ledgered.
    ("pf_candidates", TableRole.WORKFLOW),
    ("policy_experiment_assignments", TableRole.RECEIPT),
    # Slice 1 M2: the lease-fenced diagnose/embed queue (§11).
    ("post_attempt_jobs", TableRole.WORKFLOW),
    # Router R2a: one append-only row per plan item served, the exact
    # decision -> presentation -> attempt receipt (practice_attempts'
    # plan_presentation_id). Logging; replay reads it and never re-decides.
    ("plan_presentations", TableRole.RAW_LEDGER),
    ("practice_attempts", TableRole.RAW_LEDGER),
    # The persisted held-out retrieval query set (paid LLM output plus logged
    # real queries); evaluation inputs, never regenerated.
    ("practice_eval_queries", TableRole.WORKFLOW),
    # Aggregate retrieval-evaluation results and the find_practice path each chose.
    ("practice_index_evaluations", TableRole.RECEIPT),
    # What each find_practice call proposed (it never serves); usage-signal join key.
    ("practice_index_proposals", TableRole.RECEIPT),
    ("practice_item_quality_state", TableRole.DERIVED),
    # Content-addressed copy of each practice-item revision the scheduler
    # scored; selection decision features join to it by content hash.
    ("practice_item_snapshots", TableRole.RECEIPT),
    # Live overwritten state, not a frozen seam: every attempt writes the item's
    # FSRS head here and the objective reads it. Not DERIVED, because clearing
    # it would lose ``active``, the serving lifecycle that state sync,
    # retirement and the probe lifecycle set outside the attempt ledger; per-LO
    # replay resets the rest and keeps ``active`` (substrate/replay.py). Not a
    # ledger or receipt either: rows are overwritten, so dataset export and
    # adjudication evidence leave it out. activity_card_state is its partial
    # successor.
    ("practice_item_state", TableRole.WORKFLOW),
    ("practice_pool_events", TableRole.RECEIPT),
    ("practice_pool_surfaces", TableRole.RAW_LEDGER),
    ("practice_pools", TableRole.RAW_LEDGER),
    # Data capture A1 (migration 240): what was decided before the router saw
    # candidates, linked into each committed decision; parts stored once by hash.
    ("prefilter_payloads", TableRole.RECEIPT),
    ("prefilter_receipts", TableRole.RECEIPT),
    ("probe_calibration_sessions", TableRole.WORKFLOW),
    ("probe_episodes", TableRole.WORKFLOW),
    # Includes reviewed-human evidence and empirical posteriors, neither of
    # which can be regenerated from the attempt ledger.
    ("probe_family_calibrations", TableRole.RAW_LEDGER),
    ("probe_family_lifecycle_events", TableRole.RECEIPT),
    ("probe_family_templates", TableRole.RAW_LEDGER),
    ("probe_generation_needs", TableRole.WORKFLOW),
    ("probe_instrument_cards", TableRole.RAW_LEDGER),
    ("probe_item_calibrations", TableRole.RAW_LEDGER),
    ("probe_item_family_links", TableRole.RAW_LEDGER),
    ("probe_manipulation_audits", TableRole.RECEIPT),
    ("probe_observations", TableRole.RAW_LEDGER),
    ("probe_presentations", TableRole.RAW_LEDGER),
    ("probe_regrade_checks", TableRole.RECEIPT),
    ("probe_state_segments", TableRole.WORKFLOW),
    ("progression_policy_versions", TableRole.RAW_LEDGER),
    # Reader workbench v2 (migration 264): when each derived span projection first had a vault's history
    # projected into it, on open and whatever the algorithm tag (append-only). Never cleared by a rebuild.
    ("projection_initializations", TableRole.RECEIPT),
    # Migration 266 (spec §10.6, §14): what the learner did with a suggested connection (opened,
    # not this, dismiss, ignored), append-only by trigger: labels for ranking, never evidence.
    ("proposal_labels", TableRole.RAW_LEDGER),
    ("proposed_patch_item_dependencies", TableRole.WORKFLOW),
    ("proposed_patch_items", TableRole.WORKFLOW),
    ("proposed_patches", TableRole.WORKFLOW),
    ("question_classifications", TableRole.WORKFLOW),
    # Reader workbench v2 (migration 262; spec §7.6): the passages each tutor exchange is tied to
    # (selection, citations, an item's source passage), cleared and rebuilt by the
    # question_event_spans replayer from the exchanges' recorded events (zero model calls).
    ("question_event_spans", TableRole.DERIVED),
    ("question_events", TableRole.RAW_LEDGER),
    ("question_promotion_requests", TableRole.WORKFLOW),
    ("question_promotions", TableRole.WORKFLOW),
    ("queue_state", TableRole.WORKFLOW),
    ("raw_grade_events", TableRole.RAW_LEDGER),
    ("reader_authored_questions", TableRole.WORKFLOW),
    ("reader_background_requests", TableRole.WORKFLOW),
    ("reader_capture_outbox", TableRole.WORKFLOW),
    # Reader workbench RW3b (migration 215): one row per (visit, cue) the Reader
    # could show, shown or withheld with its reason, the holdout's seed and
    # propensity, and the first response (written once); replay never reads it.
    ("reader_cue_impressions", TableRole.RECEIPT),
    # Reader workbench RW7a (migration 217): the Guide's depth per source and
    # the path judge's labels per reading, depth and section (paid outputs,
    # never re-run on rebuild), with the learner's overrides; display only,
    # replay never reads them; append-only by trigger.
    ("reader_path_depths", TableRole.WORKFLOW),
    ("reader_path_sections", TableRole.WORKFLOW),
    # Seen passages (migration 256): which passages the learner's own
    # reading observed, and the first time a section's last readable passage was
    # among them (append-only by trigger). The Reader's progress, as the counts
    # beside them: never cleared by a rebuild, never evidence of understanding, and
    # kept out of the dataset export and adjudication evidence (RAW_LEDGER/RECEIPT).
    ("reader_section_ends", TableRole.WORKFLOW),
    ("reader_section_progress", TableRole.WORKFLOW),
    ("reader_seen_spans", TableRole.WORKFLOW),
    # One durable claim per topic for the first questions a learner's reading
    # commissions (migration 257): its frozen grounding, checkpoint scope, batch
    # and state. Workflow, as the section stamp that points at it: never cleared
    # by a rebuild, never evidence, outside the dataset export.
    ("reader_topic_question_work", TableRole.WORKFLOW),
    # Reader workbench RW6b (migration 227; spec §9.4): one row per reader
    # session follow-ups were planned for: the typed summary, the commitments
    # created and the valuation receipt (a paid relevance step behind it, so
    # never re-run on rebuild; replay never re-values). Never evidence.
    ("reader_session_digests", TableRole.WORKFLOW),
    # What an escalated repair showed (Slice 2 T1 §3.7); append-only.
    ("recurrence_escalations", TableRole.RECEIPT),
    # The guard's registered planted cases (an M1 run's); required inputs of
    # the mvp-0.12 switch, append-only (Slice 2 T1 §3.6).
    ("recurrence_guard_cases", TableRole.RAW_LEDGER),
    # Canonical sources S1: captured answer-key verifier output, bound to the
    # content it checked (append-only).
    ("reference_key_checks", TableRole.RAW_LEDGER),
    ("remediation_episodes", TableRole.WORKFLOW),
    ("retirement_records", TableRole.RECEIPT),
    # Local contextual retrieval P1a (migration 220): append-only delivery and
    # signal receipts (citations, opens, anchors) and the fusion posterior
    # DERIVED from them (one replayer: retrieval_fusion_posteriors).
    ("retrieval_feedback", TableRole.RECEIPT),
    ("retrieval_fusion_posteriors", TableRole.DERIVED),
    # Canonical sources S5: what retrieval showed or served (append-only facts)
    # and its outcome join (one replayer: retrieval_intervention_outcomes).
    ("retrieval_intervention_outcomes", TableRole.DERIVED),
    ("retrieval_interventions", TableRole.RAW_LEDGER),
    ("reveal_events", TableRole.RAW_LEDGER),
    # Reveal adjudication (migration 281): the Decider's verdict on one display of help, written once by the job that
    # asked, append-only by trigger. Raw, not derived: it is a model's answer that nothing stored can recompute, so a
    # rebuild never clears it and replay reads it (what was known at each instant) and never asks again.
    # The judgment's input as recorded at display time (the learner's draft as sent is in no other row): written once,
    # never derived.
    ("reveal_judgment_inputs", TableRole.RAW_LEDGER),
    ("reveal_verdicts", TableRole.RAW_LEDGER),
    # What a decision knew of the verdicts (its watermark), written with the decision, never derived: a rebuild keeps it.
    ("reveal_watermarks", TableRole.RAW_LEDGER),
    # Router R1: append-only decision facts (candidate sets, chosen candidate,
    # true propensity). Replay reads them and never re-decides.
    ("router_decisions", TableRole.RAW_LEDGER),
    # Router R2a: the learner-state card each decision stored (R2b adds the
    # model requests and raw responses). Pruned after
    # router.payload_retention_days; the hashes stay on the decision row and
    # replay never reads it.
    ("router_decision_payloads", TableRole.WORKFLOW),
    # Instruct hand-off IH3 (migration 251; spec_instruct_handoff_v1 §6): what the learner said would help at a
    # boundary, with the options then and the decision that served it. The row is the only record of that statement
    # (nothing derives it), append-only by trigger, self-selected and never evidence.
    ("router_learner_preferences", TableRole.RAW_LEDGER),
    # Router R1: R_next / R_cold / S per decision, one replayer
    # (rebuild_orchestrator "router_outcomes"); pending outcomes right-censored.
    ("router_outcomes", TableRole.DERIVED),
    # Teacher TE1b (migration 236; spec_teacher_v1 §15.1, §18.1): the
    # learner's one response to a shown lesson suggestion (append-only). The
    # acceptance model and the decline recovery replay it on every read; no
    # derived table.
    ("router_suggestion_responses", TableRole.RAW_LEDGER),
    ("rung_variant_requests", TableRole.WORKFLOW),
    ("scheduler_explanations", TableRole.RECEIPT),
    ("scheduler_offer_receipts", TableRole.RECEIPT),
    ("scheduler_slate_candidates", TableRole.WORKFLOW),
    ("scheduler_slates", TableRole.WORKFLOW),
    ("schema_migrations", TableRole.RECEIPT),
    # Deliverable curriculum C0a (migration 222): the coverage judge's
    # treatment of each (section, learning object) and the learner's
    # corrections (paid outputs, never re-run on rebuild); display and
    # retrieval context only, replay never reads it; append-only by trigger.
    ("section_coverage", TableRole.WORKFLOW),
    ("session_checkpoints", TableRole.WORKFLOW),
    # WB3 (migration 277): Zeigarnik "Handle for tomorrow" curiosity cues (append-only).
    ("session_cliffhangers", TableRole.RAW_LEDGER),
    # Mobile PR-4 (migration 226; spec_mobile_tailnet_v1 §6.5, §8): one
    # append-only receipt per session handoff (an adopt, or a replace that
    # keeps the replaced session's checkpoint and draft). Never evidence;
    # replay never reads it.
    ("session_handoffs", TableRole.RECEIPT),
    ("sessions", TableRole.WORKFLOW),
    # Captured feature vectors; their generating inputs are not durably logged.
    ("soft_kinship_features", TableRole.RAW_LEDGER),
    ("source_annotation_anchor_segments", TableRole.RAW_LEDGER),
    ("source_annotation_anchor_versions", TableRole.RAW_LEDGER),
    ("source_annotation_events", TableRole.RAW_LEDGER),
    ("source_annotation_versions", TableRole.RAW_LEDGER),
    ("source_annotations", TableRole.RAW_LEDGER),
    ("source_artifacts", TableRole.RAW_LEDGER),
    # UX Phase 1 review (migration 198): a book's automatic-build generation
    # (advanced by Undo) and the reading position a build could not act on yet.
    ("source_auto_build_state", TableRole.WORKFLOW),
    # Slice 2 T6 (migration 177): FTS5 keyword index over
    # source_document_blocks, kept in step by triggers and rebuilt by its one
    # replayer. Its FTS5 shadow tables are owned by the virtual table (see
    # ``fts5_shadow_table_names``).
    ("source_block_fts", TableRole.DERIVED),
    # Migration 089 defines an additive, versioned analyzer artifact.  Some
    # analyzer inputs (for example equation confidence) live only in this row.
    ("source_block_health", TableRole.RAW_LEDGER),
    # Canonical sources S3: stored comparisons (paid outputs, never re-run).
    ("source_comparisons", TableRole.WORKFLOW),
    ("source_conflict_resolutions", TableRole.RECEIPT),
    ("source_conflicts", TableRole.WORKFLOW),
    ("source_document_assets", TableRole.RAW_LEDGER),
    ("source_document_blocks", TableRole.RAW_LEDGER),
    ("source_document_units", TableRole.RAW_LEDGER),
    # Canonical sources S1: imports of textbook exercises (paid outputs and
    # their import lifecycle; never re-run on rebuild).
    ("source_exercise_imports", TableRole.WORKFLOW),
    ("source_exposure_events", TableRole.RAW_LEDGER),
    ("source_extraction_runs", TableRole.WORKFLOW),
    # WB3 (migration 277): wigglystuff.FormulaDAG equation dependency graphs per section (append-only cached receipt).
    ("source_formula_dags", TableRole.RECEIPT),
    # Exam protection by extraction identity: the held-out signals each
    # model run marked on the reading it read, append-only (migration 204).
    ("source_held_out_signal_marks", TableRole.RAW_LEDGER),
    ("source_locator_schemes", TableRole.COMPAT),
    ("source_object_citations", TableRole.RAW_LEDGER),
    ("source_object_relations", TableRole.RAW_LEDGER),
    ("source_object_versions", TableRole.RAW_LEDGER),
    ("source_objects", TableRole.RAW_LEDGER),
    ("source_render_block_crosswalk", TableRole.RAW_LEDGER),
    ("source_render_views", TableRole.WORKFLOW),
    ("source_revisions", TableRole.RAW_LEDGER),
    # WB3 (migration 277): cached PaperWeaver bridges, Scim structural facets, Pass-2 contrast prompts & symbol defs.
    ("source_section_scaffolds", TableRole.RECEIPT),
    # The daily cap's shared reservations (canonical sources, Codex re-review
    # F2; sources-spend-accounting): in-flight, settled and released request
    # charges with their owners' leases, never rebuilt.
    ("source_service_spend", TableRole.WORKFLOW),
    ("source_span_reanchors", TableRole.RAW_LEDGER),
    ("source_symbol_defs", TableRole.RECEIPT),
    ("source_tool_calls", TableRole.RECEIPT),
    ("source_unit_inventories", TableRole.RAW_LEDGER),
    ("source_unit_selections", TableRole.WORKFLOW),
    ("subject_identifiability_watermarks", TableRole.DERIVED),
    ("submission_intents", TableRole.RAW_LEDGER),
    ("surface_fingerprint_memberships", TableRole.RAW_LEDGER),
    ("surface_mint_requests", TableRole.WORKFLOW),
    ("synthesis_generation_needs", TableRole.WORKFLOW),
    ("synthesis_manifests", TableRole.RAW_LEDGER),
    ("synthesis_runs", TableRole.WORKFLOW),
    ("synthesis_shard_results", TableRole.RAW_LEDGER),
    ("target_exemplars", TableRole.RAW_LEDGER),
    ("task_blueprint_review_events", TableRole.RECEIPT),
    ("task_blueprint_versions", TableRole.RAW_LEDGER),
    ("task_blueprints", TableRole.RAW_LEDGER),
    ("task_feature_schema_versions", TableRole.RAW_LEDGER),
    # Diagnosis input provenance (migration 205, spec_mcp_frontend_c1 §4.8):
    # what each model-written text was written from, recorded by its writer
    # in the transaction that wrote it. Append-only captured state with no
    # external lossless source; rebuild may validate its references but never owns or clears it.
    ("text_write_provenance", TableRole.RAW_LEDGER),
    # Frozen context evidence survives replay; no projection owns or clears it.
    ("diagnosis_input_captures", TableRole.RAW_LEDGER),
    ("trace_exercised_facets", TableRole.RAW_LEDGER),
    ("unresolved_cause_factors", TableRole.WORKFLOW),
    ("vault_epigraphs", TableRole.RAW_LEDGER),
    # Reader workbench v2 inline checks (migration 270; spec §12.6, §15): the inline administration of a due "Check
    # once" and the lock it holds with Today (workflow: in-flight lifecycle state, never rebuilt, read by nothing that
    # scores or schedules), and what each protection computation veiled and what had been opened (a receipt for
    # audit, append-only by trigger, never cleared by replay).
    ("check_administrations", TableRole.WORKFLOW),
    ("check_veil_sets", TableRole.RECEIPT),
    # Reader workbench v2 suggested video chapters (migration 268; spec §7.9, §15.1): a video's chapters as
    # the chapters judge suggested them and as the learner decided (accepted or "not this", once). Workflow:
    # a proposal, never evidence, never rebuilt.
    ("video_chapters", TableRole.WORKFLOW),
    # EVSI calibration Part B: the forecast a live value-of-information
    # decision ran on, recorded beside it. A historical decision artifact,
    # never recomputed (the inputs it froze are gone by rebuild time).
    ("voi_forecasts", TableRole.RECEIPT),
    # Reader workbench RW2a (migration 207): a problem worked in steps. The
    # session is in-flight lifecycle state (open, submitted, abandoned and
    # reopened; the import binding); its steps are the learner's own writing,
    # append-only, superseded and tombstoned but never cleared. Neither is
    # replayed: the submitted attempt carries the evidence.
    ("workbench_sessions", TableRole.WORKFLOW),
    ("workbench_steps", TableRole.RAW_LEDGER),
    # The writer fence (migration 275; learnloop.db.writer_fence): one row, the algorithm tag a tag-dependent write may
    # commit under, set by each activation inside its own transaction. Live state overwritten in place, never
    # replayed, and never cleared by a rebuild (a rebuild runs under it).
    ("writer_fence", TableRole.WORKFLOW),
)


def _build_registry(items: tuple[tuple[str, TableRole], ...]) -> dict[str, TableRole]:
    registry = dict(items)
    if len(registry) != len(items):
        seen: set[str] = set()
        duplicates: set[str] = set()
        for table_name, _role in items:
            if table_name in seen:
                duplicates.add(table_name)
            seen.add(table_name)
        names = ", ".join(sorted(duplicates))
        raise RuntimeError(f"duplicate table-role declarations: {names}")
    return registry


TABLE_ROLES: Mapping[str, TableRole] = MappingProxyType(_build_registry(_TABLE_ROLE_ITEMS))


@dataclass(frozen=True, slots=True)
class TableRoleMismatch:
    """The two directions in which a schema and registry can disagree."""

    unclassified: frozenset[str]
    unknown: frozenset[str]

    @property
    def is_complete(self) -> bool:
        return not self.unclassified and not self.unknown


def role_for_table(table_name: str) -> TableRole:
    """Return ``table_name``'s declared role, raising ``KeyError`` if absent."""

    return TABLE_ROLES[table_name]


def tables_for_role(role: TableRole) -> frozenset[str]:
    """Return every table assigned to ``role``."""

    return frozenset(name for name, declared_role in TABLE_ROLES.items() if declared_role is role)


#: The storage tables SQLite's FTS5 module creates for every FTS5 virtual table.
FTS5_SHADOW_SUFFIXES = ("_data", "_idx", "_content", "_docsize", "_config")


def fts5_shadow_table_names(connection: sqlite3.Connection) -> frozenset[str]:
    """FTS5 shadow tables: implementation storage of a registered virtual table.

    They are created, written and cleared only through their virtual table
    (``DELETE FROM`` the virtual table clears them), so the virtual table alone
    carries the role and they are not separate policy decisions.
    """

    rows = connection.execute(
        "SELECT name, sql FROM sqlite_master WHERE type = 'table' AND sql IS NOT NULL"
    ).fetchall()
    shadows: set[str] = set()
    for name, sql in rows:
        if re.match(r"\s*CREATE\s+VIRTUAL\s+TABLE\b.*\bUSING\s+fts5\b", str(sql), re.I | re.S):
            shadows.update(f"{name}{suffix}" for suffix in FTS5_SHADOW_SUFFIXES)
    return frozenset(shadows)


def user_table_names(connection: sqlite3.Connection) -> frozenset[str]:
    """Read the non-SQLite table names from an open database connection.

    FTS5 shadow tables are excluded: their virtual table is the registered one.
    """

    rows = connection.execute(
        """
        SELECT name
          FROM sqlite_master
         WHERE type = 'table'
           AND name NOT LIKE 'sqlite_%'
        """
    )
    return frozenset(str(row[0]) for row in rows) - fts5_shadow_table_names(connection)


def registry_mismatch(table_names: Iterable[str]) -> TableRoleMismatch:
    """Compare an observed schema to the declarative registry."""

    observed = frozenset(table_names)
    registered = frozenset(TABLE_ROLES)
    return TableRoleMismatch(
        unclassified=observed - registered,
        unknown=registered - observed,
    )


def assert_complete_registry(table_names: Iterable[str]) -> None:
    """Raise ``ValueError`` unless observed and registered tables match exactly."""

    mismatch = registry_mismatch(table_names)
    if mismatch.is_complete:
        return
    parts: list[str] = []
    if mismatch.unclassified:
        parts.append("unclassified: " + ", ".join(sorted(mismatch.unclassified)))
    if mismatch.unknown:
        parts.append("unknown: " + ", ".join(sorted(mismatch.unknown)))
    raise ValueError("table-role registry mismatch (" + "; ".join(parts) + ")")


__all__ = [
    "TABLE_ROLES",
    "TableRole",
    "TableRoleMismatch",
    "FTS5_SHADOW_SUFFIXES",
    "assert_complete_registry",
    "fts5_shadow_table_names",
    "registry_mismatch",
    "role_for_table",
    "tables_for_role",
    "user_table_names",
]
