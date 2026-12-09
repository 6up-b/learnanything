use crate::errors::CommandError;
use crate::sidecar::SidecarManager;
use crate::vault_watcher::VaultWatcher;
use serde_json::{json, Value};
use tauri::State;

async fn run_sidecar_task(
    sidecar: State<'_, SidecarManager>,
    operation: impl FnOnce(SidecarManager) -> Result<Value, CommandError> + Send + 'static,
) -> Result<Value, CommandError> {
    let sidecar = sidecar.inner().clone();
    tauri::async_runtime::spawn_blocking(move || operation(sidecar))
        .await
        .map_err(|err| CommandError::task_failed(err.to_string()))?
}

async fn blocking_sidecar_call(
    sidecar: State<'_, SidecarManager>,
    method: &'static str,
    params: Value,
) -> Result<Value, CommandError> {
    run_sidecar_task(sidecar, move |sidecar| sidecar.call(method, params)).await
}

async fn blocking_select_vault(
    sidecar: State<'_, SidecarManager>,
    path: Option<String>,
) -> Result<Value, CommandError> {
    run_sidecar_task(sidecar, move |sidecar| sidecar.select_vault(path)).await
}

async fn blocking_isolated_cli_call(
    sidecar: State<'_, SidecarManager>,
    input: Value,
) -> Result<Value, CommandError> {
    run_sidecar_task(sidecar, move |sidecar| {
        let result = sidecar.call_isolated("run_cli_command", input)?;
        if cli_command_succeeded(&result) {
            // The isolated sidecar reloads only its own in-memory vault after a
            // successful CLI mutation. Refresh the primary sidecar so the rest
            // of the app sees the newly populated practice items.
            sidecar.call("reload_vault", json!({}))?;
        }
        Ok(result)
    })
    .await
}

fn is_populate_goal_command(input: &Value) -> bool {
    input
        .get("argv")
        .and_then(Value::as_array)
        .and_then(|argv| {
            argv.iter()
                .filter_map(Value::as_str)
                .find(|arg| !arg.is_empty() && *arg != "learnloop")
        })
        == Some("populate-goal")
}

fn cli_command_succeeded(result: &Value) -> bool {
    result.get("exitCode").and_then(Value::as_i64) == Some(0)
}

// A dotted sidecar method name (`reader.ask`) cannot be a Tauri command
// identifier, so each command forwards its `input` Value straight through.
macro_rules! sidecar_passthrough {
    ($fn_name:ident, $method:literal) => {
        #[tauri::command]
        pub async fn $fn_name(
            input: Value,
            sidecar: State<'_, SidecarManager>,
        ) -> Result<Value, CommandError> {
            blocking_sidecar_call(sidecar, $method, input).await
        }
    };
}

#[tauri::command]
pub async fn select_vault(
    path: Option<String>,
    sidecar: State<'_, SidecarManager>,
    watcher: State<'_, VaultWatcher>,
) -> Result<Value, CommandError> {
    let manager = sidecar.inner().clone();
    let result = blocking_select_vault(sidecar, path).await?;
    watcher.watch(manager.resolved_vault_path());
    Ok(result)
}

#[tauri::command]
pub async fn load_vault(
    sidecar: State<'_, SidecarManager>,
    watcher: State<'_, VaultWatcher>,
) -> Result<Value, CommandError> {
    let manager = sidecar.inner().clone();
    let result = blocking_sidecar_call(sidecar, "load_vault", json!({})).await?;
    watcher.watch(manager.resolved_vault_path());
    Ok(result)
}

sidecar_passthrough!(create_vault, "create_vault");

#[tauri::command]
pub async fn get_learner_profile(
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_learner_profile", json!({})).await
}

sidecar_passthrough!(set_learner_profile, "set_learner_profile");

#[tauri::command]
pub async fn get_runtime_health(sidecar: State<'_, SidecarManager>) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_runtime_health", json!({})).await
}

sidecar_passthrough!(start_session, "start_session");
sidecar_passthrough!(adopt_session, "adopt_session");

#[tauri::command]
pub async fn get_start_summary(sidecar: State<'_, SidecarManager>) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_start_summary", json!({})).await
}

#[tauri::command]
pub async fn get_session(
    session_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_session", json!({"sessionId": session_id})).await
}

#[tauri::command]
pub async fn clear_session_checkpoint(
    session_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "clear_session_checkpoint",
        json!({"sessionId": session_id}),
    )
    .await
}

#[tauri::command]
pub async fn end_session(
    session_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "end_session", json!({"sessionId": session_id})).await
}

sidecar_passthrough!(get_today_queue, "get_today_queue");

sidecar_passthrough!(get_queue_revision, "get_queue_revision");

#[tauri::command]
pub async fn explain_practice_item(
    practice_item_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "explain_practice_item",
        json!({"practiceItemId": practice_item_id}),
    )
    .await
}

#[tauri::command]
pub async fn open_queue_item(
    practice_item_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "open_queue_item",
        json!({"practiceItemId": practice_item_id}),
    )
    .await
}

#[tauri::command]
pub async fn get_practice_item(
    practice_item_id: String,
    session_id: Option<String>,
    proposal_id: Option<String>,
    source_exercise_import_id: Option<String>,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    // Canonical sources (Codex re-review F10): the proposal (and import) a
    // plan-off pick came from; this serve records its delivery.
    blocking_sidecar_call(
        sidecar,
        "get_practice_item",
        json!({
            "practiceItemId": practice_item_id,
            "sessionId": session_id,
            "proposalId": proposal_id,
            "sourceExerciseImportId": source_exercise_import_id
        }),
    )
    .await
}

#[tauri::command]
pub async fn get_probe_contract(
    practice_item_id: String,
    session_id: Option<String>,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "get_probe_contract",
        json!({"practiceItemId": practice_item_id, "sessionId": session_id}),
    )
    .await
}

#[tauri::command]
pub async fn stop_probe_diagnosing(
    practice_item_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "stop_probe_diagnosing",
        json!({"practiceItemId": practice_item_id}),
    )
    .await
}

#[tauri::command]
pub async fn end_probe_block_for_answer(
    attempt_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "end_probe_block_for_answer",
        json!({"attemptId": attempt_id}),
    )
    .await
}

#[tauri::command]
pub async fn get_next_probe_item(
    learning_object_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "get_next_probe_item",
        json!({"learningObjectId": learning_object_id}),
    )
    .await
}

sidecar_passthrough!(save_practice_draft, "save_practice_draft");

// Adaptive hints H0: telemetry for an authored hint the practice screen revealed.
sidecar_passthrough!(practice_record_hint_reveal, "practice.record_hint_reveal");
sidecar_passthrough!(record_ask_availability, "record_ask_availability");
// Instruct hand-off IH1: a lesson offer's card or page rendered (an `offer_shown` event on its block).
sidecar_passthrough!(record_offer_shown, "record_offer_shown");
// Router objective RO4: the "why" surface's trace on demand.
sidecar_passthrough!(router_objective_explain, "router_objective_explain");

// Adaptive hints H2a/H2b: the practice screen's hint panel (a hint is a job:
// request, read-and-deliver, cancel), a discriminating question's answer, and
// the one stored help-style preference.
sidecar_passthrough!(practice_request_hint, "practice.request_hint");
sidecar_passthrough!(practice_hint_job, "practice.hint_job");
sidecar_passthrough!(practice_cancel_hint, "practice.cancel_hint");
sidecar_passthrough!(practice_answer_discriminating, "practice.answer_discriminating");
sidecar_passthrough!(practice_set_help_style, "practice.set_help_style");

sidecar_passthrough!(recover_practice_submission, "recover_practice_submission");

sidecar_passthrough!(
    acknowledge_practice_submission,
    "acknowledge_practice_submission"
);

sidecar_passthrough!(submit_attempt, "submit_attempt");

sidecar_passthrough!(submit_dont_know, "submit_dont_know");

sidecar_passthrough!(skip_practice_item, "skip_practice_item");

// FG1: the follow-up workflow's read, Next and the two ways out of a hold.
sidecar_passthrough!(followup_status, "followup_status");
sidecar_passthrough!(followup_next, "followup_next");
sidecar_passthrough!(followup_continue_without, "followup_continue_without");
sidecar_passthrough!(followup_show_anyway, "followup_show_anyway");
sidecar_passthrough!(record_hypothesis_exposure, "record_hypothesis_exposure");
sidecar_passthrough!(record_hypothesis_mark, "record_hypothesis_mark");

#[tauri::command]
pub async fn get_feedback(
    attempt_id: String,
    record_open: Option<bool>,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    // `record_open = false`: a refresh after the asynchronous diagnosis lands
    // (Slice 1 §11) re-reads the bundle without counting another open.
    blocking_sidecar_call(
        sidecar,
        "get_feedback",
        json!({"attemptId": attempt_id, "recordOpen": record_open.unwrap_or(true)}),
    )
    .await
}

#[tauri::command]
pub async fn get_attempt(
    attempt_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_attempt", json!({"attemptId": attempt_id})).await
}

#[tauri::command]
pub async fn get_attempt_trace_evidence(
    attempt_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "get_attempt_trace_evidence",
        json!({"attemptId": attempt_id}),
    )
    .await
}

#[tauri::command]
pub async fn get_grading_clarification(
    attempt_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "get_grading_clarification",
        json!({"attemptId": attempt_id}),
    )
    .await
}

sidecar_passthrough!(answer_grading_clarification, "answer_grading_clarification");

#[tauri::command]
pub async fn inspect_entity(
    id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "inspect_entity", json!({"id": id})).await
}

#[tauri::command]
pub async fn get_concept_graph(sidecar: State<'_, SidecarManager>) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_concept_graph", json!({})).await
}

#[tauri::command]
pub async fn get_vault_tree(sidecar: State<'_, SidecarManager>) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_vault_tree", json!({})).await
}

sidecar_passthrough!(classify_ingest_source, "classify_ingest_source");

#[tauri::command]
pub async fn get_source_roles(sidecar: State<'_, SidecarManager>) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_source_roles", json!({})).await
}

sidecar_passthrough!(start_ingest, "start_ingest");

#[tauri::command]
pub async fn get_ingest_job(
    job_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_ingest_job", json!({"jobId": job_id})).await
}

#[tauri::command]
pub async fn get_ingest_jobs(sidecar: State<'_, SidecarManager>) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_ingest_jobs", json!({})).await
}

#[tauri::command]
pub async fn cancel_ingest(
    job_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "cancel_ingest", json!({"jobId": job_id})).await
}

sidecar_passthrough!(start_import_batch, "start_import_batch");

#[tauri::command]
pub async fn get_ingest_batch(
    batch_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_ingest_batch", json!({"batchId": batch_id})).await
}

sidecar_passthrough!(list_ingest_batches, "list_ingest_batches");

#[tauri::command]
pub async fn cancel_ingest_batch(
    batch_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "cancel_ingest_batch", json!({"batchId": batch_id})).await
}

#[tauri::command]
pub async fn resume_ingest_batch(
    batch_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "resume_ingest_batch", json!({"batchId": batch_id})).await
}

sidecar_passthrough!(retry_synthesis, "retry_synthesis");

#[tauri::command]
pub async fn get_synthesis_candidate(
    batch_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "get_synthesis_candidate",
        json!({"batchId": batch_id}),
    )
    .await
}

#[tauri::command]
pub async fn get_source_library(sidecar: State<'_, SidecarManager>) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_source_library", json!({})).await
}

#[tauri::command]
pub async fn preview_source_deletion(
    source_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "preview_source_deletion",
        json!({"sourceId": source_id}),
    )
    .await
}

#[tauri::command]
pub async fn delete_source(
    source_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "delete_source", json!({"sourceId": source_id})).await
}

// ── ING M3: outline, unit selection, budget planning, repair (§3/§5.3/§8.6) ──

#[tauri::command]
pub async fn get_source_outline(
    extraction_ref: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "get_source_outline",
        json!({"extractionRef": extraction_ref}),
    )
    .await
}

sidecar_passthrough!(get_selection_preview, "get_selection_preview");

sidecar_passthrough!(get_effective_outline, "get_effective_outline");

sidecar_passthrough!(save_unit_selection, "save_unit_selection");

sidecar_passthrough!(get_acquisition_preview, "get_acquisition_preview");

sidecar_passthrough!(get_build_plan, "get_build_plan");

#[tauri::command]
pub async fn list_source_sets(sidecar: State<'_, SidecarManager>) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "list_source_sets", json!({})).await
}

#[tauri::command]
pub async fn get_source_set(
    source_set_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "get_source_set",
        json!({"sourceSetId": source_set_id}),
    )
    .await
}

sidecar_passthrough!(upsert_source_set, "upsert_source_set");

#[tauri::command]
pub async fn get_source_coverage(
    source_set_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "get_source_coverage",
        json!({"sourceSetId": source_set_id}),
    )
    .await
}

sidecar_passthrough!(create_study_map, "create_study_map");

sidecar_passthrough!(build_study_map, "build_study_map");

sidecar_passthrough!(append_source, "append_source");

sidecar_passthrough!(maintenance_feed, "maintenance_feed");

#[tauri::command]
pub async fn get_measurement_health(
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_measurement_health", json!({})).await
}

// Enqueues authoring for the commissioning queue's gaps. Returns as soon as the
// batch is queued -- the generation itself runs on the sidecar's job worker, so
// this call does not hold the single RPC channel for the length of a model run.
sidecar_passthrough!(
    generate_commissioning_practice,
    "generate_commissioning_practice"
);

/// Counts behind the nav-tab badges. Cheap by construction; safe to call on the
/// same events that already refresh the vault.
#[tauri::command]
pub async fn get_review_counts(sidecar: State<'_, SidecarManager>) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_review_counts", json!({})).await
}

sidecar_passthrough!(
    schedule_certification_cold_probes,
    "schedule_certification_cold_probes"
);

sidecar_passthrough!(
    transition_causal_probe_candidate,
    "transition_causal_probe_candidate"
);

sidecar_passthrough!(apply_integration_backfill, "apply_integration_backfill");

sidecar_passthrough!(maintenance_notice_action, "maintenance_notice_action");

sidecar_passthrough!(list_source_conflicts, "list_source_conflicts");

sidecar_passthrough!(resolve_source_conflict, "resolve_source_conflict");

sidecar_passthrough!(resolve_apply_intent, "resolve_apply_intent");

sidecar_passthrough!(exam_readiness, "exam_readiness");

sidecar_passthrough!(start_extraction_repair, "start_extraction_repair");

#[tauri::command]
pub async fn read_vault_file(
    path: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "read_vault_file", json!({ "path": path })).await
}

#[tauri::command]
pub async fn write_vault_file(
    path: String,
    body: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "write_vault_file",
        json!({ "path": path, "body": body }),
    )
    .await
}

sidecar_passthrough!(create_vault_file, "create_vault_file");

sidecar_passthrough!(sqlite_tables, "sqlite_tables");

sidecar_passthrough!(sqlite_table, "sqlite_table");

sidecar_passthrough!(sqlite_exec, "sqlite_exec");

sidecar_passthrough!(sqlite_update_cell, "sqlite_update_cell");

sidecar_passthrough!(sqlite_insert_row, "sqlite_insert_row");

sidecar_passthrough!(sqlite_delete_row, "sqlite_delete_row");

#[tauri::command]
pub async fn get_proposals(sidecar: State<'_, SidecarManager>) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_proposals", json!({})).await
}

#[tauri::command]
pub async fn get_entity_provenance(
    entity_type: String,
    entity_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "get_entity_provenance",
        json!({"entityType": entity_type, "entityId": entity_id}),
    )
    .await
}

sidecar_passthrough!(plan_quick_add, "plan_quick_add");

sidecar_passthrough!(get_inbox_summary, "get_inbox_summary");
sidecar_passthrough!(list_capture_inbox, "list_capture_inbox");
sidecar_passthrough!(dismiss_capture, "dismiss_capture");
sidecar_passthrough!(purge_capture, "purge_capture");
sidecar_passthrough!(resume_capture_route, "resume_capture_route");
sidecar_passthrough!(get_capture_media, "get_capture_media");

sidecar_passthrough!(confirm_quick_add, "confirm_quick_add");

sidecar_passthrough!(get_span_view, "get_span_view");

sidecar_passthrough!(get_subject_registry, "get_subject_registry");

sidecar_passthrough!(propose_facet_merge, "propose_facet_merge");

sidecar_passthrough!(list_facet_identity_actions, "list_facet_identity_actions");

sidecar_passthrough!(undo_facet_identity_action, "undo_facet_identity_action");

sidecar_passthrough!(decide_facet_reword, "decide_facet_reword");

sidecar_passthrough!(accept_proposal_items, "accept_proposal_items");

sidecar_passthrough!(reject_proposal_items, "reject_proposal_items");

sidecar_passthrough!(reset_proposal_items, "reset_proposal_items");

sidecar_passthrough!(edit_proposal_item, "edit_proposal_item");

sidecar_passthrough!(
    refresh_proposal_item_validation,
    "refresh_proposal_item_validation"
);

sidecar_passthrough!(delete_proposal_item, "delete_proposal_item");

sidecar_passthrough!(trigger_regrade, "trigger_regrade");
// UX Phase 4 (Codex review F1): the reveal ledger for a shown full answer, and
// the trace a plain self-grade freezes before it shows one.
sidecar_passthrough!(record_answer_display, "record_answer_display");
sidecar_passthrough!(record_self_grade_disclosure, "record_self_grade_disclosure");

sidecar_passthrough!(add_error_event, "add_error_event");

sidecar_passthrough!(trigger_followup, "trigger_followup");

sidecar_passthrough!(rate_followup, "rate_followup");

sidecar_passthrough!(report_unresolved_cause, "report_unresolved_cause");

sidecar_passthrough!(submit_eliciting_response, "submit_eliciting_response");

sidecar_passthrough!(contest_causal_diagnosis, "contest_causal_diagnosis");

// ── Slice 1 M2: the asynchronous diagnosis and its card (§11, §12.2) ──
// `diagnosis_status` is polled while a diagnosis is pending; the card's one
// optional tap goes through `record_diagnosis_feedback`.

sidecar_passthrough!(diagnosis_status, "diagnosis_status");

sidecar_passthrough!(record_diagnosis_feedback, "record_diagnosis_feedback");

// ── P2 causal repair orchestration (spec_causal_attribution_v1 §6) ──
// One orchestration service, four learner-facing RPCs: read the typed repair
// status, take the quick check, defer the offer ("Not now"), or ask to be
// taught under ambiguity. `causal_repair_status` is a pure read — it records
// the decision receipt but never mints a remediation episode.

sidecar_passthrough!(causal_repair_status, "causal_repair_status");

sidecar_passthrough!(causal_probe_offer_action, "causal_probe_offer_action");

sidecar_passthrough!(causal_probe_defer, "causal_probe_defer");

sidecar_passthrough!(causal_teach_me_now, "causal_teach_me_now");

sidecar_passthrough!(start_primed_retry, "start_primed_retry");

sidecar_passthrough!(start_guided_redo, "start_guided_redo");

#[tauri::command]
pub async fn run_cli_command(
    input: Value,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    if is_populate_goal_command(&input) {
        blocking_isolated_cli_call(sidecar, input).await
    } else {
        blocking_sidecar_call(sidecar, "run_cli_command", input).await
    }
}

#[tauri::command]
pub async fn get_facet_mastery(sidecar: State<'_, SidecarManager>) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_facet_mastery", json!({})).await
}

#[tauri::command]
pub async fn get_knowledge_map(sidecar: State<'_, SidecarManager>) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_knowledge_map", json!({})).await
}

// ── KM3b: provenance UI (§9.6) — attempt trace, capability grid, evidence timeline ──

#[tauri::command]
pub async fn get_attempt_trace(
    attempt_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "get_attempt_trace",
        json!({ "attemptId": attempt_id }),
    )
    .await
}

#[tauri::command]
pub async fn get_capability_grid(
    learning_object_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "get_capability_grid",
        json!({ "learningObjectId": learning_object_id }),
    )
    .await
}

#[tauri::command]
pub async fn get_facet_evidence_timeline(
    facet_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "get_facet_evidence_timeline",
        json!({ "facetId": facet_id }),
    )
    .await
}

#[tauri::command]
pub async fn get_knowledge_map_history(
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_knowledge_map_history", json!({})).await
}

#[tauri::command]
pub async fn set_grading_provider(
    provider: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "set_grading_provider",
        json!({ "provider": provider }),
    )
    .await
}

#[tauri::command]
pub async fn get_settings(sidecar: State<'_, SidecarManager>) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_settings", json!({})).await
}

sidecar_passthrough!(update_ai_settings, "update_ai_settings");

#[tauri::command]
pub async fn set_openrouter_api_key(
    api_key: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "set_openrouter_api_key",
        json!({ "apiKey": api_key }),
    )
    .await
}

sidecar_passthrough!(update_ingest_settings, "update_ingest_settings");
sidecar_passthrough!(chatgpt_plan_status, "chatgpt_plan_status");
// UX Phase 1: one Add, the AI connection sheet, and the book card's actions.
sidecar_passthrough!(add_source, "add_source");
sidecar_passthrough!(get_ai_connection, "get_ai_connection");
sidecar_passthrough!(connect_ai, "connect_ai");
sidecar_passthrough!(source_action, "source_action");
sidecar_passthrough!(chatgpt_plan_signin_start, "chatgpt_plan_signin_start");
sidecar_passthrough!(chatgpt_plan_signin_cancel, "chatgpt_plan_signin_cancel");
sidecar_passthrough!(chatgpt_plan_signout, "chatgpt_plan_signout");
sidecar_passthrough!(chatgpt_plan_acknowledge_welcome, "chatgpt_plan_acknowledge_welcome");
sidecar_passthrough!(chatgpt_plan_resume, "chatgpt_plan_resume");
// Plan-first transport T1: "Use OpenRouter instead" while the plan is unavailable.
sidecar_passthrough!(ai_use_fallback, "ai_use_fallback");
sidecar_passthrough!(detect_provider_capabilities, "detect_provider_capabilities");
sidecar_passthrough!(update_provider_modalities, "update_provider_modalities");

#[tauri::command]
pub async fn set_transcription_api_key(
    api_key: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "set_transcription_api_key",
        json!({ "apiKey": api_key }),
    )
    .await
}

#[tauri::command]
pub async fn set_text_recognition_api_key(
    api_key: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "set_text_recognition_api_key",
        json!({ "apiKey": api_key }),
    )
    .await
}

#[tauri::command]
pub async fn get_animation_runtime(
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_animation_runtime", json!({})).await
}

sidecar_passthrough!(update_animation_settings, "update_animation_settings");
sidecar_passthrough!(request_concept_animation, "request_concept_animation");

#[tauri::command]
pub async fn get_concept_animation_status(
    animation_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "get_concept_animation_status",
        json!({ "animationId": animation_id }),
    )
    .await
}

#[tauri::command]
pub async fn list_concept_animations(
    concept_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "list_concept_animations",
        json!({ "conceptId": concept_id }),
    )
    .await
}

sidecar_passthrough!(ask_tutor_question, "ask_tutor_question");
sidecar_passthrough!(get_learner_text_gap, "get_learner_text_gap");
sidecar_passthrough!(reverse_learner_text_gap, "reverse_learner_text_gap");

sidecar_passthrough!(preview_tutor_opening, "preview_tutor_opening");

sidecar_passthrough!(rate_tutor_answer, "rate_tutor_answer");

sidecar_passthrough!(save_tutor_answer_note, "save_tutor_answer_note");

sidecar_passthrough!(get_tutor_transcript, "get_tutor_transcript");

sidecar_passthrough!(promote_tutor_question, "promote_tutor_question");

sidecar_passthrough!(author_practice_item, "author_practice_item");

sidecar_passthrough!(request_rung_variant, "request_rung_variant");

sidecar_passthrough!(get_rung_variant_status, "get_rung_variant_status");

sidecar_passthrough!(remint_diagnostic_probe, "remint_diagnostic_probe");

sidecar_passthrough!(edit_practice_item, "edit_practice_item");

sidecar_passthrough!(retire_practice_item, "retire_practice_item");

sidecar_passthrough!(split_practice_item, "split_practice_item");

sidecar_passthrough!(list_question_queue, "list_question_queue");

sidecar_passthrough!(resolve_question_event, "resolve_question_event");

sidecar_passthrough!(request_teach_back, "request_teach_back");

sidecar_passthrough!(start_teach_back, "start_teach_back");

sidecar_passthrough!(submit_teach_back_turn, "submit_teach_back_turn");

#[tauri::command]
pub async fn goals_list(sidecar: State<'_, SidecarManager>) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "goals_list", json!({})).await
}

#[tauri::command]
pub async fn get_goal_report(
    goal_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_goal_report", json!({"goalId": goal_id})).await
}

sidecar_passthrough!(get_goal_report_series, "get_goal_report_series");

sidecar_passthrough!(goal_feasibility, "goal_feasibility");

#[tauri::command]
pub async fn get_overconfidence_list(
    goal_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "get_overconfidence_list",
        json!({"goalId": goal_id}),
    )
    .await
}

sidecar_passthrough!(get_reentry_summary, "get_reentry_summary");

sidecar_passthrough!(get_decay_pressure, "get_decay_pressure");

sidecar_passthrough!(start_overconfidence_probe, "start_overconfidence_probe");

sidecar_passthrough!(create_goal, "create_goal");

sidecar_passthrough!(generate_starter_practice, "generate_starter_practice");

sidecar_passthrough!(update_goal_status, "update_goal_status");

sidecar_passthrough!(update_goal_intent, "update_goal_intent");

#[tauri::command]
pub async fn get_exam_status(
    goal_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_exam_status", json!({"goalId": goal_id})).await
}

sidecar_passthrough!(start_exam, "start_exam");

sidecar_passthrough!(submit_exam_answer, "submit_exam_answer");

sidecar_passthrough!(start_calibration_session, "start_calibration_session");

sidecar_passthrough!(placement_self_report, "placement_self_report");

sidecar_passthrough!(start_quick_check, "start_quick_check");

// Daily-loop DL1: the finite daily plan (spec_daily_loop_v1.md §6, §7).
sidecar_passthrough!(get_daily_plan, "get_daily_plan");

sidecar_passthrough!(set_plan_minutes, "set_plan_minutes");

sidecar_passthrough!(next_plan_item, "next_plan_item");

sidecar_passthrough!(plan_reading_ended, "plan_reading_ended");

sidecar_passthrough!(plan_keep_going, "plan_keep_going");

sidecar_passthrough!(plan_more_new, "plan_more_new");

sidecar_passthrough!(plan_learner_pick, "plan_learner_pick");

// Instruct hand-off IH3: "Something else would help" (the options, then the chosen action).
sidecar_passthrough!(plan_something_else_options, "plan_something_else_options");
sidecar_passthrough!(plan_something_else, "plan_something_else");

// Canonical sources (spec_source_practice_and_probes_v1): proposals, passages,
// comparisons, textbook-exercise imports and the tutor's tool runs. Desktop only.
sidecar_passthrough!(find_practice, "find_practice");
sidecar_passthrough!(record_proposal_impressions, "record_proposal_impressions");
sidecar_passthrough!(import_source_exercise, "import_source_exercise");
sidecar_passthrough!(get_source_exercise_import, "get_source_exercise_import");
sidecar_passthrough!(run_source_tool, "run_source_tool");
sidecar_passthrough!(record_source_offer_shown, "record_source_offer_shown");
sidecar_passthrough!(find_sources, "find_sources");

sidecar_passthrough!(get_today_headline, "get_today_headline");

// Daily-loop DL2: the single intent control and deadlines (spec_daily_loop_v1.md §5).
sidecar_passthrough!(get_intent, "get_intent");

sidecar_passthrough!(set_intent, "set_intent");

sidecar_passthrough!(set_intent_deadline, "set_intent_deadline");

#[tauri::command]
pub async fn get_calibration_session(
    calibration_session_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "get_calibration_session",
        json!({"calibrationSessionId": calibration_session_id}),
    )
    .await
}

#[tauri::command]
pub async fn stop_calibration_session(
    calibration_session_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "stop_calibration_session",
        json!({"calibrationSessionId": calibration_session_id}),
    )
    .await
}

sidecar_passthrough!(finish_exam, "finish_exam");

#[tauri::command]
pub async fn begin_probe_dialogue(
    learning_object_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "begin_probe_dialogue",
        json!({"learningObjectId": learning_object_id}),
    )
    .await
}

#[tauri::command]
pub async fn next_probe_dialogue_turn(
    dialogue_state: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "next_probe_dialogue_turn",
        json!({"dialogueState": dialogue_state}),
    )
    .await
}

#[tauri::command]
pub async fn record_probe_dialogue_turn(
    dialogue_state: String,
    presentation_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "record_probe_dialogue_turn",
        json!({"dialogueState": dialogue_state, "presentationId": presentation_id}),
    )
    .await
}

#[tauri::command]
pub async fn end_probe_dialogue(
    dialogue_state: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "end_probe_dialogue",
        json!({"dialogueState": dialogue_state}),
    )
    .await
}

sidecar_passthrough!(present_claims, "present_claims");

sidecar_passthrough!(respond_claim, "respond_claim");

#[tauri::command]
pub async fn dismiss_claim(
    presentation_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "dismiss_claim",
        json!({"presentationId": presentation_id}),
    )
    .await
}

#[tauri::command]
pub async fn get_review_log(sidecar: State<'_, SidecarManager>) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_review_log", json!({})).await
}

// `factor_id` and `session_id` are optional: the factor the repair was opened for and
// the session whose "Not now" applies at the entry.
#[tauri::command]
pub async fn start_remediation(
    misconception_id: String,
    factor_id: Option<String>,
    session_id: Option<String>,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "start_remediation",
        json!({"misconceptionId": misconception_id, "factorId": factor_id, "sessionId": session_id}),
    )
    .await
}

#[tauri::command]
pub async fn prescribe_remediation(
    episode_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "prescribe_remediation",
        json!({"episodeId": episode_id}),
    )
    .await
}

#[tauri::command]
pub async fn start_remediation_treatment(
    episode_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(
        sidecar,
        "start_remediation_treatment",
        json!({"episodeId": episode_id}),
    )
    .await
}

sidecar_passthrough!(get_forecast_track_record, "get_forecast_track_record");

#[tauri::command]
pub async fn get_answer_calibration(
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_answer_calibration", json!({})).await
}

sidecar_passthrough!(propose_graph_edits, "propose_graph_edits");

sidecar_passthrough!(queue_restructure_request, "queue_restructure_request");

sidecar_passthrough!(resolve_edge_direction, "resolve_edge_direction");

#[tauri::command]
pub async fn get_facet_detail(
    facet_id: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "get_facet_detail", json!({"facetId": facet_id})).await
}

#[tauri::command]
pub async fn list_facets(sidecar: State<'_, SidecarManager>) -> Result<Value, CommandError> {
    blocking_sidecar_call(sidecar, "list_facets", json!({})).await
}

sidecar_passthrough!(preview_knowledge_map, "preview_knowledge_map");

sidecar_passthrough!(preview_blueprint_readiness, "preview_blueprint_readiness");

// adjudication.* (diagnosis adjudication store, spec_diagnostic_augmentation §2 A4):
// the queue that decides which attempt is worth a verdict, the append-only write
// path, and the B5 scoreboard the overlay tallies at the top.
sidecar_passthrough!(adjudication_queue, "adjudication.queue");
sidecar_passthrough!(adjudication_record, "adjudication.record");
sidecar_passthrough!(adjudication_scoreboard, "adjudication.scoreboard");

// reader.* (minimal bidirectional reader dialogue, U-033)
sidecar_passthrough!(reader_ask, "reader.ask");
sidecar_passthrough!(reader_ask_history, "reader.ask_history");
sidecar_passthrough!(reader_set_answer_mode, "reader.set_answer_mode");
sidecar_passthrough!(reader_present_question, "reader.present_question");
sidecar_passthrough!(reader_submit_question, "reader.submit_question");
sidecar_passthrough!(reader_skip_question, "reader.skip_question");
sidecar_passthrough!(reader_choose_disposition, "reader.choose_disposition");
sidecar_passthrough!(reader_restore_source, "reader.restore_source");
sidecar_passthrough!(reader_prompt_contract, "reader.prompt_contract");
// reader.* (P3 slice 1: render views, block health, annotations, capture/outbox)
sidecar_passthrough!(reader_render_view, "reader.render_view");
sidecar_passthrough!(reader_guide_plan, "reader.guide_plan");
sidecar_passthrough!(reader_saved_place, "reader.saved_place");
sidecar_passthrough!(reader_pdf_view, "reader.pdf_view");
sidecar_passthrough!(reader_watch_plan, "reader.watch_plan");
sidecar_passthrough!(
    reader_author_section_question,
    "reader.author_section_question"
);
sidecar_passthrough!(
    reader_authored_question_action,
    "reader.authored_question_action"
);
sidecar_passthrough!(reader_get_progress, "reader.get_progress");
sidecar_passthrough!(reader_mark_section_progress, "reader.mark_section_progress");
sidecar_passthrough!(
    reader_escalate_authored_question,
    "reader.escalate_authored_question"
);
sidecar_passthrough!(reader_import_exercise, "reader.import_exercise");
sidecar_passthrough!(
    reader_exercise_import_status,
    "reader.exercise_import_status"
);
sidecar_passthrough!(reader_search_sources, "reader.search_sources");
// Local contextual retrieval P1: an opened library search result (a relevance signal).
sidecar_passthrough!(reader_retrieval_open, "reader.retrieval_open");
sidecar_passthrough!(reader_manual_anchor, "reader.manual_anchor");
// reader.* (reader workbench RW1a: inquiry status, reconnect and its
// passage-scoped quick check, and the Reader's funnel activity)
sidecar_passthrough!(reader_set_inquiry_status, "reader.set_inquiry_status");
sidecar_passthrough!(reader_reconnect_answer, "reader.reconnect_answer");
sidecar_passthrough!(reader_inquiry_question, "reader.inquiry_question");
sidecar_passthrough!(reader_inquiry_question_action, "reader.inquiry_question_action");
sidecar_passthrough!(reader_log_activity, "reader.log_activity");
// reader.* (reader workbench RW3a: margin cues from the Guide)
sidecar_passthrough!(reader_cue_action, "reader.cue_action");
sidecar_passthrough!(reader_cue_preferences, "reader.cue_preferences");
sidecar_passthrough!(reader_set_cue_preferences, "reader.set_cue_preferences");
// reader.* (reader workbench RW3b: discovered cues): desktop only.
sidecar_passthrough!(reader_cue_discovery, "reader.cue_discovery");
sidecar_passthrough!(reader_cue_discovery_job, "reader.cue_discovery_job");
sidecar_passthrough!(reader_cue_impressions, "reader.cue_impressions");
sidecar_passthrough!(reader_cue_tap, "reader.cue_tap");
// Reader workbench RW2a (the resumable scratchpad): desktop only.
sidecar_passthrough!(workbench_open, "workbench.open");
sidecar_passthrough!(workbench_save_step, "workbench.save_step");
sidecar_passthrough!(workbench_set_book, "workbench.set_book");
sidecar_passthrough!(workbench_leave, "workbench.leave");
sidecar_passthrough!(workbench_abandon, "workbench.abandon");
sidecar_passthrough!(workbench_reopen, "workbench.reopen");
sidecar_passthrough!(workbench_refresh_import, "workbench.refresh_import");
sidecar_passthrough!(workbench_bind, "workbench.bind");
sidecar_passthrough!(workbench_retry_import, "workbench.retry_import");
// Reader RW4b fix round 4 (R1): a picked exercise's admission, one server operation.
sidecar_passthrough!(workbench_admit, "workbench.admit");
sidecar_passthrough!(workbench_submit, "workbench.submit");
sidecar_passthrough!(workbench_session_for_attempt, "workbench.session_for_attempt");
sidecar_passthrough!(workbench_for_item, "workbench.for_item");
sidecar_passthrough!(workbench_for_source, "workbench.for_source");
// UX Phase 3: Today's unfinished problems ("Pick up a thread"): desktop only.
sidecar_passthrough!(workbench_open_problems, "workbench.open_problems");
// Reader workbench RW2b + adaptive hints H3 (checks and the help ladder): desktop only.
sidecar_passthrough!(workbench_check, "workbench.check");
sidecar_passthrough!(workbench_suggest_help, "workbench.suggest_help");
sidecar_passthrough!(workbench_request_help, "workbench.request_help");
sidecar_passthrough!(workbench_help_job, "workbench.help_job");
sidecar_passthrough!(workbench_cancel_help, "workbench.cancel_help");
sidecar_passthrough!(workbench_answer_discriminating, "workbench.answer_discriminating");
sidecar_passthrough!(workbench_set_help_style, "workbench.set_help_style");
sidecar_passthrough!(workbench_help_state, "workbench.help_state");
// Reader workbench RW2c (what helps this learner): desktop only.
sidecar_passthrough!(workbench_show_example, "workbench.show_example");
sidecar_passthrough!(workbench_another_passage, "workbench.another_passage");
sidecar_passthrough!(workbench_compare_offer, "workbench.compare_offer");
sidecar_passthrough!(workbench_compare_methods, "workbench.compare_methods");
// Reader workbench RW6a ("Last time here" and Wrap up): desktop only.
sidecar_passthrough!(reader_recap, "reader.recap");
sidecar_passthrough!(reader_recap_event, "reader.recap_event");
sidecar_passthrough!(reader_wrap_up, "reader.wrap_up");
sidecar_passthrough!(reader_wrap_up_offer, "reader.wrap_up_offer");
// Reader workbench RW6b part 1 (cold follow-ups: undo, undo all, restore): desktop only.
sidecar_passthrough!(reader_followup_undo, "reader.followup_undo");
sidecar_passthrough!(reader_followup_undo_all, "reader.followup_undo_all");
sidecar_passthrough!(reader_followup_restore, "reader.followup_restore");
// Reader workbench RW1b (the intent box and active reading): desktop only.
sidecar_passthrough!(reader_route_intent, "reader.route_intent");
sidecar_passthrough!(reader_intent_routing, "reader.intent_routing");
sidecar_passthrough!(reader_intent_outcome, "reader.intent_outcome");
sidecar_passthrough!(reader_active_question, "reader.active_question");
sidecar_passthrough!(reader_active_question_status, "reader.active_question_status");
sidecar_passthrough!(reader_active_question_action, "reader.active_question_action");
sidecar_passthrough!(reader_reconstruct, "reader.reconstruct");
sidecar_passthrough!(reader_reconstruct_undo, "reader.reconstruct_undo");
// Reader workbench RW4a (ask your library, its notes, compare and the tutor): desktop only.
sidecar_passthrough!(reader_library_ask, "reader.library_ask");
sidecar_passthrough!(reader_library_ask_notes, "reader.library_ask_notes");
sidecar_passthrough!(reader_library_compare, "reader.library_compare");
sidecar_passthrough!(reader_library_ask_tutor, "reader.library_ask_tutor");
sidecar_passthrough!(reader_library_job, "reader.library_job");
sidecar_passthrough!(reader_library_job_cancel, "reader.library_job_cancel");
// Reader CA3: the ask box's reading of named books, and the learner's change of it.
sidecar_passthrough!(reader_compare_scope, "reader.compare_scope");
sidecar_passthrough!(reader_compare_scope_correction, "reader.compare_scope_correction");
// Reader workbench RW4b (exercises from my sources: the view, the fallback): desktop only.
sidecar_passthrough!(reader_exercise_candidates, "reader.exercise_candidates");
sidecar_passthrough!(reader_find_exercises, "reader.find_exercises");
// Reader workbench RW4d (keep a comparison, remove it, reopen it, its marks): desktop only.
sidecar_passthrough!(reader_library_compare_keep, "reader.library_compare_keep");
sidecar_passthrough!(reader_library_compare_remove, "reader.library_compare_remove");
sidecar_passthrough!(reader_library_compare_reopen, "reader.library_compare_reopen");
sidecar_passthrough!(reader_kept_comparisons, "reader.kept_comparisons");
// Reader workbench RW7a (reading paths in the Guide: the view, the depth, overrides): desktop only.
sidecar_passthrough!(reader_reading_path, "reader.reading_path");
sidecar_passthrough!(reader_reading_path_set_depth, "reader.reading_path_set_depth");
sidecar_passthrough!(reader_reading_path_override, "reader.reading_path_override");
// Reader CA5a (find this section in my other books: the correspondents read, the
// peek and its "not about this"): desktop only.
sidecar_passthrough!(reader_correspondents, "reader.correspondents");
sidecar_passthrough!(reader_correspondent_peek, "reader.correspondent_peek");
sidecar_passthrough!(reader_correspondent_dismiss, "reader.correspondent_dismiss");
// Reader CA5: also in your books (the line's hide preferences; Settings brings it back).
sidecar_passthrough!(reader_correspondence_preferences, "reader.correspondence_preferences");
sidecar_passthrough!(reader_set_correspondence_preferences, "reader.set_correspondence_preferences");
// Deliverable curriculum C0b (the deliverable's scope, its path across books, the
// Guide's slice, overrides, "Am I ready?", "also about"): desktop only.
sidecar_passthrough!(curriculum_deliverables, "curriculum.deliverables");
sidecar_passthrough!(curriculum_create_deliverable, "curriculum.create_deliverable");
sidecar_passthrough!(curriculum_set_scope, "curriculum.set_scope");
sidecar_passthrough!(curriculum_scope, "curriculum.scope");
sidecar_passthrough!(curriculum_scope_decide, "curriculum.scope_decide");
sidecar_passthrough!(curriculum_set_depth, "curriculum.set_depth");
sidecar_passthrough!(curriculum_guide_slice, "curriculum.guide_slice");
sidecar_passthrough!(curriculum_path_override, "curriculum.path_override");
sidecar_passthrough!(curriculum_ready_check, "curriculum.ready_check");
sidecar_passthrough!(curriculum_also_about, "curriculum.also_about");
// Curriculum C2: your notes, linked (desktop only).
sidecar_passthrough!(notes_path, "notes.path");
sidecar_passthrough!(notes_marks, "notes.marks");
sidecar_passthrough!(notes_passages, "notes.passages");
sidecar_passthrough!(notes_search, "notes.search");
sidecar_passthrough!(notes_link, "notes.link");
sidecar_passthrough!(notes_decide, "notes.decide");
sidecar_passthrough!(notes_hidden, "notes.hidden");
// Curriculum C5: the opt-in for your linked notes to steer suggestions (Settings; desktop only).
sidecar_passthrough!(notes_set_gaps, "notes.set_gaps");
// Reader workbench v2: desks, pads, the union read, the companion's history and the due checks
// (desktop only; no component calls them yet).
sidecar_passthrough!(desk_state, "desk.state");
sidecar_passthrough!(desk_apply, "desk.apply");
sidecar_passthrough!(pad_get, "pad.get");
sidecar_passthrough!(pad_list, "pad.list");
sidecar_passthrough!(pad_apply, "pad.apply");
sidecar_passthrough!(passage_union_range, "passage.union_range");
// RD4 fix round: a range of a reading as the source has it (desktop only).
sidecar_passthrough!(passage_content, "passage.content");
// RD5: the split menu's promoted rows, their job, and What this knows (desktop only).
sidecar_passthrough!(passage_promoted, "passage.promoted");
sidecar_passthrough!(passage_promoted_job, "passage.promoted_job");
sidecar_passthrough!(passage_promoted_cancel, "passage.promoted_cancel");
sidecar_passthrough!(passage_knows, "passage.knows");
sidecar_passthrough!(companion_history, "companion.history");
sidecar_passthrough!(checks_due_for, "checks.due_for");
// Reader workbench v2: the companion's ask as a polled job, and search in context (desktop only; no component
// calls them yet).
sidecar_passthrough!(companion_ask, "companion.ask");
sidecar_passthrough!(companion_ask_job, "companion.ask_job");
sidecar_passthrough!(companion_ask_cancel, "companion.ask_cancel");
sidecar_passthrough!(search_everything, "search.everything");
sidecar_passthrough!(search_job, "search.job");
// Notebook runtime: sandboxed marimo sessions behind their frame proxies (desktop only; no component calls them
// yet).
sidecar_passthrough!(notebook_open, "notebook.open");
sidecar_passthrough!(notebook_status, "notebook.status");
sidecar_passthrough!(notebook_close, "notebook.close");
sidecar_passthrough!(notebook_release, "notebook.release");
sidecar_passthrough!(notebook_run_cells, "notebook.run_cells");
// Reader workbench v2 RD4: submitting a block, proposals and their labels, the desk drain and carried questions
// (desktop only; no component calls them yet).
sidecar_passthrough!(pad_submit_block, "pad.submit_block");
sidecar_passthrough!(pad_proposals, "pad.proposals");
sidecar_passthrough!(proposal_label, "proposal.label");
sidecar_passthrough!(pad_drain, "pad.drain");
sidecar_passthrough!(carried_carry, "carried.carry");
sidecar_passthrough!(carried_list, "carried.list");
sidecar_passthrough!(carried_mark, "carried.mark");
// Reader workbench v2 RD6: the goal band, the goal lens and read it anyway on a section, plus the deliverable's
// path view (curriculum.path; judge: true starts the coverage and judgment it owes): desktop only.
sidecar_passthrough!(goal_band, "goal.band");
sidecar_passthrough!(goal_lens, "goal.lens");
sidecar_passthrough!(goal_section_choice, "goal.section_choice");
// The desk's goal chooser: each active goal in the learner's words, a held topic's name masked.
sidecar_passthrough!(goal_choices, "goal.choices");
sidecar_passthrough!(curriculum_path, "curriculum.path");
// Reader workbench v2 RD8a: the learner's ink and reading it as a polled job (desktop only; no component calls
// them yet).
sidecar_passthrough!(ink_save, "ink.save");
sidecar_passthrough!(ink_erase, "ink.erase");
sidecar_passthrough!(ink_list, "ink.list");
sidecar_passthrough!(ink_transcribe, "ink.transcribe");
sidecar_passthrough!(ink_transcribe_job, "ink.transcribe_job");
sidecar_passthrough!(ink_transcribe_cancel, "ink.transcribe_cancel");
// Teacher TE1: a lesson (lesson.turn is every model-calling step; lesson.view resumes): desktop only.
sidecar_passthrough!(lesson_turn, "lesson.turn");
sidecar_passthrough!(lesson_view, "lesson.view");
// Teacher TE2-log: the lesson screen's activity intervals (logging only; desktop only).
sidecar_passthrough!(lesson_activity, "lesson.activity");
// Teacher TE2: a typed goal's resolution and Today's open lessons (no lesson written; desktop only). Lessons LS1b: the
// resolution answers at once with a polled job (off the sidecar's serial loop), read with lesson.goal_job.
sidecar_passthrough!(lesson_goal, "lesson.goal");
sidecar_passthrough!(lesson_goal_job, "lesson.goal_job");
// Lessons LS3: the lesson outbox's inputs whose words are still the learner's, and their discard (model-free).
sidecar_passthrough!(lesson_pending_inputs, "lesson.pending_inputs");
sidecar_passthrough!(lesson_input_release, "lesson.input_release");
sidecar_passthrough!(lesson_open_lessons, "lesson.open_lessons");
// Reader workbench RD9a: the lessons a lesson window's tab and the path view name (no model call; desktop only).
sidecar_passthrough!(lesson_list, "lesson.list");
// Reader workbench v2 RD10: follow-along and suggested video chapters (the chapters judge as a polled job; desktop
// only).
sidecar_passthrough!(reader_follow_along, "reader.follow_along");
sidecar_passthrough!(chapters_list, "chapters.list");
sidecar_passthrough!(chapters_suggest, "chapters.suggest");
sidecar_passthrough!(chapters_job, "chapters.job");
sidecar_passthrough!(chapters_cancel, "chapters.cancel");
sidecar_passthrough!(chapters_decide, "chapters.decide");
// Reader workbench RD7: the inline administration of a due check (spec §12.6): desktop only.
sidecar_passthrough!(check_begin_inline, "check.begin_inline");
sidecar_passthrough!(check_protect_more, "check.protect_more");
sidecar_passthrough!(check_expose, "check.expose");
sidecar_passthrough!(check_submit_inline, "check.submit_inline");
sidecar_passthrough!(check_abandon_inline, "check.abandon_inline");
sidecar_passthrough!(check_open_inline, "check.open_inline");
// Teacher TE1b: Today's lesson suggestion card and the learner's one response to it: desktop only.
sidecar_passthrough!(lesson_suggestion, "lesson.suggestion");
sidecar_passthrough!(lesson_suggestion_respond, "lesson.suggestion_respond");
// Reader CA6 (side by side: one section of the other book for the second pane): desktop only.
sidecar_passthrough!(reader_side_by_side_section, "reader.side_by_side_section");
// Reader workbench RW5a (explorable figures: build, "not right?", the source's
// figures, predictions and "what changed?"): desktop only.
sidecar_passthrough!(reader_figure_request, "reader.figure_request");
// Reader RW5d P1 ("show me": FigureRequestV1, one request for every host): desktop only.
sidecar_passthrough!(figure_request, "figure.request");
// Reader RW5d P2b (rich figures, the Manim half: cancel a rich build; the standing opt-in): desktop only.
sidecar_passthrough!(figure_rich_cancel, "figure.rich_cancel");
// Reader RW5d P2b (Codex review F9): try a rich build again that ended with no row: desktop only.
sidecar_passthrough!(figure_rich_retry, "figure.rich_retry");
sidecar_passthrough!(figure_manim_opt_in, "figure.manim_opt_in");
// Reader RW5d P3 (figures as a help kind: a check on your own's take step, and
// opening a stored figure on an attempt host): desktop only.
sidecar_passthrough!(figure_take_step, "figure.take_step");
sidecar_passthrough!(figure_open, "figure.open");
sidecar_passthrough!(reader_figure_revise, "reader.figure_revise");
sidecar_passthrough!(reader_figure_recheck, "reader.figure_recheck");
sidecar_passthrough!(reader_figure_job, "reader.figure_job");
sidecar_passthrough!(reader_figure_job_cancel, "reader.figure_job_cancel");
sidecar_passthrough!(reader_figures, "reader.figures");
sidecar_passthrough!(reader_figure_predict, "reader.figure_predict");
sidecar_passthrough!(reader_figure_explain, "reader.figure_explain");
// Adaptive difficulty AD2+AD3 (the Reader's randomized dose offer and its uptake rows,
// an LO's readiness lines, "why this item"): desktop only.
sidecar_passthrough!(reader_dose_offer, "reader.dose_offer");
sidecar_passthrough!(reader_dose_offer_event, "reader.dose_offer_event");
sidecar_passthrough!(adaptive_difficulty_readiness, "adaptive_difficulty.readiness");
sidecar_passthrough!(adaptive_difficulty_why_item, "adaptive_difficulty.why_item");
sidecar_passthrough!(reader_block_original_region, "reader.block_original_region");
// Reader CA1 (the problem as printed): the item's crop view and the transcription
// report; desktop only (no phone RPC in v1, D20).
sidecar_passthrough!(practice_as_printed, "practice.as_printed");
sidecar_passthrough!(practice_report_transcription, "practice.report_transcription");
sidecar_passthrough!(reader_capture, "reader.capture");
sidecar_passthrough!(reader_edit_annotation, "reader.edit_annotation");
sidecar_passthrough!(
    reader_delete_intent_annotation,
    "reader.delete_intent_annotation"
);
// reader-pdf-selection: undo a highlight's delete (a withdrawing event).
sidecar_passthrough!(reader_restore_annotation, "reader.restore_annotation");
sidecar_passthrough!(reader_reanchor, "reader.reanchor");
sidecar_passthrough!(reader_source_annotations, "reader.source_annotations");
sidecar_passthrough!(reader_drain_outbox, "reader.drain_outbox");
// P3 slice 2: palette + demand-paged synthesis + source objects.
sidecar_passthrough!(reader_invoke_preset, "reader.invoke_preset");
sidecar_passthrough!(reader_set_mode, "reader.set_mode");
sidecar_passthrough!(reader_question_control, "reader.question_control");
sidecar_passthrough!(reader_retry_request, "reader.retry_request");
sidecar_passthrough!(reader_source_requests, "reader.source_requests");
sidecar_passthrough!(reader_source_objects, "reader.source_objects");
sidecar_passthrough!(reader_proposal_inbox, "reader.proposal_inbox");
sidecar_passthrough!(reader_accept_proposal, "reader.accept_proposal");
sidecar_passthrough!(reader_reject_proposal, "reader.reject_proposal");
// P3 slice 3: authoring + coach + maintenance, arcs + depth + primes, restoration.
sidecar_passthrough!(reader_author_qa, "reader.author_qa");
sidecar_passthrough!(reader_coach_lint, "reader.coach_lint");
sidecar_passthrough!(reader_arc, "reader.arc");
sidecar_passthrough!(reader_set_depth_policy, "reader.set_depth_policy");
sidecar_passthrough!(reader_pause_arc, "reader.pause_arc");
// WB3: Reading Path v3, Quest posture, Knowledge Map transparency, FormulaDAG & In-Text Flow,
// Accumulating Pads & Craft, and Daily Adherence & Practice Craft.
sidecar_passthrough!(desk_set_posture, "desk.set_posture");
sidecar_passthrough!(goal_set_posture, "goal.set_posture");
sidecar_passthrough!(desk_assemble_for_intent, "desk.assemble_for_intent");
sidecar_passthrough!(path_dependency_trace, "path.dependency_trace");
sidecar_passthrough!(path_pass_state, "path.pass_state");
sidecar_passthrough!(path_complete_pass1, "path.complete_pass1");
sidecar_passthrough!(knowledge_map_progress_summary, "knowledge_map.progress_summary");
sidecar_passthrough!(knowledge_map_delta_snapshot, "knowledge_map.delta_snapshot");
sidecar_passthrough!(knowledge_map_capability_receipts, "knowledge_map.capability_receipts");
sidecar_passthrough!(knowledge_map_dependency_cone, "knowledge_map.dependency_cone");
sidecar_passthrough!(source_flow_ensure_symbols, "source.flow.ensure_symbols");
sidecar_passthrough!(source_flow_symbol_job, "source.flow.symbol_job");
sidecar_passthrough!(source_flow_get_symbols, "source.flow.get_symbols");
sidecar_passthrough!(source_flow_section_bridge, "source.flow.section_bridge");
sidecar_passthrough!(source_flow_skim_facets, "source.flow.skim_facets");
sidecar_passthrough!(source_flow_fluid_peek, "source.flow.fluid_peek");
sidecar_passthrough!(source_flow_citesee_badges, "source.flow.citesee_badges");
sidecar_passthrough!(pad_compare_table_create_from_compare, "pad.compare_table.create_from_compare");
sidecar_passthrough!(pad_compare_table_add_source, "pad.compare_table.add_source");
sidecar_passthrough!(pad_compare_table_add_row, "pad.compare_table.add_row");
sidecar_passthrough!(pad_compare_table_refresh_cell, "pad.compare_table.refresh_cell");
sidecar_passthrough!(pad_spoken_transcribe, "pad.spoken.transcribe");
sidecar_passthrough!(pad_export_markdown, "pad.export_markdown");
sidecar_passthrough!(pad_sync_create, "pad.sync.create");
sidecar_passthrough!(pad_sync_unlink, "pad.sync.unlink");
sidecar_passthrough!(pad_lens_list, "pad.lens.list");
sidecar_passthrough!(pad_lens_save, "pad.lens.save");
sidecar_passthrough!(pad_lens_detect_patterns, "pad.lens.detect_patterns");
sidecar_passthrough!(pad_salience_drop, "pad.salience.drop");
sidecar_passthrough!(pad_salience_list, "pad.salience.list");
sidecar_passthrough!(pad_salience_promote, "pad.salience.promote");
sidecar_passthrough!(notebook_sandbox_eval, "notebook.sandbox.eval");
sidecar_passthrough!(adherence_launch_surface, "adherence.launch_surface");
sidecar_passthrough!(adherence_set_pause_day, "adherence.set_pause_day");
sidecar_passthrough!(adherence_set_cliffhanger, "adherence.set_cliffhanger");
sidecar_passthrough!(adherence_ambient_thread, "adherence.ambient_thread");
sidecar_passthrough!(adherence_wrap_up_summary, "adherence.wrap_up_summary");
sidecar_passthrough!(practice_defer_not_now, "practice.defer_not_now");
sidecar_passthrough!(practice_record_reaction, "practice.record_reaction");
sidecar_passthrough!(practice_motivation_anchor, "practice.motivation_anchor");
sidecar_passthrough!(figure_overlay_learner_step, "figure.overlay_learner_step");

#[cfg(test)]
mod tests {
    use super::{cli_command_succeeded, is_populate_goal_command};
    use serde_json::json;

    #[test]
    fn populate_goal_cli_calls_are_classified_as_isolated() {
        assert!(is_populate_goal_command(
            &json!({"argv": ["populate-goal", "goal_linear_algebra_ml"]})
        ));
        assert!(is_populate_goal_command(
            &json!({"argv": ["learnloop", "populate-goal", "goal_linear_algebra_ml", "--json"]})
        ));
    }

    #[test]
    fn other_cli_calls_stay_on_the_primary_sidecar() {
        assert!(!is_populate_goal_command(
            &json!({"argv": ["generate-practice", "--json"]})
        ));
        assert!(!is_populate_goal_command(&json!({"argv": []})));
        assert!(!is_populate_goal_command(&json!({})));
    }

    #[test]
    fn successful_cli_results_are_detected_from_the_camel_case_contract() {
        assert!(cli_command_succeeded(&json!({"exitCode": 0})));
        assert!(!cli_command_succeeded(&json!({"exitCode": 1})));
        assert!(!cli_command_succeeded(&json!({"exit_code": 0})));
    }
}
