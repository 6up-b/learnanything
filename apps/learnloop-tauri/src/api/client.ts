import { invoke } from "@tauri-apps/api/core";
import { invalidate, invalidateAll, setQueryData, type QueryTag } from "./queryCache";
import { READER_PREFIX, TAG } from "./queryTags";
import { noteFallbackOffer } from "../app/planFallback";
import { noteSessionMovedError } from "../app/sessionMoved";
import { isWaitingForOk, waitForAiOk } from "../app/aiOk";
import { notifyBookCardsStale } from "../queueEvents";
import type {
  ChecksDueDto,
  CheckCardDto,
  CheckExposureKind,
  CheckSubmitDto,
  CheckExposeReplyDto,
  CheckProtectReplyDto,
  CheckVeilRefDto,
  CheckVisibleDto,
  CompanionAskInput,
  CompanionAskJobDto,
  CompanionHistoryDto,
  DeskApplyDto,
  DeskApplyInput,
  DeskStateDto,
  PadApplyDto,
  PadApplyInput,
  PadListDto,
  PadViewDto,
  PadSubmitBlockInput,
  PadSubmitBlockDto,
  PadProposalsDto,
  ProposalLabelInput,
  PadDrainDto,
  CarryInput,
  CarriedQuestionDto,
  CarriedListDto,
  CarriedMarkInput,
  InkEraseDto,
  InkEraseInput,
  InkListDto,
  InkSaveDto,
  InkSaveInput,
  InkTranscribeJobDto,
  PassageUnionDto,
  PassageContentDto,
  MenuObjectInput,
  PassagePromotedInput,
  PassagePromotedDto,
  PromotedJobDto,
  PassageKnowsDto,
  PassageUnionInput,
  SearchEverythingDto,
  SearchEverythingInput,
  SearchJobDto,
  NotebookOpenInput,
  NotebookSessionDto,
  NotebookReleaseDto,
  NotebookCellInput,
  NotebookRunCellsDto,
  NoteSearchDto,
  NoteLinkDto,
  HiddenNoteDto,
  NoteMarksDto,
  NotesPathDto,
  DifficultyRating,
  FirstHintProgress,
  CompareRequestDto,
  CompareScopeReadingDto,
  CompareTableDto,
  KeepComparisonResultDto,
  KeepTakeDto,
  KeptMarksDto,
  DeliverablePathChoice,
  DeliverableReadyDto,
  DeliverableScopeDto,
  DeliverableSliceDto,
  ReadingPathChoice,
  ReadingPathDepth,
  ReadingPathDto,
  CorrespondentsDto,
  CorrespondentOperationDto,
  CorrespondentPeekDto,
  CorrespondencePreferencesDto,
  SideBySideSectionDto,
  LibraryAskDto,
  LibraryAskEntry,
  LibraryExpansion,
  LibraryJobDto,
  LibraryNotesDto,
  LibraryTutorDto,
  WorkbenchOpenInput,
  WorkbenchAdmitDto,
  WorkbenchSaveStepDto,
  WorkbenchSaveStepInput,
  WorkbenchSessionDto,
  WorkbenchSubmitDto,
  WorkbenchSubmitInput,
  WorkbenchSummaryDto,
  WorkbenchOpenProblemDto,
  WorkbenchHelpJobDto,
  WorkbenchHelpStateDto,
  WorkbenchAnotherPassageDto,
  WorkbenchCompareMethodsDto,
  WorkbenchCompareOfferDto,
  WorkbenchRequestHelpInput,
  ReaderRecapDto,
  ReaderRecapEvent,
  ReaderWrapUpDto,
  ReaderWrapUpOfferDto,
  ReaderActivityEvent,
  CueDensity,
  ReaderCueAction,
  ReaderCueActionDto,
  ReaderCueDiscoveryJobDto,
  ReaderCueImpressionInput,
  ReaderCueTapAction,
  ReaderCueTapDto,
  ReaderCuePreferencesDto,
  ReaderInquiryQuestionActionInput,
  ReaderInquiryQuestionDto,
  ReaderIntentRoutingDto,
  ReaderActiveStyle,
  InquirySelfCheck,
  ReaderActiveQuestionDto,
  ReaderActiveQuestionRequestDto,
  ReaderActiveQuestionStatusDto,
  ReaderInquiryQuestionReadDto,
  ReaderInquiryStatusDto,
  ReaderReconnectAnswerDto,
  ReaderReconnectAnswerInput,
  ReaderSetInquiryStatusInput,
  AddSourceInput,
  AddSourceResultDto,
  AiConnectionDto,
  AiUseFallbackDto,
  SourceActionKind,
  SourceActionResultDto,
  AppSnapshot,
  FindPracticeResultDto,
  PracticeCallerDto,
  PracticeRequestDto,
  SourceExerciseImportDto,
  ExerciseCandidatesDto,
  FindExercisesDto,
  FigureBuildResultDto,
  FigurePredictionResultDto,
  FiguresDto,
  SourceToolRunDto,
  AnswerCalibrationReportDto,
  CreateVaultInput,
  CreateVaultResult,
  LearnerProfileDto,
  ProbeRemintResultDto,
  RungVariantRequestDto,
  RungVariantRequestResultDto,
  StartingLevel,
  AttemptResultDto,
  CliCommandResult,
  CommandError,
  ConceptGraphSnapshot,
  ConfirmQuickAddInput,
  EntityProvenance,
  FacetIdentityActionDto,
  FacetRewordDecisionDto,
  FacetMergeResultDto,
  PlanQuickAddInput,
  ProposeFacetMergeInput,
  QuickAddConfirmationDto,
  QuickAddPlanDto,
  QuickAddResultDto,
  SpanViewDto,
  SpanViewInput,
  SubjectRegistryDto,
  FacetMasterySnapshot,
  AttemptTraceDto,
  CapabilityGridResult,
  FacetEvidenceTimelineDto,
  FeedbackBundle,
  FollowupDto,
  FollowupNextDto,
  HypothesisMark,
  HypothesisMarksDto,
  DiagnosisCardDto,
  DiagnosisCardResponse,
  EscalationResponse,
  DiagnosisFeedbackResultDto,
  AttemptTraceEvidenceDto,
  GradingClarificationResultDto,
  AnswerGradingClarificationResultDto,
  UnresolvedCauseSelfReportResponse,
  ElicitingResponseResultDto,
  UnresolvedCauseSelfReportResultDto,
  CausalProbeDeferResultDto,
  CausalProbeOfferResultDto,
  CausalRepairStatusResultDto,
  StartRemediationDto,
  PrimedRetryResultDto,
  GuidedRedoDto,
  GradingProviderResult,
  AnimationRuntimeDto,
  ConceptAnimationDto,
  OpenrouterKeyResult,
  RequestConceptAnimationResult,
  SettingsDto,
  ChatGPTPlanDto,
  TextRecognitionKeyResult,
  TranscriptionKeyResult,
  UpdateAiSettingsInput,
  UpdateIngestSettingsInput,
  UpdateAnimationSettingsInput,
  DetectProviderCapabilitiesInput,
  ProviderCapabilitiesDto,
  UpdateProviderModalitiesInput,
  InspectorEntity,
  KnowledgeMapHistory,
  KnowledgeMapSnapshot,
  PracticeItemDetail,
  HelpStyle,
  HintCancelDto,
  HintDiscriminateAnswerDto,
  HintJobDto,
  HintRequestInput,
  PracticeSubmissionAcknowledgementDto,
  PracticeSubmissionRecoveryDto,
  GetNextProbeItemDto,
  ProbeContractDto,
  ProposalsSnapshot,
  StopProbeResultDto,
  ProbeBlockEndDto,
  QueueInput,
  QueueSnapshot,
  IngestJobDto,
  IngestJobsSnapshot,
  IngestSourceClassification,
  SourceRolesDto,
  StartIngestInput,
  IngestBatchDto,
  IngestBatchesSnapshot,
  RetrySynthesisInput,
  SynthesisCandidateSummary,
  StartImportBatchInput,
  SourceDeletionPlanDto,
  SourceDeletionResultDto,
  SourceLibrarySnapshot,
  SourceOutline,
  SelectionPreviewDto,
  EffectiveOutlineDto,
  SaveUnitSelectionInput,
  UnitSelectionState,
  AcquisitionPreview,
  BuildPlan,
  BuildPlanSelectionInput,
  IngestBudgetsDto,
  StartExtractionRepairInput,
  RuntimeHealth,
  SchedulerExplanationDto,
  SessionEndSummary,
  SessionSnapshot,
  StartSummaryDto,
  DailyPlanDto,
  SomethingElseChosenDto,
  SomethingElseKind,
  SomethingElseOptionsDto,
  TodayHeadlineDto,
  IntentChoice,
  IntentScopeKind,
  IntentViewDto,
  SessionStartInput,
  SqliteExecResult,
  SqliteTableSnapshot,
  SqliteTablesSnapshot,
  VaultFileContent,
  VaultSummary,
  VaultTreeSnapshot,
  SubmitAttemptInput,
  AskTutorQuestionInput,
  TutorAnswerDto,
  LearnerTextGapReversal,
  LearnerTextGapReversalDto,
  LearnerTextGapStatusDto,
  TutorOpeningDto,
  TutorTranscriptInput,
  TutorTranscriptSnapshot,
  TutorSaveNoteResult,
  PromotionIntent,
  PromoteTutorQuestionResult,
  QuestionQueueSnapshot,
  QueueRevisionDto,
  QueueRevisionInput,
  QuestionResolution,
  ResolveQuestionEventResult,
  RetirementReason,
  StartTeachBackInput,
  StartTeachBackResult,
  SubmitTeachBackTurnInput,
  TeachBackTurnResult,
  BeginProbeDialogueResult,
  CalibrationSessionProgressDto,
  CreateGoalInput,
  EndProbeDialogueResult,
  NextProbeDialogueTurnResult,
  RecordProbeDialogueTurnResult,
  CreateGoalResult,
  ExamAnswerResult,
  ExamReportSnapshot,
  ExamSessionSnapshot,
  ExamStatusSnapshot,
  GenerateCommissioningPracticeResult,
  GenerateStarterPracticeResult,
  GoalDto,
  GoalFeasibilityInput,
  GoalFeasibilityResult,
  GoalReportSnapshot,
  GoalSeriesSnapshot,
  GoalsListSnapshot,
  StartCalibrationSessionInput,
  PlacementSelfReportInput,
  PlacementSelfReportResult,
  StartQuickCheckInput,
  SourceSetDto,
  SourceSetsSnapshot,
  SourceCoverageDto,
  CreateStudyMapInput,
  BuildStudyMapInput,
  StudyMapDto,
  AppendResultDto,
  AppendSourceInput,
  MaintenanceFeedSnapshot,
  MeasurementHealthDto,
  ReviewCountsDto,
  MaintenanceNoticeDto,
  SourceConflictDto,
  ResolveConflictInput,
  ExamReadinessReportDto,
  ClaimCandidateDto,
  ForecastTrackRecordDto,
  HypothesisEventDto,
  PresentedClaimDto,
  RemediationDto,
  ReviewLogDto,
  OverconfidenceSnapshot,
  StartOverconfidenceProbeResult,
  ReentrySummarySnapshot,
  DecayPressureSnapshot,
  ProposeGraphEditsInput,
  ProposeGraphEditsResult,
  QueueRestructureRequestInput,
  QueueRestructureRequestResult,
  ResolveEdgeDirectionInput,
  ResolveEdgeDirectionResult,
  FacetDetailDto,
  FacetListDto,
  PreviewKnowledgeMapInput,
  KnowledgeMapPreviewDto,
  PreviewBlueprintReadinessInput,
  BlueprintReadinessPreviewDto,
  ReaderPromptContractDto,
  ReaderAskInput,
  ReaderAnswerDto,
  ReaderAskHistoryDto,
  ReaderGuidePlanDto,
  ReaderMarkProgressResultDto,
  ReaderProgressListDto,
  ReaderAuthorSectionQuestionDto,
  ReaderAuthoredQuestionDto,
  ReaderSourceSearchDto,
  ReaderAnswerMode,
  ReaderDisposition,
  ReaderDispositionResultDto,
  ReaderRenderViewDto,
  ReaderSavedPlaceDto,
  ReaderPdfViewDto,
  ReaderWatchPlanDto,
  ReaderCaptureInput,
  ReaderCaptureReceiptDto,
  ReaderAnnotationResultDto,
  PrintedCropsDto,
  PrintRegionDto,
  AsPrintedViewDto,
  TranscriptionReportDto,
  ReaderInvokePresetInput,
  ReaderPresetReceiptDto,
  ReaderSetModeResultDto,
  ReaderQuestionControlResultDto,
  ReaderRequestRow,
  ReaderAuthorQAInput,
  ReaderAuthoredCardDto,
  ReaderImportExerciseInput,
  ReaderExerciseImportReceiptDto,
  ReaderExerciseImportStatusDto,
  ReaderCoachLintDto,
  ReaderArcDto,
  AdjudicationQueueDto,
  AdjudicationRecordInput,
  AdjudicationRecordResultDto,
  AdjudicationScoreboardDto,
  LessonActivityIntervalDto,
  LessonGoalJobDto,
  LessonPendingInputsDto,
  LessonTurnInput,
  LessonViewDto,
  OpenLessonDto,
  LessonSummaryDto,
  FollowAlongDto,
  VideoChapterDto,
  ChaptersJobDto,
  LessonSuggestionDto,
  LessonSuggestionResponseDto
} from "./dto";
import type {
  DeliverablePathViewDto,
  GoalBandDto,
  GoalChoicesDto,
  GoalLensDto,
  GoalLensInput,
  GoalSectionChoiceDto,
  GoalSectionChoiceInput,
} from "./dto";

// Development aid for verifying the query cache: with
// localStorage.setItem("learnloop.debugRpc", "1") every sidecar command is
// counted and logged, so "returning to a tab issued no RPC" is checkable from
// the devtools console (window.__llRpcCounts). Off in production builds.
function readRpcDebugFlag(): boolean {
  try {
    return localStorage.getItem("learnloop.debugRpc") === "1";
  } catch {
    return false;
  }
}
const RPC_DEBUG = import.meta.env.DEV && readRpcDebugFlag();
const rpcCounts = new Map<string, number>();
if (RPC_DEBUG) {
  (window as unknown as { __llRpcCounts?: Map<string, number> }).__llRpcCounts = rpcCounts;
}

async function call<T>(command: string, args: Record<string, unknown> = {}): Promise<T> {
  try {
    return await send<T>(command, args);
  } catch (error) {
    // Nothing was sent to any model: the one sheet asks, and an OK sends this same request again, once.
    if (isWaitingForOk(error) && (await waitForAiOk())) return send<T>(command, args);
    throw error;
  }
}

async function send<T>(command: string, args: Record<string, unknown>): Promise<T> {
  if (RPC_DEBUG) {
    const count = (rpcCounts.get(command) ?? 0) + 1;
    rpcCounts.set(command, count);
    console.debug(`[rpc ${count}] ${command}`);
  }
  let result: T;
  try {
    result = await invoke<T>(command, args);
  } catch (error) {
    const normalized = normalizeError(error);
    // Plan-first transport T1: an unavailable ChatGPT-plan route may offer
    // OpenRouter; the shell banner asks (nothing is sent until chosen).
    noteFallbackOffer(normalized);
    // Mobile M2a (§6.5): a write this desktop no longer owns; the banner says where it went.
    noteSessionMovedError(normalized);
    throw normalized;
  }
  noteFallbackOffer(result);
  return result;
}

function normalizeError(error: unknown): CommandError {
  if (error && typeof error === "object" && "code" in error && "message" in error) {
    const commandError = error as CommandError;
    const validationErrors = (commandError.details as { errors?: Array<{ type?: string }> } | undefined)?.errors;
    if (commandError.code === "validation_error" && validationErrors?.some((entry) => entry.type === "extra_forbidden")) {
      return {
        ...commandError,
        code: "stale_sidecar_schema",
        message: "The frontend is newer than the running LearnLoop sidecar. Restart the Tauri app to load the updated request schema.",
        retryable: false
      };
    }
    return commandError;
  }
  // Tauri rejects with "Command <name> not found" when the running Rust binary
  // predates a newly added #[tauri::command] (e.g. dev app not restarted after
  // a Rust rebuild). Surface an actionable message instead of the raw string.
  if (typeof error === "string" && /^Command \S+ not found/.test(error)) {
    return {
      code: "stale_app_binary",
      message: `${error}. The running app is older than the frontend — restart the app (npm run dev) to load the new backend commands.`,
      retryable: false
    };
  }
  return {
    code: "internal",
    message: typeof error === "string" ? error : "Tauri command failed.",
    retryable: false
  };
}

// ---------------------------------------------------------------------------
// Cache invalidation after mutations.
//
// A mutation wrapper marks the cached reads it can affect stale once the
// sidecar has acknowledged the change, so every caller (screens, overlays,
// dialogs) keeps the query cache consistent without knowing it exists. Tags
// are coarse on purpose; a missed tag costs a brief stale paint (every mount
// revalidates), never a permanently stale screen.
// ---------------------------------------------------------------------------

/** Reads affected by any attempt, grade, remediation, or claim response. */
const ATTEMPT_TAGS: readonly QueryTag[] = [TAG.queue, TAG.graph, TAG.goals, TAG.review, TAG.maintenance, TAG.errors];
/** Reads affected by ingest/source-set/study-map work. */
const INGEST_TAGS: readonly QueryTag[] = [TAG.sources, TAG.library, TAG.maintenance];
/** Reads affected when a new revision or appended source reshapes the map. */
const REVISION_TAGS: readonly QueryTag[] = [TAG.sources, TAG.graph, TAG.proposals, TAG.registry, TAG.maintenance];

/**
 * Run `onSettled` whether the mutation resolved or rejected, preserving the
 * outcome. A rejected mutation may still have committed (the sidecar's typed
 * `submission_committed`, a timeout the host reports as outcome-unknown), so
 * the reads it touches are refreshed either way — a spurious refetch is cheap,
 * a stale screen after a half-landed write is not.
 */
/** A reading report that set a book's questions going (a finish that queued them or waits for the build, passages
 *  that qualified a topic): the windows saying how that book's questions come along read its card again. */
function afterReadingReport<T extends { enqueuedGeneration?: boolean; waitingForBuild?: boolean; queuedFromReading?: boolean }>(promise: Promise<T>): Promise<T> {
  return promise.then((result) => {
    if (result.enqueuedGeneration || result.waitingForBuild || result.queuedFromReading) notifyBookCardsStale();
    return result;
  });
}

/** An answer recorded: a book's count of questions that can be asked now may have changed. */
function afterAnswer<T>(promise: Promise<T>): Promise<T> {
  return promise.then((result) => {
    notifyBookCardsStale();
    return result;
  });
}

function settled<T>(promise: Promise<T>, onSettled: () => void): Promise<T> {
  return promise.then(
    (result) => {
      onSettled();
      return result;
    },
    (error: unknown) => {
      onSettled();
      throw error;
    }
  );
}

function mutating<T>(tags: readonly QueryTag[], promise: Promise<T>): Promise<T> {
  return settled(promise, () => invalidate({ tags }));
}

/** For operations that can touch arbitrary state (SQL admin, CLI passthrough, vault reload). */
function mutatingAll<T>(promise: Promise<T>): Promise<T> {
  return settled(promise, () => invalidateAll());
}

/** Reader mutations mostly know an annotation/extraction id, not the source: invalidate every per-source reader read. */
function mutatingReader<T>(promise: Promise<T>, extraTags: readonly QueryTag[] = []): Promise<T> {
  return settled(promise, () => {
    invalidate({ tagPrefix: READER_PREFIX });
    if (extraTags.length) invalidate({ tags: extraTags });
  });
}

/** Proposal mutations return the full snapshot: seed the cache with it instead of refetching. */
function afterProposalMutation(
  promise: Promise<ProposalsSnapshot>,
  extraTags: readonly QueryTag[] = []
): Promise<ProposalsSnapshot> {
  return promise.then(
    (snapshot) => {
      setQueryData(["get_proposals"], snapshot, [TAG.proposals]);
      if (extraTags.length) invalidate({ tags: extraTags });
      return snapshot;
    },
    (error: unknown) => {
      invalidate({ tags: [TAG.proposals, ...extraTags] });
      throw error;
    }
  );
}

/**
 * Settings mutations return the full settings payload: refresh the other
 * settings-tagged reads, THEN seed get_settings so the seed is the newest stamp
 * (seeding first would make the invalidation refetch what was just seeded).
 */
function afterSettingsMutation(promise: Promise<SettingsDto>): Promise<SettingsDto> {
  return promise.then(
    (settings) => {
      invalidate({ tags: [TAG.settings] });
      setQueryData(["get_settings"], settings, [TAG.settings]);
      return settings;
    },
    (error: unknown) => {
      invalidate({ tags: [TAG.settings] });
      throw error;
    }
  );
}

export const api = {
  getInboxSummary: () => call<import("./capture").InboxSummary>("get_inbox_summary", { input: {} }),
  listCaptureInbox: (input: { status?: string | null; limit?: number; offset?: number } = {}) =>
    call<{ captures: import("./capture").CaptureDto[] }>("list_capture_inbox", { input }),
  dismissCapture: (captureId: string) => call("dismiss_capture", { input: { captureId } }),
  purgeCapture: (captureId: string) => call<{ capture: import("./capture").CaptureDto }>("purge_capture", { input: { captureId } }),
  getCaptureMedia: (captureId: string) =>
    call<import("./capture").CaptureMediaDto>("get_capture_media", { input: { captureId } }),
  resumeCaptureRoute: (captureId: string) =>
    call<{ route: string; result: unknown }>("resume_capture_route", { input: { captureId } }),
  selectVault: (path?: string | null) => call<VaultSummary | null>("select_vault", { path }),
  loadVault: () => call<AppSnapshot>("load_vault"),
  getReviewCounts: () => call<ReviewCountsDto>("get_review_counts"),
  createVault: (input: CreateVaultInput) => call<CreateVaultResult>("create_vault", { input }),
  getLearnerProfile: () => call<LearnerProfileDto>("get_learner_profile"),
  setLearnerProfile: (input: { startingLevel: StartingLevel; levelNote?: string | null }) =>
    mutating([TAG.settings], call<LearnerProfileDto>("set_learner_profile", { input })),
  getRuntimeHealth: () => call<RuntimeHealth>("get_runtime_health"),
  startSession: (input: SessionStartInput) => mutating([TAG.queue], call<SessionSnapshot>("start_session", { input })),
  // Start reads this under TAG.queue, which start_session invalidates, so the
  // remembered minutes and the streak's "today" state refresh once a session begins.
  getStartSummary: () => call<StartSummaryDto>("get_start_summary"),
  getSession: (sessionId: string) => call<SessionSnapshot>("get_session", { sessionId }),
  // Mobile M2a (§6.5): take a session a phone holds, or give it back. Its checkpoint and id carry over.
  adoptSession: (input: { sessionId: string; expectedGeneration: number }) =>
    mutating([TAG.queue], call<Record<string, unknown>>("adopt_session", { input })),
  clearSessionCheckpoint: (sessionId: string) => call<{ cleared: boolean }>("clear_session_checkpoint", { sessionId }),
  endSession: (sessionId: string) => mutating([TAG.queue], call<SessionEndSummary>("end_session", { sessionId })),
  getTodayQueue: (input: QueueInput) => call<QueueSnapshot>("get_today_queue", { input }),
  getQueueRevision: (input: QueueRevisionInput = {}) => call<QueueRevisionDto>("get_queue_revision", { input }),
  explainPracticeItem: (practiceItemId: string) =>
    call<SchedulerExplanationDto>("explain_practice_item", { practiceItemId }),
  openQueueItem: (practiceItemId: string) => call<PracticeItemDetail>("open_queue_item", { practiceItemId }),
  // `sessionId` marks this as a serve rather than a read: it is what lets the
  // sidecar spend (and bound) the Meas §3.A6 per-session elicitation budget.
  // Omit it for read-only opens — the detail then carries `elicitation: null`.
  getPracticeItem: (
    practiceItemId: string,
    sessionId?: string | null,
    origin?: { proposalId: string; importId: string | null } | null
  ) =>
    call<PracticeItemDetail>("get_practice_item", {
      practiceItemId,
      sessionId: sessionId ?? null,
      // A plan-off pick's proposal: this serve records its delivery (F10).
      ...(origin ? { proposalId: origin.proposalId, sourceExerciseImportId: origin.importId ?? null } : {})
    }),
  getProbeContract: (practiceItemId: string, sessionId?: string) =>
    call<ProbeContractDto>("get_probe_contract", { practiceItemId, sessionId: sessionId ?? null }),
  stopProbeDiagnosing: (practiceItemId: string) =>
    mutating(ATTEMPT_TAGS, call<StopProbeResultDto>("stop_probe_diagnosing", { practiceItemId })),
  /** Ends the check an answer belongs to when the server finds no next question in it; its block end opens the
   *  check's review. Refused (retryable) while a next question exists or is still being decided. Asked again after
   *  the block ended, it returns that block's review read back (`recovered`), settling nothing. */
  endProbeBlockForAnswer: (attemptId: string) =>
    mutating(ATTEMPT_TAGS, call<ProbeBlockEndDto & { version: number; recovered?: boolean }>(
      "end_probe_block_for_answer", { attemptId })),
  getNextProbeItem: (learningObjectId: string, episodeId?: string | null) =>
    call<GetNextProbeItemDto>("get_next_probe_item", episodeId ? { learningObjectId, episodeId } : { learningObjectId }),
  savePracticeDraft: (input: {
    sessionId: string;
    practiceItemId: string;
    answerMd: string;
    hintsUsed: number;
    submissionId: string;
    schedulerCandidateId?: string | null;
    /** mvp-0.13: the draft is being written after "I'm stuck". */
    declaredStuck?: boolean;
    /** Router R2a (review F5): kept with the draft so a resumed draft binds. */
    planPresentationId?: string | null;
    /** Adaptive difficulty AD1 (§11.2): the first-hint progress marker. */
    firstHintProgress?: FirstHintProgress | null;
    /** AD1 fix round 5 (V4): a hint of any kind was seen on this draft. */
    hintSeen?: boolean;
    /** Reader CA1 (Q12): the original page was opened before Submit. */
    pageSeen?: boolean;
    /** Reader CA2 (Codex review F1): *earlier on this question* was opened
     *  on this draft; the submit counts its one hint from the checkpoint. */
    earlierOpened?: boolean;
  }) => call<{ ok: boolean }>("save_practice_draft", { input }),
  /** Adaptive hints H0: telemetry for one authored hint the screen revealed
   *  (fire and forget; never awaited by the screen, and never invalidates). */
  recordHintReveal: (input: {
    sessionId: string;
    practiceItemId: string;
    /** The stable submission key the attempt in progress will submit with:
     *  the row is attached to that submission's attempt and no other. */
    submissionId: string;
    /** 0-based index of the hint shown in the item's list. */
    authoredIndex: number;
    /** The draft it was revealed on (the sidecar keeps only a hash and length). */
    answerMd: string;
    revealedAt: string;
  }) => call<{ version: number; recorded: boolean; reason: string | null; assistId: string | null }>(
    "practice_record_hint_reveal", { input },
  ),
  /** Adaptive hints H2a/H2b: ask for a hint written for the learner's work
   *  (a job: the answer is at once; poll hintJob, whose read that returns the
   *  ready hint shows it). */
  requestHint: (input: HintRequestInput) => call<HintJobDto>("practice_request_hint", { input }),
  hintJob: (jobId: string) => call<HintJobDto>("practice_hint_job", { input: { jobId } }),
  /** Before delivery only: the hint is never shown and counts nothing. */
  cancelHint: (jobId: string) => call<HintCancelDto>("practice_cancel_hint", { input: { jobId } }),
  /** A discriminating question's answer, typed in its own box (never the draft). */
  answerDiscriminating: (input: {
    sessionId: string;
    practiceItemId: string;
    submissionId: string;
    questionAssistId: string;
    answerMd: string;
  }) => call<HintDiscriminateAnswerDto>("practice_answer_discriminating", { input }),
  /** The one stored help-style preference every surface reads ([hints] help_style). */
  setHelpStyle: (helpStyle: HelpStyle) =>
    call<{ version: number; helpStyle: HelpStyle }>("practice_set_help_style", { input: { helpStyle } }),
  recoverPracticeSubmission: (input: {
    sessionId: string;
    practiceItemId: string;
    submissionId: string;
  }) => call<PracticeSubmissionRecoveryDto>("recover_practice_submission", { input }),
  acknowledgePracticeSubmission: (input: {
    sessionId: string;
    practiceItemId: string;
    submissionId: string;
  }) => call<PracticeSubmissionAcknowledgementDto>("acknowledge_practice_submission", { input }),
  submitAttempt: (input: SubmitAttemptInput) => afterAnswer(mutating(ATTEMPT_TAGS, call<AttemptResultDto>("submit_attempt", { input }))),
  skipPracticeItem: (input: { sessionId: string; practiceItemId: string }) =>
    mutating([TAG.queue], call<QueueSnapshot>("skip_practice_item", { input })),
  getFeedback: (attemptId: string) => call<FeedbackBundle>("get_feedback", { attemptId }),
  /** Re-read the bundle without recording another open (the async diagnosis
   *  landed; Slice 1 §11). */
  refreshFeedback: (attemptId: string) =>
    call<FeedbackBundle>("get_feedback", { attemptId, recordOpen: false }),
  /** Slice 1 §11: poll while "pending"; when "done" it carries the card. */
  diagnosisStatus: (attemptId: string) =>
    call<DiagnosisCardDto>("diagnosis_status", { input: { attemptId } }),
  /** Slice 1 §12.2: the card's one optional tap (or a per-citation
   *  "not the same mistake"). Eval-only; never evidence. */
  recordDiagnosisFeedback: (input: {
    attemptId: string;
    diagnosisId: string;
    response: DiagnosisCardResponse | EscalationResponse | "not_same_mistake";
    citedAttemptId?: string | null;
    shownAt?: string | null;
  }) => mutating(ATTEMPT_TAGS, call<DiagnosisFeedbackResultDto>("record_diagnosis_feedback", { input })),
  getAttempt: (attemptId: string) => call<unknown>("get_attempt", { attemptId }),
  // Meas §3.A6/§3.A8 — the two post-grade reads the feedback surface owes the
  // learner: what a volunteered explanation bought, and the one question that
  // can still move a provisional grade.
  getAttemptTraceEvidence: (attemptId: string) =>
    call<AttemptTraceEvidenceDto>("get_attempt_trace_evidence", { attemptId }),
  getGradingClarification: (attemptId: string) =>
    call<GradingClarificationResultDto>("get_grading_clarification", { attemptId }),
  answerGradingClarification: (attemptId: string, answerMd: string) =>
    mutating(ATTEMPT_TAGS, call<AnswerGradingClarificationResultDto>("answer_grading_clarification", {
      input: { attemptId, answerMd }
    })),
  // UX Phase 4 "I think I was right": the learner's one-line reason is kept
  // before the regrade (the grader never sees it); without one, the plain
  // regrade exactly as before.
  // `contestId` (Codex review F7): one key per contest, reused on a retry so
  // the sidecar records and queues it once.
  triggerRegrade: (attemptId: string, learnerReason?: string, contestId?: string) =>
    mutating(
      ATTEMPT_TAGS,
      call<FeedbackBundle>("trigger_regrade", {
        input:
          learnerReason === undefined
            ? { attemptId }
            : { attemptId, learnerReason, ...(contestId ? { contestId } : {}) }
      })
    ),
  /** UX Phase 4 (Codex review F1, round 3): one routine display row for the
   *  full answer on feedback, written before the answer shows and at each
   *  renewal (`screens/feedback/answerExposure.ts`). The response says what
   *  the ledger holds: its stamp, and whether a retry of the same display id
   *  found it; a write that failed is an error (`display_not_recorded`). */
  recordAnswerDisplay: (attemptId: string, displayId: string) =>
    call<{ recorded: boolean; alreadyRecorded?: boolean; recordedAt?: string }>("record_answer_display", {
      input: { attemptId, displayId }
    }),
  /** UX Phase 4 (Codex review F1): freeze the whole trace before the plain
   *  self-grade shows a full answer. Resolve before showing it. */
  recordSelfGradeDisclosure: (input: {
    sessionId: string;
    practiceItemId: string;
    submissionId: string;
    answerMd: string;
    explanationMd: string | null;
    /** Round 3 F1: one display of the key for the draft already frozen (the
     *  screen writes one before the key shows and at each renewal). */
    displayId?: string;
  }) =>
    call<{ frozen: boolean; recorded?: boolean; alreadyRecorded?: boolean; recordedAt?: string }>(
      "record_self_grade_disclosure",
      { input }
    ),
  addErrorEvent: (attemptId: string, errorType: string, severity = 0.5) =>
    mutating([TAG.review, TAG.maintenance, TAG.errors], call<FeedbackBundle>("add_error_event", { input: { attemptId, errorType, severity } })),
  // A forced follow-up queues a diagnostic item ahead of the rest, so Today's
  // queue (and feedback's auto-advance, which reads the same entry) is stale.
  triggerFollowup: (attemptId: string) =>
    mutating([TAG.queue], call<FeedbackBundle>("trigger_followup", { input: { attemptId } })),
  // FG1 §6: the workflow's read, Next, and the two ways out of a hold.
  followupStatus: (attemptId: string) =>
    call<{ enabled: false } | ({ enabled: true } & FollowupDto)>("followup_status", { input: { attemptId } }),
  followupNext: (attemptId: string) =>
    mutating([TAG.queue], call<FollowupNextDto>("followup_next", { input: { attemptId } })),
  followupContinueWithout: (attemptId: string) =>
    mutating([TAG.queue], call<{ continued: boolean }>("followup_continue_without", { input: { attemptId } })),
  followupShowAnyway: (attemptId: string) =>
    call<{ released: boolean }>("followup_show_anyway", { input: { attemptId } }),
  // FG1c §7: the client's display event for a list of causes, and one optional mark. Neither is a
  // queue write: Next never waits on them.
  recordHypothesisExposure: (input: { attemptId: string; surface: string; hypothesisVersionIds: string[]; shownAt: string }) =>
    call<{ recorded: boolean }>("record_hypothesis_exposure", { input }),
  recordHypothesisMark: (input: {
    attemptId: string;
    mark: HypothesisMark | "none_of_these" | "cleared";
    hypothesisVersionId?: string | null;
    freeText?: string | null;
    surface: string;
  }) => call<{ recorded: boolean; marks: HypothesisMarksDto | null }>("record_hypothesis_mark", { input }),
  rateFollowup: (attemptId: string, useful: boolean) =>
    call<FeedbackBundle>("rate_followup", { input: { attemptId, useful } }),
  reportUnresolvedCause: (input: {
    factorId: string;
    response: UnresolvedCauseSelfReportResponse;
    candidateIndex?: number | null;
  }) =>
    mutating(ATTEMPT_TAGS, call<UnresolvedCauseSelfReportResultDto>("report_unresolved_cause", {
      input: { ...input, candidateIndex: input.candidateIndex ?? null }
    })),
  /**
   * The learner's unaided answer to an eliciting repair suggestion's question.
   * `suggestionIndex` indexes `feedback.repairSuggestions`.
   */
  submitElicitingResponse: (input: {
    attemptId: string;
    suggestionIndex: number;
    responseMd: string;
  }) => mutating(ATTEMPT_TAGS, call<ElicitingResponseResultDto>("submit_eliciting_response", { input })),
  contestCausalDiagnosis: (
    attemptId: string,
    response: Exclude<UnresolvedCauseSelfReportResponse, "believed_candidate">,
  ) =>
    mutating(ATTEMPT_TAGS, call<UnresolvedCauseSelfReportResultDto>("contest_causal_diagnosis", {
      input: { attemptId, response }
    })),
  // ── P2 causal repair orchestration (spec_causal_attribution_v1 §6) ────────
  // One orchestration service behind four RPCs. `causalRepairStatus` is a pure
  // read (it records the decision receipt but mints no remediation episode);
  // the three action calls are the learner offer.
  // `scope` names the factor the screen shows: its `factorId` once a status has named it, else
  // the `attemptId` the feedback is for. A cause can sit in two open factors; without it the oldest is read.
  causalRepairStatus: (
    misconceptionId: string,
    sessionId?: string | null,
    scope?: { factorId?: string | null; attemptId?: string | null },
  ) =>
    call<CausalRepairStatusResultDto>("causal_repair_status", {
      input: {
        misconceptionId,
        sessionId: sessionId ?? null,
        factorId: scope?.factorId ?? null,
        attemptId: scope?.attemptId ?? null
      }
    }),
  /** "Take the quick check" — enter the factor-aware episode and pin the probe. */
  causalProbeOfferAction: (input: {
    factorId: string;
    misconceptionId?: string | null;
    sessionId?: string | null;
    decisionReceiptId?: string | null;
  }) =>
    mutating(ATTEMPT_TAGS, call<CausalProbeOfferResultDto>("causal_probe_offer_action", {
      input: {
        factorId: input.factorId,
        misconceptionId: input.misconceptionId ?? null,
        sessionId: input.sessionId ?? null,
        decisionReceiptId: input.decisionReceiptId ?? null
      }
    })),
  /** "Not now" — persists the decline so the next attempt does not re-offer.
   *  The factor stays divergent; only the offer is withdrawn. */
  causalProbeDefer: (input: {
    factorId: string;
    misconceptionId?: string | null;
    sessionId?: string | null;
  }) =>
    mutating(ATTEMPT_TAGS, call<CausalProbeDeferResultDto>("causal_probe_defer", {
      input: {
        factorId: input.factorId,
        misconceptionId: input.misconceptionId ?? null,
        sessionId: input.sessionId ?? null
      }
    })),
  /** "Teach me now" — explicit learner authorisation to repair under ambiguity. */
  causalTeachMeNow: (input: {
    factorId: string;
    misconceptionId: string;
    sessionId?: string | null;
  }) =>
    mutating(ATTEMPT_TAGS, call<CausalRepairStatusResultDto>("causal_teach_me_now", {
      input: {
        factorId: input.factorId,
        misconceptionId: input.misconceptionId,
        sessionId: input.sessionId ?? null
      }
    })),
  startPrimedRetry: (attemptId: string) =>
    mutating([TAG.queue], call<PrimedRetryResultDto>("start_primed_retry", { input: { attemptId } })),
  startGuidedRedo: (attemptId: string) =>
    mutating([TAG.queue], call<GuidedRedoDto>("start_guided_redo", { input: { attemptId } })),
  inspectEntity: (id: string) => call<InspectorEntity>("inspect_entity", { id }),
  getConceptGraph: () => call<ConceptGraphSnapshot>("get_concept_graph"),
  getVaultTree: () => call<VaultTreeSnapshot>("get_vault_tree"),
  classifyIngestSource: (source: string) =>
    call<IngestSourceClassification>("classify_ingest_source", { input: { source } }),
  getSourceRoles: () => call<SourceRolesDto>("get_source_roles"),
  startIngest: (input: StartIngestInput) => mutating(INGEST_TAGS, call<IngestJobDto>("start_ingest", { input })),
  getIngestJob: (jobId: string) => call<IngestJobDto>("get_ingest_job", { jobId }),
  getIngestJobs: () => call<IngestJobsSnapshot>("get_ingest_jobs"),
  cancelIngest: (jobId: string) => mutating(INGEST_TAGS, call<IngestJobDto>("cancel_ingest", { jobId })),
  startImportBatch: (input: StartImportBatchInput) => mutating(INGEST_TAGS, call<IngestBatchDto>("start_import_batch", { input })),
  getIngestBatch: (batchId: string) => call<IngestBatchDto>("get_ingest_batch", { batchId }),
  listIngestBatches: (limit = 30) => call<IngestBatchesSnapshot>("list_ingest_batches", { input: { limit } }),
  cancelIngestBatch: (batchId: string) => mutating(INGEST_TAGS, call<IngestBatchDto>("cancel_ingest_batch", { batchId })),
  resumeIngestBatch: (batchId: string) => mutating(INGEST_TAGS, call<IngestBatchDto>("resume_ingest_batch", { batchId })),
  retrySynthesis: (input: RetrySynthesisInput) =>
    mutating(INGEST_TAGS, call<IngestBatchDto>("retry_synthesis", { input })),
  getSynthesisCandidate: (batchId: string) =>
    call<SynthesisCandidateSummary>("get_synthesis_candidate", { batchId }),
  getSourceLibrary: () => call<SourceLibrarySnapshot>("get_source_library"),
  // UX Phase 1 (docs/specs/ux_learnloop_v1.md §6): one Add for any source,
  // the book card's one action, and connect-once / consent-once.
  addSource: (input: AddSourceInput) =>
    mutating([...INGEST_TAGS, TAG.vault], call<AddSourceResultDto>("add_source", { input })),
  sourceAction: (input: {
    sourceId?: string | null;
    batchId?: string | null;
    action: SourceActionKind;
    confirmed?: boolean;
    confirmedExtractionId?: string | null;
    confirmedProposalHash?: string | null;
  }) =>
    mutating([...INGEST_TAGS, TAG.vault, TAG.queue, TAG.graph, TAG.proposals], call<SourceActionResultDto>("source_action", { input })),
  getAiConnection: () => call<AiConnectionDto>("get_ai_connection", { input: {} }),
  connectAi: (input: { provider: "chatgpt" | "openrouter" | "current"; model?: string | null }) =>
    mutating([TAG.settings, ...INGEST_TAGS], call<AiConnectionDto>("connect_ai", { input })),
  // Read-only impact report; `delete_source` is the destructive half and
  // re-checks the same blockers, so the preview is advisory, not a token.
  previewSourceDeletion: (sourceId: string) =>
    call<{ version: number; plan: SourceDeletionPlanDto }>("preview_source_deletion", { sourceId }),
  deleteSource: (sourceId: string) =>
    mutatingReader(
      call<{ version: number; deleted: SourceDeletionResultDto }>("delete_source", { sourceId }),
      INGEST_TAGS
    ),
  getSourceOutline: (extractionRef: string) =>
    call<SourceOutline>("get_source_outline", { extractionRef }),
  getSelectionPreview: (extractionRef: string, selectedUnitIds?: string[] | null) =>
    call<SelectionPreviewDto>("get_selection_preview", {
      input: { extractionRef, selectedUnitIds: selectedUnitIds ?? null }
    }),
  getEffectiveOutline: (extractionRef: string, boundaryOverrides: Record<string, unknown>[]) =>
    call<EffectiveOutlineDto>("get_effective_outline", { input: { extractionRef, boundaryOverrides } }),
  saveUnitSelection: (input: SaveUnitSelectionInput) =>
    mutating(INGEST_TAGS, call<{ version: number } & UnitSelectionState & { extractionId: string }>("save_unit_selection", { input })),
  getAcquisitionPreview: (inputs: string[]) =>
    call<AcquisitionPreview>("get_acquisition_preview", { input: { inputs } }),
  // `budgetOverrides` makes the plan chart the per-run ceilings the learner set
  // on the plan screen rather than the vault's [ingest.budgets] defaults.
  getBuildPlan: (
    selections: BuildPlanSelectionInput[],
    subjectId?: string | null,
    budgetOverrides?: Partial<IngestBudgetsDto>
  ) =>
    call<BuildPlan>("get_build_plan", {
      input: { selections, subjectId: subjectId ?? null, budgetOverrides: budgetOverrides ?? {} }
    }),
  startExtractionRepair: (input: StartExtractionRepairInput) =>
    mutatingReader(call<IngestBatchDto>("start_extraction_repair", { input }), INGEST_TAGS),
  listSourceSets: () => call<SourceSetsSnapshot>("list_source_sets"),
  getSourceSet: (sourceSetId: string) =>
    call<{ version: number; sourceSet: SourceSetDto }>("get_source_set", { sourceSetId }),
  upsertSourceSet: (input: SourceSetDto) =>
    mutating(INGEST_TAGS, call<{ version: number; sourceSet: SourceSetDto }>("upsert_source_set", { input })),
  getSourceCoverage: (sourceSetId: string) =>
    call<{ version: number; coverage: SourceCoverageDto }>("get_source_coverage", { sourceSetId }),
  createStudyMap: (input: CreateStudyMapInput) =>
    mutating(INGEST_TAGS, call<{ version: number; studyMap: StudyMapDto }>("create_study_map", { input })),
  // Enqueue a collection's study-map build as a durable Activity batch (inventory
  // members → bootstrap_synthesis). The multi-member, in-app counterpart to Quick
  // add's confirm step; returns the batch view (IngestBatchDto).
  buildStudyMap: (input: BuildStudyMapInput) => mutating(INGEST_TAGS, call<IngestBatchDto>("build_study_map", { input })),
  // ING M7 — Update study map (§10), maintenance feed (§11), exam readiness (§15).
  appendSource: (input: AppendSourceInput) =>
    mutatingReader(call<{ version: number; append: AppendResultDto }>("append_source", { input }), REVISION_TAGS),
  getMaintenanceFeed: (subjectId?: string | null) =>
    call<MaintenanceFeedSnapshot>("maintenance_feed", { input: { subjectId: subjectId ?? null } }),
  getMeasurementHealth: () => call<MeasurementHealthDto>("get_measurement_health"),
  // Enqueue-and-return: the generation runs on the sidecar's job worker, so this
  // resolves in milliseconds and the caller watches the batch, not this promise.
  generateCommissioningPractice: (input?: {
    learningObjectIds?: string[];
    limit?: number | null;
    reason?: string | null;
  }) =>
    mutating([TAG.queue], call<GenerateCommissioningPracticeResult>("generate_commissioning_practice", {
      input: {
        learningObjectIds: input?.learningObjectIds ?? [],
        limit: input?.limit ?? null,
        reason: input?.reason ?? null
      }
    })),
  scheduleCertificationColdProbes: (learningObjectId?: string | null) =>
    mutating([TAG.queue, TAG.goals, TAG.maintenance], call<{ version: number; schedule: Record<string, unknown> }>(
      "schedule_certification_cold_probes",
      { input: { learningObjectId: learningObjectId ?? null } },
    )),
  transitionCausalProbeCandidate: (input: {
    candidateId: string;
    toStatus: string;
    reviewer?: string | null;
    reason?: string | null;
  }) =>
    mutating([TAG.maintenance], call<{ version: number; candidate: Record<string, unknown> }>(
      "transition_causal_probe_candidate",
      { input: { ...input, reviewer: input.reviewer ?? null, reason: input.reason ?? null } },
    )),
  applyIntegrationBackfill: () =>
    mutatingAll(call<{
      version: number;
      applied: Record<string, unknown>;
      integrationBackfill: MeasurementHealthDto["integrationBackfill"];
    }>("apply_integration_backfill", { input: { confirm: true } })),
  maintenanceNoticeAction: (noticeId: string, action: "dismiss" | "snooze", snoozedUntil?: string | null) =>
    mutating([TAG.maintenance], call<{ version: number; notice: MaintenanceNoticeDto | null }>("maintenance_notice_action", {
      input: { noticeId, action, snoozedUntil: snoozedUntil ?? null }
    })),
  listSourceConflicts: (status = "open") =>
    call<{ version: number; conflicts: SourceConflictDto[] }>("list_source_conflicts", { input: { status } }),
  resolveSourceConflict: (input: ResolveConflictInput) =>
    mutating([TAG.maintenance], call<{ version: number; conflict: SourceConflictDto }>("resolve_source_conflict", { input })),
  // K3.5: the feed's action on an outstanding proposal apply. "complete" finishes a
  // pending one; "keep_files" sets a conflicted one aside (files kept as they are).
  resolveApplyIntent: (intentId: string, resolution: "complete" | "keep_files") =>
    mutating(
      [TAG.maintenance, TAG.graph, TAG.library, TAG.registry, TAG.queue, TAG.sources],
      call<{
        version: number;
        intent: { id: string; status: string; proposedPatchId: string; paths: string[] };
      }>("resolve_apply_intent", { input: { intentId, resolution } })
    ),
  getExamReadiness: (subjectId?: string | null) =>
    call<{ version: number; report: ExamReadinessReportDto }>("exam_readiness", {
      input: { subjectId: subjectId ?? null }
    }),
  planQuickAdd: (input: PlanQuickAddInput) =>
    call<{ version: number; plan: QuickAddPlanDto }>("plan_quick_add", { input }),
  confirmQuickAdd: (input: ConfirmQuickAddInput) =>
    mutating(INGEST_TAGS, call<{ version: number; quickAdd: QuickAddResultDto; batch: IngestBatchDto; confirmation: QuickAddConfirmationDto }>(
      "confirm_quick_add",
      { input },
    )),
  getSpanView: (input: SpanViewInput) =>
    call<{ version: number; spanView: SpanViewDto }>("get_span_view", { input }),
  // Facet identity (handoff §4): a run's merges/absorbs and the one-tap undo.
  listFacetIdentityActions: (runId?: string | null) =>
    call<{ version: number; actions: FacetIdentityActionDto[] }>("list_facet_identity_actions", {
      input: { runId: runId ?? null }
    }),
  undoFacetIdentityAction: (actionId: string) =>
    mutatingAll(call<{ version: number; status: string; action: FacetIdentityActionDto | null }>(
      "undo_facet_identity_action",
      { input: { actionId } },
    )),
  // A reword with no explanatory source behind it waits for the owner's one
  // tap: confirm (applies as the owner's edit, with an undo) or keep.
  decideFacetReword: (actionId: string, decision: "confirm" | "keep") =>
    mutatingAll(call<FacetRewordDecisionDto>("decide_facet_reword", { input: { actionId, decision } })),
  getSubjectRegistry: (subjectId: string) =>
    call<SubjectRegistryDto>("get_subject_registry", { input: { subjectId } }),
  // The owner's merge applies live (facet locks were removed) with the same
  // one-tap undo as a judge's merge (undoFacetIdentityAction).
  proposeFacetMerge: (input: ProposeFacetMergeInput) =>
    mutatingAll(call<{ version: number } & FacetMergeResultDto>("propose_facet_merge", { input })),
  readVaultFile: (path: string) => call<VaultFileContent>("read_vault_file", { path }),
  writeVaultFile: (path: string, body: string) => mutating([TAG.library], call<VaultFileContent>("write_vault_file", { path, body })),
  createVaultFile: (path: string, body = "") =>
    mutating([TAG.library], call<VaultFileContent>("create_vault_file", { input: { path, body } })),
  sqliteTables: (path: string) => call<SqliteTablesSnapshot>("sqlite_tables", { input: { path } }),
  sqliteTable: (path: string, table: string, limit = 200, offset = 0) =>
    call<SqliteTableSnapshot>("sqlite_table", { input: { path, table, limit, offset } }),
  sqliteExec: (path: string, sql: string) => mutatingAll(call<SqliteExecResult>("sqlite_exec", { input: { path, sql } })),
  sqliteUpdateCell: (path: string, table: string, rowid: number, column: string, value: string | null) =>
    mutatingAll(call<{ version: number; ok: boolean }>("sqlite_update_cell", { input: { path, table, rowid, column, value } })),
  sqliteInsertRow: (path: string, table: string) =>
    mutatingAll(call<{ version: number; rowid: number | null }>("sqlite_insert_row", { input: { path, table } })),
  sqliteDeleteRow: (path: string, table: string, rowid: number) =>
    mutatingAll(call<{ version: number; ok: boolean }>("sqlite_delete_row", { input: { path, table, rowid } })),
  getProposals: () => call<ProposalsSnapshot>("get_proposals"),
  getEntityProvenance: (entityType: string, entityId: string) =>
    call<EntityProvenance>("get_entity_provenance", { entityType, entityId }),
  acceptProposalItems: (patchId: string, itemIds?: string[] | null) =>
    afterProposalMutation(call<ProposalsSnapshot>("accept_proposal_items", { input: { patchId, itemIds: itemIds ?? null } }), [TAG.graph, TAG.library, TAG.registry, TAG.queue, TAG.sources, TAG.maintenance]),
  rejectProposalItems: (patchId: string, itemIds?: string[] | null) =>
    afterProposalMutation(call<ProposalsSnapshot>("reject_proposal_items", { input: { patchId, itemIds: itemIds ?? null } })),
  resetProposalItems: (patchId: string, itemIds?: string[] | null) =>
    afterProposalMutation(call<ProposalsSnapshot>("reset_proposal_items", { input: { patchId, itemIds: itemIds ?? null } })),
  editProposalItem: (patchId: string, itemId: string, payloadJson: string) =>
    afterProposalMutation(call<ProposalsSnapshot>("edit_proposal_item", { input: { patchId, itemId, payloadJson } })),
  refreshProposalItemValidation: (patchId: string, itemId: string) =>
    afterProposalMutation(call<ProposalsSnapshot>("refresh_proposal_item_validation", { input: { patchId, itemId } })),
  deleteProposalItem: (patchId: string, itemId: string) =>
    afterProposalMutation(call<ProposalsSnapshot>("delete_proposal_item", { input: { patchId, itemId } })),
  runCliCommand: (argv: string[]) => mutatingAll(call<CliCommandResult>("run_cli_command", { input: { argv } })),
  addNote: (input: {
    subjectId: string;
    noteId: string;
    title: string;
    body: string;
    relatedLos?: string[];
  }) =>
    mutating([TAG.library], call<CliCommandResult>("run_cli_command", {
      input: {
        argv: [
          "add-note",
          input.subjectId,
          input.noteId,
          input.title,
          "--body",
          input.body,
          "--source-type",
          "learner_note",
          ...(input.relatedLos && input.relatedLos.length > 0
            ? ["--related-los", input.relatedLos.join(",")]
            : [])
        ]
      }
    })),
  getFacetMastery: () => call<FacetMasterySnapshot>("get_facet_mastery"),
  // KM3b §9.6 provenance UI.
  getAttemptTrace: (attemptId: string) => call<AttemptTraceDto>("get_attempt_trace", { attemptId }),
  getCapabilityGrid: (learningObjectId: string) =>
    call<CapabilityGridResult>("get_capability_grid", { learningObjectId }),
  getFacetEvidenceTimeline: (facetId: string) =>
    call<FacetEvidenceTimelineDto>("get_facet_evidence_timeline", { facetId }),
  getKnowledgeMap: () => call<KnowledgeMapSnapshot>("get_knowledge_map"),
  // Graph / knowledge-map editor (spec §8/§12). One write path: edits compile to
  // items in the existing proposals machinery.
  proposeGraphEdits: (input: ProposeGraphEditsInput) =>
    mutating([TAG.proposals], call<ProposeGraphEditsResult>("propose_graph_edits", { input })),
  queueRestructureRequest: (input: QueueRestructureRequestInput) =>
    mutating([TAG.proposals], call<QueueRestructureRequestResult>("queue_restructure_request", { input })),
  resolveEdgeDirection: (input: ResolveEdgeDirectionInput) =>
    mutating([TAG.graph, TAG.maintenance], call<ResolveEdgeDirectionResult>("resolve_edge_direction", { input })),
  getFacetDetail: (facetId: string) => call<FacetDetailDto>("get_facet_detail", { facetId }),
  listFacets: () => call<FacetListDto>("list_facets"),
  previewKnowledgeMap: (input: PreviewKnowledgeMapInput) =>
    call<KnowledgeMapPreviewDto>("preview_knowledge_map", { input }),
  previewBlueprintReadiness: (input: PreviewBlueprintReadinessInput) =>
    call<BlueprintReadinessPreviewDto>("preview_blueprint_readiness", { input }),
  getKnowledgeMapHistory: () => call<KnowledgeMapHistory>("get_knowledge_map_history"),
  setGradingProvider: (provider: string) =>
    mutating([TAG.settings], call<GradingProviderResult>("set_grading_provider", { provider })),
  getSettings: () => call<SettingsDto>("get_settings"),
  updateAiSettings: (input: UpdateAiSettingsInput) =>
    afterSettingsMutation(call<SettingsDto>("update_ai_settings", { input })),
  setOpenrouterApiKey: (apiKey: string) =>
    mutating([TAG.settings], call<OpenrouterKeyResult>("set_openrouter_api_key", { apiKey })),
  chatgptPlanStatus: () => call<ChatGPTPlanDto>("chatgpt_plan_status", { input: {} }),
  // Plan-first transport T1 (redesign D): the learner's "Use OpenRouter instead"
  // answers one offer (its id): the action that asked uses OpenRouter for this
  // session (stop: every grant on this vault ends).
  aiUseFallback: (input: { provider: "openrouter"; offerId?: string; stop?: boolean }) =>
    mutating([TAG.settings], call<AiUseFallbackDto>("ai_use_fallback", { input })),
  chatgptPlanSigninStart: (input: { consent?: boolean; newAccount?: boolean } = {}) =>
    mutating([TAG.settings], call<ChatGPTPlanDto>("chatgpt_plan_signin_start", { input })),
  chatgptPlanSigninCancel: () =>
    mutating([TAG.settings], call<ChatGPTPlanDto>("chatgpt_plan_signin_cancel", { input: {} })),
  chatgptPlanSignout: () => mutating([TAG.settings], call<ChatGPTPlanDto>("chatgpt_plan_signout", { input: {} })),
  chatgptPlanAcknowledgeWelcome: () =>
    mutating([TAG.settings], call<ChatGPTPlanDto>("chatgpt_plan_acknowledge_welcome", { input: {} })),
  chatgptPlanResume: () => mutating([TAG.settings], call<ChatGPTPlanDto>("chatgpt_plan_resume", { input: {} })),
  updateIngestSettings: (input: UpdateIngestSettingsInput) =>
    afterSettingsMutation(call<SettingsDto>("update_ingest_settings", { input })),
  detectProviderCapabilities: (input: DetectProviderCapabilitiesInput) =>
    call<ProviderCapabilitiesDto>("detect_provider_capabilities", { input }),
  updateProviderModalities: (input: UpdateProviderModalitiesInput) =>
    afterSettingsMutation(call<SettingsDto>("update_provider_modalities", { input })),
  setTranscriptionApiKey: (apiKey: string) =>
    mutating([TAG.settings], call<TranscriptionKeyResult>("set_transcription_api_key", { apiKey })),
  setTextRecognitionApiKey: (apiKey: string) =>
    mutating([TAG.settings], call<TextRecognitionKeyResult>("set_text_recognition_api_key", { apiKey })),
  updateAnimationSettings: (input: UpdateAnimationSettingsInput) =>
    afterSettingsMutation(call<SettingsDto>("update_animation_settings", { input })),
  getAnimationRuntime: () => call<AnimationRuntimeDto>("get_animation_runtime"),
  requestConceptAnimation: (input: { conceptId: string; learningObjectId?: string | null; consent: boolean }) =>
    call<RequestConceptAnimationResult>("request_concept_animation", { input }),
  getConceptAnimationStatus: (animationId: string) =>
    call<ConceptAnimationDto>("get_concept_animation_status", { animationId }),
  listConceptAnimations: (conceptId: string) =>
    call<{ animations: ConceptAnimationDto[] }>("list_concept_animations", { conceptId }),
  /** RO0 row 3: Ask's availability changed on the item shown (an impression event; the same state writes nothing). */
  recordAskAvailability: (input: { sessionId?: string | null; practiceItemId: string; available: boolean; reason?: string }) =>
    call<{ version: number; recorded: boolean }>("record_ask_availability", { input }),
  /** IH1: a lesson offer's card or page rendered (one `offer_shown` event a block and surface; never queue-invalidating). */
  recordOfferShown: (input: { blockId: string; surface: "today" | "offer_page"; sessionId?: string | null }) =>
    call<{ version: number; recorded: boolean }>("record_offer_shown", { input }),
  /** Router objective RO4: one decision's trace in plain words (the why's "how was this chosen?"). */
  routerObjectiveExplain: (decisionId: string) =>
    call<{ version: number; available: boolean; decisionId?: string; lines: string[] }>("router_objective_explain", {
      input: { decisionId }
    }),
  askTutorQuestion: (input: AskTutorQuestionInput) =>
    call<TutorAnswerDto>("ask_tutor_question", { input }),
  getLearnerTextGap: (input: { sourceKind?: string; sourceId: string }) =>
    call<LearnerTextGapStatusDto>("get_learner_text_gap", { input }),
  reverseLearnerTextGap: (input: { gapId: string; reversal: LearnerTextGapReversal }) =>
    call<LearnerTextGapReversalDto>("reverse_learner_text_gap", { input }),
  previewTutorOpening: (input: { practiceItemId: string; sessionId?: string }) =>
    call<TutorOpeningDto>("preview_tutor_opening", { input }),
  rateTutorAnswer: (eventId: string, useful: boolean) =>
    call<{ ok: boolean }>("rate_tutor_answer", { input: { eventId, useful } }),
  saveTutorAnswerNote: (eventId: string, subjectId?: string) =>
    call<TutorSaveNoteResult>("save_tutor_answer_note", {
      input: { eventId, ...(subjectId ? { subjectId } : {}) }
    }),
  getTutorTranscript: (input: TutorTranscriptInput) =>
    call<TutorTranscriptSnapshot>("get_tutor_transcript", { input }),
  promoteTutorQuestion: (
    eventId: string,
    intent: PromotionIntent,
    options?: { subjectId?: string; learningObjectId?: string }
  ) =>
    mutating([TAG.queue], call<PromoteTutorQuestionResult>("promote_tutor_question", {
      input: {
        eventId,
        intent,
        ...(options?.subjectId ? { subjectId: options.subjectId } : {}),
        ...(options?.learningObjectId
          ? { learningObjectId: options.learningObjectId }
          : {})
      }
    })),
  listQuestionQueue: (input?: { resolution?: string | null; limit?: number | null }) =>
    call<QuestionQueueSnapshot>("list_question_queue", { input: input ?? {} }),
  // clientIdempotencyKey: one per sheet, reused on a retry (the same key returns the same item and makes no second).
  authorPracticeItem: (input: { blockIds?: string[]; captureId?: string; learningObjectId: string; prompt: string; expectedAnswer: string; practiceMode?: string; hints?: string[]; clientIdempotencyKey?: string }) =>
    mutating([TAG.queue], call<{ practiceItemId: string }>("author_practice_item", { input })),
  // Learner-initiated re-runging: request an easier/harder sibling variant of
  // an item. Records the evidence package synchronously, authors async.
  requestRungVariant: (input: { practiceItemId: string; direction: "easier" | "harder"; sessionId?: string | null }) =>
    mutating([TAG.queue], call<RungVariantRequestResultDto>("request_rung_variant", { input })),
  getRungVariantStatus: (input: { requestId: string }) =>
    call<{ request: RungVariantRequestDto }>("get_rung_variant_status", { input }),
  // Keep an administered diagnostic probe as an ordinary practice item: a new
  // item is minted (mechanical copy, shared surface group); the probe stays
  // single-use/retired. Idempotent server-side ("already_reminted").
  remintDiagnosticProbe: (input: { attemptId: string }) =>
    mutating([TAG.queue], call<ProbeRemintResultDto>("remint_diagnostic_probe", { input })),
  editPracticeItem: (input: { practiceItemId: string; prompt?: string; expectedAnswer?: string; hints?: string[]; reason?: string }) =>
    mutating([TAG.queue], call<{ practiceItemId: string; changed: string[] }>("edit_practice_item", { input })),
  retirePracticeItem: (input: { practiceItemId: string; reason: RetirementReason; note?: string }) =>
    mutating([TAG.queue, TAG.graph, TAG.library], call<{ practiceItemId: string; status: string; queueRevision: number }>("retire_practice_item", { input })),
  splitPracticeItem: (input: { practiceItemId: string; parts: Array<{ prompt: string; expectedAnswer: string }>; reason?: string }) =>
    mutating([TAG.queue], call<{ practiceItemId: string; created: string[] }>("split_practice_item", { input })),
  resolveQuestionEvent: (eventId: string, resolution: QuestionResolution) =>
    mutating([TAG.queue], call<ResolveQuestionEventResult>("resolve_question_event", { input: { eventId, resolution } })),
  requestTeachBack: (input: { learningObjectId?: string; practiceItemId?: string }) =>
    mutating([TAG.queue], call<{ version: number; practiceItemId: string; created: boolean }>("request_teach_back", { input })),
  startTeachBack: (input: StartTeachBackInput) =>
    call<StartTeachBackResult>("start_teach_back", { input }),
  submitTeachBackTurn: (input: SubmitTeachBackTurnInput) =>
    mutating(ATTEMPT_TAGS, call<TeachBackTurnResult>("submit_teach_back_turn", { input })),
  goalsList: () => call<GoalsListSnapshot>("goals_list"),
  getGoalReport: (goalId: string) => call<GoalReportSnapshot>("get_goal_report", { goalId }),
  getGoalReportSeries: (goalId: string, opts?: { intervalDays?: number; maxPoints?: number }) =>
    call<GoalSeriesSnapshot>("get_goal_report_series", { input: { goalId, ...(opts ?? {}) } }),
  goalFeasibility: (input: GoalFeasibilityInput) =>
    call<GoalFeasibilityResult>("goal_feasibility", { input }),
  getOverconfidenceList: (goalId: string) =>
    call<OverconfidenceSnapshot>("get_overconfidence_list", { goalId }),
  startOverconfidenceProbe: (learningObjectId: string, facetId?: string | null) =>
    mutating([TAG.queue, TAG.graph], call<StartOverconfidenceProbeResult>("start_overconfidence_probe", {
      input: { learningObjectId, facetId: facetId ?? null }
    })),
  getReentrySummary: (goalId?: string | null) =>
    call<ReentrySummarySnapshot>("get_reentry_summary", { input: { goalId: goalId ?? null } }),
  getDecayPressure: (goalId?: string | null) =>
    call<DecayPressureSnapshot>("get_decay_pressure", { input: { goalId: goalId ?? null } }),
  createGoal: (input: CreateGoalInput) => mutating([TAG.goals, TAG.queue], call<CreateGoalResult>("create_goal", { input })),
  // Authors practice for named learning objects with the completed-probe gate
  // waived — the only expansion path that works from zero items.
  generateStarterPractice: (learningObjectIds: string[], reason?: string) =>
    mutating([TAG.queue], call<GenerateStarterPracticeResult>("generate_starter_practice", {
      input: { learningObjectIds, reason: reason ?? null }
    })),
  updateGoalStatus: (goalId: string, status: GoalDto["status"]) =>
    mutating([TAG.goals, TAG.queue], call<CreateGoalResult>("update_goal_status", { input: { goalId, status } })),
  updateGoalIntent: (goalId: string, intentSentence: string | null) =>
    mutating([TAG.goals, TAG.queue], call<CreateGoalResult>("update_goal_intent", {
      input: { goalId, intentSentence }
    })),
  getExamStatus: (goalId: string) => call<ExamStatusSnapshot>("get_exam_status", { goalId }),
  startExam: (goalId: string) => mutating([TAG.goals, TAG.queue], call<ExamSessionSnapshot>("start_exam", { input: { goalId } })),
  submitExamAnswer: (sessionId: string, practiceItemId: string, answerMd: string) =>
    call<ExamAnswerResult>("submit_exam_answer", { input: { sessionId, practiceItemId, answerMd } }),
  finishExam: (sessionId: string) => mutating(ATTEMPT_TAGS, call<ExamReportSnapshot>("finish_exam", { input: { sessionId } })),
  startCalibrationSession: (input: StartCalibrationSessionInput) =>
    call<CalibrationSessionProgressDto>("start_calibration_session", { input }),
  getCalibrationSession: (calibrationSessionId: string) =>
    call<CalibrationSessionProgressDto>("get_calibration_session", { calibrationSessionId }),
  stopCalibrationSession: (calibrationSessionId: string) =>
    mutating([TAG.queue, TAG.graph], call<CalibrationSessionProgressDto>("stop_calibration_session", { calibrationSessionId })),
  // Learner field F2: "I know this" / "too easy" / "I don't know this", and the
  // optional "Check what I already know". Receipts only; never evidence.
  placementSelfReport: (input: PlacementSelfReportInput) =>
    mutating([TAG.queue, TAG.graph], call<PlacementSelfReportResult>("placement_self_report", { input })),
  startQuickCheck: (input: StartQuickCheckInput) =>
    mutating([TAG.queue], call<CalibrationSessionProgressDto>("start_quick_check", { input })),
  // Daily-loop DL1: the finite daily plan. Building today's plan on first read
  // and choosing a block at a boundary are workflow writes only, so the plan
  // reads stay tagged with the queue and the plan mutations invalidate it.
  getDailyPlan: (sessionId?: string | null) =>
    call<DailyPlanDto>("get_daily_plan", { input: { sessionId: sessionId ?? null } }),
  setPlanMinutes: (minutes: number, sessionId?: string | null) =>
    mutating([TAG.queue], call<DailyPlanDto>("set_plan_minutes", { input: { minutes, sessionId: sessionId ?? null } })),
  nextPlanItem: (input: { sessionId?: string | null; serve?: boolean; skipPracticeItemId?: string | null }) =>
    input.serve || input.skipPracticeItemId
      ? mutating([TAG.queue], call<DailyPlanDto>("next_plan_item", { input }))
      : call<DailyPlanDto>("next_plan_item", { input }),
  planReadingEnded: (outcome: "left_reader" | "skipped" | "section_completed", sessionId?: string | null) =>
    mutating([TAG.queue], call<DailyPlanDto>("plan_reading_ended", { input: { outcome, sessionId: sessionId ?? null } })),
  planKeepGoing: (input: { sessionId?: string | null; stop?: boolean }) =>
    mutating([TAG.queue], call<DailyPlanDto>("plan_keep_going", { input })),
  planMoreNew: (input: { sessionId?: string | null; confirm?: boolean }) =>
    input.confirm
      ? mutating([TAG.queue], call<DailyPlanDto>("plan_more_new", { input }))
      : call<DailyPlanDto>("plan_more_new", { input }),
  planLearnerPick: (
    practiceItemId: string,
    sessionId?: string | null,
    schedulerCandidateId?: string | null,
    proposalId?: string | null,
    sourceExerciseImportId?: string | null
  ) =>
    mutating(
      [TAG.queue],
      call<DailyPlanDto>("plan_learner_pick", {
        input: {
          practiceItemId,
          sessionId: sessionId ?? null,
          schedulerCandidateId: schedulerCandidateId ?? null,
          ...(proposalId ? { proposalId } : {}),
          ...(sourceExerciseImportId ? { sourceExerciseImportId } : {})
        }
      })
    ),
  /** IH3: what the plan could do at this boundary, in plain words, for "Something else would help" (draws nothing). */
  planSomethingElseOptions: (sessionId?: string | null) =>
    call<SomethingElseOptionsDto>("plan_something_else_options", { input: { sessionId: sessionId ?? null } }),
  /** IH3: serve the action the learner chose and log it with the options then (idempotent on `preferenceId`). */
  planSomethingElse: (input: {
    kind: SomethingElseKind;
    ref?: string | null;
    surface: "feedback" | "offer_page" | "today";
    attemptId?: string | null;
    noteMd?: string | null;
    preferenceId: string;
    sessionId?: string | null;
  }) => mutating([TAG.queue], call<SomethingElseChosenDto>("plan_something_else", { input })),
  // ── Canonical sources: proposals, passages, comparisons and tool runs.
  // Tools propose; the plan's pick path serves (spec SC1).
  findPractice: (input: PracticeRequestDto["request"] & { caller: PracticeCallerDto }) =>
    call<FindPracticeResultDto>("find_practice", { input }),
  recordProposalImpressions: (input: {
    proposalId: string;
    surface: "tutor_strip" | "plan" | "dl3_box" | "reader" | "other";
    keys: Array<{ kind: "item" | "source_exercise"; practiceItemId?: string; extractionId?: string; spanIds?: string[] }>;
    sessionId?: string | null;
  }) => call<{ recorded: number }>("record_proposal_impressions", { input }),
  importSourceExercise: (input: { proposalId: string; extractionId: string; spanIds: string[]; sessionId?: string | null }) =>
    call<{ status: string; importId: string; batchId: string }>("import_source_exercise", { input }),
  getSourceExerciseImport: (importId: string) =>
    call<SourceExerciseImportDto>("get_source_exercise_import", { input: { importId } }),
  runSourceTool: (toolCallId: string) => call<SourceToolRunDto>("run_source_tool", { input: { toolCallId } }),
  recordSourceOfferShown: (input: { toolCallId: string; spanKeys?: string[]; sessionId?: string | null }) =>
    call<{ interventionId: string | null; recorded: boolean }>("record_source_offer_shown", { input }),
  findSources: (input: Record<string, unknown> & { query: string; caller: PracticeCallerDto }) =>
    call<Record<string, unknown>>("find_sources", { input }),
  getTodayHeadline: () => call<TodayHeadlineDto>("get_today_headline", { input: {} }),
  // Daily-loop DL2: the single intent control (spec §5.2) and deadlines (§5.4).
  // A choice changes what Today serves (and a deadline adds a goal).
  getIntent: (scopeKind: IntentScopeKind, scopeId: string) =>
    call<IntentViewDto>("get_intent", { input: { scopeKind, scopeId } }),
  setIntent: (scopeKind: IntentScopeKind, scopeId: string, choice: IntentChoice) =>
    mutating([TAG.queue, TAG.graph, TAG.goals], call<IntentViewDto>("set_intent", { input: { scopeKind, scopeId, choice } })),
  setIntentDeadline: (scopeKind: IntentScopeKind, scopeId: string, dueAt: string) =>
    mutating(
      [TAG.queue, TAG.graph, TAG.goals],
      call<IntentViewDto>("set_intent_deadline", { input: { scopeKind, scopeId, dueAt } })
    ),
  beginProbeDialogue: (learningObjectId: string) =>
    mutating(ATTEMPT_TAGS, call<BeginProbeDialogueResult>("begin_probe_dialogue", { learningObjectId })),
  nextProbeDialogueTurn: (dialogueState: string) =>
    call<NextProbeDialogueTurnResult>("next_probe_dialogue_turn", { dialogueState }),
  recordProbeDialogueTurn: (dialogueState: string, presentationId: string) =>
    mutating(
      ATTEMPT_TAGS,
      call<RecordProbeDialogueTurnResult>("record_probe_dialogue_turn", { dialogueState, presentationId })
    ),
  endProbeDialogue: (dialogueState: string) =>
    mutating(ATTEMPT_TAGS, call<EndProbeDialogueResult>("end_probe_dialogue", { dialogueState })),
  presentClaims: (claims: ClaimCandidateDto[], context: { sessionId?: string | null; visitId?: string | null }) =>
    call<{ version: number; claims: PresentedClaimDto[] }>("present_claims", {
      input: { claims, sessionId: context.sessionId ?? null, visitId: context.visitId ?? null }
    }),
  respondClaim: (presentationId: string, responsePayload: Record<string, unknown>) =>
    mutating(ATTEMPT_TAGS, call<{ version: number; event: HypothesisEventDto }>("respond_claim", {
      input: { presentationId, responsePayload }
    })),
  dismissClaim: (presentationId: string) =>
    call<{ version: number; event: HypothesisEventDto }>("dismiss_claim", { presentationId }),
  getReviewLog: () => call<ReviewLogDto>("get_review_log"),
  // Returns `episode: null` + the typed §6 `repairStatus` when the causal state
  // holds the branch-specific repair — a state to render, not an error to toast.
  // `factorId` and `sessionId`: the factor the repair was opened for, and the session whose
  // "Not now" applies at the entry. Omitted by surfaces that name only the cause.
  startRemediation: (misconceptionId: string, scope?: { factorId?: string | null; sessionId?: string | null }) =>
    mutating(ATTEMPT_TAGS, call<StartRemediationDto>("start_remediation", {
      misconceptionId,
      ...(scope?.factorId ? { factorId: scope.factorId } : {}),
      ...(scope?.sessionId ? { sessionId: scope.sessionId } : {})
    })),
  prescribeRemediation: (episodeId: string) =>
    call<RemediationDto>("prescribe_remediation", { episodeId }),
  startRemediationTreatment: (episodeId: string) =>
    mutating(ATTEMPT_TAGS, call<RemediationDto>("start_remediation_treatment", { episodeId })),
  getForecastTrackRecord: (goalId?: string | null) =>
    call<ForecastTrackRecordDto>("get_forecast_track_record", { input: { goalId: goalId ?? null } }),
  getAnswerCalibration: () =>
    call<AnswerCalibrationReportDto>("get_answer_calibration"),

  // reader.* (U-033)
  readerPromptContract: () => call<ReaderPromptContractDto>("reader_prompt_contract", { input: {} }),
  readerAsk: (input: ReaderAskInput) => mutatingReader(call<ReaderAnswerDto>("reader_ask", { input })),
  readerAskHistory: (extractionId: string) =>
    call<ReaderAskHistoryDto>("reader_ask_history", { input: { extractionId } }),
  readerSetAnswerMode: (input: { extractionId: string; spanId: string; answerMode: ReaderAnswerMode; spanKeys?: string[] }) =>
    mutatingReader(call<{ eventId: string; answerMode: ReaderAnswerMode }>("reader_set_answer_mode", { input })),
  readerPresentQuestion: (input: { practiceItemId: string; readingPhase: string; goalId?: string | null; targetContractVersionId?: string | null }) =>
    call<Record<string, unknown>>("reader_present_question", { input }),
  readerSubmitQuestion: (input: { administrationId: string; response?: string | null; targetKey?: string | null; outcomeClass?: string }) =>
    mutatingReader(call<{ eventId: string }>("reader_submit_question", { input })),
  readerWatchPlan: (sourceId: string) =>
    call<ReaderWatchPlanDto>("reader_watch_plan", { input: { sourceId } }),
  readerSkipQuestion: (administrationId: string) =>
    mutatingReader(call<{ eventId: string; signal: string }>("reader_skip_question", { input: { administrationId } })),
  readerChooseDisposition: (input: {
    disposition: ReaderDisposition;
    subjectId: string;
    subjectType?: string;
    commitmentTarget?: Record<string, unknown> | null;
    goalId?: string | null;
    clientIdempotencyKey?: string | null;
  }) => mutatingReader(call<ReaderDispositionResultDto>("reader_choose_disposition", { input })),
  readerRestoreSource: (input: { extractionId: string; spanId: string; coldSurfaceId?: string | null; coldAdministrationId?: string | null }) =>
    mutatingReader(call<Record<string, unknown>>("reader_restore_source", { input })),
  // reader.* (P3 slice 1: render views, block health, annotations, capture/outbox)
  readerRenderView: (input: { extractionId: string; revisionId?: string | null }) =>
    call<ReaderRenderViewDto>("reader_render_view", { input }),
  readerGuidePlan: (input: { extractionId: string }) =>
    call<ReaderGuidePlanDto>("reader_guide_plan", { input }),
  // Re-read safety: a reading place saved on another reading of the book,
  // translated onto the reading the Reader has open (toExtractionId).
  readerSavedPlace: (input: {
    sourceId: string; spanId: string; extractionId: string | null; toExtractionId?: string | null;
  }) =>
    call<ReaderSavedPlaceDto>("reader_saved_place", { input }),
  readerPdfView: (input: { extractionId: string }) =>
    call<ReaderPdfViewDto>("reader_pdf_view", { input }),
  // reader quick-check producer: enqueue authoring for a section; act on the result.
  readerAuthorSectionQuestion: (input: { extractionId: string; sectionId: string; spanIds?: string[] }) =>
    mutatingReader(call<ReaderAuthorSectionQuestionDto>("reader_author_section_question", { input })),
  readerAuthoredQuestionAction: (input: { questionId: string; action: "answered" | "dismissed"; response?: string | null }) =>
    mutatingReader(call<{ question: ReaderAuthoredQuestionDto }>("reader_authored_question_action", { input })),
  readerEscalateAuthoredQuestion: (input: { questionId: string; learningObjectId: string }) =>
    mutatingReader(call<{ practiceItemId: string; question: ReaderAuthoredQuestionDto }>("reader_escalate_authored_question", { input }), [TAG.queue, TAG.proposals]),
  // durable reading progress (reader-first seeding): hydrate on load, write on
  // reveal/complete; completion triggers progressive practice generation.
  readerGetProgress: (input: { extractionId: string }) =>
    call<ReaderProgressListDto>("reader_get_progress", { input }),
  readerMarkSectionProgress: (input: {
    extractionId: string;
    sectionId: string;
    spansSeen?: number;
    spanCount?: number;
    revealed?: boolean;
    completed?: boolean;
    /** What sent the completion: absent for the learner's "I've read this section"; a quick check's close or the
     *  choice of what to do with its idea finish the section only below algorithm tag mvp-0.63 (the backend decides). */
    completedBy?: "check_closed" | "idea_chosen";
  }) => afterReadingReport(mutatingReader(call<ReaderMarkProgressResultDto>("reader_mark_section_progress", { input }))),
  /** How far into a section the learner has read (usability round 1, U3):
   *  only the progress read is stale afterwards, so following the learner
   *  never makes the Reader re-read its other per-source state. */
  readerNoteReadingProgress: (input: {
    extractionId: string; sectionId: string; spansSeen?: number; spanCount?: number;
    /** The passages the learner's own reading observed (by id), and whether the section's last one was among them. */
    seenSpanIds?: string[]; reachedEnd?: boolean;
  }) =>
    afterReadingReport(settled(call<ReaderMarkProgressResultDto>("reader_mark_section_progress", { input }), () =>
      invalidate({ key: ["reader_get_progress", input.extractionId] })
    )),
  /** Reader CA1: the multi-block form, a problem's own blocks (one crop per
   *  page in reading order, never a neighbouring block). A read. */
  readerProblemCrops: (input: { extractionId: string; spanIds: string[]; render?: boolean; region?: PrintRegionDto | null }) =>
    call<PrintedCropsDto>("reader_block_original_region", { input }),
  /** Reader CA1: an item as printed; the server applies the cold rule (D46). */
  practiceAsPrinted: (input: { practiceItemId: string; render?: boolean }) =>
    call<AsPrintedViewDto>("practice_as_printed", { input }),
  /** Reader CA1: "the transcription doesn't match the page" (a maintenance notice). */
  reportTranscription: (input: { practiceItemId: string; note?: string | null }) =>
    mutating([TAG.maintenance], call<TranscriptionReportDto>("practice_report_transcription", { input })),
  readerCapture: (input: ReaderCaptureInput) =>
    mutatingReader(call<ReaderCaptureReceiptDto>("reader_capture", { input })),
  readerEditAnnotation: (input: { annotationId: string; learnerText?: string | null; whatIThinkIsGoingOn?: string | null; annotationType?: string | null }) =>
    mutatingReader(call<ReaderAnnotationResultDto>("reader_edit_annotation", { input })),
  readerDeleteIntentAnnotation: (input: { annotationId: string; reason?: string | null }) =>
    mutatingReader(call<{ eventId: string }>("reader_delete_intent_annotation", { input })),
  /** Undo a delete (reader-pdf-selection): the one delete `deleteEventId`
   *  names (the `eventId` the delete returned) is withdrawn; `listed` says
   *  whether the annotation is listed again (another delete may stand). */
  readerRestoreAnnotation: (input: { annotationId: string; deleteEventId: string }) =>
    mutatingReader(
      call<{ annotationId: string; restored: boolean; eventId: string | null; listed: boolean }>("reader_restore_annotation", { input }),
    ),
  readerReanchor: (input: { annotationId: string; newExtractionId: string }) =>
    mutatingReader(call<ReaderAnnotationResultDto>("reader_reanchor", { input })),
  /** With the open reading (reader-pdf-selection), each annotation also says
   *  where it lands on it (`placement`, through span_aliases). */
  readerSourceAnnotations: (input: { sourceId: string; extractionId?: string | null }) =>
    call<{ annotations: unknown[] }>("reader_source_annotations", { input }),
  readerDrainOutbox: () =>
    mutatingReader(call<{ drained: string[]; failed: string[] }>("reader_drain_outbox", { input: {} })),
  // reader.* (P3 slice 2: palette, demand-paged synthesis, source objects)
  readerInvokePreset: (input: ReaderInvokePresetInput) =>
    mutatingReader(call<ReaderPresetReceiptDto>("reader_invoke_preset", { input })),
  readerSetMode: (input: { mode: string; extractionId?: string | null; sessionId?: string | null }) =>
    mutatingReader(call<ReaderSetModeResultDto>("reader_set_mode", { input })),
  readerQuestionControl: (input: { control: string; administrationId?: string | null; subjectId?: string | null; subjectType?: string }) =>
    mutatingReader(call<ReaderQuestionControlResultDto>("reader_question_control", { input })),
  readerRetryRequest: (requestId: string) =>
    mutatingReader(call<{ request: ReaderRequestRow | null }>("reader_retry_request", { input: { requestId } })),
  readerSourceRequests: (sourceId: string) =>
    call<{ requests: ReaderRequestRow[] }>("reader_source_requests", { input: { sourceId } }),
  readerSourceObjects: (sourceId: string) =>
    call<{ sourceObjects: unknown[] }>("reader_source_objects", { input: { sourceId } }),
  readerProposalInbox: (input?: { status?: string; sourceObjectId?: string | null }) =>
    call<{ proposals: unknown[] }>("reader_proposal_inbox", { input: input ?? {} }),
  // deep (Slice 2 T6): the learner pressed Enter; also search by meaning and
  // rewrite a conceptual question. Typing runs the local keyword search only.
  readerSearchSources: (input: { query: string; limit?: number; deep?: boolean }) =>
    call<ReaderSourceSearchDto>("reader_search_sources", { input }),
  // Local contextual retrieval P1: the learner opened a library search result
  // (a relevance signal on the result's receipt; nothing is recorded while no
  // new embedding space is on).
  readerRetrievalOpen: (input: { receiptId: string; extractionId: string; spanId: string }) =>
    call<{ recorded: boolean }>("reader_retrieval_open", { input }),
  readerManualAnchor: (input: { annotationId: string; extractionId: string; rawSelection: Record<string, unknown>; renderViewId?: string | null }) =>
    mutatingReader(call<{ annotationId: string; status: string }>("reader_manual_anchor", { input })),
  // Reader workbench RW1a: inquiry status (reopen included), the reconnect
  // line's answer and its passage-scoped quick check, and the funnel activity.
  readerSetInquiryStatus: (input: ReaderSetInquiryStatusInput) =>
    mutating([TAG.queue], mutatingReader(call<ReaderInquiryStatusDto>("reader_set_inquiry_status", { input }))),
  readerReconnectAnswer: (input: ReaderReconnectAnswerInput) =>
    mutating([TAG.queue], mutatingReader(call<ReaderReconnectAnswerDto>("reader_reconnect_answer", { input }))),
  readerInquiryQuestion: (input: { extractionId: string; exchangeId: string; batchId?: string | null }) =>
    call<ReaderInquiryQuestionReadDto>("reader_inquiry_question", { input }),
  readerInquiryQuestionAction: (input: ReaderInquiryQuestionActionInput) =>
    mutatingReader(call<{ question: ReaderInquiryQuestionDto }>("reader_inquiry_question_action", { input })),
  readerLogActivity: (input: { events: ReaderActivityEvent[] }) =>
    call<{ recorded: number }>("reader_log_activity", { input }),
  // Reader workbench RW1b: the intent box's router (start, read, outcome) and
  // active reading (a question on a selection, its status and actions,
  // "reconstruct this later" and its undo).
  readerRouteIntent: (input: { extractionId: string; spanIds: string[]; text: string; quote?: string; speculative?: boolean; notes?: boolean; spanKeys?: string[] }) =>
    call<ReaderIntentRoutingDto>("reader_route_intent", { input }),
  readerIntentRouting: (input: { routingId: string; waitMs?: number }) =>
    call<ReaderIntentRoutingDto>("reader_intent_routing", { input }),
  // "reverted" undoes the capture a routed action made ("change"); a fate
  // asked while the routing still runs is recorded when it lands (deferred).
  readerIntentOutcome: (input: { routingId: string; outcome: "used" | "discarded" | "corrected" | "reverted"; action?: string | null; annotationId?: string | null }) =>
    call<{ routingId: string; recorded: boolean; deferred?: boolean; reverted?: { annotationId: string; commitmentId: string | null; requestId: string | null } }>("reader_intent_outcome", { input }),
  readerActiveQuestion: (input: { extractionId: string; spanIds: string[]; style: ReaderActiveStyle; spanKeys?: string[] }) =>
    mutatingReader(call<ReaderActiveQuestionRequestDto>("reader_active_question", { input })),
  readerActiveQuestionStatus: (input: { extractionId: string; anchorSpanIds: string[]; style: ReaderActiveStyle; batchId?: string | null }) =>
    call<ReaderActiveQuestionStatusDto>("reader_active_question_status", { input }),
  readerActiveQuestionAction: (input: { questionId: string; action: "answered" | "self_checked" | "dismissed"; response?: string | null; selfCheck?: InquirySelfCheck | null }) =>
    mutatingReader(call<{ question: ReaderActiveQuestionDto; formativeJobId: string | null }>("reader_active_question_action", { input })),
  readerReconstruct: (input: { questionId: string; learningObjectId?: string | null }) =>
    mutating([TAG.queue], mutatingReader(call<{ practiceItemId: string; commitmentId: string; dueHint: string; question: ReaderActiveQuestionDto }>("reader_reconstruct", { input }))),
  readerReconstructUndo: (input: { questionId: string }) =>
    mutating([TAG.queue], mutatingReader(call<{ practiceItemId: string | null; commitmentId: string | null; question: ReaderActiveQuestionDto | null }>("reader_reconstruct_undo", { input }))),
  // Reader workbench RW4a: ask your library (sources first), the organizer's
  // notes, compare pinned passages (display only) and the tutor about them.
  readerLibraryAsk: (input: {
    query: string; entry: LibraryAskEntry; extractionId?: string | null; spanIds?: string[];
    learningObjectIds?: string[]; personalized?: boolean | null; expand?: LibraryExpansion[] | null;
    spanKeys?: string[];
  }) => call<LibraryJobDto<LibraryAskDto>>("reader_library_ask", { input }),
  // Each answers at once with a job (the sidecar never waits on a model on
  // the request path): read it with readerLibraryJob, cancel it with
  // readerLibraryJobCancel (a cancelled job never answers).
  readerLibraryAskNotes: (input: { askId: string }) =>
    call<LibraryJobDto<LibraryNotesDto>>("reader_library_ask_notes", { input }),
  readerLibraryCompare: (input: { askId: string; pinnedSpanKeys: string[]; openSourceId?: string | null; requestedPerspectives?: string[] } | CompareRequestDto) =>
    call<LibraryJobDto<CompareTableDto>>("reader_library_compare", { input }),
  // Reader CA3: the ask box's (or the refine box's) reading of named books, a job;
  // and the learner's change of it (a learner_card row).
  readerCompareScope: (input: { text: string; mode?: "ask" | "refine"; extractionId?: string | null; currentSourceIds?: string[] }) =>
    call<LibraryJobDto<CompareScopeReadingDto>>("reader_compare_scope", { input }),
  readerCompareScopeCorrection: (input: { judgmentId: string; sourceIds: string[] | null }) =>
    call<{ judgmentId: string }>("reader_compare_scope_correction", { input }),
  // Reader workbench RW4d: keep a comparison as proposals, remove it, reopen it, a reading's ⇄ marks.
  readerLibraryCompareKeep: (input: { askId?: string; comparisonId?: string | null; toolCallId?: string; extractionId?: string | null; takes?: KeepTakeDto[]; hiddenPoints?: string[] }) =>
    call<KeepComparisonResultDto>("reader_library_compare_keep", { input }),
  readerLibraryCompareRemove: (input: { askId: string; comparisonId?: string | null }) =>
    call<{ askId: string; kept: null; removed: boolean }>("reader_library_compare_remove", { input }),
  readerLibraryCompareReopen: (input: { askId: string; openSourceId?: string | null }) =>
    call<CompareTableDto>("reader_library_compare_reopen", { input }),
  readerKeptComparisons: (input: { extractionId: string }) =>
    call<KeptMarksDto>("reader_kept_comparisons", { input }),
  // Reader workbench RW7a: the Guide's reading path (answers at once; a
  // judgment runs in the background and the Guide reads the path again),
  // the depth for this book, and "read it anyway" / "skip it".
  // Deliverable curriculum C0b: the deliverable's scope, its path across books, the Guide's slice,
  // the learner's overrides and "Am I ready?" (desktop only; refused while curriculum.enabled is off).
  curriculumDeliverables: () => call<{ deliverables: DeliverableScopeDto[] }>("curriculum_deliverables", { input: {} }),
  curriculumCreateDeliverable: (input: { sentence: string; dueAt?: string | null; exam?: boolean }) =>
    call<{ goalId: string; status: string; message: string | null; scope: DeliverableScopeDto }>("curriculum_create_deliverable", { input }),
  curriculumSetScope: (input: { goalId: string; kind: "text" | "topic_list" | "passage" | "correction"; text?: string;
    extractionId?: string; spanIds?: string[]; context?: Record<string, unknown> }) =>
    call<{ status: string; message: string | null; scope: DeliverableScopeDto }>("curriculum_set_scope", { input }),
  curriculumScope: (input: { goalId: string }) => call<DeliverableScopeDto>("curriculum_scope", { input }),
  curriculumScopeDecide: (input: { goalId: string; phrase: string; decision: "create" | "decline"; subjectId?: string }) =>
    call<{ created: { learningObjectId: string } | null; scope: DeliverableScopeDto }>("curriculum_scope_decide", { input }),
  curriculumSetDepth: (input: { goalId: string; depth: ReadingPathDepth }) => call<unknown>("curriculum_set_depth", { input }),
  curriculumGuideSlice: (input: { extractionId: string; judge?: boolean; retry?: boolean }) =>
    call<DeliverableSliceDto>("curriculum_guide_slice", { input }),
  curriculumPathOverride: (input: { goalId: string; learningObjectId: string; choice: DeliverablePathChoice; sectionRef?: string }) =>
    call<unknown>("curriculum_path_override", { input }),
  curriculumReadyCheck: (input: { goalId: string }) =>
    call<{ created: Array<{ commitmentId: string; dueHint: string; learningObjectId: string }>; readiness: DeliverableReadyDto }>(
      "curriculum_ready_check", { input }),
  curriculumAlsoAbout: (input: { extractionId: string; sectionId: string; text: string }) =>
    call<{ status: string; learningObjectId: string | null; message?: string; title?: string }>("curriculum_also_about", { input }),
  // Curriculum C2: your notes, linked (desktop only; absent from the contract while off).
  notesPath: (input: { goalId: string; link?: boolean; retry?: boolean }) => call<NotesPathDto>("notes_path", { input }),
  notesMarks: (input: { extractionId: string }) => call<NoteMarksDto>("notes_marks", { input }),
  notesPassages: (input: { passages: Array<{ extractionId: string; spanId: string }> }) =>
    call<{ notes: NoteLinkDto[] }>("notes_passages", { input }),
  notesSearch: (input: { query?: string; extractionId?: string; spanId?: string; mode?: "words" | "meaning" }) =>
    call<NoteSearchDto>("notes_search", { input }),
  notesLink: (input: { note: { noteKey: string }; extractionId: string; spanId: string }) =>
    call<{ linkId: string; marks: NoteMarksDto["marks"] }>("notes_link", { input }),
  notesDecide: (input: { linkId: string; choice: "hide" | "keep" }) =>
    call<{ linkId: string; status: string }>("notes_decide", { input }),
  // followups-nov1c C (C2 ruling R5): the note links the learner hid (Settings); show again = notesDecide keep.
  notesHidden: () => call<{ hidden: HiddenNoteDto[] }>("notes_hidden", { input: {} }),
  // Curriculum C5: Settings' opt-in (notes.gaps_enabled, off by default).
  notesSetGaps: (input: { enabled: boolean }) => call<{ gapsEnabled: boolean; line: string }>("notes_set_gaps", { input }),
  // Reader workbench v2 (spec §3.4; desktop only, no component calls them yet): desks and pads follow the
  // write protocol ({clientId, seq, ops}, one sequence per client); the local outbox is chosen apart (spec §3.5).
  deskState: () => call<DeskStateDto>("desk_state", { input: {} }),
  deskApply: (input: DeskApplyInput) => call<DeskApplyDto>("desk_apply", { input }),
  padGet: (input: { padId: string }) => call<PadViewDto>("pad_get", { input }),
  padList: (input: { deskId?: string; query?: string; kept?: boolean; cursor?: string } = {}) =>
    call<PadListDto>("pad_list", { input }),
  padApply: (input: PadApplyInput) => call<PadApplyDto>("pad_apply", { input }),
  // Reader workbench v2 RD4 (desktop only, no component calls them yet): submitting a block is an explicit act that
  // hands its words to the attempt or teach-back entry point; proposals, the drain and carried questions are
  // workflow data and labels, never evidence.
  padSubmitBlock: (input: PadSubmitBlockInput) => call<PadSubmitBlockDto>("pad_submit_block", { input }),
  padProposals: (input: { padId: string }) => call<PadProposalsDto>("pad_proposals", { input }),
  proposalLabel: (input: ProposalLabelInput) =>
    call<{ version: number; labelId: string; applied: boolean; at: string }>("proposal_label", { input }),
  padDrain: (input: { deskId: string; day?: string }) => call<PadDrainDto>("pad_drain", { input }),
  carriedCarry: (input: CarryInput) =>
    call<{ version: number; carried: CarriedQuestionDto; created: boolean }>("carried_carry", { input }),
  carriedList: (input: { which?: "open" | "closed" | "all"; deskId?: string; cursor?: string } = {}) =>
    call<CarriedListDto>("carried_list", { input }),
  carriedMark: (input: CarriedMarkInput) =>
    call<{ version: number; carried: CarriedQuestionDto; applied: boolean; conflict: boolean }>("carried_mark",
      { input }),
  // Reader workbench v2 RD8a (spec §10.10; desktop only, no component calls them yet): ink saves follow the write
  // protocol in the client's one sequence; erasing is padApply's erase_ink. A reading answers at once with a polled
  // job (strokes already read answer done with no job); polls answer at once and never wait.
  inkSave: (input: InkSaveInput) => call<InkSaveDto>("ink_save", { input }),
  inkErase: (input: InkEraseInput) => call<InkEraseDto>("ink_erase", { input }),
  inkList: (input: { padId: string } | { sourceId: string }) => call<InkListDto>("ink_list", { input }),
  inkTranscribe: (input: { inkId: string }) => call<InkTranscribeJobDto>("ink_transcribe", { input }),
  inkTranscribeJob: (input: { jobId: string }) => call<InkTranscribeJobDto>("ink_transcribe_job", { input }),
  inkTranscribeCancel: (input: { jobId: string }) => call<InkTranscribeJobDto>("ink_transcribe_cancel", { input }),
  passageUnionRange: (input: PassageUnionInput) => call<PassageUnionDto>("passage_union_range", { input }),
  // RD4 fix round: a range of a reading as the source has it, for "a piece of another source" (desktop only).
  passageContent: (input: PassageUnionInput) => call<PassageContentDto>("passage_content", { input }),
  // RD5 (desktop only): the split menu's promoted rows at once and their judged job (polled through the one poller;
  // cancel when the menu closes), and What this knows as one read.
  passagePromoted: (input: PassagePromotedInput) => call<PassagePromotedDto>("passage_promoted", { input }),
  passagePromotedJob: (input: { jobId: string }) => call<PromotedJobDto>("passage_promoted_job", { input }),
  passagePromotedCancel: (input: { jobId: string }) => call<PromotedJobDto>("passage_promoted_cancel", { input }),
  passageKnows: (input: MenuObjectInput) => call<PassageKnowsDto>("passage_knows", { input }),
  companionHistory: (input: { from?: string; to?: string; deskId?: string; query?: string; cursor?: string } = {}) =>
    call<CompanionHistoryDto>("companion_history", { input }),
  // Every due check as an opaque handle, and nothing else: the request names no reading, goal or passage (the reply
  // would say where a check is), the reply no topic, place or id.
  checksDueFor: () => call<ChecksDueDto>("checks_due_for", { input: {} }),
  // Reader workbench v2 RD3 (spec §3.4; desktop only, no component calls them yet): the companion's ask answers at
  // once with a polled job (the model call runs off the sidecar's serial loop); search answers its word groups at
  // once and searches by meaning through a polled job. Polls answer at once and never wait.
  companionAsk: (input: CompanionAskInput) => call<CompanionAskJobDto>("companion_ask", { input }),
  companionAskJob: (input: { requestId: string }) => call<CompanionAskJobDto>("companion_ask_job", { input }),
  companionAskCancel: (input: { requestId: string }) => call<CompanionAskJobDto>("companion_ask_cancel", { input }),
  searchEverything: (input: SearchEverythingInput) => call<SearchEverythingDto>("search_everything", { input }),
  searchJob: (input: { jobId: string }) => call<SearchJobDto>("search_job", { input }),
  // Reader workbench v2 RD6 (spec §12; desktop only, no component calls them yet): the goal band (with the path
  // view's rows), each section's level for a goal across a reading or a visible range, and read it anyway on a
  // dimmed section. A path line's own choices stay curriculumPathOverride's. None calls a model or starts work;
  // curriculumPath with judge: true starts the coverage and the path judgment a goal owes (in the background).
  goalBand: (input: { goalId: string }) => call<GoalBandDto>("goal_band", { input }),
  /** The desk's goal chooser: each active goal in the learner's words, a held topic's name masked (spec §12.6.1). */
  goalChoices: () => call<GoalChoicesDto>("goal_choices", { input: {} }),
  goalLens: (input: GoalLensInput) => call<GoalLensDto>("goal_lens", { input }),
  goalSectionChoice: (input: GoalSectionChoiceInput) => call<GoalSectionChoiceDto>("goal_section_choice", { input }),
  curriculumPath: (input: { goalId: string; judge?: boolean; retry?: boolean }) =>
    call<DeliverablePathViewDto>("curriculum_path", { input }),
  // Notebook runtime (desktop only, no component calls them yet): open answers at once with the session starting and
  // its frame URL; the window loads the frame once status reads ready. Release and run need a frame attached.
  notebookOpen: (input: NotebookOpenInput) => call<NotebookSessionDto>("notebook_open", { input }),
  notebookStatus: (input: { sessionId: string }) => call<NotebookSessionDto>("notebook_status", { input }),
  notebookClose: (input: { sessionId: string }) => call<NotebookSessionDto>("notebook_close", { input }),
  notebookRelease: (input: { sessionId: string; cells: string[] }) =>
    call<NotebookReleaseDto>("notebook_release", { input }),
  notebookRunCells: (input: { sessionId: string; cells: NotebookCellInput[] }) =>
    call<NotebookRunCellsDto>("notebook_run_cells", { input }),
  // Teacher TE1: a lesson (desktop only). lesson.turn is every model-calling step (one origin action, T1
  // redesign D: a granted OpenRouter offer covers the whole lesson); lesson.view resumes one with no call.
  lessonTurn: (input: LessonTurnInput) => call<LessonViewDto>("lesson_turn", { input }),
  lessonView: (input: { lessonId: string; frame?: "screen" | "window" }) => call<LessonViewDto>("lesson_view", { input }),
  // Teacher TE2-log: the lesson screen's activity intervals (logging only; no model call).
  lessonActivity: (input: { lessonId: string; intervals: LessonActivityIntervalDto[]; occurredAt?: string }) =>
    call<{ recorded: number; enabled: boolean }>("lesson_activity", { input }),
  // Teacher TE2: a typed goal resolved (one plan call; none for words resolved before) and Today's open lessons.
  // Lessons LS1b: the resolution answers at once with a polled job (off the sidecar's serial loop), read back with
  // lessonGoalJob through the one poller; the request id is the client's, so a repeat never resolves twice.
  lessonGoal: (input: { text: string; requestId: string }) => call<LessonGoalJobDto>("lesson_goal", { input }),
  lessonGoalJob: (input: { requestId: string }) => call<LessonGoalJobDto>("lesson_goal_job", { input }),
  // Lessons LS3: the lesson outbox's inputs whose words are still the learner's (one lesson's, or the vault's), and the
  // learner's discard of one (model-free).
  lessonPendingInputs: (input: { lessonId?: string; requestIds?: string[] }) =>
    call<LessonPendingInputsDto>("lesson_pending_inputs", { input }),
  lessonInputRelease: (input: { requestId: string }) =>
    call<{ requestId: string; released: boolean; state: string | null }>("lesson_input_release", { input }),
  lessonOpenLessons: () => call<{ lessons: OpenLessonDto[] }>("lesson_open_lessons", { input: {} }),
  // Reader workbench RD9a: the lessons a lesson window's tab and the path view name (no model call).
  lessonList: (input: { lessonIds?: string[]; learningObjectIds?: string[] }) =>
    call<{ lessons: LessonSummaryDto[] }>("lesson_list", { input }),
  // Reader workbench RD10: follow-along (no model call) and suggested video chapters (a polled judged job).
  readerFollowAlong: (input: { extractionId: string; t: number; bookExtractionId: string }) =>
    call<FollowAlongDto>("reader_follow_along", { input }),
  chaptersList: (input: { extractionId: string }) =>
    call<{ extractionId: string; chapters: VideoChapterDto[] }>("chapters_list", { input }),
  chaptersSuggest: (input: { extractionId: string }) => call<ChaptersJobDto>("chapters_suggest", { input }),
  chaptersJob: (input: { jobId: string }) => call<ChaptersJobDto>("chapters_job", { input }),
  chaptersCancel: (input: { jobId: string }) => call<ChaptersJobDto>("chapters_cancel", { input }),
  chaptersDecide: (input: { chapterId: string; decision: "accept" | "dismiss" }) =>
    call<{ chapter: VideoChapterDto }>("chapters_decide", { input }),
  // Reader workbench RD7 (spec §12.6): the inline administration of a due check.
  checkBeginInline: (input: { requestId: string; handle: string; sessionId?: string; visible: CheckVisibleDto }) =>
    call<CheckCardDto>("check_begin_inline", { input }),
  checkProtectMore: (input: { administrationToken: string; visible: CheckVisibleDto }) =>
    call<CheckProtectReplyDto>("check_protect_more", { input }),
  checkExpose: (input: { administrationToken: string; ref: CheckVeilRefDto; kind: CheckExposureKind; exposureId: string }) =>
    call<CheckExposeReplyDto>("check_expose", { input }),
  checkSubmitInline: (input: { administrationToken: string; submissionId: string; answerMd: string; veilsRevision: number;
                               latencySeconds?: number; activeSeconds?: number }) =>
    call<CheckSubmitDto>("check_submit_inline", { input }),
  checkAbandonInline: (input: { administrationToken: string }) => call<Record<string, never>>("check_abandon_inline", { input }),
  checkOpenInline: () => call<{ administration: CheckCardDto | null }>("check_open_inline", { input: {} }),
  // Teacher TE1b: Today's suggestion card (no model call; null when there is none) and the learner's one response.
  lessonSuggestion: (input: { sessionId?: string | null } = {}) =>
    call<{ suggestion: LessonSuggestionDto | null }>("lesson_suggestion", { input }),
  lessonSuggestionRespond: (input: { decisionId: string;
    response: "accepted" | "chose_alternative" | "declined" | "released";
    candidateRef?: string; sessionId?: string | null }) =>
    call<LessonSuggestionResponseDto>("lesson_suggestion_respond", { input }),
  readerReadingPath: (input: { extractionId: string; judge?: boolean; retry?: boolean }) =>
    call<ReadingPathDto>("reader_reading_path", { input }),
  readerReadingPathSetDepth: (input: { extractionId: string; depth: ReadingPathDepth }) =>
    call<ReadingPathDto>("reader_reading_path_set_depth", { input }),
  readerReadingPathOverride: (input: { extractionId: string; depth: ReadingPathDepth; sectionId: string; choice: ReadingPathChoice }) =>
    call<ReadingPathDto>("reader_reading_path_override", { input }),
  // Reader CA5a: the other books' sections for one section (no model call, no
  // write), and C0a's "not about this" correction on one of them.
  readerCorrespondents: (input: { extractionId: string; sectionId: string; searchFallback?: boolean }) =>
    call<CorrespondentsDto>("reader_correspondents", { input }),
  // CA5a's peek at a hit (its own section's first blocks, protection read now,
  // each block shown recorded as exposure) and "not about this" as one
  // operation (undoOf: its undo), idempotent by the client's operation id.
  readerCorrespondentPeek: (input: { extractionId: string; sectionId: string }) =>
    call<{ peek: CorrespondentPeekDto }>("reader_correspondent_peek", { input }),
  readerCorrespondentDismiss: (input: { extractionId: string; sectionId: string; targetExtractionId: string; targetSectionId: string; operationId: string; undoOf?: string | null; learningObjectIds?: string[] | null }) =>
    call<{ operation: CorrespondentOperationDto }>("reader_correspondent_dismiss", { input }),
  /** Reader CA5: the also-in-your-books line's hide preferences (Settings brings it back). */
  readerCorrespondencePreferences: () =>
    call<CorrespondencePreferencesDto>("reader_correspondence_preferences", { input: {} }),
  readerSetCorrespondencePreferences: (input: { sourceId?: string | null; hideSource?: boolean | null; hideEverywhere?: boolean | null }) =>
    call<CorrespondencePreferencesDto>("reader_set_correspondence_preferences", { input }),
  /** Reader CA6: one section of the other book for side by side's second pane. */
  readerSideBySideSection: (input: { extractionId: string; sectionId: string }) =>
    call<{ section: SideBySideSectionDto }>("reader_side_by_side_section", { input }),
  /** Reader CA3 (Codex re-review F10): `comparisonId` names the stored comparison shown; the
   *  server reads every passage it compared (`pinnedSpanKeys` then adds to them, or is empty). */
  readerLibraryAskTutor: (input: { askId: string; pinnedSpanKeys: string[]; comparisonId?: string; passagesId?: string; question?: string | null }) =>
    call<LibraryJobDto<LibraryTutorDto>>("reader_library_ask_tutor", { input }),
  readerLibraryJob: <T>(input: { jobId: string }) =>
    call<LibraryJobDto<T>>("reader_library_job", { input }),
  readerLibraryJobCancel: (input: { jobId: string }) =>
    call<LibraryJobDto<null>>("reader_library_job_cancel", { input }),
  // Reader workbench RW4b: the view of a proposal's textbook exercises (the
  // sources service's exposure rule; held-out material left out) and the
  // learner-initiated fallback search. Desktop only; neither serves anything.
  // Each answers at once with a library job (the exposure rule's judge and the
  // fallback's retrieval may call a model): read it with readerLibraryJob.
  readerExerciseCandidates: (input: { proposalId: string; keys: Array<{ extractionId: string; spanIds: string[] }> }) =>
    call<LibraryJobDto<ExerciseCandidatesDto>>("reader_exercise_candidates", { input }),
  readerFindExercises: (input: { query: string; learningObjectIds: string[]; extractionId?: string | null }) =>
    call<LibraryJobDto<FindExercisesDto>>("reader_find_exercises", { input }),
  // Reader workbench RW5a: explorable figures. Desktop only. A build ("make
  // this explorable", "not right?") answers at once with a job (the author,
  // the verifier and the sandbox run off the request path): read it with
  // readerFigureJob. Exam and held-out material is refused before any call.
  readerFigureRequest: (input: { extractionId: string; spanIds: string[]; region?: { spanId: string; bbox: number[] } | null; origin?: "selection" | "library" | "tutor"; offerRef?: string | null; spanKeys?: string[] }) =>
    call<LibraryJobDto<FigureBuildResultDto>>("reader_figure_request", { input }),
  // Reader RW5d P1: "show me" (FigureRequestV1): a goal in the learner's words,
  // with or without a passage; the same build job (read it with readerFigureJob).
  figureRequest: (input: import("./dto").FigureRequestV1Input) =>
    call<LibraryJobDto<FigureBuildResultDto>>("figure_request", { input }),
  // Reader RW5d P3 (Codex review F4): on an attempt host, the host the figure is open on now
  // (verified on the server) and the take step's token on a check on your own.
  readerFigureRevise: (input: { figureId: string; note: string; differentKind?: boolean; rebuild?: boolean;
    hostRef?: import("./dto").FigureHostRef | null; takeStepToken?: string | null }) =>
    call<LibraryJobDto<FigureBuildResultDto>>("reader_figure_revise", { input }),
  // Reader RW5c (§10.4): a stored figure opened with no check yet: code rechecks it, read with readerFigureJob.
  readerFigureRecheck: (input: { figureId: string }) =>
    call<{ jobId: string | null; state: string }>("reader_figure_recheck", { input }),
  readerFigureJob: (input: { jobId: string }) =>
    call<LibraryJobDto<FigureBuildResultDto>>("reader_figure_job", { input }),
  readerFigureJobCancel: (input: { jobId: string }) =>
    call<LibraryJobDto<null>>("reader_figure_job_cancel", { input }),
  readerFigures: (input: { extractionId: string }) => call<FiguresDto>("reader_figures", { input }),
  // Reader RW5d P2b: cancel a rich build (only the rich job; a quick figure stays), and the
  // standing Manim opt-in ("allow" | "decline"), asked once inline on a press. Desktop only.
  figureRichCancel: (input: { richJobId: string }) =>
    call<{ richJobId: string; state: "cancelled" }>("figure_rich_cancel", { input }),
  figureRichRetry: (input: { richJobId: string }) =>
    call<{ richJobId: string; state: "pending" }>("figure_rich_retry", { input }),
  // Reader RW5d P3: a check on your own's take step (converts the attempt, answers its token),
  // and opening a stored figure on an attempt host (the chooser's explore_figure line).
  figureTakeStep: (input: { itemId: string; submissionId?: string | null; sessionId?: string | null;
    workbenchSessionId?: string | null }) =>
    call<import("./dto").FigureTakeStepDto>("figure_take_step", { input }),
  figureOpen: (input: { figureId: string; hostRef: import("./dto").FigureHostRef; takeStepToken?: string | null }) =>
    call<{ figure: import("./dto").FigureViewDto | null; help: import("./dto").FigureHelpDto }>("figure_open", { input }),
  figureManimOptIn: (input: { choice: "allow" | "decline" }) =>
    call<{ manimOptIn: "standing" | "declined" | "ask" | "unavailable" }>("figure_manim_opt_in", { input }),
  readerFigurePredict: (input: { figureId: string; predictionIndex: number; answer: string }) =>
    call<FigurePredictionResultDto>("reader_figure_predict", { input }),
  readerFigureExplain: (input: { predictionId: string; text: string }) =>
    call<FigurePredictionResultDto>("reader_figure_explain", { input }),
  // Adaptive difficulty AD2+AD3: the Reader's dose offer and its uptake rows
  // (an offer's row is written before it is shown), an LO's readiness lines,
  // and "why this item" for a served plan item. Desktop only.
  readerDoseOffer: (input: {
    extractionId: string;
    sectionId: string;
    visitId: string;
    boundaryChecksAvailable: boolean;
    cueDensityOff: boolean;
    skim: boolean;
    restoredSection: boolean;
    showingQuestionId?: string | null;
  }) => call<import("./dto").ReaderDoseOfferDto>("reader_dose_offer", { input }),
  readerDoseOfferEvent: (input: { drawId: string; event: import("./dto").ReaderDoseOfferEvent }) =>
    call<{ version: number; rowId: string | null; event: string; recorded: boolean }>("reader_dose_offer_event", { input }),
  adaptiveDifficultyReadiness: (input: { learningObjectId: string }) =>
    call<import("./dto").AdaptiveReadinessDto>("adaptive_difficulty_readiness", { input }),
  adaptiveDifficultyWhyItem: (input: { planPresentationId: string }) =>
    call<import("./dto").AdaptiveWhyItemDto>("adaptive_difficulty_why_item", { input }),
  // Reader workbench RW3a: a tap on a margin cue (open, check me, not relevant
  // and its undo) and the learner's cue preferences (density, a book off).
  readerCueAction: (input: { extractionId: string; cueId: string; action: ReaderCueAction; text?: string | null }) =>
    mutatingReader(call<ReaderCueActionDto>("reader_cue_action", { input })),
  // Reader workbench RW3b: discovered cues (desktop only).
  readerCueDiscovery: (input: { extractionId: string; sourceOpenId: string }) =>
    call<ReaderCueDiscoveryJobDto>("reader_cue_discovery", { input }),
  readerCueDiscoveryJob: (input: { jobId: string }) =>
    call<ReaderCueDiscoveryJobDto>("reader_cue_discovery_job", { input }),
  readerCueImpressions: (input: { extractionId: string; visitId: string; planId: string; entries: ReaderCueImpressionInput[] }) =>
    call<{ recorded: unknown[] }>("reader_cue_impressions", { input }),
  readerCueTap: (input: { extractionId: string; cueId: string; action: ReaderCueTapAction; planId: string; text?: string | null; visitId?: string | null }) =>
    mutatingReader(call<ReaderCueTapDto>("reader_cue_tap", { input })),
  readerCuePreferences: (input: { sourceId?: string | null } = {}) =>
    call<ReaderCuePreferencesDto>("reader_cue_preferences", { input }),
  readerSetCuePreferences: (input: {
    extractionId?: string | null;
    sourceId?: string | null;
    density?: CueDensity | null;
    sourceOff?: boolean | null;
    via: "footer" | "fewer" | "popover" | "settings" | "undo";
  }) => mutatingReader(call<ReaderCuePreferencesDto>("reader_set_cue_preferences", { input }), [TAG.settings]),
  readerAcceptProposal: (proposalId: string) =>
    mutatingReader(call<{ proposal: Record<string, unknown> }>("reader_accept_proposal", { input: { proposalId } }), [TAG.proposals, TAG.graph, TAG.library]),
  readerRejectProposal: (proposalId: string) =>
    mutatingReader(call<{ proposal: Record<string, unknown> }>("reader_reject_proposal", { input: { proposalId } }), [TAG.proposals, TAG.graph, TAG.library]),
  // reader.* (P3 slice 3: authoring + coach + maintenance, arcs + depth + primes, restoration)
  readerAuthorQA: (input: ReaderAuthorQAInput) =>
    mutatingReader(call<ReaderAuthoredCardDto>("reader_author_qa", { input }), [TAG.queue, TAG.proposals]),
  // Reader workbench RW2a (the resumable scratchpad): desktop only. A session
  // and its steps are learner work; only the submit writes an attempt.
  workbenchOpen: (input: WorkbenchOpenInput) =>
    mutatingReader(call<{ version: number; session: WorkbenchSessionDto; resumed: boolean }>("workbench_open", { input }), [TAG.queue, TAG.proposals]),
  workbenchSaveStep: (input: WorkbenchSaveStepInput) => call<WorkbenchSaveStepDto>("workbench_save_step", { input }),
  workbenchSetBook: (input: { sessionId: string; visible: boolean }) =>
    call<{ version: number; session: WorkbenchSessionDto }>("workbench_set_book", { input }),
  workbenchLeave: (input: { sessionId: string }) =>
    call<{ version: number; session: WorkbenchSessionDto }>("workbench_leave", { input }),
  workbenchAbandon: (input: { sessionId: string }) =>
    call<{ version: number; session: WorkbenchSessionDto }>("workbench_abandon", { input }),
  workbenchReopen: (input: { sessionId: string }) =>
    call<{ version: number; session: WorkbenchSessionDto }>("workbench_reopen", { input }),
  workbenchRefreshImport: (input: { sessionId: string }) =>
    mutatingReader(call<{ version: number; session: WorkbenchSessionDto }>("workbench_refresh_import", { input }), [TAG.queue]),
  workbenchBind: (input: { sessionId: string; practiceItemId: string }) =>
    call<{ version: number; session: WorkbenchSessionDto }>("workbench_bind", { input }),
  workbenchRetryImport: (input: { sessionId: string }) =>
    mutatingReader(call<{ version: number; session: WorkbenchSessionDto }>("workbench_retry_import", { input }), [TAG.queue, TAG.proposals]),
  // RW4b fix round 4 (R1): a picked exercise's owed learner pick, made,
  // served and recorded on the named problem by the server, idempotently.
  workbenchAdmit: (input: { sessionId: string; practiceSessionId?: string | null }) =>
    mutating([TAG.queue, TAG.proposals], call<WorkbenchAdmitDto>("workbench_admit", { input })),
  workbenchSubmit: (input: WorkbenchSubmitInput) =>
    mutating(ATTEMPT_TAGS, call<WorkbenchSubmitDto>("workbench_submit", { input })),
  workbenchSessionForAttempt: (input: { attemptId: string }) =>
    call<{ version: number; session: WorkbenchSessionDto | null }>("workbench_session_for_attempt", { input }),
  workbenchForItem: (input: { practiceItemId: string }) =>
    call<{ version: number; sessions: WorkbenchSummaryDto[] }>("workbench_for_item", { input }),
  workbenchForSource: (input: { extractionId: string }) =>
    call<{ version: number; sessions: WorkbenchSummaryDto[]; openSessionDays: number }>("workbench_for_source", { input }),
  // UX Phase 3: every source's open problems, for Today's threads.
  workbenchOpenProblems: () =>
    call<{ version: number; problems: WorkbenchOpenProblemDto[] }>("workbench_open_problems", { input: {} }),
  // Reader workbench RW2b + adaptive hints H3: "Check my work" and the help
  // ladder (jobs: the read that returns a ready check or hint shows it).
  workbenchCheck: (input: { sessionId: string }) => call<WorkbenchHelpJobDto>("workbench_check", { input }),
  workbenchSuggestHelp: (input: { sessionId: string; focusedStepId?: string | null }) =>
    call<WorkbenchHelpJobDto>("workbench_suggest_help", { input }),
  workbenchRequestHelp: (input: WorkbenchRequestHelpInput) =>
    call<WorkbenchHelpJobDto>("workbench_request_help", { input }),
  workbenchHelpJob: (jobId: string) => call<WorkbenchHelpJobDto>("workbench_help_job", { input: { jobId } }),
  workbenchCancelHelp: (jobId: string) => call<HintCancelDto>("workbench_cancel_help", { input: { jobId } }),
  workbenchAnswerDiscriminating: (input: { sessionId: string; questionAssistId: string; answerMd: string }) =>
    call<HintDiscriminateAnswerDto>("workbench_answer_discriminating", { input }),
  workbenchSetHelpStyle: (input: { sessionId: string; helpStyle: HelpStyle | null }) =>
    call<{ version: number; helpStyle: HelpStyle | null; storedHelpStyle: HelpStyle }>("workbench_set_help_style", { input }),
  workbenchHelpState: (input: { sessionId: string }) => call<WorkbenchHelpStateDto>("workbench_help_state", { input }),
  // Reader workbench RW2c: "Show me a similar example" (a job, read with
  // workbenchHelpJob), "another passage" (a learner pick, no search), and
  // "Compare with the book's method" after a correct Submit (its reveal on the
  // item is written before the reference comes back). Desktop only.
  workbenchShowExample: (input: { sessionId: string; focusedStepId?: string | null }) =>
    call<WorkbenchHelpJobDto>("workbench_show_example", { input }),
  workbenchAnotherPassage: (input: { sessionId: string; assistId: string }) =>
    call<WorkbenchAnotherPassageDto>("workbench_another_passage", { input }),
  workbenchCompareOffer: (input: { attemptId: string }) =>
    call<WorkbenchCompareOfferDto>("workbench_compare_offer", { input }),
  workbenchCompareMethods: (input: { attemptId: string }) =>
    call<WorkbenchCompareMethodsDto>("workbench_compare_methods", { input }),
  // Reader workbench RW6a: "Last time here" and Wrap up (pure reads), and the
  // three events (recap_shown, recap_dismissed, wrap_up_opened). Desktop only.
  readerRecap: (input: { extractionId: string; visitId?: string | null }) =>
    call<ReaderRecapDto>("reader_recap", { input }),
  readerRecapEvent: (input: { extractionId: string; event: ReaderRecapEvent; visitId?: string | null }) =>
    call<{ version: number; eventId: string; event: ReaderRecapEvent }>("reader_recap_event", { input }),
  readerWrapUp: (input: { extractionId: string; visitId?: string | null }) =>
    call<ReaderWrapUpDto>("reader_wrap_up", { input }),
  readerWrapUpOffer: () => call<ReaderWrapUpOfferDto>("reader_wrap_up_offer", { input: {} }),
  // Reader workbench RW6b part 1: cold follow-ups: undo with an optional
  // reason, undo all, restore (undo a retirement). Desktop only.
  readerFollowupUndo: (input: { commitmentId: string; reason?: string | null }) =>
    mutatingReader(call<{ version: number; commitmentId: string; disposition: string }>("reader_followup_undo", { input }),
      [TAG.queue]),
  readerFollowupUndoAll: (input: { digestId: string; reason?: string | null }) =>
    mutatingReader(call<{ version: number; digestId: string; undone: unknown[] }>("reader_followup_undo_all", { input }),
      [TAG.queue]),
  readerFollowupRestore: (input: { commitmentId: string }) =>
    mutatingReader(call<{ version: number; commitmentId: string; disposition: string }>("reader_followup_restore", { input }),
      [TAG.queue]),
  readerImportExercise: (input: ReaderImportExerciseInput) =>
    mutatingReader(call<ReaderExerciseImportReceiptDto>("reader_import_exercise", { input }), [TAG.queue, TAG.proposals]),
  readerExerciseImportStatus: (input: { batchId: string }) =>
    call<ReaderExerciseImportStatusDto>("reader_exercise_import_status", { input }),
  readerCoachLint: (input: { question: string; answer: string; level?: string }) =>
    call<ReaderCoachLintDto>("reader_coach_lint", { input }),
  readerArc: (input: { arcId?: string | null; commitmentId?: string | null; sourceId?: string | null }) =>
    call<ReaderArcDto>("reader_arc", { input }),
  readerSetDepthPolicy: (input: { arcId: string; policy: string }) =>
    mutatingReader(call<{ arcId: string; policy: string }>("reader_set_depth_policy", { input })),
  readerPauseArc: (input: { arcId: string; reason?: string | null }) =>
    mutatingReader(call<{ arcId: string; paused: boolean }>("reader_pause_arc", { input })),
  // adjudication.* (diagnosis adjudication store, §2 A4). `record` returns the
  // belief effect arm (d) actually applied; the overlay reports that, not the
  // effect the verdict implies.
  adjudicationQueue: (input?: { learningObjectId?: string | null; reasons?: string[] | null; limit?: number }) =>
    call<AdjudicationQueueDto>("adjudication_queue", { input: input ?? {} }),
  adjudicationRecord: (input: AdjudicationRecordInput) =>
    mutating(ATTEMPT_TAGS, call<AdjudicationRecordResultDto>("adjudication_record", { input })),
  adjudicationScoreboard: (groupBy: "version" | "queue_reason" | "none" = "version") =>
    call<AdjudicationScoreboardDto>("adjudication_scoreboard", { input: { groupBy } }),
  // WB3: Reading Path v3, Quest posture, Knowledge Map transparency, FormulaDAG & In-Text Flow,
  // Accumulating Pads & Craft, and Daily Adherence & Practice Craft.
  deskSetPosture: (input: { deskId: string; posture: "syllabus" | "quest" }) =>
    call<Record<string, unknown>>("desk_set_posture", { input }),
  goalSetPosture: (input: { goalId: string; posture: "syllabus" | "quest" }) =>
    call<Record<string, unknown>>("goal_set_posture", { input }),
  deskAssembleForIntent: (input: Record<string, unknown>) =>
    call<Record<string, unknown>>("desk_assemble_for_intent", { input }),
  pathDependencyTrace: (input: { goalId: string; targetLoId: string }) =>
    call<Record<string, unknown>>("path_dependency_trace", { input }),
  pathPassState: (input: { extractionId: string; sectionId: string; goalId?: string | null }) =>
    call<Record<string, unknown>>("path_pass_state", { input }),
  pathCompletePass1: (input: Record<string, unknown>) =>
    call<Record<string, unknown>>("path_complete_pass1", { input }),
  knowledgeMapProgressSummary: (input: { days?: number } = {}) =>
    call<Record<string, unknown>>("knowledge_map_progress_summary", { input }),
  knowledgeMapDeltaSnapshot: (input: { windowDays?: number } = {}) =>
    call<Record<string, unknown>>("knowledge_map_delta_snapshot", { input }),
  knowledgeMapCapabilityReceipts: (input: { facetOrLoId: string }) =>
    call<Record<string, unknown>>("knowledge_map_capability_receipts", { input }),
  knowledgeMapDependencyCone: (input: { loId: string }) =>
    call<Record<string, unknown>>("knowledge_map_dependency_cone", { input }),
  sourceFlowEnsureSymbols: (input: Record<string, unknown>) =>
    call<Record<string, unknown>>("source_flow_ensure_symbols", { input }),
  sourceFlowSymbolJob: (input: { jobId: string }) =>
    call<Record<string, unknown>>("source_flow_symbol_job", { input }),
  sourceFlowGetSymbols: (input: { extractionId: string; sectionId: string }) =>
    call<Record<string, unknown>>("source_flow_get_symbols", { input }),
  sourceFlowSectionBridge: (input: Record<string, unknown>) =>
    call<Record<string, unknown>>("source_flow_section_bridge", { input }),
  sourceFlowSkimFacets: (input: Record<string, unknown>) =>
    call<Record<string, unknown>>("source_flow_skim_facets", { input }),
  sourceFlowFluidPeek: (input: Record<string, unknown>) =>
    call<Record<string, unknown>>("source_flow_fluid_peek", { input }),
  sourceFlowCiteseeBadges: (input: Record<string, unknown>) =>
    call<Record<string, unknown>>("source_flow_citesee_badges", { input }),
  padCompareTableCreateFromCompare: (input: Record<string, unknown>) =>
    call<Record<string, unknown>>("pad_compare_table_create_from_compare", { input }),
  padCompareTableAddSource: (input: Record<string, unknown>) =>
    call<Record<string, unknown>>("pad_compare_table_add_source", { input }),
  padCompareTableAddRow: (input: Record<string, unknown>) =>
    call<Record<string, unknown>>("pad_compare_table_add_row", { input }),
  padCompareTableRefreshCell: (input: Record<string, unknown>) =>
    call<Record<string, unknown>>("pad_compare_table_refresh_cell", { input }),
  padSpokenTranscribe: (input: Record<string, unknown>) =>
    call<Record<string, unknown>>("pad_spoken_transcribe", { input }),
  padExportMarkdown: (input: { padId: string; format?: "markdown" | "org" }) =>
    call<Record<string, unknown>>("pad_export_markdown", { input }),
  padSyncCreate: (input: Record<string, unknown>) =>
    call<Record<string, unknown>>("pad_sync_create", { input }),
  padSyncUnlink: (input: { syncId: string }) =>
    call<Record<string, unknown>>("pad_sync_unlink", { input }),
  padLensList: (input: Record<string, unknown> = {}) =>
    call<Record<string, unknown>>("pad_lens_list", { input }),
  padLensSave: (input: Record<string, unknown>) =>
    call<Record<string, unknown>>("pad_lens_save", { input }),
  padLensDetectPatterns: (input: Record<string, unknown> = {}) =>
    call<Record<string, unknown>>("pad_lens_detect_patterns", { input }),
  padSalienceDrop: (input: Record<string, unknown>) =>
    call<Record<string, unknown>>("pad_salience_drop", { input }),
  padSalienceList: (input: Record<string, unknown> = {}) =>
    call<Record<string, unknown>>("pad_salience_list", { input }),
  padSaliencePromote: (input: Record<string, unknown>) =>
    call<Record<string, unknown>>("pad_salience_promote", { input }),
  notebookSandboxEval: (input: { code: string }) =>
    call<Record<string, unknown>>("notebook_sandbox_eval", { input }),
  adherenceLaunchSurface: (input: { today?: string | null } = {}) =>
    call<Record<string, unknown>>("adherence_launch_surface", { input }),
  adherenceSetPauseDay: (input: { day: string; action?: "pause" | "cancel"; reason?: string; note?: string | null }) =>
    call<Record<string, unknown>>("adherence_set_pause_day", { input }),
  adherenceSetCliffhanger: (input: { text: string; sessionId?: string | null; deskId?: string | null; goalId?: string | null }) =>
    call<Record<string, unknown>>("adherence_set_cliffhanger", { input }),
  adherenceAmbientThread: (input: { today?: string | null } = {}) =>
    call<Record<string, unknown>>("adherence_ambient_thread", { input }),
  adherenceWrapUpSummary: (input: { sessionId?: string | null; today?: string | null } = {}) =>
    call<Record<string, unknown>>("adherence_wrap_up_summary", { input }),
  practiceDeferNotNow: (input: { practiceItemId: string; sessionId?: string | null; submissionId?: string | null }) =>
    call<Record<string, unknown>>("practice_defer_not_now", { input }),
  practiceRecordReaction: (input: { attemptId: string; reaction: "parroting" | "fuzzy_why" | "wall_of_text" | "already_solid" }) =>
    call<Record<string, unknown>>("practice_record_reaction", { input }),
  practiceMotivationAnchor: (input: { practiceItemId: string; attemptId: string }) =>
    call<Record<string, unknown>>("practice_motivation_anchor", { input }),
  figureOverlayLearnerStep: (input: Record<string, unknown>) =>
    call<Record<string, unknown>>("figure_overlay_learner_step", { input })
};
