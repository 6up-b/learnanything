// Lessons LS3, the second review's fix round (blocker 2): a lesson open over the app when another vault is opened goes
// with the vault being left, through the App's real transition (the menu's "Open another library"): its overlay is
// unmounted, so nothing of it (its view, its fields, its question ids) can be sent into the new vault, which may be a
// copy holding the same lesson ids. The lesson screen is a stand-in that records which vault it was mounted in.
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { clear } from "../api/queryCache";

const stubs = vi.hoisted(() => ({
  config: {} as Record<string, unknown>,
  api: {} as Record<string, (...args: unknown[]) => unknown>,
  lessons: [] as Array<Record<string, unknown>>,
  root: "/vault",
  dialogPath: null as string | null,
}));

vi.mock("@tauri-apps/api/event", () => ({ listen: vi.fn(async () => () => undefined) }));
vi.mock("@tauri-apps/plugin-dialog", () => ({ open: vi.fn(async () => stubs.dialogPath) }));
vi.mock("../components/useSourceFileDrop", () => ({ useSourceFileDrop: () => false, pickSourceFiles: async () => [] }));
vi.mock("../components/InboxStrip", () => ({ InboxStrip: () => null }));

vi.mock("../api/client", () => {
  const base: Record<string, unknown> = {
    // No inline check is open on the desks (the app reads it before showing any place).
    checkOpenInline: vi.fn(async () => ({ administration: null })),
    loadVault: vi.fn(async () => ({
      vault: { root: stubs.root, subjects: [], subjectTitles: [], counts: { learningObjects: 4, practiceItems: 6 }, algorithmVersion: "mvp-0.43" },
      health: { ai: { ready: true, settingsReady: true, manualGrading: false, activeProvider: "chatgpt_plan" }, codex: { ready: false } },
      config: stubs.config,
      activeSession: null,
      streak: { current: 4, activeToday: false, longest: 9 }
    })),
    getSourceLibrary: vi.fn(async () => ({ sources: [{ sourceId: "src_prob", title: "Probability" }], pending: [] }))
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

vi.mock("../screens/LessonScreen", async () => {
  const { lessonRecovery } = await import("../screens/lessonRecovery");
  return {
    LessonScreen: (props: { entry: Record<string, unknown> }) => {
      stubs.lessons.push({ ...props.entry, vault: lessonRecovery.vault() });
      return <div data-testid="lesson-stub" data-vault={lessonRecovery.vault()}>lesson</div>;
    }
  };
});
vi.mock("../screens/desks/DeskShell", async () => ({ DeskShell: (await import("../fixtures/deskShellStub")).DeskShellStub }));
vi.mock("../screens/LibraryPlace", () => ({ LibraryPlace: stub("library-stub") }));
vi.mock("../screens/StartScreen", () => ({ StartScreen: stub("start-stub") }));
vi.mock("../screens/TodayScreen", () => ({ TodayScreen: stub("today-stub") }));
vi.mock("../screens/PracticeScreen", () => ({ PracticeScreen: stub("practice-stub") }));
vi.mock("../screens/GraphScreen", () => ({ GraphScreen: stub("graph-stub") }));
vi.mock("../screens/IngestScreen", () => ({ IngestScreen: stub("ingest-stub") }));
vi.mock("../screens/ProposalsScreen", () => ({ ProposalsScreen: stub("proposals-stub") }));
vi.mock("../screens/RegistryReviewScreen", () => ({ RegistryReviewScreen: stub("registry-stub") }));
vi.mock("../screens/MaintenanceScreen", () => ({ MaintenanceScreen: stub("maintain-stub") }));
vi.mock("../screens/ReviewScreen", () => ({ ReviewScreen: stub("review-stub") }));
vi.mock("../screens/SettingsScreen", () => ({ SettingsOverlay: stub("settings-stub") }));
vi.mock("../screens/reader/WrapUpOffer", () => ({ WrapUpOffer: () => null }));

import { App } from "./App";

const PLAN = {
  version: 1, enabled: true, headlineEnabled: false, localDate: "2026-11-02",
  plan: {
    id: "plan_1", localDate: "2026-11-02", kind: "normal", status: "open", stopReason: null, parentPlanId: null,
    minutesBudget: 25, rememberedMinutes: 25, minutesSource: "carried", minuteChoices: [10, 15, 25], minutesLeft: 25,
    split: { rule: "split_v1", line: "", lanesAllowed: ["maintain"], requestedMinutes: 0, lanes: [] },
    admission: { admittedCount: 0, exemptRequests: 0, stoppedBy: null, floorApplied: false, reviewLoadPerDay: null, ceilingMinutes: null, override: null },
    blocks: [], currentBlockId: null, projected: [], blockCountEstimate: 0, firstBlock: null, nextStep: null,
    totals: { plannedMinutes: 0, plannedItems: 0, doneItems: 0, skippedItems: 0, displacedItems: 0, readingBlocks: 0, readingBlocksEnded: 0, estMinutesDone: 0, actualMinutes: 0 },
    reentry: null, source: null, chooser: null
  },
  streak: { current: 4, activeToday: false, longest: 9 }
};

const ENTRY = (ref: string, title: string, lo: string) => ({
  ref, title, learningObjectIds: [lo], reason: "new_goal", why: "It's on your goal and you haven't started it yet."
});

const CARD = {
  decisionId: "rd_1", day: "2026-11-02", minutes: 15, whyLabel: "Suggested by LearnLoop's planner",
  suggestion: ENTRY("lesson:lo_svd", "The SVD", "lo_svd"),
  alternatives: [ENTRY("lesson:lo_eigen", "Eigenvalues", "lo_eigen")],
  pendingLesson: null
};

function apis(card: Record<string, unknown> | null = CARD) {
  const lessonSuggestion = vi.fn(async () => ({ version: 1, suggestion: card }));
  const lessonSuggestionRespond = vi.fn(async (input: { decisionId: string; response: string; candidateRef?: string }) => ({
    version: 1, decisionId: input.decisionId, response: input.response,
    candidateRef: input.candidateRef ?? "lesson:lo_svd",
    lesson: input.response === "declined" ? null
      : input.response === "chose_alternative"
        ? { lessonId: "les_alt", decisionId: input.decisionId, learningObjectIds: ["lo_eigen"], title: "Eigenvalues" }
        : { lessonId: "les_new", decisionId: input.decisionId, learningObjectIds: ["lo_svd"], title: "The SVD" }
  }));
  Object.assign(stubs.api, {
    getDailyPlan: vi.fn(async () => PLAN),
    goalsList: vi.fn(async () => ({ version: 1, goals: [] })),
    getTodayHeadline: vi.fn(async () => ({ version: 1, enabled: false })),
    listQuestionQueue: vi.fn(async () => ({ version: 1, questions: [], openCount: 0 })),
    workbenchOpenProblems: vi.fn(async () => ({ version: 1, problems: [] })),
    getReviewCounts: vi.fn(async () => ({ version: 1, pendingProposals: 0, openConflicts: 0 })),
    lessonSuggestion,
    lessonSuggestionRespond
  });
  return { lessonSuggestion, lessonSuggestionRespond };
}

async function flush() {
  await act(async () => {
    for (let i = 0; i < 10; i += 1) await Promise.resolve();
  });
}

let store: Map<string, string>;

beforeEach(() => {
  stubs.config = { teacher: { lessons: true, suggestions: true } };
  stubs.api = {};
  stubs.lessons = [];
  stubs.root = "/vault";
  stubs.dialogPath = null;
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
});
afterEach(() => {
  cleanup();
  clear();
  vi.unstubAllGlobals();
});

describe("a lesson open over the app when another vault is opened", () => {
  it("goes with the vault being left: the overlay is unmounted and nothing of it shows in the new vault", async () => {
    apis();
    stubs.api.selectVault = vi.fn(async () => ({ version: 1 }));
    render(<App />);
    const card = await screen.findByTestId("lesson-suggestion-card");
    await act(async () => { fireEvent.click(within(card).getByText("Start")); });
    await flush();
    const lesson = await screen.findByTestId("lesson-stub");
    expect(lesson.dataset.vault).toBe("/vault");
    // The menu's "Open another library": a copy of the vault, holding the same lesson ids.
    stubs.dialogPath = "/vault-copy";
    stubs.root = "/vault-copy";
    fireEvent.click(screen.getByRole("button", { name: "⋯" }));
    fireEvent.click(within(screen.getByRole("menu")).getByRole("menuitem", { name: /^Open another library/ }));
    await flush();
    expect(stubs.api.selectVault).toHaveBeenCalledWith("/vault-copy");
    await flush();
    expect(screen.queryByTestId("lesson-stub")).toBeNull();
    // Never mounted again in the new vault.
    expect(stubs.lessons.filter((entry) => entry.vault === "/vault-copy")).toEqual([]);
  });
});
