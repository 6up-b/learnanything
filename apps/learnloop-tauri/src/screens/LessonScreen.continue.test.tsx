// Lesson steps in the background, LS0 (spec_lesson_steps_background_v1 §13.1): the lesson screen's pre-existing defects.
//
// LS0-1 (UX-118): no `resume` is sent without the learner's press: not when the lesson screen opens on a lesson whose
// step waits for the teacher (Today's Continue, the Lessons tab), not when a desk window restores one, not when a
// suggestion's Start finds its lesson already open. Continue is the learner's act, with words that say a second
// request may be paid for.
// LS0-2: after a step whose outcome is unknown (the local service timed out or the connection broke after the
// request left) the learner's words are offered back with Send again and Discard, never put back in the box and never
// sent again by themselves.
// LS0-3: a saved, ungraded answer fills its empty fields from the view's `submitted`; a field the learner typed in is
// never overwritten.
// No model is called: lesson.turn and lesson.view are fakes.
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { LessonViewDto } from "../api/dto";
import { findJargon } from "../copy/denyList";
import { LessonScreen } from "./LessonScreen";
import { CONTINUE_COPY, LessonView, UNSENT_COPY, outcomeUnknown } from "./LessonView";

const { api } = vi.hoisted(() => ({
  api: { lessonTurn: vi.fn(), lessonView: vi.fn(), lessonActivity: vi.fn(), readerLogActivity: vi.fn(),
         readerFigurePredict: vi.fn(), readerFigureRevise: vi.fn(), figureRequest: vi.fn() }
}));
vi.mock("../api/client", () => ({ api }));
vi.mock("../render/MarkdownMath", () => ({ MarkdownMath: ({ value }: { value: string }) => <span>{value}</span> }));

afterEach(() => {
  cleanup();
  vi.resetAllMocks();
});

function lesson(overrides: Partial<LessonViewDto> = {}): LessonViewDto {
  return {
    version: 1, lessonId: "les1", goal: "Eigenvalues", learningObjectIds: ["lo_eigen"], closed: false,
    closeReason: null,
    feed: [{ kind: "message", text: "Here is the map.", choices: [] }],
    plan: [{ id: "n1", statement: "An eigenvalue scales its eigenvector.", position: "current" }],
    openCheck: null, openPrediction: null, quickCheck: { learningObjectIds: ["lo_eigen"] },
    inspector: { doctrine: "teacher_doctrine_v1", route: "chatgpt_medium", model: "m", forecasts: [] },
    ...overrides,
  };
}

function primaries(): string[] {
  return Array.from(document.querySelectorAll("button.primary")).map((button) => button.textContent ?? "");
}

/** The desktop host's rejections whose outcome is unknown (its `CommandError::timeout` and `outcome_unknown`). */
const TIMED_OUT = { code: "sidecar_timeout", message: "LearnLoop's local service did not answer in time.",
                    details: { method: "lesson.turn", outcome: "unknown" } };
const LOST_CONTACT = { code: "sidecar_unavailable", message: "LearnLoop lost contact with its local service.",
                       details: { phase: "await_response", outcome: "unknown" } };

async function resumeEntry(view: LessonViewDto, entry: { kind: "resume"; lessonId: string; readOnly?: boolean } = { kind: "resume", lessonId: "les1" }) {
  api.lessonView.mockResolvedValue(view);
  await act(async () => {
    render(<LessonScreen entry={entry} onClose={vi.fn()} onError={vi.fn()} />);
  });
}

async function opened(view: LessonViewDto = lesson()) {
  api.lessonTurn.mockResolvedValueOnce(view);
  const onError = vi.fn();
  await act(async () => {
    render(<LessonScreen entry={{ kind: "open", entry: "learning_object", learningObjectIds: ["lo_eigen"] }}
                         onClose={vi.fn()} onError={onError} />);
  });
  return { onError };
}

// -- LS0-1: no resume without a press --------------------------------------------------------------------------------

it("LS0-1: opening a lesson whose step waits for the teacher only reads it; Continue, pressed, answers it", async () => {
  await resumeEntry(lesson({ awaitingTeacher: true }));
  expect(api.lessonView).toHaveBeenCalledWith({ lessonId: "les1" });
  expect(api.lessonTurn).not.toHaveBeenCalled();
  const waiting = screen.getByTestId("lesson-continue-waiting");
  expect(waiting.textContent).toContain(CONTINUE_COPY.line);
  expect(waiting.textContent).toContain(CONTINUE_COPY.note);
  expect(findJargon(`${CONTINUE_COPY.line} ${CONTINUE_COPY.note}`)).toEqual([]);
  expect(primaries()).toEqual(["Continue"]);
  api.lessonTurn.mockResolvedValueOnce(lesson({ feed: [{ kind: "message", text: "Next step.", choices: [] }] }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-continue")); });
  expect(api.lessonTurn).toHaveBeenCalledTimes(1);
  expect(api.lessonTurn).toHaveBeenCalledWith({ action: "resume", lessonId: "les1" });
  expect(screen.getByText("Next step.")).toBeTruthy();
  expect(screen.queryByTestId("lesson-continue-waiting")).toBeNull();
});

it("LS0-1: a lesson with nothing waiting offers no Continue", async () => {
  await resumeEntry(lesson({ awaitingTeacher: false }));
  expect(api.lessonTurn).not.toHaveBeenCalled();
  expect(screen.queryByTestId("lesson-continue")).toBeNull();
  expect(primaries()).toEqual(["Send"]);
});

it("LS0-1: a desk window restoring a lesson whose step waits sends nothing until its Continue is pressed", async () => {
  api.lessonView.mockResolvedValue(lesson({ awaitingTeacher: true }));
  await act(async () => {
    render(<LessonView entry={{ kind: "resume", lessonId: "les1" }} frame="window" onError={vi.fn()} />);
  });
  expect(api.lessonView).toHaveBeenCalledWith({ lessonId: "les1", frame: "window" });
  expect(api.lessonTurn).not.toHaveBeenCalled();
  expect(screen.getByTestId("lesson-continue-waiting").textContent).toContain(CONTINUE_COPY.note);
  api.lessonTurn.mockResolvedValueOnce(lesson());
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-continue")); });
  expect(api.lessonTurn).toHaveBeenCalledWith({ action: "resume", lessonId: "les1", frame: "window" });
});

it("LS0-1: a suggestion's Start that finds its lesson open shows it and resumes nothing", async () => {
  api.lessonTurn.mockRejectedValueOnce({ code: "lesson_exists", message: "This lesson is already open.",
                                         details: { lesson_id: "les1" } });
  api.lessonView.mockResolvedValue(lesson({ awaitingTeacher: true }));
  await act(async () => {
    render(<LessonScreen entry={{ kind: "open", entry: "learning_object", learningObjectIds: ["lo_eigen"],
                                  suggestion: { decisionId: "rd1", lessonId: "les1" } }}
                         onClose={vi.fn()} onError={vi.fn()} />);
  });
  expect(api.lessonView).toHaveBeenCalledWith({ lessonId: "les1" });
  expect(api.lessonTurn).toHaveBeenCalledTimes(1);
  expect(api.lessonTurn).not.toHaveBeenCalledWith(expect.objectContaining({ action: "resume" }));
  expect(screen.getByTestId("lesson-continue")).toBeTruthy();
});

it("LS0-1 with lessons switched off (UX-112): no Continue, no resume, only read and close", async () => {
  await resumeEntry(lesson({ awaitingTeacher: true }), { kind: "resume", lessonId: "les1", readOnly: true });
  expect(api.lessonTurn).not.toHaveBeenCalled();
  expect(screen.queryByTestId("lesson-continue")).toBeNull();
  expect(screen.getByTestId("lesson-close-it")).toBeTruthy();
});

it("LS0-1: after an outage Try again stands for the waiting step, so Continue is not offered beside it", async () => {
  await opened();
  api.lessonTurn.mockRejectedValueOnce({ code: "plan_unavailable", message: "The teacher isn't available right now.",
                                         details: { lesson_id: "les1", retry: "resume" } });
  api.lessonView.mockResolvedValueOnce(lesson({ awaitingTeacher: true }));
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Go on." } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  expect(primaries()).toEqual(["Try again"]);
  expect(screen.queryByTestId("lesson-continue")).toBeNull();
});

// -- LS0-2: an unknown outcome never refills the box ----------------------------------------------------------------

it("the host's unknown outcomes are recognised, and an outage the sidecar answered is not one", () => {
  expect(outcomeUnknown(TIMED_OUT)).toBe(true);
  expect(outcomeUnknown(LOST_CONTACT)).toBe(true);
  expect(outcomeUnknown({ code: "plan_unavailable", details: { lesson_id: "les1" } })).toBe(false);
  expect(outcomeUnknown({ code: "validation_error" })).toBe(false);
  expect(outcomeUnknown(null)).toBe(false);
});

it.each([["timed out", TIMED_OUT], ["lost contact", LOST_CONTACT]])(
  "LS0-2: a reply whose outcome is unknown (%s) is offered back, never put in the box or sent again by itself",
  async (_label, rejection) => {
    const { onError } = await opened();
    api.lessonTurn.mockRejectedValueOnce(rejection);
    api.lessonView.mockResolvedValueOnce(lesson({ awaitingTeacher: true }));
    fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Why does it scale?" } });
    await act(async () => { fireEvent.click(screen.getByText("Send")); });
    expect((screen.getByLabelText("Reply to the teacher") as HTMLTextAreaElement).value).toBe("");
    expect(screen.queryByTestId("lesson-learner-sent")).toBeNull();
    const panel = screen.getByTestId("lesson-unsent");
    expect(panel.textContent).toContain(UNSENT_COPY.line);
    expect(panel.textContent).toContain(UNSENT_COPY.note);
    expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("Why does it scale?");
    expect(findJargon(`${UNSENT_COPY.line} ${UNSENT_COPY.note}`)).toEqual([]);
    expect(onError).not.toHaveBeenCalled();
    // The lesson as it stands is read; nothing is sent again.
    expect(api.lessonView).toHaveBeenCalledWith({ lessonId: "les1" });
    expect(api.lessonTurn).toHaveBeenCalledTimes(2);
    // Send again is the learner's act: the same words, once.
    api.lessonTurn.mockResolvedValueOnce(lesson({ feed: [{ kind: "message", text: "Here is the map.", choices: [] },
                                                         { kind: "learner", text: "Why does it scale?", checkRef: null },
                                                         { kind: "message", text: "Because…", choices: [] }] }));
    await act(async () => { fireEvent.click(screen.getByTestId("lesson-send-again")); });
    expect(api.lessonTurn).toHaveBeenCalledTimes(3);
    expect(api.lessonTurn).toHaveBeenLastCalledWith({ action: "reply", lessonId: "les1", text: "Why does it scale?" });
    expect(screen.queryByTestId("lesson-unsent")).toBeNull();
  });

it("LS0-2: Discard lets the words go, and the box keeps whatever the learner types next", async () => {
  await opened();
  api.lessonTurn.mockRejectedValueOnce(TIMED_OUT);
  api.lessonView.mockResolvedValueOnce(lesson());
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Go on." } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Something else." } });
  expect(primaries()).toEqual(["Send again"]);
  fireEvent.click(screen.getByTestId("lesson-discard"));
  expect(screen.queryByTestId("lesson-unsent")).toBeNull();
  expect((screen.getByLabelText("Reply to the teacher") as HTMLTextAreaElement).value).toBe("Something else.");
  expect(api.lessonTurn).toHaveBeenCalledTimes(2);
});

it("LS0-2: a prediction whose outcome is unknown is offered back too, its box left empty", async () => {
  await opened(lesson({ openPrediction: { node: "n1", prompt: "What happens to the eigenvalue?", choices: [] } }));
  api.lessonTurn.mockRejectedValueOnce(LOST_CONTACT);
  api.lessonView.mockResolvedValueOnce(lesson());
  fireEvent.change(screen.getByLabelText("Your prediction"), { target: { value: "It doubles." } });
  await act(async () => { fireEvent.click(screen.getByText("Say it")); });
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("It doubles.");
  expect(api.lessonTurn).toHaveBeenCalledTimes(2);
});

it("a step that failed outright (the sidecar answered) still puts the words back in the box", async () => {
  const { onError } = await opened();
  api.lessonTurn.mockRejectedValueOnce({ code: "validation_error", message: "Write something first." });
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Go on." } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  expect((screen.getByLabelText("Reply to the teacher") as HTMLTextAreaElement).value).toBe("Go on.");
  expect(screen.queryByTestId("lesson-unsent")).toBeNull();
  expect(onError).toHaveBeenCalledWith("Write something first.");
});

// -- LS0-3: saved fields fill, typed ones are never overwritten ---------------------------------------------------

const CHECK = { checkRef: "c1", question: "For a 2 by 2 matrix A, what equation gives its eigenvalues?",
                form: "free" as const, choices: [] };
const CHECK_FEED = [{ kind: "message" as const, text: "Apply it.", choices: [] },
                    { kind: "check" as const, checkRef: "c1", node: "n1", question: CHECK.question, form: "free" as const,
                      choices: [], unanchored: false }];

it("LS0-3: an answer saved before its grade comes back in its fields, so Submit grades the same text", async () => {
  await resumeEntry(lesson({ feed: CHECK_FEED, openCheck: { ...CHECK, submitted: {
    answer: "det(A - tI) = 0", thinking: "the characteristic polynomial", tap: 4 } } }));
  fireEvent.click(screen.getByTestId("lesson-check-collapsed"));
  expect((screen.getByLabelText("Your answer") as HTMLTextAreaElement).value).toBe("det(A - tI) = 0");
  expect((screen.getByLabelText("Your thinking (optional)") as HTMLTextAreaElement).value).toBe("the characteristic polynomial");
  expect(screen.getByRole("button", { name: "4" }).getAttribute("aria-pressed")).toBe("true");
  api.lessonTurn.mockResolvedValueOnce(lesson());
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  expect(api.lessonTurn).toHaveBeenCalledWith({ action: "answer_check", lessonId: "les1", checkRef: "c1",
                                               answer: "det(A - tI) = 0", tap: 4, thinking: "the characteristic polynomial" });
});

it("LS0-3: a saved answer that arrives after the learner typed never overwrites what was typed", async () => {
  await opened(lesson({ feed: CHECK_FEED, openCheck: CHECK }));
  fireEvent.click(screen.getByTestId("lesson-check-collapsed"));
  fireEvent.change(screen.getByLabelText("Your answer"), { target: { value: "my newer answer" } });
  // The grade failed; the lesson read back carries the saved submission.
  api.lessonTurn.mockRejectedValueOnce({ code: "plan_unavailable", message: "The grader isn't available right now.",
                                         details: { lesson_id: "les1", retry: "repeat" } });
  api.lessonView.mockResolvedValueOnce(lesson({ feed: CHECK_FEED, openCheck: { ...CHECK, submitted: {
    answer: "my older answer", thinking: "saved thinking", tap: 2 } } }));
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  expect((screen.getByLabelText("Your answer") as HTMLTextAreaElement).value).toBe("my newer answer");
  // The empty thinking field is filled from the saved answer.
  expect((screen.getByLabelText("Your thinking (optional)") as HTMLTextAreaElement).value).toBe("saved thinking");
});

it("LS0-3: a quick question's saved answer comes back in its field", async () => {
  await resumeEntry(lesson({ te2: true, probe: { probeRef: "p1", status: "open", label: "A quick question first",
                                                 question: "Name a vector the map only stretches.", teachAnyway: false,
                                                 submitted: { answer: "(1, 0), by three", tap: 3 } } }));
  expect((screen.getByLabelText("Your answer to the question") as HTMLTextAreaElement).value).toBe("(1, 0), by three");
  expect(screen.getByRole("button", { name: "3" }).getAttribute("aria-pressed")).toBe("true");
});
