// Cancel on a lesson's wait (lesson.step as a polled job): Cancel stops waiting at once and says what was kept; Continue
// answers the kept step; an answer being checked keeps the answer; an opening that saved nothing says so; a failed step
// is the outage it was; an older sidecar takes the step as one request. Server-shaped replies.
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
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

it("Cancel stops waiting at once, keeps the reply and, once the step has ended, offers Continue, which answers it", async () => {
  await resumed();
  api.lessonStep.mockResolvedValueOnce(job({ requestId: "step_reply", keptInput: true }));
  await reply("Is the projection the closest point?");
  // Kept by the sidecar: the words left the box and show in the thread.
  expect(screen.getByTestId("lesson-learner-sent").textContent).toContain("Is the projection the closest point?");
  expect((screen.getByLabelText("Reply to the teacher") as HTMLTextAreaElement).value).toBe("");
  const kept = lesson({ awaitingTeacher: true, feed: [...lesson().feed,
    { kind: "learner", text: "Is the projection the closest point?", checkRef: null, kept: true }] });
  api.lessonView.mockResolvedValue(kept);
  api.lessonStepJob.mockResolvedValue(job({ requestId: "step_reply", status: "cancelled", done: true }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-cancel")); });
  expect(screen.queryByTestId("lesson-wait")).toBeNull();
  await waitFor(() => expect(screen.getByRole("button", { name: "Continue" })).toBeTruthy());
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

const CHECK = { checkRef: "c1", question: "Project b = (2, 1) onto a = (1, 1).", form: "free" as const, choices: [] };
const CHECK_ENTRY = { kind: "check" as const, checkRef: "c1", node: "n1", question: CHECK.question, form: "free" as const,
                      choices: [], unanchored: false };

it("Checking your answer… has Cancel too; the answer kept and not graded is graded as saved", async () => {
  await resumed(lesson({ openCheck: { ...CHECK }, feed: [...lesson().feed, CHECK_ENTRY] }));
  fireEvent.click(screen.getByTestId("lesson-check-collapsed"));
  fireEvent.change(screen.getByLabelText("Your answer"), { target: { value: "t = 3/2" } });
  api.lessonStep.mockResolvedValueOnce(job({ requestId: "step_check", keptInput: true }));
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  expect(screen.getByTestId("lesson-cancel")).toBeTruthy();
  // The step ends ungraded: the lesson shows the answer it kept, still open.
  api.lessonStepJob.mockResolvedValue(job({ requestId: "step_check", status: "cancelled", done: true }));
  api.lessonView.mockResolvedValue(lesson({ openCheck: { ...CHECK, submitted: { answer: "t = 3/2" } },
                                            feed: [...lesson().feed, CHECK_ENTRY] }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-cancel")); });
  await waitFor(() => expect(screen.getByTestId("lesson-stopped").textContent)
    .toBe("You stopped waiting. Your answer is kept."));
  expect(screen.queryByRole("button", { name: "Continue" })).toBeNull();
  expect((screen.getByLabelText("Your answer") as HTMLTextAreaElement).value).toBe("t = 3/2");
  expect(Array.from(document.querySelectorAll("button.primary")).map((b) => b.textContent)).toEqual(["Grade my saved answer"]);
});

it("a grade that finished after Cancel shows the result and offers Continue, never submit again", async () => {
  await resumed(lesson({ openCheck: { ...CHECK }, feed: [...lesson().feed, CHECK_ENTRY] }));
  fireEvent.click(screen.getByTestId("lesson-check-collapsed"));
  fireEvent.change(screen.getByLabelText("Your answer"), { target: { value: "t = 3/2" } });
  api.lessonStep.mockResolvedValueOnce(job({ requestId: "step_grade", keptInput: true, sent: true }));
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  // The grade's request was sent: it finishes in the background and closes the check; the teacher's turn is owed.
  api.lessonStepJob.mockResolvedValue(job({ requestId: "step_grade", status: "cancelled", done: true, sent: true }));
  api.lessonView.mockResolvedValue(lesson({ openCheck: null, awaitingTeacher: true, feed: [...lesson().feed, CHECK_ENTRY,
    { kind: "learner", text: "t = 3/2", checkRef: "c1" },
    { kind: "check_result", checkRef: "c1", result: "right", graderFeedback: "Right: t = 3/2." }] }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-cancel")); });
  await waitFor(() => expect(screen.getByRole("button", { name: "Continue" })).toBeTruthy());
  expect(screen.getByTestId("lesson-stopped").textContent).not.toContain("submit it again");
  expect(screen.queryByText("Submit answer")).toBeNull();
  expect(screen.queryByText("Grade my saved answer")).toBeNull();
  api.lessonStep.mockResolvedValueOnce(job({ status: "done", done: true, view: lesson() }));
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Continue" })); });
  expect(api.lessonStep).toHaveBeenLastCalledWith(expect.objectContaining({ action: "resume", lessonId: "les1" }));
});

it("a reply the sidecar did not acknowledge stays in its box, and nothing says it was kept", async () => {
  await resumed();
  api.lessonStep.mockReturnValueOnce(new Promise(() => undefined));  // the start never answers
  await reply("my words");
  expect((screen.getByLabelText("Reply to the teacher") as HTMLTextAreaElement).value).toBe("my words");
  expect(screen.queryByTestId("lesson-learner-sent")).toBeNull();
});

it("a reply started without its input kept, then cancelled, is back in the box and said not sent", async () => {
  await resumed();
  api.lessonStep.mockResolvedValueOnce(job({ requestId: "step_unkept", keptInput: false }));
  await reply("not kept words");
  expect((screen.getByLabelText("Reply to the teacher") as HTMLTextAreaElement).value).toBe("not kept words");
  api.lessonStepJob.mockResolvedValue(job({ requestId: "step_unkept", status: "cancelled", done: true }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-cancel")); });
  expect(screen.getByTestId("lesson-stopped").textContent).toContain("Your reply wasn't sent; it's still in the box.");
  expect((screen.getByLabelText("Reply to the teacher") as HTMLTextAreaElement).value).toBe("not kept words");
});

it("a saved, ungraded answer is shown back in the fields on return, without overwriting newer edits", async () => {
  await resumed(lesson({ openCheck: { ...CHECK, submitted: { answer: "t = 3/2", thinking: "projection formula", tap: 4 } },
                         feed: [...lesson().feed, CHECK_ENTRY] }));
  expect((screen.getByLabelText("Your answer") as HTMLTextAreaElement).value).toBe("t = 3/2");
  expect((screen.getByLabelText("Your thinking (optional)") as HTMLTextAreaElement).value).toBe("projection formula");
  expect(screen.getByText("Grade my saved answer")).toBeTruthy();
  fireEvent.change(screen.getByLabelText("Your answer"), { target: { value: "t = 1.5" } });
  expect(screen.getByText("Submit answer")).toBeTruthy();
});

it("a resumed lesson whose other step still runs waits for it, reading again, and resumes nothing meanwhile", async () => {
  vi.useFakeTimers();
  api.lessonView.mockResolvedValueOnce(lesson({ working: true, awaitingTeacher: true }));
  await act(async () => {
    render(<LessonScreen entry={{ kind: "resume", lessonId: "les1" }} onClose={vi.fn()} onError={vi.fn()} />);
  });
  expect(api.lessonStep).not.toHaveBeenCalled();
  api.lessonView.mockResolvedValueOnce(lesson({ working: false, awaitingTeacher: false,
    feed: [...lesson().feed, { kind: "message", text: "Written by the step that ran.", choices: [] }] }));
  await act(async () => { await vi.advanceTimersByTimeAsync(STEP_POLL_MS); });
  expect(screen.getByText("Written by the step that ran.")).toBeTruthy();
  expect(api.lessonStep).not.toHaveBeenCalled();
});

it("an opening cancelled before its lesson was saved says nothing was saved and offers to start it again", async () => {
  vi.useFakeTimers();
  // The step names the id its opening reserved; the lesson's own record says whether it was written.
  api.lessonStep.mockResolvedValueOnce(job({ requestId: "step_open", lessonId: "les_reserved" }));
  api.lessonView.mockRejectedValue({ code: "not_found", message: "Couldn’t find this lesson." });
  await act(async () => {
    render(<LessonScreen entry={{ kind: "open", entry: "learning_object", learningObjectIds: ["lo_dot"] }}
                         onClose={vi.fn()} onError={vi.fn()} />);
  });
  // The step ends a moment after the cancel; until then whether the lesson was saved isn't known.
  api.lessonStepJob.mockResolvedValueOnce(job({ requestId: "step_open", lessonId: "les_reserved" }));
  api.lessonStepJob.mockResolvedValue(job({ status: "cancelled", done: true, lessonId: "les_reserved" }));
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
  api.lessonStep.mockResolvedValueOnce(job({ requestId: "step_open2", lessonId: "les1" }));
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
  api.lessonStep.mockResolvedValueOnce(job({ requestId: "step_window", keptInput: true }));
  await reply("go on");
  expect(api.lessonStep).toHaveBeenCalledWith(expect.objectContaining({ frame: "window", action: "reply" }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-cancel")); });
  expect(screen.getByTestId("lesson-stopped").textContent).toContain("Your reply is kept");
});
