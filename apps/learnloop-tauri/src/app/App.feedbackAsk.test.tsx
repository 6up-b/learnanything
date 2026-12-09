// Owner bug (Dec 7): asking the tutor from the feedback screen took the learner to Today with the old Ask modal open,
// instead of answering in the pane beside feedback. Feedback's Ask docks beside it (Reader CA2), but the App kept it in
// the one ask state the modal also reads, so whatever left feedback (Next, Back, a stray key) carried the feedback
// question onto Today as the modal. Leaving feedback closes its dock; closing the dock keeps feedback; a feedback
// question continued from Today's own question line still opens the Ask there.
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { clear } from "../api/queryCache";

const stubs = vi.hoisted(() => ({
  api: {} as Record<string, (...args: unknown[]) => unknown>
}));

vi.mock("@tauri-apps/api/event", () => ({ listen: vi.fn(async () => () => undefined) }));
vi.mock("@tauri-apps/plugin-dialog", () => ({ open: vi.fn(async () => null) }));
vi.mock("../components/useSourceFileDrop", () => ({ useSourceFileDrop: () => false, pickSourceFiles: async () => [] }));
vi.mock("../components/InboxStrip", () => ({ InboxStrip: () => null }));

vi.mock("../api/client", () => {
  const base: Record<string, unknown> = {
    checkOpenInline: vi.fn(async () => ({ administration: null })),
    loadVault: vi.fn(async () => ({
      vault: { root: "/vault", subjects: [], subjectTitles: [], counts: { learningObjects: 4, practiceItems: 6 }, algorithmVersion: "mvp-0.54" },
      health: { ai: { ready: true, settingsReady: true, manualGrading: false, activeProvider: "chatgpt_plan" }, codex: { ready: false } },
      // The sidecar sends `ask` while the panel is on: feedback's Ask docks beside feedback.
      config: { ask: { panelEnabled: true, helpStyle: "balanced" } },
      activeSession: { version: 1, sessionId: "s1", startedAt: "2026-11-08T17:30:00Z", endedAt: null, energy: null,
                       sleepQuality: null, availableMinutes: 25, notesMdPath: null, checkpoint: null },
      streak: { current: 4, activeToday: false, longest: 9 }
    })),
    getSourceLibrary: vi.fn(async () => ({ sources: [], pending: [] }))
  };
  const api = new Proxy(base, {
    get: (target, name: string) => {
      if (name in stubs.api) return stubs.api[name];
      return name in target ? target[name] : () => new Promise(() => undefined);
    }
  });
  return { api };
});

function stub(name: string) {
  return () => <div data-testid={name}>{name}</div>;
}

type AskTarget = { context: string; attemptId?: string };

vi.mock("../screens/today/TodayPlace", () => ({
  TodayPlace: (props: { onOpenPractice: (id: string) => void; onAsk: (target: AskTarget) => void }) => (
    <div data-testid="today-place">
      <button onClick={() => props.onOpenPractice("pi_1")}>open item</button>
      {/* Today's question line: "continue ▸" on a question first asked from an earlier feedback. */}
      <button onClick={() => props.onAsk({ context: "feedback", attemptId: "att_old" })}>continue question</button>
    </div>
  )
}));
vi.mock("../screens/PracticeScreen", () => ({
  PracticeScreen: (props: { onFeedback: (id: string) => void; practiceItemId: string }) => (
    <div data-testid={`practice-${props.practiceItemId}`}>
      <button onClick={() => props.onFeedback("att_1")}>submit</button>
    </div>
  )
}));
vi.mock("../screens/FeedbackScreen", () => ({
  FeedbackScreen: (props: { attemptId: string; onAsk: (target: AskTarget) => void; onNext: () => void; onBack: () => void; answerCovered?: boolean }) => (
    <div data-testid="feedback-stub" data-answer-covered={String(Boolean(props.answerCovered))}>
      <button onClick={() => props.onAsk({ context: "feedback", attemptId: props.attemptId })}>ask tutor</button>
      <button onClick={() => props.onNext()}>Next</button>
      <button onClick={() => props.onBack()}>Back</button>
    </div>
  )
}));
vi.mock("../screens/desks/DeskShell", async () => ({ DeskShell: (await import("../fixtures/deskShellStub")).DeskShellStub }));
vi.mock("../screens/LibraryPlace", () => ({ LibraryPlace: stub("library-stub") }));
vi.mock("../screens/StartScreen", () => ({ StartScreen: stub("start-stub") }));
vi.mock("../screens/TodayScreen", () => ({ TodayScreen: stub("today-stub") }));
vi.mock("../screens/GraphScreen", () => ({ GraphScreen: stub("graph-stub") }));
vi.mock("../screens/IngestScreen", () => ({ IngestScreen: stub("ingest-stub") }));
vi.mock("../screens/ProposalsScreen", () => ({ ProposalsScreen: stub("proposals-stub") }));
vi.mock("../screens/RegistryReviewScreen", () => ({ RegistryReviewScreen: stub("registry-stub") }));
vi.mock("../screens/MaintenanceScreen", () => ({ MaintenanceScreen: stub("maintain-stub") }));
vi.mock("../screens/ReviewScreen", () => ({ ReviewScreen: stub("review-stub") }));
vi.mock("../screens/SettingsScreen", () => ({ SettingsOverlay: stub("settings-stub") }));
vi.mock("../screens/reader/WrapUpOffer", () => ({ WrapUpOffer: () => null }));
vi.mock("../components/GoalWizard", () => ({
  GoalWizard: (props: { onClose: () => void }) => <div data-testid="goal-wizard"><button onClick={props.onClose}>close wizard</button></div>
}));

import { App } from "./App";

const PLAN = {
  version: 1, enabled: true, headlineEnabled: false, localDate: "2026-11-08",
  plan: {
    id: "plan_1", localDate: "2026-11-08", kind: "normal", status: "open", stopReason: null, parentPlanId: null,
    minutesBudget: 25, rememberedMinutes: 25, minutesSource: "carried", minuteChoices: [10, 15, 25], minutesLeft: 25,
    split: { rule: "split_v1", line: "", lanesAllowed: ["maintain"], requestedMinutes: 0, lanes: [] },
    admission: { admittedCount: 0, exemptRequests: 0, stoppedBy: null, floorApplied: false, reviewLoadPerDay: null, ceilingMinutes: null, override: null },
    blocks: [], currentBlockId: null, projected: [], blockCountEstimate: 0, firstBlock: null, nextStep: null,
    totals: { plannedMinutes: 0, plannedItems: 0, doneItems: 0, skippedItems: 0, displacedItems: 0, readingBlocks: 0, readingBlocksEnded: 0, estMinutesDone: 0, actualMinutes: 0 },
    reentry: null, source: null, chooser: null
  },
  streak: { current: 4, activeToday: false, longest: 9 }
};

let store: Map<string, string>;

function apis() {
  Object.assign(stubs.api, {
    getDailyPlan: vi.fn(async () => PLAN),
    goalsList: vi.fn(async () => ({ version: 1, goals: [] })),
    getTodayHeadline: vi.fn(async () => ({ version: 1, enabled: false })),
    listQuestionQueue: vi.fn(async () => ({ version: 1, questions: [], openCount: 0 })),
    workbenchOpenProblems: vi.fn(async () => ({ version: 1, problems: [] })),
    getReviewCounts: vi.fn(async () => ({ version: 1, pendingProposals: 0, openConflicts: 0 })),
    lessonSuggestion: vi.fn(async () => ({ version: 1, suggestion: null }))
  });
}

async function flush() {
  await act(async () => {
    for (let i = 0; i < 10; i += 1) await Promise.resolve();
  });
}

async function click(name: string) {
  const control = await screen.findByText(name);
  await act(async () => { fireEvent.click(control); });
  await flush();
}

/** The modal Ask (not the docked panel): its one-line box. */
function modalAsk() {
  return screen.queryByPlaceholderText(/ask a question/);
}

async function askFromFeedback() {
  render(<App />);
  await click("open item");
  await click("submit");
  await click("ask tutor");
  expect(screen.getByTestId("feedback-stub")).toBeTruthy();
  expect(screen.getByTestId("ask-panel-docked")).toBeTruthy();
  expect(modalAsk()).toBeNull();
}

beforeEach(() => {
  stubs.api = {};
  store = new Map<string, string>();
  vi.stubGlobal("localStorage", {
    getItem: (key: string) => store.get(key) ?? null,
    setItem: (key: string, value: string) => { store.set(key, value); },
    removeItem: (key: string) => { store.delete(key); },
    clear: () => store.clear()
  });
  Element.prototype.scrollIntoView = () => undefined;
  vi.stubGlobal("ResizeObserver", class { observe() {} unobserve() {} disconnect() {} });
  vi.stubGlobal("IntersectionObserver", class { observe() {} unobserve() {} disconnect() {} takeRecords() { return []; } });
  apis();
});
afterEach(() => {
  cleanup();
  clear();
  vi.unstubAllGlobals();
});

it("feedback's Ask docks beside feedback; leaving feedback by Next closes it and opens no modal on Today", async () => {
  await askFromFeedback();
  await click("Next");
  expect(screen.getByTestId("today-place")).toBeTruthy();
  expect(screen.queryByTestId("ask-panel-docked")).toBeNull();
  expect(modalAsk()).toBeNull();
});

it("leaving feedback by Back closes its dock too", async () => {
  await askFromFeedback();
  await click("Back");
  expect(screen.queryByTestId("feedback-stub")).toBeNull();
  expect(screen.queryByTestId("ask-panel-docked")).toBeNull();
  expect(modalAsk()).toBeNull();
});

it("closing the dock keeps the feedback screen", async () => {
  await askFromFeedback();
  await act(async () => { fireEvent.click(screen.getByLabelText("close ask")); });
  await flush();
  expect(screen.getByTestId("feedback-stub")).toBeTruthy();
  expect(screen.queryByTestId("ask-panel-docked")).toBeNull();
  expect(modalAsk()).toBeNull();
});

it("a feedback question continued from Today's question line still opens the Ask there", async () => {
  await askFromFeedback();
  await click("Next");
  await click("continue question");
  expect(modalAsk()).toBeTruthy();
});

// The palette's "Set a goal" covers feedback like the other overlays: the full answer is hidden while it is open, and
// its return afterwards is a new exposure.
it("the goal wizard opened from the palette over feedback covers its answer", async () => {
  render(<App />);
  await click("open item");
  await click("submit");
  expect(screen.getByTestId("feedback-stub").getAttribute("data-answer-covered")).toBe("false");
  await act(async () => {
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "k", ctrlKey: true, bubbles: true, cancelable: true }));
  });
  fireEvent.change(screen.getByRole("textbox"), { target: { value: "set a goal" } });
  await act(async () => { fireEvent.keyDown(screen.getByRole("textbox"), { key: "Enter" }); });
  await flush();
  expect(screen.getByTestId("goal-wizard")).toBeTruthy();
  expect(screen.getByTestId("feedback-stub").getAttribute("data-answer-covered")).toBe("true");
  await click("close wizard");
  expect(screen.getByTestId("feedback-stub").getAttribute("data-answer-covered")).toBe("false");
});
