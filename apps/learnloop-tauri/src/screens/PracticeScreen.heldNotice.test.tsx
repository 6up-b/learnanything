// An item an assessment holds (a later check from Today, served on this screen) offers no help: no Hint, no Ask, no
// book page and no help ladder, and the shared HeldNotice says why and when help comes back, in place of the Check
// once banner. An ordinary Check once keeps its banner and its help (PracticeScreen.intentCheck pins that).
import type { ComponentProps } from "react";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { setAlgoConfig } from "../app/algoConfig";
import { HELD_GRADING_UNAVAILABLE, HELD_NOTICE } from "../copy/heldNotice";
import { PracticeScreen } from "./PracticeScreen";

const { api } = vi.hoisted(() => ({ api: {
  getPracticeItem: vi.fn(), getProbeContract: vi.fn(), recoverPracticeSubmission: vi.fn(),
  acknowledgePracticeSubmission: vi.fn(), savePracticeDraft: vi.fn(), submitAttempt: vi.fn(),
  getNextProbeItem: vi.fn(), skipPracticeItem: vi.fn(), stopProbeDiagnosing: vi.fn(),
  recordSelfGradeDisclosure: vi.fn(), recordHintReveal: vi.fn(),
  requestHint: vi.fn(), hintJob: vi.fn(), cancelHint: vi.fn(), answerDiscriminating: vi.fn(), setHelpStyle: vi.fn()
} }));
vi.mock("../api/client", () => ({ api }));
vi.mock("@tauri-apps/api/window", () => ({ getCurrentWindow: () => ({ onCloseRequested: async () => vi.fn(), destroy: vi.fn() }) }));
vi.mock("../render/MathLiveEditor", () => ({
  MathLiveEditor: (props: { value: string; onChange: (value: string) => void; disabled: boolean; placeholder?: string }) => (
    <textarea aria-label="answer" placeholder={props.placeholder} value={props.value} disabled={props.disabled}
      onChange={(event) => props.onChange(event.target.value)} />
  )
}));
vi.mock("../render/MarkdownMath", () => ({ MarkdownMath: ({ value }: { value: string }) => <span>{value}</span> }));
vi.mock("../components/CardControls", () => ({ CardControls: () => <span>card controls</span> }));

const ITEM_ID = "pi_gen_check";
const BANNER = "A check on your own. Help is still here — using it makes this practice with help.";

function item(overrides: Record<string, unknown> = {}) {
  return {
    id: ITEM_ID, learningObjectId: "lo_eigen", learningObjectTitle: "Eigenvalues", subject: "linear-algebra",
    subjects: ["linear-algebra"], practiceMode: "short_answer", attemptTypesAllowed: ["independent_attempt"],
    presentation: { practiceItemId: ITEM_ID, blocks: [{ kind: "prompt", markdown: "Which vector does it stretch?", label: null }] },
    prompt: "Which vector does it stretch?", expectedAnswer: null, hints: [],
    hintPolicy: { maxUsefulHints: 0 }, candidateErrorTypes: [], tags: [], sourceRefs: [],
    attempts: [], evidenceFacets: [], evidenceWeights: {}, rubric: null, mastery: null, elicitation: null,
    assessmentHold: { kind: "check" },
    intentCheck: { kind: "check_once", commitmentId: "c_1", dueSince: "2026-11-09T09:00:00Z",
                   dateSource: "test_me_later_days", banner: BANNER, helpHeader: "Taking any help makes this practice.",
                   locatorsHidden: true, restoration: null },
    ...overrides
  };
}

function props(): ComponentProps<typeof PracticeScreen> {
  return {
    session: { sessionId: "s1" } as ComponentProps<typeof PracticeScreen>["session"],
    practiceItemId: ITEM_ID, gradingReady: true, gradingProvider: "codex",
    onFeedback: vi.fn(), onBlockEnd: vi.fn(), onContinueDiagnostic: vi.fn(), onBack: vi.fn(),
    onCheckpointCleared: vi.fn(), onDraftSaved: vi.fn(), onTeachBackActive: vi.fn(),
    onAskAvailabilityChange: vi.fn(), onInspect: vi.fn(), onAsk: vi.fn(), onError: vi.fn()
  };
}

beforeEach(() => {
  for (const mock of Object.values(api)) mock.mockReset();
  api.getProbeContract.mockResolvedValue({ version: 1, active: false });
  api.savePracticeDraft.mockResolvedValue({});
  vi.stubGlobal("ResizeObserver", class { observe() {} disconnect() {} });
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  setAlgoConfig(undefined);
});

it.each(["simple", "classic"] as const)("a held check offers no help and says why (%s)", async (mode) => {
  setAlgoConfig({ ui: { practiceFeedback: mode } });
  api.getPracticeItem.mockResolvedValue(item());
  const onAsk = props().onAsk;
  render(<PracticeScreen {...props()} onAsk={onAsk} />);
  await screen.findByRole("textbox", { name: "answer" });
  await waitFor(() => expect(api.getProbeContract).toHaveBeenCalled());
  expect(screen.getByTestId("held-notice").textContent).toBe(HELD_NOTICE.check);
  expect(screen.queryByText(BANNER)).toBeNull();
  for (const label of ["Hint", "Hint again", "Ask"]) expect(screen.queryByRole("button", { name: label })).toBeNull();
  expect(screen.queryByText(/On your own · no hints on this one/)).toBeNull();
  // The hint key opens nothing either: no ladder, no request.
  fireEvent.keyDown(window, { key: "h" });
  expect(api.requestHint).not.toHaveBeenCalled();
  expect(onAsk).not.toHaveBeenCalled();
  // Answering stays.
  expect(screen.getByRole("button", { name: /Submit/ })).toBeTruthy();
});

it("an ordinary Check once keeps its banner and its help", async () => {
  setAlgoConfig({ ui: { practiceFeedback: "simple" } });
  api.getPracticeItem.mockResolvedValue(item({ assessmentHold: null, expectedAnswer: "(1, 0)", hints: ["Look at it."],
                                               rubric: { maxPoints: 4, criteria: [], fatalErrors: [] } }));
  render(<PracticeScreen {...props()} />);
  await screen.findByRole("textbox", { name: "answer" });
  expect(screen.queryByTestId("held-notice")).toBeNull();
  expect(screen.getByText(BANNER)).toBeTruthy();
  expect(screen.getByRole("button", { name: "Hint" })).toBeTruthy();
});

it.each([false, true])("a held answer retries automatically when gradingReady=%s", async (gradingReady) => {
  setAlgoConfig({ ui: { practiceFeedback: "simple" } });
  api.getPracticeItem.mockResolvedValue(item());
  api.submitAttempt.mockRejectedValueOnce({ code: "grading_unavailable_held", retryable: true,
    message: "Grading isn't available right now." }).mockResolvedValueOnce({ attemptId: "att-held" });
  api.acknowledgePracticeSubmission.mockResolvedValue({ acknowledged: true });
  const callbacks = props();
  const view = render(<PracticeScreen {...callbacks} gradingReady={gradingReady} />);
  const answer = await screen.findByRole("textbox", { name: "answer" });
  fireEvent.change(answer, { target: { value: "My kept answer" } });
  fireEvent.click(screen.getByRole("button", { name: /Submit/ }));
  await waitFor(() => expect(api.submitAttempt).toHaveBeenCalledTimes(1));
  expect(api.recordSelfGradeDisclosure).not.toHaveBeenCalled();
  expect(callbacks.onFeedback).not.toHaveBeenCalled();
  expect((answer as HTMLTextAreaElement).value).toBe("My kept answer");
  expect(screen.getByText(HELD_GRADING_UNAVAILABLE)).toBeTruthy();
  view.rerender(<PracticeScreen {...callbacks} gradingReady />);
  expect((answer as HTMLTextAreaElement).value).toBe("My kept answer");
  fireEvent.click(screen.getByRole("button", { name: /Try again/i }));
  await waitFor(() => expect(callbacks.onFeedback).toHaveBeenCalledWith("att-held"));
  const [first, second] = api.submitAttempt.mock.calls.map(([input]) => input);
  expect(first.selfGrade).toBeNull();
  expect(second.selfGrade).toBeNull();
  expect(second.submissionId).toBe(first.submissionId);
  expect(second.answerMd).toBe("My kept answer");
  expect(api.recordSelfGradeDisclosure).not.toHaveBeenCalled();
});
