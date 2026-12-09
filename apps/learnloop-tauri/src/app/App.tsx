import { listen } from "@tauri-apps/api/event";
import { lazy, Suspense, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import { CheckDesk, LIVE_CHECK_TRANSPORT } from "../screens/desks/checks/controller";
import { CheckOpenGate, checkGateOf, useNoticesClearedWhenACheckHolds } from "./checkGate";
import { flushSync } from "react-dom";
import { api } from "../api/client";
import { NO_ASK_NOT_YET, NO_ASK_TEACH_BACK, quickCheckNothingToAsk } from "../copy/refusals";
import { LESSON_KEPT } from "./todayCause";
import type { AddSourceItemDto, AiConnectionDto, AppSnapshot, AttemptProgress, CommandError, ProbeBlockEndDto, ReviewCountsDto, RuntimeHealth, SessionEndSummary, SessionSnapshot, SourceLibraryCard } from "../api/dto";
import { AskOverlay, type AskTarget } from "../components/AskOverlay";
import { setNextReaderVisitInitiator } from "../screens/reader/activity";
import { DockedAsk } from "../components/DockedAsk";
import { AddPopover, DropOverlay, addedItemDestination, pastExamKeptLine, useAddSource } from "../components/AddSource";
import { ConnectAISheet } from "../components/ConnectAI";
import { answerAiOk, useAiOkAsked } from "./aiOk";
import { PlanFallbackOffer } from "../components/PlanFallbackOffer";
import { SessionElsewherePrompt } from "../components/SessionElsewherePrompt";
import { SessionMovedBanner } from "../components/SessionMovedBanner";
import { pickSourceFiles, useSourceFileDrop } from "../components/useSourceFileDrop";
import { LibraryPlace, type LibraryView } from "../screens/LibraryPlace";
import { useGlobalAdd } from "./useGlobalAdd";
import { CommandPalette, type PaletteCommand } from "../components/CommandPalette";
import { GoalWizard } from "../components/GoalWizard";
import { KeyboardHelp } from "../components/KeyboardHelp";
import { NoticeHost } from "../components/NoticeHost";
import { UnderTheHoodScreen } from "../screens/UnderTheHoodScreen";
import { CalibrationTool, DataTool, InspectorTool, MistakesTool, SpendTool } from "../screens/underhood/tools";
import { InspectorOverlay } from "../components/InspectorOverlay";
import { SessionFinishHud } from "../components/SessionFinishHud";
import { EmptyPlaceholder, TerminalFrame, type NavBadgeCounts, type TopTab } from "../components/ui";
import { COLOR, FONT_MONO } from "../components/term";
import { CalibrationScreen } from "../screens/CalibrationScreen";
import { DiagnosticReviewScreen } from "../screens/DiagnosticReviewScreen";
import { FeedbackScreen } from "../screens/FeedbackScreen";
import type { RedoContext } from "../screens/feedback/FeedbackSurface";
import { MaintenanceScreen } from "../screens/MaintenanceScreen";
import { SettingsOverlay } from "../screens/SettingsScreen";
import { PracticeScreen } from "../screens/PracticeScreen";
import { RepairScreen } from "../screens/RepairScreen";
import { ReviewScreen } from "../screens/ReviewScreen";
import { StartScreen } from "../screens/StartScreen";
import { NEEDS_SESSION, addNotice, dismissNotice, noticeAfterSessionBegins, placeNotice, resolveNotices, sessionNotice, type NoticeInput, type ShellNotice } from "./notices";
import { matchShellKey, type KeyAction } from "./keymap";
import { ShellChromeRoot } from "./ShellChromeRoot";
import {
  PLACES,
  isTabTool,
  placeOfTab,
  rememberBook,
  rememberPlace,
  rememberTool,
  rememberedBook,
  rememberedPlace,
  rememberedTool,
  tabForPlace,
  uthTool,
  uthToolOfTab,
  visibleUthTools,
  type Place,
  type ShellMode,
  type UthToolId
} from "./shell";
import { open as openDialog } from "@tauri-apps/plugin-dialog";
import { TodayScreen } from "../screens/TodayScreen";
import { TodayPlace } from "../screens/today/TodayPlace";
import { LessonOfferPage } from "../screens/today/LessonOfferPage";
import { lessonEntryFor } from "../screens/today/SomethingElse";
import { implicitSessionMinutes } from "./todayPlan";
import { OpenInSource } from "../components/OpenInSource";
import { QuickAddDialog } from "../components/QuickAddDialog";
import { NewVaultWizard } from "../components/NewVaultWizard";
import type { ReaderCheckMeRequest, ReaderExerciseRequest, ReaderOpenSource } from "../screens/desks/source/types";
import { keepReaderReturn, readerCheckOffer, returnsToReader, type ReaderReturn } from "./readerCheck";
import { consumeShown, readerTargetBack, readerWorkbenchCheck, sessionAfterWorkbenchSubmit, workbenchReturn } from "./readerWorkbench";
import { algoConfig, setRenderedShell } from "./algoConfig";
import type { LessonEntry } from "../screens/LessonScreen";
import { useCheckHandoff } from "./checkHandoff";
import type { ReaderWorkbenchCheck, ReaderWorkbenchProps, ReaderWorkbenchResume } from "../screens/reader/useReaderWorkbench";
import { AdjudicationOverlay } from "../components/AdjudicationOverlay";
import { setAlgoConfig } from "./algoConfig";
import { isTypingTarget } from "./keyboard";
import { notifyQueueChanged, subscribeQueueChanged } from "../queueEvents";
import { revisionPollHeld, useQueueRevisionPoll } from "./useQueueRevisionPoll";
import { adoptMovedSession, startSessionOrAsk } from "./sessionHandoff";
import { setSessionMoved, useSessionMoved, type SessionMoved } from "./sessionMoved";
import { clear as clearQueryCache, invalidateAll as invalidateAllQueries } from "../api/queryCache";
import { clearPdfDocuments } from "../components/pdfDocumentCache";
import { noteActiveVault, selectWithDraftFlush } from "./vaultTransition";
import { todayQueueInput } from "./autoAdvance";
import { planStepAction, readerTargetForReading, servedForExplicitStep, useDailyPlan } from "./dailyPlan";
import { readerTargetForRestoration } from "./intentCheck";
import { PlanReadingBanner } from "../components/PlanReadingBanner";
import type { DailyPlanDto, IntentRestorationDto, PlanLessonOfferStepDto, PlanReadingDto, PlanStepDto, SomethingElseChosenDto, WorkbenchOpenProblemDto } from "../api/dto";
import {
  planPresentationForServe,
  proposalOriginForServe,
  schedulerCandidateForServe,
  type PracticeOffer,
  type ProposalOrigin
} from "./practiceOffer";
import { restoredPracticeDraft, type PracticeDraftMirror } from "./practiceDraft";
import { ScreenErrorBoundary } from "./ScreenErrorBoundary";
import { recordRecentVault, removeRecentVault } from "./recentVaults";
import { feedbackOrigin, simplePracticeFeedback } from "./practiceFeedback";
import { RETRY_RAN, errorMessage, getCommandError, type ErrorReport, type NoticeRetry } from "../errors";
import { wrapUpOfferArmed, type WrapUpLanding } from "./wrapUpOffer";
import { WrapUpOffer } from "../screens/reader/WrapUpOffer";
import { lessonRecovery } from "../screens/lessonRecovery";

/** UX-6: the palette's Ask with nothing here to ask about (a notice about this place). */
const NOTHING_TO_ASK = "Nothing here to ask about: open a question, feedback or a note first.";

type OpenSourceTarget = {
  extractionId: string;
  spanId: string;
  context?: string;
  entityType?: string | null;
  entityId?: string | null;
};

const DeskShell = lazy(() => import("../screens/desks/DeskShell").then((module) => ({ default: module.DeskShell })));
const LessonScreen = lazy(() => import("../screens/LessonScreen").then((module) => ({ default: module.LessonScreen })));
const GraphScreen = lazy(() => import("../screens/GraphScreen").then((module) => ({ default: module.GraphScreen })));
const LessonsPage = lazy(() => import("../screens/lessons/LessonsPage").then((module) => ({ default: module.LessonsPage })));
const IngestScreen = lazy(() => import("../screens/IngestScreen").then((module) => ({ default: module.IngestScreen })));
const ExamScreen = lazy(() => import("../screens/ExamScreen").then((module) => ({ default: module.ExamScreen })));
const ProposalsScreen = lazy(() => import("../screens/ProposalsScreen").then((module) => ({ default: module.ProposalsScreen })));
const RegistryReviewScreen = lazy(() => import("../screens/RegistryReviewScreen").then((module) => ({ default: module.RegistryReviewScreen })));
// UX Phase 2: Under the hood's Analyst views and Files mount these unchanged.
const KnowledgeMapView = lazy(() => import("../screens/KnowledgeMapScreen").then((module) => ({ default: module.KnowledgeMapView })));
const LibraryScreen = lazy(() => import("../screens/LibraryScreen").then((module) => ({ default: module.LibraryScreen })));

type TodayStage = "queue" | "practice" | "feedback" | "blockReview" | "offer";

type VaultFilesChangedEvent = {
  root: string;
  changedPaths: string[];
  refresh: {
    mode?: "noop" | "stale" | "incremental" | "full";
    practiceItemCount?: number;
    snapshot?: AppSnapshot;
    error?: { code: string; message: string };
  };
};

export function App() {
  const [snapshot, setSnapshot] = useState<AppSnapshot | null>(null);
  const [startupError, setStartupError] = useState<string | null>(null);
  const [reviewCounts, setReviewCounts] = useState<ReviewCountsDto | null>(null);
  const [session, setSession] = useState<SessionSnapshot | null>(null);
  const [tab, setTab] = useState<TopTab>("start");
  // RW6a (spec §9.1, UX S11): the wrap-up offer shows where the learner lands
  // after leaving the Reader -- Today or the library -- for that one view.
  const [wrapUpLanding, setWrapUpLanding] = useState<{ tab: WrapUpLanding; seq: number } | null>(null);
  const previousTabRef = useRef<TopTab>(tab);
  // Skim is the mute button (UX §4.12): a Reader left while skimming offers
  // nothing where the learner lands (review F9).
  const readerSkimmingRef = useRef(false);
  const noteReaderSkimming = useCallback((muted: boolean) => {
    readerSkimmingRef.current = muted;
  }, []);
  useEffect(() => {
    const previous = previousTabRef.current;
    previousTabRef.current = tab;
    if (previous === tab) return;
    // UX Phase 2: in the simple shell Start is Today (until Phase 3 merges
    // them), so leaving the Reader for it lands on Today.
    const landing = shellRef.current === "simple" && tab === "start" ? "today" : tab;
    const armed = wrapUpOfferArmed(previous, landing) && !readerSkimmingRef.current;
    setWrapUpLanding(armed ? { tab: landing as WrapUpLanding, seq: Date.now() } : null);
  }, [tab]);
  // Registry review (§5.7) + Open-in-source (§9.2) + Quick add (§1) surfaces.
  const [registrySubjectId, setRegistrySubjectId] = useState<string | null>(null);
  // The Reader unmounts on every tab switch; the open source is kept here so
  // returning to the tab resumes it (its reads come from the query cache).
  const [readerSource, setReaderSource] = useState<ReaderOpenSource | null>(null);
  // The book open now, for the startup restore (it must not replace a book
  // the learner opened while the library list was loading).
  const readerSourceRef = useRef<ReaderOpenSource | null>(null);
  readerSourceRef.current = readerSource;
  // The book being read on the desks (their report: the focused book window, else the one focused last), or null with
  // none open; undefined until the desks first report in this library. Kept while the desks are not shown.
  const [deskBook, setDeskBook] = useState<{ sourceId: string; title: string } | null | undefined>(undefined);
  // Before the desks report, the book the app restored at startup (the remembered one) stands for it (RDX-3).
  const readingBook = deskBook !== undefined ? deskBook : readerSource ? { sourceId: readerSource.card.sourceId, title: readerSource.card.title } : null;
  // Bumped when the shell opens a book on purpose (Add, the shelf's Continue),
  // so a Reader already showing another book remounts on the new one.
  const [readerOpenSeq, setReaderOpenSeq] = useState(0);
  // TE2 landing ruling R2: the words a lesson's "Look in my library" opens the Reader's library search on. Read
  // once, by the Reader that mounts for it (its readerOpenSeq), so a later remount starts with an empty box.
  const [readerLibrarySearch, setReaderLibrarySearch] = useState<{ phrase: string; seq: number } | null>(null);
  // UX Phase 3: Today's "resume ▸" on an unfinished problem, for the Reader.
  const [readerResume, setReaderResume] = useState<ReaderWorkbenchResume | null>(null);
  // Each request from the palette to open the Reader's Ask (Codex review F5).
  const [readerAskRequest, setReaderAskRequest] = useState(0);
  // UX Phase 1 (docs/specs/ux_learnloop_v1.md §6): Add, the shelf, connect once.
  const [libraryView, setLibraryView] = useState<LibraryView>("books");
  const [addOpen, setAddOpen] = useState(false);
  const [connectOpen, setConnectOpen] = useState(false);
  // A request the sidecar refused for want of the one OK to use AI opens the same sheet (app/aiOk.ts).
  const aiOkAsked = useAiOkAsked();
  const [aiConnection, setAiConnection] = useState<AiConnectionDto | null>(null);
  // A link just added opens in the Reader once its text is ready.
  const [openWhenReady, setOpenWhenReady] = useState<string | null>(null);
  // Daily-loop DL1 (§6.10): the reader opened by a plan's reading block.
  const [planReading, setPlanReading] = useState<{ reading: PlanReadingDto; estMinutes: number | null } | null>(null);
  const [openSource, setOpenSource] = useState<OpenSourceTarget | null>(null);
  const [quickAddOpen, setQuickAddOpen] = useState(false);
  const [quickAddGuided, setQuickAddGuided] = useState(false);
  const [quickAddDefaultSubjectId, setQuickAddDefaultSubjectId] = useState<string | null>(null);
  const [ingestGuideActive, setIngestGuideActive] = useState(false);
  const [newVaultOpen, setNewVaultOpen] = useState(false);
  const [todayStage, setTodayStage] = useState<TodayStage>("queue");
  // IH1: the lesson offer feedback's Next resolved to (its page shows while todayStage is "offer").
  const [planOffer, setPlanOffer] = useState<PlanLessonOfferStepDto | null>(null);
  // Daily-loop DL1: while the finite plan serves (mvp-0.14, plan.enabled),
  // feedback's Next follows it. Shares Today's cache entry.
  const dailyPlanQuery = useDailyPlan(session?.sessionId ?? null, Boolean(session));
  const planServing = dailyPlanQuery.data?.enabled === true && dailyPlanQuery.data.plan !== null;
  // IH2: a plan read after the offer page opened that no longer has the offer's block current has moved past it. The read
  // the page opened beside may be older than the offer, so only a later one says so.
  const planAtOffer = useRef<{ blockId: string; read: DailyPlanDto | undefined } | null>(null);
  useEffect(() => {
    if (todayStage !== "offer" || !planOffer) {
      planAtOffer.current = null;
      return;
    }
    const read = dailyPlanQuery.data;
    if (planAtOffer.current?.blockId !== planOffer.blockId) {
      planAtOffer.current = { blockId: planOffer.blockId, read };
      return;
    }
    if (dailyPlanQuery.refreshing || read === planAtOffer.current.read || !read?.plan) return;
    if (read.plan.currentBlockId !== planOffer.blockId) {
      setPlanOffer(null);
      setTodayStage("queue");
    }
  }, [todayStage, planOffer, dailyPlanQuery.data, dailyPlanQuery.refreshing]);
  // The plan banner belongs to the reading step that opened the reader.
  useEffect(() => {
    if (tab !== "reader") setPlanReading(null);
  }, [tab]);
  const [practiceItemId, setPracticeItemId] = useState<string | null>(null);
  const [practiceOffer, setPracticeOffer] = useState<PracticeOffer | null>(null);
  // The current practice item is a primed retry (opened from the feedback
  // screen's source panel); the submit carries primed=true to the backend.
  const [primedRetry, setPrimedRetry] = useState(false);
  // Fix 3 guided partial redo: when set, PracticeScreen renders the preserved
  // learner work read-only and the learner rewrites only the failed portion;
  // the composed answer is submitted primed on the SAME item.
  const [redoContext, setRedoContext] = useState<RedoContext | null>(null);
  const [attemptId, setAttemptId] = useState<string | null>(null);
  // §5.7: the unified Diagnostic Check review, shown instead of single-attempt
  // feedback when a probe block just closed (releasedFeedback covers every
  // attempt in the block).
  const [blockReview, setBlockReview] = useState<{
    blockEnd: ProbeBlockEndDto;
    learningObjectId: string;
    learningObjectTitle: string;
  } | null>(null);
  // The practice-exam overlay: when set, ExamScreen takes over the body (entered
  // only from the goal banner, exited back to the today tab). Not a nav tab.
  const [examGoalId, setExamGoalId] = useState<string | null>(null);
  // The active §5.9 calibration session: when set, CalibrationScreen pre-empts
  // the tab body (like the exam overlay) except while a practice/feedback round
  // for its next target is in flight — coming back from that round remounts the
  // screen, which refreshes progress. Entered from the command palette.
  const [calibrationSessionId, setCalibrationSessionId] = useState<string | null>(null);
  // Teacher TE1: the open lesson ("Teach me this" on a topic or a Reader selection), shown over the shell.
  const [lessonEntry, setLessonEntry] = useState<LessonEntry | null>(null);
  // Reader workbench RD9a: a lesson asked for while the desks are the current place opens in a window there (each
  // ask once, by its seq) instead of over the shell.
  const [deskLessonRequest, setDeskLessonRequest] = useState<{ seq: number; entry: LessonEntry; vault: string } | null>(null);
  // A desk window's quick question, asked on the lesson screen: settled when that screen closes (back to the tab).
  const probeReturn = useRef<(() => void) | null>(null);
  const openProbeScreen = useCallback((lessonId: string) => new Promise<void>((resolve) => {
    probeReturn.current?.();
    probeReturn.current = resolve;
    setLessonEntry({ kind: "resume", lessonId });
  }), []);
  // Learner field F2: the overlay is a "Check what I already know" quick check.
  // Its answers return straight to the check (results are revealed at the end),
  // instead of opening feedback after each one.
  const [quickCheckActive, setQuickCheckActive] = useState(false);
  const [inspectorId, setInspectorId] = useState<string | null>(null);
  // Review is a command overlay (`learnloop diff`), not a body-replacing tab.
  // Keep the current screen mounted beneath it just as `learnloop show` does.
  const [reviewOpen, setReviewOpen] = useState(false);
  // Settings is also a command-style overlay. In particular, opening it while
  // practicing or reading must not unmount the active screen beneath it.
  const [settingsOpen, setSettingsOpen] = useState(false);
  // Settings opened for the advanced choices (Connect's "Other (advanced)", Under the hood's routes) opens with its
  // details shown; every other way in shows the learner's own choices first.
  const [settingsDetails, setSettingsDetails] = useState(false);
  useEffect(() => {
    if (!settingsOpen) setSettingsDetails(false);
  }, [settingsOpen]);
  // Diagnosis adjudication (§2 A4) is a command overlay too: the supply step for
  // the eval store, opened over whatever screen is mounted.
  const [adjudicateOpen, setAdjudicateOpen] = useState(false);
  const [libraryFocus, setLibraryFocus] = useState<{ patchId: string; itemId: string } | null>(null);
  const [proposalFocusPatchId, setProposalFocusPatchId] = useState<string | null>(null);
  const [ingestJobId, setIngestJobId] = useState<string | null>(null);
  const [libraryFilePath, setLibraryFilePath] = useState<string | null>(null);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [paletteEntityIds, setPaletteEntityIds] = useState<string[]>([]);
  const [palettePracticeItemIds, setPalettePracticeItemIds] = useState<string[]>([]);
  const [toast, setToast] = useState<string | null>(null);
  // UX Phase 2 (§7.9): the simple shell's notices; classic keeps `toast`.
  const [notices, setNotices] = useState<ShellNotice[]>([]);
  // UX Phase 2 (§5.2): the Under-the-hood tool on screen when it isn't one
  // of the old tabs (those are their own tab), and Keyboard & help.
  const [uthToolState, setUthToolState] = useState<UthToolId>(() => rememberedTool());
  const [keysHelpOpen, setKeysHelpOpen] = useState(false);
  const [goalWizardOpen, setGoalWizardOpen] = useState(false);
  const [finishSummary, setFinishSummary] = useState<SessionEndSummary | null>(null);
  const [askTarget, setAskTarget] = useState<AskTarget | null>(null);
  // Today unmounts when navigating to another tab. Keep this dismissal at the
  // app/session level so the no-goal decay banner stays dismissed when the
  // learner returns during the same practice session.
  const [todayNoGoalBannerDismissed, setTodayNoGoalBannerDismissed] = useState(false);
  // In-memory mirror of the practice draft, reported by PracticeScreen when it
  // unmounts. The backend checkpoint is also updated, but `session.checkpoint`
  // is only loaded at startup — without this mirror, esc-ing to Today and
  // re-opening the same question mid-session would show an empty editor.
  const [localDraft, setLocalDraft] = useState<PracticeDraftMirror | null>(null);
  const onPracticeDraft = useCallback((draft: PracticeDraftMirror) => setLocalDraft(draft), []);
  // Mobile M2a: the session came back from a phone; the open question reopens on its checkpoint.
  const [handoffEpoch, setHandoffEpoch] = useState(0);
  const sessionMoved = useSessionMoved();
  const [libraryNoteId, setLibraryNoteId] = useState<string | null>(null);
  // F6 Repair (§4.10): a detail overlay launched with a misconception id. Not a
  // tab. openRepair is the App-level entry point — wire it to Feedback's "repair
  // this" and Today cards as well (pass onRepair={openRepair}).
  const [repairMisconceptionId, setRepairMisconceptionId] = useState<string | null>(null);
  // The cause factor the repair was opened for, when the opener knew it.
  const [repairFactorId, setRepairFactorId] = useState<string | null>(null);
  // A primed item handed off from the repair overlay while NO session was open.
  // Practice needs a session, but discarding the id here stranded the repair
  // episode in `treatment` forever (it is never reused). Stash it, route the
  // learner to session start, and resume the primed retry when a session begins.
  const [pendingPrimedItemId, setPendingPrimedItemId] = useState<string | null>(null);
  // RW3a: "check me" on a Reader margin cue -- the item it opened (back from
  // its practice or feedback returns to the passage) and one waiting for a
  // session to begin.
  const [readerReturn, setReaderReturn] = useState<ReaderReturn | null>(null);
  const [pendingCheckMe, setPendingCheckMe] = useState<ReaderCheckMeRequest | null>(null);
  // RW2a (UX S6): back from a Reader workbench attempt's feedback opens its
  // problem read-only in the Reader; cleared once the Reader has shown it.
  const [readerWorkbenchAttempt, setReaderWorkbenchAttempt] = useState<string | null>(null);
  // RW2a (D40): a cue's "check me", picked and served, waiting for the Reader
  // to open it in the working posture with the book hidden.
  const [readerCheck, setReaderCheck] = useState<ReaderWorkbenchCheck | null>(null);
  // RW4b: "use this one" on a textbook exercise, waiting for the Reader to
  // open it (its source open) or for a session to begin; and the card it came
  // from, kept so its admitted item opens as that exercise's learner pick.
  const [readerExercise, setReaderExercise] = useState<ReaderExerciseRequest | null>(null);
  const [pendingExercise, setPendingExercise] = useState<ReaderExerciseRequest | null>(null);
  // Same stash-and-resume for a guided redo begun with NO session open:
  // start_guided_redo has already committed the repair episode to treatment on
  // the redo item, so dropping the DTO here would strand that episode exactly
  // like a discarded primed handoff. Stash it, route to session start, resume.
  const [pendingRedo, setPendingRedo] = useState<RedoContext | null>(null);
  const startupStartedRef = useRef(false);
  // Whether the practice screen is currently a teach-back conversation. Only
  // PracticeScreen knows the item's mode; it reports it up so the
  // command-palette ask path can refuse to open the tutor mid-transcript.
  const teachBackActiveRef = useRef(false);
  // Practice reports whether its diagnostic contract has been verified and
  // permits tutor assistance. Default closed so command-palette Ask cannot
  // race the mount-time contract RPC.
  const practiceAskAllowedRef = useRef(false);
  const onTeachBackActive = useCallback((active: boolean) => {
    teachBackActiveRef.current = active;
  }, []);
  const onPracticeAskAllowed = useCallback((allowed: boolean) => {
    practiceAskAllowedRef.current = allowed;
  }, []);
  // The open practice screen's ask state (opened-at and whether an answer was
  // started), so the command-palette ask carries it too: help before work
  // holds there as it does for the screen's own ask.
  const practiceAskStateRef = useRef<(() => { openedAtMs: number; attemptProgress: AttemptProgress; workMd?: string }) | null>(null);
  const onPracticeAskState = useCallback(
    (reader: (() => { openedAtMs: number; attemptProgress: AttemptProgress; workMd?: string }) | null) => {
      practiceAskStateRef.current = reader;
    },
    []
  );
  // Reader CA2: the practice screen's own Ask (the docked panel, or inline
  // in steps) while the panel is on; the palette opens it instead of the overlay.
  const practiceAskOpenRef = useRef<(() => void) | null>(null);
  const onPracticeAskOpener = useCallback((open: (() => void) | null) => {
    practiceAskOpenRef.current = open;
  }, []);

  // UX Phase 2's switch, read from the snapshot. Until the current library's
  // snapshot has named it, the app is the base shell exactly (classic): its
  // nav, its keys and its toast (fix round 3, whole-stage verify
  // 20261021-130232-Uk06Al item 3). A per-machine cache of the last shell let
  // a stale "simple" run simple keys before a classic library had loaded, so
  // there is none: only the snapshot is authoritative.
  const shell: ShellMode = snapshot ? algoConfig().shell : "classic";
  // Mirrored for what follows the shell on screen (key scopes, the screens'
  // target rule), so the loading and startup-error frames are classic too
  // (fix round 6). Set while rendering, so children drawn in the same pass
  // read it, and again after each commit: React.StrictMode (the dev app)
  // runs every effect's cleanup once right after mounting, and a mount-only
  // effect then left the mirror cleared. Cleared when the App unmounts.
  setRenderedShell(shell);
  useEffect(() => {
    setRenderedShell(shell);
    return () => setRenderedShell(null);
  }, [shell]);
  const shellRef = useRef<ShellMode>(shell);
  shellRef.current = shell;
  const simple = shell === "simple";
  // UX Phase 3 (§7.1, §10 3.2): sessions are implicit in the simple shell.
  // The session the shell knows now, ahead of the render that shows it (an
  // implicit start or Begin sets it at once), so a continuation never starts
  // a second one.
  const sessionRef = useRef<SessionSnapshot | null>(session);
  sessionRef.current = session;
  const implicitStartRef = useRef<Promise<SessionSnapshot | null> | null>(null);
  // Landing (F7): the one start_session in flight, whoever asked for it
  // (Today's Begin, a list pick, an implicit start). A second caller joins it,
  // because a second start would close the first, seconds-old session.
  const pendingStartRef = useRef<Promise<SessionSnapshot | null> | null>(null);
  // UX Phase 3 fix round 1 (F1): which vault the shell is on. A vault change
  // bumps it before the selection is sent, so an implicit start begun on the
  // old vault (and whatever its action does next) stops at its next step
  // instead of starting, installing or acting on a session in the new one.
  const vaultGenRef = useRef(0);
  // Fix round 2 (F1, re-review): how many vault changes are under way, from
  // their first step until the replacement vault has loaded. The old vault's
  // screen stays on show while the selection is sent, and anything it sends
  // after that reaches the new vault, so no session starts in that window.
  const vaultChangesRef = useRef(0);

  const pushNotice = useCallback((input: NoticeInput) => setNotices((list) => addNotice(list, input)), []);
  // UX-6: a notice about one place leaves when the learner moves to another.
  useEffect(() => {
    setNotices((list) => resolveNotices(list, "place"));
  }, [tab]);
  // An error: classic's red toast, or the simple shell's red error. A screen
  // may hand over the rejection and a retry (Codex review F3): the error then
  // shows its code under details, and Try again when the sidecar said it is
  // retryable. Classic shows the sentence, as before.
  const onError = useCallback(
    (message: string, report?: ErrorReport) => {
      if (shellRef.current === "classic") {
        setToast(message);
        return;
      }
      const command = report?.error === undefined ? null : getCommandError(report.error);
      const code = command?.code ?? null;
      // Try again only for a retryable failure whose report names its source
      // and a self-contained retry (fix round 3).
      if (command?.retryable && report?.retry && report.source) {
        pushNotice({ kind: "error", text: message, code, retry: report.retry, source: report.source });
      } else {
        pushNotice({ kind: "error", text: message, code, source: report?.source ?? null });
      }
    },
    [pushNotice]
  );
  // A notice: classic's toast (as before), or a neutral notice that leaves
  // by itself and waits while the Reader has a book open.
  const notify = useCallback(
    (message: string) => {
      if (shellRef.current === "classic") setToast(message);
      else pushNotice({ kind: "notice", text: message });
    },
    [pushNotice]
  );
  // A diagnostic check's hand-offs open a lesson on its topic, or the caller's tutor opening (checkHandoff.ts).
  const { teachFromCheck, openFailed: lessonFromCheckFailed } = useCheckHandoff(setLessonEntry, notify, lessonEntry);
  // An error from an action the shell can run again: Try again when the
  // sidecar says it is retryable (simple shell). Classic shows the message.
  const reportError = useCallback(
    (error: unknown, fallback: string, action?: { source: string; retry: NoticeRetry }) => {
      const message = errorMessage(error, fallback);
      if (shellRef.current === "classic") {
        setToast(message);
        return;
      }
      const command = getCommandError(error);
      const code = command?.code ?? null;
      if (command?.retryable && action) pushNotice({ kind: "error", text: message, code, retry: action.retry, source: action.source });
      else pushNotice({ kind: "error", text: message, code, source: action?.source ?? null });
    },
    [pushNotice]
  );
  // "Start a session first": resolved, and gone, once a session begins.
  const needSession = useCallback(
    (need: keyof typeof NEEDS_SESSION) => {
      if (shellRef.current === "classic") setToast(NEEDS_SESSION[need]);
      else pushNotice(sessionNotice(need));
    },
    [pushNotice]
  );
  // Settings shows one message, the newest. Closing Settings or clicking that
  // message dismisses only it (fix round 2, whole-stage verify
  // 20261021-114726-Jrt7sA item 2): the queue keeps every unresolved error
  // and every notice not yet delivered. Classic clears its one toast, as before.
  const settingsNotice: ShellNotice | null = simple ? notices[notices.length - 1] ?? null : null;
  const settingsNoticeId = settingsNotice?.id ?? null;
  const dismissSettingsNotice = useCallback(() => {
    if (shellRef.current === "classic") {
      setToast(null);
      return;
    }
    if (settingsNoticeId) setNotices((list) => dismissNotice(list, settingsNoticeId));
  }, [settingsNoticeId]);
  const onPaletteEntities = useCallback((ids: { inspectIds: string[]; practiceItemIds: string[] }) => {
    setPaletteEntityIds(ids.inspectIds);
    setPalettePracticeItemIds(ids.practiceItemIds);
  }, []);

  const refreshAiConnection = useCallback(() => {
    api.getAiConnection().then(setAiConnection, () => setAiConnection(null));
  }, []);

  // First run (§6.1): a library with nothing in it opens on the Library's
  // welcome — one place to drop a book — instead of an empty Start screen.
  const landOnLibraryIfEmpty = useCallback(async (appSnapshot: AppSnapshot) => {
    if ((appSnapshot.vault?.counts.learningObjects ?? 0) > 0) return;
    try {
      const library = await api.getSourceLibrary();
      if (library.sources.length === 0 && (library.pending?.length ?? 0) === 0) {
        setLibraryView("books");
        setTab("library");
      }
    } catch {
      /* The shelf says so itself if the library cannot be read. */
    }
  }, []);

  // UX Phase 2: open where the learner was last (simple shell, per machine).
  const restoreLastPlace = useCallback(async (appSnapshot: AppSnapshot) => {
    const place = rememberedPlace();
    if (place === "underhood") {
      const tool = rememberedTool();
      setUthToolState(tool);
      setTab(isTabTool(tool) ? tool : "underhood");
    } else if (place === "reader") {
      setTab("reader");
    } else if (place) {
      setTab(tabForPlace(place, Boolean(appSnapshot.activeSession)));
    }
    // The book open in the Reader comes back whatever the landing place (fix
    // round 4, whole-stage verify 20261021-134216-8mdDfN item 3): restarting
    // on Progress, Alt+3 and "Continue reading" open the last book, not the
    // shelf. Only a Reader that has not been given a book yet takes it.
    const root = appSnapshot.vault?.root;
    const sourceId = root ? rememberedBook(root) : null;
    if (!sourceId) return;
    try {
      const card = (await api.getSourceLibrary()).sources.find((entry) => entry.sourceId === sourceId);
      if (card) {
        if (!readerSourceRef.current) {
          setReaderSource({ card, spanId: null });
          setReaderOpenSeq((seq) => seq + 1);
          // The book the app reopened is this library's remembered book now: the desks saying no book is open (the
          // learner closed it, even before the desks first reported it, as under a check's hold) forgets it, so the
          // next start opens the shelf. Ordered by the reports, not by when the first one arrives.
          rememberedBookRef.current = root ?? null;
        }
      }
    } catch {
      /* The Reader shows the shelf instead. */
    }
  }, []);


  const loadInitialVault = useCallback(async () => {
    setStartupError(null);
    try {
      const appSnapshot = await api.loadVault();
      // Writes gathered from here on are this vault's (vaultTransition.ts); what was kept for it goes now.
      noteActiveVault(appSnapshot.vault?.root);
      setAlgoConfig(appSnapshot.config);
      setSnapshot(appSnapshot);
      refreshAiConnection();
      const checkpoint = appSnapshot.activeSession?.checkpoint;
      if (appSnapshot.activeSession) {
        setSession(appSnapshot.activeSession);
        if (checkpoint?.currentPracticeItemId) {
          setPracticeItemId(checkpoint.currentPracticeItemId);
          setTab("today");
          setTodayStage("practice");
        }
      }
      if (!checkpoint?.currentPracticeItemId) {
        if (algoConfig().shell === "simple") void restoreLastPlace(appSnapshot);
        void landOnLibraryIfEmpty(appSnapshot);
      }
    } catch (error) {
      setStartupError(errorMessage(error, "Could not load the LearnLoop vault."));
    }
  }, [landOnLibraryIfEmpty, refreshAiConnection, restoreLastPlace]);

  useEffect(() => {
    if (startupStartedRef.current) return;
    startupStartedRef.current = true;
    void loadInitialVault();
  }, [loadInitialVault]);

  useEffect(() => {
    let disposed = false;
    let unlisten: (() => void) | undefined;
    // An ingest writes files in bursts (one watcher event every few hundred
    // ms); each burst would otherwise refetch every mounted query on the
    // single serialized sidecar pipe. Coalesce into one invalidation per quiet
    // second — the data stays on screen meanwhile.
    let invalidateTimer: number | null = null;
    const scheduleInvalidateAll = () => {
      if (invalidateTimer !== null) return;
      invalidateTimer = window.setTimeout(() => {
        invalidateTimer = null;
        invalidateAllQueries();
      }, 1000);
    };
    listen<VaultFilesChangedEvent>("learnloop://vault-files-changed", ({ payload }) => {
      // Files changed on disk: every cached read may be stale. Data is kept so
      // mounted screens repaint from it while they revalidate.
      if (payload.refresh.mode !== "noop") scheduleInvalidateAll();
      notifyQueueChanged();
      if (payload.refresh.error) {
        onError(`Vault refresh failed: ${payload.refresh.error.message}`);
        return;
      }
      if (payload.refresh.mode === "full") {
        const next = payload.refresh.snapshot;
        if (next) {
          setAlgoConfig(next.config);
          setSnapshot(next);
        } else {
          onError("Vault refreshed, but the watcher returned no application snapshot.");
        }
        return;
      }
      if (typeof payload.refresh.practiceItemCount === "number") {
        const practiceItemCount = payload.refresh.practiceItemCount;
        setSnapshot((current) =>
          current?.vault
            ? {
                ...current,
                vault: {
                  ...current.vault,
                  counts: {
                    ...current.vault.counts,
                    practiceItems: practiceItemCount
                  }
                }
              }
            : current
        );
      }
    })
      .then((stop) => {
        if (disposed) stop();
        else unlisten = stop;
      })
      .catch((error) => onError(errorMessage(error, "Could not watch this vault for changes.")));
    return () => {
      disposed = true;
      if (invalidateTimer !== null) window.clearTimeout(invalidateTimer);
      unlisten?.();
    };
  }, [onError]);

  // Nav badge counts. Event-driven, never polled: it refreshes when a vault is
  // opened or switched, when the learner moves between tabs (so acting on a
  // queue updates its badge on the way out), and on the same `queue-changed`
  // signal the file watcher and the review surfaces already broadcast. The RPC
  // is a handful of indexed COUNTs, which is what makes hanging it off tab
  // changes affordable.
  const vaultRoot = snapshot?.vault?.root ?? null;
  // Lessons LS3: unsent lesson words and input slots belong to the vault open now (a copy holds the same lesson ids).
  lessonRecovery.setVault(vaultRoot);
  // The vault's inline checks (RD7, spec §12.6) belong to the app, not to the desks: a check open on the desks holds
  // every other place too. Nothing that shows study material renders before the read says whether one is open.
  const deskChecks = useMemo(() => (vaultRoot ? new CheckDesk(LIVE_CHECK_TRANSPORT, mintCheckId) : null), [vaultRoot]);
  useSyncExternalStore(deskChecks?.subscribe ?? noSubscription, deskChecks?.getVersion ?? noVersion);
  useEffect(() => {
    deskChecks?.recover();
  }, [deskChecks]);
  // A notice or toast already in the shell when a check opens may quote what the check asks (a reply, a passage, a
  // title): it goes, and only notices raised while the check is open can show.
  useNoticesClearedWhenACheckHolds(Boolean(deskChecks?.holding()), useCallback(() => {
    setNotices((now) => (now.length ? [] : now));
    setToast(null);
  }, []));
  const onDesks = tab === "reader" && vaultRoot !== null;
  /** "back to the check": the Reader place on the desks, where the check's card is. */
  const backToCheck = useCallback(() => {
    setTab("reader");
  }, []);
  // A desk lesson request belongs to the vault it was asked in: another vault never replays it.
  useEffect(() => { setDeskLessonRequest(null); }, [vaultRoot]);
  // Mobile PR-7 (§3.3): the queue-revision poll lives here so a change is seen and the
  // open session re-read on every screen. Ruling R2: it refetches and reloads only on
  // Today's list; anywhere else the change waits for the return to Today.
  useQueueRevisionPoll({
    vaultRoot,
    sessionId: session?.sessionId ?? null,
    openedSession: session,
    quiet: revisionPollHeld({
      tab,
      todayStage,
      simple,
      examOpen: examGoalId !== null,
      calibrationOpen: calibrationSessionId !== null,
      lessonOpen: lessonEntry !== null
    }),
  });
  useEffect(() => {
    if (!vaultRoot) {
      setReviewCounts(null);
      return;
    }
    let disposed = false;
    const refresh = () => {
      api.getReviewCounts()
        .then((counts) => {
          if (!disposed) setReviewCounts(counts);
        })
        // Badges are decoration. A count that fails to load leaves the previous
        // number in place and stays quiet — it must never raise a toast over a
        // screen the learner is working in.
        .catch(() => undefined);
    };
    refresh();
    const unsubscribe = subscribeQueueChanged(refresh);
    return () => {
      disposed = true;
      unsubscribe();
    };
  }, [vaultRoot, tab]);

  const navBadges = useMemo<NavBadgeCounts>(
    () =>
      reviewCounts
        ? { proposals: reviewCounts.proposalsBadge, maintain: reviewCounts.maintainBadge }
        : {},
    [reviewCounts]
  );

  useEffect(() => {
    localStorage.setItem("learnloop.tab", tab);
  }, [tab]);

  // UX Phase 2 (§10 2.1): remember the last place, the tool and the book.
  const hasSnapshot = snapshot !== null;
  useEffect(() => {
    if (!simple || !hasSnapshot) return;
    const place = placeOfTab(tab);
    if (place) rememberPlace(place);
    if (place === "underhood") {
      const tool = uthToolOfTab(tab, uthToolState);
      if (tool !== uthToolState) setUthToolState(tool);
      rememberTool(tool);
    }
  }, [simple, hasSnapshot, tab, uthToolState]);
  // The book being read, per library. Closing its last window on the desks
  // forgets it, so the next start does not reopen a book the learner put
  // down (fix round 5); a library switch does not count as closing.
  const rememberedBookRef = useRef<string | null>(null);
  useEffect(() => {
    if (!simple || !vaultRoot) return;
    if (deskBook === undefined) return;
    if (deskBook) {
      rememberBook(vaultRoot, deskBook.sourceId);
      rememberedBookRef.current = vaultRoot;
    } else if (rememberedBookRef.current === vaultRoot) {
      rememberBook(vaultRoot, null);
      rememberedBookRef.current = null;
    }
  }, [simple, vaultRoot, deskBook]);

  // Record every activated vault (startup load, chip switches, NewVaultWizard —
  // all update snapshot.vault.root) into the nav chip's recents dropdown. Uses
  // the canonical root the backend returned, not the raw picked string.
  useEffect(() => {
    const root = snapshot?.vault?.root;
    if (root) recordRecentVault(root);
  }, [snapshot?.vault?.root]);

  // UX Phase 2: the shell's keys come from the one shared key map
  // (app/keymap.ts); classic's bindings there are the base shell's exactly.
  const runKeyActionRef = useRef<(action: KeyAction) => void>(() => undefined);
  runKeyActionRef.current = (action: KeyAction) => {
    if (action.kind === "palette") setPaletteOpen(true);
    else if (action.kind === "settings") setSettingsOpen(true);
    else if (action.kind === "tab") gotoTab(action.tab);
    else if (action.kind === "place") gotoPlace(action.place);
    else if (action.kind === "tool") selectUthTool(action.tool);
  };
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const binding = matchShellKey(event, shellRef.current, isTypingTarget(event.target));
      if (!binding) return;
      event.preventDefault();
      runKeyActionRef.current(binding.action);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const restored = useMemo(
    () => restoredPracticeDraft(practiceItemId, localDraft, session?.checkpoint),
    [session, practiceItemId, localDraft]
  );
  // Practised subjects first (the sidecar's order), by title: a new book's
  // subject never becomes the default elsewhere (usability round 1, U10).
  const subjectOptions = useMemo(() => {
    const titles = new Map((snapshot?.vault?.subjectTitles ?? []).map((entry) => [entry.id, entry.title]));
    return (snapshot?.vault?.subjects ?? []).map((id) => ({ id, title: titles.get(id) ?? id }));
  }, [snapshot?.vault?.subjects, snapshot?.vault?.subjectTitles]);
  const manualGrading = snapshot?.health.ai?.manualGrading ?? false;
  // In manual mode the sidecar reports ready=true (it's an intentional choice,
  // not an outage) — but practice screens must still start in self-grade mode.
  const gradingReady = (snapshot?.health.ai?.ready ?? snapshot?.health.codex.ready ?? false) && !manualGrading;
  const gradingProvider = snapshot?.health.ai?.activeProvider ?? "codex";
  // The settings chip is green when the configured backend has no errors/missing
  // fields — every routed provider is ready (settingsReady), or grading is
  // intentionally manual — rather than tracking grading-only readiness. Falls
  // back to active-provider readiness on older sidecars without settingsReady.
  const settingsHealthy =
    manualGrading ||
    (snapshot?.health.ai?.settingsReady ??
      snapshot?.health.ai?.ready ??
      snapshot?.health.codex.ready ??
      false);

  const applyHealth = useCallback((health: RuntimeHealth) => {
    setSnapshot((current) => (current ? { ...current, health } : current));
  }, []);

  // The action itself, throwing on failure: its Try again runs exactly this
  // (fix round 3: a retry is self-contained and reports a request that ran).
  const applyGradingProvider = useCallback(
    async (provider: string) => {
      const result = await api.setGradingProvider(provider);
      setSnapshot((current) =>
        current
          ? {
              ...current,
              health: {
                ...current.health,
                ai: {
                  ...current.health.ai,
                  activeProvider: result.activeProvider,
                  ready: result.ready,
                  manualGrading: result.manualGrading,
                  availableGradingProviders: result.availableProviders
                }
              }
            }
          : current
      );
      notify(`grading → ${result.manualGrading ? "manual (self-grade)" : result.activeProvider}`);
    },
    [notify]
  );
  const changeGradingProvider = useCallback(
    async (provider: string) => {
      try {
        await applyGradingProvider(provider);
      } catch (error) {
        reportError(error, "Could not change the grading provider.", {
          source: "shell:set-grading-provider",
          retry: () => applyGradingProvider(provider).then(() => RETRY_RAN)
        });
      }
    },
    [applyGradingProvider, reportError]
  );

  function beginSession(next: SessionSnapshot, firstStep?: PlanStepDto | null) {
    setTodayNoGoalBannerDismissed(false);
    sessionRef.current = next;
    setSession(next);
    // A notice that asked for a session is resolved now (usability round 2;
    // UX Phase 2's notices drop every notice a session resolves).
    if (shellRef.current === "classic") setToast(noticeAfterSessionBegins);
    else setNotices((list) => resolveNotices(list, "session"));
    setTab("today");
    // RW3a: a Reader check waiting on a session opens now, as a learner pick.
    if (pendingCheckMe) {
      setPendingCheckMe(null);
      void pickCheckMe(pendingCheckMe, next.sessionId, { fromStart: true });
      return;
    }
    // RW4b: an exercise waiting on a session opens now, in the Reader.
    if (pendingExercise) {
      setPendingExercise(null);
      openReaderExercise(pendingExercise, { fromStart: true });
      return;
    }
    // Daily-loop DL1: Begin starts today's plan at its first step (§6.7).
    if (firstStep && !pendingRedo && !pendingPrimedItemId) {
      if (firstStep.kind === "lesson_offer") {
        openPlanOffer(firstStep);
        return;
      }
      const action = planStepAction(firstStep, { viaBlockLine: false });
      if (action.type === "practice") {
        setPracticeOffer({
          itemId: action.practiceItemId,
          candidateId: action.schedulerCandidateId,
          presentationId: action.planPresentationId
        });
        setPrimedRetry(false);
        setRedoContext(null);
        setPracticeItemId(action.practiceItemId);
        setTodayStage("practice");
        return;
      }
      if (action.type === "reader") {
        setTodayStage("queue");
        void openPlanReading(action.reading, firstStep.kind === "reading" ? firstStep.estMinutes : null);
        return;
      }
    }
    if (pendingRedo) {
      // Resume the guided redo that was waiting on a session: its episode is
      // already committed to this item as the primed surface.
      setPrimedRetry(true);
      setRedoContext(pendingRedo);
      setPracticeItemId(pendingRedo.practiceItemId);
      setPendingRedo(null);
      setTodayStage("practice");
      return;
    }
    if (pendingPrimedItemId) {
      // Resume the repair handoff that was waiting on a session: open the
      // stashed primed retry directly instead of the queue.
      setPrimedRetry(true);
      setPracticeItemId(pendingPrimedItemId);
      setPendingPrimedItemId(null);
      setTodayStage("practice");
      return;
    }
    setTodayStage("queue");
  }

  // UX Phase 3 (§7.1, §10 3.2): an implicit session. The first practice
  // action with no session open starts one with the remembered minutes (the
  // plan's, as Today's Begin uses) and then carries on; no "start a session
  // first" notice. One start at a time: a second action waits for the same
  // one. Starting a session changes nothing about what is served: it is the
  // session the learner's Begin would have opened.
  //
  // Fix round 1 (F1): the start belongs to the vault it was asked on. After
  // each step it checks that vault is still the open one; across a vault
  // change it starts nothing, installs nothing and says nothing (it answers
  // null, so its action stops too).
  function implicitSession(): Promise<SessionSnapshot | null> {
    if (sessionRef.current) return Promise.resolve(sessionRef.current);
    if (implicitStartRef.current) return implicitStartRef.current;
    if (vaultChangesRef.current > 0) return Promise.resolve(null);
    const generation = vaultGenRef.current;
    const current = () => vaultGenRef.current === generation;
    let started: Promise<SessionSnapshot | null> | null = null;
    started = (async () => {
      try {
        const minutes = await implicitSessionMinutes();
        if (!current()) return null;
        // Landing (F7): Begin may have installed a session while the minutes
        // were being read; carry on in it instead of starting another.
        if (sessionRef.current) return sessionRef.current;
        if (minutes === null) {
          onError("Couldn't start practice just now.");
          return null;
        }
        const next = await startSessionHere(minutes);
        if (!current()) return null;
        return next;
      } catch (error) {
        if (current()) reportError(error, "Couldn't start practice just now.");
        return null;
      } finally {
        if (implicitStartRef.current === started) implicitStartRef.current = null;
      }
    })();
    implicitStartRef.current = started;
    return started;
  }

  /** Start a session on the open vault: Today's Begin (and its list picks)
   *  and the implicit start. Fix round 2: the shell owns the start, bound to
   *  the vault. While a vault change is under way it sends nothing (F1);
   *  across a change it installs nothing and answers null. On the same vault
   *  the session is the shell's as soon as it answers, before the caller's
   *  next step, so it survives Today unmounting on ordinary navigation and no
   *  second start follows (F7). Where the learner lands is the caller's. */
  function startSessionHere(minutes: number): Promise<SessionSnapshot | null> {
    // Landing (F7): one pending start, shared. A caller that arrives while a
    // start is in flight gets that start's session (its own minutes are moot:
    // the learner has one session).
    if (pendingStartRef.current) return pendingStartRef.current;
    if (vaultChangesRef.current > 0) return Promise.resolve(null);
    const generation = vaultGenRef.current;
    let request: Promise<SessionSnapshot | null>;
    try {
      // M2a (§6.5): a session a phone holds asks first; Cancel answers null.
      request = startSessionOrAsk({ availableMinutes: minutes });
    } catch (error) {
      return Promise.reject(error);
    }
    const pending: Promise<SessionSnapshot | null> = request
      .then((next) => {
        if (next === null || vaultGenRef.current !== generation) return null;
        sessionRef.current = next;
        setTodayNoGoalBannerDismissed(false);
        setSession(next);
        setNotices((list) => resolveNotices(list, "session"));
        return next;
      })
      .finally(() => {
        if (pendingStartRef.current === pending) pendingStartRef.current = null;
      });
    pendingStartRef.current = pending;
    return pending;
  }

  /** An action that needs a session, with none open: an implicit start, then
   *  the action, only while the vault it was asked on is still open (F1). */
  function withImplicitSession(action: (started: SessionSnapshot, stillOpen: () => boolean) => void) {
    if (vaultChangesRef.current > 0) return;
    const generation = vaultGenRef.current;
    const stillOpen = () => vaultGenRef.current === generation;
    void implicitSession().then((started) => {
      if (started && stillOpen()) action(started, stillOpen);
    });
  }

  function showPractice(id: string) {
    setPrimedRetry(false);
    setRedoContext(null);
    setAskTarget(null);
    setPracticeItemId(id);
    setTab("today");
    setTodayStage("practice");
  }

  function openPractice(
    id: string,
    schedulerCandidateId?: string | null,
    proposalOrigin?: ProposalOrigin | null,
    planPresentationId?: string | null
  ) {
    setPracticeOffer({
      itemId: id,
      candidateId: schedulerCandidateId ?? null,
      proposalOrigin: proposalOrigin ?? null,
      presentationId: planPresentationId ?? null
    });
    setReaderReturn((current) => keepReaderReturn(current, id));
    if (!session) {
      if (shellRef.current === "simple") {
        withImplicitSession(() => showPractice(id));
        return;
      }
      setTab("start");
      needSession("practice");
      return;
    }
    showPractice(id);
  }

  // RW3a (spec §6.1, D40): "check me" on a margin cue opens one item as an
  // ordinary attempt on your own -- a learner pick through the daily plan
  // when it serves, else the open serves it with the proposal's delivery --
  // on the practice screen, so the book is out of view until the workbench's
  // working posture lands (RW2a). Back from it returns to the passage.
  //
  // RW2a (D40, UX S7): with the workbench on, it stays in the Reader. The
  // pick is recorded exactly as before, the item is served once as the
  // practice screen would serve it (the plan-off proposal's delivery
  // included), and the Reader opens it in the working posture with the book
  // hidden, answering the pick's own candidate and presentation. Feedback's
  // back returns to the problem, Next to the passage.
  // Resolves whether the pick was made and served.
  async function pickCheckMe(
    request: ReaderCheckMeRequest,
    sessionId: string,
    // UX Phase 3 fix round 1 (F1): after an implicit start, whether the vault
    // it started in is still the open one (checked after each request).
    options: { fromStart?: boolean; stillOpen?: () => boolean } = {}
  ): Promise<boolean> {
    const stillOpen = options.stillOpen ?? (() => true);
    try {
      const result = await api.planLearnerPick(
        request.practiceItemId, sessionId, null, request.proposalId ?? null, request.importId ?? null
      );
      if (!stillOpen()) return false;
      const offer = readerCheckOffer(result, request.practiceItemId, request.proposalId ?? null, request.importId ?? null);
      if (algoConfig().workbench) {
        const served = await api.getPracticeItem(request.practiceItemId, sessionId, offer.proposalOrigin ?? null);
        if (!stillOpen()) return false;
        setReaderCheck(readerWorkbenchCheck(request, offer, served.prompt));
        // Reader CA6b (Codex review F8): a check from side by side's second
        // pane is that book's; the Reader opens it there (at the mark's
        // passage, the way back), as the Reader alone on that book would.
        // Fix round 4 (verify finding 2): the Reader opened again here keeps
        // the way back to side by side (besideTrail), as the practice
        // screen's back does: Alt+← reopens side by side after the session starts.
        if (options.fromStart || (readingBook !== null && readingBook.sourceId !== request.card.sourceId)) {
          // Fix round 5 (verify finding 2): and the check's own reading, so the
          // Reader opens it (or refuses the check honestly when that reading
          // is no longer the book's), never another reading with its passage.
          setReaderSource({ card: request.card, spanId: request.spanId, reading: request.reading.extractionId,
            ...(request.besideTrail ? { besideTrail: request.besideTrail } : {}) });
          setReaderOpenSeq((seq) => seq + 1);
          setTab("reader");
        }
        return true;
      }
      setPracticeOffer(offer);
      setReaderReturn({
        card: request.card, spanId: request.spanId, practiceItemId: request.practiceItemId, reading: request.reading.extractionId,
        // Reader CA6b (Codex re-review F8): begun in side by side's second pane, back keeps the way there.
        ...(request.besideTrail ? { besideTrail: request.besideTrail } : {}),
      });
      setPrimedRetry(false);
      setRedoContext(null);
      setAskTarget(null);
      setPracticeItemId(request.practiceItemId);
      setTab("today");
      setTodayStage("practice");
      return true;
    } catch (error) {
      if (stillOpen()) onError(errorMessage(error, "Could not open the check."));
      return false;
    }
  }

  // RW2a: a Reader workbench submit goes to feedback, keeping the way back to
  // its problem; the submit may have started the practice session.
  const onReaderWorkbenchSubmitted: NonNullable<ReaderWorkbenchProps["onSubmitted"]> = (result, at) => {
    setSession((current) => sessionAfterWorkbenchSubmit(current, result.practiceSession));
    setReaderReturn(workbenchReturn(result, at));
    setPracticeOffer(null);
    setPrimedRetry(false);
    setRedoContext(null);
    setAskTarget(null);
    setPracticeItemId(result.session.practiceItemId);
    setAttemptId(result.attempt.attemptId);
    setTab("today");
    setTodayStage("feedback");
  };
  const readerWorkbench: ReaderWorkbenchProps | undefined = algoConfig().workbench
    ? {
        practiceSessionId: session?.sessionId ?? null,
        onSubmitted: onReaderWorkbenchSubmitted,
        initialAttemptId: readerWorkbenchAttempt,
        onInitialAttemptShown: () => setReaderWorkbenchAttempt(null),
        checkMe: readerCheck,
        // RW4b fix round 4 (F9): the shell forgets the request the Reader
        // showed, by identity; a newer one queued since stays.
        onCheckMeShown: (shown) => setReaderCheck((current) => consumeShown(current, shown)),
        exercise: readerExercise,
        onExerciseShown: (shown) => setReaderExercise((current) => consumeShown(current, shown)),
        // RW4b fix round 4 (R1): an exercise's admission may have started the
        // practice session its pick was made in.
        onPracticeSession: (practiceSession) => setSession((current) => sessionAfterWorkbenchSubmit(current, practiceSession)),
        ...(simple
          ? { resumeProblem: readerResume, onResumeShown: (shown: ReaderWorkbenchResume) => setReaderResume((current) => (current === shown ? null : current)) }
          : {}),
      }
    : undefined;

  // RW4b (spec §7.4): "use this one" on a textbook exercise. Like a check, it
  // needs a session (its item becomes a learner pick); the Reader opens the
  // problem at once on the verbatim statement while the import runs.
  function openReaderExercise(request: ReaderExerciseRequest, options: { fromStart?: boolean } = {}) {
    setReaderExercise(request);
    if (options.fromStart) {
      setReaderSource({ card: request.card, spanId: request.spanIds[0] ?? "" });
      setReaderOpenSeq((seq) => seq + 1);
      setTab("reader");
    }
  }

  function exerciseFromReader(request: ReaderExerciseRequest) {
    if (!session && shellRef.current === "simple") {
      withImplicitSession(() => openReaderExercise(request));
      return;
    }
    if (!session) {
      setPendingExercise(request);
      setTab("start");
      needSession("exercise");
      return;
    }
    openReaderExercise(request);
  }

  function checkMeFromReader(request: ReaderCheckMeRequest) {
    if (!session && shellRef.current === "simple") {
      withImplicitSession((started, stillOpen) => void pickCheckMe(request, started.sessionId, { stillOpen }));
      return;
    }
    if (!session) {
      setPendingCheckMe(request);
      setTab("start");
      needSession("checkMe");
      return;
    }
    void pickCheckMe(request, session.sessionId);
  }

  /** Back from a Reader check's practice or feedback: the passage, in the
   *  Reader; from a Reader workbench attempt (RW2a), its problem read-only. */
  function backFromPractice(options: { showProblem?: boolean } = {}) {
    if (readerReturn && returnsToReader(readerReturn, practiceItemId)) {
      const target = readerTargetBack(readerReturn, { showProblem: options.showProblem !== false });
      setReaderSource(target.source);
      setReaderWorkbenchAttempt(target.initialAttemptId);
      setReaderOpenSeq((seq) => seq + 1);
      setReaderReturn(null);
      setTodayStage("queue");
      setTab("reader");
      return;
    }
    setTodayStage("queue");
  }

  // Daily-loop DL1 (§6.10): a reading step opens the reader at its section.
  // Each is the action, throwing on failure, and its reporting wrapper; the
  // Try again runs the action itself (fix round 3).
  async function openPlanReadingNow(reading: PlanReadingDto, estMinutes: number | null) {
    const library = await api.getSourceLibrary();
    const target = readerTargetForReading(reading, library.sources);
    if (!target) {
      onError("The source for this reading block is no longer in the library.");
      return;
    }
    setNextReaderVisitInitiator("plan", reading.extractionId);
    setReaderSource(target);
    // A new open: the desks open (or focus) the plan's book at its section, once.
    setReaderOpenSeq((seq) => seq + 1);
    setPlanReading({ reading, estMinutes });
    setTab("reader");
  }
  async function openPlanReading(reading: PlanReadingDto, estMinutes: number | null = null) {
    try {
      await openPlanReadingNow(reading, estMinutes);
    } catch (error) {
      reportError(error, "Could not open the reader for today's plan.", {
        source: "shell:open-plan-reading",
        retry: () => openPlanReadingNow(reading, estMinutes).then(() => RETRY_RAN)
      });
    }
  }

  // UX Phase 3 (§7.1 threads): an open question opens in its book at its
  // passage; an unfinished problem opens there and resumes (Reader K6).
  // Fix round 1 (F3): the passage keeps the reading it was found on, so the
  // Reader places it on that reading or translates it (re-read safety),
  // never takes a bare span id as the open reading's.
  async function openPassageNow(sourceId: string, spanId: string | null, reading: string | null) {
    const generation = vaultGenRef.current;
    const library = await api.getSourceLibrary();
    if (vaultGenRef.current !== generation) return false;
    const card = library.sources.find((entry) => entry.sourceId === sourceId);
    if (!card) {
      onError("That book is no longer in the library.");
      return false;
    }
    setReaderSource({ card, spanId, reading });
    setReaderOpenSeq((seq) => seq + 1);
    setTab("reader");
    return true;
  }
  async function openPassage(sourceId: string, spanId: string | null, reading: string | null) {
    try {
      await openPassageNow(sourceId, spanId, reading);
    } catch (error) {
      reportError(error, "Couldn't open the book.", {
        source: "shell:open-passage",
        retry: () => openPassageNow(sourceId, spanId, reading).then(() => RETRY_RAN)
      });
    }
  }
  function resumeProblem(problem: WorkbenchOpenProblemDto) {
    // F3: the problem names its reading; the workbench resumes it only on
    // that reading (another one open says why instead).
    setReaderResume({ sessionId: problem.sessionId, sourceId: problem.sourceId, extractionId: problem.extractionId });
    void openPassage(problem.sourceId, problem.spanIds[0] ?? null, problem.extractionId);
  }

  // Daily-loop DL2 (Reader §9.3 item 9): "Back to where you studied this"
  // after a check on your own. A link the learner follows, never a jump.
  async function openStudiedNow(restoration: IntentRestorationDto) {
    const library = await api.getSourceLibrary();
    const target = readerTargetForRestoration(restoration, library.sources);
    if (!target) {
      onError("The source you studied this in is no longer in the library.");
      return;
    }
    setReaderSource(target);
    // A new open request: the desks take each request once, so one sent before (a startup restore, a return) must not
    // stand for this one (RDX-2).
    setReaderOpenSeq((seq) => seq + 1);
    setTab("reader");
  }
  async function openStudied(restoration: IntentRestorationDto) {
    try {
      await openStudiedNow(restoration);
    } catch (error) {
      reportError(error, "Could not open the reader.", {
        source: "shell:open-studied",
        retry: () => openStudiedNow(restoration).then(() => RETRY_RAN)
      });
    }
  }

  // Daily-loop DL1 (§6.5): where feedback's Next goes under the plan. An item
  // inside the current block opens directly; a new block's line, a reading
  // step or the done screen are shown by Today's plan view (continue on Enter).
  function routePlanStep(step: PlanStepDto | null) {
    if (step && step.kind === "lesson_offer") {
      // Instruct hand-off IH1: a lesson offer gets its own page, not the plan view's line.
      setPlanOffer(step);
      setTodayStage("offer");
      return;
    }
    const action = planStepAction(step);
    if (action.type === "practice") {
      openPractice(action.practiceItemId, action.schedulerCandidateId, null, action.planPresentationId);
      return;
    }
    if (action.type === "reader") {
      void openPlanReading(action.reading, step && step.kind === "reading" ? step.estMinutes : null);
      return;
    }
    setTodayStage("queue");
  }

  // Begin whose first step is a lesson offer: the offer's page, as feedback's Next opens it. Begin is pressed on
  // Today's place, which may be the Start tab, so the tab moves too.
  function openPlanOffer(step: PlanLessonOfferStepDto) {
    setPlanOffer(step);
    setTab("today");
    setTodayStage("offer");
  }

  // IH1: the offer page was answered. Start (or an alternative) has opened its lesson (the plan goes on at its next block when the
  // lesson closes, so Today is where the learner lands); any other answer goes straight on to the step the plan
  // would have served.
  function answerPlanOffer(response: "accepted" | "chose_alternative" | "declined") {
    const sessionId = session?.sessionId ?? null;
    setPlanOffer(null);
    setTodayStage("queue");
    // Start and an alternative both open a lesson; only "Not now" moves the plan on at once. It answers the offer and asks
    // for nothing else, so a boundary held for an open problem stays held (IH6): Today says so, and no decision is drawn
    // before that problem's answer exists.
    if (response !== "declined" || !sessionId) return;
    void api.nextPlanItem({ sessionId, serve: false })
      .then((next) => (next.step?.kind === "item" ? servedForExplicitStep(sessionId, next.step) : next.step ?? null))
      .then(
        (step) => {
          if (step && step.kind !== "lesson_offer") routePlanStep(step);
        },
        () => undefined
      );
  }

  // IH2: the offer on the page has been superseded (a read crossed the boundary while it was up). Nothing on the page can
  // answer it any more, so it closes and Today shows what the plan holds now.
  function closeOfferPage() {
    setPlanOffer(null);
    setTodayStage("queue");
  }

  // IH3: "Something else would help" on the offer page was chosen and served. The offer it replaced has ended, so the page
  // closes: a lesson opens as the learner's own start, anything else goes where the step it served goes.
  function answerSomethingElseOnOffer(result: SomethingElseChosenDto) {
    setPlanOffer(null);
    setTodayStage("queue");
    const entry = lessonEntryFor(result);
    if (entry) {
      openLessonEntry(entry);
      return;
    }
    if (result.step) routePlanStep(result.step);
  }

  function openPrimedRetry(id: string) {
    setPracticeOffer(null);
    if (!session && shellRef.current === "simple") {
      withImplicitSession(() => showPrimed(id));
      return;
    }
    if (!session) {
      setTab("start");
      needSession("practice");
      return;
    }
    showPrimed(id);
  }

  function showPrimed(id: string) {
    setPrimedRetry(true);
    setRedoContext(null);
    setAskTarget(null);
    setPracticeItemId(id);
    setTab("today");
    setTodayStage("practice");
  }

  // Fix 3: reuse the primed-retry plumbing, but carry the redo context so
  // PracticeScreen locks the preserved prefix and submits the composed answer.
  function openGuidedRedo(redo: RedoContext) {
    if (!session && shellRef.current === "simple") {
      withImplicitSession(() => showGuidedRedo(redo));
      return;
    }
    if (!session) {
      // The redo's episode is already committed server-side; stash the context
      // and resume it when a session begins (mirrors pendingPrimedItemId).
      setPendingRedo(redo);
      setTab("start");
      needSession("redo");
      return;
    }
    showGuidedRedo(redo);
  }

  function showGuidedRedo(redo: RedoContext) {
    setPrimedRetry(true);
    setRedoContext(redo);
    setAskTarget(null);
    setPracticeItemId(redo.practiceItemId);
    setTab("today");
    setTodayStage("practice");
  }

  function openFeedback(id: string) {
    setPrimedRetry(false);
    setRedoContext(null);
    if (calibrationSessionId && quickCheckActive) {
      // Quick check: hold the result until the check ends (field §5.2). The
      // calibration screen lists every answer, with its feedback, at the end.
      setAttemptId(null);
      setTodayStage("queue");
      return;
    }
    setAttemptId(id);
    setTodayStage("feedback");
  }

  // Teacher TE1: "Teach me this" on a Reader selection opens a lesson on its section's topics.
  function teachMeFromReader(request: { extractionId: string; spanIds: string[] }) {
    openLessonEntry({ kind: "open", entry: "reader_selection", selection: request });
  }

  // Reader workbench RD9a (spec §11.1): with the desks as the current place, a lesson opens in a window on the current
  // desk instead of switching screens; anywhere else it is the lesson screen, as before.
  function openLessonEntry(entry: LessonEntry) {
    if (tab === "reader" && vaultRoot) {
      const vault = vaultRoot;
      setDeskLessonRequest((now) => ({ seq: (now?.seq ?? 0) + 1, entry, vault }));
      return;
    }
    setLessonEntry(entry);
  }

  // Learner field F2: "Check what I already know" from the LO inspector.
  async function startQuickCheck(learningObjectIds: string[], beforeOpen?: () => void) {
    // F1: after an implicit start, the vault this check was asked on; the
    // start and the check both stop if another vault opened meanwhile.
    const generation = vaultGenRef.current;
    const implicit = !session && shellRef.current === "simple";
    const stillOpen = () => !implicit || vaultGenRef.current === generation;
    let current = session;
    if (implicit) current = await implicitSession();
    if (!stillOpen()) return;
    if (!current) {
      if (shellRef.current === "classic") needSession("quickCheck");
      return;
    }
    try {
      // One identity per start: a retried request returns the same check.
      const requestId = globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random()}`;
      const progress = await api.startQuickCheck({ sessionId: current.sessionId, learningObjectIds, requestId });
      if (!stillOpen()) return;
      // A check that could ask nothing ended as it started: said where it was asked, with the screen it was asked
      // from left as it was, rather than an empty check that reads as if the learner had been asked.
      const nothing = quickCheckNothingToAsk(progress);
      if (nothing) {
        notify(nothing);
        return;
      }
      beforeOpen?.();
      setInspectorId(null);
      openCalibration(progress.calibrationSessionId, { quickCheck: true });
    } catch (error) {
      onError((error as CommandError).message);
    }
  }

  function openBlockReview(blockEnd: ProbeBlockEndDto, learningObjectId: string, learningObjectTitle: string) {
    setBlockReview({ blockEnd, learningObjectId, learningObjectTitle });
    setTodayStage("blockReview");
  }

  // TE2 landing ruling R2 (spec_teacher_v1 rev 5 §11.5): a typed goal's leftover, "Look in my library": the lesson
  // setup closes and the Reader opens on its library search (no book open) with the leftover's words.
  function lookInLibrary(phrase: string) {
    const seq = readerOpenSeq + 1;
    setLessonEntry(null);
    setReaderSource(null);
    setReaderLibrarySearch({ phrase, seq });
    setReaderOpenSeq(seq);
    setTab("reader");
  }

  // "View in Library" from the feedback source panel: open that vault file.
  function openLibraryFile(path: string) {
    setLibraryFilePath(path);
    setLibraryView("files");
    setTab("library");
  }

  // Mobile M2a (§6.5): the banner's choices. Taking it back keeps the session's id, its
  // caps and the phone's draft: the mirror goes, the checkpoint is what a screen restores,
  // and the question reopens on it (the epoch), since the phone may have moved on.
  function installHandedSession(next: SessionSnapshot) {
    sessionRef.current = next;
    setLocalDraft(null);
    setHandoffEpoch((epoch) => epoch + 1);
    setSession(next);
    const item = next.checkpoint?.currentPracticeItemId ?? null;
    if (item) setPracticeItemId(item);
    else if (todayStage === "practice") setTodayStage("queue");
    notifyQueueChanged();
  }

  async function adoptSessionBack(from: SessionMoved) {
    try {
      installHandedSession(await adoptMovedSession(from));
      setSessionMoved(null);
    } catch (error) {
      reportError(error, "Couldn't take this session back.");
    }
  }

  async function startFreshOverMoved(from: SessionMoved) {
    try {
      const minutes = session?.availableMinutes ?? (await implicitSessionMinutes());
      // A session a phone holds now and a stale id both come back as the prompt.
      const next = await startSessionOrAsk({
        availableMinutes: minutes,
        ...(from.reason === "adopted" ? { replace: from.sessionId } : {})
      });
      if (!next) return;
      setPracticeOffer(null);
      setPracticeItemId(null);
      setAttemptId(null);
      setTodayStage("queue");
      setLocalDraft(null);
      sessionRef.current = next;
      setSession(next);
      setSessionMoved(null);
      notifyQueueChanged();
    } catch (error) {
      reportError(error, "Couldn't start a new session.");
    }
  }

  function letGoOfEndedSession() {
    sessionRef.current = null;
    setLocalDraft(null);
    setPracticeOffer(null);
    setPracticeItemId(null);
    setAttemptId(null);
    setTodayStage("queue");
    setSession(null);
    setSessionMoved(null);
    notifyQueueChanged();
  }

  function clearLocalCheckpoint(identity?: { practiceItemId: string; submissionId: string }) {
    setSession((current) => {
      if (!current) return current;
      if (!identity) return { ...current, checkpoint: null };
      const checkpoint = current.checkpoint;
      // The in-memory SessionSnapshot is only refreshed at startup and can
      // predate this item's generated retry key. The sidecar has already
      // compared both item + key atomically; matching the snapshot's item is
      // therefore sufficient, while a newer different item remains intact.
      if (checkpoint?.currentPracticeItemId === identity.practiceItemId) {
        return { ...current, checkpoint: null };
      }
      return current;
    });
    setLocalDraft((current) => {
      if (!identity) return null;
      return current?.practiceItemId === identity.practiceItemId
        && current.submissionId === identity.submissionId
        ? null
        : current;
    });
  }

  function endSession(summary: SessionEndSummary) {
    setTodayNoGoalBannerDismissed(false);
    setSession(null);
    setLocalDraft(null);
    setPracticeOffer(null);
    setPracticeItemId(null);
    setRedoContext(null);
    setAttemptId(null);
    setBlockReview(null);
    // Calibration attaches to the practice session — drop the overlay with it.
    setCalibrationSessionId(null);
    setQuickCheckActive(false);
    setTodayStage("queue");
    setTab("start");
    // The finish HUD replaces the plain toast: it overlays the (now reset)
    // Start screen, reads out the summary, and holds until the learner dismisses.
    setFinishSummary(summary);
  }

  function gotoTab(next: TopTab) {
    if (next === "errors") {
      setSettingsOpen(false);
      setReviewOpen(true);
      return;
    }
    if (next === "settings") {
      setReviewOpen(false);
      setSettingsOpen(true);
      return;
    }
    setSettingsOpen(false);
    setReviewOpen(false);
    // A check screen ("Check what I already know", a calibration) covers every place's body, so a tab moved only its
    // highlight. Leaving by a tab is leaving as esc does: the check stays where it was, and starting it again finds it.
    if (calibrationSessionId) {
      setCalibrationSessionId(null);
      setQuickCheckActive(false);
    }
    setTab(next);
    if (next !== "today") setTodayStage("queue");
  }

  // UX Phase 2 (§5.1): a place is a view over the tabs.
  function gotoPlace(place: Place) {
    // Today's place while a question (a short check among them) or its feedback is open on Today: its tab is
    // already Today's, so moving to it changed nothing. It goes back to the plan, as esc does.
    if (place === "today" && placeOfTab(tab) === "today" && todayStage !== "queue") setTodayStage("queue");
    gotoTab(tabForPlace(place, Boolean(session)));
  }

  // UX Phase 2 (§5.2): open a tool under the hood. The old tabs are their own
  // tools; the rest show on the Under-the-hood tab.
  function selectUthTool(tool: UthToolId, options: { openOverlay?: boolean } = {}) {
    setUthToolState(tool);
    gotoTab(isTabTool(tool) ? tool : "underhood");
    // The mistake history is the `learnloop diff` overlay: picking it opens
    // it at once; coming back to Under the hood on it does not (harness walk).
    if (tool === "mistakes" && options.openOverlay !== false) setReviewOpen(true);
  }

  function openUnderTheHood() {
    selectUthTool(uthToolOfTab(tab, uthToolState), { openOverlay: false });
  }

  async function openAnotherLibrary() {
    try {
      const selected = await openDialog({ directory: true, multiple: false, defaultPath: snapshot?.vault?.root ?? undefined });
      if (typeof selected === "string" && selected !== snapshot?.vault?.root) await changeVault(selected);
    } catch {
      /* changeVault has said why */
    }
  }

  // Launch the F6 Repair flow (§4.10) for a misconception. Shared entry point
  // for Review's working hypotheses and (once wired) Feedback / Today.
  function openRepair(misconceptionId: string, factorId?: string | null) {
    setRepairFactorId(factorId ?? null);
    setRepairMisconceptionId(misconceptionId);
  }

  // Enter the practice-exam overlay from the goal banner.
  function openExam(goalId: string) {
    setExamGoalId(goalId);
  }

  // Exit the exam back to the today tab.
  function exitExam() {
    setExamGoalId(null);
    setTab("today");
    setTodayStage("queue");
  }

  // Enter the calibration overlay (command palette "calibrate").
  function openCalibration(id: string, options?: { quickCheck?: boolean }) {
    setCalibrationSessionId(id);
    setQuickCheckActive(options?.quickCheck ?? false);
    setTab("today");
    setTodayStage("queue");
  }

  // Exit calibration back to the today tab.
  function exitCalibration() {
    setCalibrationSessionId(null);
    setQuickCheckActive(false);
    setTab("today");
    setTodayStage("queue");
  }

  // Owner bug (Dec 7): feedback's Ask belongs to that feedback. It docks beside
  // it (Reader CA2) but lives in the one ask state the modal below also reads,
  // so whatever left feedback (Next, Back, a key that reached feedback's
  // shortcuts) carried the question onto Today as the old modal. Leaving an
  // attempt's feedback closes its Ask, before paint; a feedback question
  // continued from Today's question line opens after this and is kept.
  const feedbackOnScreen = tab === "today" && todayStage === "feedback" ? attemptId : null;
  const feedbackOnScreenRef = useRef(feedbackOnScreen);
  useLayoutEffect(() => {
    const left = feedbackOnScreenRef.current;
    feedbackOnScreenRef.current = feedbackOnScreen;
    if (left === null || left === feedbackOnScreen) return;
    setAskTarget((target) => (target?.context === "feedback" && target.attemptId === left ? null : target));
  }, [feedbackOnScreen]);

  // Open the ask overlay for the current context if one is determinable
  // (command palette entry). Screens with richer context (practice timer)
  // call setAskTarget directly via onAsk.
  const askCurrentContext = useCallback((): boolean => {
    if (tab === "today" && todayStage === "practice" && practiceItemId && session) {
      if (teachBackActiveRef.current) {
        // The tutor could leak answers into the graded transcript.
        notify(NO_ASK_TEACH_BACK);
        return false;
      }
      if (!practiceAskAllowedRef.current) {
        notify(NO_ASK_NOT_YET);
        return false;
      }
      if (practiceAskOpenRef.current) {
        practiceAskOpenRef.current();
        return true;
      }
      setAskTarget({
        context: "practice",
        practiceItemId,
        sessionId: session.sessionId,
        ...(practiceAskStateRef.current?.() ?? {})
      });
      return true;
    }
    if (tab === "today" && todayStage === "feedback" && attemptId) {
      setAskTarget({ context: "feedback", attemptId, sessionId: session?.sessionId });
      return true;
    }
    if (tab === "library" && libraryNoteId) {
      setAskTarget({ context: "library", noteId: libraryNoteId });
      return true;
    }
    return false;
  }, [tab, todayStage, practiceItemId, attemptId, session, libraryNoteId, notify]);

  // Handoff from the Proposals screen: open the proposal's payload in the Library editor.
  function gotoLibraryProposal(patchId: string, itemId: string) {
    setLibraryFocus({ patchId, itemId });
    // UX Phase 2: the payload editor is under the hood → Files.
    if (simple) {
      selectUthTool("files");
      return;
    }
    setLibraryView("files");
    setTab("library");
  }

  // Open a book in the Reader on purpose (the shelf's Continue, an Add).
  const openBook = useCallback((card: SourceLibraryCard) => {
    setPlanReading(null);
    setReaderSource({ card, spanId: null });
    setReaderOpenSeq((seq) => seq + 1);
    setTab("reader");
  }, []);

  // Add (§6.2): a file opens in the Reader at once; a link opens when ready.
  // UX-5 (audit student-1 #33): a past exam or problem set is kept in the
  // Library (the Reader refuses it); say where it went and what it does.
  const keepAddedItem = useCallback(
    (item: AddSourceItemDto) => {
      setAddOpen(false);
      setLibraryView("books");
      setTab("library");
      notify(pastExamKeptLine(item.title));
    },
    [notify]
  );
  const openAddedItem = useCallback(
    async (item: AddSourceItemDto) => {
      setAddOpen(false);
      if (item.status === "queued" || !item.sourceId) {
        setOpenWhenReady(item.canonical ?? item.source);
        setLibraryView("books");
        setTab("library");
        return;
      }
      if (item.status === "existing" && item.message) notify(item.message);
      let card: SourceLibraryCard | undefined;
      try {
        card = (await api.getSourceLibrary()).sources.find((entry) => entry.sourceId === item.sourceId);
      } catch {
        card = undefined;
      }
      if (addedItemDestination(item, card) === "kept") {
        keepAddedItem(item);
        return;
      }
      openBook(
        card ?? {
          sourceId: item.sourceId,
          title: item.title,
          acquisitionKind: item.kind,
          canonicalUri: item.canonical ?? item.source,
          workId: null,
          currentRevisionId: item.revisionId,
          revisionCount: 1,
          readiness: item.preparing ? "processing" : "ready",
          unitCount: 0,
          blockCount: 0,
          extractionStatus: null,
          suggestedRole: null,
          readerEnabled: true,
          updateAvailable: false,
          kindNoun: item.kindNoun ?? "book",
          statusLine: null
        }
      );
    },
    [openBook, notify, keepAddedItem]
  );
  const adder = useAddSource({ onOpened: (item) => void openAddedItem(item), onKept: keepAddedItem });
  const addSources = adder.add;
  const fileDragging = useSourceFileDrop({
    enabled: snapshot !== null,
    priority: -10,
    onDrop: (paths) => void addSources(paths)
  });
  useGlobalAdd({
    enabled: snapshot !== null && !settingsOpen && !newVaultOpen && !quickAddOpen && !connectOpen && !aiOkAsked,
    onPickFiles: () => {
      pickSourceFiles()
        .then((files) => {
          if (files.length > 0) void addSources(files);
        })
        .catch(() => setAddOpen(true));
    },
    onLink: (link) => void addSources([link])
  });

  function gotoProposalBatch(patchId: string) {
    setProposalFocusPatchId(patchId);
    setTab("proposals");
  }

  /** Drop every piece of shell state that refers to the previous vault. */
  function resetShellForVault() {
    setStartupError(null);
    setSettingsOpen(false);
    setReviewOpen(false);
    setInspectorId(null);
    setAskTarget(null);
    setOpenSource(null);
    setQuickAddOpen(false);
    setRepairMisconceptionId(null);
    setAdjudicateOpen(false);
    setPaletteOpen(false);
    setFinishSummary(null);
    setTodayNoGoalBannerDismissed(false);
    // The draft mirror and offer carry the old vault's retry keys and
    // scheduler candidates; the unmount above may just have reported a draft.
    setLocalDraft(null);
    setPracticeOffer(null);
    setPracticeItemId(null);
    setRedoContext(null);
    setAttemptId(null);
    setBlockReview(null);
    setCalibrationSessionId(null);
    setQuickCheckActive(false);
    setPendingPrimedItemId(null);
    setPendingRedo(null);
    setIngestJobId(null);
    setProposalFocusPatchId(null);
    // The Reader's requests are the vault's being left (review fix round, major 11): its library search words, its
    // book and the plan reading's banner never reach the next vault's desks.
    setReaderSource(null);
    setReaderLibrarySearch(null);
    setPlanReading(null);
    setDeskBook(undefined);
    setAddOpen(false);
    setConnectOpen(false);
    answerAiOk(false); // a request refused in the library being left is not sent into the next one
    setOpenWhenReady(null);
    setLibraryView("books");
    setTodayStage("queue");
    setNotices([]);
    setKeysHelpOpen(false);
    setLessonEntry(null);
    setTab("start");
  }

  const changeVault = useCallback(
    async (path: string) => {
      let selected = false;
      let selectionAttempted = false;
      // UX Phase 3 fix round 1 (F1): every implicit start still pending
      // belongs to the vault being left. From here it stops at its next step
      // (the selection is sent ahead of anything it would send), and a new
      // action starts its own.
      //
      // Fix round 2 (F1, re-review): and no start begins until the
      // replacement vault has loaded (the old screen is still on show while
      // the selection is sent). The generation moves again once it has, so
      // nothing asked during the change acts afterwards either.
      vaultChangesRef.current += 1;
      vaultGenRef.current += 1;
      implicitStartRef.current = null;
      pendingStartRef.current = null;
      try {
        await selectWithDraftFlush(() => {
          selectionAttempted = true;
          return api.selectVault(path);
        });
        selected = true;
        // From this point onward every command targets the new vault. Do not
        // leave the previous vault's snapshot or overlays interactive while the
        // replacement snapshot is loading (or if that second read fails).
        // Unmount the screens SYNCHRONOUSLY before the cache is cleared:
        // clearing re-arms every still-subscribed query, and a screen keyed on
        // the old vault's ids would otherwise fire those reads at the new one
        // (get_today_queue with a foreign session id records scheduler state).
        flushSync(() => {
          setSnapshot(null);
          setSession(null);
          // Lessons LS3: the lesson overlay is the vault being left's (a copy can hold the same lesson and question ids);
          // it goes now, its unsent words staying filed under that vault.
          setLessonEntry(null);
        });
        // Cached reads belong to the previous vault; drop them before any
        // screen can read through the cache for the new one.
        clearQueryCache();
        clearPdfDocuments();
        resetShellForVault();
        const next = await api.loadVault();
        noteActiveVault(next.vault?.root);
        setAlgoConfig(next.config);
        setSnapshot(next);
        setStartupError(null);
        setSession(next.activeSession ?? null);
        refreshAiConnection();
        void landOnLibraryIfEmpty(next);
      } catch (error) {
        const message = errorMessage(error, "Could not open that vault.");
        if (selected) {
          // Selection committed in the backend, so restoring the old snapshot
          // would create a cross-vault UI/data mismatch. Keep the app blocked
          // on a retryable load surface for the newly selected vault instead.
          setStartupError(message);
        } else if (selectionAttempted) {
          // A path that could not be selected (deleted/renamed directory, bad
          // vault) drops out of recents; the still-active old snapshot is safe.
          removeRecentVault(path);
        }
        onError(message);
        throw error;
      } finally {
        vaultGenRef.current += 1;
        vaultChangesRef.current -= 1;
      }
    },
    [onError, landOnLibraryIfEmpty, refreshAiConnection]
  );

  // The Library screen's props: its vault tree is the Library's Notes &
  // files and, in the simple shell, Under the hood → Files too.
  const libraryFilesProps = {
    onError,
    focus: libraryFocus,
    onFocusConsumed: () => setLibraryFocus(null),
    focusFilePath: libraryFilePath,
    onFileFocusConsumed: () => setLibraryFilePath(null),
    onAsk: setAskTarget,
    onNoteSelected: setLibraryNoteId,
    onInspect: setInspectorId
  };

  // The Library place; with no book open, the Reader shows its shelf too
  // (spec K5, usability round 2: one shelf, not a second list of books).
  function libraryPlace(booksOnly = false) {
    return (
      <LibraryPlace
        view={booksOnly ? "books" : libraryView}
        onViewChange={setLibraryView}
        booksOnly={booksOnly}
        filesProps={libraryFilesProps}
        aiConnection={aiConnection}
        onOpenBook={openBook}
        onConnectAi={() => setConnectOpen(true)}
        onOpenImports={() => gotoTab("ingest")}
        onOpenChanges={() => gotoTab("proposals")}
        onOpenSettings={() => gotoTab("settings")}
        onAdd={(sources, options) => void addSources(sources, options)}
        addBusy={adder.busy}
        addMessage={adder.message}
        dragging={fileDragging}
        openWhenReady={openWhenReady}
        onOpenedWhenReady={() => setOpenWhenReady(null)}
      />
    );
  }

  // UX Phase 2 (§7.8): one plain line in the bar, only when grading — which
  // the learner uses — is down: not a manual choice, and an AI is connected.
  const gradingTrouble =
    simple &&
    snapshot !== null &&
    !manualGrading &&
    aiConnection !== null &&
    aiConnection.needs !== "connect" &&
    !(snapshot.health.ai?.ready ?? snapshot.health.codex.ready ?? false);

  // UX Phase 2 (§7.9): while the Reader has a book open, notices wait (errors show).
  const readerHolding =
    simple && tab === "reader" && readingBook !== null && !examGoalId && !calibrationSessionId;

  // UX Phase 2 (§5.1, §10 2.4): the palette's plain commands, first.
  function paletteCommands(): PaletteCommand[] {
    const current = uthTool(uthToolOfTab(tab, uthToolState));
    return [
      { id: "add", label: "Add a book, paper or video", keys: "Ctrl+O", keywords: ["import", "file", "link", "pdf", "arxiv", "youtube"], run: () => setAddOpen(true) },
      {
        id: "continue",
        label: "Continue reading",
        hint: readingBook ? readingBook.title : "choose a book on the Library shelf",
        keywords: ["reader", "book", "read"],
        run: () => {
          if (readingBook) {
            gotoPlace("reader");
          } else {
            setLibraryView("books");
            gotoPlace("library");
          }
        }
      },
      { id: "plan", label: "Start today's plan", hint: session ? "Today" : "Today · ↵ Begin", keywords: ["today", "begin", "session", "practice", "plan"], run: () => gotoPlace("today") },
      {
        id: "check",
        label: "Check what I already know",
        hint: "on Progress: pick an idea, then a topic's Check what I already know",
        keywords: ["quick check", "placement", "know"],
        run: () => gotoPlace("progress")
      },
      { id: "goal:new", label: "Set a goal", hint: "an exam, a date, or what you want to learn", keywords: ["goal", "exam", "deadline", "date", "midterm", "target"], run: () => setGoalWizardOpen(true) },
      { id: "settings", label: "Open settings", keys: "Ctrl+,", keywords: ["preferences", "ai", "connect"], run: () => setSettingsOpen(true) },
      { id: "underhood", label: "Under the hood", hint: current.title, keywords: ["tools", "advanced"], run: openUnderTheHood },
      { id: "place:today", label: "Go to Today", keys: "Alt+1", run: () => gotoPlace("today") },
      { id: "place:library", label: "Go to Library", keys: "Alt+2", run: () => gotoPlace("library") },
      { id: "place:reader", label: "Go to Reader", keys: "Alt+3", run: () => gotoPlace("reader") },
      { id: "place:progress", label: "Go to Progress", keys: "Alt+4", keywords: ["graph", "well"], run: () => gotoPlace("progress") },
      { id: "place:lessons", label: "Go to Lessons", keys: "Alt+5", keywords: ["lesson", "teacher", "continue"], run: () => gotoPlace("lessons") },
      {
        id: "ask",
        label: "Ask the tutor about this",
        keywords: ["ask", "tutor", "question"],
        run: () => {
          const practicing = tab === "today" && todayStage === "practice";
          // On a question the shell already says why it can't (teach-back, checks).
          if (askCurrentContext() || practicing) return;
          // In the Reader (the desks) it summons their companion, a book open in a window or not (Codex review F5:
          // a notice held while reading did nothing there).
          if (tab === "reader" && vaultRoot) {
            setReaderAskRequest((count) => count + 1);
            return;
          }
          // UX-6: about this place only; gone once the learner moves on (never held for later).
          if (shellRef.current === "classic") notify(NOTHING_TO_ASK);
          else pushNotice(placeNotice(NOTHING_TO_ASK));
        }
      },
      { id: "keys", label: "Keyboard & help", keywords: ["keys", "shortcuts", "help"], run: () => setKeysHelpOpen(true) },
      { id: "library:open", label: "Open another library…", keywords: ["switch", "vault", "folder"], run: () => void openAnotherLibrary() },
      { id: "library:new", label: "New library…", keywords: ["create", "vault"], run: () => setNewVaultOpen(true) },
      ...visibleUthTools().map((tool) => ({
        id: `tool:${tool.id}`,
        label: tool.title,
        hint: `under the hood · was ${tool.was}`,
        keywords: tool.keywords,
        run: () => selectUthTool(tool.id)
      }))
    ];
  }

  // The one dim, self-dismissing wrap-up line (RW6a): only on the first view
  // after leaving the Reader, only while recap.wrap_up_enabled is on.
  function wrapUpLine(landing: WrapUpLanding) {
    if (!wrapUpLanding || wrapUpLanding.tab !== landing || !algoConfig().wrapUp) return null;
    return <WrapUpOffer key={wrapUpLanding.seq} armed onError={onError} />;
  }

  function renderBody() {
    if (!snapshot) {
      if (startupError) {
        return (
          <div className="placeholder-screen" role="alert">
            <div className="toast" style={{ maxWidth: 620 }}>
              <div>{startupError}</div>
              <button type="button" className="queue-row" style={{ marginTop: 10 }} onClick={() => void loadInitialVault()}>
                retry vault load
              </button>
            </div>
          </div>
        );
      }
      return <EmptyPlaceholder title="Loading LearnLoop vault" />;
    }
    // While a check is open on the desks (or before the app knows whether one is), no other place shows: the learner
    // goes back to the check or sets it aside, plainly.
    const gate = checkGateOf(deskChecks, onDesks);
    if (gate && deskChecks) {
      return <CheckOpenGate state={gate} checks={deskChecks} onBack={backToCheck} />;
    }
    // The exam overlay pre-empts the tab body — it's entered only from the goal
    // banner and returns to the today tab on exit.
    if (examGoalId) {
      return <ExamScreen goalId={examGoalId} onExit={exitExam} onError={onError} />;
    }
    // The calibration overlay also pre-empts the tab body, but yields to the
    // practice/feedback stages so its "Practice next target" handoff runs the
    // ordinary practice loop — returning to the queue remounts (→ refreshes) it.
    const practicing = tab === "today" && (todayStage === "practice" || todayStage === "feedback");
    if (calibrationSessionId && !practicing) {
      return (
        <CalibrationScreen
          calibrationSessionId={calibrationSessionId}
          onPractice={openPractice}
          onReviewAnswer={(id) => {
            // Results of a finished quick check: feedback is revealed now.
            setQuickCheckActive(false);
            setPrimedRetry(false);
            setRedoContext(null);
            setAttemptId(id);
            setTab("today");
            setTodayStage("feedback");
          }}
          onOpenRepair={openRepair}
          onGuidedRedo={openGuidedRedo}
          onTeachFromCheck={teachFromCheck}
          onAsk={setAskTarget}
          onExit={exitCalibration}
          onError={onError}
        />
      );
    }
    // UX Phase 3 (§7.1, §10 3.1): in the simple shell Start and Today are one
    // place, the finite plan in minutes. Classic keeps both screens as they were.
    const todayPlace = () => (
      <TodayPlace
        finishCardShown={finishSummary !== null}
        key={snapshot.vault?.root}
        session={session}
        streak={snapshot.streak}
        onBeginSession={beginSession}
        onStartSession={startSessionHere}
        onOpenPractice={openPractice}
        onOpenPlanReading={(reading) => void openPlanReading(reading)}
        onEndSession={endSession}
        onAdd={() => setAddOpen(true)}
        onOpenPassage={(sourceId, spanId, reading) => void openPassage(sourceId, spanId, reading)}
        onResumeProblem={resumeProblem}
        onAsk={setAskTarget}
        onTakeExam={openExam}
        subjects={subjectOptions}
        wrapUp={wrapUpLine("today")}
        {...(algoConfig().lessons ? { onStartLesson: setLessonEntry } : {})}
        onLessonOffer={openPlanOffer}
        lessonOpen={lessonEntry !== null}
        aiConnection={aiConnection}
        onConnectAi={() => setConnectOpen(true)}
        onOpenBook={openBook}
        onOpenLibrary={() => {
          setLibraryView("books");
          gotoTab("library");
        }}
        onOpenReader={() => gotoTab("reader")}
        onError={onError}
      />
    );
    if (simple && tab === "start") return todayPlace();
    if (tab === "start") {
      const start = (
        <StartScreen
          onBegin={beginSession}
          onError={onError}
          vault={snapshot.vault}
          streak={snapshot.streak}
          onNewVault={() => setNewVaultOpen(true)}
        />
      );
      // UX Phase 2: Start is Today's no-session view in the simple shell.
      return simple ? <>{wrapUpLine("today")}{start}</> : start;
    }
    if (tab === "today") {
      if (todayStage === "practice" && session && practiceItemId) {
        return (
          <PracticeScreen
            key={`${session.sessionId}:${practiceItemId}:${handoffEpoch}`}
            session={session}
            practiceItemId={practiceItemId}
            sessionMoved={sessionMoved !== null}
            schedulerCandidateId={schedulerCandidateForServe({
              offer: practiceOffer,
              practiceItemId,
              primedRetry,
              guidedRedo: redoContext !== null,
              restoredSubmissionId: restored.submissionId
            })}
            proposalOrigin={proposalOriginForServe({
              offer: practiceOffer,
              practiceItemId,
              primedRetry,
              guidedRedo: redoContext !== null,
              restoredSubmissionId: restored.submissionId
            })}
            planPresentationId={planPresentationForServe({
              offer: practiceOffer,
              practiceItemId,
              primedRetry,
              guidedRedo: redoContext !== null,
              restoredPresentationId: restored.planPresentationId
            })}
            primed={primedRetry}
            redo={redoContext && redoContext.practiceItemId === practiceItemId ? redoContext : null}
            gradingReady={gradingReady}
            gradingProvider={gradingProvider}
            restoredAnswer={restored.answer}
            restoredHints={restored.hints}
            restoredSubmissionId={restored.submissionId}
            restoredStuck={restored.stuck}
            restoredTeachBack={restored.teachBack}
            restoredDisclosure={restored.selfGradeDisclosure}
            restoredFirstHintProgress={restored.firstHintProgress}
            restoredHintSeen={restored.hintSeen}
            restoredPageSeen={restored.pageSeen}
            onFeedback={openFeedback}
            onBlockEnd={openBlockReview}
            onContinueDiagnostic={openPractice}
            onBack={() => backFromPractice()}
            onCheckpointCleared={clearLocalCheckpoint}
            onDraftSaved={onPracticeDraft}
            onTeachBackActive={onTeachBackActive}
            onAskAvailabilityChange={onPracticeAskAllowed}
            onInspect={setInspectorId}
            onAsk={setAskTarget}
            onTeachFromCheck={teachFromCheck}
            onAskState={onPracticeAskState}
            onAskOpener={onPracticeAskOpener}
            onError={onError}
          />
        );
      }
      if (todayStage === "blockReview" && session && blockReview) {
        return (
          <DiagnosticReviewScreen
            blockEnd={blockReview.blockEnd}
            learningObjectId={blockReview.learningObjectId}
            learningObjectTitle={blockReview.learningObjectTitle}
            sessionId={session.sessionId}
            onContinueDiagnostic={openPractice}
            onAsk={setAskTarget}
            onTeachFromCheck={teachFromCheck}
            onOpenRepair={openRepair}
            onGuidedRedo={openGuidedRedo}
            onBack={() => {
              setBlockReview(null);
              setTodayStage("queue");
            }}
            onError={onError}
            // The repair step over the results owns the keyboard (Codex review F2).
            keysSuspended={repairMisconceptionId !== null}
          />
        );
      }
      if (todayStage === "offer" && planOffer && session) {
        return (
          <LessonOfferPage
            key={planOffer.offer.decisionId ?? planOffer.blockId}
            step={planOffer}
            sessionId={session.sessionId}
            {...(algoConfig().lessons ? { onStartLesson: setLessonEntry } : {})}
            onAnswered={answerPlanOffer}
            onGone={() => {
              closeOfferPage();
              void dailyPlanQuery.refetch().catch(() => undefined);
            }}
            onSomethingElse={answerSomethingElseOnOffer}
            onError={onError}
          />
        );
      }
      if (todayStage === "feedback" && attemptId) {
        // UX Phase 4 (§7.5): Next returns to where the attempt started; an
        // attempt opened from the Reader goes back to its passage. Classic
        // keeps Next on the plan or the queue, as before.
        const fromReader = simplePracticeFeedback() && returnsToReader(readerReturn, practiceItemId);
        const planNext = Boolean(session && !calibrationSessionId && planServing);
        // Reader CA2 (§7.1): feedback's Ask docks beside it, so the attempt
        // and its feedback stay in view (it covers nothing).
        const feedbackDock = algoConfig().ask !== null && askTarget?.context === "feedback" ? askTarget : null;
        return (
          <DockedAsk panel={feedbackDock ? (
            <AskOverlay variant="docked" target={feedbackDock} onClose={() => setAskTarget(null)} onToast={notify}
              onOpenPractice={(practiceItemId, origin) => openPractice(practiceItemId, null, origin ?? null)} />
          ) : null}>
          <FeedbackScreen
            attemptId={attemptId}
            sessionId={session?.sessionId ?? null}
            onOpenRepair={openRepair}
            origin={feedbackOrigin({ fromReader, planServing: planNext })}
            // Daily-loop P2: Next opens the head of the live queue. A calibration
            // round returns to its own screen, which names the next target.
            nextQueue={session && !calibrationSessionId && !fromReader ? todayQueueInput(session) : null}
            onOpenNext={openPractice}
            nextPlan={session && planNext && !fromReader ? { sessionId: session.sessionId } : null}
            onPlanStep={routePlanStep}
            {...(algoConfig().lessons ? { onStartLesson: setLessonEntry } : {})}
            lessonsRefused={checkHeld}
            onNext={fromReader ? () => backFromPractice({ showProblem: false }) : () => setTodayStage("queue")}
            onBack={() => backFromPractice()}
            onOpenNotes={() => gotoTab("library")}
            onPrimedRetry={openPrimedRetry}
            onGuidedRedo={openGuidedRedo}
            onOpenPractice={openPractice}
            onOpenLibraryFile={openLibraryFile}
            onOpenPassage={(sourceId, spanId, reading) => void openPassage(sourceId, spanId, reading)}
            onInspect={setInspectorId}
            onPaletteEntities={onPaletteEntities}
            onAsk={setAskTarget}
            onError={onError}
            onOpenStudied={(restoration) => void openStudied(restoration)}
            // The repair step over feedback owns the keyboard (Codex review F2).
            keysSuspended={repairMisconceptionId !== null}
            // The overlays that cover feedback hide its full answer; its
            // return is a new exposure (UX Phase 4, final verification F1).
            answerCovered={repairMisconceptionId !== null || inspectorId !== null || goalWizardOpen
              || (askTarget !== null && feedbackDock === null)}
          />
          </DockedAsk>
        );
      }
      if (simple) return todayPlace();
      const today = (
        <TodayScreen
          key={snapshot.vault?.root}
          subjects={subjectOptions}
          session={session}
          gradingReady={gradingReady}
          gradingProvider={gradingProvider}
          algorithmVersion={snapshot.vault?.algorithmVersion ?? "unknown"}
          onOpenPractice={openPractice}
          onOpenPrimedPractice={openPrimedRetry}
          onAsk={setAskTarget}
          onPaletteEntities={onPaletteEntities}
          onEndSession={endSession}
          onInspect={setInspectorId}
          onTakeExam={openExam}
          noGoalBannerDismissed={todayNoGoalBannerDismissed}
          onDismissNoGoalBanner={() => setTodayNoGoalBannerDismissed(true)}
          onGotoReader={() => setTab("reader")}
          readerSeedingActive={
            (snapshot.vault?.counts.learningObjects ?? 0) > 0 &&
            (snapshot.vault?.counts.practiceItems ?? 0) === 0
          }
          onOpenPlanReading={(reading) => void openPlanReading(reading)}
          onRequireSession={() => {
            setTab("start");
            needSession("plan");
          }}
          onBeginSession={beginSession}
          {...(algoConfig().lessons ? { onStartLesson: setLessonEntry } : {})}
          onError={onError}
        />
      );
      // Always the same shape, so the line arriving never remounts Today.
      return <>{wrapUpLine("today")}{today}</>;
    }
    if (tab === "graph") {
      return <GraphScreen onInspect={setInspectorId} onError={onError} simple={simple} />;
    }
    if (tab === "lessons") {
      return <LessonsPage lessonsOn={Boolean(algoConfig().lessons)} lessonShown={lessonEntry !== null} onOpenLesson={openLessonEntry} />;
    }
    // UX Phase 2 (§5.2): the demoted tabs, and the tools that had none, under
    // the hood. Each tool's screen mounts exactly as before.
    if (simple && placeOfTab(tab) === "underhood") {
      const tool = uthToolOfTab(tab, uthToolState);
      return (
        <UnderTheHoodScreen tool={tool} onSelectTool={selectUthTool} counts={{ proposals: navBadges.proposals, maintain: navBadges.maintain }}>
          {renderUthTool(tool)}
        </UnderTheHoodScreen>
      );
    }
    if (tab === "ingest") {
      return renderIngest();
    }
    if (tab === "library") {
      return <>{wrapUpLine("library")}{libraryPlace()}</>;
    }
    if (tab === "proposals") {
      return renderProposals();
    }
    if (tab === "registry") {
      return renderRegistry();
    }
    return renderRemainingTabs();
  }

  function renderIngest() {
    return (
        <IngestScreen
          jobId={ingestJobId}
          onJobIdChange={setIngestJobId}
          onProceedToPropose={gotoProposalBatch}
          onCreateStudyMap={() => {
            setQuickAddGuided(false);
            setQuickAddDefaultSubjectId(null);
            setQuickAddOpen(true);
          }}
          guideActive={ingestGuideActive}
          onDismissGuide={() => setIngestGuideActive(false)}
        />
      );
  }

  function renderProposals() {
      if (!snapshot) return null;
      return (
        <ProposalsScreen
          authoringReady={snapshot.health.ai.ready}
          authoringProvider={snapshot.health.ai.activeProvider}
          onInspect={setInspectorId}
          onPaletteEntities={onPaletteEntities}
          onError={onError}
          onHandoff={gotoLibraryProposal}
          focusPatchId={proposalFocusPatchId}
          onFocusConsumed={() => setProposalFocusPatchId(null)}
        />
      );
  }

  function renderRegistry() {
      return (
        <RegistryReviewScreen
          subjectId={registrySubjectId}
          subjects={subjectOptions}
          onSelectSubject={setRegistrySubjectId}
          onOpenSource={(extractionId, spanId, entityType, entityId) =>
            // ING M8 (§11): opens originate from the entity provenance panel embedded
            // in the registry cards, so tag exposure with the provenance_panel context.
            setOpenSource({ extractionId, spanId, context: "provenance_panel", entityType, entityId })
          }
        />
      );
  }

  function renderMaintain() {
      return (
        <MaintenanceScreen
          subjects={subjectOptions}
          onError={onError}
          onInspect={setInspectorId}
          onOpenAdjudication={() => setAdjudicateOpen(true)}
        />
      );
  }

  // UX Phase 2 (§5.2): one tool's screen, unchanged inside.
  function renderUthTool(tool: UthToolId) {
    switch (tool) {
      case "ingest":
        return renderIngest();
      case "proposals":
        return renderProposals();
      case "registry":
        return renderRegistry();
      case "maintain":
        return renderMaintain();
      case "graph-editor":
        return <GraphScreen onInspect={setInspectorId} onError={onError} />;
      case "analyst":
        return <KnowledgeMapView onInspect={setInspectorId} onError={onError} />;
      case "mistakes":
        return <MistakesTool onOpen={() => setReviewOpen(true)} />;
      case "calibration":
        return <CalibrationTool session={session} onOpenCalibration={(id) => openCalibration(id)} onError={onError} />;
      case "data":
        return <DataTool onError={onError} />;
      case "files":
        return <LibraryScreen {...libraryFilesProps} />;
      case "inspector":
        return <InspectorTool recentIds={unique([practiceItemId, attemptId, ...paletteEntityIds])} onInspect={setInspectorId} />;
      case "spend":
        return (
          <SpendTool
            onOpenSettings={() => {
              setSettingsDetails(true);
              setSettingsOpen(true);
            }}
          />
        );
    }
  }

  /** The Reader place: the desks (spec §21.1; the old standalone Reader is retired). */
  function renderDesks(root: string) {
    return (
      <DeskShell
        key={root}
        vaultKey={root}
        {...(deskChecks ? { checks: deskChecks } : {})}
        onError={onError}
        firstSourceId={readerSource?.card.sourceId ?? null}
        // Skim is the mute button on the desks too: leaving them while the book being read is skimmed offers nothing.
        onSkimmingChange={noteReaderSkimming}
        onReadingChange={setDeskBook}
        {...(simple ? { askRequest: readerAskRequest } : {})}
        // Every way into the Reader (the shelf, Today's threads and citations, a return from feedback, a lesson's
        // "Look in my library") opens its book or search on the desk in view, once per open.
        openRequest={readerSource || readerLibrarySearch?.seq === readerOpenSeq ? {
          seq: readerOpenSeq, sourceId: readerSource?.card.sourceId ?? null, spanId: readerSource?.spanId ?? null,
          reading: readerSource?.reading ?? null,
          ...(readerLibrarySearch?.seq === readerOpenSeq ? { phrase: readerLibrarySearch.phrase } : {}),
        } : null}
        reader={{ onCheckMe: checkMeFromReader, onUseExercise: exerciseFromReader, ...(algoConfig().lessons ? { onTeachMe: teachMeFromReader } : {}), ...(readerWorkbench ? { workbench: readerWorkbench } : {}) }}
        {...(algoConfig().lessons ? { lessons: { request: deskLessonRequest, onProbe: openProbeScreen, onConsumed: (seq: number) => setDeskLessonRequest((now) => (now?.seq === seq ? null : now)), onQuickCheck: (ids: string[]) => void startQuickCheck(ids), onLookInLibrary: lookInLibrary } } : {})}
      />
    );
  }

  // The desks are a library's: with none open there is nothing to read (the old Reader's offline demo chapter went with
  // it; captures there were never kept).
  const readerWithoutLibrary = (
    <div style={{ padding: "22px 32px", fontFamily: FONT_MONO, fontSize: 12, color: COLOR.textDim }}>
      Open a library to read in it.
    </div>
  );

  function renderRemainingTabs() {
    if (!snapshot) return null;
    if (tab === "reader") {
      if (planReading) {
        return (
          <div style={{ display: "flex", flexDirection: "column", flex: 1, minHeight: 0 }}>
            <PlanReadingBanner
              reading={planReading.reading}
              estMinutes={planReading.estMinutes}
              sessionId={session?.sessionId ?? null}
              onBack={() => {
                setPlanReading(null);
                setTab("today");
                setTodayStage("queue");
              }}
              onError={onError}
            />
            {/* The plan's reading on the desks: its book opened (or focused) at the section. */}
            {vaultRoot ? renderDesks(vaultRoot) : readerWithoutLibrary}
          </div>
        );
      }
      return vaultRoot ? renderDesks(vaultRoot) : readerWithoutLibrary;
    }
    if (tab === "maintain") {
      return renderMaintain();
    }
    return <EmptyPlaceholder title={tab} />;
  }

  // While a check is open the app's overlays that show study material (review, the inspector, a lesson, Ask, open in
  // source, the palette's search) stay closed: anything they showed would sit outside the veils.
  const checkHeld = Boolean(deskChecks?.holding());
  const shellTree = (
    <>
      <TerminalFrame
        active={tab}
        onTab={gotoTab}
        aiReady={settingsHealthy}
        aiManual={manualGrading}
        vaultRoot={snapshot?.vault?.root}
        onSelectVault={(path) => void changeVault(path).catch(() => undefined)}
        settingsOpen={settingsOpen}
        badges={navBadges}
        onAdd={snapshot ? () => setAddOpen(true) : undefined}
        shell={shell}
        simpleNav={{
          active: placeOfTab(tab),
          onPlace: gotoPlace,
          onPalette: () => setPaletteOpen(true),
          onSettings: () => gotoTab("settings"),
          onUnderTheHood: openUnderTheHood,
          onKeyboardHelp: () => setKeysHelpOpen(true),
          onNewLibrary: () => setNewVaultOpen(true),
          gradingTrouble,
          onFixGrading: () => gotoTab("settings")
        }}
      >
        {!simple && toast && !settingsOpen ? (
          <div className="toast" role="status" aria-live="polite" aria-atomic="true" onClick={() => setToast(null)}>
            {toast}
          </div>
        ) : null}
        <ScreenErrorBoundary resetKey={simple && tab === "underhood" ? `underhood:${uthToolState}` : tab}>
          <Suspense fallback={<div role="status">Loading…</div>}>{renderBody()}</Suspense>
        </ScreenErrorBoundary>
      </TerminalFrame>
      {settingsOpen ? (
        <SettingsOverlay
          manualGrading={manualGrading}
          onSelectGradingProvider={changeGradingProvider}
          onHealthChanged={applyHealth}
          onToast={notify}
          onError={onError}
          openDetails={settingsDetails}
          onClose={() => {
            setSettingsOpen(false);
            dismissSettingsNotice();
            refreshAiConnection();
          }}
          notification={simple ? (settingsNotice?.text ?? null) : toast}
          onDismissNotification={dismissSettingsNotice}
        />
      ) : null}
      {reviewOpen && !checkHeld ? (
        <ReviewScreen
          onClose={() => setReviewOpen(false)}
          onError={onError}
          onRepair={(misconceptionId) => {
            setReviewOpen(false);
            openRepair(misconceptionId);
          }}
          onInspect={setInspectorId}
          inspectorOpen={Boolean(inspectorId)}
        />
      ) : null}
      <InspectorOverlay
        entityId={checkHeld ? null : inspectorId}
        // UX Phase 4.1: the question being answered keeps its answer to itself.
        answeringItemId={tab === "today" && todayStage === "practice" ? practiceItemId : null}
        onClose={() => setInspectorId(null)}
        onInspect={setInspectorId}
        onError={onError}
        onQuickCheck={(ids) => void startQuickCheck(ids)}
        {...(algoConfig().lessons ? { onTeachMe: (learningObjectId: string, title: string) => {
          setInspectorId(null);
          openLessonEntry({ kind: "open", entry: "learning_object", learningObjectIds: [learningObjectId], title });
        } } : {})}
      />
      {lessonEntry && !checkHeld ? (
        <Suspense fallback={<div role="status">Loading…</div>}>
          <LessonScreen
            entry={lessonEntry}
            // Its way back names the place it was opened over ("← Lessons" from the Lessons tab, else that place).
            backTo={PLACES.find((place) => place.id === placeOfTab(tab))?.label ?? "Today"}
            onClose={(kept) => {
              setLessonEntry(null);
              const back = probeReturn.current;
              probeReturn.current = null;
              if (back) back();
              else if (kept) notify(LESSON_KEPT);
            }}
            onQuickCheck={(ids) => void startQuickCheck(ids, () => setLessonEntry(null))}
            onLookInLibrary={lookInLibrary}
            {...(lessonFromCheckFailed ? { onOpenFailed: lessonFromCheckFailed } : {})}
            onError={onError}
          />
        </Suspense>
      ) : null}
      <AskOverlay
        // Reader CA2: a feedback Ask docks beside feedback instead (above).
        target={checkHeld || (algoConfig().ask !== null && askTarget?.context === "feedback" && tab === "today" && todayStage === "feedback")
          ? null : askTarget}
        onClose={() => setAskTarget(null)}
        onToast={notify}
        onOpenPractice={(practiceItemId, origin) => openPractice(practiceItemId, null, origin ?? null)}
      />
      {openSource && !checkHeld ? (
        <OpenInSource
          extractionId={openSource.extractionId}
          spanId={openSource.spanId}
          context={openSource.context}
          entityType={openSource.entityType}
          entityId={openSource.entityId}
          onClose={() => setOpenSource(null)}
        />
      ) : null}
      {quickAddOpen ? (
        <QuickAddDialog
          subjects={subjectOptions}
          defaultSubjectId={quickAddDefaultSubjectId ?? registrySubjectId ?? subjectOptions[0]?.id ?? null}
          guided={quickAddGuided}
          onClose={() => {
            setQuickAddOpen(false);
            setQuickAddGuided(false);
            setQuickAddDefaultSubjectId(null);
          }}
          onEnqueued={() => {
            setQuickAddOpen(false);
            setQuickAddGuided(false);
            setQuickAddDefaultSubjectId(null);
            setIngestGuideActive(true);
            setIngestJobId(null);
            setTab("ingest");
            notify(simple ? "Study map building — follow it here, in Imports & builds." : "Study map building — track it in Ingest");
          }}
        />
      ) : null}
      {newVaultOpen ? (
        <NewVaultWizard
          onClose={() => setNewVaultOpen(false)}
          onActivateVault={changeVault}
          onContinueInIngest={(subjectId) => {
            setQuickAddDefaultSubjectId(subjectId);
            setQuickAddGuided(true);
            setIngestGuideActive(true);
            setTab("ingest");
            setQuickAddOpen(true);
          }}
          onGotoTab={gotoTab}
          onToast={notify}
          onError={onError}
        />
      ) : null}
      {repairMisconceptionId ? (
        <RepairScreen
          misconceptionId={repairMisconceptionId}
          factorId={repairFactorId}
          sessionId={session?.sessionId ?? null}
          onClose={() => setRepairMisconceptionId(null)}
          onPractice={(practiceItemId) => {
            // Check the session BEFORE unmounting the overlay: openPrimedRetry
            // bails without a session, and losing the primed item id here used
            // to strand the freshly committed episode in `treatment`.
            if (!session && shellRef.current === "simple") {
              // UX Phase 3: an implicit session, then the primed retry.
              setRepairMisconceptionId(null);
              openPrimedRetry(practiceItemId);
              return;
            }
            if (!session) {
              setPendingPrimedItemId(practiceItemId);
              setRepairMisconceptionId(null);
              setTab("start");
              needSession("primed");
              return;
            }
            setRepairMisconceptionId(null);
            openPrimedRetry(practiceItemId);
          }}
          onProbe={(practiceItemId) => {
            // A causal disambiguation probe is a measurement, not a primed
            // retry: it opens cold so the attempt carries no repair context.
            setRepairMisconceptionId(null);
            openPractice(practiceItemId);
          }}
          onError={onError}
        />
      ) : null}
      {adjudicateOpen ? (
        <AdjudicationOverlay onClose={() => setAdjudicateOpen(false)} onError={onError} />
      ) : null}
      {addOpen ? (
        <AddPopover
          onClose={() => setAddOpen(false)}
          onAdd={(sources, options) => void addSources(sources, options)}
          busy={adder.busy}
          message={adder.message}
        />
      ) : null}
      {connectOpen || aiOkAsked ? (
        <ConnectAISheet
          onClose={(connection) => {
            setConnectOpen(false);
            refreshAiConnection();
            // "Not now" leaves what waits for the OK waiting; given, a refused request is sent again once.
            answerAiOk(connection?.consented === true);
          }}
          onConnected={(connection) => {
            setAiConnection(connection);
            if (connection.consented && connection.needs === null) answerAiOk(true);
            invalidateAllQueries();
            // The settings dot reads the new connection at once, not after a
            // restart (usability round 1: it stayed red after "Connected").
            void api.getRuntimeHealth().then(applyHealth).catch(() => undefined);
          }}
          onOpenSettings={() => {
            setConnectOpen(false);
            setSettingsDetails(true);
            gotoTab("settings");
          }}
        />
      ) : null}
      {/* Plan-first transport T1: the ChatGPT plan is unavailable and OpenRouter could serve. */}
      <PlanFallbackOffer onContinueWithChatGPT={() => setConnectOpen(true)} />
      {/* Mobile M2a (§6.5): the session moved to a phone, or a start found one open there. */}
      <SessionMovedBanner
        moved={sessionMoved}
        onAdoptBack={adoptSessionBack}
        onStartFresh={startFreshOverMoved}
        onLetGo={letGoOfEndedSession}
      />
      <SessionElsewherePrompt />
      {fileDragging ? <DropOverlay /> : null}
      {simple && !settingsOpen ? <NoticeHost notices={notices} holding={readerHolding} onChange={setNotices} /> : null}
      {keysHelpOpen ? <KeyboardHelp shell={shell} onClose={() => setKeysHelpOpen(false)} /> : null}
      {/* The palette's "Set a goal": the one wizard Today and the goal band open too. Creating a goal marks the goals
          read again wherever they are shown. */}
      {goalWizardOpen ? <GoalWizard onClose={() => setGoalWizardOpen(false)} onCreated={() => undefined} onError={onError} /> : null}
      <SessionFinishHud summary={finishSummary} onDismiss={() => setFinishSummary(null)} />
      <CommandPalette
        open={paletteOpen && !checkHeld}
        session={session}
        entityIds={unique([practiceItemId, attemptId, ...paletteEntityIds])}
        practiceItemIds={unique([practiceItemId, ...palettePracticeItemIds])}
        subjects={snapshot?.vault?.subjects ?? []}
        onClose={() => setPaletteOpen(false)}
        onGoto={gotoTab}
        onOpenPractice={openPractice}
        onOpenCalibration={openCalibration}
        onOpenAdjudication={() => setAdjudicateOpen(true)}
        onInspect={setInspectorId}
        onAsk={askCurrentContext}
        onError={onError}
        shell={shell}
        {...(simple ? { plainCommands: paletteCommands() } : {})}
      />
    </>
  );
  // Simple shell: its chrome is a key-isolated region (fix round 4).
  return simple ? <ShellChromeRoot>{shellTree}</ShellChromeRoot> : shellTree;
}

function noSubscription(): () => void {
  return () => undefined;
}

function noVersion(): number {
  return 0;
}

/** Ids for the inline checks' requests (a begin, a submission, an exposure): unique on this machine. */
function mintCheckId(prefix: string): string {
  return `${prefix}_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 10)}`;
}

function unique(values: Array<string | null>): string[] {
  return Array.from(new Set(values.filter((value): value is string => Boolean(value))));
}
