// WB3 integration wiring tests for TodayScreen, PracticeScreen, and FeedbackScreen:
// verifies CalmDailyRings, IgnitionLaunchCard, ZeroSighWrapUp, guilt-free "Not right now"
// deferral + 3x triage banner, FrictionReactionChips + Return bridge, and strictly
// post-answer MotivationAnchorToggle.
import type { ComponentProps } from "react";
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { FeedbackBundle, PracticeItemDetail } from "../../api/dto";
import { clear } from "../../api/queryCache";
import { setAlgoConfig } from "../../app/algoConfig";
import { TodayScreen } from "../TodayScreen";
import { PracticeScreen } from "../PracticeScreen";
import { FeedbackScreen } from "../FeedbackScreen";

const { api } = vi.hoisted(() => ({
  api: {
    // TodayScreen mocks
    getDailyPlan: vi.fn(),
    getTodayHeadline: vi.fn(),
    getTodayQueue: vi.fn(),
    goalsList: vi.fn(),
    getDecayPressure: vi.fn(),
    getQueueRevision: vi.fn(),
    listIngestBatches: vi.fn(),
    openQueueItem: vi.fn(),
    listQuestionQueue: vi.fn(),
    endSession: vi.fn(),
    // PracticeScreen mocks
    getPracticeItem: vi.fn(),
    getProbeContract: vi.fn(),
    recoverPracticeSubmission: vi.fn(),
    acknowledgePracticeSubmission: vi.fn(),
    savePracticeDraft: vi.fn(),
    submitAttempt: vi.fn(),
    skipPracticeItem: vi.fn(),
    // FeedbackScreen mocks
    getFeedback: vi.fn(),
    getAttemptTrace: vi.fn(),
    getAttemptTraceEvidence: vi.fn(),
    getGradingClarification: vi.fn(),
    diagnosisStatus: vi.fn(),
    recordAnswerDisplay: vi.fn(),
    // WB3 Adherence & Practice Craft RPCs
    adherenceLaunchSurface: vi.fn(),
    adherenceSetPauseDay: vi.fn(),
    adherenceSetCliffhanger: vi.fn(),
    adherenceWrapUpSummary: vi.fn(),
    practiceDeferNotNow: vi.fn(),
    practiceRecordReaction: vi.fn(),
    practiceMotivationAnchor: vi.fn()
  }
}));

vi.mock("../../api/client", () => ({ api }));
vi.mock("../../components/InboxStrip", () => ({ InboxStrip: () => null }));
vi.mock("../../components/QuestionQueue", () => ({ QuestionQueuePanel: () => null }));
vi.mock("@tauri-apps/api/window", () => ({
  getCurrentWindow: () => ({ onCloseRequested: async () => vi.fn(), destroy: vi.fn() })
}));
vi.mock("../../render/MathLiveEditor", () => ({
  MathLiveEditor: (props: { value: string; onChange: (value: string) => void; disabled: boolean; placeholder?: string }) => (
    <textarea
      aria-label="answer"
      placeholder={props.placeholder}
      value={props.value}
      disabled={props.disabled}
      onChange={(event) => props.onChange(event.target.value)}
    />
  )
}));
vi.mock("../../render/MarkdownMath", () => ({
  MarkdownMath: ({ value }: { value: string }) => <span>{value}</span>
}));
vi.mock("../../components/ClaimSurface", () => ({
  ClaimSurface: () => null,
  mintVisitId: () => "visit_wb3"
}));
vi.mock("../../components/KnowledgeModel", () => ({
  AttemptTraceView: () => null,
  UnresolvedCauseCard: () => null,
  FacetEvidenceDrawer: () => null
}));
vi.mock("../../components/CardControls", () => ({
  CardControls: () => <div data-testid="mock-card-controls">card controls</div>,
  ProbeRemintAction: () => null
}));
vi.mock("../../components/RepairTrace", () => ({ RepairTraceBlocks: () => null }));

const LAUNCH_SURFACE = {
  version: 1,
  enabled: true,
  today: "2026-11-25",
  headline: "Check why the KL term drops in §10.1.2",
  headlineSource: "cliffhanger",
  eventAnchor: "Right after morning coffee",
  // A sidecar from before the fix named a question and its stem here; the client must open neither by id.
  ignitionStep: {
    kind: "plan_next",
    title: "One warm-up question from today's plan",
    ctaLabel: "Start 60s Ignition",
    estimatedSeconds: 90,
    penFree: true,
    practiceItemId: "pi_elbo_1",
    prompt: null
  },
  rings: {
    day: "2026-11-25",
    rings: {
      showUp: { label: "Show Up", current: 0, target: 1, progress: 0, closed: false },
      activeRecall: { label: "Active Recall", current: 1, target: 3, progress: 0.3333, closed: false },
      readingSynthesis: { label: "Reading & Synthesis", current: 0, target: 1, progress: 0, closed: false }
    },
    allClosed: false
  },
  streak: {
    today: "2026-11-25",
    streakDays: 8,
    pausedDaysInStreak: 1,
    todayActive: false,
    todayPaused: false,
    unpausedGapDays: 3,
    freshStartNeeded: true,
    label: "8-day streak · 1 rest day paused",
    rhythm14d: Array.from({ length: 14 }, (_, idx) => ({
      day: `2026-11-${String(12 + idx).padStart(2, "0")}`,
      status: idx === 13 ? "today_open" : "active",
      reason: null
    }))
  },
  trends28d: {
    windowDays: 28,
    coldCheckFluency: { direction: "up", arrow: "↑", recentMean: 0.89, priorMean: 0.77 },
    practiceRhythm: { direction: "steady", arrow: "→", recentActiveDays: 9, priorActiveDays: 9 },
    summaryLine: "answers on your own ↑ · rhythm steady"
  },
  freshStart: {
    needed: true,
    unpausedGapDays: 3,
    message: "Fresh start — one calm 60-second warm-up is enough to begin again."
  },
  evergreenRevisit: null
};

const WRAP_UP_SUMMARY = {
  version: 1,
  today: "2026-11-25",
  wholeLibrarySolidPct: 91,
  sessionAttempts: 8,
  hardestSharePct: 9,
  contextLine: "Today focused on your hardest 9%. Across your active library, ~91% of concepts remain solid.",
  peakReceipts: [
    {
      attemptId: "att_peak_1",
      practiceItemId: "pi_elbo_1",
      label: "ELBO decomposition",
      badge: "●",
      kind: "demonstrated_cold"
    }
  ],
  cliffhangerPrompt: "Handle for tomorrow?"
};

const SAMPLE_ITEM: PracticeItemDetail = {
  id: "pi_elbo_1",
  learningObjectId: "lo_elbo",
  learningObjectTitle: "ELBO decomposition",
  subject: "variational_inference",
  subjects: ["variational_inference"],
  practiceMode: "constructed_response",
  attemptTypesAllowed: ["independent_attempt", "hinted_attempt"],
  presentation: {
    practiceItemId: "pi_elbo_1",
    blocks: [{ kind: "prompt", markdown: "Decompose log p(X) into ELBO + KL.", label: null }]
  },
  prompt: "Decompose log p(X) into ELBO + KL.",
  expectedAnswer: "log p(X) = L(q) + KL(q || p).",
  hints: ["Introduce q(Z) inside the integral."],
  hintPolicy: { maxUsefulHints: 1 },
  candidateErrorTypes: [],
  tags: [],
  sourceRefs: [
    { refId: "src_bishop#s10", refType: "source", displayName: "Bishop", locator: "§10.1.2", path: "sources/bishop.md", quote: null }
  ],
  attempts: [],
  evidenceFacets: [],
  evidenceWeights: {},
  rubric: { maxPoints: 4, criteria: [{ id: "c1", description: "Correct identity", points: 4 }], fatalErrors: [] },
  mastery: { mean: 0.6, variance: 0.1 },
  elicitation: null,
  notRightNow: { offered: true, refusal: null, reason: null, letsGo: true }
} as unknown as PracticeItemDetail;

const SAMPLE_FEEDBACK: FeedbackBundle = {
  version: 1,
  attemptId: "att_wb3_1",
  practiceItemId: "pi_elbo_1",
  learningObjectId: "lo_elbo",
  learningObjectTitle: "ELBO decomposition",
  rubricScore: 4,
  maxPoints: 4,
  correctness: 1,
  graderConfidence: 0.94,
  gradingSource: "ai",
  fallbackReason: null,
  manualReviewReason: null,
  fsrsRating: "good",
  nextDueAt: "2026-11-28T00:00:00Z",
  criterionEvidence: [
    { criterionId: "c1", criterionDescription: "Correct identity", pointsAwarded: 4, pointsPossible: 4, evidence: null, notes: null, graderTier: 2 }
  ],
  fatalErrors: [],
  errorAttributions: [],
  surprise: {
    predictiveSurprise: 0.2,
    bayesianSurprise: 0.1,
    surpriseDirection: "positive",
    fsrsIntervalFactor: 1,
    followupThresholdNats: 0.9,
    triggeredActions: [],
    suppressedActions: [],
    gateDiagnostics: null
  },
  masteryBefore: { mean: 0.6, variance: 0.1 },
  masteryAfter: { mean: 0.72, variance: 0.08 },
  masteryStep: null,
  feedbackMd: "Exact decomposition.",
  repairSuggestions: [],
  guidedRedoAvailable: false,
  interventionNeed: null,
  primed: false,
  sourceRefs: [
    {
      refType: "source",
      kind: "pdf",
      title: "PRML",
      externalUrl: null,
      sourceId: "src_bishop",
      extractionId: "ext_bishop",
      spanId: "span_kl_10",
      notePath: null,
      locator: "§10.1.2",
      locatorResolved: true,
      sourceChanged: false,
      headingPath: null,
      sectionMd: null,
      video: null
    }
  ],
  followupQueued: false,
  heldForReview: false,
  learnerAnswerMd: "log p(X) = L(q) + KL(q || p)",
  learnerExplanationMd: null,
  answeredPresentation: null
} as unknown as FeedbackBundle;

beforeEach(() => {
  setAlgoConfig({ ui: { practiceFeedback: "simple" } });
  for (const fn of Object.values(api)) fn.mockReset();
  api.getDailyPlan.mockResolvedValue({ version: 1, enabled: false, plan: null });
  api.getTodayHeadline.mockResolvedValue({ version: 1, enabled: false });
  api.getTodayQueue.mockResolvedValue({
    version: 1,
    generatedAt: "2026-11-25T10:00:00Z",
    sessionId: null,
    sections: [],
    totalItems: 0
  });
  api.goalsList.mockResolvedValue({ version: 1, goals: [] });
  api.getDecayPressure.mockResolvedValue({ version: 1, pressure: null });
  api.getQueueRevision.mockResolvedValue({ version: 1, revision: 1 });
  api.listIngestBatches.mockResolvedValue({ version: 1, batches: [] });
  api.endSession.mockResolvedValue({ sessionId: "s_1", attemptsCount: 8 });
  api.adherenceLaunchSurface.mockResolvedValue(LAUNCH_SURFACE);
  api.adherenceSetPauseDay.mockResolvedValue({
    version: 1,
    event: { day: "2026-11-25", action: "pause", reason: "travel", paused: true },
    streak: {
      ...LAUNCH_SURFACE.streak,
      todayPaused: true,
      label: "8-day streak · 2 rest days paused"
    }
  });
  api.adherenceWrapUpSummary.mockResolvedValue(WRAP_UP_SUMMARY);
  api.adherenceSetCliffhanger.mockResolvedValue({
    version: 1,
    cliffhanger: { text: "Verify coordinate ascent update" }
  });
  api.getPracticeItem.mockResolvedValue(SAMPLE_ITEM);
  api.getProbeContract.mockResolvedValue({ version: 1, active: false });
  api.savePracticeDraft.mockResolvedValue({});
  api.acknowledgePracticeSubmission.mockResolvedValue({ acknowledged: true });
  api.getFeedback.mockResolvedValue(SAMPLE_FEEDBACK);
  api.getAttemptTrace.mockRejectedValue(new Error("no trace"));
  api.getAttemptTraceEvidence.mockRejectedValue(new Error("no evidence"));
  api.getGradingClarification.mockResolvedValue({ clarification: null });
  api.recordAnswerDisplay.mockResolvedValue({ version: 1, recorded: true });
  api.practiceMotivationAnchor.mockResolvedValue({ version: 1, anchor: null, visible: false });
  vi.stubGlobal("ResizeObserver", class { observe() {} disconnect() {} });
});

afterEach(() => {
  cleanup();
  clear();
  vi.unstubAllGlobals();
  setAlgoConfig(undefined);
});

describe("TodayScreen WB3 adherence wiring", () => {
  it("mounts CalmDailyRings + IgnitionLaunchCard from adherenceLaunchSurface and wires pause toggle & ignition CTA", async () => {
    const onOpenPractice = vi.fn();
    const onGotoReader = vi.fn();
    render(
      <TodayScreen
        session={null}
        algorithmVersion="wb3"
        onGotoReader={onGotoReader}
        onOpenPractice={onOpenPractice}
        onOpenPrimedPractice={vi.fn()}
        onAsk={vi.fn()}
        onEndSession={vi.fn()}
        onInspect={vi.fn()}
        onError={vi.fn()}
      />
    );

    expect(await screen.findByTestId("calm-daily-rings")).toBeTruthy();
    expect(screen.getByTestId("humane-streak-label").textContent).toBe("8-day streak · 1 rest day paused");
    expect(screen.getByTestId("trends-28d-line").textContent).toContain("answers on your own ↑");
    expect(screen.getByTestId("ignition-launch-card")).toBeTruthy();
    expect(screen.getByTestId("ignition-headline").textContent).toBe("Check why the KL term drops in §10.1.2");
    expect(screen.getByTestId("fresh-start-banner").textContent).toContain("Fresh Start");

    // Pause / Rest Day toggle calls adherenceSetPauseDay and updates streak label.
    fireEvent.click(screen.getByTestId("pause-reason-travel"));
    await act(async () => {
      fireEvent.click(screen.getByTestId("pause-day-toggle"));
    });
    expect(api.adherenceSetPauseDay).toHaveBeenCalledWith({
      day: "2026-11-25",
      action: "pause",
      reason: "travel"
    });
    await waitFor(() => {
      expect(screen.getByTestId("humane-streak-label").textContent).toBe("8-day streak · 2 rest days paused");
    });

    // The Ignition CTA never opens a question by id outside the router: with no plan and an empty list it opens
    // the desk.
    fireEvent.click(screen.getByTestId("start-ignition-btn"));
    expect(onOpenPractice).not.toHaveBeenCalled();
    expect(onGotoReader).toHaveBeenCalled();
  });

  it("mounts ZeroSighWrapUp on session end and saves tomorrow's cliffhanger handle", async () => {
    const onEndSession = vi.fn();
    render(
      <TodayScreen
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        session={{ sessionId: "s_1", availableMinutes: 25 } as any}
        algorithmVersion="wb3"
        onOpenPractice={vi.fn()}
        onOpenPrimedPractice={vi.fn()}
        onAsk={vi.fn()}
        onEndSession={onEndSession}
        onInspect={vi.fn()}
        onError={vi.fn()}
      />
    );

    await screen.findByTestId("calm-daily-rings");

    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: "finish session" }));
    });

    expect(api.endSession).toHaveBeenCalledWith("s_1");
    expect(api.adherenceWrapUpSummary).toHaveBeenCalledWith({ sessionId: "s_1" });
    expect(await screen.findByTestId("zero-sigh-wrap-up")).toBeTruthy();
    expect(screen.getByTestId("whole-library-context").textContent).toContain("~91% of concepts remain solid");
    expect(screen.getByTestId("peak-receipt-att_peak_1").textContent).toContain("ELBO decomposition");
    expect(onEndSession).toHaveBeenCalledOnce();

    fireEvent.change(screen.getByTestId("cliffhanger-input"), {
      target: { value: "Verify coordinate ascent update" }
    });
    await act(async () => {
      fireEvent.submit(screen.getByTestId("cliffhanger-form"));
    });
    expect(api.adherenceSetCliffhanger).toHaveBeenCalledWith({
      text: "Verify coordinate ascent update",
      sessionId: "s_1",
      deskId: null,
      goalId: null
    });
  });
});

describe("PracticeScreen WB3 deferral wiring", () => {
  function practiceProps(overrides: Partial<ComponentProps<typeof PracticeScreen>> = {}): ComponentProps<typeof PracticeScreen> {
    return {
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      session: { sessionId: "s_1" } as any,
      practiceItemId: "pi_elbo_1",
      gradingReady: true,
      gradingProvider: "codex",
      onFeedback: vi.fn(),
      onBlockEnd: vi.fn(),
      onContinueDiagnostic: vi.fn(),
      onBack: vi.fn(),
      onCheckpointCleared: vi.fn(),
      onDraftSaved: vi.fn(),
      onTeachBackActive: vi.fn(),
      onAskAvailabilityChange: vi.fn(),
      onInspect: vi.fn(),
      onAsk: vi.fn(),
      onError: vi.fn(),
      ...overrides
    };
  }

  it("defers guilt-free via 'Not right now' button and 'd' key, and shows triage banner on 3rd deferral", async () => {
    api.practiceDeferNotNow.mockResolvedValueOnce({
      version: 1,
      deferCountInRun: 1,
      backoffDays: 1,
      needsTriage: false,
      triagePrompt: null
    });
    const first = practiceProps();
    render(<PracticeScreen {...first} />);
    await screen.findByText("Decompose log p(X) into ELBO + KL.");

    // Typing 'd' inside the answer box does NOT defer.
    const textbox = screen.getByRole("textbox", { name: "answer" });
    fireEvent.keyDown(textbox, { key: "d" });
    expect(api.practiceDeferNotNow).not.toHaveBeenCalled();

    // Pressing 'd' outside typing targets defers guilt-free and returns via onBack.
    await act(async () => {
      fireEvent.keyDown(window, { key: "d" });
    });
    expect(api.practiceDeferNotNow).toHaveBeenCalledWith({
      practiceItemId: "pi_elbo_1",
      sessionId: "s_1",
      submissionId: expect.any(String)
    });
    expect(first.onBack).toHaveBeenCalledOnce();

    cleanup();
    api.practiceDeferNotNow.mockResolvedValueOnce({
      version: 1,
      deferCountInRun: 3,
      backoffDays: 7,
      needsTriage: true,
      triagePrompt: "Deferred 3× — rewrite, attach to a passage/goal, or retire?"
    });

    const third = practiceProps();
    render(<PracticeScreen {...third} />);
    await screen.findByText("Decompose log p(X) into ELBO + KL.");
    // "Not right now" is the one way past the question (the owner's word over "Skip"), its key shown on it.
    expect(screen.queryByRole("button", { name: "Skip" })).toBeNull();
    expect(screen.queryByText("skip")).toBeNull();

    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: "Not right now (d)" }));
    });
    expect(await screen.findByTestId("practice-defer-triage-banner")).toBeTruthy();
    expect(screen.getByTestId("practice-defer-triage-banner").textContent).toContain(
      "Deferred 3× — rewrite, attach to a passage/goal, or retire?"
    );
    expect(third.onBack).not.toHaveBeenCalled();
  });

  it("below the tag, where a deferral lets nothing go, Skip stays beside it and ^s skips", async () => {
    api.getPracticeItem.mockResolvedValue({ ...SAMPLE_ITEM, notRightNow: { offered: true, refusal: null, reason: null, letsGo: false } });
    api.skipPracticeItem.mockResolvedValue({ version: 1, sections: [] });
    render(<PracticeScreen {...practiceProps()} />);
    await screen.findByText("Decompose log p(X) into ELBO + KL.");

    expect(screen.getByRole("button", { name: "Skip" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Not right now (d)" })).toBeTruthy();
    await act(async () => {
      fireEvent.keyDown(window, { key: "s", ctrlKey: true });
    });
    expect(api.skipPracticeItem).toHaveBeenCalledOnce();
    expect(api.practiceDeferNotNow).not.toHaveBeenCalled();
  });

  it("no control, button or key puts off what the server refuses (a probe, a teach-back)", async () => {
    api.getPracticeItem.mockResolvedValue({ ...SAMPLE_ITEM, notRightNow: { offered: false, refusal: "probe", reason: "This short check is part of a diagnosis: skip it to leave it.", letsGo: true } });
    api.skipPracticeItem.mockResolvedValue({ version: 1, sections: [] });
    render(<PracticeScreen {...practiceProps()} />);
    await screen.findByText("Decompose log p(X) into ELBO + KL.");

    expect(screen.queryByRole("button", { name: /Not right now/ })).toBeNull();
    expect(screen.getByRole("button", { name: "Skip" })).toBeTruthy();
    await act(async () => {
      fireEvent.keyDown(window, { key: "d" });
      fireEvent.keyDown(window, { key: "s", ctrlKey: true });
    });
    expect(api.practiceDeferNotNow).not.toHaveBeenCalled();
    expect(api.skipPracticeItem).toHaveBeenCalledOnce();
  });

  it("during an open probe presentation the bare d key puts nothing off", async () => {
    api.getProbeContract.mockResolvedValue({
      version: 1, active: true, presentationId: "pp_1", forcedAttemptType: "diagnostic_probe",
      restrictions: { hintsDisabled: true, askTutorDisabled: true, workedExampleDisabled: true, answerRevealDisabled: true, feedbackDeferred: true }
    });
    render(<PracticeScreen {...practiceProps()} />);
    await screen.findByText("Decompose log p(X) into ELBO + KL.");

    await act(async () => {
      fireEvent.keyDown(window, { key: "d" });
    });
    expect(api.practiceDeferNotNow).not.toHaveBeenCalled();
    expect(screen.queryByRole("button", { name: /Not right now/ })).toBeNull();
  });

  it("a check with a deadline offers no deferral, says why in one sentence, and neither d nor ^s puts it off", async () => {
    const sentence = "This is a check: answer it now, or leave it and it stays due.";
    api.getPracticeItem.mockResolvedValue({ ...SAMPLE_ITEM, notRightNow: { offered: false, refusal: "check", reason: sentence, letsGo: true } });
    api.skipPracticeItem.mockResolvedValue({ version: 1, sections: [] });
    const props = practiceProps();
    render(<PracticeScreen {...props} />);
    await screen.findByText("Decompose log p(X) into ELBO + KL.");

    expect(screen.queryByRole("button", { name: /Not right now/ })).toBeNull();
    expect(screen.queryByTestId("practice-defer-not-now")).toBeNull();
    expect(screen.getByTestId("practice-check-not-deferrable").textContent).toBe(sentence);
    expect(screen.queryByText(/ends this check/)).toBeNull();
    await act(async () => {
      fireEvent.keyDown(window, { key: "d" });
    });
    expect(api.practiceDeferNotNow).not.toHaveBeenCalled();
    expect(api.skipPracticeItem).not.toHaveBeenCalled();
    // ^s is Skip on a check, as anywhere: it leaves the check due, and the screen goes back.
    await act(async () => {
      fireEvent.keyDown(window, { key: "s", ctrlKey: true });
    });
    expect(api.skipPracticeItem).toHaveBeenCalledExactlyOnceWith({ sessionId: "s_1", practiceItemId: "pi_elbo_1" });
    await waitFor(() => expect(props.onBack).toHaveBeenCalledOnce());
    expect(api.practiceDeferNotNow).not.toHaveBeenCalled();
  });

  it("waits for the draft saves already queued and saves nothing after, the triage prompt included", async () => {
    let release: (value: unknown) => void = () => undefined;
    api.savePracticeDraft.mockImplementation(() => new Promise((resolve) => { release = resolve; }));
    api.practiceDeferNotNow.mockResolvedValueOnce({
      version: 1, deferCountInRun: 3, backoffDays: 7, needsTriage: true,
      triagePrompt: "Deferred 3× — rewrite, attach to a passage/goal, or retire?"
    });
    render(<PracticeScreen {...practiceProps()} />);
    await screen.findByText("Decompose log p(X) into ELBO + KL.");
    fireEvent.change(screen.getByRole("textbox", { name: "answer" }), { target: { value: "half an answer" } });
    await waitFor(() => expect(api.savePracticeDraft).toHaveBeenCalledTimes(1));

    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: "Not right now (d)" }));
    });
    // The save in flight lands first: the server's clearing of the checkpoint is then the last word.
    expect(api.practiceDeferNotNow).not.toHaveBeenCalled();
    await act(async () => {
      release({});
    });
    await waitFor(() => expect(api.practiceDeferNotNow).toHaveBeenCalledOnce());
    expect(await screen.findByTestId("practice-defer-triage-banner")).toBeTruthy();

    const saves = api.savePracticeDraft.mock.calls.length;
    fireEvent.change(screen.getByRole("textbox", { name: "answer" }), { target: { value: "half an answer, typed on" } });
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 450));
    });
    cleanup();
    expect(api.savePracticeDraft.mock.calls.length).toBe(saves);
  });
});

describe("FeedbackScreen WB3 friction chips & motivation anchor wiring", () => {
  function feedbackProps(overrides: Partial<ComponentProps<typeof FeedbackScreen>> = {}): ComponentProps<typeof FeedbackScreen> {
    return {
      attemptId: "att_wb3_1",
      sessionId: "s_1",
      onNext: vi.fn(),
      onBack: vi.fn(),
      onOpenNotes: vi.fn(),
      onPrimedRetry: vi.fn(),
      onOpenPassage: vi.fn(),
      onOpenStudied: vi.fn(),
      onInspect: vi.fn(),
      onAsk: vi.fn(),
      onError: vi.fn(),
      ...overrides
    };
  }

  it("records friction reaction, exposes 1-click return bridge on parroting/fuzzy_why, and opens anchored passage", async () => {
    api.practiceRecordReaction.mockResolvedValue({
      version: 1,
      reactionId: "react_1",
      attemptId: "att_wb3_1",
      reaction: "parroting",
      returnBridge: {
        available: true,
        label: "Return to passage + c",
        extractionId: "ext_bishop",
        spanId: "span_kl_10",
        deskId: "desk_1"
      }
    });
    const cb = feedbackProps();
    render(<FeedbackScreen {...cb} />);

    expect(await screen.findByTestId("friction-reaction-chips")).toBeTruthy();
    expect(screen.queryByTestId("reaction-return-bridge")).toBeNull();

    await act(async () => {
      fireEvent.click(screen.getByTestId("reaction-chip-parroting"));
    });

    expect(api.practiceRecordReaction).toHaveBeenCalledWith({
      attemptId: "att_wb3_1",
      reaction: "parroting"
    });
    const bridgeBtn = await screen.findByTestId("reaction-return-bridge");
    fireEvent.click(bridgeBtn);
    expect(cb.onOpenPassage).toHaveBeenCalledWith("src_bishop", "span_kl_10", "ext_bishop");
  });

  it("renders MotivationAnchorToggle collapsed post-answer when eligible and hides it when null", async () => {
    api.practiceMotivationAnchor.mockResolvedValueOnce({
      version: 1,
      visible: true,
      anchor: {
        practiceItemId: "pi_elbo_1",
        toggleLabel: "why I saved this ▸",
        originSummary: "Origin: you asked this on 2026-11-12 while deriving §10.1.2."
      }
    });
    render(<FeedbackScreen {...feedbackProps()} />);

    const toggle = await screen.findByTestId("motivation-anchor-toggle");
    expect(api.practiceMotivationAnchor).toHaveBeenCalledWith({
      practiceItemId: "pi_elbo_1",
      attemptId: "att_wb3_1"
    });
    expect(toggle.textContent).toBe("why I saved this ▸");
    expect(screen.queryByTestId("motivation-anchor-body")).toBeNull();

    fireEvent.click(toggle);
    expect(screen.getByTestId("motivation-anchor-body").textContent).toContain("deriving §10.1.2");

    cleanup();
    api.practiceMotivationAnchor.mockResolvedValueOnce({
      version: 1,
      visible: false,
      anchor: null
    });
    render(<FeedbackScreen {...feedbackProps()} />);
    await screen.findByTestId("friction-reaction-chips");
    expect(screen.queryByTestId("motivation-anchor")).toBeNull();
  });
});
