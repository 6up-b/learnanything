mod commands;
mod errors;
mod frame_guard;
mod sidecar;
mod vault_watcher;

use commands::*;
use sidecar::SidecarManager;
use std::borrow::Cow;
use std::io::{Read, Seek, SeekFrom};
use tauri::Manager;
use vault_watcher::VaultWatcher;

const DEBUG_ZOOM_ENV: &str = "LEARNLOOP_TAURI_DEBUG_ZOOM";
// Upper bound on one llmedia 206 body. Media elements request the remainder
// with a follow-up range, so an open-ended `bytes=0-` never loads a whole clip
// into memory at once.
const MAX_MEDIA_RANGE_BYTES: u64 = 4 * 1024 * 1024;

// llpdf://localhost/<store-file-name> serves original source bytes from the
// vault's content-addressed store (canonical-sources/raw/). Streaming through a
// protocol keeps multi-MB PDFs off the mutex-serialized stdin JSON-RPC channel.
// Only bare content-addressed names (sha256-<hex>) are served — the store
// directory is the whole reachable surface, so no path traversal is possible.
fn llpdf_response(status: u16, body: Vec<u8>) -> tauri::http::Response<Cow<'static, [u8]>> {
    tauri::http::Response::builder()
        .status(status)
        .header("Content-Type", "application/pdf")
        .header("Access-Control-Allow-Origin", "*")
        .body(Cow::Owned(body))
        .expect("static llpdf response")
}

fn serve_llpdf(
    manager: &SidecarManager,
    uri_path: &str,
) -> tauri::http::Response<Cow<'static, [u8]>> {
    let name = uri_path.trim_start_matches('/');
    let content_addressed = name
        .strip_prefix("sha256-")
        .is_some_and(|hex| !hex.is_empty() && hex.chars().all(|c| c.is_ascii_hexdigit()));
    if !content_addressed {
        return llpdf_response(400, b"invalid store name".to_vec());
    }
    let path = manager
        .resolved_vault_path()
        .join("canonical-sources")
        .join("raw")
        .join(name);
    match std::fs::read(&path) {
        Ok(bytes) => llpdf_response(200, bytes),
        Err(_) => llpdf_response(404, b"not in originals store".to_vec()),
    }
}

// llmedia://localhost/<sha256-<hex>.mp4> serves rendered explainer animations
// from the vault's media/animations/ store. Same strict content-addressed-name
// rule as llpdf (no path traversal surface), plus Range/206 support because
// HTML5 <video> seeking issues byte-range requests.
fn llmedia_response(
    status: u16,
    body: Vec<u8>,
    extra: Option<(String, String)>,
) -> tauri::http::Response<Cow<'static, [u8]>> {
    let mut builder = tauri::http::Response::builder()
        .status(status)
        .header("Content-Type", "video/mp4")
        .header("Accept-Ranges", "bytes")
        .header("Access-Control-Allow-Origin", "*");
    if let Some((name, value)) = extra {
        builder = builder.header(name, value);
    }
    builder
        .body(Cow::Owned(body))
        .expect("static llmedia response")
}

/// Parse a `bytes=start-end` Range header against a body of `len` bytes.
/// Returns None for absent/unsupported forms (serve 200 full-body) and
/// Some(Err(())) for unsatisfiable ranges (416).
fn slice_range(len: u64, range_header: Option<&str>) -> Option<Result<(u64, u64), ()>> {
    let header = range_header?.trim();
    let spec = header.strip_prefix("bytes=")?;
    if spec.contains(',') {
        return None; // multipart ranges unsupported: fall back to 200
    }
    let (start_raw, end_raw) = spec.split_once('-')?;
    if start_raw.is_empty() {
        // suffix form: last N bytes
        let suffix: u64 = end_raw.parse().ok()?;
        if suffix == 0 || len == 0 {
            return Some(Err(()));
        }
        let start = len.saturating_sub(suffix);
        return Some(Ok((start, len - 1)));
    }
    let start: u64 = start_raw.parse().ok()?;
    let end: u64 = if end_raw.is_empty() {
        len.saturating_sub(1)
    } else {
        end_raw.parse().ok()?
    };
    if start >= len || end < start {
        return Some(Err(()));
    }
    Some(Ok((start, end.min(len.saturating_sub(1)))))
}

fn serve_llmedia(
    manager: &SidecarManager,
    uri_path: &str,
    range_header: Option<&str>,
) -> tauri::http::Response<Cow<'static, [u8]>> {
    let name = uri_path.trim_start_matches('/');
    let content_addressed = name
        .strip_prefix("sha256-")
        .and_then(|rest| rest.strip_suffix(".mp4"))
        .is_some_and(|hex| !hex.is_empty() && hex.chars().all(|c| c.is_ascii_hexdigit()));
    if !content_addressed {
        return llmedia_response(400, b"invalid animation name".to_vec(), None);
    }
    let path = manager
        .resolved_vault_path()
        .join("media")
        .join("animations")
        .join(name);
    serve_media_file(&path, range_header)
}

fn media_read_failed() -> tauri::http::Response<Cow<'static, [u8]>> {
    llmedia_response(500, b"could not read animation".to_vec(), None)
}

fn serve_media_file(
    path: &std::path::Path,
    range_header: Option<&str>,
) -> tauri::http::Response<Cow<'static, [u8]>> {
    let mut file = match std::fs::File::open(path) {
        Ok(file) => file,
        Err(_) => return llmedia_response(404, b"not in animation store".to_vec(), None),
    };
    let total = match file.metadata() {
        Ok(metadata) => metadata.len(),
        Err(_) => return media_read_failed(),
    };
    match slice_range(total, range_header) {
        None => {
            let mut bytes = Vec::new();
            if file.read_to_end(&mut bytes).is_err() {
                return media_read_failed();
            }
            llmedia_response(200, bytes, None)
        }
        Some(Err(())) => llmedia_response(
            416,
            Vec::new(),
            Some(("Content-Range".into(), format!("bytes */{total}"))),
        ),
        Some(Ok((start, requested_end))) => {
            let end = requested_end.min(start.saturating_add(MAX_MEDIA_RANGE_BYTES - 1));
            let Ok(length) = usize::try_from(end - start + 1) else {
                return llmedia_response(416, Vec::new(), None);
            };
            let mut body = vec![0; length];
            if file.seek(SeekFrom::Start(start)).is_err() || file.read_exact(&mut body).is_err() {
                return media_read_failed();
            }
            llmedia_response(
                206,
                body,
                Some((
                    "Content-Range".into(),
                    format!("bytes {start}-{end}/{total}"),
                )),
            )
        }
    }
}

fn debug_zoom_enabled() -> bool {
    std::env::var(DEBUG_ZOOM_ENV).is_ok_and(|value| {
        matches!(
            value.trim().to_ascii_lowercase().as_str(),
            "1" | "true" | "yes" | "on" | "debug"
        )
    })
}

fn main() {
    // WebKitGTK's DMA-BUF renderer intermittently drops composited tiles on
    // Linux (Intel/Mesa): toggling display on the reader rail's tab panels
    // rebuilds a compositing layer whose tile is never repainted, leaving the
    // Guide/Ask/Notes rail blank until a full relayout. Fall back to the
    // non-DMA-BUF path; honor an explicit override from the environment.
    #[cfg(target_os = "linux")]
    if std::env::var_os("WEBKIT_DISABLE_DMABUF_RENDERER").is_none() {
        std::env::set_var("WEBKIT_DISABLE_DMABUF_RENDERER", "1");
    }
    let sidecar = SidecarManager::new();
    let watcher_sidecar = sidecar.clone();
    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_opener::init())
        .manage(sidecar)
        .register_asynchronous_uri_scheme_protocol("llpdf", |ctx, request, responder| {
            let manager = ctx.app_handle().state::<SidecarManager>().inner().clone();
            tauri::async_runtime::spawn_blocking(move || {
                responder.respond(serve_llpdf(&manager, request.uri().path()));
            });
        })
        .register_asynchronous_uri_scheme_protocol("llmedia", |ctx, request, responder| {
            let manager = ctx.app_handle().state::<SidecarManager>().inner().clone();
            let range = request
                .headers()
                .get("range")
                .and_then(|value| value.to_str().ok())
                .map(|value| value.to_string());
            tauri::async_runtime::spawn_blocking(move || {
                responder.respond(serve_llmedia(&manager, request.uri().path(), range.as_deref()));
            });
        })
        .setup(move |app| {
            app.manage(VaultWatcher::start(
                app.handle().clone(),
                watcher_sidecar.clone(),
            ));
            let main_window = app
                .config()
                .app
                .windows
                .iter()
                .find(|window| window.label == "main")
                .ok_or("missing main window configuration")?;

            let window = tauri::WebviewWindowBuilder::from_config(app.handle(), main_window)?
                .zoom_hotkeys_enabled(debug_zoom_enabled())
                .build()?;
            // The sketch compartment, defense in depth (frame_guard.rs):
            // WebKit exposes `webkit.messageHandlers.ipc` to every frame and
            // wry reports each message with the top document's URL, so no
            // handler can tell a sandboxed frame from the app. On Linux every
            // invoke goes over the `ipc:` custom protocol; this path is only
            // Tauri's fallback, so it is removed.
            #[cfg(target_os = "linux")]
            window.with_webview(|platform| {
                use webkit2gtk::{UserContentManagerExt, WebViewExt};
                if let Some(manager) = platform.inner().user_content_manager() {
                    manager.unregister_script_message_handler("ipc");
                }
            })?;
            #[cfg(not(target_os = "linux"))]
            let _ = window;

            Ok(())
        })
        .invoke_handler({
            let commands: fn(tauri::ipc::Invoke<tauri::Wry>) -> bool = tauri::generate_handler![
                select_vault,
                load_vault,
                create_vault,
                get_learner_profile,
                set_learner_profile,
                get_runtime_health,
                start_session,
                adopt_session,
                get_start_summary,
                get_session,
                clear_session_checkpoint,
                end_session,
                get_today_queue,
                get_queue_revision,
                explain_practice_item,
                open_queue_item,
                get_practice_item,
                get_probe_contract,
                stop_probe_diagnosing,
                end_probe_block_for_answer,
                get_next_probe_item,
                save_practice_draft,
                practice_record_hint_reveal,
                record_ask_availability,
                record_offer_shown,
                router_objective_explain,
                practice_request_hint,
                practice_hint_job,
                practice_cancel_hint,
                practice_answer_discriminating,
                practice_set_help_style,
                recover_practice_submission,
                acknowledge_practice_submission,
                submit_attempt,
                submit_dont_know,
                skip_practice_item,
                get_feedback,
                followup_status,
                followup_next,
                followup_continue_without,
                followup_show_anyway,
                record_hypothesis_exposure,
                record_hypothesis_mark,
                get_attempt,
                get_attempt_trace_evidence,
                get_grading_clarification,
                answer_grading_clarification,
                trigger_regrade,
                record_answer_display,
                record_self_grade_disclosure,
                add_error_event,
                trigger_followup,
                rate_followup,
                report_unresolved_cause,
                submit_eliciting_response,
                contest_causal_diagnosis,
                diagnosis_status,
                record_diagnosis_feedback,
                causal_repair_status,
                causal_probe_offer_action,
                causal_probe_defer,
                causal_teach_me_now,
                start_primed_retry,
                start_guided_redo,
                inspect_entity,
                get_concept_graph,
                get_vault_tree,
                classify_ingest_source,
                get_source_roles,
                start_ingest,
                get_ingest_job,
                get_ingest_jobs,
                cancel_ingest,
                start_import_batch,
                get_ingest_batch,
                list_ingest_batches,
                cancel_ingest_batch,
                resume_ingest_batch,
                retry_synthesis,
                get_synthesis_candidate,
                get_source_library,
                preview_source_deletion,
                delete_source,
                get_source_outline,
                get_selection_preview,
                get_effective_outline,
                save_unit_selection,
                get_acquisition_preview,
                get_build_plan,
                list_source_sets,
                get_source_set,
                upsert_source_set,
                get_source_coverage,
                create_study_map,
                build_study_map,
                append_source,
                maintenance_feed,
                get_measurement_health,
                generate_commissioning_practice,
                get_review_counts,
                schedule_certification_cold_probes,
                transition_causal_probe_candidate,
                apply_integration_backfill,
                maintenance_notice_action,
                list_source_conflicts,
                resolve_source_conflict,
                resolve_apply_intent,
                exam_readiness,
                start_extraction_repair,
                read_vault_file,
                write_vault_file,
                create_vault_file,
                sqlite_tables,
                sqlite_table,
                sqlite_exec,
                sqlite_update_cell,
                sqlite_insert_row,
                sqlite_delete_row,
                get_proposals,
                get_entity_provenance,
                plan_quick_add,
                get_inbox_summary,
                list_capture_inbox,
                dismiss_capture,
                purge_capture,
                resume_capture_route,
                get_capture_media,
                confirm_quick_add,
                get_span_view,
                get_subject_registry,
                propose_facet_merge,
                list_facet_identity_actions,
                undo_facet_identity_action,
                decide_facet_reword,
                propose_graph_edits,
                queue_restructure_request,
                resolve_edge_direction,
                get_facet_detail,
                list_facets,
                preview_knowledge_map,
                preview_blueprint_readiness,
                accept_proposal_items,
                reject_proposal_items,
                reset_proposal_items,
                edit_proposal_item,
                refresh_proposal_item_validation,
                delete_proposal_item,
                run_cli_command,
                get_facet_mastery,
                get_knowledge_map,
                get_knowledge_map_history,
                get_attempt_trace,
                get_capability_grid,
                get_facet_evidence_timeline,
                set_grading_provider,
                get_settings,
                update_ai_settings,
                set_openrouter_api_key,
                update_ingest_settings,
                chatgpt_plan_status,
                add_source,
                get_ai_connection,
                connect_ai,
                source_action,
                chatgpt_plan_signin_start,
                chatgpt_plan_signin_cancel,
                chatgpt_plan_signout,
                chatgpt_plan_acknowledge_welcome,
                chatgpt_plan_resume,
                ai_use_fallback,
                detect_provider_capabilities,
                update_provider_modalities,
                set_transcription_api_key,
                set_text_recognition_api_key,
                update_animation_settings,
                get_animation_runtime,
                request_concept_animation,
                get_concept_animation_status,
                list_concept_animations,
                ask_tutor_question,
                get_learner_text_gap,
                reverse_learner_text_gap,
                preview_tutor_opening,
                rate_tutor_answer,
                save_tutor_answer_note,
                get_tutor_transcript,
                promote_tutor_question,
                list_question_queue,
                resolve_question_event,
                author_practice_item,
                request_rung_variant,
                get_rung_variant_status,
                remint_diagnostic_probe,
                edit_practice_item,
                retire_practice_item,
                split_practice_item,
                request_teach_back,
                start_teach_back,
                submit_teach_back_turn,
                goals_list,
                get_goal_report,
                get_goal_report_series,
                goal_feasibility,
                get_overconfidence_list,
                get_reentry_summary,
                get_decay_pressure,
                start_overconfidence_probe,
                create_goal,
                generate_starter_practice,
                update_goal_status,
                update_goal_intent,
                get_exam_status,
                start_exam,
                submit_exam_answer,
                finish_exam,
                start_calibration_session,
                placement_self_report,
                start_quick_check,
                get_daily_plan,
                set_plan_minutes,
                next_plan_item,
                plan_reading_ended,
                plan_keep_going,
                plan_more_new,
                plan_learner_pick,
                plan_something_else_options,
                plan_something_else,
                find_practice,
                record_proposal_impressions,
                import_source_exercise,
                get_source_exercise_import,
                run_source_tool,
                record_source_offer_shown,
                find_sources,
                get_today_headline,
                get_intent,
                set_intent,
                set_intent_deadline,
                get_calibration_session,
                stop_calibration_session,
                begin_probe_dialogue,
                next_probe_dialogue_turn,
                record_probe_dialogue_turn,
                end_probe_dialogue,
                present_claims,
                respond_claim,
                dismiss_claim,
                get_review_log,
                start_remediation,
                prescribe_remediation,
                start_remediation_treatment,
                get_forecast_track_record,
                get_answer_calibration,
                adjudication_queue,
                adjudication_record,
                adjudication_scoreboard,
                reader_ask,
                reader_ask_history,
                reader_set_answer_mode,
                reader_present_question,
                reader_submit_question,
                reader_skip_question,
                reader_choose_disposition,
                reader_restore_source,
                reader_prompt_contract,
                reader_render_view,
                reader_guide_plan,
                reader_saved_place,
                reader_pdf_view,
                reader_watch_plan,
                reader_author_section_question,
                reader_get_progress,
                reader_mark_section_progress,
                reader_authored_question_action,
                reader_escalate_authored_question,
                reader_import_exercise,
                reader_exercise_import_status,
                reader_search_sources,
                reader_retrieval_open,
                reader_manual_anchor,
                reader_set_inquiry_status,
                reader_reconnect_answer,
                reader_inquiry_question,
                reader_inquiry_question_action,
                reader_log_activity,
                reader_cue_action,
                reader_cue_preferences,
                reader_set_cue_preferences,
                reader_cue_discovery,
                reader_cue_discovery_job,
                reader_cue_impressions,
                reader_cue_tap,
                workbench_open,
                workbench_save_step,
                workbench_set_book,
                workbench_leave,
                workbench_abandon,
                workbench_reopen,
                workbench_refresh_import,
                workbench_bind,
                workbench_retry_import,
                workbench_admit,
                workbench_submit,
                workbench_session_for_attempt,
                workbench_for_item,
                workbench_for_source,
                workbench_open_problems,
                workbench_check,
                workbench_suggest_help,
                workbench_request_help,
                workbench_help_job,
                workbench_cancel_help,
                workbench_answer_discriminating,
                workbench_set_help_style,
                workbench_help_state,
                workbench_show_example,
                workbench_another_passage,
                workbench_compare_offer,
                workbench_compare_methods,
                reader_recap,
                reader_recap_event,
                reader_wrap_up,
                reader_wrap_up_offer,
                reader_followup_undo,
                reader_followup_undo_all,
                reader_followup_restore,
                reader_route_intent,
                reader_intent_routing,
                reader_intent_outcome,
                reader_active_question,
                reader_active_question_status,
                reader_active_question_action,
                reader_reconstruct,
                reader_reconstruct_undo,
                reader_library_ask,
                reader_library_ask_notes,
                reader_library_compare,
                reader_library_ask_tutor,
                reader_library_job,
                reader_library_job_cancel,
                reader_compare_scope,
                reader_compare_scope_correction,
                reader_exercise_candidates,
                reader_find_exercises,
                reader_library_compare_keep,
                reader_library_compare_remove,
                reader_library_compare_reopen,
                reader_kept_comparisons,
                reader_reading_path,
                reader_reading_path_set_depth,
                reader_reading_path_override,
                reader_correspondents,
                reader_correspondent_peek,
                reader_correspondent_dismiss,
                reader_correspondence_preferences,
                reader_set_correspondence_preferences,
                curriculum_deliverables,
                curriculum_create_deliverable,
                curriculum_set_scope,
                curriculum_scope,
                curriculum_scope_decide,
                curriculum_set_depth,
                curriculum_guide_slice,
                curriculum_path_override,
                curriculum_ready_check,
                curriculum_also_about,
                notes_path,
                notes_marks,
                notes_passages,
                notes_search,
                notes_link,
                notes_decide,
                notes_hidden,
                notes_set_gaps,
                desk_state,
                desk_apply,
                pad_get,
                pad_list,
                pad_apply,
                passage_union_range,
                passage_content,
                passage_promoted,
                passage_promoted_job,
                passage_promoted_cancel,
                passage_knows,
                companion_history,
                checks_due_for,
                companion_ask,
                companion_ask_job,
                companion_ask_cancel,
                search_everything,
                search_job,
                notebook_open,
                notebook_status,
                notebook_close,
                notebook_release,
                notebook_run_cells,
                pad_submit_block,
                pad_proposals,
                proposal_label,
                pad_drain,
                carried_carry,
                carried_list,
                carried_mark,
                goal_band,
                goal_lens,
                goal_section_choice,
                goal_choices,
                curriculum_path,
                ink_save,
                ink_erase,
                ink_list,
                ink_transcribe,
                ink_transcribe_job,
                ink_transcribe_cancel,
                lesson_turn,
                lesson_view,
                lesson_activity,
                lesson_goal,
                lesson_goal_job,
                lesson_pending_inputs,
                lesson_input_release,
                lesson_open_lessons,
                lesson_list,
                reader_follow_along,
                chapters_list,
                chapters_suggest,
                chapters_job,
                chapters_cancel,
                chapters_decide,
                check_begin_inline,
                check_protect_more,
                check_expose,
                check_submit_inline,
                check_abandon_inline,
                check_open_inline,
                lesson_suggestion,
                lesson_suggestion_respond,
                reader_side_by_side_section,
                reader_figure_request,
                figure_request,
                figure_rich_cancel,
                figure_rich_retry,
                figure_manim_opt_in,
                figure_take_step,
                figure_open,
                reader_figure_revise,
                reader_figure_recheck,
                reader_figure_job,
                reader_figure_job_cancel,
                reader_figures,
                reader_figure_predict,
                reader_figure_explain,
                reader_dose_offer,
                reader_dose_offer_event,
                adaptive_difficulty_readiness,
                adaptive_difficulty_why_item,
                reader_block_original_region,
                practice_as_printed,
                practice_lesson_reply_line,
                practice_report_transcription,
                reader_capture,
                reader_edit_annotation,
                reader_delete_intent_annotation,
                reader_restore_annotation,
                reader_reanchor,
                reader_source_annotations,
                reader_drain_outbox,
                reader_invoke_preset,
                reader_set_mode,
                reader_question_control,
                reader_retry_request,
                reader_source_requests,
                reader_source_objects,
                reader_proposal_inbox,
                reader_accept_proposal,
                reader_reject_proposal,
                reader_author_qa,
                reader_coach_lint,
                reader_arc,
                reader_set_depth_policy,
                desk_set_posture,
                goal_set_posture,
                desk_assemble_for_intent,
                path_dependency_trace,
                path_pass_state,
                path_complete_pass1,
                knowledge_map_progress_summary,
                knowledge_map_delta_snapshot,
                knowledge_map_capability_receipts,
                knowledge_map_dependency_cone,
                source_flow_ensure_symbols,
                source_flow_symbol_job,
                source_flow_get_symbols,
                source_flow_section_bridge,
                source_flow_skim_facets,
                source_flow_fluid_peek,
                source_flow_citesee_badges,
                pad_compare_table_create_from_compare,
                pad_compare_table_add_source,
                pad_compare_table_add_row,
                pad_compare_table_refresh_cell,
                pad_spoken_transcribe,
                pad_export_markdown,
                pad_sync_create,
                pad_sync_unlink,
                pad_lens_list,
                pad_lens_save,
                pad_lens_detect_patterns,
                pad_salience_drop,
                pad_salience_list,
                pad_salience_promote,
                notebook_sandbox_eval,
                adherence_launch_surface,
                adherence_set_pause_day,
                adherence_set_cliffhanger,
                adherence_ambient_thread,
                adherence_wrap_up_summary,
                practice_defer_not_now,
                practice_record_reaction,
                practice_motivation_anchor,
                figure_overlay_learner_step,
                reader_pause_arc
            ];
            // The sketch compartment, defense in depth: a LearnLoop command
            // whose Origin and Referer aren't the app's own document's (an
            // opaque-origin frame, a worker or frame URL, a foreign origin and,
            // on Linux only, an omitted header) is refused before it runs
            // (frame_guard.rs says why absent headers pass where Tauri's
            // script-message fallback is registered, and what this can't
            // cover: a replaced same-origin Referer). Each refusal is one
            // stderr line, so a refused app call is visible.
            move |invoke| {
                if let Some(reason) = frame_guard::refusal_reason(invoke.message.headers()) {
                    eprintln!(
                        "frame_guard: refused command={} reason={reason}",
                        invoke.message.command()
                    );
                    invoke.resolver.reject(format!("refused: {reason}"));
                    return true;
                }
                commands(invoke)
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running LearnLoop");
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn llpdf_rejects_non_content_addressed_names() {
        let manager = SidecarManager::new();
        for name in [
            "/../../etc/passwd",
            "/sha256-XYZ",
            "/sha256-",
            "/notahash",
            "/sha256-abc/../x",
            "/",
        ] {
            assert_eq!(serve_llpdf(&manager, name).status(), 400, "{name}");
        }
    }

    #[test]
    fn llpdf_404s_for_absent_store_file() {
        let manager = SidecarManager::new();
        assert_eq!(serve_llpdf(&manager, "/sha256-deadbeef").status(), 404);
    }

    #[test]
    fn llmedia_rejects_non_content_addressed_names() {
        let manager = SidecarManager::new();
        for name in [
            "/../../etc/passwd",
            "/sha256-XYZ.mp4",
            "/sha256-.mp4",
            "/sha256-deadbeef",
            "/sha256-deadbeef.mkv",
            "/notahash.mp4",
            "/sha256-abc/../x.mp4",
            "/",
        ] {
            assert_eq!(serve_llmedia(&manager, name, None).status(), 400, "{name}");
        }
    }

    #[test]
    fn llmedia_404s_for_absent_animation() {
        let manager = SidecarManager::new();
        assert_eq!(
            serve_llmedia(&manager, "/sha256-deadbeef.mp4", None).status(),
            404
        );
    }

    fn content_range(response: &tauri::http::Response<Cow<'static, [u8]>>) -> String {
        response.headers()["Content-Range"].to_str().unwrap().to_string()
    }

    #[test]
    fn llmedia_serves_bounded_ranges_from_a_real_file() {
        let dir = std::env::temp_dir().join(format!("learnloop-llmedia-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let path = dir.join("sha256-ab.mp4");
        let total = MAX_MEDIA_RANGE_BYTES + 100;
        let bytes: Vec<u8> = (0..total).map(|index| (index % 251) as u8).collect();
        std::fs::write(&path, &bytes).unwrap();

        let open_ended = serve_media_file(&path, Some("bytes=0-"));
        assert_eq!(open_ended.status(), 206);
        assert_eq!(open_ended.body().len() as u64, MAX_MEDIA_RANGE_BYTES);
        assert_eq!(
            content_range(&open_ended),
            format!("bytes 0-{}/{total}", MAX_MEDIA_RANGE_BYTES - 1)
        );

        let remainder = serve_media_file(&path, Some(&format!("bytes={MAX_MEDIA_RANGE_BYTES}-")));
        assert_eq!(remainder.status(), 206);
        assert_eq!(remainder.body().as_ref(), &bytes[MAX_MEDIA_RANGE_BYTES as usize..]);
        assert_eq!(
            content_range(&remainder),
            format!("bytes {MAX_MEDIA_RANGE_BYTES}-{}/{total}", total - 1)
        );

        let middle = serve_media_file(&path, Some("bytes=10-19"));
        assert_eq!(middle.body().as_ref(), &bytes[10..20]);
        assert_eq!(content_range(&middle), format!("bytes 10-19/{total}"));

        let suffix = serve_media_file(&path, Some("bytes=-5"));
        assert_eq!(suffix.body().as_ref(), &bytes[(total - 5) as usize..]);

        let past_end = serve_media_file(&path, Some(&format!("bytes={total}-")));
        assert_eq!(past_end.status(), 416);
        assert_eq!(content_range(&past_end), format!("bytes */{total}"));

        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn slice_range_math() {
        // Absent / malformed / multipart headers -> whole-body 200.
        assert_eq!(slice_range(100, None), None);
        assert_eq!(slice_range(100, Some("chunks=0-1")), None);
        assert_eq!(slice_range(100, Some("bytes=0-10,20-30")), None);
        // Normal forms.
        assert_eq!(slice_range(100, Some("bytes=0-49")), Some(Ok((0, 49))));
        assert_eq!(slice_range(100, Some("bytes=50-")), Some(Ok((50, 99))));
        assert_eq!(slice_range(100, Some("bytes=-10")), Some(Ok((90, 99))));
        // End clamps to the last byte.
        assert_eq!(slice_range(100, Some("bytes=90-500")), Some(Ok((90, 99))));
        // Unsatisfiable -> 416.
        assert_eq!(slice_range(100, Some("bytes=100-")), Some(Err(())));
        assert_eq!(slice_range(100, Some("bytes=30-10")), Some(Err(())));
        assert_eq!(slice_range(0, Some("bytes=-5")), Some(Err(())));
    }
}
