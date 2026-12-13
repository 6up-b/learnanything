from __future__ import annotations

from dataclasses import replace as _dataclass_replace
import sqlite3
from typing import Any, Literal

from pydantic import Field

from learnloop.clock import utc_now_iso
from learnloop.ai.errors import CodexUnavailable
from learnloop.config import CODEX_PROVIDER_NAMES
from learnloop.content.sources.exam_material import HELD_GRADING_UNAVAILABLE
from learnloop.attempts import cold_outcomes, evidence_capture
from learnloop.attempts.attempts import (
    AttemptDraft,
    AttemptResult,
    AttemptValidationError,
    SelfGradeErrorAttribution,
    SelfGradeInput,
    complete_attempt_with_ai_fallback,
    complete_attempt_with_ai_required,
    complete_attempt_with_codex_fallback,
    complete_attempt_with_codex_required,
    complete_empty_stuck_attempt,
    grade_output_refused,
)
from learnloop.attempts.hint_fold import ServerHintFold, read_fold
from learnloop.attempts.reveal_ledger import serving_draft
from learnloop.attempts.stuck import stuck_attempt_type
from learnloop.attempts.post_attempt import (
    CompletionRouteUnknown,
    probe_route,
    run_post_attempt_pipeline,
)
from learnloop.tutor.tutor_qa import hint_equivalents_for_submission
from learnloop.hints.map_builder import schedule_build_on_serve
from learnloop.hints.telemetry import (
    attach_reveals_to_attempt,
    record_authored_reveal,
    stamp_submission,
    stamp_window_submission,
    telemetry_enabled,
)
from learnloop.diagnosis.probe_episodes import enter_episode, episode_hypothesis_set
from learnloop.diagnosis.probe_controls import (
    BLOCK_CONTINUES,
    BLOCK_NOT_OPEN,
    BLOCK_UNCERTAIN,
    end_block_after_answer,
    episode_contract,
    next_probe_item,
    stop_diagnosing_and_teach,
)
from learnloop.diagnosis.probe_presentations import (
    LEARNER_REFUSED_PROBE,
    PROBE_ITEM_ANSWER_SHOWN,
    LearnerRefusedPin,
    ProtectedInstrument,
    RoutineDisplayCovered,
    commit_item_presentation,
    probe_serving_block_reason,
    probe_value_block_reason,
    routine_display_covers_item,
    serve_presentation,
    validate_presentation_for_submission,
)
from learnloop.diagnosis.probe_episodes import PROBE_ITEM_PROTECTED
from learnloop.diagnosis.probes import probe_posterior
from learnloop.scheduling.scheduler import SchedulerSession, serve_due_queue
from learnloop.attempts.trace_evidence import (
    compose_learner_trace,
    decide_elicitation,
    elicited_explanations_in,
)
from learnloop_sidecar.assessment_doors import ASSESSMENT_HELD
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.dto import ParamsModel, to_camel, versioned
from learnloop_sidecar.errors import SidecarError
from learnloop_sidecar.handlers.ai_providers import ready_grading_provider
from learnloop_sidecar.handlers.queue import (
    PracticeItemInput,
    _sections,
    offer_trace_for,
    publish_offer,
)
from learnloop_sidecar.handlers.serializers import practice_item_detail
from learnloop_sidecar.handlers.sessions import (
    KEEP_EARLIER_OPENED,
    KEEP_HINT_SEEN,
    SessionCheckpointInput,
    clear_checkpoint,
    draft_plan_presentation,
    draft_self_grade_disclosure,
    patch_checkpoint,
    phone_claim_owner,
    require_owned_session,
    settle_self_grade_disclosure,
)
from learnloop_sidecar.logging import debug_enabled, log_event
from learnloop_sidecar.registry import method
from learnloop_sidecar.request_origin import (
    DESKTOP_PRACTICE,
    PHONE_PRACTICE,
    host_mutation,
    phone_probes_on,
    practice_surface,
)
from learnloop_sidecar.serving import (
    device_filter,
    refuse_device_ineligible_item,
    refuse_generated_probe_door,
    refuse_held_out_item,
    refuse_inactive_learning_object,
    refuse_unservable_item,
)


class PracticeDraftCheckpoint(ParamsModel):
    session_id: str
    practice_item_id: str
    answer_md: str
    hints_used: int = 0
    # Stable client retry key for the attempt being composed. Optional: a
    # client that does not persist one gets no recovery.
    submission_id: str | None = None
    scheduler_candidate_id: str | None = None
    #: The plan presentation the draft answers. Kept with the
    #: draft's retry key in the session checkpoint, so a draft
    #: resumed after a restart submits bound to it; binding happens at submit
    #: (the attempt row), never here.
    plan_presentation_id: str | None = None
    #: mvp-0.13: the draft is being written after "I'm stuck".
    #: Kept with the draft so a navigation or restart before the grade
    #: commits restores the stuck answer it was, not an ordinary one.
    declared_stuck: bool = False
    #: The first-hint progress marker, kept
    #: with the draft's retry key so a restored draft keeps it.
    first_hint_progress: Literal["no_draft", "draft_started"] | None = None
    #: A hint of any kind was seen on this draft (an
    #: authored reveal, a delivered hint, a carried hint or book), kept with
    #: the retry key, whatever the switches, so a draft restored without a
    #: marker knows its first hint's timing is unknown. Never read by
    #: grading, scheduling or the assistance count (``hints_used``).
    hint_seen: bool | None = None
    #: The original page was
    #: opened before Submit, kept with the retry key so a restored draft still
    #: counts it as the book (one hint-equivalent, the submit's existing
    #: ``bookCounted`` component). Never read by grading or scheduling.
    page_seen: bool | None = None
    #: The Ask panel's *earlier on this
    #: question* was opened before Submit on this draft. Kept with the retry
    #: key; the submit counts it as one hint-equivalent from the checkpoint.
    earlier_opened: bool | None = None


class SelfGradeDisclosureInput(ParamsModel):
    """UX Phase 4 (Codex review F1): the whole trace a plain self-grade froze
    before it shows a full answer: the answer exactly as Submit sends it and
    the volunteered line apart, under the draft's retry key."""

    session_id: str
    practice_item_id: str
    submission_id: str
    answer_md: str
    explanation_md: str | None = None
    # With a display id this is not a freeze but one display of
    # the key for the draft frozen already (the screen writes one before the
    # key appears and at each renewal); a retry of that write reuses it.
    display_id: str | None = Field(default=None, min_length=1, max_length=128)


class PracticeSubmissionRecoveryInput(ParamsModel):
    session_id: str
    practice_item_id: str
    submission_id: str


class PracticeSubmissionAcknowledgementInput(ParamsModel):
    session_id: str
    practice_item_id: str
    submission_id: str


class SelfGradeErrorAttributionDto(ParamsModel):
    error_type: str
    criterion_id: str | None = None


class SelfGradeInputDto(ParamsModel):
    criterion_points: dict[str, float]
    confidence: int
    fatal_errors: list[str] | None = None
    error_type: str | None = None
    notes: str | None = None
    error_attributions: list[SelfGradeErrorAttributionDto] | None = None


class SubmitAttemptInput(ParamsModel):
    session_id: str
    practice_item_id: str
    answer_md: str
    attempt_type: str
    #: The optional one-line justification, submitted as its own
    #: field. `answer_md` is the answer and nothing else — a client never
    #: appends the volunteered line to it, because that made a text delimiter a
    #: cross-language contract that only a comment held together.
    explanation_md: str | None = None
    hints_used: int = 0
    #: The answer box's authored reveals on
    #: their own, apart from the book and the workbench's help the server
    #: counts itself (``combine_held``). Absent (an older client): the legacy rule, carried hints plus the book.
    authored_hints: int | None = Field(default=None, ge=0)
    #: The client counted a book in its count
    #: (``bookLeft``: a problem since abandoned), its own component, ORed into
    #: the book (``combine_held``). Absent: no client-held book is assumed.
    book_counted: bool | None = None
    latency_seconds: int | None = None
    #: Active seconds on this attempt (migration 252), on the router objective's active
    #: clock, summed across resumes of the draft. Never blended with ``latency_seconds``. Absent: stored as missing.
    active_seconds: int | None = Field(default=None, ge=0)
    self_grade: SelfGradeInputDto | None = None
    primed: bool = False
    # The committed presentation this submission consumes.
    probe_presentation_id: str | None = None
    # Learner answer confidence (1-5), logged-only.
    answer_confidence: int | None = None
    assessment_contract_version_id: str | None = None
    submission_id: str | None = None
    scheduler_candidate_id: str | None = None
    #: The daily-plan presentation this answer is to (the plan
    #: step's ``presentationId``). A wrong or consumed id never fails the
    #: submit: the attempt records unbound.
    plan_presentation_id: str | None = None
    #: mvp-0.13: the answer was written after "I'm stuck" ("Write what you
    #: can, or what's confusing you"). It may be empty. Still an ordinary
    #: attempt of ``attempt_type``: graded when it has text, a deterministic
    #: zero when empty.
    declared_stuck: bool = False
    #: The optional "Felt: easy / about
    #: right / hard" tap, sent only when tapped; stored only with
    #: ``adaptive_difficulty.rating_tap`` on. Logged only.
    difficulty_rating: Literal["easy", "about_right", "hard"] | None = None
    #: Whether an answer had been started when the first hint of
    #: this attempt was revealed; stored only with ``forecast_receipts`` on.
    first_hint_progress: Literal["no_draft", "draft_started"] | None = None


class DontKnowInput(ParamsModel):
    session_id: str
    practice_item_id: str
    hints_used: int = 0
    #: The answer box's authored reveals on
    #: their own, apart from the book and the workbench's help the server
    #: counts itself (``combine_held``). Absent (an older client): the legacy rule, carried hints plus the book.
    authored_hints: int | None = Field(default=None, ge=0)
    #: The client counted a book in its count
    #: (``bookLeft``: a problem since abandoned), its own component, ORed into
    #: the book (``combine_held``). Absent: no client-held book is assumed.
    book_counted: bool | None = None
    latency_seconds: int | None = None
    active_seconds: int | None = Field(default=None, ge=0)
    #: Read by nothing: the answer is an empty stuck answer, scored 0 with no
    #: self-grade. Kept so a client that still sends one is not refused.
    self_grade: SelfGradeInputDto | None = None
    probe_presentation_id: str | None = None
    answer_confidence: int | None = None
    assessment_contract_version_id: str | None = None
    submission_id: str | None = None
    scheduler_candidate_id: str | None = None
    #: The daily-plan presentation this answer is to.
    plan_presentation_id: str | None = None
    #: As on ``SubmitAttemptInput``.
    difficulty_rating: Literal["easy", "about_right", "hard"] | None = None
    first_hint_progress: Literal["no_draft", "draft_started"] | None = None


class SkipInput(ParamsModel):
    session_id: str
    practice_item_id: str


class HintRevealInput(ParamsModel):
    """Adaptive hints H0: one authored hint the practice screen revealed."""

    session_id: str = Field(min_length=1)
    practice_item_id: str = Field(min_length=1)
    #: The screen's stable submission key for the attempt in progress (the
    #: one its submit will send): the row is attached to that submission's
    #: attempt and to no other.
    submission_id: str = Field(min_length=1)
    #: 0-based: the hint shown is ``item.hints[authored_index]``.
    authored_index: int = Field(ge=0)
    #: The draft the hint was revealed on; only its hash and length are kept.
    answer_md: str = ""
    #: The client's press time (ISO 8601); the sidecar's own when absent.
    revealed_at: str | None = None


#: The hint telemetry RPCs (desktop only; pinned in tests/test_mobile_allowlist.py).
HINT_TELEMETRY_RPCS = ("practice.record_hint_reveal",)


class ServePracticeItemInput(ParamsModel):
    practice_item_id: str
    #: The open session this serve belongs to. Absent for read-only opens (the
    #: feedback screen re-reading the prompt, the inspector), which must not be
    #: offered an elicitation at all — see `get_practice_item`.
    session_id: str | None = None
    #: Canonical sources: the ``find_practice`` proposal
    #: (and, for a textbook exercise, its import) the learner picked this item
    #: from with the daily plan off. This open-list serve records the pick's
    #: delivery, once.
    proposal_id: str | None = None
    source_exercise_import_id: str | None = None


def _require_active_item(vault, practice_item_id: str):
    """One terminal lifecycle gate for every practice write/serve."""

    item = vault.practice_items.get(practice_item_id)
    if item is None:
        raise SidecarError("not_found", f"Practice item {practice_item_id} not found.")
    if item.status != "active":
        raise SidecarError(
            "item_retired",
            f"Practice item {practice_item_id} has been retired and cannot be served.",
            details={"practice_item_id": practice_item_id},
        )
    return item


def followup_surface(ctx: SidecarContext) -> str | None:
    """The doors with the follow-up pending and skip UI. The desktop, and the phone (its held
    feedback, *Continue without it*, *Show anyway*), whose miss opens its workflow under the
    phone's surface. The question it prepares is the phone's to serve with the host's
    ``phone_probes``, and otherwise the desktop's."""

    from learnloop.followup_serve.gates import PHONE_SURFACE, SERVING_SURFACE

    return SERVING_SURFACE if ctx.request_origin is None else PHONE_SURFACE


@method("get_practice_item", ServePracticeItemInput)
def get_practice_item(ctx: SidecarContext, params: ServePracticeItemInput) -> dict[str, Any]:
    """Serve one item, carrying the explanation elicitation decision for this serve.

    The decision rides on the served DTO rather than on its own call because it
    is a property of *this* serve and not of the item: the same item opened
    later in the same session may be past the per-session budget, and a cached
    per-item answer would quietly defeat the budget rule. All five arms travel, not just
    the boolean — "we did not ask" has four distinct meanings and the elicitation's revert
    criterion has to tell them apart.

    Without a session there is no budget to spend against, so no decision is
    made at all (``None``, not a fabricated "no"): a read-only open is not a
    serve, and reporting it as a declined elicitation would put a learner-facing
    event in the record where nothing happened.
    """

    vault, repository = ctx.require_vault()
    item = vault.practice_items.get(params.practice_item_id)
    if item is None:
        raise SidecarError("not_found", f"Practice item {params.practice_item_id} not found.")
    refuse_device_ineligible_item(ctx.request_origin, vault, item)
    phone_probes = phone_probes_on(ctx.request_origin)
    # A lesson's delayed check burns on a phone whatever ``phone_probes`` says, so every phone's door takes the
    # session pin (it runs only inside a claim; an ordinary item is refused nothing by it).
    refuse_generated_probe_door(ctx.request_origin, repository, item, serve=params.session_id is not None,
                                phone_probes=phone_probes,
                                owned=phone_claim_owner(ctx, repository, params.session_id, phone_probes=True))
    # The draft this session's serve would submit, read once for the serve's three readings of it.
    draft = serving_draft(repository, params.session_id)
    if params.session_id is not None:
        item = _require_active_item(vault, params.practice_item_id)
        # A session serve of a dormant/resolved LO's item, or of one made from
        # held-out material, is refused; read-only opens (feedback, inspector)
        # still render it.
        refuse_unservable_item(vault, item)
        refuse_held_out_item(vault, repository, item)
        # A session serve revalidates a cold check (a stale list, a restored
        # session, a deep link) against the one eligibility decision: deferred
        # while a time-bounded hold lasts, served as practice when submit
        # would prime it (the eligibility stage).
        from learnloop_sidecar.handlers.queue import revalidate_cold_check

        eligibility = revalidate_cold_check(vault, repository, item.id, draft=draft)
    else:
        eligibility = None
    pick = None
    if params.session_id is not None and params.proposal_id:
        # A picked proposal is re-checked BEFORE anything is served (an item
        # reserved for a held-out exam since it was proposed is refused);
        # its delivery is recorded after the serve.
        from learnloop_sidecar.handlers.daily_plan import select_on_open

        pick = select_on_open(ctx, practice_item_id=params.practice_item_id, session_id=params.session_id,
                              proposal_id=params.proposal_id,
                              source_exercise_import_id=params.source_exercise_import_id)
    # Only a session serve opens a cold administration, behind the guard
    # above; a read without a session (feedback, the inspector) never does.
    detail = practice_item_detail(
        vault, repository, params.practice_item_id, administer=params.session_id is not None, draft=draft
    )
    if params.session_id is not None:
        # A session serve is the decision the diagnosis lag rate counts.
        from learnloop_sidecar.handlers.queue import record_diagnosis_serve

        record_diagnosis_serve(ctx, repository, params.session_id)
        if pick is not None:
            from learnloop_sidecar.handlers.daily_plan import deliver_on_open

            detail["proposalDelivery"] = to_camel(deliver_on_open(ctx, *pick))
    if eligibility is not None:
        from learnloop_sidecar.handlers.queue import eligibility_dto

        detail["eligibility"] = eligibility_dto(eligibility)
    if params.session_id is not None:
        # "Not right now" is offered by the server's own predicate (the one its RPC refuses by), with what pressing
        # it does at this vault's tag.
        from learnloop_sidecar.deferral_view import deferral_view

        detail["notRightNow"] = to_camel(deferral_view(vault, repository, item.id, draft=draft))
    if params.session_id is not None:
        # A due "Check once" is served cold: the banner, help never blocked with its consequence stated, and
        # a header that locates nothing until feedback. Absent otherwise.
        from learnloop.clock import SystemClock
        from learnloop.intent.checks import served_check

        check = served_check(vault, repository, item.id, now=SystemClock().now())
        if check is None:
            # From mvp-0.34, a due cold follow-up with no "Check once"
            # is served the same way (the take step, never "no hints").
            from learnloop.intent.checks import cold_followup_view

            check = cold_followup_view(vault, repository, item.id, now=SystemClock().now())
        if check is not None:
            detail["intentCheck"] = to_camel(check)
    if params.session_id is not None and ctx.request_origin is not None:
        # The day's randomized check is answered cold. The
        # server says so on the serve itself, so a question restored from a checkpoint (a reload,
        # another device) offers no help either, as the step that opened it didn't. Never a label.
        # The checkpoint's draft names the presentation it answers, so a check restored on a later
        # day (no longer in today's plan) is still cold.
        from learnloop.daily_plan.engine import PlanEnv, open_randomized_check
        from learnloop_sidecar.handlers.sessions import checkpoint_plan_presentation

        restored = checkpoint_plan_presentation(repository.fetch_session_checkpoint(params.session_id),
                                                practice_item_id=item.id)
        if open_randomized_check(PlanEnv(vault=vault, repository=repository), item.id, presentation_id=restored):
            detail["noHelp"] = True
    if params.session_id is not None:
        _say_lesson_reply(vault, repository, item, detail, session_id=params.session_id)
    detail["elicitation"] = (
        None
        if params.session_id is None
        else to_camel(
            decide_elicitation(
                item,
                config=vault.config.trace_evidence,
                elicitations_this_session=elicited_explanations_in(
                    repository.session_learner_answers(params.session_id)
                ),
            ).as_dict()
        )
    )
    if params.session_id is not None:
        # With hints.maps.build_on_serve, a session serve starts
        # the item's approach-map build in the background when its revision
        # has none, after the response is built. The serve never waits on it,
        # fails because of it or changes because of it.
        _schedule_approach_map(ctx, vault, repository, item.id)
    return detail


def _say_lesson_reply(vault, repository, item, detail: dict[str, Any], *, session_id: str) -> None:
    """``lessonReplyLine`` on a session serve: unopened lesson replies alone make this answer practice
    (``learnloop_sidecar.lesson_reply_line``). Where the serve's own sentence says "you've seen this answer" (a Check
    once made practice; a withdrawn cold follow-up's message), that sentence names the reply instead, and the screen
    shows no second line for it. Changes no decision, administration or record, and a failure here leaves the serve as
    it was without the line: the serve may already have withdrawn a follow-up or opened an administration."""

    try:
        line = _lesson_reply_line_from_dto(vault, repository, item, detail, session_id=session_id)
    except Exception:  # noqa: BLE001 - see above
        log_event("lesson_reply_line_failed", practice_item_id=item.id)
        line = False
    detail["lessonReplyLine"] = line
    if not line:
        return
    from learnloop_sidecar import lesson_reply_line as LRL

    check, eligibility = LRL.worded(True, intent_check=detail.get("intentCheck"), eligibility=detail.get("eligibility"))
    if check is not None:
        detail["intentCheck"] = check
    if eligibility is not None:
        detail["eligibility"] = eligibility


def _lesson_reply_line_from_dto(vault, repository, item, detail: dict[str, Any], *, session_id: str) -> bool:
    """The line from what the serve's own DTO says (its keys are camel-cased: ``assessmentHold``,
    ``activeFollowupKind``), so the screen and the line cannot disagree about which screen this is."""

    from learnloop_sidecar import lesson_reply_line as LRL

    return not LRL.excluded(item, assessment_hold=detail.get("assessmentHold"), intent_check=detail.get("intentCheck"),
                            cold_followup=detail.get("activeFollowupKind") is not None,
                            no_help=bool(detail.get("noHelp")),
                            diagnostic=LRL.diagnostic_presentation(vault, repository, item, session_id=session_id),
                            ) and LRL.covered_by_new_replies(vault, repository, item.id, session_id=session_id)


class LessonReplyLineInput(ParamsModel):
    practice_item_id: str
    session_id: str | None = None


@method("practice.lesson_reply_line", LessonReplyLineInput)
def practice_lesson_reply_line(ctx: SidecarContext, params: LessonReplyLineInput) -> dict[str, Any]:
    """The practice screen's re-read of ``lessonReplyLine`` (on returning from the lesson, or to the window): the same
    answer the serve gave, read again, serving nothing (no claim, no administration, no served record), with the
    serve's sentences that can name the reply worded for that answer now, so the screen changes them together:
    ``practiceBanner`` (when the item is a Check once made practice now; null otherwise) and ``withdrawnMessage`` (what
    a cold follow-up withdrawn because its answer was shown says; the screen uses it only where its serve said so).
    Each says only what the decisions already say; the re-read decides nothing about the follow-up itself."""

    from learnloop.clock import SystemClock
    from learnloop.content.sources.exam_material import held_item
    from learnloop.intent.checks import cold_followup_view, served_check
    from learnloop_sidecar import lesson_reply_line as LRL

    vault, repository = ctx.require_vault()
    item = vault.practice_items.get(params.practice_item_id)
    if item is None:
        raise SidecarError("not_found", f"Practice item {params.practice_item_id} not found.")
    try:
        # The same facts the serve's DTO carries, read from the same sources (``practice_item_detail``, the intent
        # views, the randomized check).
        now = SystemClock().now()
        check = served_check(vault, repository, item.id, now=now) or cold_followup_view(vault, repository, item.id,
                                                                                        now=now)
        line = not LRL.excluded(
            item, assessment_hold=held_item(repository, item.id), intent_check=check,
            cold_followup=any(repository.active_followup_task_for_item(item.id, kind=kind) is not None
                              for kind in ("cold_retry", "certification_cold_probe")),
            no_help=_randomized_check(ctx, vault, repository, item.id, params.session_id),
            diagnostic=LRL.diagnostic_presentation(vault, repository, item, session_id=params.session_id),
        ) and LRL.covered_by_new_replies(vault, repository, item.id, session_id=params.session_id)
    except Exception:  # noqa: BLE001 - an optional label: no line rather than an error on the practice screen
        # Said as ``readFailed``, not as an answer: the screen then keeps saying nothing about a new reply until a
        # read succeeds, rather than taking "no line" as news that the reply is no longer new.
        log_event("lesson_reply_line_failed", practice_item_id=item.id)
        return versioned({"lessonReplyLine": False, "practiceBanner": None, "withdrawnMessage": None,
                          "readFailed": True})
    from learnloop import serve_eligibility
    from learnloop.intent.checks import LESSON_REPLY_PRACTICE_BANNER, PRACTICE_BANNER

    practice_check = check if check is not None and check.get("banner") in (
        PRACTICE_BANNER, LESSON_REPLY_PRACTICE_BANNER) else None
    worded_check, worded_withdrawal = LRL.worded(
        line, intent_check=practice_check,
        eligibility={"reason": serve_eligibility.COLD_CHECK_ANSWER_SHOWN})
    return versioned({"lessonReplyLine": line,
                      "practiceBanner": worded_check["banner"] if worded_check is not None else None,
                      "withdrawnMessage": worded_withdrawal["message"] if worded_withdrawal is not None else None,
                      "readFailed": False})


def _randomized_check(ctx: SidecarContext, vault, repository, practice_item_id: str, session_id: str | None) -> bool:
    """The serve's ``noHelp`` read again: on a device, the day's randomized check is answered with no help."""

    if session_id is None or ctx.request_origin is None:
        return False
    from learnloop.daily_plan.engine import PlanEnv, open_randomized_check
    from learnloop_sidecar.handlers.sessions import checkpoint_plan_presentation

    restored = checkpoint_plan_presentation(repository.fetch_session_checkpoint(session_id),
                                            practice_item_id=practice_item_id)
    return open_randomized_check(PlanEnv(vault=vault, repository=repository), practice_item_id,
                                 presentation_id=restored)


def _schedule_approach_map(ctx: SidecarContext, vault, repository, practice_item_id: str) -> None:
    try:
        schedule_build_on_serve(vault, repository.sqlite_path, practice_item_id,
                                client=getattr(ctx, "approach_map_client", None),
                                builds=getattr(ctx, "map_builds", None))
    except Exception as exc:  # noqa: BLE001 -- never reaches the serve
        log_event("approach_map_schedule_failed", practice_item_id=practice_item_id, error=type(exc).__name__)


class ProbeContractInput(ParamsModel):
    practice_item_id: str
    session_id: str | None = None


#: Sentinel for a durable assignment that no session's slate owns.
_OTHER_SESSION = object()
#: Why a router-owned episode's item is not a probe now: the router has not decided its next observation.
ROUTER_DECISION_PENDING = "router_decision_pending"


def _committed_presentation(repository, episode, session_id: str | None):
    """The durable presentation this open of the item should consume.

    Routine probes are precommitted alongside a `scheduler_slate_candidates`
    row, so `active_probe_presentation_for_session` finds them by joining the
    session's slate. A CAUSAL probe (`probe_offer.accept_probe_offer`)
    has no scheduler candidate at all — it is minted by a learner action, not
    by the planner — so that join misses it. Committing a SECOND presentation
    for the same item would drop the `causal_probe` selection component pinning
    the candidate and blind-bundle ids, which is exactly the replay pin that
    exists to protect: classification would fall back to whatever bundles
    existed at answer time.

    A presentation with no `scheduler_candidate_id` is owned by no session's
    slate, so any session opening its item may consume it. One with a scheduler
    candidate that this session's slate does not contain still belongs to the
    other session (`_OTHER_SESSION`).
    """

    if session_id is not None:
        active = repository.active_probe_presentation_for_session(session_id)
        if active is not None:
            return active
        other = repository.active_probe_presentation(episode.id)
        if other is None:
            return None
        if other.scheduler_candidate_id is not None:
            return _OTHER_SESSION
        return other
    return repository.active_probe_presentation(episode.id)


@method("get_probe_contract", ProbeContractInput)
def get_probe_contract(ctx: SidecarContext, params: ProbeContractInput) -> dict[str, Any]:
    """The probe measurement contract for opening one item.

    When the item's LO has an in-progress diagnostic episode and the item
    resolves an executable instrument, this durably commits and serves a
    presentation and returns the enforced interaction contract: forced
    `diagnostic_probe` attempt type, disabled assistance, delayed feedback,
    and the presentation id the submission must consume. Otherwise the item
    serves as ordinary practice (`active: false`).
    """

    vault, repository = ctx.require_vault()
    item = _require_active_item(vault, params.practice_item_id)
    # Committing a presentation is a serve, so an item the phone
    # cannot show never commits one from there.
    refuse_device_ineligible_item(ctx.request_origin, vault, item)
    phone_probes = phone_probes_on(ctx.request_origin)
    owned = phone_claim_owner(ctx, repository, params.session_id, phone_probes=phone_probes)
    refuse_generated_probe_door(ctx.request_origin, repository, item, serve=True, phone_probes=phone_probes,
                                owned=owned)
    if owned is not None:
        # The session cap's boundary: the phone answers probes, and the host's two workers can act for one
        # device at once (this read on its RPC worker, a submit on its job worker). The admission (the session
        # cap's count, the session's open presentation, the commit) is one BEGIN IMMEDIATE transaction, and a
        # submit consumes its presentation and records its observation in one too (``apply_attempt``), so the
        # count an admission reads always includes every observation it could race. The desktop is serial.
        # The same transaction checks the session is this phone's: the presentation it
        # commits is the session owner's to answer.
        with repository.atomic():
            owned()
            reply = _probe_contract(ctx, vault, repository, item, params)
        # The phone renders and answers this one under its contract (cold, no help): what the phone reads to know
        # it may (below the tag, or with phone_probes off, an active contract still waits for the desktop).
        return {**reply, "phoneAnswers": True} if reply.get("active") else reply
    return _probe_contract(ctx, vault, repository, item, params)


def _probe_contract(ctx: SidecarContext, vault: Any, repository: Any, item: Any,
                    params: ProbeContractInput) -> dict[str, Any]:
    episode = repository.open_probe_episode(item.learning_object_id)
    if episode is None or episode.status != "in_progress":
        return versioned({"active": False})
    from learnloop.placement.state import episode_ignored

    if episode_ignored(vault, repository, episode):
        # Under placement an unanswered opening episode is ignored for serving:
        # the item is ordinary new material.
        return versioned({"active": False})

    # The orchestration gate (shared with the Textual surface): the routine
    # per-session qualifying-observation cap and the fresh-vault onboarding
    # ceiling. An active, in-budget calibration session lifts both — it is an
    # explicit learner opt-in.
    from learnloop.diagnosis.calibration_sessions import calibration_cap_lifted

    cap_lifted = params.session_id is not None and calibration_cap_lifted(
        repository, params.session_id
    )
    # The router already decided this one, so the routine session caps don't refuse it.
    from learnloop.followup_serve.workflow import workflow_of_item

    followup_row = workflow_of_item(repository, item.id)
    block_reason = probe_serving_block_reason(
        vault, repository, session_id=params.session_id, cap_lifted=cap_lifted
    ) if followup_row is None else None
    if block_reason is not None:
        return versioned({"active": False, "reason": block_reason})

    # Measurement requires an approved diagnostic grading provider. Under
    # a manual/self-grading provider no qualifying observation may be served:
    # the episode parks and the LO degrades to belief-only ordinary practice.
    _provider, runtime, client = ready_grading_provider(vault, override=ctx.grading_provider_override)
    if not runtime.ready or client is None:
        active = _committed_presentation(repository, episode, params.session_id)
        if active is not None and active is not _OTHER_SESSION:
            repository.end_probe_presentation(active.id, end_reason="invalidated")
        repository.update_probe_episode_status(episode.id, status="pending_items")
        return versioned({"active": False, "reason": "grading_provider_unavailable"})

    hypothesis_set = episode_hypothesis_set(repository, episode)
    if hypothesis_set is None:
        return versioned({"active": False, "reason": "no_instrument"})
    # Routine scheduling precommits the assignment in the same transaction as
    # its slate candidate. Opening the selected item merely marks that durable
    # presentation served; opening another returned item does not reinterpret
    # it as a probe.
    active = _committed_presentation(repository, episode, params.session_id)
    if active is _OTHER_SESSION:
        return versioned({"active": False, "reason": "probe_assigned_to_other_session"})
    if active is not None:
        validation = validate_presentation_for_submission(
            repository,
            active.id,
            practice_item_id=item.id,
        )
        if validation.valid:
            try:
                serve_presentation(repository, active.id, vault=vault)
            except ProtectedInstrument:
                # Exam material the session serve refuses: ended unshown, and the router (when it owns the episode)
                # decides its next observation again.
                ctx.post_attempt_worker.request_probe_router()
                return versioned({"active": False, "reason": PROBE_ITEM_PROTECTED})
            except RoutineDisplayCovered:
                # Committed before the item's answer was shown on a routine
                # display: ended, and the item is ordinary practice.
                return versioned({"active": False, "reason": PROBE_ITEM_ANSWER_SHOWN})
            except LearnerRefusedPin:
                # The probe router's learner lane: refused after it was pinned, so retired unshown.
                return versioned({"active": False, "reason": LEARNER_REFUSED_PROBE})
            contract = episode_contract(vault, repository, item.learning_object_id) or {}
            why = {"followup_why": "This question comes from your last answer."} if followup_row is not None else {}
            return versioned(_with_intent_check(vault, repository, item.id, {"active": True, "presentation_id": active.id, **contract, **why}))
        if validation.reason == "item_mismatch":
            return versioned({"active": False, "reason": "different_probe_assignment"})
        return versioned({"active": False, "reason": validation.reason or "stale_presentation"})

    # The probe router's tag: a router-owned episode's next observation is the router's decision, served only as the
    # pin it commits (above). With none standing the router has not decided yet, or has stopped: no other instrument
    # is committed here, and the decision job is asked to run.
    from learnloop.diagnosis.probe_episodes import router_selected_episode

    if router_selected_episode(vault, repository, episode):
        ctx.post_attempt_worker.request_probe_router()
        return versioned({"active": False, "reason": ROUTER_DECISION_PENDING})

    # Routine planner, shadow mode: log where this episode ranks
    # among all open episodes under plain vs disagreement-boosted information
    # rate. Log-only until held-out predictive gains justify promotion.
    extra_components = None
    if vault.config.probe.shadow.enabled:
        from learnloop.diagnosis.calibration_sessions import routine_planner_shadow

        planner = routine_planner_shadow(vault, repository, episode.id)
        if planner is not None:
            extra_components = {"shadow_planner": planner}
    # mvp-0.21 (voi_stopping): a new observation is committed only while its
    # value of information pays for its minutes; the decision is logged on the
    # presentation it admits. A rejection had no presentation to be logged on, so it leaves a ``probe_value``
    # record after the decision, which never changes it.
    value_reason, value_decision = probe_value_block_reason(
        vault, repository, episode, item.id, session_id=params.session_id, cap_lifted=cap_lifted
    )
    if value_reason is not None:
        from learnloop.diagnosis.chain_records import record_probe_value

        record_probe_value(repository, practice_item_id=item.id, episode_id=getattr(episode, "id", None),
                           reason=value_reason, decision=value_decision)
        return versioned({"active": False, "reason": value_reason})
    if value_decision is not None:
        extra_components = {**(extra_components or {}), "voi_stopping": value_decision}
    presentation = commit_item_presentation(
        vault, repository, episode, item, hypothesis_set,
        extra_selection_components=extra_components,
    )
    if presentation is None:
        # Say why when it is the item's answer shown on a
        # routine display (the commit refused it), so the surface can too.
        if routine_display_covers_item(repository, item.id):
            return versioned({"active": False, "reason": PROBE_ITEM_ANSWER_SHOWN})
        return versioned({"active": False, "reason": "no_instrument"})
    contract = episode_contract(vault, repository, item.learning_object_id) or {}
    return versioned(_with_intent_check(vault, repository, item.id, {"active": True, "presentation_id": presentation.id, **contract}))


def _with_intent_check(vault: Any, repository: Any, practice_item_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """An active diagnostic presentation of a
    due "Check once" item is the check, served under the diagnostic's duty;
    the contract (the server's word that this is a probe) carries the check's
    measured view, which promises no help. Absent otherwise."""

    from learnloop.clock import SystemClock
    from learnloop.intent.checks import DUTY_DIAGNOSTIC, served_check

    check = served_check(vault, repository, practice_item_id, now=SystemClock().now(), duty=DUTY_DIAGNOSTIC)
    if check is not None:
        payload = {**payload, "intent_check": check}
    return payload


@method("stop_probe_diagnosing", PracticeItemInput)
def stop_probe_diagnosing(ctx: SidecarContext, params: PracticeItemInput) -> dict[str, Any]:
    """`Stop diagnosing and teach me`: settle the block's committed answers,
    end the measurement block, persist the typed transition decision, and open a
    post-intervention state segment. ``released_feedback`` has the block end's
    shape (claim-checked entries)."""

    vault, repository = ctx.require_vault()
    item = vault.practice_items.get(params.practice_item_id)
    if item is None:
        raise SidecarError("not_found", f"Unknown Practice Item {params.practice_item_id}.")
    # The episode the stop converts, so the lesson the desktop opens next can name it (teacher.from_check).
    episode = repository.open_probe_episode(item.learning_object_id)
    stopped = stop_diagnosing_and_teach(vault, repository, item.learning_object_id)
    payload = versioned({"stopped": stopped is not None,
                         "decision": stopped.decision if stopped is not None else None,
                         "released_feedback": stopped.released_feedback if stopped is not None else [],
                         "episode_id": episode.id if stopped is not None and episode is not None else None,
                         "learning_object_id": item.learning_object_id})
    # Marked as the block end's released answers are, so a held grade's provisional score is never shown.
    mark_released_held({"probeBlockEnd": payload}, repository)
    return payload


class NextProbeItemInput(ParamsModel):
    learning_object_id: str
    #: The episode a block end reported (a router-owned episode the router stopped is no longer the open one).
    episode_id: str | None = None


@method("get_next_probe_item", NextProbeItemInput)
def get_next_probe_item(ctx: SidecarContext, params: NextProbeItemInput) -> dict[str, Any]:
    """The item that would continue this LO's open diagnostic block, if any.

    Read-only peek (block continuity) — never commits a presentation. The Tauri
    UI uses this to jump straight to the next observation within an
    in-progress block instead of round-tripping through the general queue
    between every attempt.
    """

    vault, repository = ctx.require_vault()
    from learnloop.diagnosis.probe_controls import PENDING, STANDING, router_next
    from learnloop.placement.state import servable_open_episode

    # A router-owned episode's next question is the router's decision, never an independently ranked one:
    # the one resolver the terminal client reads too.
    routed = router_next(vault, repository, params.learning_object_id, episode_id=params.episode_id)
    if routed is not None:
        if routed.state == PENDING:
            ctx.post_attempt_worker.request_probe_router()
        return versioned({"active": routed.state == STANDING, "router_state": routed.state,
                          "practice_item_id": routed.practice_item_id, "presentation_id": routed.presentation_id,
                          "episode_status": routed.episode_status})
    if servable_open_episode(vault, repository, params.learning_object_id) is None:
        # No open episode, or an unanswered opening episode placement ignores:
        # nothing continues a diagnostic block.
        return versioned({"active": False})
    candidate = next_probe_item(vault, repository, params.learning_object_id)
    if candidate is None:
        return versioned({"active": False})
    return versioned({"active": True, "practice_item_id": candidate.item.id})


class ProbeBlockAnswerInput(ParamsModel):
    #: The answer whose grade its check is still holding.
    attempt_id: str


#: The refusals of ``end_probe_block_for_answer``, in the learner's words: each leaves the answer saved and the block as
#: it was, so asking again is always safe.
PROBE_BLOCK_REFUSALS: dict[str, tuple[str, str]] = {
    BLOCK_CONTINUES: ("probe_block_continues",
                      "This check has another question. Its grades are shown together when it ends."),
    BLOCK_UNCERTAIN: ("probe_block_uncertain",
                      "LearnLoop couldn’t tell whether this check has another question. Try again."),
    BLOCK_NOT_OPEN: ("probe_block_not_open", "This answer isn’t part of a check that is still open."),
}


@method("end_probe_block_for_answer", ProbeBlockAnswerInput)
def end_probe_block_for_answer(ctx: SidecarContext, params: ProbeBlockAnswerInput) -> dict[str, Any]:
    """End the check an answer belongs to when the server finds no next question, and return its block end.

    The desktop asks after an answer whose grade the check holds when no next question came: without this, nothing
    would ever end that block and the grade would never be shown. The server decides from its own records (a standing
    or undecided question, a dialogue, or any instrument left, refuses) and runs the block end an answer closing its
    block runs. Asked again after the block ended (a lost response), it returns that block's review, settling nothing."""

    vault, repository = ctx.require_vault()
    if repository.fetch_practice_attempt(params.attempt_id) is None:
        raise SidecarError("not_found", f"Unknown attempt {params.attempt_id}.")
    ended = end_block_after_answer(vault, repository, params.attempt_id)
    if ended.block_end is None:
        code, message = PROBE_BLOCK_REFUSALS[ended.refusal or BLOCK_UNCERTAIN]
        raise SidecarError(code, message, retryable=ended.refusal != BLOCK_NOT_OPEN)
    payload = versioned({**ended.block_end, "recovered": ended.recovered})
    # Marked as every block end's released answers are, so a held grade's provisional score is never shown.
    mark_released_held({"probeBlockEnd": payload}, repository)
    return payload


class OverconfidenceProbeInput(ParamsModel):
    learning_object_id: str
    facet_id: str | None = None


@method("start_overconfidence_probe", OverconfidenceProbeInput)
def start_overconfidence_probe(ctx: SidecarContext, params: OverconfidenceProbeInput) -> dict[str, Any]:
    """Launch a diagnostic episode from the overconfidence list.

    Opens (or reuses) the LO's diagnostic episode tagged
    ``origin='overconfidence_list'`` so analytics can separate adversarial
    selection from drift. Idempotent per LO. The follow-up probe item surfaces
    in the ordinary Today queue, so the caller refreshes the queue afterward.
    """

    vault, repository = ctx.require_vault()
    if params.learning_object_id not in vault.learning_objects:
        raise SidecarError("not_found", f"Unknown Learning Object {params.learning_object_id}.")
    refuse_inactive_learning_object(vault, params.learning_object_id)
    episode = enter_episode(
        vault,
        repository,
        params.learning_object_id,
        trigger="goal_diagnostic",
        origin="overconfidence_list",
    )
    return versioned(
        {
            "episode_id": episode.id,
            "learning_object_id": params.learning_object_id,
            "status": episode.status,
        }
    )


@method("save_practice_draft", PracticeDraftCheckpoint)
def save_practice_draft(ctx: SidecarContext, params: PracticeDraftCheckpoint) -> dict[str, Any]:
    vault, repository = ctx.require_vault()
    _require_active_item(vault, params.practice_item_id)
    # A draft from a device that no longer owns the session is
    # refused before it binds anything (``session_moved``); the patch checks
    # again inside its own transaction.
    require_owned_session(ctx, repository, params.session_id)
    _bind_offer(repository, params, params.submission_id, entry_surface=_origin_bind_surface(ctx))
    patch_checkpoint(
        repository,
        SessionCheckpointInput(
            session_id=params.session_id,
            current_practice_item_id=params.practice_item_id,
            current_answer=params.answer_md,
            hints_used=params.hints_used,
            submission_id=params.submission_id,
            declared_stuck=params.declared_stuck,
        ),
        device_id=ctx.origin_device_id,
        plan_presentation_id=params.plan_presentation_id,
        first_hint_progress=_draft_marker(vault, params),
        hint_seen=params.hint_seen if "hint_seen" in params.model_fields_set else KEEP_HINT_SEEN,
        page_seen=params.page_seen if "page_seen" in params.model_fields_set else KEEP_HINT_SEEN,
        earlier_opened=params.earlier_opened if params.earlier_opened is True else KEEP_EARLIER_OPENED,
    )
    return {"ok": True}


def _draft_marker(vault, params: PracticeDraftCheckpoint) -> Any:
    """The draft's first-hint progress marker, kept with its retry
    key; untouched by a client that does not send it, and never kept with
    ``adaptive_difficulty.forecast_receipts`` off."""

    from learnloop.adaptive_difficulty.switches import receipts_enabled
    from learnloop_sidecar.handlers.sessions import KEEP_MARKER

    if not receipts_enabled(vault.config):
        return None
    if "first_hint_progress" not in params.model_fields_set:
        return KEEP_MARKER
    return params.first_hint_progress


@method("practice.record_hint_reveal", HintRevealInput)
def record_hint_reveal(ctx: SidecarContext, params: HintRevealInput) -> dict[str, Any]:
    """Record one
    authored hint the practice screen revealed, as a ``help_assists`` row.

    Fire and forget: the screen has already shown the hint and never waits on
    this. Telemetry only: submit still takes ``hints_used`` from the client,
    and nothing that grades, schedules or projects reads the row. A no-op
    (``recorded: false``) with ``hints.telemetry_enabled`` off, and during a
    diagnostic block on the item, where the screen refuses the reveal itself.
    A failed write is logged and answered ``recorded: false``, never raised.
    """

    vault, repository = ctx.require_vault()
    if not telemetry_enabled(vault.config):
        return versioned({"recorded": False, "reason": "telemetry_disabled", "assist_id": None})
    item = vault.practice_items.get(params.practice_item_id)
    if item is None:
        raise SidecarError("not_found", f"Unknown Practice Item {params.practice_item_id}.")
    if params.authored_index >= len(item.hints):
        raise SidecarError(
            "validation_error",
            f"Practice Item {item.id} has {len(item.hints)} authored hints; no hint {params.authored_index}.",
            details={"field": "authoredIndex"},
        )
    # A reveal row is counted into the
    # session's submission, so the device the session moved away from gets
    # ``session_moved`` (a refusal, not a failed write).
    require_owned_session(ctx, repository, params.session_id)
    if _in_diagnostic_block(repository, item):
        return versioned({"recorded": False, "reason": "diagnostic_block", "assist_id": None})
    try:
        record = record_authored_reveal(
            repository,
            item=item,
            session_id=params.session_id,
            submission_id=params.submission_id.strip(),
            authored_index=params.authored_index,
            work_md=params.answer_md,
            revealed_at=params.revealed_at,
            # The phone's reveal names its device (migration 250).
            **({"surface": PHONE_PRACTICE} if ctx.request_origin is not None else {}),
        )
    except Exception as exc:  # noqa: BLE001 -- telemetry never fails the reveal
        log_event("hint_reveal_telemetry_failed", practice_item_id=item.id, error=type(exc).__name__)
        return versioned({"recorded": False, "reason": "write_failed", "assist_id": None})
    return versioned(record.as_dict())


def _in_diagnostic_block(repository, item) -> bool:
    """The item is being served as a diagnostic probe (an in-progress episode
    with a served presentation of this item): the screen refuses hints then,
    so no reveal is recorded either."""

    episode = repository.open_probe_episode(item.learning_object_id)
    if episode is None or episode.status != "in_progress":
        return False
    presentation = repository.active_probe_presentation(episode.id, practice_item_id=item.id)
    return presentation is not None and presentation.status == "served"


def _earlier_opened_hint(repository, session_id: str | None, practice_item_id: str) -> int:
    """One hint-equivalent when the
    attempt opened an earlier attempt's help before Submit, counted by the
    server whichever surface submits; 0 otherwise. Either the session's
    draft on the item holds the opening under its current key
    (``sessions.draft_earlier_opened``, carried into steps or not: a problem
    set aside never takes it with it), or the draft moved into steps and an
    open workbench problem of the item carries it as its own component
    (``workbench_sessions.earlier_opened_at``,
    durable whatever later drafts or sessions do; never inside the authored
    reveals' ``carried_hints``). One opening per attempt, so the two are
    ORed, never added."""

    from learnloop.reader.workbench import held_earlier

    try:
        if held_earlier(repository, practice_item_id):
            return 1
    except Exception:  # noqa: BLE001 - a vault without the column holds no carried opening
        pass
    if not session_id:
        return 0
    from learnloop_sidecar.handlers.sessions import draft_earlier_opened

    try:
        checkpoint = repository.fetch_session_checkpoint(session_id)
    except Exception:  # noqa: BLE001 - a session with no checkpoint opened nothing
        return 0
    return 1 if draft_earlier_opened(checkpoint, practice_item_id=practice_item_id) else 0


def _server_hint_fold(
    repository, practice_item_id: str, session_id: str, submission_id: str | None, *,
    base_hints: int, base_primed: bool = False, max_useful_hints: int = 0, clamp_without_fold: bool = True,
    stuck_types: tuple[str, ...] | None = None, stuck_probe: bool = False, window_fold: bool = False,
    held: dict[str, Any] | None = None,
) -> ServerHintFold:
    """The hints the hint service
    showed in this submission (its ``help_assists`` rows, shown, counted by
    the server, still unattached): how many at levels 1-3, and whether any
    was worked help (levels 4-5, ``primed``), with the rule this submit adds
    them to its own counts by. A read; a vault without such rows folds
    nothing, so every submit is exactly what it is without the hint service. The draft carries the
    fold, and the attempt's write transaction takes it again before the
    attempt commits (a second sidecar may deliver a hint
    of this submission in between). A workbench submit (``window_fold``)
    folds by the keyless window whatever its own key: the answer box's shown hints of the item since its last
    attempt in this practice session, whatever their key."""

    from contextlib import closing

    from learnloop.db.connection import connect

    # The workbench's fold has no key (its attempt keeps its own).
    fold_key = None if window_fold else submission_id
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        count, primed, since = read_fold(
            connection, practice_item_id=practice_item_id, session_id=session_id, submission_id=fold_key,
        )
    return ServerHintFold(
        practice_item_id=practice_item_id, session_id=session_id, submission_id=fold_key, since=since,
        folded_hints=count, folded_primed=primed, base_hints=int(base_hints), base_primed=bool(base_primed),
        max_useful_hints=int(max_useful_hints or 0), clamp_without_fold=clamp_without_fold,
        stuck_types=stuck_types, stuck_probe=stuck_probe, window_fold=window_fold,
        **(held or {}),
    )


def _stamp_hint_submission(
    vault, repository, submission_id: str | None, practice_item_id: str, latency_seconds: float | None = None
) -> str | None:
    """When this submission reached
    the sidecar, before any grading, and the latency it sent, on its revealed
    hints' rows. Telemetry only; a failure is logged, never raised."""

    if submission_id is None or not telemetry_enabled(vault.config):
        return None
    try:
        return stamp_submission(
            repository, submission_id=submission_id, practice_item_id=practice_item_id,
            latency_seconds=latency_seconds,
        )
    except Exception as exc:  # noqa: BLE001 -- telemetry never fails a submit
        log_event("hint_reveal_stamp_failed", practice_item_id=practice_item_id, error=type(exc).__name__)
        return None


def _stamp_window_hints(repository, fold: ServerHintFold, submitted_at: str | None) -> None:
    """A workbench
    submission's submit time on the window's rows it folds (requested under
    the answer box's key, so the keyed stamp above never reaches them). Only
    when that stamp was made (telemetry on, a key); the first stamp stays and
    no latency is written. Telemetry only: a failure is logged, never raised."""

    if submitted_at is None or not fold.window_fold:
        return
    try:
        stamp_window_submission(
            repository, practice_item_id=fold.practice_item_id, session_id=fold.session_id, since=fold.since,
            submitted_at=submitted_at,
        )
    except Exception as exc:  # noqa: BLE001 -- telemetry never fails a submit
        log_event("hint_window_stamp_failed", practice_item_id=fold.practice_item_id, error=type(exc).__name__)


def _attach_hint_reveals(
    vault, repository, submission_id: str | None, practice_item_id: str, attempt_id: str,
    *, submitted_at: str | None = None, latency_seconds: float | None = None,
) -> None:
    """The attempt the submission's revealed hints were
    part of, matched on the submission key alone, so it is
    idempotent and every path that answers for a committed submission (the
    submit, a retry from its receipt, a resumed completion, a recovery)
    repairs an attach that failed, and no later submission takes the rows.
    Telemetry only, after the attempt committed: never changes the attempt
    or the response, and a failure is logged, never raised."""

    if submission_id is None or not telemetry_enabled(vault.config):
        return
    try:
        attach_reveals_to_attempt(
            repository,
            submission_id=submission_id,
            practice_item_id=practice_item_id,
            attempt_id=attempt_id,
            submitted_at=submitted_at,
            latency_seconds=latency_seconds,
        )
    except Exception as exc:  # noqa: BLE001 -- telemetry never fails a submit
        log_event("hint_reveal_attach_failed", practice_item_id=practice_item_id, error=type(exc).__name__)


@method("record_self_grade_disclosure", SelfGradeDisclosureInput)
def record_self_grade_disclosure(ctx: SidecarContext, params: SelfGradeDisclosureInput) -> dict[str, Any]:
    """Freeze the learner's whole trace before the plain self-grade shows a
    full answer.

    The desktop shows the expected answer beside the learner's only after
    this returns. The frozen trace is kept with the draft in the session
    checkpoint, so a resume (another screen, a restart) reopens it locked, and
    the submit compares against it: a trace changed after the answer was shown
    is recorded as primed. When the draft is done with, its exposure is
    settled in the reveal ledger (``sessions.settle_self_grade_disclosure``).
    """

    vault, repository = ctx.require_vault()
    item = _require_active_item(vault, params.practice_item_id)
    submission_id = _submission_id(params.submission_id, None)
    if submission_id is None:
        raise SidecarError("validation_error", "submissionId must not be blank.", details={"field": "submissionId"})
    if params.display_id is not None:
        # A display of the key is a
        # session-scoped write too (its reveal row counts against later
        # productions). The ownership check, the pending-draft check and the
        # row commit in one transaction, so no adopt lands between them.
        with repository.atomic():
            require_owned_session(ctx, repository, params.session_id)
            return _record_disclosure_display(repository, item, params, submission_id)
    explanation_md = (params.explanation_md or "").strip() or None
    patch_checkpoint(
        repository,
        SessionCheckpointInput(
            session_id=params.session_id,
            current_practice_item_id=params.practice_item_id,
            current_answer=params.answer_md,
            submission_id=submission_id,
        ),
        device_id=ctx.origin_device_id,
        self_grade_disclosure={
            "practiceItemId": params.practice_item_id,
            "learningObjectId": item.learning_object_id,
            "submissionId": submission_id,
            "answerMd": params.answer_md,
            "explanationMd": explanation_md,
        },
    )
    # The frozen trace's record, once the freeze is saved and before the key is shown (best effort; no decision reads
    # it). A freeze whose save failed raised above and captures nothing.
    evidence_capture.at_self_grade_freeze(vault, repository, item=item, session_id=params.session_id,
                                          submission_id=submission_id, answer_md=params.answer_md,
                                          explanation_md=explanation_md)
    log_event(
        "self_grade_disclosure_frozen",
        session_id=params.session_id,
        practice_item_id=params.practice_item_id,
        has_explanation=explanation_md is not None,
    )
    return versioned({"frozen": True})


def _record_disclosure_display(repository, item, params: SelfGradeDisclosureInput, submission_id: str) -> dict[str, Any]:
    """One display of the key on a pending plain self-grade: a routine
    display row written while the draft is pending, so
    every other production is judged against it at once; the frozen trace's
    own commit is exempt (``reveal_ledger.own_disclosure_bases``).

    Only for the draft frozen in the checkpoint now (same item, same retry
    key): a display for a draft already committed or abandoned is refused
    (``disclosure_not_pending``) and the screen keeps the key hidden. Nothing
    written is ``display_not_recorded`` (retryable)."""

    from learnloop.attempts.reveal_ledger import (
        DisplayNotRecorded,
        frozen_trace_hash,
        record_self_grade_disclosure_display,
    )

    disclosure = draft_self_grade_disclosure(repository.fetch_session_checkpoint(params.session_id))
    if (
        disclosure is None
        or disclosure["practice_item_id"] != params.practice_item_id
        or disclosure["submission_id"] != submission_id
    ):
        raise SidecarError("disclosure_not_pending", "This self-grade is no longer open.")
    try:
        receipt = record_self_grade_disclosure_display(
            repository,
            practice_item_id=params.practice_item_id,
            submission_id=submission_id,
            # The trace the checkpoint froze: the row carries its hash, the
            # durable proof a later commit is that trace.
            frozen_hash=frozen_trace_hash(disclosure["answer_md"], disclosure["explanation_md"]),
            display_id=str(params.display_id),
            learning_object_id=item.learning_object_id,
        )
    except DisplayNotRecorded as exc:
        raise SidecarError(
            "display_not_recorded", "The full answer couldn't be recorded. Try again.", retryable=True
        ) from exc
    return versioned(
        {
            "frozen": True,
            "recorded": True,
            "already_recorded": receipt.already_recorded,
            "recorded_at": receipt.recorded_at,
        }
    )


def _changed_after_disclosure(repository, session_id: str, practice_item_id: str, submission_id: str | None,
                              learner_answer_md: str) -> bool:
    """Did the learner submit a trace other than the one frozen before the
    plain self-grade showed a full answer?

    Such an answer was (or may have been) written with the answer in view, so
    it is recorded as primed. A read failure admits (never blocks a submit)."""

    if not submission_id:
        return False
    try:
        checkpoint = repository.fetch_session_checkpoint(session_id)
    except Exception:  # noqa: BLE001 - a receipt never fails a submit
        return False
    disclosure = draft_self_grade_disclosure(checkpoint)
    if (
        disclosure is None
        or disclosure["practice_item_id"] != practice_item_id
        or disclosure["submission_id"] != submission_id
    ):
        return False
    frozen = compose_learner_trace(disclosure["answer_md"], disclosure["explanation_md"])
    return frozen != learner_answer_md


def _plan_presentation(repository, params: Any) -> str | None:
    """The plan presentation an answer binds to: the one its saved draft named
    under the same retry key (a draft resumed after a
    restart), else the one it sends. The checkpoint wins a conflict: a
    restored client can send an older presentation of the same item than the
    one its draft was last saved under, and that older one is never consumed.
    Binding is validated at the attempt insert, which drops a wrong or used id
    without failing the submit; the attempt stores the id it bound, so replay
    reads the live decision."""

    saved = None
    if getattr(params, "submission_id", None):
        try:
            checkpoint = repository.fetch_session_checkpoint(params.session_id)
        except Exception:  # noqa: BLE001 - a receipt never fails a submit
            checkpoint = None
        saved = draft_plan_presentation(
            checkpoint, practice_item_id=params.practice_item_id, submission_id=params.submission_id,
        )
    return saved or params.plan_presentation_id or None


def _held_assistance(repository, item, hints_used: int, attempt_type: str, *,
                     held: tuple[Any, ...] | None = None, authored_hints: int | None = None,
                     book_counted: bool | None = None) -> tuple[int, str]:
    """Fold in the assistance the item's open workbench problems hold: the
    book one counted and the answer-box hints
    it carried. The server holds them, so the record never depends on a
    client having restored them before Submit, and it is never clamped to the
    hints the item shows today. The carried part (book, carried hints) and
    the client's count overlap (a client that restored them already sends
    them): the larger of the two. The problem's own shown checks and level
    1-3 hints add to it (:func:`learnloop.attempts.hint_fold.combine_held`). An independent
    attempt type becomes the assisted one the answer box picks.

    On an item that allows only ``independent_attempt`` that type stays, with
    ``hints_used`` > 0: exactly what the answer box records for an authored hint
    revealed there (the answer box's ``chooseAttemptType`` and
    ``stuck_attempt_type`` fall back to the item's default type). The one
    activity policy (``resolve_attempt_activity_policy``) reads ``hints_used``
    > 0 as assisted and never certifying whatever the type, so the attempt is
    never unassisted evidence. ``held``: the parts
    :func:`_held_read` already took."""

    from learnloop.attempts.hint_fold import combine_held

    if held is None:
        held = _held_read(repository, item)[0]
    largest = max((book + carried + len(ids) for book, carried, ids in held), default=0)
    if largest <= 0:
        return hints_used, attempt_type
    if attempt_type == "independent_attempt":
        attempt_type = stuck_attempt_type(item.attempt_types_allowed, hints_used=largest)
    return combine_held(int(hints_used), held, authored_hints=authored_hints,
                        client_book=bool(book_counted)), attempt_type


def _held_read(repository, item) -> tuple[tuple[tuple[int, int], ...], bool]:
    """The help the item's open problems hold,
    ``(parts, primed)``: per problem ``(book, carried, assist_ids)``, and whether any showed worked help (a level 4-5
    hint, which primes every submit of the item). ``((), False)`` with no workbench help, so
    every submit is exactly what it is without the workbench."""

    from contextlib import closing

    from learnloop.db.connection import connect
    try:
        with closing(connect(repository.sqlite_path, read_only=True)) as connection:
            parts, primed, worked = _held_parts_with_window(connection, item.id)
    except Exception as exc:  # noqa: BLE001 -- a vault without the tables holds nothing
        log_event("workbench_held_read_failed", practice_item_id=item.id, error=type(exc).__name__)
        return (), False, ()
    return tuple(parts), bool(primed), tuple(worked)


def _held_parts_with_window(connection, practice_item_id: str):
    """The open problems' parts (book, carried) and, as one more part,
    the item's WINDOW of workbench server assists (the keyless window rule,
    whatever their problem's status, ``help_assists.workbench_window_ids``),
    which the attempt counts once and attaches in its own transaction."""

    from learnloop.db.stores.help_assists import workbench_window
    from learnloop.reader.workbench import held_parts_on

    parts, _problem_primed = held_parts_on(connection, practice_item_id)
    window, worked = workbench_window(connection, practice_item_id=practice_item_id)
    rw2a = tuple((int(book), int(carried), ()) for book, carried, _ids in parts)
    # Primed is derived from the WINDOW (any level 4-5
    # row in it, whatever its problem's status), never from the problem's
    # state; those rows are attached but never counted.
    return rw2a + (((0, 0, tuple(window)),) if window else ()), bool(worked), tuple(worked)


def _held_reader(practice_item_id: str):
    """The same read on the attempt's own write
    connection, for its transactional refold (the attempt path never reads
    the workbench; the sidecar hands it this callable). A check or hint shown
    while the submit was grading is then counted; none is shown after the
    attempt commits under its key (``help_assists.mark_shown``)."""

    def read(connection) -> tuple[tuple[Any, ...], bool]:
        try:
            return _held_parts_with_window(connection, practice_item_id)
        except sqlite3.OperationalError:
            # A vault without the workbench tables holds nothing.
            return (), False, ()

    return read


def _held_fields(item, held: tuple[tuple[Any, ...], bool], *, client_hints: int, extra_hints: int,
                 attempt_types: bool, authored_hints: int | None = None,
                 client_book: bool | None = None) -> dict[str, Any]:
    from learnloop.attempts.hint_fold import held_components

    parts = tuple(held[0])
    union, book, carried = held_components(parts)
    return {"held_reader": _held_reader(item.id), "held_client_hints": int(client_hints),
            "held_union": union, "held_book": book, "held_carried": carried, "held_known": True,
            "held_client_book": bool(client_book),
            "held_extra_hints": int(extra_hints),
            "held_hints": max((book + carried + len(ids) for book, carried, ids in parts), default=0),
            "held_parts": parts, "held_primed": bool(held[1]), "held_authored_hints": authored_hints,
            "held_worked": tuple(held[2]) if len(held) > 2 else (),
            "held_types": tuple(item.attempt_types_allowed or ()) if attempt_types else None}


def _origin_bind_surface(ctx: SidecarContext) -> str | None:
    """A draft's binding surface: the phone's, or the store's default on the desktop."""

    return None if ctx.request_origin is None else practice_surface(ctx.request_origin)


def _bind_offer(repository, params, submission_id, *, entry_surface: str | None = None):
    # A workbench submit names its own surface, and
    # a phone request its origin's; every other caller binds
    # with the store's default surface.
    surface = {} if entry_surface is None else {"entry_surface": entry_surface}
    candidate_id = params.scheduler_candidate_id
    if candidate_id is not None and repository.scheduler_offer_answered(
        scheduler_candidate_id=candidate_id, session_id=params.session_id, practice_item_id=params.practice_item_id,
    ):
        # As for the workbench's kept offer: an offer of this item in this session that another attempt
        # already answered (a screen held it after the item was answered in
        # steps, say) is dropped, never the learner's answer. The attempt is
        # then unattributed (direct selection, never inferred), so no
        # propensity is claimed for a serve it did not answer. An offer that
        # is not this item's in this session is still refused.
        log_event("scheduler_offer_stale", practice_item_id=params.practice_item_id,
                  scheduler_candidate_id=candidate_id)
        candidate_id = None
    try:
        return repository.bind_submission_offer(
            submission_id=submission_id, session_id=params.session_id,
            practice_item_id=params.practice_item_id,
            scheduler_candidate_id=candidate_id,
            **surface,
        )
    except ValueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc


@method("recover_practice_submission", PracticeSubmissionRecoveryInput)
@host_mutation
def recover_practice_submission(
    ctx: SidecarContext,
    params: PracticeSubmissionRecoveryInput,
) -> dict[str, Any]:
    """Recover a completed submit before trying to serve the item again.

    A diagnostic surface may become inactive as part of its attempt commit, so
    restart recovery cannot require ``get_practice_item`` to succeed first. A
    successful receipt is the exact response the original call produced;
    absence is typed pending state. An attempt without a receipt resumes its
    saved completion; one without completion work fails closed with
    ``submission_committed``.
    """

    vault, repository = ctx.require_vault()
    submission_id = _submission_id(params.submission_id, None)
    if submission_id is None:
        raise SidecarError(
            "validation_error",
            "submissionId must not be blank.",
            details={"field": "submissionId"},
        )
    # Exact receipts are durable completion facts. Read them before checking
    # mutable session/item state: the session may have ended or a single-use
    # item may have disappeared after the original response was produced.
    submission_id, _successor = answering_key(repository, submission_id, params.session_id, params.practice_item_id)
    cached = _cached_submission(ctx, vault, repository, submission_id, params.practice_item_id)
    if cached is not None:
        return versioned({"status": "recovered", "result": cached})
    _require_open_session(repository, params.session_id)
    if params.practice_item_id not in vault.practice_items:
        raise SidecarError("not_found", f"Unknown Practice Item {params.practice_item_id}.")
    return versioned({"status": "pending", "result": None})


@method("acknowledge_practice_submission", PracticeSubmissionAcknowledgementInput)
def acknowledge_practice_submission(
    ctx: SidecarContext,
    params: PracticeSubmissionAcknowledgementInput,
) -> dict[str, Any]:
    """Clear only the checkpoint whose authoritative result was received.

    The compare and delete are one repository transaction. A delayed client
    completion can therefore never erase a newer item's draft in the same
    session, even when navigation and the new save race this acknowledgement.
    """

    _vault, repository = ctx.require_vault()
    submission_id = _submission_id(params.submission_id, None)
    if submission_id is None:
        raise SidecarError(
            "validation_error",
            "submissionId must not be blank.",
            details={"field": "submissionId"},
        )
    # The ownership check and the compare-and-delete are one
    # transaction (a device the session moved away from gets session_moved).
    with repository.atomic():
        require_owned_session(ctx, repository, params.session_id)
        checkpoint = repository.fetch_session_checkpoint(params.session_id)
        disclosure = draft_self_grade_disclosure(checkpoint)
        if (
            disclosure is not None
            and disclosure["practice_item_id"] == params.practice_item_id
            and disclosure["submission_id"] == submission_id
        ):
            # The self-graded draft committed: its full answer counts against the
            # next attempt.
            settle_self_grade_disclosure(repository, checkpoint)
        status = repository.acknowledge_practice_checkpoint(
            params.session_id,
            practice_item_id=params.practice_item_id,
            submission_id=submission_id,
        )
    return versioned({"status": status, "acknowledged": status != "checkpoint_mismatch"})


@method("submit_attempt", SubmitAttemptInput)
@host_mutation
def submit_attempt(ctx: SidecarContext, params: SubmitAttemptInput) -> dict[str, Any]:
    _refuse_phone_probe_answer(ctx, params.probe_presentation_id)
    return submit_attempt_on(ctx, params, entry_surface=practice_surface(ctx.request_origin))


#: A held item's answer when its grader cannot answer now: kept in its draft, sent again later (never self-graded).
GRADING_UNAVAILABLE_HELD = "grading_unavailable_held"


def _refuse_held_self_grade(repository: Any, item_id: str, self_grade: Any) -> str | None:
    """The kind of hold an assessment has on the item (``exam_material.held_items``), or None; a self-grade of a held
    item is refused: it shows the key before the answer is recorded, and a held item is graded only."""

    from learnloop.content.sources.exam_material import held_item

    hold = held_item(repository, item_id)
    if hold is not None and self_grade is not None:
        raise SidecarError(ASSESSMENT_HELD, "This answer is graded for you, so there is nothing to grade yourself.")
    return hold


def _grading_provider(ctx: SidecarContext, vault: Any, hold: str | None, self_grade: Any) -> tuple[Any, Any, Any]:
    """The grading provider. A held item's answer while its grader cannot answer is refused instead of falling back to
    a self-grade: as an exam answer waits for its grader, it stays in its draft, nothing is recorded, and the learner
    sends it again."""

    provider_name, runtime, client = ready_grading_provider(vault, override=ctx.grading_provider_override)
    if hold is not None and self_grade is None and not (runtime.ready and client is not None):
        raise _grading_unavailable(hold)
    return provider_name, runtime, client


#: A submit whose grade came back unusable: nothing was recorded, and the answer stays on the screen to send again.
GRADE_NOT_USABLE = "grade_not_usable"
GRADE_NOT_USABLE_MESSAGE = "The grade for this answer couldn't be read, so nothing was recorded. Your answer is kept: try again."


def _grading_unavailable(hold: str | None) -> SidecarError:
    """The refusal when grading cannot answer: a self-grade for an ordinary item, the answer kept for a held one."""

    if hold is not None:
        return SidecarError(GRADING_UNAVAILABLE_HELD, HELD_GRADING_UNAVAILABLE, retryable=True)
    return SidecarError("grading_fallback_required", "AI grading is unavailable. Grade your answer to continue.",
                        retryable=True)


def _refuse_phone_probe_answer(ctx: SidecarContext, probe_presentation_id: str | None) -> None:
    """A phone answers a probe's presentation only with ``phone_probes`` on and the vault at the
    successor's tag. Otherwise it never names one: refused as the host refuses it.
    The desktop is never refused here."""

    if probe_presentation_id is None or ctx.request_origin is None:
        return
    vault, _repository = ctx.require_vault()
    if not phone_probes_on(ctx.request_origin):
        raise SidecarError("validation_error", "probe_presentation_id is not available from the phone",
                           details={"field": "probe_presentation_id"})


def submit_attempt_on(
    ctx: SidecarContext, params: SubmitAttemptInput, *, entry_surface: str = DESKTOP_PRACTICE,
    hint_window_fold: bool = False,
) -> dict[str, Any]:
    """``submit_attempt``, recorded on ``entry_surface``. The one submit
    implementation: the Reader workbench composes its answer and calls
    this with its own surface, so a workbench submit is validated, graded,
    diagnosed and admitted (the one eligibility decision) exactly as every
    other; the RPC passes the practice screen's surface, unchanged."""

    vault, repository = ctx.require_vault()
    bind_surface = None if entry_surface == DESKTOP_PRACTICE else entry_surface
    submission_id, successor = answering_key(repository, submission_key(params), params.session_id,
                                             params.practice_item_id)
    if successor:
        params = params.model_copy(update={"submission_id": submission_id})
    cached = _cached_submission(ctx, vault, repository, submission_id, params.practice_item_id)
    if cached is not None:
        return cached
    # A stale draft's carried help is not this attempt's.
    params, stale = _without_stale_help(repository, params, successor=successor)
    hint_window_fold = hint_window_fold or stale
    declared_stuck = params.declared_stuck
    # Ownership is checked at acceptance; a submit accepted
    # before a handoff completes normally.
    require_owned_session(ctx, repository, params.session_id)
    item = _require_active_item(vault, params.practice_item_id)
    assessment_hold = _refuse_held_self_grade(repository, item.id, params.self_grade)
    before = _latent_snapshot(vault, repository, params.practice_item_id)
    held = _held_read(repository, item)
    client_hints, attempt_type = _held_assistance(repository, item, params.hints_used, params.attempt_type,
                                                  held=held[0], authored_hints=params.authored_hints,
                                                  book_counted=params.book_counted)
    # Substantive tutor questions asked mid-attempt count as hints: fold them
    # into hints_used so the existing hint dampening / FSRS rating caps apply.
    question_hints = hint_equivalents_for_submission(
        repository, params.practice_item_id, params.session_id
    ) + _earlier_opened_hint(repository, params.session_id, params.practice_item_id)
    # Compose the one trace the grader reads, here and nowhere else. The
    # volunteered line arrives as its own field and is joined to the answer by
    # the module that owns the format, so the delimiter never appears in a
    # client, a handler, or a detection site.
    explanation_md = (params.explanation_md or "").strip() or None
    learner_answer_md = compose_learner_trace(params.answer_md, explanation_md)
    # The plain self-grade showed a full answer after
    # freezing this draft's trace, and the trace changed since.
    disclosure_primed = not params.primed and _changed_after_disclosure(
        repository, params.session_id, params.practice_item_id, submission_id, learner_answer_md
    )
    # The service's shown hints of this
    # submission, counted by the server beside the tutor questions (levels
    # 1-3 add one each; levels 4-5 set primed). The client keeps counting
    # only the authored hints it revealed itself, so nothing counts twice.
    # The draft carries the fold; the attempt's transaction takes it again.
    hint_fold = _server_hint_fold(
        repository, params.practice_item_id, params.session_id, submission_id,
        base_hints=client_hints + question_hints,
        base_primed=bool(params.primed) or disclosure_primed,
        max_useful_hints=item.hint_policy.max_useful_hints, window_fold=hint_window_fold,
        held=_held_fields(item, held, client_hints=params.hints_used, extra_hints=question_hints,
                          attempt_types=True, authored_hints=params.authored_hints,
                          client_book=params.book_counted),
    )
    hints_used = hint_fold.hints_used()
    primed = hint_fold.primed()
    if disclosure_primed and not hint_fold.folded_primed:
        log_event("self_grade_trace_changed_after_disclosure", session_id=params.session_id,
                  practice_item_id=params.practice_item_id)
    scheduler_candidate_id = _bind_offer(repository, params, submission_id, entry_surface=bind_surface)
    draft = AttemptDraft(
        practice_item_id=params.practice_item_id,
        learner_answer_md=learner_answer_md,
        elicited_explanation_md=explanation_md,
        attempt_type=attempt_type,
        hints_used=hints_used,
        latency_seconds=params.latency_seconds,
        active_seconds=params.active_seconds,
        session_id=params.session_id,
        primed=primed,
        probe_presentation_id=params.probe_presentation_id,
        plan_presentation_id=_plan_presentation(repository, params),
        answer_confidence=params.answer_confidence,
        assessment_contract_version_id=params.assessment_contract_version_id,
        submission_id=submission_id,
        scheduler_candidate_id=scheduler_candidate_id,
        entry_surface=entry_surface,
        evidence_origin="human",
        declared_stuck=declared_stuck,
        server_hint_fold=hint_fold,
        difficulty_rating=params.difficulty_rating,
        first_hint_progress=params.first_hint_progress,
    )
    hint_submitted_at = _stamp_hint_submission(
        vault, repository, submission_id, params.practice_item_id, params.latency_seconds
    )
    _stamp_window_hints(repository, hint_fold, hint_submitted_at)
    # The admission time goes with the fold, so a row the
    # attempt's transactional refold takes is stamped then (first stamp kept).
    hint_fold = _dataclass_replace(hint_fold, submitted_at=hint_submitted_at)
    draft = _dataclass_replace(draft, server_hint_fold=hint_fold)
    if declared_stuck and not learner_answer_md.strip():
        # An empty stuck answer: nothing to grade, so no provider and no
        # self-grade; recorded at once as an ordinary attempt scored 0.
        return _record_empty_stuck(
            ctx, vault, repository, draft, params.session_id, before, hint_submitted_at=hint_submitted_at
        )
    self_grade = _self_grade(params.self_grade)
    provider_name, runtime, client = _grading_provider(ctx, vault, assessment_hold, self_grade)
    try:
        if self_grade is None:
            if not runtime.ready or client is None:
                raise _grading_unavailable(assessment_hold)
            if provider_name not in CODEX_PROVIDER_NAMES:
                result = complete_attempt_with_ai_required(
                    vault,
                    repository,
                    draft,
                    runtime=runtime,
                    ai_client=client,
                )
            else:
                result = complete_attempt_with_codex_required(
                    vault,
                    repository,
                    draft,
                    runtime=runtime,
                    codex_client=client,
                )
        else:
            if provider_name not in CODEX_PROVIDER_NAMES:
                result = complete_attempt_with_ai_fallback(
                    vault,
                    repository,
                    draft,
                    self_grade,
                    runtime=runtime,
                    ai_client=client,
                )
            else:
                result = complete_attempt_with_codex_fallback(
                    vault,
                    repository,
                    draft,
                    self_grade,
                    runtime=runtime,
                    codex_client=client,
                )
    except SidecarError:
        raise
    except (CodexUnavailable, TimeoutError):
        # The grader went away mid-call: as when it is unavailable before the call, a held answer never falls back to
        # a self-grade.
        raise _grading_unavailable(assessment_hold)
    except (AttemptValidationError, ValueError) as exc:
        if grade_output_refused(exc):
            # The grader's answer could not be used (its own words name identifiers and rules the learner never
            # sees): nothing was recorded, and the same answer can simply be sent again.
            raise SidecarError(GRADE_NOT_USABLE, GRADE_NOT_USABLE_MESSAGE, retryable=True) from exc
        raise SidecarError("validation_error", str(exc)) from exc
    except sqlite3.IntegrityError:
        # A concurrent request with the same submission id committed first;
        # the unique submission index rejected this one. Answer with the
        # winner's attempt.
        winner = _cached_submission(ctx, vault, repository, submission_id, params.practice_item_id)
        if winner is None:
            raise
        return winner
    run_post_attempt_pipeline(
        vault,
        repository,
        result=result,
        session_id=params.session_id,
        self_grade=self_grade,
        ai_client=client if runtime.ready else None,
        followup_surface=followup_surface(ctx),
    )
    # The diagnosis (if one was queued) runs on the worker.
    ctx.resume_post_attempt_jobs()
    # Keep the checkpoint (including its stable submission id) until the client
    # explicitly acknowledges this full result with clear_session_checkpoint.
    # If the response is lost, a restarted client can resend the durable key and
    # recover this exact route from the receipt instead of minting a new grade.
    _log_attempt_recorded(repository, params.session_id, learner_answer_md, result)
    _log_state_update(vault, repository, "submit_attempt", params.session_id, before, result)
    payload = _attempt_result(result, repository, vault)
    _store_submission_receipt(repository, submission_id, result.attempt_id, result.practice_item_id, payload)
    _attach_hint_reveals(
        vault, repository, submission_id, result.practice_item_id, result.attempt_id, submitted_at=hint_submitted_at,
        latency_seconds=params.latency_seconds,
    )
    # A hinted answer graded not fully
    # correct is placed on its item's approach map in the background, after
    # the response is built. Measurement only; the submit never waits on it,
    # fails because of it or changes because of it.
    _schedule_hint_outcome(ctx, vault, repository, result.attempt_id)
    return payload


def _schedule_hint_outcome(ctx: SidecarContext, vault, repository, attempt_id: str) -> None:
    try:
        from learnloop.hints.outcome import schedule_outcome_placement

        schedule_outcome_placement(vault, repository.sqlite_path, attempt_id,
                                   client=getattr(ctx, "hint_outcome_client", None),
                                   builds=getattr(ctx, "map_builds", None))
    except Exception as exc:  # noqa: BLE001 -- never reaches the submit
        log_event("hint_outcome_schedule_failed", attempt_id=attempt_id, error=type(exc).__name__)


@method("submit_dont_know", DontKnowInput)
@host_mutation
def submit_dont_know(ctx: SidecarContext, params: DontKnowInput) -> dict[str, Any]:
    _refuse_phone_probe_answer(ctx, params.probe_presentation_id)
    return submit_dont_know_on(ctx, params, entry_surface=practice_surface(ctx.request_origin))


def submit_dont_know_on(
    ctx: SidecarContext, params: DontKnowInput, *, entry_surface: str = DESKTOP_PRACTICE,
) -> dict[str, Any]:
    """"I don't know" from a client that still sends it: since mvp-0.13 it
    records what "I'm stuck" with an empty box records, an ordinary attempt
    scored 0 at the standard mass (never ``dont_know``). The RPC stays for
    those clients and the phone's allowlist."""
    vault, repository = ctx.require_vault()
    bind_surface = None if entry_surface == DESKTOP_PRACTICE else entry_surface
    submission_id, successor = answering_key(repository, submission_key(params), params.session_id,
                                             params.practice_item_id)
    if successor:
        params = params.model_copy(update={"submission_id": submission_id})
    cached = _cached_submission(ctx, vault, repository, submission_id, params.practice_item_id)
    if cached is not None:
        return cached
    # A stale draft's carried help is dropped, as in ``submit_attempt_on``.
    params, stale = _without_stale_help(repository, params, successor=successor)
    hint_window_fold = stale
    require_owned_session(ctx, repository, params.session_id)  # checked at acceptance
    item = _require_active_item(vault, params.practice_item_id)
    before = _latent_snapshot(vault, repository, params.practice_item_id)
    # The item's open workbench problems' assistance counts here too.
    held = _held_read(repository, item)
    hints_used, _type = _held_assistance(repository, item, params.hints_used, "independent_attempt", held=held[0],
                                         authored_hints=params.authored_hints, book_counted=params.book_counted)
    # A shown hint is never lost, here too. This path has no tutor-question
    # fold, deliberately; the clamp applies to the total the server's rows join.
    # An empty stuck answer's attempt type follows the count (the attempt's
    # transaction takes the fold again with the same rule).
    hint_fold = _server_hint_fold(
        repository, params.practice_item_id, params.session_id, submission_id,
        base_hints=hints_used,
        max_useful_hints=item.hint_policy.max_useful_hints, clamp_without_fold=False,
        stuck_types=tuple(item.attempt_types_allowed or ()),
        stuck_probe=params.probe_presentation_id is not None, window_fold=hint_window_fold,
        held=_held_fields(item, held, client_hints=params.hints_used, extra_hints=0, attempt_types=False,
                          authored_hints=params.authored_hints, client_book=params.book_counted),
    )
    hints_used = hint_fold.hints_used()
    server_primed = hint_fold.primed()
    hint_submitted_at = _stamp_hint_submission(
        vault, repository, submission_id, params.practice_item_id, params.latency_seconds
    )
    _stamp_window_hints(repository, hint_fold, hint_submitted_at)
    # The admission time goes with the fold (see above).
    hint_fold = _dataclass_replace(hint_fold, submitted_at=hint_submitted_at)
    draft = AttemptDraft(
        practice_item_id=params.practice_item_id,
        learner_answer_md="",
        attempt_type=hint_fold.attempt_type("independent_attempt"),
        hints_used=hints_used,
        latency_seconds=params.latency_seconds,
        active_seconds=params.active_seconds,
        session_id=params.session_id,
        primed=server_primed,
        probe_presentation_id=params.probe_presentation_id,
        plan_presentation_id=_plan_presentation(repository, params),
        answer_confidence=params.answer_confidence,
        assessment_contract_version_id=params.assessment_contract_version_id,
        submission_id=submission_id,
        scheduler_candidate_id=_bind_offer(repository, params, submission_id, entry_surface=bind_surface),
        entry_surface=entry_surface,
        evidence_origin="human",
        declared_stuck=True,
        server_hint_fold=hint_fold,
        difficulty_rating=params.difficulty_rating,
        first_hint_progress=params.first_hint_progress,
    )
    return _record_empty_stuck(
        ctx, vault, repository, draft, params.session_id, before, hint_submitted_at=hint_submitted_at
    )


def _record_empty_stuck(
    ctx: SidecarContext,
    vault,
    repository,
    draft: AttemptDraft,
    session_id: str,
    before,
    *,
    hint_submitted_at: str | None = None,
) -> dict[str, Any]:
    """Commit an empty "I'm stuck" answer and answer like any submission.

    No model call: the deterministic zero is instant (frictionless). The
    learner is routed to feedback exactly as after "I don't know".
    """

    try:
        # A live submission: what its decisions make of a cold measurement is recorded.
        with cold_outcomes.track(repository):
            result = complete_empty_stuck_attempt(vault, repository, draft)
    except (AttemptValidationError, ValueError) as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    except sqlite3.IntegrityError:
        winner = _cached_submission(ctx, vault, repository, draft.submission_id, draft.practice_item_id)
        if winner is None:
            raise
        return winner
    run_post_attempt_pipeline(
        vault,
        repository,
        result=result,
        session_id=session_id,
        followup_surface=followup_surface(ctx),
    )
    ctx.resume_post_attempt_jobs()
    _log_attempt_recorded(repository, session_id, "", result)
    _log_state_update(vault, repository, "submit_stuck_empty", session_id, before, result)
    payload = _attempt_result(result, repository)
    _store_submission_receipt(repository, draft.submission_id, result.attempt_id, result.practice_item_id, payload)
    _attach_hint_reveals(
        vault, repository, draft.submission_id, result.practice_item_id, result.attempt_id,
        submitted_at=hint_submitted_at, latency_seconds=draft.latency_seconds,
    )
    return payload


def _submission_id(client_id: str | None, presentation_id: str | None) -> str | None:
    """Return the stable retry key; old probe clients inherit one for free."""

    if client_id and client_id.strip():
        return client_id.strip()
    if presentation_id:
        return f"probe:{presentation_id}"
    return None


def submission_key(params: Any) -> str | None:
    """The retry key a request's attempt, receipt and model calls are keyed on."""

    return _submission_id(
        getattr(params, "submission_id", None),
        getattr(params, "probe_presentation_id", None),
    )


def answering_key(repository, submission_id: str | None, session_id: str,
                  practice_item_id: str) -> tuple[str | None, bool]:
    """The key a submission's attempt, intent and receipt are written under,
    and whether it is a successor of the client's.

    A retry key whose bound offer another submission's attempt answered (the
    answer box's draft, after the item was submitted in steps) answers no
    open offer, and its intent, which is immutable, still names that offer:
    an attempt written under it would be read as a second answer to one
    serve. Such a submission is written under a successor key derived from
    the client's key and the attempt that answered the offer, so it is
    deterministic (a retry, a recovery, finds the same attempt) and its
    intent binds no answered offer. Its hints fold by the keyless window
    (since the item's last attempt in the session), so a hint
    of the earlier attempt is never counted on this one. Any other key is
    its own. Only a key bound in this session has a successor: another
    session's key stays as it is, and the bind refuses it
    as another session's."""

    if submission_id is None:
        return None, False
    answered_by = repository.submission_offer_answered_elsewhere(
        submission_id=submission_id, session_id=session_id, practice_item_id=practice_item_id)
    if answered_by is None:
        return submission_id, False
    return f"{submission_id}~after~{answered_by}", True


def _without_stale_help(repository, params: Any, *, successor: bool) -> tuple[Any, bool]:
    """The submit's params with the help a stale draft carried taken out, and
    whether the draft was stale.

    A submission written under a successor key (:func:`answering_key`), or
    naming an offer another attempt already answered (``_bind_offer``'s fail
    soft), comes from a draft that outlived an earlier attempt of the item:
    a checkpoint left behind by a bug restores the answer box's key
    and its ``hintsUsed``, and the hints it counts were shown before that
    attempt, which counted them. The client's count, its authored count, its
    book and its first-hint marker are therefore not this attempt's. Only
    help inside the item's window since its last attempt in this session
    counts, the server-side rule: the server's rows by the
    window fold (the caller switches it on), and the authored hints the
    screen revealed in that window by their telemetry rows (never more than the
    client reports). With ``hints.telemetry_enabled`` off no reveal is
    recorded, so a stale draft's authored hints count nothing."""

    stale = successor or (
        params.scheduler_candidate_id is not None
        and repository.scheduler_offer_answered(
            scheduler_candidate_id=params.scheduler_candidate_id, session_id=params.session_id,
            practice_item_id=params.practice_item_id,
        )
    )
    if not stale:
        return params, False
    client = int(params.authored_hints if params.authored_hints is not None else params.hints_used)
    kept = min(client, _window_authored_reveals(repository, params.practice_item_id, params.session_id))
    update: dict[str, Any] = {"hints_used": kept, "book_counted": None, "first_hint_progress": None}
    if params.authored_hints is not None:
        update["authored_hints"] = kept
    if int(params.hints_used) != kept:
        log_event("stale_draft_help_dropped", practice_item_id=params.practice_item_id,
                  client_hints=int(params.hints_used), kept_hints=kept)
    return params.model_copy(update=update), True


def _window_authored_reveals(repository, practice_item_id: str, session_id: str) -> int:
    """The authored hints the practice screen revealed on the item in this
    session since its last attempt there (telemetry rows; any key): a read."""

    from contextlib import closing

    from learnloop.db.connection import connect
    from learnloop.db.stores.help_assists import authored_reveals_in_window, keyless_window_start

    try:
        with closing(connect(repository.sqlite_path, read_only=True)) as connection:
            since = keyless_window_start(connection, practice_item_id=practice_item_id, session_id=session_id)
            return authored_reveals_in_window(connection, practice_item_id=practice_item_id,
                                              session_id=session_id, since=since)
    except sqlite3.OperationalError:
        # A vault without ``help_assists`` recorded no reveal.
        return 0


def _cached_submission(
    ctx: SidecarContext, vault, repository, submission_id: str | None, practice_item_id: str
) -> dict[str, Any] | None:
    """The response for a submission that was already committed, if any.

    A process can stop after the attempt transaction and before the response
    receipt. Never grade or re-apply the same submission: resume its saved
    completion, or fail closed when none was saved. An attempt id alone is not
    an authoritative UI route, because a diagnostic response may have deferred
    feedback or closed a block.
    """

    if submission_id is None:
        return None
    receipt = repository.attempt_submission_receipt(submission_id)
    if receipt is not None:
        _require_same_item(receipt["practice_item_id"], practice_item_id)
        # Repair an attach the original call
        # failed to make (idempotent; telemetry only).
        _attach_hint_reveals(vault, repository, submission_id, practice_item_id, receipt["attempt_id"])
        # And the outcome placement a process that ended
        # after the receipt never scheduled (no-op once placed).
        _schedule_hint_outcome(ctx, vault, repository, str(receipt["attempt_id"]))
        return receipt["result"]
    attempt = repository.practice_attempt_by_submission_id(submission_id)
    if attempt is None:
        return None
    _require_same_item(attempt["practice_item_id"], practice_item_id)
    # The attempt committed: its revealed hints are its own, whatever the
    # route answered below.
    _attach_hint_reveals(vault, repository, submission_id, practice_item_id, attempt["id"])
    # A committed attempt's outcome placement, whatever
    # the route answers below (measurement only; no-op once placed).
    _schedule_hint_outcome(ctx, vault, repository, str(attempt["id"]))
    work = repository.attempt_completion(attempt["id"])
    if work is None:
        raise _submission_committed(attempt)
    try:
        return _resume_saved_completion(ctx, vault, repository, work, submission_id)
    except CompletionRouteUnknown as exc:
        raise _submission_committed(attempt) from exc


def _resume_saved_completion(
    ctx: SidecarContext, vault, repository, work: dict[str, Any], submission_id: str
) -> dict[str, Any]:
    """Complete a committed attempt from its saved result and store the receipt.

    Only misconception normalization uses the provider client; the grade is
    the saved one. A session that has ended since the attempt gets no new
    follow-up insertions.
    """

    result = AttemptResult.from_dict(work["result"])
    run_post_attempt_pipeline(
        vault,
        repository,
        result=result,
        session_id=_open_session_id(repository, work["session_id"]),
        ai_client=_normalization_client(ctx, vault),
        followup_surface=followup_surface(ctx),
    )
    ctx.resume_post_attempt_jobs()
    payload = _attempt_result(result, repository, vault)
    _store_submission_receipt(repository, submission_id, result.attempt_id, result.practice_item_id, payload)
    return payload


def _normalization_client(ctx: SidecarContext, vault) -> Any | None:
    _provider_name, runtime, client = ready_grading_provider(vault, override=ctx.grading_provider_override)
    return client if runtime.ready else None


def _open_session_id(repository, session_id: str | None) -> str | None:
    if session_id is None:
        return None
    session = repository.fetch_session(session_id)
    if session is None or session["ended_at"] is not None:
        return None
    return session_id


def _require_same_item(recorded_item_id: str, practice_item_id: str) -> None:
    if recorded_item_id != practice_item_id:
        raise SidecarError("validation_error", "submission id was already used for another item")


def _submission_committed(attempt: dict[str, Any]) -> SidecarError:
    return SidecarError(
        "submission_committed",
        f"Attempt {attempt['id']} was recorded, but its completion route is unavailable. Retry recovery without changing the submission id.",
        retryable=False,
        details={
            "attempt_id": attempt["id"],
            "attempt_type": attempt.get("attempt_type"),
            "route_status": "unknown",
        },
    )


def _store_submission_receipt(
    repository,
    submission_id: str | None,
    attempt_id: str,
    practice_item_id: str,
    payload: dict[str, Any],
) -> None:
    if submission_id is None:
        return
    repository.insert_attempt_submission_receipt(
        submission_id=submission_id,
        attempt_id=attempt_id,
        practice_item_id=practice_item_id,
        result=payload,
    )


@method("skip_practice_item", SkipInput)
@host_mutation
def skip_practice_item(ctx: SidecarContext, params: SkipInput) -> dict[str, Any]:
    vault, repository = ctx.require_vault()
    # Refused early, before the queue is built, when the session
    # is another device's; checked again below, with the generation read here,
    # in the transaction that publishes the offer and clears the checkpoint,
    # so a session adopted while the queue was being built
    # keeps the new owner's draft.
    session = require_owned_session(ctx, repository, params.session_id)
    # Skipping a generated probe abandons it, and it is never served again.
    from learnloop.followup_run.serving import abandon

    abandon(repository, params.practice_item_id)
    generation = int(session.get("owner_generation") or 0)
    trace = offer_trace_for(vault, params.session_id)
    held_for_device = device_filter(ctx.request_origin, vault, repository, params.session_id)
    queue = serve_due_queue(
        vault,
        repository,
        session=SchedulerSession(
            session_id=params.session_id,
            available_minutes=session.get("available_minutes"),
            energy=session.get("energy"),
        ),
        offer_trace=trace,
        device_filter=held_for_device,
    )

    def clear_owned_checkpoint() -> None:
        require_owned_session(ctx, repository, params.session_id, expected_generation=generation)
        clear_checkpoint(repository, params.session_id)

    queue, dtos = publish_offer(
        ctx, vault, repository, queue, trace=trace, surface="skip_requeue",
        removed_ids=frozenset({params.practice_item_id}),
        alongside=clear_owned_checkpoint,
    )
    return versioned(
        {
            "generated_at": utc_now_iso(),
            "session_id": params.session_id,
            "sections": _sections(dtos),
            "total_items": len(dtos),
            # The phone's list after a skip keeps its "N items waiting for the desktop".
            **(
                {}
                if ctx.request_origin is None
                else {"device_deferred_count": len(held_for_device.deferred) if held_for_device else 0}
            ),
        }
    )


def _self_grade(payload: SelfGradeInputDto | None) -> SelfGradeInput | None:
    if payload is None:
        return None
    return SelfGradeInput(
        criterion_points=payload.criterion_points,
        confidence=payload.confidence,
        fatal_errors=payload.fatal_errors,
        error_type=payload.error_type,
        notes=payload.notes,
        error_attributions=[
            SelfGradeErrorAttribution(error_type=attribution.error_type, criterion_id=attribution.criterion_id)
            for attribution in payload.error_attributions
        ]
        if payload.error_attributions
        else None,
    )


def _attempt_result(result, repository=None, vault=None) -> dict[str, Any]:
    # `probe_block_end` rides along inside as_dict() (camelized to
    # probeBlockEnd): the block-end hook payload with released feedback and route.
    payload = versioned(result.as_dict())
    if repository is not None:
        # The client defers feedback while the
        # attempt's diagnostic episode is still measuring; the block-end hook
        # releases the block's withheld feedback and routes the learner.
        work = repository.attempt_completion(result.attempt_id)
        if work is not None and work["status"] == "completed":
            route = work["route"]
        else:
            # An unanswered opening episode placement ignores holds back no
            # feedback: the answer is new material.
            from learnloop.placement.state import servable_open_episode

            episode = (
                servable_open_episode(vault, repository, result.learning_object_id)
                if vault is not None
                else repository.open_probe_episode(result.learning_object_id)
            )
            route = probe_route(repository, result, episode_id=episode.id if episode is not None else None)
        payload["probeEpisode"] = to_camel(route)
        # A blind-graded attempt's diagnosis runs after the
        # response; the feedback view polls ``diagnosis_status`` while pending.
        # Absent (not_needed) for attempts that queued no diagnosis.
        from learnloop.diagnosis.split.jobs import NOT_NEEDED, diagnosis_status

        status = diagnosis_status(repository, result.attempt_id)["status"]
        if status != NOT_NEEDED:
            payload["diagnosisStatus"] = status
        mark_released_held(payload, repository)
    return payload


def mark_released_held(payload: dict[str, Any], repository) -> None:
    """Display only: each released short-check answer says whether
    its grade is held for review (THE held predicate), so the result shows
    "held for review" and never the grader's provisional score."""

    block_end = payload.get("probeBlockEnd")
    released = block_end.get("releasedFeedback") if isinstance(block_end, dict) else None
    if not released:
        return
    from learnloop.held_grades import held_attempt_ids

    held = held_attempt_ids(repository, (entry.get("attemptId") for entry in released))
    for entry in released:
        entry["heldForReview"] = entry.get("attemptId") in held


def _log_attempt_recorded(repository, session_id: str, answer_md: str, result) -> None:
    attempt = repository.fetch_practice_attempt(result.attempt_id) or {}
    surprise = repository.latest_attempt_surprise(result.attempt_id) or {}
    feedback = repository.fetch_attempt_feedback_metadata(result.attempt_id) or {}
    log_event(
        "attempt_recorded",
        session_id=session_id,
        attempt_id=result.attempt_id,
        practice_item_id=result.practice_item_id,
        learning_object_id=result.learning_object_id,
        scheduler_slate_id=attempt.get("scheduler_slate_id"),
        scheduler_candidate_id=attempt.get("scheduler_candidate_id"),
        learner_answer_md=answer_md,
        rubric_score=result.rubric_score,
        correctness=result.correctness,
        hints_used=attempt.get("hints_used"),
        latency_seconds=attempt.get("latency_seconds"),
        grading_source=result.grading_source,
        grader_confidence=result.grader_confidence,
        feedback_md=feedback.get("feedback_md"),
        triggered_actions=surprise.get("triggered_actions"),
        suppressed_actions=surprise.get("suppressed_actions"),
    )


def _latent_snapshot(vault, repository, practice_item_id: str) -> dict[str, Any] | None:
    """Capture pre-attempt latent state for a practice item, for debug deltas.

    Returns ``None`` (and does no work) unless sidecar debug logging is enabled.
    """

    if not debug_enabled():
        return None
    item = vault.practice_items.get(practice_item_id)
    learning_object = vault.learning_object_for_item(item) if item is not None else None
    if learning_object is None:
        return {"learning_object_id": None}
    mastery = repository.mastery_state(learning_object.id)
    probe = repository.probe_state(learning_object.id)
    explanation = repository.latest_scheduler_explanation(practice_item_id)
    return {
        "learning_object_id": learning_object.id,
        "mastery_mean": _display_mean(mastery),
        "mastery_variance": _display_variance(mastery),
        "evidence_count": mastery.evidence_count if mastery is not None else 0,
        "probe_status": probe.status if probe is not None else None,
        "probe_completed": probe.probe_attempts_completed if probe is not None else None,
        "probe_target": probe.probe_attempts_target if probe is not None else None,
        # The EIG that motivated selecting this probe item, so realized updates
        # can be compared against expected information gain.
        "expected_information_gain": explanation.get("expected_information_gain") if explanation else None,
    }


def _log_state_update(vault, repository, method_name: str, session_id: str, before, result) -> None:
    if not debug_enabled():
        return
    probe_after = repository.probe_state(result.learning_object_id)
    before = before or {}
    before_var = before.get("mastery_variance")
    trace = result.mastery_trace
    # Realized IG over the same hypothesis set probe-EIG is computed on, so the
    # debug stream shows expected vs actual information gain side by side.
    posterior = probe_posterior(vault, repository, result.learning_object_id)
    log_event(
        "state_update",
        method=method_name,
        session_id=session_id,
        attempt_id=result.attempt_id,
        practice_item_id=result.practice_item_id,
        learning_object_id=result.learning_object_id,
        attempt_type="dont_know" if method_name == "submit_dont_know" else None,
        rubric_score=result.rubric_score,
        correctness=result.correctness,
        grading_source=result.grading_source,
        # Latent (mastery) delta: what the user space actually learned.
        mastery_mean_before=before.get("mastery_mean"),
        mastery_mean_after=result.mastery_mean,
        mastery_variance_before=before_var,
        mastery_variance_after=result.mastery_variance,
        mastery_variance_reduction=(
            round(before_var - result.mastery_variance, 6) if before_var is not None else None
        ),
        evidence_count_before=before.get("evidence_count"),
        # IRT 2PL picture of the mastery update: the
        # "easy correct vs hard correct" distinction, with the mean/confidence split.
        item_difficulty_b=round(trace.difficulty_b, 4) if trace is not None else None,
        item_discrimination_a=round(trace.discrimination_a, 4) if trace is not None else None,
        expected_correctness=round(trace.expected_correctness, 4) if trace is not None else None,
        predicted_score=round(trace.predicted_score, 4) if trace is not None else None,
        observed_y=round(trace.observed_y, 4) if trace is not None else None,
        innovation=round(trace.innovation, 4) if trace is not None else None,
        sensitivity_h=round(trace.sensitivity_h, 4) if trace is not None else None,
        measurement_noise=round(trace.measurement_noise, 4) if trace is not None else None,
        kalman_gain=round(trace.kalman_gain, 4) if trace is not None else None,
        variance_reduction=round(trace.variance_reduction, 4) if trace is not None else None,
        mu_step=round(trace.mu_step, 4) if trace is not None else None,
        step_capped=trace.step_capped if trace is not None else None,
        mu_clamped=trace.mu_clamped if trace is not None else None,
        # Probe progress + the EIG that justified this elicitation vs realized IG.
        expected_information_gain=before.get("expected_information_gain"),
        realized_information_gain=(
            round(posterior.normalized_information_gain, 4) if posterior is not None else None
        ),
        posterior_top_probability=(round(posterior.top_probability, 4) if posterior is not None else None),
        posterior=(
            {label: round(value, 4) for label, value in posterior.posterior.items()}
            if posterior is not None
            else None
        ),
        probe_status_before=before.get("probe_status"),
        probe_status_after=probe_after.status if probe_after is not None else None,
        probe_completed_after=probe_after.probe_attempts_completed if probe_after is not None else None,
        probe_target=probe_after.probe_attempts_target if probe_after is not None else None,
        families_converged=probe_after.families_converged if probe_after is not None else None,
        # Surprise + downstream effects.
        surprise_direction=result.surprise_direction,
        predictive_surprise=round(result.predictive_surprise, 4),
        bayesian_surprise=round(result.bayesian_surprise, 4),
        due_at=result.due_at,
        fsrs_rating=result.fsrs_rating,
        error_event_ids=result.error_event_ids or None,
    )


def _display_mean(mastery) -> float | None:
    if mastery is None:
        return None
    from learnloop.learner.mastery import display_mastery

    return display_mastery(mastery).mastery_mean


def _display_variance(mastery) -> float | None:
    if mastery is None:
        return None
    from learnloop.learner.mastery import display_mastery

    return display_mastery(mastery).mastery_variance


def _require_open_session(repository, session_id: str) -> dict[str, Any]:
    session = repository.fetch_session(session_id)
    if session is None:
        raise SidecarError("not_found", f"Session {session_id} was not found.")
    if session["ended_at"] is not None:
        raise SidecarError("validation_error", f"Session {session_id} has ended.")
    return session
