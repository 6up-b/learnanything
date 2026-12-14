"""The evidence order's census: every function (or module body) under ``src/`` and ``scripts/`` that names an exposure
or help table, a shared exposure reader or a lifecycle writer is classified (an unclassified one fails, and so does a
classified one that is gone), with the decision it feeds and the case that will tell its switched read from today's;
each ordered table has exactly one insert and it takes its place; every caller of the application step names its
capture source or "never"; every caller of a capture entry point is a classified source. And the gate that keeps the
records inert: nothing outside the capture and order modules reads the new tables, the place or the draft's record id
(SQL resolved through module constants, f-strings, ``+`` chains, quoted names and imported names); every ``SELECT *``
of an ordered table or the admissions hides the new column; every reader of a table named at run time is classified
(and those that say they hide, do); nothing writes an application. Each detector is shown to fire on a synthetic
snippet. Static: nothing runs."""

from __future__ import annotations


import pytest

from tests.lesson_steps_ls6b_census_helpers import (
    capture_callers,
    census_owners,
    generic_readers,
    modules,
    new_object_readers,
    sites,
    unhidden_star_readers,
)

SUB, HELP, OWN, HIST, REC = "SUB", "HELP", "OWN", "HIST", "REC"
LIVE, LIFECYCLE, WRITER, SHARED, STORE = "LIVE", "LIFECYCLE", "WRITER", "SHARED", "STORE"
INFRA, CAPTURE, NOT_DECISION = "INFRA", "CAPTURE", "NOT_DECISION"

#: Each class's expected decision once decisions read a submission as of its record: the case whose outcome differs
#: when the switch is removed (or, for a class that must never switch, when it is wrongly applied).
CASES = {
    SUB: "a display committed during grading neither primes nor refuses the answer; the next submission is primed",
    HELP: "help shown after Submit is excluded from the answer and carried to the next one",
    OWN: "a display during grading on the learning object leaves the production independent",
    HIST: "a later reading of the attempt excludes a display committed after its capture",
    REC: "the cold-submission records keep their meaning; no late refusal is recorded",
    LIVE: "a current-state read counts the display: it never switches",
    LIFECYCLE: "a withdrawal, retime or exposure meeting an entitled answer is held, bound or kept apart",
    WRITER: "writes the exposure, help or measurement row a reader compares with; places it when the table is ordered",
    SHARED: "a kernel whose window comes from its caller: it switches only through its callers' arguments",
    STORE: "a store read whose decision is its caller's",
    INFRA: "a registry or the export, which walks every table: reads no exposure to decide",
    CAPTURE: "the order or the record capture itself",
    NOT_DECISION: "renders, reports or counts: no decision",
}

#: Every census site: (class, the decision it feeds). Entries marked "(by module)" were classified from their module
#: and name, not read line by line.
READERS: dict[str, tuple[str, str]] = {
    "learnloop.adaptive_difficulty.column_classes:<module>": (INFRA, "AD's column classes (registry)"),
    "learnloop.adaptive_difficulty.history_card:<module>": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.history_card:_Reads.help": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.history_card:_Reads.inquiries": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.history_card:_Reads.questions": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.history_card:_Reads.questions_by_id": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.history_card:_Reads.reveals": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.history_card:build_sections": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.material_view:<module>": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.material_view:MaterialView._names_withheld_reading": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.material_view:MaterialView._self_withheld": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.material_view:MaterialView.assessment_contract": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.material_view:MaterialView.protected_reading_counts": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.material_view:MaterialView.question_event_withheld": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.material_view:MaterialView.reveals": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.material_view:MaterialView.withheld_reveal_ids": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.outcomes:<module>": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.outcomes:help_questions_from_rows": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.protected_tables:<module>": (INFRA, "AD's protected tables (registry)"),
    "learnloop.adaptive_difficulty.reading:<module>": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.replay:load_events": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.report:_delayed_exposures": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.serve_inputs:pre_exposed": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.adaptive_difficulty.serve_inputs:pre_exposed.read": (LIVE, "AD's serve-time inputs and training history"),
    "learnloop.attempts.attempts:_apply_attempt_in_transaction": (SUB, "the application's exposure reads (links nothing)"),
    "learnloop.attempts.attempts:_resolve_attempt_target": (SUB, "the door's and the application's submit decision; the practice door's capture"),
    "learnloop.attempts.attempts:auto_primed_draft": (SUB, "the submission's forced priming"),
    "learnloop.attempts.attempts:reveal_total_for_submission": (NOT_DECISION, "no production caller"),
    "learnloop.attempts.attempts:submit_decision": (SUB, "the submit decision (admit, refuse, task claimed)"),
    "learnloop.attempts.cold_outcomes:_admit": (REC, "the cold-submission admission and disposition"),
    "learnloop.attempts.cold_outcomes:_observe": (REC, "the cold-submission admission and disposition"),
    "learnloop.attempts.cold_outcomes:_reveal_bases": (REC, "the cold-submission admission and disposition"),
    "learnloop.attempts.cold_outcomes:lesson_names": (REC, "the cold-submission admission and disposition"),
    "learnloop.attempts.coldness_receipt:<module>": (HIST, "the final coldness receipt"),
    "learnloop.attempts.coldness_receipt:_answer_leakage": (HIST, "the final coldness receipt"),
    "learnloop.attempts.coldness_receipt:_cold_item_reveal_rows": (HIST, "the final coldness receipt"),
    "learnloop.attempts.coldness_receipt:_scan_exposures": (HIST, "the final coldness receipt"),
    "learnloop.attempts.delayed_check_exposure:answer_exposure": (SUB, "a delayed check's answer exposure"),
    "learnloop.attempts.check_end_records:certification_withdrawal": (
        NOT_DECISION, "the record of a certification probe's withdrawal: describes the decision, makes none"),
    "learnloop.attempts.check_end_records:eligibility_facts": (
        LIVE, "the plan's serving inputs (the serve-eligibility record's facts, shared with the withdrawal record)"),
    "learnloop.attempts.check_end_records:row_kinds": (
        NOT_DECISION, "the kinds of the rows an end counted, for its record: no decision"),
    "learnloop.attempts.delayed_check_exposure:_note_retaught": (
        NOT_DECISION, "the re-teaching checks a check's end record names, after its decision: no decision"),
    "learnloop.attempts.delayed_check_exposure:answer_lesson_priming": (
        SUB, "whether unopened lesson replies decided a delayed check's answer exposure (its record only)"),
    "learnloop.attempts.delayed_check_exposure:exposure_reading": (SHARED, "the delayed-check exposure rule, read per branch"),
    "learnloop.attempts.delayed_check_exposure:_checks": (STORE, "the lesson checks a delayed-check reading counted"),
    "learnloop.attempts.delayed_check_exposure:_verdicts_applied": (
        SHARED, "the verdicts a delayed-check reading's after-close branch applied"),
    "learnloop.attempts.delayed_check_exposure:answer_provenance": (REC, "the cold-submission record's delayed-check provenance"),
    "learnloop.attempts.delayed_check_exposure:for_live_answer": (SUB, "a delayed check's answer exposure"),
    "learnloop.attempts.delayed_check_exposure:primed_and_recorded": (
        SUB, "a delayed check's answer exposure, with whether unopened lesson replies decided it (its record only)"),
    "learnloop.attempts.delayed_check_exposure:record_answer_exposure": (LIFECYCLE, "a delayed check exposed with the answer"),
    "learnloop.attempts.delayed_check_exposure:topic_exposure": (SUB, "a delayed check's answer exposure"),
    "learnloop.attempts.delayed_check_exposure:topic_exposure.read_topic": (
        SUB, "a delayed check's answer exposure (the rule's topic read, shared with its record's later read)"),
    "learnloop.attempts.facts:<module>": (HIST, "an attempt's reported help and assistance class"),
    "learnloop.attempts.facts:HelpFact": (HIST, "an attempt's reported help and assistance class"),
    "learnloop.attempts.facts:QuestionFact": (HIST, "an attempt's reported help and assistance class"),
    "learnloop.attempts.facts:RevealFact": (HIST, "an attempt's reported help and assistance class"),
    "learnloop.attempts.facts:_facts": (HIST, "an attempt's reported help and assistance class"),
    "learnloop.attempts.facts:_help_coverage": (HIST, "an attempt's reported help and assistance class"),
    "learnloop.attempts.facts:_question_fact": (HIST, "an attempt's reported help and assistance class"),
    "learnloop.attempts.facts:collect_facts": (HIST, "an attempt's reported help and assistance class"),
    "learnloop.attempts.hint_fold:<module>": (HELP, "the submission's folded help and the rows it attaches"),
    "learnloop.attempts.hint_fold:attach_held": (HELP, "the submission's folded help and the rows it attaches"),
    "learnloop.attempts.hint_fold:attach_keyed": (HELP, "the submission's folded help and the rows it attaches"),
    "learnloop.attempts.hint_fold:attach_keyless": (HELP, "the submission's folded help and the rows it attaches"),
    "learnloop.attempts.hint_fold:read_fold": (HELP, "the submission's folded help and the rows it attaches"),
    "learnloop.attempts.reactions:lookup_return_bridge": (LIVE, "a return bridge's lookup (by module)"),
    "learnloop.attempts.lesson_priming:primed": (SHARED, "submit's priming on the caller's inputs, for the counterfactual"),
    "learnloop.attempts.lesson_priming:refusal_decided": (SUB, "the words of a refusal at the door, on its own inputs"),
    "learnloop.attempts.lesson_priming:sufficient_alone": (LIVE, "the practice screen's new-lesson-reply line"),
    "learnloop.attempts.reveal_decisions:<module>": (SUB, "the verdict knowledge every submit decision applies"),
    "learnloop.attempts.reveal_decisions:decision_knowledge": (SUB, "the verdict knowledge every submit decision applies"),
    "learnloop.attempts.reveal_decisions:stamp_watermark": (SUB, "the verdict knowledge every submit decision applies"),
    "learnloop.attempts.reveal_ledger:<module>": (SHARED, "the reveal ledger's shared reads"),
    "learnloop.attempts.reveal_ledger:_production_reveals": (OWN, "a production's independence"),
    "learnloop.attempts.reveal_ledger:_record_routine_display": (WRITER, "a reveal row"),
    "learnloop.attempts.reveal_ledger:record_answer_display_reveal": (WRITER, "a reveal row"),
    "learnloop.attempts.reveal_ledger:record_repair_display_reveals": (WRITER, "a reveal row"),
    "learnloop.attempts.reveal_ledger:record_reveal": (WRITER, "a reveal row"),
    "learnloop.attempts.reveal_ledger:record_reveal_strict": (WRITER, "a reveal row"),
    "learnloop.attempts.reveal_ledger:record_self_grade_disclosure_reveal": (WRITER, "a reveal row"),
    "learnloop.attempts.reveal_verdict_job:<module>": (WRITER, "a display's verdict (knowledge, not exposure)"),
    "learnloop.attempts.reveal_verdict_job:_displayed_at": (WRITER, "a display's verdict (knowledge, not exposure)"),
    "learnloop.attempts.reveal_verdict_job:_entries": (WRITER, "a display's verdict (knowledge, not exposure)"),
    "learnloop.attempts.reveal_verdict_job:_unjudged_between": (WRITER, "a display's verdict (knowledge, not exposure)"),
    "learnloop.attempts.reveal_verdict_job:open_displays": (WRITER, "a display's verdict (knowledge, not exposure)"),
    "learnloop.attempts.reveal_verdict_job:pending_read_statements": (WRITER, "a display's verdict (knowledge, not exposure)"),
    "learnloop.attempts.salience_firewall:<module>": (NOT_DECISION, "the salience firewall's text"),
    "learnloop.companion.history:<module>": (NOT_DECISION, "the companion"),
    "learnloop.companion.history:companion_history": (NOT_DECISION, "the companion"),
    "learnloop.companion.hunch:get_motivation_anchor": (NOT_DECISION, "the companion"),
    "learnloop.companion.search:threads_group": (NOT_DECISION, "the companion"),
    "learnloop.config.schema:HintsConfig": (NOT_DECISION, "configuration text"),
    "learnloop.content.sources.exam_material:exposed_items": (LIVE, "exam material's exposed items"),
    "learnloop.daily_plan.check_delivery:_answer": (SUB, "Check once settlement at the attempt"),
    "learnloop.daily_plan.objective_inputs:check_eligible_items": (LIVE, "the plan's serving inputs"),
    "learnloop.daily_plan.put_off:deferrals": (LIVE, "the plan's serving inputs"),
    "learnloop.daily_plan.router_card:CardGatherer._interaction": (LIVE, "the plan's serving inputs"),
    "learnloop.db.evidence_cutoff:<module>": (SHARED, "the readers' shared cutoff kernels"),
    "learnloop.db.evidence_order:<module>": (CAPTURE, "the evidence order itself"),
    "learnloop.db.repositories:Repository.delete_source_artifact": (WRITER, "deletes a source's exposure rows with it"),
    "learnloop.db.stores.approach_maps:<module>": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.approach_maps:map_exists": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.evidence_submissions:verdict_watermark": (CAPTURE, "the submission records' store"),
    "learnloop.db.stores.help_assists:<module>": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.help_assists:assist": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.help_assists:attach_keyed_fold": (WRITER, "help attached to an attempt"),
    "learnloop.db.stores.help_assists:attach_keyless_fold": (WRITER, "help attached to an attempt"),
    "learnloop.db.stores.help_assists:attach_submission": (WRITER, "help attached to an attempt"),
    "learnloop.db.stores.help_assists:attach_workbench_rows": (WRITER, "help attached to an attempt"),
    "learnloop.db.stores.help_assists:authored_reveals_in_window": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.help_assists:bind_figure": (WRITER, "help bound"),
    "learnloop.db.stores.help_assists:bind_workbench_rows": (WRITER, "help bound"),
    "learnloop.db.stores.help_assists:count_closed": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.help_assists:figure_rows": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.help_assists:fold_row_count": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.help_assists:fold_row_levels": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.help_assists:insert_assist": (WRITER, "a help row"),
    "learnloop.db.stores.help_assists:mark_bridge_shown": (WRITER, "help shown"),
    "learnloop.db.stores.help_assists:mark_shown": (WRITER, "help shown"),
    "learnloop.db.stores.help_assists:open_figure_rows": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.help_assists:server_fold": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.help_assists:settle_bridge": (WRITER, "help settled"),
    "learnloop.db.stores.help_assists:settle_compare": (WRITER, "help settled"),
    "learnloop.db.stores.help_assists:stamp_submitted": (WRITER, "help stamped at submit"),
    "learnloop.db.stores.help_assists:stamp_window_submitted": (WRITER, "help stamped at submit"),
    "learnloop.db.stores.help_assists:submission_assists": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.help_assists:submission_session_conflict": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.help_assists:unattached_ids": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.help_assists:workbench_assist_ids": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.help_assists:workbench_fold": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.help_assists:workbench_rows": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.help_assists:workbench_window": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.input_captures:pinned_payloads": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.lessons:<module>": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.lessons:checks": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.lessons:insert_check": (WRITER, "the ordered insert of a lesson check"),
    "learnloop.db.stores.practice_index:items_revealed_between": (LIVE, "out-of-timing serving exclusions"),
    "learnloop.db.stores.questions:QuestionStoreMixin.count_hint_equivalent_question_events": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.questions:QuestionStoreMixin.insert_question_event": (WRITER, "a question row"),
    "learnloop.db.stores.questions:QuestionStoreMixin.insert_reveal_event": (WRITER, "the ordered insert of a reveal row"),
    "learnloop.db.stores.questions:QuestionStoreMixin.question_counts_by_facet": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.questions:QuestionStoreMixin.question_event": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.questions:QuestionStoreMixin.question_events": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.questions:QuestionStoreMixin.reveal_events": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.questions:QuestionStoreMixin.reveal_events_for_target": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.questions:QuestionStoreMixin.reveal_knowledge": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.questions:QuestionStoreMixin.reveal_verdict_rows_for_target": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.questions:QuestionStoreMixin.set_question_event_rating": (WRITER, "a question row's field"),
    "learnloop.db.stores.questions:QuestionStoreMixin.set_question_event_resolution": (WRITER, "a question row's field"),
    "learnloop.db.stores.questions:QuestionStoreMixin.set_question_event_saved_note": (WRITER, "a question row's field"),
    "learnloop.db.stores.questions:QuestionStoreMixin.update_question_event_answer": (WRITER, "a question's answer (hint-equivalent)"),
    "learnloop.db.stores.questions:_decode_question_event": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.reader:ReaderStoreMixin.insert_source_exposure_event": (WRITER, "the ordered insert of an exposure row"),
    "learnloop.db.stores.reader:ReaderStoreMixin.source_exposure_events": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.reveal_verdicts:<module>": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.reveal_verdicts:all_verdicts": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.reveal_verdicts:attempt_knowledge": (SHARED, "the verdict knowledge a read applies"),
    "learnloop.db.stores.reveal_verdicts:connection_knowledge": (SHARED, "the verdict knowledge a read applies"),
    "learnloop.db.stores.reveal_verdicts:current_watermark": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.reveal_verdicts:gave_away_by_verdict": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.reveal_verdicts:input_for": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.reveal_verdicts:insert_verdict": (WRITER, "a verdict's insert"),
    "learnloop.db.stores.reveal_verdicts:record_input": (WRITER, "the ordered insert of a judgment input"),
    "learnloop.db.stores.reveal_verdicts:record_watermark": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.reveal_verdicts:stream_rows_for_target": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.reveal_verdicts:verdict_for_display": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.reveal_verdicts:verdicts_between": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.reveal_verdicts:watermark_of": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.reveal_verdicts:watermarks": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.router_objective:<module>": (STORE, "a store read: its class is its caller's"),
    "learnloop.db.stores.source_service:serve_time_exposure": (LIVE, "what selection may serve (shown items, serve-time exposure)"),
    "learnloop.db.stores.source_service:shown_items": (LIVE, "what selection may serve (shown items, serve-time exposure)"),
    "learnloop.db.table_roles:<module>": (INFRA, "table roles (registry)"),
    "learnloop.db.writer_fence:<module>": (INFRA, "the writer fence's registry"),
    "learnloop.delayed_checks:revealed_items": (LIVE, "items a delayed check withholds"),
    "learnloop.delayed_completion:help_question": (LIVE, "a delayed completion's help question (by module)"),
    "learnloop.diagnosis.causal_attribution:record_eliciting_response": (OWN, "the causal report's independence (captures nothing)"),
    "learnloop.diagnosis.followups:_recheck_source_first_independence": (LIVE, "a follow-up's independence recheck"),
    "learnloop.diagnosis.probe_episodes:_reread_exposure": (OWN, "probe observations admitted"),
    "learnloop.diagnosis.probe_episodes:known_exposure": (OWN, "probe observations admitted"),
    "learnloop.diagnosis.probe_episodes:probe_answer_admissibility": (OWN, "probe observations admitted"),
    "learnloop.diagnosis.probe_episodes:revised_observation_row": (OWN, "probe observations admitted"),
    "learnloop.diagnosis.probe_evidence:_record_presentation_observation": (OWN, "a probe presentation's observation"),
    "learnloop.diagnosis.remediation:_reschedule_assisted_cold_retry": (LIFECYCLE, "an assisted retry's withdrawal and replacement"),
    "learnloop.diagnosis.remediation:record_prescription_delivery": (WRITER, "a repair delivery's exposure rows"),
    "learnloop.diagnosis.remediation:record_remediation_attempt": (LIVE, "a repair episode's accounting"),
    "learnloop.diagnosis.remediation:withdraw_cold_measurement": (LIFECYCLE, "a cold measurement withdrawn"),
    "learnloop.diagnosis.split.card:debit_escalated_repairs": (WRITER, "a repair display's reveal rows"),
    "learnloop.diagnosis.split.card:diagnosis_repairs_debited": (LIVE, "repairs already debited"),
    "learnloop.diagnosis.split.figure_trace:<module>": (HIST, "an attempt's figure trace (by module)"),
    "learnloop.diagnosis.split.figure_trace:figure_trace_for_attempt": (HIST, "an attempt's figure trace (by module)"),
    "learnloop.diagnosis.split.workbench_trace:<module>": (HIST, "an attempt's workbench trace (by module)"),
    "learnloop.diagnosis.split.workbench_trace:trace_for_attempt": (HIST, "an attempt's workbench trace (by module)"),
    "learnloop.diagnosis.text_gaps.jobs:enqueue_hint_feedback": (NOT_DECISION, "text-gap sourcing from help and questions"),
    "learnloop.diagnosis.text_gaps.jobs:sweep_backlog": (NOT_DECISION, "text-gap sourcing from help and questions"),
    "learnloop.diagnosis.text_gaps.provenance:_question_row": (NOT_DECISION, "text-gap sourcing from help and questions"),
    "learnloop.diagnosis.text_gaps.provenance:_revealed_before": (HIST, "a text gap's provenance"),
    "learnloop.diagnosis.text_gaps.provenance:reading_sources": (NOT_DECISION, "text-gap sourcing from help and questions"),
    "learnloop.diagnosis.text_gaps.sources:<module>": (NOT_DECISION, "text-gap sourcing from help and questions"),
    "learnloop.diagnosis.text_gaps.sources:_assist_text": (NOT_DECISION, "text-gap sourcing from help and questions"),
    "learnloop.diagnosis.text_gaps.sources:hint_feedback_ids": (NOT_DECISION, "text-gap sourcing from help and questions"),
    "learnloop.diagnosis.text_gaps.sources:hint_feedback_row": (NOT_DECISION, "text-gap sourcing from help and questions"),
    "learnloop.diagnosis.text_gaps.sources:workbench_text_ids": (NOT_DECISION, "text-gap sourcing from help and questions"),
    "learnloop.diagnosis.text_gaps.sources:workbench_text_row": (NOT_DECISION, "text-gap sourcing from help and questions"),
    "learnloop.evsi_calibration.forecast_report:resolve_lesson_check": (LIVE, "a lesson check's resolution (an answered-state reader)"),
    "learnloop.field.outcomes:_qualifies_for_field_memory_retrieval": (OWN, "field memory's independence"),
    "learnloop.field.probability_states:StateRenderer._question_rows": (NOT_DECISION, "field rendering"),
    "learnloop.field.signals:derive_interaction_signals": (HIST, "an attempt's interaction signals for the field (by module)"),
    "learnloop.field.signals:load_interaction_signals": (HIST, "an attempt's interaction signals for the field (by module)"),
    "learnloop.field.workbench_signals:<module>": (HIST, "an attempt's workbench signals for the field (by module)"),
    "learnloop.field.workbench_signals:derive_workbench_signals": (HIST, "an attempt's workbench signals for the field (by module)"),
    "learnloop.field.workbench_signals:load_workbench_signals": (HIST, "an attempt's workbench signals for the field (by module)"),
    "learnloop.figures.help:open_assist_for": (LIVE, "a figure's open help row"),
    "learnloop.followup_run.lesson_delayed:run": (LIVE, "a delayed check's screen job"),
    "learnloop.goals.certification_cold_probe:_cancel_stale_probes": (LIFECYCLE, "a certification probe's scheduling and outcome (by module)"),
    "learnloop.goals.certification_cold_probe:_record_probe_outcome": (LIFECYCLE, "a certification probe's scheduling and outcome (by module)"),
    "learnloop.goals.certification_cold_probe:schedule_certification_cold_probes": (LIFECYCLE, "a certification probe's scheduling and outcome (by module)"),
    "learnloop.hint_window:session_clause": (SHARED, "the help windows' shared clause"),
    "learnloop.hints.discriminating:<module>": (NOT_DECISION, "hint reports and state"),
    "learnloop.hints.outcome:<module>": (LIVE, "a hint's outcome"),
    "learnloop.hints.outcome:_due": (LIVE, "a hint's outcome"),
    "learnloop.hints.outcome:_hinted": (LIVE, "a hint's outcome"),
    "learnloop.hints.outcome:_unplaced_page": (LIVE, "a hint's outcome"),
    "learnloop.hints.report:<module>": (NOT_DECISION, "hint reports and state"),
    "learnloop.hints.report:_other_assistance": (HIST, "an attempt's other assistance"),
    "learnloop.hints.report:build_hints_report": (NOT_DECISION, "hint reports and state"),
    "learnloop.hints.report_workbench:<module>": (NOT_DECISION, "hint reports and state"),
    "learnloop.hints.report_workbench:build_workbench_report": (NOT_DECISION, "hint reports and state"),
    "learnloop.hints.service:<module>": (WRITER, "a hint's request and delivery"),
    "learnloop.hints.service:deliver_hint": (WRITER, "a hint's request and delivery"),
    "learnloop.hints.service:record_discriminate_answer": (WRITER, "a hint's request and delivery"),
    "learnloop.hints.service:request_hint": (WRITER, "a hint's request and delivery"),
    "learnloop.hints.service:reveal_basis": (LIVE, "a hint's reveal basis"),
    "learnloop.hints.service:reveal_exempt": (LIVE, "a hint's reveal exemption"),
    "learnloop.hints.state:<module>": (NOT_DECISION, "hint reports and state"),
    "learnloop.hints.telemetry:<module>": (WRITER, "an authored hint's help row"),
    "learnloop.hints.telemetry:record_authored_reveal": (WRITER, "an authored hint's help row"),
    "learnloop.hints.workbench:reveal_basis": (LIVE, "a workbench hint's reveal basis"),
    "learnloop.instructional.exposure:independent_check_eligibility": (LIVE, "what may be offered"),
    "learnloop.instructional.exposure:studied_worked_examples": (LIVE, "what may be offered"),
    "learnloop.instructional.interventions:offer_shown": (LIVE, "what may be offered"),
    "learnloop.instructional.reader_followups:revealed_families": (LIVE, "what may be offered"),
    "learnloop.intent.inline_administration:_text_of": (NOT_DECISION, "rendering"),
    "learnloop.intent.inline_administration:expose": (WRITER, "an opened veil's exposure row"),
    "learnloop.intent.inline_administration:outcome": (SUB, "an inline check's cold outcome at the attempt"),
    "learnloop.learner.lesson_weight:<module>": (HIST, "which attempts resolve a lesson check; its mass"),
    "learnloop.learner.lesson_weight:_checks": (HIST, "which attempts resolve a lesson check; its mass"),
    "learnloop.learner.lesson_weight:_replay_in_snapshot": (HIST, "which attempts resolve a lesson check; its mass"),
    "learnloop.learner.lesson_weight:any_lessons": (HIST, "which attempts resolve a lesson check; its mass"),
    "learnloop.learner.lesson_weight:lesson_check_mass": (HIST, "which attempts resolve a lesson check; its mass"),
    "learnloop.learner.lesson_weight:qualifying_outcomes": (HIST, "which attempts resolve a lesson check; its mass"),
    "learnloop.learner.lesson_weight:tables_through": (HIST, "which attempts resolve a lesson check; its mass"),
    "learnloop.learner_context:_traces": (HIST, "the grader's and diagnoser's context"),
    "learnloop.learner_protection:PastWork.question": (LIVE, "the shared learner protection"),
    "learnloop.ops.contamination.report:<module>": (NOT_DECISION, "contamination report"),
    "learnloop.passage_union.union:union_range": (NOT_DECISION, "passage union projection"),
    "learnloop.placement.state:<module>": (SHARED, "placement's shared reads"),
    "learnloop.placement.state:evaluate_independence": (OWN, "placement evidence's independence"),
    "learnloop.practice_index.retrieval:filter_context": (LIVE, "retrieval context filtering"),
    "learnloop.reader.reader_dialogue:_record_cold_hint_equivalent": (WRITER, "a Reader question's hint-equivalent row"),
    "learnloop.reader.reader_dialogue:ask": (WRITER, "a Reader question's hint-equivalent row"),
    "learnloop.reader.reader_dialogue:submit_reading_question": (WRITER, "a Reader question's hint-equivalent row"),
    "learnloop.reader.reader_inquiry:<module>": (NOT_DECISION, "Reader reports, recaps and views"),
    "learnloop.reader.reader_report:build_reader_report": (NOT_DECISION, "Reader reports, recaps and views"),
    "learnloop.reader.recap:<module>": (NOT_DECISION, "Reader reports, recaps and views"),
    "learnloop.reader.span_view:build_span_view": (NOT_DECISION, "Reader reports, recaps and views"),
    "learnloop.reader.span_view:record_span_exposures": (WRITER, "a passage's exposure rows"),
    "learnloop.reader.workbench:<module>": (NOT_DECISION, "Reader reports, recaps and views"),
    "learnloop.reader.workbench:_record_book_exposure": (WRITER, "a book exposure row"),
    "learnloop.reader_learner_state:_build": (NOT_DECISION, "Reader reports, recaps and views"),
    "learnloop.reading_sources:_exposure_events": (NOT_DECISION, "reading sources' listing"),
    "learnloop.reading_sources:_tutor_events": (NOT_DECISION, "reading sources' listing"),
    "learnloop.recognition.ledger:<module>": (HIST, "recognition's reading of an attempt"),
    "learnloop.recognition.ledger:_reveals": (HIST, "recognition's reading of an attempt"),
    "learnloop.remote.telemetry:<module>": (WRITER, "a shown passage's exposure rows"),
    "learnloop.remote.telemetry:record_shown_passages": (WRITER, "a shown passage's exposure rows"),
    "learnloop.router.first_delayed_success:_reading_marks": (LIVE, "router inputs (by module)"),
    "learnloop.router.outcomes:<module>": (HIST, "the router outcome's coldness covariates"),
    "learnloop.router.outcomes:_Ledger.__init__": (HIST, "the router outcome's coldness covariates"),
    "learnloop.router.outcomes:_Ledger._index_exposures": (HIST, "the router outcome's coldness covariates"),
    "learnloop.router.outcomes:_Ledger._index_presentations": (HIST, "the router outcome's coldness covariates"),
    "learnloop.router_objective.checks:Ledger.__init__": (LIVE, "router inputs"),
    "learnloop.router_objective.cold_timing:<module>": (LIVE, "router inputs"),
    "learnloop.router_objective.picks:section": (LIVE, "router inputs"),
    "learnloop.router_objective.question_state:<module>": (LIVE, "router inputs"),
    "learnloop.router_objective.question_state:_assists": (LIVE, "router inputs"),
    "learnloop.router_objective.question_state:_preceding_move": (LIVE, "router inputs"),
    "learnloop.router_objective.question_state:_reveals": (LIVE, "router inputs"),
    "learnloop.router_objective.report:<module>": (NOT_DECISION, "the objective's report"),
    "learnloop.router_objective.report:_question_rows": (NOT_DECISION, "the objective's report"),
    "learnloop.router_objective.report:_row4": (NOT_DECISION, "the objective's report"),
    "learnloop.scheduling.intent.followup_gate:followup_gate": (LIVE, "serving, deferral and withdrawal decisions"),
    "learnloop.scheduling.intent.serving:intent_serving.cold_at": (SUB, "Check once settlement at the attempt"),
    "learnloop.scheduling.lesson_delayed:exposure_since": (LIVE, "a delayed check's exposure now"),
    "learnloop.scheduling.lesson_delayed:record_exposures": (LIFECYCLE, "a delayed check's exposed or withdrawn event"),
    "learnloop.scheduling.lesson_delayed:serve_refusal": (LIFECYCLE, "a delayed check's exposed or withdrawn event"),
    "learnloop.scheduling.lesson_delayed:write_event": (LIFECYCLE, "a delayed check's exposed or withdrawn event"),
    "learnloop.scheduling.lesson_delayed_serve:_write_event": (LIFECYCLE, "a delayed check's serve-time event"),
    "learnloop.scheduling.scheduler:_defer_revealed_cold_followups": (LIVE, "serving, deferral and withdrawal decisions"),
    "learnloop.scheduling.scheduler:apply_eligibility_writes": (LIFECYCLE, "a serve's retime and withdrawal"),
    "learnloop.scheduling.scheduler:deferred_cold_followups": (LIVE, "serving, deferral and withdrawal decisions"),
    "learnloop.scheduling.serving_exclusions:out_of_timing_serving_exclusions": (LIVE, "serving, deferral and withdrawal decisions"),
    "learnloop.serve_eligibility:RevealRow": (SHARED, "the shared exposure decision and its kernels (window from the caller)"),
    "learnloop.serve_eligibility:_decide_check_once": (SUB, "the Check once decision"),
    "learnloop.serve_eligibility:_decide_cold_check": (SHARED, "the shared exposure decision and its kernels (window from the caller)"),
    "learnloop.serve_eligibility:_source": (SHARED, "the shared exposure decision and its kernels (window from the caller)"),
    "learnloop.serve_eligibility:answer_shown_where": (SHARED, "the shared exposure decision and its kernels (window from the caller)"),
    "learnloop.serve_eligibility:any_verdict_judged": (SHARED, "the shared exposure decision and its kernels (window from the caller)"),
    "learnloop.serve_eligibility:check_once_at_attempt": (SUB, "whether an attempt answered a Check once cold"),
    "learnloop.serve_eligibility:cold_task_holds": (SHARED, "the shared exposure decision and its kernels (window from the caller)"),
    "learnloop.serve_eligibility:decide": (SHARED, "the shared exposure decision and its kernels (window from the caller)"),
    "learnloop.serve_eligibility:gather": (SHARED, "the shared exposure decision and its kernels (window from the caller)"),
    "learnloop.serve_eligibility:items_shown": (SHARED, "the shared exposure decision and its kernels (window from the caller)"),
    "learnloop.serve_eligibility:read_answer_shown": (SHARED, "the shared exposure decision and its kernels (window from the caller)"),
    "learnloop.serve_eligibility:retime": (LIFECYCLE, "a cold task's retime"),
    "learnloop.serve_eligibility:rows_shown": (SHARED, "the shared exposure decision and its kernels (window from the caller)"),
    "learnloop.serve_eligibility:shown_before_sql": (SHARED, "the shared exposure decision and its kernels (window from the caller)"),
    "learnloop.serve_eligibility:shown_exists": (SHARED, "the shared exposure decision and its kernels (window from the caller)"),
    "learnloop.serve_eligibility:submit_exposure": (SHARED, "the shared exposure decision and its kernels (window from the caller)"),
    "learnloop.serve_eligibility:total_shown": (SHARED, "the shared exposure decision and its kernels (window from the caller)"),
    "learnloop.serve_eligibility:verdict_from_stored": (SHARED, "the shared exposure decision and its kernels (window from the caller)"),
    "learnloop.serve_eligibility:verdict_given_items": (SHARED, "the shared exposure decision and its kernels (window from the caller)"),
    "learnloop.serve_eligibility:verdict_ledger_source": (SHARED, "the shared exposure decision and its kernels (window from the caller)"),
    "learnloop.source_retrieval.deliverable_path:check_item": (LIVE, "what may be shown or offered"),
    "learnloop.source_retrieval.display_accounting:record_comparison": (WRITER, "a display's exposure rows"),
    "learnloop.source_retrieval.display_accounting:record_lesson_display": (WRITER, "a display's exposure rows"),
    "learnloop.source_retrieval.display_accounting:record_retrieval": (WRITER, "a display's exposure rows"),
    "learnloop.source_retrieval.display_accounting:record_shown_spans": (WRITER, "a display's exposure rows"),
    "learnloop.source_retrieval.display_accounting:record_tutor_display": (WRITER, "a display's exposure rows"),
    "learnloop.source_retrieval.library_ask:ask_tutor": (WRITER, "a library answer's question and exposure rows"),
    "learnloop.source_retrieval.reader_tutor:offer_shown_span_keys": (LIVE, "what may be shown or offered"),
    "learnloop.substrate.dataset:outcome_records": (INFRA, "the dataset export (walks every table)"),
    "learnloop.substrate.intervention_outcomes:_passes_intervention_coldness_checks": (OWN, "an intervention outcome's coldness"),
    "learnloop.substrate.intervention_outcomes:exposure_evidence": (OWN, "an intervention outcome's coldness"),
    "learnloop.substrate.passage_spans:_question_events": (NOT_DECISION, "passage spans projection"),
    "learnloop.substrate.passage_spans:gap_rows": (NOT_DECISION, "passage spans projection"),
    "learnloop.symbolic_view:<module>": (NOT_DECISION, "symbolic view"),
    "learnloop.teacher.actions:read_history": (LIVE, "lesson-side accounting, receipts, screens and briefs"),
    "learnloop.teacher.brief:_brief_item_ids": (LIVE, "lesson-side accounting, receipts, screens and briefs"),
    "learnloop.teacher.brief:_history": (LIVE, "lesson-side accounting, receipts, screens and briefs"),
    "learnloop.teacher.brief:_lesson_exposure": (LIVE, "lesson-side accounting, receipts, screens and briefs"),
    "learnloop.teacher.checks:<module>": (WRITER, "a lesson check's row (re-teaching)"),
    "learnloop.teacher.checks:record_answered_check": (WRITER, "a lesson check's row (re-teaching)"),
    "learnloop.teacher.checks:withdraw_check": (WRITER, "a lesson check's row (re-teaching)"),
    "learnloop.teacher.delayed:commit_checks": (LIVE, "lesson-side accounting, receipts, screens and briefs"),
    "learnloop.teacher.delayed_generated:_write": (LIFECYCLE, "a generated check's screen event"),
    "learnloop.teacher.delayed_generated:exposure_of": (LIVE, "lesson-side accounting, receipts, screens and briefs"),
    "learnloop.teacher.displays:screen_inputs": (LIVE, "lesson-side accounting, receipts, screens and briefs"),
    "learnloop.teacher.lesson_reply_report:_certifications": (
        NOT_DECISION, "the report's counters of lesson replies not opened: counts, decides nothing"),
    "learnloop.teacher.lesson_reply_report:_rows": (
        NOT_DECISION, "the report's counters of lesson replies not opened: counts, decides nothing"),
    "learnloop.teacher.lesson_reply_report:branch_without_unopened": (
        NOT_DECISION, "the report's counters of lesson replies not opened: counts, decides nothing"),
    "learnloop.teacher.lesson_reply_report:standing": (
        NOT_DECISION, "the report's counters of lesson replies not opened: counts, decides nothing"),
    "learnloop.teacher.lesson_reply_report:_worked_help": (
        NOT_DECISION, "the report's counters of lesson replies not opened: counts, decides nothing"),
    "learnloop.teacher.probes:record_answer": (OWN, "a lesson probe's independence and overlap row; its capture"),
    "learnloop.teacher.service:<module>": (LIVE, "lesson-side accounting, receipts, screens and briefs"),
    "learnloop.teacher.service:_delayed_screen": (LIVE, "lesson-side accounting, receipts, screens and briefs"),
    "learnloop.teacher.service:_lesson_reveals": (LIVE, "lesson-side accounting, receipts, screens and briefs"),
    "learnloop.teacher.service:_receipt": (LIVE, "lesson-side accounting, receipts, screens and briefs"),
    "learnloop.teacher.service:_receipt_exposure": (LIVE, "lesson-side accounting, receipts, screens and briefs"),
    "learnloop.teacher.service:_record_help": (WRITER, "a lesson's help row"),
    "learnloop.tutor.promotions:<module>": (NOT_DECISION, "tutor transcripts and queues"),
    "learnloop.tutor.promotions:_record_promotion_decision_features": (NOT_DECISION, "tutor transcripts and queues"),
    "learnloop.tutor.question_queue:<module>": (NOT_DECISION, "tutor transcripts and queues"),
    "learnloop.tutor.question_signal:<module>": (NOT_DECISION, "tutor transcripts and queues"),
    "learnloop.tutor.reveal_inputs:<module>": (WRITER, "a tutor display's judgment input"),
    "learnloop.tutor.reveal_inputs:record_display_input": (WRITER, "a tutor display's judgment input"),
    "learnloop.tutor.tutor_qa:<module>": (NOT_DECISION, "tutor transcripts and queues"),
    "learnloop.tutor.tutor_qa:_attempt_hints": (HIST, "an attempt's question hints"),
    "learnloop.tutor.tutor_qa:ask_question": (WRITER, "a tutor answer's question and display rows"),
    "learnloop.tutor.tutor_qa:build_tutor_qa_note": (NOT_DECISION, "tutor transcripts and queues"),
    "learnloop.tutor.tutor_qa:earlier_threads": (NOT_DECISION, "tutor transcripts and queues"),
    "learnloop.tutor.tutor_qa:reader_span_key": (NOT_DECISION, "tutor transcripts and queues"),
    "learnloop.tutor.tutor_qa:withheld_record": (WRITER, "a withheld answer's help row"),
    "learnloop.workbench.bridge:<module>": (WRITER, "a bridge's help row"),
    "learnloop.workbench.bridge:bridge_for_hint": (WRITER, "a bridge's help row"),
    "learnloop.workbench.check:<module>": (LIVE, "the workbench's own idempotence and draws"),
    "learnloop.workbench.check:run_check": (LIVE, "the workbench's own idempotence and draws"),
    "learnloop.workbench.check:session_calls_on": (LIVE, "the workbench's own idempotence and draws"),
    "learnloop.workbench.compare_methods:<module>": (WRITER, "a comparison's help and forward-stamped reveal"),
    "learnloop.workbench.compare_methods:open_comparison": (WRITER, "a comparison's help and forward-stamped reveal"),
    "learnloop.workbench.help_outcomes:<module>": (LIVE, "the workbench's own idempotence and draws"),
    "learnloop.workbench.help_outcomes:HelpKindOutcome": (LIVE, "the workbench's own idempotence and draws"),
    "learnloop.workbench.help_outcomes:help_outcomes": (LIVE, "the workbench's own idempotence and draws"),
    "learnloop.workbench.passage_draw:<module>": (LIVE, "the workbench's own idempotence and draws"),
    "learnloop.workbench.passage_draw:Draw.columns": (LIVE, "the workbench's own idempotence and draws"),
    "learnloop.workbench.passage_draw:another_passage": (LIVE, "the workbench's own idempotence and draws"),
    "learnloop.workbench.route_example:<module>": (LIVE, "the workbench's own idempotence and draws"),
    "learnloop.workbench.route_example:example_for": (LIVE, "the workbench's own idempotence and draws"),
    "learnloop_sidecar.check_door:_granted_row": (LIVE, "a check door's grant"),
    "learnloop_sidecar.deferral_view:deadline_check": (LIVE, "a deadline check's deferral"),
    "learnloop_sidecar.lesson_reply_line:_lesson_rows_since_last_attempt": (
        LIVE, "the practice screen's new-lesson-reply line (a first look)"),
    "learnloop_sidecar.handlers.figures:<module>": (WRITER, "an attempt figure's help and reveal rows"),
    "learnloop_sidecar.handlers.figures:_reveal_written": (LIVE, "a figure's reveal idempotence"),
    "learnloop_sidecar.handlers.figures:figure_take_step": (WRITER, "an attempt figure's help and reveal rows"),
    "learnloop_sidecar.handlers.figures:record_attempt_figure": (WRITER, "an attempt figure's help and reveal rows"),
    "learnloop_sidecar.handlers.hints:<module>": (WRITER, "a hint's delivery (reveal and help rows)"),
    "learnloop_sidecar.handlers.hints:_deliver": (WRITER, "a hint's delivery (reveal and help rows)"),
    "learnloop_sidecar.handlers.hints:_figure_provider.provide": (WRITER, "a hint's delivery (reveal and help rows)"),
    "learnloop_sidecar.handlers.library_ask:reader_library_ask.work.shown": (WRITER, "a library answer's exposure rows"),
    "learnloop_sidecar.handlers.library_ask:reader_library_compare.work.shown": (WRITER, "a library answer's exposure rows"),
    "learnloop_sidecar.handlers.library_exercises:_fallback_candidates": (LIVE, "library exercise listing (by module)"),
    "learnloop_sidecar.handlers.library_exercises:_own_listing_events": (LIVE, "library exercise listing (by module)"),
    "learnloop_sidecar.handlers.practice:_held_parts_with_window": (HELP, "the practice door's help fold"),
    "learnloop_sidecar.handlers.practice:_held_reader": (HELP, "the practice door's help fold"),
    "learnloop_sidecar.handlers.practice:_server_hint_fold": (HELP, "the practice door's help fold"),
    "learnloop_sidecar.handlers.practice:record_hint_reveal": (WRITER, "an authored hint's reveal telemetry"),
    "learnloop_sidecar.handlers.reader:reader_ask_reply": (WRITER, "a Reader reply's question row"),
    "learnloop_sidecar.handlers.reader_tutor:record_excerpt_exposure": (WRITER, "an excerpt's exposure row"),
    "learnloop_sidecar.handlers.tutor_qa:_help_record": (WRITER, "a tutor answer's help rows"),
    "learnloop_sidecar.handlers.tutor_qa:_shown_assists": (LIVE, "the tutor's shown help"),
    "learnloop_sidecar.handlers.tutor_qa:ask_tutor_question": (WRITER, "a tutor answer's help rows"),
    "learnloop_sidecar.handlers.workbench:_bind_help_rows": (WRITER, "the workbench's help rows bound or stamped"),
    "learnloop_sidecar.handlers.workbench:_carried_server_hints": (HELP, "the workbench submit's carried help"),
    "learnloop_sidecar.handlers.workbench:_stamp_help_rows": (WRITER, "the workbench's help rows bound or stamped"),
    "learnloop_sidecar.handlers.workbench_help:<module>": (WRITER, "workbench help's delivery"),
    "learnloop_sidecar.handlers.workbench_help:_deliver": (WRITER, "workbench help's delivery"),
    "scripts.reveal_stored_collect:collect": (NOT_DECISION, "a maintenance or research script (by module)"),
    "scripts.reveal_verdict_agreement:<module>": (NOT_DECISION, "a maintenance or research script (by module)"),
    "scripts.reveal_verdict_agreement:report": (NOT_DECISION, "a maintenance or research script (by module)"),
}

#: The one insert into each ordered table: each takes its place in the statement.
ORDERED_INSERTS = {
    "learnloop.db.stores.questions:QuestionStoreMixin.insert_reveal_event": "reveal_events",
    "learnloop.db.stores.reveal_verdicts:record_input": "reveal_judgment_inputs",
    "learnloop.db.stores.lessons:insert_check": "lesson_checks",
    "learnloop.db.stores.reader:ReaderStoreMixin.insert_source_exposure_event": "source_exposure_events",
}

#: Every caller of the application step (or of a completion door into it), with the record its new attempt is
#: applied from: the source that captured it, or "never" (no new attempt, or a door the outer door captures for).
SOURCES = {
    "learnloop_sidecar.handlers.practice:submit_attempt_on": "practice_door (at the tracked door's first decision)",
    "learnloop_sidecar.handlers.practice:submit_attempt": "practice_door (through submit_attempt_on)",
    "learnloop_sidecar.handlers.practice:_record_empty_stuck": "practice_door (tracked empty stuck answer)",
    "learnloop_sidecar.handlers.inline_checks:check_submit_inline": "practice_door",
    "learnloop_sidecar.handlers.pads:_hand_to_attempt": "practice_door",
    "learnloop_sidecar.handlers.workbench:workbench_submit": "practice_door",
    "learnloop.tui.screens.feedback:FeedbackScreen._submit": "practice_door",
    "learnloop.tui.screens.practice:PracticeScreen.submit_stuck_empty": "practice_door (tracked empty stuck answer)",
    "learnloop.cli.app:attempt": "practice_door (unkeyed: its own identity); never at its preflight",
    "learnloop.attempts.attempts:_complete_attempt_with_agent_fallback": "practice_door (the tracked entry point)",
    "learnloop.attempts.attempts:_complete_attempt_with_agent_required": "practice_door (the tracked entry point)",
    "learnloop.attempts.attempts:_complete_blind_graded_attempt": "never (inner: the outer door captured)",
    "learnloop.attempts.attempts:_try_deterministic_grade": "never (inner: the outer door captured)",
    "learnloop.attempts.attempts:complete_self_graded_attempt": "never (inner; a self-grade final may stand on its "
    "freeze's record)",
    "learnloop.attempts.attempts:complete_codex_graded_attempt": "never (inner: the outer door captured)",
    "learnloop.attempts.attempts:complete_empty_stuck_attempt": "never (inner: the outer door captured)",
    "learnloop.attempts.attempts:apply_attempt": "never (the application links no record)",
    "learnloop.attempts.attempts:replay_existing_attempt": "never (replay re-applies an attempt in place)",
    "learnloop.goals.exam_session:_apply_and_complete": "never (exam answers are written inside their own transactions)",
    "learnloop.tutor.teach_back:_grade_and_apply_transcript": "teach_back_close (captured at the close, its own "
    "transaction before grading)",
    "learnloop.teacher.checks:record_answered_check": "lesson_check_answer (captured before grading, its own "
    "transaction)",
    "learnloop.teacher.probes:record_answer": "lesson_probe_answer (captured before grading, its own transaction)",
    "learnloop.goals.exam_seeding:seed_exam_attempts": "never (a historical writer; its record waits for decisions that read it)",
    "learnloop.attempts.observations:_emit_attempt": "never (a historical writer; its record waits for decisions that read it)",
    "learnloop.content.authoring.rung_variants:request_rung_variant": "never (a historical writer; its record waits for decisions that read it)",
    "learnloop.learner.recall_calibration:_attempt": "never (a historical writer; its record waits for decisions that read it)",
    "learnloop.sim.runner:_simulate_one_attempt": "never (a historical writer; its record waits for decisions that read it)",
    "learnloop.sim.diagnostic_validation:_submit_response": "never (a historical writer; its record waits for decisions that read it)",
}
DOOR_CALLS = frozenset({
    "apply_attempt", "_apply_attempt_in_transaction", "complete_attempt_with_ai_fallback",
    "complete_attempt_with_codex_fallback", "complete_attempt_with_ai_required", "complete_attempt_with_codex_required",
    "complete_self_graded_attempt", "complete_empty_stuck_attempt", "complete_codex_graded_attempt",
    "submit_attempt_on"})

#: Every caller of a capture entry point outside the capture module, and what it captures.
CAPTURE_SITES = {
    "learnloop.attempts.attempts:_resolve_attempt_target": "practice_door, at a live door's first decision, before "
    "grading, outside any transaction",
    "learnloop.attempts.attempts:<module>": "re-export for teach-back's close",
    "learnloop_sidecar.handlers.practice:record_self_grade_disclosure": "self_grade_freeze, after the checkpoint commits",
    "learnloop.tutor.teach_back:finish_teach_back": "teach_back_close, before grading",
    "learnloop.teacher.service:_answer_check": "lesson_check_answer, before grading",
    "learnloop.teacher.probes:record_answer": "lesson_probe_answer, before grading",
}

#: The only owners outside the capture and order modules that may name a new object, and why none of them decides.
ALLOWED_NEW_READERS = {
    "learnloop.db.table_roles:<module>": "the tables' roles (registry)",
    "learnloop.db.writer_fence:<module>": "the fenced pairs (registry)",
    "learnloop.adaptive_difficulty.column_classes:<module>": "the place's column class (registry)",
    "learnloop.adaptive_difficulty.protected_tables:<module>": "the place's protected-column kind (registry)",
    "learnloop.attempts.attempts:AttemptDraft": "the record id's field",
    "learnloop.attempts.cold_outcomes:_admit": "a new admission names the record its door captured",
    "learnloop.db.stores.cold_submissions:insert_admission": "the admission's insert, the column hidden from its row",
    **{owner: f"the ordered insert into {table}: it writes the place" for owner, table in ORDERED_INSERTS.items()},
}


#: Every reader of a table named at run time (``FROM {table}``), and why its rows never hand on the place: it hides the
#: column, it never meets an ordered table, it reads named columns or an aggregate, or it is infrastructure that shows
#: every column on purpose.
HIDES, NOT_ORDERED, NAMED, INFRASTRUCTURE = "hides the place", "never an ordered table", "named columns or an " \
    "aggregate", "infrastructure: every column, on purpose"
GENERIC_READERS = {
    "learnloop.adaptive_difficulty.material_view:MaterialView.rows": HIDES,
    "learnloop.adaptive_difficulty.material_view:MaterialView.lookup": HIDES,
    "learnloop.adaptive_difficulty.material_view:MaterialView._entity_withheld": "rows read by keep() only, never "
    "returned",
    "learnloop.adaptive_difficulty.material_view:MaterialView._figure_prediction_withheld": NOT_ORDERED,
    "learnloop.adaptive_difficulty.material_view:MaterialView._opportunity_withheld": "lesson receipts; rows read by "
    "keep() only",
    "learnloop.adaptive_difficulty.material_view:MaterialView.assessment_contract": NAMED,
    "learnloop.adaptive_difficulty.material_view:MaterialView.protected_reading_counts": NAMED,
    "learnloop.attempts.check_end_records:row_kinds": NAMED,
    "learnloop.attempts.facts:_select": HIDES,
    "learnloop.companion.hunch:answered_this_serving": NAMED,
    "learnloop.daily_plan.router_card:CardGatherer._interaction": NAMED,
    "learnloop.data_capture.reading_exposures:_Rows.rows": HIDES,
    "learnloop.data_capture.reading_exposures:_revision.stamp": NAMED,
    "learnloop.db.evidence_order:<module>": "the allocator's maxima",
    "learnloop.db.migrate:_rows_held": NAMED,
    "learnloop.db.repositories:Repository.clear_derived_projection_tables": NAMED,
    "learnloop.db.repositories:Repository.rebuild_stamp_snapshot": NAMED,
    "learnloop.db.repositories:Repository.keep_unchanged_rebuild_stamps": NAMED,
    "learnloop.db.repositories:Repository.consumer_pins_for_versions": NAMED,
    "learnloop.db.repositories:Repository.find_record": NOT_ORDERED,
    "learnloop.db.stores.collection:_check_evidence_reference": NAMED,
    "learnloop.db.stores.data_capture:reading_receipts": NAMED,
    "learnloop.db.stores.diagnosis_review:review_rows": NOT_ORDERED,
    "learnloop.db.stores.facet_projection:_projection_changes": NAMED,
    "learnloop.db.stores.recurrence:projection_present": NAMED,
    "learnloop.db.stores.recurrence:input_fingerprint_parts": NAMED,
    "learnloop.db.stores.span_projection_reads:rows_for": NOT_ORDERED,
    "learnloop.db.stores.span_projection_reads:rows_on_readings": NOT_ORDERED,
    "learnloop.db.stores.workspace_batches:find_receipt": NAMED,
    "learnloop.db.stores.write_provenance:grading_marks": NAMED,
    "learnloop.field.probability_states:StateRenderer._mutable_rows": NAMED,
    "learnloop.field.signals:load_interaction_signals.rows": NOT_ORDERED,
    "learnloop.goals.goal_series_store:_distinct_column": NAMED,
    "learnloop.learner_context:_belief": NAMED,
    "learnloop.ops.capture_report:_row_count": NAMED,
    "learnloop.ops.doctor:_check_deprecated_tables": NAMED,
    "learnloop.router_objective.miss_cause:ledger_mark": NAMED,
    "learnloop.router_objective.report:_first": NAMED,
    "learnloop.router_objective.report:_active_days": NAMED,
    "learnloop.serve_eligibility:verdict_given_items": NAMED,
    "learnloop.serve_eligibility:items_shown": NAMED,
    "learnloop.serve_eligibility:shown_exists": NAMED,
    "learnloop.serve_eligibility:rows_shown": NAMED,
    "learnloop.serve_eligibility:total_shown": NAMED,
    "learnloop.substrate.data_quality:rows": "every column unless named, but its only callers (the quality report "
    "and the dataset export's outcome records) read attempt, cold-measurement, label and question tables, none "
    "ordered",
    "learnloop.substrate.dataset:_ordered_table_rows": "the dataset export: exports the place with its table",
    "learnloop.substrate.rebuild_orchestrator:_rows_in": NAMED,
    "learnloop.substrate.shadow_rebuild:learner_state_snapshot": NAMED,
    "learnloop.substrate.shadow_rebuild:_ledger_counts": NAMED,
    "learnloop.teacher.brief:_brief_item_ids": NAMED,
    "learnloop.teacher.brief:_lesson_exposure": NAMED,
    "learnloop.teacher.cold_report:report": NAMED,
    "learnloop.why.reader:_bad_rows": NAMED,
    "learnloop_sidecar.handlers.sqlite_admin:sqlite_tables": NAMED,
    "learnloop_sidecar.handlers.sqlite_admin:sqlite_table": INFRASTRUCTURE,
    "scripts.ad_surprise_kl:rows": NOT_ORDERED,
    "scripts.rebuild_against_base:_rows": INFRASTRUCTURE,
    "scripts.reveal_stored_collect:rows": HIDES,
    "scripts.sanitize_migration_head_fixture:sweep": NAMED,
    "scripts.sanitize_migration_head_fixture:_rowid_digest": INFRASTRUCTURE,
    "scripts.table_review:copy_facts": NAMED,
}


@pytest.fixture(scope="module")
def src():
    return modules()


def test_every_census_site_is_classified_and_none_is_gone(src):
    found = census_owners(src)
    assert sorted(found - set(READERS)) == [], "unclassified census sites: classify each in READERS"
    assert sorted(set(READERS) - found) == [], "a classified census site is gone"
    assert {cls for cls, _decision in READERS.values()} <= set(CASES)


def test_each_ordered_table_has_one_insert_and_it_takes_its_place(src):
    import re

    for site in sites(src):
        for table in ORDERED_INSERTS.values():
            if any(re.search(rf"INSERT\s+(?:OR\s+\w+\s+)?INTO\s+{table}\b", text, re.IGNORECASE)
                   for text in site.texts):
                assert ORDERED_INSERTS.get(site.owner) == table, f"another insert into {table}: {site.owner}"
    by_owner = {site.owner: site for site in sites(src)}
    for owner in ORDERED_INSERTS:
        site = by_owner[owner]
        assert "NEXT" in site.names and "evidence_order" in site.names, f"{owner} takes no place"


def test_every_application_door_names_its_capture_source(src):
    callers = {site.owner for site in sites(src) if site.calls & DOOR_CALLS}
    assert sorted(callers - set(SOURCES)) == [], "unclassified application doors: name each one's capture source"
    assert sorted(set(SOURCES) - callers) == [], "a classified door is gone"


def test_every_capture_caller_is_a_classified_source(src):
    found = capture_callers(src)
    assert sorted(found - set(CAPTURE_SITES)) == [], "an unclassified caller of a capture entry point"
    assert sorted(set(CAPTURE_SITES) - found) == [], "a classified capture caller is gone"


def test_nothing_outside_the_capture_reads_the_new_objects(src):
    found = new_object_readers(src)
    assert sorted(found - set(ALLOWED_NEW_READERS)) == [], "a reader of the place, a record or the record id"
    assert sorted(set(ALLOWED_NEW_READERS) - found) == [], "an allowed reader is gone"


def test_every_select_star_of_an_ordered_table_or_the_admissions_hides_the_new_column(src):
    assert sorted(unhidden_star_readers(src)) == []


def test_every_reader_of_a_run_time_table_is_classified_and_those_that_hide_do(src):
    found = generic_readers(src)
    assert sorted(set(found) - set(GENERIC_READERS)) == [], "an unclassified reader of a table named at run time"
    assert sorted(set(GENERIC_READERS) - set(found)) == [], "a classified reader is gone"
    assert sorted(owner for owner, why in GENERIC_READERS.items() if why == HIDES and not found[owner]) == []


def test_nothing_links_a_record_to_its_attempt(src):
    """A record is captured beside an answer, never joined to its transaction: no source writes an application."""

    import re

    insert = re.compile(r"INSERT\s+(?:OR\s+\w+\s+)?INTO\s+evidence_submission_applications\b", re.IGNORECASE)
    writers = {site.owner for site in sites(src) if any(insert.search(text) for text in site.texts)}
    assert writers == set()


def test_no_source_sets_a_transaction_scoped_pragma_a_capture_would_reset():
    """A capture's own COMMIT resets ``defer_foreign_keys`` on its connection. No caller sets it, so that is a limit
    on paper only; a source that starts setting it makes the limit real and must face this test first."""

    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    setters = sorted(str(path.relative_to(root)) for directory in ("src", "scripts")
                     for path in (root / directory).rglob("*.py") if "defer_foreign_keys" in path.read_text().lower())
    assert setters == []


# -- The gate's detectors fire --------------------------------------------------------------------------------------------


def test_the_gate_detects_an_aliased_read_through_a_module_constant():
    snippet = {"learnloop.fake": 'TABLE = "evidence_submissions"\n\n\ndef peek(connection):\n'
                                 '    return connection.execute(f"SELECT id FROM {TABLE}").fetchall()\n'}
    assert "learnloop.fake:peek" in new_object_readers(snippet)  # and the module body that holds the constant


def test_the_gate_detects_a_read_through_an_imported_constant():
    snippet = {"learnloop.names": 'COLUMN = "evidence_seq"\n',
               "learnloop.fake": 'from learnloop.names import COLUMN\n\n\ndef newest(connection):\n'
                                 '    return connection.execute("SELECT MAX(" + COLUMN + ") FROM reveal_events")\n'}
    assert "learnloop.fake:newest" in new_object_readers(snippet)


def test_the_gate_detects_a_select_star_that_keeps_the_place():
    snippet = {"learnloop.fake": 'def rows(connection):\n'
                                 '    return connection.execute("SELECT * FROM reveal_events").fetchall()\n',
               "learnloop.kept": 'from learnloop.db import evidence_order\n\n\ndef rows(connection):\n'
                                 '    return [evidence_order.hide(dict(r)) for r in connection.execute('
                                 '"SELECT * FROM reveal_events")]\n'}
    assert unhidden_star_readers(snippet) == {"learnloop.fake:rows"}


def test_the_gate_detects_a_decision_on_the_drafts_record():
    snippet = {"learnloop.fake": 'def decide(draft):\n    return "primed" if draft.evidence_submission_id else "cold"\n'}
    assert new_object_readers(snippet) == {"learnloop.fake:decide"}


def test_the_gate_detects_an_unclassified_capture_caller():
    snippet = {"learnloop.fake": 'from learnloop.attempts import evidence_capture\n\n\ndef sneaky(v, r, d):\n'
                                 '    return evidence_capture.at_practice_door(v, r, d, item=None, '
                                 'learning_object_id=None, inputs=None, decision=None)\n'}
    assert capture_callers(snippet) == {"learnloop.fake:sneaky"}


def test_the_gate_detects_a_quoted_and_a_composed_select_star():
    snippet = {"learnloop.fake": 'def quoted(connection):\n'
                                 '    return connection.execute(\'SELECT * FROM "reveal_events"\').fetchall()\n\n\n'
                                 'def composed(connection):\n'
                                 '    return connection.execute("SELECT * " + "FROM lesson_checks").fetchall()\n'}
    assert unhidden_star_readers(snippet) == {"learnloop.fake:quoted", "learnloop.fake:composed"}


def test_the_gate_detects_a_reader_of_a_table_named_at_run_time():
    snippet = {"learnloop.fake": 'def any_table(connection, table):\n'
                                 '    return connection.execute(f"SELECT * FROM {table}").fetchall()\n'}
    assert generic_readers(snippet) == {"learnloop.fake:any_table": False}
