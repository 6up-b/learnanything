// Teacher TE2 (spec_teacher_v1 §11.3, §11.5, §19): the quick question in a lesson, and a lesson started from what
// the learner types.
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { LessonGoalDto, LessonGoalJobDto, LessonViewDto } from "../api/dto";
import { poller } from "../api/poller";
import { LessonScreen, PROBE_POLL_MS } from "./LessonScreen";
import { LessonView, PROBE_LOCK_WAITING } from "./LessonView";

const { api } = vi.hoisted(() => ({
  api: { lessonTurn: vi.fn(), lessonView: vi.fn(), lessonActivity: vi.fn(), lessonGoal: vi.fn(), lessonGoalJob: vi.fn() }
}));
vi.mock("../api/client", () => ({ api }));
vi.mock("../render/MarkdownMath", () => ({ MarkdownMath: ({ value }: { value: string }) => <span>{value}</span> }));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
  vi.useRealTimers();
});

function lesson(overrides: Partial<LessonViewDto> = {}): LessonViewDto {
  return {
    version: 1, lessonId: "les1", goal: "Eigenvalues", learningObjectIds: ["lo_eigen"], closed: false,
    closeReason: null, feed: [{ kind: "message", text: "Before we start, one quick question.", choices: [] }],
    plan: [], openCheck: null, openPrediction: null, quickCheck: { learningObjectIds: ["lo_eigen"] },
    inspector: { doctrine: "teacher_doctrine_v1", route: null, model: null, forecasts: [] }, te2: true,
    ...overrides,
  };
}

const PREPARING = { probeRef: "p1", status: "preparing" as const, label: "Preparing a question on this…", teachAnyway: true };
const OPEN = { probeRef: "p1", status: "open" as const, label: "A quick question first",
               question: "Name a vector the map only stretches.", teachAnyway: false };

async function open(first: LessonViewDto) {
  api.lessonTurn.mockResolvedValueOnce(first);
  await act(async () => {
    render(<LessonScreen entry={{ kind: "open", entry: "learning_object", learningObjectIds: ["lo_eigen"] }}
                         onClose={vi.fn()} onError={vi.fn()} />);
  });
}

it("while a question is prepared it says so, offers Teach it anyway, and checks back until it opens", async () => {
  vi.useFakeTimers();
  await open(lesson({ probe: PREPARING }));
  expect(screen.getByTestId("lesson-probe-preparing").textContent).toContain("Preparing a question on this…");
  api.lessonView.mockResolvedValueOnce(lesson({ probe: OPEN }));
  await act(async () => { vi.advanceTimersByTime(PROBE_POLL_MS); });
  expect(api.lessonView).toHaveBeenCalledWith({ lessonId: "les1" });
  expect(screen.getByTestId("lesson-probe").textContent).toContain("Name a vector the map only stretches.")
  // Open: on your own, the reply box away.
  expect(screen.queryByLabelText("Reply to the teacher")).toBeNull();
});

const LOCK_WAITING = { probeRef: "p1", status: "waiting" as const, label: "A quick question is waiting",
                      teachAnyway: false, heldBy: "lesson_lock" as const };

it("LS2: a question held back by the lesson lock says so on the screen and checks back until a view serves it", async () => {
  vi.useFakeTimers();
  api.lessonView.mockResolvedValueOnce(lesson({ probe: LOCK_WAITING, step: { running: false, lessonId: null, kind: null } }));
  await act(async () => {
    render(<LessonScreen entry={{ kind: "resume", lessonId: "les1" }} onClose={vi.fn()} onError={vi.fn()} />);
  });
  const waiting = screen.getByTestId("lesson-probe-waiting");
  expect(waiting.textContent).toBe(PROBE_LOCK_WAITING);
  expect(waiting.textContent).not.toContain("on the lesson screen");
  expect(screen.queryByTestId("lesson-probe-screen")).toBeNull();
  // Still held at the next read (a short shared holder: no step running): it checks back again.
  api.lessonView.mockResolvedValueOnce(lesson({ probe: LOCK_WAITING }));
  await act(async () => { await vi.advanceTimersByTimeAsync(PROBE_POLL_MS); });
  api.lessonView.mockResolvedValueOnce(lesson({ probe: OPEN }));
  await act(async () => { await vi.advanceTimersByTimeAsync(PROBE_POLL_MS); });
  expect(api.lessonView).toHaveBeenCalledTimes(3);
  expect(screen.getByTestId("lesson-probe").textContent).toContain("Name a vector the map only stretches.");
  await act(async () => { await vi.advanceTimersByTimeAsync(PROBE_POLL_MS * 3); });
  expect(api.lessonView).toHaveBeenCalledTimes(3);  // served: no more reads
});

it("LS2: a desk window's waiting question keeps its own words and does not poll", async () => {
  vi.useFakeTimers();
  api.lessonView.mockResolvedValueOnce(lesson({ probe: { ...LOCK_WAITING, heldBy: undefined,
    label: "A quick question is waiting · it is asked on the lesson screen" } }));
  await act(async () => {
    render(<LessonView entry={{ kind: "resume", lessonId: "les1" }} frame="window" onError={vi.fn()} />);
  });
  expect(screen.getByTestId("lesson-probe-waiting").textContent).toContain("it is asked on the lesson screen");
  await act(async () => { vi.advanceTimersByTime(PROBE_POLL_MS * 3); });
  expect(api.lessonView).toHaveBeenCalledTimes(1);
});

const REFUSAL = { probeRef: "p1", turn: "lt_refused", claimed: false };
const REFUSED_NOTICE = { kind: "notice" as const, text: "I couldn't prepare that question, so the lesson goes on without it." };

it("UX-132: a question watched being prepared that could not be prepared is followed by the teacher's turn", async () => {
  vi.useFakeTimers();
  await open(lesson({ probe: PREPARING }));
  const refused = lesson({ probe: null, awaitingTeacher: true, goesOnAfterRefusedQuestion: REFUSAL,
                           feed: [...lesson().feed, REFUSED_NOTICE] });
  api.lessonView.mockResolvedValueOnce(refused);
  api.lessonTurn.mockResolvedValueOnce(lesson({ feed: [...refused.feed, { kind: "message", text: "Let's go on.", choices: [] }] }));
  await act(async () => { await vi.advanceTimersByTimeAsync(PROBE_POLL_MS); });
  // Named by the refusal, under the id the lesson claims it by, so no other view's or later try's send does work.
  expect(api.lessonTurn).toHaveBeenLastCalledWith(expect.objectContaining({
    action: "resume", lessonId: "les1", afterRefusal: "lt_refused", requestId: "auto_continue_lt_refused" }));
  expect(api.lessonTurn).toHaveBeenCalledTimes(2);  // the opening, then the one turn after the refusal
  expect(screen.getByText("Let's go on.")).toBeTruthy();
  expect(screen.queryByTestId("lesson-continue-waiting")).toBeNull();
});

it("UX-132: the turn after a refused question is asked for once; if it does not come, Continue stays", async () => {
  vi.useFakeTimers();
  await open(lesson({ probe: PREPARING }));
  const refused = lesson({ probe: null, awaitingTeacher: true, goesOnAfterRefusedQuestion: REFUSAL,
                           feed: [...lesson().feed, REFUSED_NOTICE] });
  api.lessonView.mockResolvedValueOnce(refused);
  api.lessonTurn.mockResolvedValueOnce(refused);  // the teacher's turn did not arrive: the step still waits
  await act(async () => { await vi.advanceTimersByTimeAsync(PROBE_POLL_MS); });
  await act(async () => { await vi.advanceTimersByTimeAsync(PROBE_POLL_MS * 3); });
  expect(api.lessonTurn).toHaveBeenCalledTimes(2);
  expect(screen.getByTestId("lesson-continue-waiting").textContent).toContain("Continue, and the teacher goes on");
});

it("UX-132: a continuation the lesson says was already claimed (another view's, or a failed try) is never sent", async () => {
  vi.useFakeTimers();
  await open(lesson({ probe: PREPARING }));
  api.lessonView.mockResolvedValueOnce(lesson({ probe: null, awaitingTeacher: true,
                                                goesOnAfterRefusedQuestion: { ...REFUSAL, claimed: true },
                                                feed: [...lesson().feed, REFUSED_NOTICE] }));
  await act(async () => { await vi.advanceTimersByTimeAsync(PROBE_POLL_MS); });
  expect(api.lessonTurn).toHaveBeenCalledTimes(1);  // the opening only
  expect(screen.getByTestId("lesson-continue-waiting").textContent).toContain("Continue, and the teacher goes on");
});

it("UX-132: a lesson opened later on such a refusal waits for Continue, which says why", async () => {
  api.lessonView.mockResolvedValueOnce(lesson({ probe: null, awaitingTeacher: true, goesOnAfterRefusedQuestion: REFUSAL,
                                                feed: [...lesson().feed, REFUSED_NOTICE] }));
  await act(async () => {
    render(<LessonScreen entry={{ kind: "resume", lessonId: "les1" }} onClose={vi.fn()} onError={vi.fn()} />);
  });
  expect(api.lessonTurn).not.toHaveBeenCalled();
  expect(screen.getByTestId("lesson-continue-waiting").textContent).toContain(
    "The question couldn’t be prepared. Continue, and the teacher goes on without it.");
});

it("Teach it anyway retires the question and the lesson goes on", async () => {
  await open(lesson({ probe: PREPARING }));
  api.lessonTurn.mockResolvedValueOnce(lesson({ probe: null }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-teach-anyway")); });
  expect(api.lessonTurn).toHaveBeenLastCalledWith(expect.objectContaining({ action: "teach_anyway", lessonId: "les1" }));
  expect(screen.queryByTestId("lesson-probe-preparing")).toBeNull();
});

it("an open question is answered on its own, the tap only after a draft, and its grade lands in the feed", async () => {
  await open(lesson({ probe: OPEN }));
  expect(screen.queryByTestId("lesson-probe-tap")).toBeNull();
  fireEvent.change(screen.getByLabelText("Your answer to the question"), { target: { value: "(1, 0)" } });
  fireEvent.click(screen.getByText("3"));
  api.lessonTurn.mockResolvedValueOnce(lesson({
    probe: null, feed: [{ kind: "probe_result", probeRef: "p1", result: "right", graderFeedback: "Yes." }] }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-probe-submit")); });
  expect(api.lessonTurn).toHaveBeenLastCalledWith(expect.objectContaining({ action: "answer_probe", lessonId: "les1", probeRef: "p1",
                                                    answer: "(1, 0)", tap: 3 }));
  expect(screen.getByTestId("lesson-probe-result").textContent).toContain("right");
  expect(screen.getByLabelText("Reply to the teacher")).toBeTruthy();
});

const GOAL: LessonGoalDto = {
  status: "ready", goalKey: "lesson_goal:x", message: null,
  topics: [{ learningObjectId: "lo_eigen", title: "Eigenvalues", phrase: "eigenvalues" }],
  unmatched: [{ phrase: "when diagonalization fails", proposedTitle: "When diagonalization fails",
                proposedStatement: "When a matrix has too few eigenvectors." }],
  subjectId: "linear-algebra", subjects: [{ subjectId: "linear-algebra", title: "Linear algebra" }],
};

/** LS1b: ``lesson.goal`` answers with a polled job; a goal resolved before answers it done at once. */
function goalDone(found: LessonGoalDto, requestId = "goal_1"): LessonGoalJobDto {
  return { requestId, status: "done", done: true, result: found, error: null };
}

it("a typed goal lists what it covers, offers each leftover once, and starts with the learner's yes", async () => {
  await act(async () => {
    render(<LessonScreen entry={{ kind: "typed" }} onClose={vi.fn()} onError={vi.fn()} />);
  });
  expect(api.lessonTurn).not.toHaveBeenCalled();
  fireEvent.change(screen.getByLabelText("What do you want to learn?"),
                   { target: { value: "how do I find eigenvalues, and when diagonalization fails" } });
  api.lessonGoal.mockResolvedValueOnce(goalDone(GOAL));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-goal-find")); });
  expect(screen.getByTestId("lesson-goal-topics").textContent).toContain("Eigenvalues");
  const leftover = screen.getByTestId("lesson-goal-unmatched");
  expect(leftover.textContent).toContain("Not in your books yet: “when diagonalization fails”. Add it as a topic?");
  fireEvent.click(screen.getByText("Create it"));
  expect(leftover.textContent).toContain("taught from LearnLoop's model");
  api.lessonTurn.mockResolvedValueOnce(lesson());
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-goal-start-button")); });
  expect(api.lessonTurn).toHaveBeenCalledWith(expect.objectContaining({
    action: "open", entry: "typed_goal", goalText: "how do I find eigenvalues, and when diagonalization fails",
    addTopics: ["when diagonalization fails"], subjectId: "linear-algebra" }));
});

it("no to every leftover still starts on what the books cover", async () => {
  await act(async () => {
    render(<LessonScreen entry={{ kind: "typed" }} onClose={vi.fn()} onError={vi.fn()} />);
  });
  fireEvent.change(screen.getByLabelText("What do you want to learn?"), { target: { value: "eigenvalues" } });
  api.lessonGoal.mockResolvedValueOnce(goalDone(GOAL));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-goal-find")); });
  fireEvent.click(screen.getByText("No"));
  api.lessonTurn.mockResolvedValueOnce(lesson());
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-goal-start-button")); });
  expect(api.lessonTurn).toHaveBeenCalledWith(expect.objectContaining({ action: "open", entry: "typed_goal", goalText: "eigenvalues",
                                                addTopics: [] }));
});

it("a leftover offers 'Look in my library' first, with its words, before 'Create it' (landing ruling R2)", async () => {
  const onLookInLibrary = vi.fn();
  await act(async () => {
    render(<LessonScreen entry={{ kind: "typed" }} onClose={vi.fn()} onError={vi.fn()}
                         onLookInLibrary={onLookInLibrary} />);
  });
  fireEvent.change(screen.getByLabelText("What do you want to learn?"), { target: { value: "eigenvalues" } });
  api.lessonGoal.mockResolvedValueOnce(goalDone(GOAL));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-goal-find")); });
  const buttons = Array.from(screen.getByTestId("lesson-goal-unmatched").querySelectorAll("button"))
    .map((button) => button.textContent);
  expect(buttons).toEqual(["Look in my library", "Create it", "No"]);
  fireEvent.click(screen.getByTestId("lesson-goal-look-in-library"));
  expect(onLookInLibrary).toHaveBeenCalledWith("when diagonalization fails");
  expect(api.lessonTurn).not.toHaveBeenCalled();  // nothing is created or opened by looking
});

it("without a library to look in, a leftover offers only 'Create it' and 'No'", async () => {
  await act(async () => {
    render(<LessonScreen entry={{ kind: "typed" }} onClose={vi.fn()} onError={vi.fn()} />);
  });
  fireEvent.change(screen.getByLabelText("What do you want to learn?"), { target: { value: "eigenvalues" } });
  api.lessonGoal.mockResolvedValueOnce(goalDone(GOAL));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-goal-find")); });
  expect(screen.queryByTestId("lesson-goal-look-in-library")).toBeNull();
});

it("LS1b: the goal box sends one request id, polls the job until it is done, and only then shows the topics", async () => {
  vi.useFakeTimers();  // the poller's own interval never fires: each poll is the test's tick
  await act(async () => {
    render(<LessonScreen entry={{ kind: "typed" }} onClose={vi.fn()} onError={vi.fn()} />);
  });
  fireEvent.change(screen.getByLabelText("What do you want to learn?"), { target: { value: "eigenvalues" } });
  api.lessonGoal.mockImplementationOnce(async ({ requestId }: { requestId: string }) =>
    ({ requestId, status: "running", done: false, result: null, error: null }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-goal-find")); });
  const { requestId, text } = api.lessonGoal.mock.calls[0][0];
  expect(text).toBe("eigenvalues");
  expect(requestId).toMatch(/^goal_/);
  expect(screen.queryByTestId("lesson-goal-topics")).toBeNull();
  expect((screen.getByTestId("lesson-goal-find") as HTMLButtonElement).disabled).toBe(true);
  api.lessonGoalJob.mockResolvedValueOnce({ requestId, status: "running", done: false, result: null, error: null });
  await act(async () => { await poller.tick(); });
  expect(api.lessonGoalJob).toHaveBeenLastCalledWith({ requestId });
  expect(screen.queryByTestId("lesson-goal-topics")).toBeNull();
  api.lessonGoalJob.mockResolvedValueOnce(goalDone(GOAL, requestId));
  await act(async () => { await poller.tick(); });
  expect(screen.getByTestId("lesson-goal-topics").textContent).toContain("Eigenvalues");
  expect(api.lessonGoal).toHaveBeenCalledTimes(1);  // never asked again: the poll reads the one job
  await act(async () => { await poller.tick(); });
  expect(api.lessonGoalJob).toHaveBeenCalledTimes(2);  // done: no further poll
});

it("LS1b: a goal job that failed ends the wait with its words; one the sidecar no longer knows likewise", async () => {
  vi.useFakeTimers();
  const onError = vi.fn();
  await act(async () => {
    render(<LessonScreen entry={{ kind: "typed" }} onClose={vi.fn()} onError={onError} />);
  });
  fireEvent.change(screen.getByLabelText("What do you want to learn?"), { target: { value: "eigenvalues" } });
  api.lessonGoal.mockImplementationOnce(async ({ requestId }: { requestId: string }) =>
    ({ requestId, status: "running", done: false, result: null, error: null }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-goal-find")); });
  const { requestId } = api.lessonGoal.mock.calls[0][0];
  api.lessonGoalJob.mockResolvedValueOnce({ requestId, status: "failed", done: true, result: null,
    error: { code: "protected", message: "That's kept for your exam.", retryable: false } });
  await act(async () => { await poller.tick(); });
  expect(onError).toHaveBeenLastCalledWith("That's kept for your exam.");
  expect((screen.getByTestId("lesson-goal-find") as HTMLButtonElement).disabled).toBe(false);

  api.lessonGoal.mockImplementationOnce(async ({ requestId: next }: { requestId: string }) =>
    ({ requestId: next, status: "running", done: false, result: null, error: null }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-goal-find")); });
  const second = api.lessonGoal.mock.calls[1][0].requestId;
  expect(second).not.toBe(requestId);  // a new Find is a new request
  api.lessonGoalJob.mockRejectedValueOnce({ code: "job_not_found", message: "Finding these topics stopped.", retryable: false });
  await act(async () => { await poller.tick(); });
  expect(onError).toHaveBeenLastCalledWith("Finding these topics stopped.");
  expect((screen.getByTestId("lesson-goal-find") as HTMLButtonElement).disabled).toBe(false);
  expect(poller.size).toBe(0);
});

it("LS1b review: leaving the screen before the first answer registers no poll afterwards", async () => {
  vi.useFakeTimers();
  await act(async () => {
    render(<LessonScreen entry={{ kind: "typed" }} onClose={vi.fn()} onError={vi.fn()} />);
  });
  fireEvent.change(screen.getByLabelText("What do you want to learn?"), { target: { value: "eigenvalues" } });
  let answer: (job: LessonGoalJobDto) => void = () => undefined;
  api.lessonGoal.mockImplementationOnce(() => new Promise<LessonGoalJobDto>((resolve) => { answer = resolve; }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-goal-find")); });
  const { requestId } = api.lessonGoal.mock.calls[0][0];
  cleanup();  // Back, before the job's first answer
  await act(async () => { answer({ requestId, status: "running", done: false, result: null, error: null }); });
  expect(poller.size).toBe(0);
  await act(async () => { await poller.tick(); });
  expect(api.lessonGoalJob).not.toHaveBeenCalled();
});

it("UX-138: a quick question's confidence row appears under its Submit", async () => {
  await open(lesson({ probe: OPEN }));
  fireEvent.change(screen.getByLabelText("Your answer to the question"), { target: { value: "(1, 0)" } });
  const submit = screen.getByTestId("lesson-probe-submit");
  expect(submit.compareDocumentPosition(screen.getByTestId("lesson-probe-tap")) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});
