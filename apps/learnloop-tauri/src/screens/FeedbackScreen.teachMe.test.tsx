// "Teach me this ▸" on feedback: beside the one step after a miss, never in its place; absent on a right answer, an
// answer held for review, while a check is open and where lessons can't open. Through the real client and query cache
// (only the Tauri transport is faked), with server-shaped replies.
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import type { FeedbackBundle } from "../api/dto";
import { clear } from "../api/queryCache";
import { findJargon } from "../copy/denyList";

const { invoke } = vi.hoisted(() => ({ invoke: vi.fn() }));
vi.mock("@tauri-apps/api/core", () => ({ invoke }));
vi.mock("../render/MarkdownMath", () => ({ MarkdownMath: () => null }));
vi.mock("../components/ClaimSurface", () => ({ ClaimSurface: () => null, mintVisitId: () => "visit" }));
vi.mock("../components/KnowledgeModel", () => ({ AttemptTraceView: () => null, UnresolvedCauseCard: () => null }));
vi.mock("../components/CardControls", () => ({ CardControls: () => null, ProbeRemintAction: () => null }));
vi.mock("../components/RepairTrace", () => ({ RepairTraceBlocks: () => null }));
vi.mock("../components/RepairAffordances", () => ({ CommonRepairCard: () => null, GuidedRedoAffordance: () => null }));

import { FeedbackScreen } from "./FeedbackScreen";

const FEEDBACK = {
  version: 1, attemptId: "att_1", practiceItemId: "pi_1", learningObjectId: "lo_eigen", learningObjectTitle: "Eigenvalues",
  rubricScore: 1, maxPoints: 4, correctness: 0.25, graderConfidence: 0.9, gradingSource: "manual", fallbackReason: null,
  manualReviewReason: null, fsrsRating: "again", nextDueAt: "2026-12-07T00:00:00Z", criterionEvidence: [], fatalErrors: [],
  errorAttributions: [],
  surprise: {
    predictiveSurprise: null, bayesianSurprise: null, surpriseDirection: null, fsrsIntervalFactor: null,
    followupThresholdNats: null, triggeredActions: [], suppressedActions: [], gateDiagnostics: null
  },
  masteryBefore: null, masteryAfter: null, masteryStep: null, feedbackMd: null, repairSuggestions: [],
  guidedRedoAvailable: false, interventionNeed: null, primed: false, sourceRefs: [], followupQueued: false
} as unknown as FeedbackBundle;

let bundle: FeedbackBundle;
beforeEach(() => {
  bundle = FEEDBACK;
  invoke.mockImplementation(async (command: string) => {
    switch (command) {
      case "get_feedback":
        return bundle;
      case "get_practice_item":
        return new Promise(() => undefined);
      default:
        throw new Error(`${command} not faked`);
    }
  });
});
afterEach(() => { cleanup(); clear(); vi.clearAllMocks(); });

function show(extra: Record<string, unknown> = {}) {
  const callbacks = { onStartLesson: vi.fn(), onError: vi.fn() };
  render(
    <FeedbackScreen attemptId="att_1" sessionId="s1" onStartLesson={callbacks.onStartLesson} onNext={vi.fn()}
                    onBack={vi.fn()} onOpenNotes={vi.fn()} onPrimedRetry={vi.fn()} onInspect={vi.fn()} onAsk={vi.fn()}
                    onError={callbacks.onError} {...extra} />
  );
  return callbacks;
}

it("after a miss, sits beside the one step and opens a lesson on this question's topic as the learner's own start", async () => {
  const { onStartLesson } = show();
  const teach = await screen.findByTestId("feedback-teach-me");
  expect(teach.textContent).toBe("Teach me this ▸");
  expect(findJargon(teach.textContent ?? "")).toEqual([]);
  // The one step is still there: Teach me this never replaces it.
  expect(screen.getByRole("button", { name: "Try a similar one (t)" })).toBeTruthy();
  expect(onStartLesson).not.toHaveBeenCalled();
  await act(async () => { fireEvent.click(teach); });
  expect(onStartLesson).toHaveBeenCalledTimes(1);
  expect(onStartLesson).toHaveBeenCalledWith({ kind: "open", entry: "learning_object", learningObjectIds: ["lo_eigen"],
                                               title: "Eigenvalues" });
  // Opened directly, plan or no plan: nothing is asked of or written for the router.
  const asked = invoke.mock.calls.map(([command]) => String(command));
  expect(asked.filter((command) => command.startsWith("plan_something_else"))).toEqual([]);
});

it("shows on a partly right answer too", async () => {
  bundle = { ...FEEDBACK, rubricScore: 3, correctness: 0.75 } as FeedbackBundle;
  show();
  expect(await screen.findByTestId("feedback-teach-me")).toBeTruthy();
});

it.each([
  ["a right answer", { rubricScore: 4, correctness: 1 }, {}],
  ["an answer held for review", { heldForReview: true }, {}],
  ["while a check is open", {}, { lessonsRefused: true }],
  ["where lessons can't open (lessons switched off)", {}, { onStartLesson: undefined }],
  ["an exam answer held until its release", { assessmentHold: { kind: "exam" } }, {}],
])("is not offered on %s", async (_name, over, props) => {
  bundle = { ...FEEDBACK, ...over } as FeedbackBundle;
  show(props);
  await screen.findByRole("button", { name: /Next/ });
  await act(async () => undefined);
  expect(screen.queryByTestId("feedback-teach-me")).toBeNull();
});


it("is offered on a lesson's later check once it is answered: its hold ends with the answer, as all help comes back", async () => {
  bundle = { ...FEEDBACK, assessmentHold: null,
             coldCheckResult: { passed: false, outcome: "cold_failure", claim: "unmeasured", claimDowngradedReason: null,
                                caseKind: null, caseRef: null } } as unknown as FeedbackBundle;
  show();
  expect(await screen.findByTestId("feedback-teach-me")).toBeTruthy();
});
