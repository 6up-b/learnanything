"""What other test files use from ``tests/test_mobile_allowlist.py``, kept here because a test file never
imports another (``tests/test_test_layout.py``)."""


#: Practice and the session. test_mobile_rpc.py holds what each entry may do; here, only that the
#: "never phone-allowed" pins below cannot drift from it.
M2_ALLOWED = frozenset({
    "start_session", "adopt_session", "get_session", "end_session", "update_session_checkpoint",
    "clear_session_checkpoint", "get_today_queue", "open_queue_item", "get_practice_item", "get_probe_contract",
    "save_practice_draft", "submit_attempt", "submit_dont_know", "skip_practice_item",
    "acknowledge_practice_submission", "get_feedback", "get_attempt", "get_grading_clarification",
    "answer_grading_clarification", "diagnosis_status", "submit_eliciting_response",
})
#: The plan, the router's decisions, feedback parity without probes and the item's own hints.
#: ``followup_next`` (``V3_ALLOWED``) and the adaptive hint jobs are not here
#: (docs/reviews/phone-v2-v2-today-plan.md).
V2_ALLOWED = frozenset({
    "get_daily_plan", "get_today_headline", "get_start_summary", "next_plan_item", "set_plan_minutes",
    "plan_keep_going", "plan_more_new", "plan_reading_ended", "plan_learner_pick", "router_objective_explain",
    "record_answer_display", "record_diagnosis_feedback", "trigger_regrade", "rate_followup", "followup_status",
    "followup_continue_without", "followup_show_anyway", "record_hypothesis_exposure", "record_hypothesis_mark",
    "practice.record_hint_reveal",
})
#: A generated follow-up probe opened by Next on the phone.
V3_ALLOWED = frozenset({"followup_next"})
#: The phone's start-only prefetch, gated with the plan's other methods.
IH0_ALLOWED = frozenset({"plan_prefetch"})
#: "Something else would help": the options (a read) and the choice (a plan write).
IH3_ALLOWED = frozenset({"plan_something_else_options", "plan_something_else"})
#: The phone Reader (the reading, its asks and captures, an item *as printed*), and the Read tab's book list.
V4_ALLOWED = frozenset({
    "reader.prompt_contract", "reader.render_view", "reader.guide_plan", "reader.get_progress", "reader.saved_place",
    "reader.mark_section_progress", "reader.log_activity", "reader.dose_offer", "reader.dose_offer_event",
    "reader.ask", "reader.ask_history", "reader.capture", "practice.as_printed", "get_source_library",
    # A taken extra question is answered as the desktop's quick-check card answers it.
    "reader.authored_question_action",
})
WB3_ALLOWED = frozenset({
    "adherence.launch_surface", "adherence.set_pause_day", "adherence.set_cliffhanger",
    "adherence.wrap_up_summary", "practice.defer_not_now", "practice.record_reaction",
    "practice.motivation_anchor", "pad.spoken.transcribe",
})
#: Lessons you can find: the phone's Today names an open lesson, read only (no lesson is served there), and the
#: question screen reads again whether a new lesson reply makes its answer practice (read only too).
LF_ALLOWED = frozenset({"lesson.open_lessons", "practice.lesson_reply_line"})
PHONE_ALLOWED = (M2_ALLOWED | V2_ALLOWED | V3_ALLOWED | V4_ALLOWED | IH0_ALLOWED | IH3_ALLOWED | LF_ALLOWED
                 | WB3_ALLOWED)
# Desktop-only capture RPCs, and the sidecar RPCs of the Today start summary, the diagnosis card,
# the practice index and placement. Pinned by name so a registry rename cannot make the blanket test
# above vacuous for them.
DESKTOP_ONLY_CAPTURE_RPCS = ("resume_capture_route", "get_capture_media")
MAIN_SIDECAR_RPCS = (
    "get_start_summary",
    "diagnosis_status",
    "record_diagnosis_feedback",
    "find_practice",
    "record_practice_usage",
    "placement_self_report",
    "get_placement_state",
    "start_quick_check",
)
# The daily loop's finite plan (mvp-0.14), pinned by name. The phone allows it, filtered at the step
# (V2_ALLOWED above), so the pins below say "phone-allowed exactly as V2_ALLOWED lists". The plan also
# extends get_today_queue (no re-entry cap while the plan serves) and reader.mark_section_progress (the
# reading block's progress), pinned here too.
DAILY_PLAN_RPCS = (
    "get_daily_plan",
    "set_plan_minutes",
    "next_plan_item",
    "plan_reading_ended",
    "plan_keep_going",
    "plan_more_new",
    "plan_learner_pick",
    "get_today_headline",
    "plan_prefetch",
    "plan_something_else_options",
    "plan_something_else",
)
DAILY_PLAN_EXTENDED_RPCS = ("get_today_queue", "reader.mark_section_progress")
# Learner-text gaps (mvp-0.16) add get_learner_text_gap and
# reverse_learner_text_gap (the overlay's gap reading and its one-tap
# reversals) and extend the two ask RPCs, which
# queue a reading and return learnerGap. Desktop only.
LEARNER_TEXT_GAP_RPCS = ("get_learner_text_gap", "reverse_learner_text_gap", "ask_tutor_question", "reader.ask")
# Facet identity adds the ingest activity's merge list and its one-tap undo
# (a facets.yaml rewrite and owner verdicts), and the owner's one-tap decision
# on a reword held for confirm. Desktop only.
FACET_IDENTITY_RPCS = ("list_facet_identity_actions", "undo_facet_identity_action", "decide_facet_reword")
