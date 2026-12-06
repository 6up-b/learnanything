// Cancel on a lesson's wait (lesson.step as a polled job): Cancel stops waiting at once and says what was kept; Continue
// answers the kept step; an answer being checked keeps the answer; an opening that saved nothing says so; a failed step
// is the outage it was; an older sidecar takes the step as one request. Server-shaped replies.
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { LessonStepJobDto, LessonViewDto } from "../api/dto";
import { findJargon } from "../copy/denyList";
import { LessonScreen } from "./LessonScreen";
import { LessonView } from "./LessonView";
import { STEP_POLL_MS } from "./lessonStep";

const { api } = vi.hoisted(() => ({
  api: { lessonTurn: vi.fn(), lessonView: vi.fn(), lessonActivity: vi.fn(), lessonStep: vi.fn(), lessonStepJob: vi.fn(),
         lessonStepCancel: vi.fn(async () => undefined), readerLogActivity: vi.fn(), readerFigurePredict: vi.fn(),
         readerFigureRevise: vi.fn(), figureRequest: vi.fn() }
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
    version: 1, lessonId: "les1", goal: "Dot product", learningObjectIds: ["lo_dot"], closed: false, closeReason: null,
    feed: [{ kind: "message", text: "Start from what a dot product measures.", choices: [] }],
    plan: [{ id: "n1", statement: "What it measures", position: "current" }],
    openCheck: null, openPrediction: null, quickCheck: { learningObjectIds: ["lo_dot"] },
    inspector: { doctrine: "teacher_doctrine_v1", route: "chatgpt_medium", model: "m", forecasts: [] },
    ...overrides,
  };
}

function job(overrides: Partial<LessonStepJobDto> = {}): LessonStepJobDto {
  return { version: 1, requestId: "step_x", status: "running", done: false, sent: false, lessonId: "les1", view: null,
           kept: false, error: null, ...overrides };
}

/** A lesson already open on the screen (resumed), so its next step is a reply. */
async function resumed(view: LessonViewDto = lesson()) {
  api.lessonView.mockResolvedValue(view);
  await act(async () => {
    render(<LessonScreen entry={{ kind: "resume", lessonId: "les1" }} onClose={vi.fn()} onError={vi.fn()} />);
  });
}

async function reply(text: string) {
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: text } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
}

it("a step answers at once with its job, and its view is shown when the poll finds it done", async () => {
  vi.useFakeTimers();
  await resumed();
  api.lessonStep.mockResolvedValueOnce(job());
  api.lessonStepJob.mockResolvedValueOnce(job({ status: "done", done: true, sent: true,
    view: lesson({ feed: [...lesson().feed, { kind: "learner", text: "go on", checkRef: null },
                          { kind: "message", text: "Here is the projection.", choices: [] }] }) }));
  await reply("go on");
  expect(api.lessonStep).toHaveBeenCalledWith(expect.objectContaining({ action: "reply", lessonId: "les1", text: "go on" }));
  expect(api.lessonTurn).not.toHaveBeenCalled();
  expect(screen.getByTestId("lesson-cancel").textContent).toBe("Cancel");
  await act(async () => { await vi.advanceTimersByTimeAsync(STEP_POLL_MS); });
  expect(screen.getByText("Here is the projection.")).toBeTruthy();
  expect(screen.queryByTestId("lesson-cancel")).toBeNull();
});

it("Cancel stops waiting at once, keeps the reply and offers Continue, which answers the kept step", async () => {
  await resumed();
  api.lessonStep.mockResolvedValueOnce(job({ requestId: "step_reply" }));
  await reply("Is the projection the closest point?");
  expect(screen.getByTestId("lesson-learner-sent").textContent).toContain("Is the projection the closest point?");
  const kept = lesson({ awaitingTeacher: true, feed: [...lesson().feed,
    { kind: "learner", text: "Is the projection the closest point?", checkRef: null }] });
  api.lessonView.mockResolvedValue(kept);
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-cancel")); });
  expect(screen.queryByTestId("lesson-wait")).toBeNull();
  const stopped = screen.getByTestId("lesson-stopped");
  expect(stopped.textContent).toContain("You stopped waiting. Your reply is kept; the teacher answers it when you continue.");
  expect(findJargon(stopped.textContent ?? "")).toEqual([]);
  expect(api.lessonStepCancel).toHaveBeenCalledWith({ requestId: expect.any(String) });
  // The words the learner sent stay on screen (the lesson re-read holds them now).
  expect(screen.getByText("Is the projection the closest point?")).toBeTruthy();
  // Continue is the one primary; it sends resume, which answers the kept step.
  expect(Array.from(document.querySelectorAll("button.primary")).map((b) => b.textContent)).toEqual(["Continue"]);
  api.lessonStep.mockResolvedValueOnce(job({ status: "done", done: true, view: lesson({ feed: [...kept.feed,
    { kind: "message", text: "Yes: the error is perpendicular.", choices: [] }] }) }));
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Continue" })); });
  expect(api.lessonStep).toHaveBeenLastCalledWith(expect.objectContaining({ action: "resume", lessonId: "les1" }));
  expect(screen.getByText("Yes: the error is perpendicular.")).toBeTruthy();
  expect(screen.queryByTestId("lesson-stopped")).toBeNull();
});

it("Checking your answer… has Cancel too, and the answer is kept to submit again", async () => {
  const check = { checkRef: "c1", question: "Project b = (2, 1) onto a = (1, 1).", form: "free", choices: [] };
  await resumed(lesson({ openCheck: { ...check } as LessonViewDto["openCheck"], feed: [...lesson().feed,
    { kind: "check", checkRef: "c1", node: "n1", question: check.question, form: "free", choices: [], unanchored: false }] }));
  fireEvent.click(screen.getByTestId("lesson-check-collapsed"));
  fireEvent.change(screen.getByLabelText("Your answer"), { target: { value: "t = 3/2" } });
  api.lessonStep.mockResolvedValueOnce(job({ requestId: "step_check" }));
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  expect(screen.getByTestId("lesson-cancel")).toBeTruthy();
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-cancel")); });
  expect(screen.getByTestId("lesson-stopped").textContent)
    .toBe("You stopped waiting. Your answer is kept; submit it again when you're ready.");
  expect(screen.queryByRole("button", { name: "Continue" })).toBeNull();
  expect((screen.getByLabelText("Your answer") as HTMLTextAreaElement).value).toBe("t = 3/2");
});

it("an opening cancelled before its lesson was saved says nothing was saved and offers to start it again", async () => {
  vi.useFakeTimers();
  api.lessonStep.mockResolvedValueOnce(job({ requestId: "step_open", lessonId: null }));
  await act(async () => {
    render(<LessonScreen entry={{ kind: "open", entry: "learning_object", learningObjectIds: ["lo_dot"] }}
                         onClose={vi.fn()} onError={vi.fn()} />);
  });
  // The step ends a moment after the cancel; until then whether the lesson was saved isn't known.
  api.lessonStepJob.mockResolvedValueOnce(job({ requestId: "step_open", lessonId: null }));
  api.lessonStepJob.mockResolvedValue(job({ status: "cancelled", done: true, lessonId: null }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-cancel")); });
  expect(screen.getByTestId("lesson-stopped").textContent).toBe("You stopped waiting.");
  await act(async () => { await vi.advanceTimersByTimeAsync(STEP_POLL_MS * 2); });
  expect(screen.getByTestId("lesson-stopped").textContent)
    .toContain("You stopped waiting. The lesson didn't start, and nothing was saved.");
  api.lessonStep.mockResolvedValueOnce(job({ status: "done", done: true, view: lesson() }));
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Start it again" })); });
  expect(api.lessonStep).toHaveBeenLastCalledWith(expect.objectContaining({ action: "open", learningObjectIds: ["lo_dot"] }));
});

it("an opening cancelled after its lesson was saved offers Continue on that lesson", async () => {
  vi.useFakeTimers();
  api.lessonStep.mockResolvedValueOnce(job({ requestId: "step_open2", lessonId: null }));
  await act(async () => {
    render(<LessonScreen entry={{ kind: "open", entry: "learning_object", learningObjectIds: ["lo_dot"] }}
                         onClose={vi.fn()} onError={vi.fn()} />);
  });
  api.lessonStepJob.mockResolvedValue(job({ status: "cancelled", done: true, lessonId: "les1" }));
  api.lessonView.mockResolvedValue(lesson({ awaitingTeacher: true }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-cancel")); });
  await act(async () => { await vi.advanceTimersByTimeAsync(STEP_POLL_MS * 2); });
  expect(screen.getByTestId("lesson-stopped").textContent)
    .toContain("You stopped waiting. Your lesson is kept; the teacher starts it when you continue.");
  expect(screen.getByRole("button", { name: "Continue" })).toBeTruthy();
});

it("a step that failed is the outage it was: the sidecar's line and Try again", async () => {
  vi.useFakeTimers();
  await resumed();
  api.lessonStep.mockResolvedValueOnce(job());
  api.lessonStepJob.mockResolvedValueOnce(job({ status: "failed", done: true, error: {
    code: "plan_unavailable", message: "The ChatGPT plan is unavailable. Your lesson is saved. Select Try again to continue.",
    retryable: true, details: { retry: "resume" } } }));
  await reply("go on");
  await act(async () => { await vi.advanceTimersByTimeAsync(STEP_POLL_MS); });
  expect(screen.getByTestId("lesson-unavailable").textContent).toContain("Your lesson is saved.");
  expect(screen.getByTestId("lesson-retry")).toBeTruthy();
});

it("an older sidecar without the job takes the step as one request", async () => {
  await resumed();
  api.lessonStep.mockRejectedValueOnce({ code: "method_not_found", message: "Unknown method lesson.step." });
  api.lessonTurn.mockResolvedValueOnce(lesson({ feed: [...lesson().feed, { kind: "message", text: "Answered the old way.", choices: [] }] }));
  await reply("go on");
  expect(api.lessonTurn).toHaveBeenCalledWith(expect.objectContaining({ action: "reply", text: "go on" }));
  expect(screen.getByText("Answered the old way.")).toBeTruthy();
});

it("a desk's lesson window has Cancel on its wait too", async () => {
  api.lessonView.mockResolvedValue(lesson());
  await act(async () => {
    render(<LessonView frame="window" entry={{ kind: "resume", lessonId: "les1" }} onError={vi.fn()} />);
  });
  api.lessonStep.mockResolvedValueOnce(job({ requestId: "step_window" }));
  await reply("go on");
  expect(api.lessonStep).toHaveBeenCalledWith(expect.objectContaining({ frame: "window", action: "reply" }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-cancel")); });
  expect(screen.getByTestId("lesson-stopped").textContent).toContain("Your reply is kept");
});
