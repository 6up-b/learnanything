// The allowlisted methods the phone's screens use, with the desktop's DTOs.
import type {
  AnswerGradingClarificationResultDto,
  AttemptResultDto,
  AttemptType,
  DailyPlanDto,
  DiagnosisCardDto,
  ElicitingResponseResultDto,
  FeedbackBundle,
  FirstHintProgress,
  FollowupDto,
  GradingClarificationResultDto,
  HypothesisMark,
  HypothesisMarksDto,
  LessonReplyLineDto,
  PhoneOpenLessonDto,
  PlanStepDto,
  PracticeItemDetail,
  ProbeContractDto,
  QueueSnapshot,
  AsPrintedViewDto,
  ReaderAnswerDto,
  ReaderAskHistoryDto,
  ReaderCaptureReceiptDto,
  ReaderDoseOfferDto,
  ReaderDoseOfferEvent,
  ReaderGuidePlanDto,
  ReaderProgressListDto,
  ReaderRenderBlockDto,
  ReaderRenderViewDto,
  SessionEndSummary,
  SessionSnapshot,
  SomethingElseChosenDto,
  SomethingElseKind,
  SomethingElseOptionsDto,
  SourceLibraryCard
} from "@desktop/api/dto";
import { call, getJson, rpcOnce, runLong, type AcceptedJob, type JobState, type RpcOutcome } from "./http";

/** A block as a phone origin gets it: a withheld passage's text never reaches the phone. */
export type PhoneReaderBlock = ReaderRenderBlockDto & { readonly withheld?: boolean };

/** One section of a reading (``reader.render_view`` with ``sectionId``). */
export interface PhoneSectionDto extends Omit<ReaderRenderViewDto, "blocks"> {
  readonly blocks: PhoneReaderBlock[];
  readonly range?: { sectionId: string | null; fromSpanId: string | null; toSpanId: string | null; blockCount: number };
}

/** The Read tab's book (``get_source_library`` at a phone origin): only books the phone's Reader opens. */
export interface PhoneBookDto extends SourceLibraryCard {
  readonly extractionId: string;
}

/** What the selection sheet's Ask sends (the desktop's ``reader.ask``). */
export interface PhoneAskInput {
  readonly extractionId: string;
  readonly spanId: string;
  readonly question: string;
  readonly selectionSpanIds?: string[];
  readonly selectionQuote?: string | null;
  readonly retrievalIntent?: "explain" | "alternative" | "remediate";
  readonly parentExchangeId?: string | null;
}

/** One section's reading progress, as the desktop's Reader reports it (`reader.mark_section_progress`). */
export interface ProgressInput {
  readonly extractionId: string;
  readonly sectionId: string;
  readonly spansSeen?: number;
  readonly spanCount?: number;
  readonly completed?: boolean;
  /** The passages the learner's own reading had on screen, and whether the section's last one was among them. */
  readonly seenSpanIds?: readonly string[];
  readonly reachedEnd?: boolean;
}

/** Everything open waits for the desktop. The phone's Next crosses a boundary past it;
 *  its Skip is the desktop's own skip link, for the first of them. */
export interface HeldStepDto {
  readonly kind: "held_for_desktop";
  readonly planId: string;
  readonly heldCount: number;
  readonly heldReadings: number;
  readonly firstHeldItemId: string | null;
  /** A stop drawn past this held work, offered as a done step's (the plan stays open for that work). */
  readonly stopOffer?: { readonly stopReason: string | null } | null;
}

export type PhoneStepDto = PlanStepDto | HeldStepDto;

/** The follow-up workflow's read of one answer, or nothing (no workflow, the switch off). */
export type FollowupStatusDto = { enabled: false } | ({ enabled: true } & FollowupDto);

/** The desktop's plan reply, as a phone origin gets it: its step may be held, and it carries the count. */
export interface PhonePlanDto extends Omit<DailyPlanDto, "step"> {
  readonly step?: PhoneStepDto | null;
  readonly device?: { readonly surface: string; readonly deferredCount: number; readonly readingsWaiting: number };
}

/** What a choice under *Something else would help* came to (the plan's reply, with the preference it kept). */
export interface PhoneSomethingElseDto extends Omit<SomethingElseChosenDto, "step"> {
  readonly step?: PhoneStepDto | null;
}

export interface OwnerSnapshot {
  readonly session_id: string;
  readonly owner_label?: string | null;
  readonly owner_generation?: number | null;
  readonly has_draft?: boolean;
  readonly draft_first_line?: string | null;
}

export interface SubmitInput {
  readonly sessionId: string;
  readonly practiceItemId: string;
  readonly answerMd: string;
  readonly attemptType: AttemptType;
  readonly submissionId: string;
  readonly latencySeconds?: number;
  /** Active seconds on the question, on the router objective's active clock, summed across resumes. */
  readonly activeSeconds?: number;
  readonly schedulerCandidateId?: string | null;
  readonly assessmentContractVersionId?: string | null;
  readonly declaredStuck?: boolean;
  readonly hintsUsed?: number;
  readonly authoredHints?: number;
  readonly bookCounted?: boolean;
  readonly planPresentationId?: string | null;
  readonly firstHintProgress?: FirstHintProgress | null;
  /** A probe's answer consumes its committed presentation. */
  readonly probePresentationId?: string | null;
}

/** What Next on a miss's feedback does: wait for its follow-up question, open it, or go on. */
export interface FollowupNextDto {
  readonly version: number;
  readonly action: "wait" | "open" | "continue";
  readonly line: string | null;
  readonly practiceItemId: string | null;
  readonly presentationId: string | null;
}

// ── Daily adherence, the waiting room, friction chips and spoken explain-back ──

export type PauseReason = "rest" | "travel" | "crunch" | "other";
export type AttemptReaction = "parroting" | "fuzzy_why" | "wall_of_text" | "already_solid";
export type DeferTriageResolution = "pending" | "rewritten" | "linked" | "retired";

export interface RingMetricDto {
  readonly label: string;
  readonly current: number;
  readonly target: number;
  readonly progress: number;
  readonly closed: boolean;
}

export interface DailyRingsDto {
  readonly day: string;
  readonly rings: {
    readonly showUp: RingMetricDto;
    readonly activeRecall: RingMetricDto;
    readonly readingSynthesis: RingMetricDto;
  };
  readonly allClosed: boolean;
}

export interface RhythmDotDto {
  readonly day: string;
  readonly status: "active" | "paused" | "missed" | "today_open";
  readonly reason: string | null;
}

export interface HumaneStreakDto {
  readonly today: string;
  readonly streakDays: number;
  readonly pausedDaysInStreak: number;
  readonly todayActive: boolean;
  readonly todayPaused: boolean;
  readonly lastActiveDay: string | null;
  readonly unpausedGapDays: number;
  readonly freshStartNeeded: boolean;
  readonly label: string;
  readonly rhythm14d: readonly RhythmDotDto[];
}

export interface Trends28dDto {
  readonly windowDays: number;
  readonly coldCheckFluency: {
    readonly direction: "up" | "down" | "steady" | "insufficient_data";
    readonly arrow: string;
    readonly recentMean: number | null;
    readonly priorMean: number | null;
    readonly recentCount: number;
    readonly priorCount: number;
  };
  readonly practiceRhythm: {
    readonly direction: "up" | "down" | "steady" | "insufficient_data";
    readonly arrow: string;
    readonly recentActiveDays: number;
    readonly priorActiveDays: number;
  };
  readonly summaryLine: string;
}

export interface CliffhangerDto {
  readonly cliffhangerId: string;
  readonly sessionId: string | null;
  readonly deskId: string | null;
  readonly goalId: string | null;
  readonly text: string;
  readonly createdAt: string;
}

/** The step names no question: `plan_next` is the plan's next step, served through the router when pressed. */
export interface IgnitionStepDto {
  readonly kind: "plan_next" | "desk_resume" | "quick_reflection";
  readonly title: string;
  readonly ctaLabel: string;
  readonly estimatedSeconds: number;
  readonly penFree: boolean;
  readonly prompt: string | null;
  readonly templateKind: string | null;
  readonly deskId: string | null;
  readonly focusWindowId?: string | null;
}

export interface FreshStartDto {
  readonly needed: boolean;
  readonly unpausedGapDays: number;
  readonly message: string | null;
}

export interface LaunchSurfaceDto {
  readonly version: number;
  readonly enabled: boolean;
  readonly today: string;
  readonly headline: string;
  readonly headlineSource: "cliffhanger" | "active_desk" | "default";
  readonly cliffhanger: CliffhangerDto | null;
  readonly eventAnchor: string | null;
  readonly ignitionStep: IgnitionStepDto;
  readonly rings: DailyRingsDto;
  readonly streak: HumaneStreakDto;
  readonly rhythm14d: readonly RhythmDotDto[];
  readonly trends28d: Trends28dDto;
  readonly freshStart: FreshStartDto;
  readonly evergreenRevisit: Record<string, unknown> | null;
  /** Today's planned micro-drills the waiting room offers, decided by the server: no stem (absent on an older host). */
  readonly waitingRoom?: readonly WaitingRoomEntryDto[];
}

export interface WaitingRoomEntryDto {
  readonly practiceItemId: string;
  readonly title: string;
  readonly kind: "re3_setup_only" | "re3_spot_it" | "spoken_explain_back" | "pass2_contrast";
  readonly estimatedSeconds: number;
}

export interface PauseDayEventDto {
  readonly eventId: string;
  readonly day: string;
  readonly action: "pause" | "cancel";
  readonly reason: PauseReason;
  readonly note: string | null;
  readonly createdAt: string;
  readonly paused: boolean;
}

export interface SetPauseDayResultDto {
  readonly version: number;
  readonly event: PauseDayEventDto;
  readonly streak: HumaneStreakDto;
}

export interface SetCliffhangerResultDto {
  readonly version: number;
  readonly cliffhanger: CliffhangerDto;
}

export interface PeakReceiptDto {
  readonly receiptId: string;
  /** The answer that made the certification, when it is the window's own; null for the learning object's receipt. */
  readonly attemptId: string | null;
  readonly practiceItemId: string | null;
  readonly learningObjectId: string | null;
  readonly label: string;
  readonly badge: string;
  readonly kind: string;
  readonly createdAt: string;
}

export interface WrapUpSummaryDto {
  readonly version: number;
  readonly today: string;
  readonly sessionId: string | null;
  readonly totalActiveItems: number;
  readonly evaluatedItems: number;
  readonly solidCount: number;
  readonly wholeLibrarySolidPct: number | null;
  readonly sessionAttempts: number;
  readonly hardestSharePct: number | null;
  readonly contextLine: string;
  readonly peakReceipts: readonly PeakReceiptDto[];
  readonly cliffhangerPrompt: string;
  readonly latestCliffhanger: CliffhangerDto | null;
  readonly displayOnly: boolean;
}

export interface DeferNotNowResultDto {
  readonly version: number;
  readonly deferralId: string;
  readonly practiceItemId: string;
  readonly sessionId: string | null;
  readonly deferCountInRun: number;
  readonly backoffDays: number;
  readonly backoffUntil: string;
  readonly needsTriage: boolean;
  readonly triageState: DeferTriageResolution | null;
  readonly triagePrompt: string | null;
  readonly fsrsPenalty: boolean;
  readonly createdAt: string;
}

export interface ReactionReturnBridgeDto {
  readonly available: boolean;
  readonly label: string;
  readonly extractionId: string | null;
  readonly spanId: string | null;
  readonly deskId: string | null;
  readonly openCompanion: boolean;
  readonly deepLink: string | null;
}

export interface RecordReactionResultDto {
  readonly version: number;
  readonly reactionId: string;
  readonly attemptId: string;
  readonly reaction: AttemptReaction;
  readonly label: string;
  readonly createdAt: string;
  readonly returnBridge: ReactionReturnBridgeDto | null;
  readonly affectsFsrs: boolean;
  readonly affectsBlindGrader: boolean;
}

export interface MotivationAnchorDto {
  readonly practiceItemId: string;
  readonly toggleLabel: string;
  readonly collapsedByDefault: boolean;
  readonly originKind: string;
  readonly goalId: string | null;
  readonly deskId: string | null;
  readonly extractionId?: string | null;
  readonly spanId?: string | null;
  readonly excerpt: string | null;
  readonly originSummary: string;
  readonly createdAt: string | null;
}

export interface MotivationAnchorResultDto {
  readonly version: number;
  readonly anchor: MotivationAnchorDto | null;
  readonly visible: boolean;
}

export interface SpokenTranscribeInput {
  readonly padId: string;
  readonly blockId?: string | null;
  readonly versionId?: string | null;
  readonly positionKey?: string | null;
  readonly audioB64?: string | null;
  readonly audioPath?: string | null;
  readonly transcriptHint?: string | null;
  readonly audioRef?: string | null;
  readonly language?: string | null;
  readonly durationSeconds?: number | null;
  readonly anchor?: Record<string, unknown> | null;
  readonly clientId?: string;
}

export interface SpokenTranscribeResultDto {
  readonly version: number;
  readonly padId: string;
  readonly blockId: string;
  readonly versionId: string;
  readonly kind: string;
  readonly bodyMd: string;
  readonly provenance: string;
  readonly payload: Record<string, unknown>;
}

/** The session's finish as the phone gets it: for a session this phone continued from another device, the host adds
 *  how many answers were recorded since it took the session over (the rest came before). Absent for a session the
 *  phone started, and from an older host. */
export interface PhoneSessionEndDto extends SessionEndSummary {
  readonly attemptsSinceContinued?: number;
}

export const phone = {
  startSession: (availableMinutes: number, replace?: string) =>
    call<SessionSnapshot>("start_session", { availableMinutes, ...(replace ? { replace } : {}) }),
  adoptSession: (sessionId: string, expectedGeneration: number) =>
    call<Record<string, unknown>>("adopt_session", { sessionId, expectedGeneration }),
  getSession: (sessionId: string) => call<SessionSnapshot>("get_session", { sessionId }),
  endSession: (sessionId: string) => call<PhoneSessionEndDto>("end_session", { sessionId }),
  // `limit`: the phone shows every row it is given, so the offer's receipt is what it showed.
  getTodayQueue: (sessionId: string, limit: number, availableMinutes?: number | null) =>
    call<QueueSnapshot>("get_today_queue", { sessionId, limit, availableMinutes: availableMinutes ?? null }),
  getPracticeItem: (practiceItemId: string, sessionId: string) =>
    call<PracticeItemDetail>("get_practice_item", { practiceItemId, sessionId }),
  getProbeContract: (practiceItemId: string, sessionId: string) =>
    call<ProbeContractDto>("get_probe_contract", { practiceItemId, sessionId }),
  saveDraft: (input: {
    sessionId: string;
    practiceItemId: string;
    answerMd: string;
    submissionId: string;
    schedulerCandidateId?: string | null;
    declaredStuck?: boolean;
    hintsUsed?: number;
    planPresentationId?: string | null;
    firstHintProgress?: FirstHintProgress | null;
    hintSeen?: boolean;
    pageSeen?: boolean;
  }) => call<{ ok: boolean }>("save_practice_draft", input),
  skipItem: (sessionId: string, practiceItemId: string) =>
    call<QueueSnapshot>("skip_practice_item", { sessionId, practiceItemId }),
  submitAttempt: (input: SubmitInput, options: { onAccepted?: (job: AcceptedJob) => void; isCancelled?: () => boolean } = {}) =>
    runLong<AttemptResultDto>("submit_attempt", input, input.submissionId, options),
  acknowledge: (sessionId: string, practiceItemId: string, submissionId: string) =>
    call<{ status: string; acknowledged: boolean }>("acknowledge_practice_submission", { sessionId, practiceItemId, submissionId }),
  getFeedback: (attemptId: string, recordOpen = true) => call<FeedbackBundle>("get_feedback", { attemptId, recordOpen }),
  getClarification: (attemptId: string) => call<GradingClarificationResultDto>("get_grading_clarification", { attemptId }),
  answerClarification: (attemptId: string, answerMd: string, requestId: string) =>
    runLong<AnswerGradingClarificationResultDto>("answer_grading_clarification", { attemptId, answerMd }, requestId),
  diagnosisStatus: (attemptId: string) => call<DiagnosisCardDto>("diagnosis_status", { attemptId }),
  // `suggestionIndex` indexes the bundle's `repairSuggestions`, which is the handler's contract.
  submitElicitingResponse: (attemptId: string, suggestionIndex: number, responseMd: string) =>
    call<ElicitingResponseResultDto>("submit_eliciting_response", { attemptId, suggestionIndex, responseMd }),
  // ── Today is the shared plan, filtered at the step. ──
  getDailyPlan: (sessionId: string | null) => call<PhonePlanDto>("get_daily_plan", { sessionId }),
  /** A planned question opened by name (the waiting room): the plan serves it and records the serve, as its Next does. */
  planLearnerPick: (sessionId: string, practiceItemId: string, idempotencyKey: string) =>
    call<PhonePlanDto>("plan_learner_pick", { sessionId, practiceItemId, idempotencyKey }),
  /** Long-capable: a decision at a boundary can call a model, so this is a job under `requestId`.
   *  Always a serve: the phone makes no peek, because a peek can cross a boundary and write its decision. */
  nextPlanItem: (sessionId: string, requestId: string, skipPracticeItemId?: string | null) =>
    runLong<PhonePlanDto>(
      "next_plan_item",
      { sessionId, serve: true, ...(skipPracticeItemId ? { skipPracticeItemId } : {}) },
      requestId
    ),
  /** Starts the next boundary's model calls while feedback shows, and returns. It
   *  writes nothing and returns no step, so it isn't a peek. Next's serve finds the job. */
  planPrefetch: (sessionId: string) => call<{ started: boolean; reason: string }>("plan_prefetch", { sessionId }),
  /** What the plan could do at this boundary, in plain words, for "Something else
   *  would help". Draws nothing. A lesson or a reading comes back `servable: false` (the phone logs it, the desktop serves it). */
  planSomethingElseOptions: (sessionId: string | null) =>
    call<SomethingElseOptionsDto>("plan_something_else_options", { sessionId }),
  /** The lessons left open (read only, no model call): the phone serves none, and its Today says they wait on the
   *  desktop. */
  lessonOpenLessons: () => call<{ lessons: PhoneOpenLessonDto[] }>("lesson.open_lessons", {}),
  /** Whether a lesson reply the learner has not had on the desktop's screen alone makes an answer on this item practice
   *  now, with the serve's two sentences that can name it worded for that answer. Read again on returning to the
   *  foreground; it serves, claims and writes nothing (never `get_practice_item` again, which serves). */
  lessonReplyLine: async (practiceItemId: string, sessionId: string): Promise<LessonReplyLineDto> => {
    // One request, not `call`'s retries: the screen reads again on the next return anyway, so retrying here would
    // only multiply requests while the desktop is away, and keep sending after the screen has gone.
    const outcome = await rpcOnce<LessonReplyLineDto>("practice.lesson_reply_line", { practiceItemId, sessionId });
    if (outcome.kind === "accepted") throw new Error("practice.lesson_reply_line is not a short method.");
    return outcome.result;
  },
  /** Serve the action the learner chose and keep it with the options then. `preferenceId` is the act's own key: a
   *  retried send is answered as it was made and writes once. */
  planSomethingElse: (input: {
    sessionId: string | null;
    kind: SomethingElseKind;
    ref: string | null;
    surface: "phone_feedback" | "phone_today";
    attemptId?: string | null;
    noteMd?: string | null;
    preferenceId: string;
  }) => call<PhoneSomethingElseDto>("plan_something_else", input),
  /** The plan's record of a skip (the desktop's skip link), serving nothing: Today reads what is next. */
  skipPlanItem: (sessionId: string, skipPracticeItemId: string, requestId: string) =>
    runLong<PhonePlanDto>("next_plan_item", { sessionId, skipPracticeItemId }, requestId),
  setPlanMinutes: (minutes: number, sessionId: string | null) => call<PhonePlanDto>("set_plan_minutes", { minutes, sessionId }),
  /** "Keep going" builds one more block of minutes; `stop` is "Done for today". */
  planKeepGoing: (sessionId: string | null, stop = false) =>
    call<PhonePlanDto>("plan_keep_going", { sessionId, ...(stop ? { stop: true } : {}) }),
  // ── The router's visible decisions (read only). ──
  routerObjectiveExplain: (decisionId: string) =>
    call<{ version: number; available: boolean; decisionId?: string; lines: string[] }>("router_objective_explain", { decisionId }),
  // ── Reveals, and contesting a grade. ──
  /** One routine display row for the full answer, written before it shows. */
  recordAnswerDisplay: (attemptId: string, displayId: string) =>
    call<{ recorded: boolean; alreadyRecorded?: boolean; recordedAt?: string }>("record_answer_display", { attemptId, displayId }),
  /** "I think I was right": the reason is kept before the regrade, which stays blind to it. One key per contest. */
  contestGrade: (attemptId: string, learnerReason: string, contestId: string) =>
    runLong<FeedbackBundle>("trigger_regrade", { attemptId, learnerReason, contestId }, contestId),
  // ── The held feedback and its ways out (no probe needed), and the optional marks. ──
  followupStatus: (attemptId: string) => call<FollowupStatusDto>("followup_status", { attemptId }),
  followupContinueWithout: (attemptId: string) => call<{ continued: boolean }>("followup_continue_without", { attemptId }),
  followupShowAnyway: (attemptId: string) => call<{ released: boolean }>("followup_show_anyway", { attemptId }),
  // ── The miss's follow-up question, opened by Next and answered here. Not retried: it can write. ──
  followupNext: (attemptId: string) => call<FollowupNextDto>("followup_next", { attemptId }),
  recordHypothesisExposure: (input: { attemptId: string; surface: string; hypothesisVersionIds: string[]; shownAt: string }) =>
    call<{ recorded: boolean }>("record_hypothesis_exposure", input),
  recordHypothesisMark: (input: {
    attemptId: string;
    mark: HypothesisMark | "none_of_these" | "cleared";
    hypothesisVersionId: string | null;
    freeText: string | null;
    surface: string;
  }) => call<{ recorded: boolean; marks: HypothesisMarksDto | null }>("record_hypothesis_mark", input),
  // ── An item's own hint, revealed here (telemetry; submit counts it). ──
  recordHintReveal: (input: {
    sessionId: string;
    practiceItemId: string;
    submissionId: string;
    authoredIndex: number;
    answerMd: string;
    revealedAt: string;
  }) => call<{ recorded: boolean; reason: string | null; assistId: string | null }>("practice.record_hint_reveal", input),
  // ── The phone Reader, text first. Every one is the desktop's handler. ──
  library: () => call<{ sources: PhoneBookDto[] }>("get_source_library", {}),
  guidePlan: (extractionId: string) => call<ReaderGuidePlanDto>("reader.guide_plan", { extractionId }),
  /** One section's blocks, in the desktop's block shape. */
  section: (extractionId: string, sectionId: string) =>
    call<PhoneSectionDto>("reader.render_view", { extractionId, sectionId }),
  readerProgress: (extractionId: string) => call<ReaderProgressListDto>("reader.get_progress", { extractionId }),
  /** The dose arm's draw at a section boundary (the server's, made before anything shows). */
  doseOffer: (extractionId: string, sectionId: string, visitId: string) =>
    call<ReaderDoseOfferDto>("reader.dose_offer", { extractionId, sectionId, visitId }),
  /** The desktop's Ask on the selected passages, as a job, under the desktop's routes and budgets. */
  ask: (input: PhoneAskInput, requestId: string, options: { isCancelled?: () => boolean } = {}) =>
    runLong<ReaderAnswerDto>("reader.ask", input, requestId, options),
  askHistory: (extractionId: string) => call<ReaderAskHistoryDto>("reader.ask_history", { extractionId }),
  /** The selection sheet's Save: a plain highlight of the selection (local first; the desktop drains its outbox). */
  save: (input: {
    sourceId: string;
    revisionId: string;
    extractionId: string;
    clientIdempotencyKey: string;
    rawSelection: { nodes: Array<{ spanId: string; quote: string }> };
    renderViewId?: string | null;
  }) => call<ReaderCaptureReceiptDto>("reader.capture", { ...input, action: "highlight" }),
  /** *As printed* after feedback: what the item may show of its print, decided on the server. */
  asPrinted: (practiceItemId: string) => call<AsPrintedViewDto>("practice.as_printed", { practiceItemId, render: true }),
  /** The plan's reading block, ended as the desktop's banner and skip end it. */
  planReadingEnded: (outcome: "left_reader" | "skipped", sessionId: string | null) =>
    call<PhonePlanDto>("plan_reading_ended", { outcome, sessionId }),
  // Reader intents, sent by the outbox (`store/outbox.ts`, `READER_INTENT`) under the intent's own key, once
  // per flush: an accepted job (202) is sent again under its key until the host answers its end.
  markProgress: (input: ProgressInput, requestId: string): Promise<RpcOutcome<unknown>> =>
    rpcOnce("reader.mark_section_progress", input, requestId),
  logActivity: (events: ReadonlyArray<Record<string, unknown>>, requestId: string): Promise<RpcOutcome<unknown>> =>
    rpcOnce("reader.log_activity", { events }, requestId),
  doseOfferEvent: (drawId: string, event: ReaderDoseOfferEvent, requestId: string): Promise<RpcOutcome<unknown>> =>
    rpcOnce("reader.dose_offer_event", { drawId, event }, requestId),
  /** A taken extra question's answer, as the desktop's quick-check card sends it. */
  authoredQuestionAction: (questionId: string, response: string) =>
    call<{ question: unknown }>("reader.authored_question_action", { questionId, action: "answered", response }),
  // ── Daily adherence, the waiting room, friction chips and spoken explain-back ──
  launchSurface: (input: { today?: string | null; plannedRecallTarget?: number } = {}) =>
    call<LaunchSurfaceDto>("adherence.launch_surface", input),
  setPauseDay: (input: { day: string; action?: "pause" | "cancel"; reason?: PauseReason; note?: string | null }) =>
    call<SetPauseDayResultDto>("adherence.set_pause_day", input),
  setCliffhanger: (input: { text: string; sessionId?: string | null; deskId?: string | null; goalId?: string | null }) =>
    call<SetCliffhangerResultDto>("adherence.set_cliffhanger", input),
  wrapUpSummary: (input: { today?: string | null; sessionId?: string | null } = {}) =>
    call<WrapUpSummaryDto>("adherence.wrap_up_summary", input),
  deferNotNow: (input: { practiceItemId: string; sessionId?: string | null; triageResolution?: DeferTriageResolution | null }) =>
    call<DeferNotNowResultDto>("practice.defer_not_now", input),
  recordReaction: (input: { attemptId: string; reaction: AttemptReaction }) =>
    call<RecordReactionResultDto>("practice.record_reaction", input),
  motivationAnchor: (input: {
    practiceItemId: string;
    /** The answer the feedback shows; whether it answers this serving is read from the vault. */
    attemptId?: string | null;
    isUserAuthored?: boolean | null;
    isGoalLinked?: boolean | null;
  }) => call<MotivationAnchorResultDto>("practice.motivation_anchor", input),
  spokenTranscribe: (input: SpokenTranscribeInput) =>
    call<SpokenTranscribeResultDto>("pad.spoken.transcribe", input),
  queueRevision: () => getJson<{ revision: number }>("/api/v1/queue-revision"),
  submissionStatus: (submissionId: string) =>
    getJson<JobState<AttemptResultDto>>(`/api/v1/submissions/${encodeURIComponent(submissionId)}`)
};
