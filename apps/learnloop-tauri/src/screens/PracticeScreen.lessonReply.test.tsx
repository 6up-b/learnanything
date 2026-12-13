// The practice screen's "a new lesson reply covers this" line: a lesson answered after the learner last had it on
// screen, and that reply alone makes this answer count as practice. One quiet line, naming no lesson, with no button
// (the way to the lesson is Today's row). Read again, serving nothing, when a lesson over the screen closes and when
// the window comes back. Never in an exam or a later check, a short check, or a check on your own; not said twice
// where the server's banner already names the reply.
import type { ComponentProps } from "react";
import { act, cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { setAlgoConfig } from "../app/algoConfig";
import { findJargon } from "../copy/denyList";
import { LESSON_REPLY_PRACTICE_LINE, PRACTICE_CONSEQUENCE_ONLY } from "../copy/lessonReplies";
import { PracticeScreen } from "./PracticeScreen";

const { api } = vi.hoisted(() => ({ api: {
  getPracticeItem: vi.fn(), getProbeContract: vi.fn(), recoverPracticeSubmission: vi.fn(),
  acknowledgePracticeSubmission: vi.fn(), savePracticeDraft: vi.fn(), submitAttempt: vi.fn(),
  getNextProbeItem: vi.fn(), skipPracticeItem: vi.fn(), stopProbeDiagnosing: vi.fn(),
  recordSelfGradeDisclosure: vi.fn(), recordHintReveal: vi.fn(), practiceLessonReplyLine: vi.fn(),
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
vi.mock("../components/CardControls", () => ({
  CardControls: (props: { onChanged?: () => void }) => <button type="button" onClick={() => props.onChanged?.()}>card changed</button>
}));

const ITEM_ID = "pi_eigen";
const REWORDED_BANNER = "Practice: a new lesson reply covers this, so this one is practice, not your check on your own. "
  + "Your check comes back later.";
const TODAYS_BANNER = "Practice: you've seen this answer, so this one is practice, not your check on your own. "
  + "Your check comes back later.";

function checkOnce(banner: string) {
  return { kind: "check_once", commitmentId: "c_1", dueSince: "2026-12-01T09:00:00Z", dateSource: "default", cold: false,
           banner, locatorsHidden: false, restoration: null };
}

function reading(line: boolean, practiceBanner: string | null = null, extra: Record<string, unknown> = {}) {
  return { version: 1, lessonReplyLine: line, practiceBanner, withdrawnMessage: null, readFailed: false, ...extra };
}

function item(overrides: Record<string, unknown> = {}) {
  return {
    id: ITEM_ID, learningObjectId: "lo_eigen", learningObjectTitle: "Eigenvalues", subject: "linear-algebra",
    subjects: ["linear-algebra"], practiceMode: "short_answer", attemptTypesAllowed: ["independent_attempt"],
    presentation: { practiceItemId: ITEM_ID, blocks: [{ kind: "prompt", markdown: "Which vector does it stretch?", label: null }] },
    prompt: "Which vector does it stretch?", expectedAnswer: "(1, 0)", hints: ["Look at it."],
    hintPolicy: { maxUsefulHints: 1 }, candidateErrorTypes: [], tags: [], sourceRefs: [],
    attempts: [], evidenceFacets: [], evidenceWeights: {}, rubric: { maxPoints: 4, criteria: [], fatalErrors: [] },
    mastery: null, elicitation: null, lessonReplyLine: true,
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

async function shown() {
  await screen.findByRole("textbox", { name: "answer" });
  await waitFor(() => expect(api.getProbeContract).toHaveBeenCalled());
  // The probe contract's answer lands after the item: let it settle before reading the screen.
  await act(async () => { await Promise.resolve(); });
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

it.each(["simple", "classic"] as const)("the line shows without any button when the serve says so (%s)", async (mode) => {
  setAlgoConfig({ ui: { practiceFeedback: mode } });
  api.getPracticeItem.mockResolvedValue(item());
  render(<PracticeScreen {...props()} />);
  await shown();
  const line = await screen.findByTestId("lesson-reply-line");
  expect(line.textContent).toBe(LESSON_REPLY_PRACTICE_LINE);
  // No way to the lesson from here: no button, no link, and it names no lesson.
  expect(within(line).queryAllByRole("button")).toHaveLength(0);
  expect(within(line).queryAllByRole("link")).toHaveLength(0);
  expect(line.textContent).not.toContain("Eigenvalues");
  expect(screen.queryByRole("button", { name: /read it/i })).toBeNull();
  // Nothing was read again on the way in: the serve's answer is the first one.
  expect(api.practiceLessonReplyLine).not.toHaveBeenCalled();
  expect(findJargon(line.textContent ?? "")).toEqual([]);
});

it("no line when the serve says no", async () => {
  setAlgoConfig({ ui: { practiceFeedback: "simple" } });
  api.getPracticeItem.mockResolvedValue(item({ lessonReplyLine: false }));
  render(<PracticeScreen {...props()} />);
  await shown();
  expect(screen.queryByTestId("lesson-reply-line")).toBeNull();
  expect(screen.queryByText(LESSON_REPLY_PRACTICE_LINE)).toBeNull();
});

it("it is read again on returning from the lesson and goes", async () => {
  setAlgoConfig({ ui: { practiceFeedback: "simple" } });
  api.getPracticeItem.mockResolvedValue(item());
  const callbacks = props();
  const view = render(<PracticeScreen {...callbacks} />);
  await shown();
  await screen.findByTestId("lesson-reply-line");
  // A lesson opens over the question: nothing is read meanwhile, not even when the window comes back.
  view.rerender(<PracticeScreen {...callbacks} lessonOpen />);
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  expect(api.practiceLessonReplyLine).not.toHaveBeenCalled();
  // It closes: the line is read again through the read-only call, never by serving the question again.
  api.practiceLessonReplyLine.mockResolvedValueOnce({ lessonReplyLine: false });
  view.rerender(<PracticeScreen {...callbacks} lessonOpen={false} />);
  await waitFor(() => expect(screen.queryByTestId("lesson-reply-line")).toBeNull());
  expect(api.practiceLessonReplyLine).toHaveBeenCalledTimes(1);
  expect(api.practiceLessonReplyLine).toHaveBeenCalledWith({ practiceItemId: ITEM_ID, sessionId: "s1" });
  expect(api.getPracticeItem).toHaveBeenCalledTimes(1);
});

it("returning to the window reads it again", async () => {
  setAlgoConfig({ ui: { practiceFeedback: "simple" } });
  api.getPracticeItem.mockResolvedValue(item({ lessonReplyLine: false }));
  render(<PracticeScreen {...props()} />);
  await shown();
  expect(screen.queryByTestId("lesson-reply-line")).toBeNull();
  // A lesson answered on this topic while the window was away.
  api.practiceLessonReplyLine.mockResolvedValueOnce({ lessonReplyLine: true });
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  expect((await screen.findByTestId("lesson-reply-line")).textContent).toBe(LESSON_REPLY_PRACTICE_LINE);
  expect(api.getPracticeItem).toHaveBeenCalledTimes(1);
});

it("no line in an exam sitting or a short check", async () => {
  setAlgoConfig({ ui: { practiceFeedback: "simple" } });
  // An exam's item (held by its sitting): the server says no; the screen never shows it there either.
  api.getPracticeItem.mockResolvedValue(item({ assessmentHold: { kind: "exam" } }));
  const first = render(<PracticeScreen {...props()} />);
  await shown();
  expect(screen.getByTestId("held-notice")).toBeTruthy();
  expect(screen.queryByTestId("lesson-reply-line")).toBeNull();
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  expect(api.practiceLessonReplyLine).not.toHaveBeenCalled();
  first.unmount();

  // A short check (the item served as a diagnostic question).
  api.getPracticeItem.mockResolvedValue(item());
  api.getProbeContract.mockResolvedValue({
    version: 1, active: true, presentationId: "pres-1", forcedAttemptType: "diagnostic_probe",
    observationNumber: 1, maximumObservations: 3,
    restrictions: { hintsDisabled: true, askTutorDisabled: true, workedExampleDisabled: true, answerRevealDisabled: true, feedbackDeferred: true }
  });
  render(<PracticeScreen {...props()} />);
  await screen.findByText(/this short check ends/);
  await act(async () => { await Promise.resolve(); });
  expect(screen.queryByTestId("lesson-reply-line")).toBeNull();
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  expect(api.practiceLessonReplyLine).not.toHaveBeenCalled();
});

it("no line on a check on your own or an answer already taken with help", async () => {
  setAlgoConfig({ ui: { practiceFeedback: "simple" } });
  api.getPracticeItem.mockResolvedValue(item({ activeFollowupKind: "cold_retry" }));
  const first = render(<PracticeScreen {...props()} />);
  await shown();
  expect(screen.queryByTestId("lesson-reply-line")).toBeNull();
  first.unmount();
  api.getPracticeItem.mockResolvedValue(item());
  render(<PracticeScreen {...props()} primed />);
  await shown();
  expect(screen.queryByTestId("lesson-reply-line")).toBeNull();
});

it("where the server's banner already names the reply, the line is not said twice", async () => {
  setAlgoConfig({ ui: { practiceFeedback: "simple" } });
  api.getPracticeItem.mockResolvedValue(item({
    intentCheck: { kind: "check_once", commitmentId: "c_1", dueSince: "2026-12-01T09:00:00Z", dateSource: "default",
                   cold: false, banner: REWORDED_BANNER, locatorsHidden: false, restoration: null } }));
  render(<PracticeScreen {...props()} />);
  await shown();
  expect(screen.getByTestId("intent-check-banner").textContent).toBe(REWORDED_BANNER);
  expect(screen.queryByTestId("lesson-reply-line")).toBeNull();
});

it("the banner is read again with the answer: a reply no longer new takes back its cause, and back again", async () => {
  setAlgoConfig({ ui: { practiceFeedback: "simple" } });
  api.getPracticeItem.mockResolvedValue(item({ intentCheck: checkOnce(REWORDED_BANNER) }));
  const callbacks = props();
  const view = render(<PracticeScreen {...callbacks} />);
  await shown();
  expect(screen.getByTestId("intent-check-banner").textContent).toBe(REWORDED_BANNER);
  // The learner reads the lesson and closes it: the answer and the banner change together.
  view.rerender(<PracticeScreen {...callbacks} lessonOpen />);
  api.practiceLessonReplyLine.mockResolvedValueOnce(reading(false, TODAYS_BANNER));
  view.rerender(<PracticeScreen {...callbacks} lessonOpen={false} />);
  await waitFor(() => expect(screen.getByTestId("intent-check-banner").textContent).toBe(TODAYS_BANNER));
  expect(screen.queryByTestId("lesson-reply-line")).toBeNull();
  // Another reply lands while the window is away: reworded again on the return, still one sentence, no quiet line.
  api.practiceLessonReplyLine.mockResolvedValueOnce(reading(true, REWORDED_BANNER));
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  await waitFor(() => expect(screen.getByTestId("intent-check-banner").textContent).toBe(REWORDED_BANNER));
  expect(screen.queryByTestId("lesson-reply-line")).toBeNull();
  expect(api.getPracticeItem).toHaveBeenCalledTimes(1);
});

it("a banner that was reworded and is no longer a Check once loses its cause when the reply is no longer new", async () => {
  setAlgoConfig({ ui: { practiceFeedback: "simple" } });
  api.getPracticeItem.mockResolvedValue(item({ intentCheck: checkOnce(REWORDED_BANNER) }));
  render(<PracticeScreen {...props()} />);
  await shown();
  api.practiceLessonReplyLine.mockResolvedValueOnce(reading(false, null));
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  await waitFor(() => expect(screen.getByTestId("intent-check-banner").textContent).toBe(PRACTICE_CONSEQUENCE_ONLY));
});

it("a Check once answered or ended elsewhere keeps only that this one is practice, promising no later check", async () => {
  setAlgoConfig({ ui: { practiceFeedback: "simple" } });
  api.getPracticeItem.mockResolvedValue(item({ lessonReplyLine: false, intentCheck: checkOnce(TODAYS_BANNER) }));
  render(<PracticeScreen {...props()} />);
  await shown();
  expect(screen.getByTestId("intent-check-banner").textContent).toBe(TODAYS_BANNER);
  api.practiceLessonReplyLine.mockResolvedValueOnce(reading(false, null));
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  await waitFor(() => expect(screen.getByTestId("intent-check-banner").textContent).toBe(PRACTICE_CONSEQUENCE_ONLY));
  expect(PRACTICE_CONSEQUENCE_ONLY).not.toMatch(/later/);
});

it("until a read succeeds nothing affirmative is said: no line, and the banner keeps only its consequence", async () => {
  setAlgoConfig({ ui: { practiceFeedback: "simple" } });
  api.getPracticeItem.mockResolvedValue(item());
  render(<PracticeScreen {...props()} />);
  await shown();
  await screen.findByTestId("lesson-reply-line");
  // Back to the window, read on its way: the line is held back.
  let fail!: (error: Error) => void;
  api.practiceLessonReplyLine.mockImplementationOnce(() => new Promise((_resolve, reject) => { fail = reject; }));
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  await waitFor(() => expect(api.practiceLessonReplyLine).toHaveBeenCalledTimes(1));
  expect(screen.queryByTestId("lesson-reply-line")).toBeNull();
  // It fails: still held back; the question stays.
  await act(async () => { fail(new Error("sidecar busy")); });
  expect(screen.queryByTestId("lesson-reply-line")).toBeNull();
  expect(screen.getByRole("textbox", { name: "answer" })).toBeTruthy();
  // A read the server itself could not make is no answer either.
  api.practiceLessonReplyLine.mockResolvedValueOnce(reading(false, null, { readFailed: true }));
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  await waitFor(() => expect(api.practiceLessonReplyLine).toHaveBeenCalledTimes(2));
  expect(screen.queryByTestId("lesson-reply-line")).toBeNull();
  // One that succeeds says it again.
  api.practiceLessonReplyLine.mockResolvedValueOnce(reading(true));
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  await screen.findByTestId("lesson-reply-line");
});

it("while a re-read of a reworded banner is on its way, the banner says only its consequence", async () => {
  setAlgoConfig({ ui: { practiceFeedback: "simple" } });
  api.getPracticeItem.mockResolvedValue(item({ intentCheck: checkOnce(REWORDED_BANNER) }));
  render(<PracticeScreen {...props()} />);
  await shown();
  let answer!: (value: unknown) => void;
  api.practiceLessonReplyLine.mockImplementationOnce(() => new Promise((resolve) => { answer = resolve; }));
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  await waitFor(() => expect(screen.getByTestId("intent-check-banner").textContent).toBe(PRACTICE_CONSEQUENCE_ONLY));
  await act(async () => { answer(reading(true, REWORDED_BANNER)); });
  await waitFor(() => expect(screen.getByTestId("intent-check-banner").textContent).toBe(REWORDED_BANNER));
});

it("a newer serve drops a re-read still on its way", async () => {
  setAlgoConfig({ ui: { practiceFeedback: "classic" } });
  api.getPracticeItem.mockResolvedValueOnce(item({ lessonReplyLine: false }));
  render(<PracticeScreen {...props()} />);
  await shown();
  let stale!: (value: unknown) => void;
  api.practiceLessonReplyLine.mockImplementationOnce(() => new Promise((resolve) => { stale = resolve; }));
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  await waitFor(() => expect(api.practiceLessonReplyLine).toHaveBeenCalledTimes(1));
  // The card changes and is served again in place: that serve is the newest answer (no line).
  api.getPracticeItem.mockResolvedValueOnce(item({ lessonReplyLine: false, prompt: "Which vector does it stretch now?" }));
  await act(async () => { screen.getByRole("button", { name: "card changed" }).click(); });
  await waitFor(() => expect(api.getPracticeItem).toHaveBeenCalledTimes(2));
  await act(async () => { await Promise.resolve(); });
  // The earlier re-read answers "yes" after it: dropped.
  await act(async () => { stale(reading(true)); });
  await act(async () => { await Promise.resolve(); });
  expect(screen.queryByTestId("lesson-reply-line")).toBeNull();
});
