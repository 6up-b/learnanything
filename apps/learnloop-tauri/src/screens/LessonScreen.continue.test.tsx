// Lesson steps in the background, LS0 (spec_lesson_steps_background_v1 §13.1): the lesson screen's pre-existing defects.
//
// LS0-1 (UX-118): no `resume` is sent without the learner's press: not when the lesson screen opens on a lesson whose
// step waits for the teacher (Today's Continue, the Lessons tab), not when a desk window restores one, not when a
// suggestion's Start finds its lesson already open. Continue is the learner's act, with words that say a second
// request may be paid for.
// LS0-2: after a step whose outcome is unknown (the local service timed out or the connection broke after the
// request left) the learner's words are offered back, never put back in the box and never sent again by themselves.
// They stay (outside the view: Back or a closed window keeps them) until the lesson shows them recorded or the
// learner discards them; nothing else is sent meanwhile; a lesson that recorded them offers Continue, not Send again;
// a question that moved on keeps them for copying only. An opening whose outcome is unknown is shown again by a desk
// window brought back, and started again only on a press. A failed read offers a model-free Read it again.
// LS0-3: a saved, ungraded answer fills its empty fields from the view's `submitted`; a field the learner typed in is
// never overwritten.
// No model is called: lesson.turn and lesson.view are fakes.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { LessonViewDto } from "../api/dto";
import { findJargon } from "../copy/denyList";
import { LessonScreen } from "./LessonScreen";
import { CONTINUE_COPY, LessonView, OPENING_UNSURE_COPY, READ_FAILED_LINE, UNSENT_COPY, outcomeUnknown } from "./LessonView";
import { lessonRecovery } from "./lessonRecovery";
import { DIRECT_HUB, WindowScope } from "./desks/lifecycle";
import { LessonDesk, type LessonsHost } from "./desks/lesson/host";
import { LessonPaper } from "./desks/lesson/LessonPaper";

const { api } = vi.hoisted(() => ({
  api: { lessonTurn: vi.fn(), lessonView: vi.fn(), lessonActivity: vi.fn(), readerLogActivity: vi.fn(),
         readerFigurePredict: vi.fn(), readerFigureRevise: vi.fn(), figureRequest: vi.fn() }
}));
vi.mock("../api/client", () => ({ api }));
vi.mock("../render/MarkdownMath", () => ({ MarkdownMath: ({ value }: { value: string }) => <span>{value}</span> }));

afterEach(() => {
  cleanup();
  vi.resetAllMocks();
  lessonRecovery.clearAll();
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

const GO_ON = lesson().feed;
const RECORDED_FEED = [...GO_ON, { kind: "learner" as const, text: "Why does it scale?", checkRef: null }];

async function unknownReply(rejection: unknown, recovery: LessonViewDto | Error = lesson()) {
  const opened_ = await opened();
  api.lessonTurn.mockRejectedValueOnce(rejection);
  if (recovery instanceof Error) api.lessonView.mockRejectedValueOnce(recovery);
  else api.lessonView.mockResolvedValueOnce(recovery);
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Why does it scale?" } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  return opened_;
}

it.each([["timed out", TIMED_OUT], ["lost contact", LOST_CONTACT]])(
  "LS0-2: a reply whose outcome is unknown (%s) is offered back, never put in the box or sent again by itself",
  async (_label, rejection) => {
    const { onError } = await unknownReply(rejection, lesson({ awaitingTeacher: false }));
    expect((screen.getByLabelText("Reply to the teacher") as HTMLTextAreaElement).value).toBe("");
    expect(screen.queryByTestId("lesson-learner-sent")).toBeNull();
    const panel = screen.getByTestId("lesson-unsent");
    expect(panel.getAttribute("data-state")).toBe("unconfirmed");
    expect(panel.textContent).toContain(UNSENT_COPY.unconfirmed.line);
    // Its words say plainly what sending again may cost: a second copy in the conversation and a second payment.
    expect(UNSENT_COPY.unconfirmed.note).toContain("second copy to the conversation");
    expect(UNSENT_COPY.unconfirmed.note).toContain("pays, a second time");
    expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("Why does it scale?");
    for (const copy of [UNSENT_COPY.checking, UNSENT_COPY.unconfirmed, UNSENT_COPY.recorded, UNSENT_COPY.moved_on]) {
      expect(findJargon(`${copy.line} ${copy.note}`)).toEqual([]);
    }
    expect(findJargon(`${UNSENT_COPY.blocked} ${UNSENT_COPY.kept}`)).toEqual([]);
    expect(onError).not.toHaveBeenCalled();
    expect(api.lessonView).toHaveBeenCalledWith({ lessonId: "les1" });
    expect(api.lessonTurn).toHaveBeenCalledTimes(2);
    api.lessonTurn.mockResolvedValueOnce(lesson({ feed: [...RECORDED_FEED, { kind: "message", text: "Because…", choices: [] }] }));
    await act(async () => { fireEvent.click(screen.getByTestId("lesson-send-again")); });
    expect(api.lessonTurn).toHaveBeenCalledTimes(3);
    expect(api.lessonTurn).toHaveBeenLastCalledWith({ action: "reply", lessonId: "les1", text: "Why does it scale?" });
    expect(screen.queryByTestId("lesson-unsent")).toBeNull();
  });

it("LS0-2: nothing is offered until the lesson has been read since the outcome became unknown", async () => {
  let read: (view: LessonViewDto) => void = () => undefined;
  await opened();
  api.lessonTurn.mockRejectedValueOnce(TIMED_OUT);
  api.lessonView.mockImplementationOnce(() => new Promise<LessonViewDto>((resolve) => { read = resolve; }));
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Why does it scale?" } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("checking");
  expect(screen.queryByTestId("lesson-send-again")).toBeNull();
  await act(async () => { read(lesson()); });
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("unconfirmed");
});

it("LS0-2 (i): while the words stand an ordinary Send cannot replace them; it is held, and the panel says why", async () => {
  await unknownReply(TIMED_OUT);
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Something else." } });
  expect((screen.getByText("Send") as HTMLButtonElement).disabled).toBe(true);
  expect(screen.getByTestId("lesson-unsent").textContent).toContain(UNSENT_COPY.blocked);
  fireEvent.click(screen.getByText("Send"));
  expect(api.lessonTurn).toHaveBeenCalledTimes(2);
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("Why does it scale?");
  expect(primaries()).toEqual(["Send again"]);
});

it("LS0-2 (ii): Send again that fails with an answered error keeps the panel and the words", async () => {
  const { onError } = await unknownReply(TIMED_OUT);
  api.lessonTurn.mockRejectedValueOnce({ code: "validation_error", message: "Something went wrong." });
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-send-again")); });
  expect(onError).toHaveBeenCalledWith("Something went wrong.");
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("unconfirmed");
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("Why does it scale?");
  // A second unknown outcome keeps them too.
  api.lessonTurn.mockRejectedValueOnce(LOST_CONTACT);
  api.lessonView.mockResolvedValueOnce(lesson());
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-send-again")); });
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("Why does it scale?");
});

it("LS0-2 (iii): the words outlive the view: Back and the lesson opened again still show them", async () => {
  await unknownReply(TIMED_OUT);
  cleanup(); // Back: the lesson screen goes away
  await resumeEntry(lesson());
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("unconfirmed");
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("Why does it scale?");
  fireEvent.click(screen.getByTestId("lesson-discard"));
  expect(screen.queryByTestId("lesson-unsent")).toBeNull();
  expect(lessonRecovery.get("les1")).toBeNull();
});

it("LS0-2: a desk window removed and brought back keeps the words too", async () => {
  api.lessonView.mockResolvedValue(lesson());
  const window_ = () => <LessonView entry={{ kind: "resume", lessonId: "les1" }} frame="window" onError={vi.fn()} />;
  await act(async () => { render(window_()); });
  api.lessonTurn.mockRejectedValueOnce(TIMED_OUT);
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Why does it scale?" } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  cleanup();
  await act(async () => { render(window_()); });
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("Why does it scale?");
  expect(api.lessonTurn).toHaveBeenCalledTimes(1);
});

it("LS0-2: Discard lets the words go, and the box keeps whatever the learner types next", async () => {
  await unknownReply(TIMED_OUT);
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Something else." } });
  fireEvent.click(screen.getByTestId("lesson-discard"));
  expect(screen.queryByTestId("lesson-unsent")).toBeNull();
  expect((screen.getByLabelText("Reply to the teacher") as HTMLTextAreaElement).value).toBe("Something else.");
  expect((screen.getByText("Send") as HTMLButtonElement).disabled).toBe(false);
  expect(api.lessonTurn).toHaveBeenCalledTimes(2);
});

it("a reply the lesson recorded and that waits for the teacher offers Continue instead of Send again", async () => {
  await unknownReply(TIMED_OUT, lesson({ feed: RECORDED_FEED, awaitingTeacher: true }));
  const panel = screen.getByTestId("lesson-unsent");
  expect(panel.getAttribute("data-state")).toBe("recorded");
  expect(panel.textContent).toContain(UNSENT_COPY.recorded.line);
  expect(screen.queryByTestId("lesson-send-again")).toBeNull();
  expect(screen.queryByTestId("lesson-continue-waiting")).toBeNull(); // one Continue: the panel's
  expect(primaries()).toEqual(["Continue"]);
  api.lessonTurn.mockResolvedValueOnce(lesson({ feed: [...RECORDED_FEED, { kind: "message", text: "Because…", choices: [] }] }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-continue")); });
  expect(api.lessonTurn).toHaveBeenLastCalledWith({ action: "resume", lessonId: "les1" });
  // The reply was sent once, never a second copy.
  expect(api.lessonTurn.mock.calls.filter(([input]) => input.action === "reply")).toHaveLength(1);
  expect(screen.queryByTestId("lesson-unsent")).toBeNull();
});

it("a reply the lesson recorded and the teacher already answered is resolved: nothing is offered", async () => {
  await unknownReply(LOST_CONTACT, lesson({ feed: [...RECORDED_FEED, { kind: "message", text: "Because…", choices: [] }] }));
  expect(screen.queryByTestId("lesson-unsent")).toBeNull();
  expect(lessonRecovery.get("les1")).toBeNull();
});

it("a prediction whose question moved on is kept for copying, never sent to the new question", async () => {
  const first = { node: "n1", prompt: "What happens to the eigenvalue?", choices: [] };
  await opened(lesson({ openPrediction: first }));
  api.lessonTurn.mockRejectedValueOnce(LOST_CONTACT);
  // The answer was not recorded, but another prediction is open now (another window, say).
  api.lessonView.mockResolvedValueOnce(lesson({ openPrediction: { node: "n2", prompt: "And the eigenvector?", choices: [] } }));
  fireEvent.change(screen.getByLabelText("Your prediction"), { target: { value: "It doubles." } });
  await act(async () => { fireEvent.click(screen.getByText("Say it")); });
  const panel = screen.getByTestId("lesson-unsent");
  expect(panel.getAttribute("data-state")).toBe("moved_on");
  expect(panel.textContent).toContain(UNSENT_COPY.moved_on.line);
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("It doubles.");
  expect(screen.queryByTestId("lesson-send-again")).toBeNull();
  expect((screen.getByLabelText("Your prediction") as HTMLInputElement).value).toBe("");
  expect(api.lessonTurn).toHaveBeenCalledTimes(2);
});

it("a prediction whose question is still open can be sent again", async () => {
  const first = { node: "n1", prompt: "What happens to the eigenvalue?", choices: [] };
  await opened(lesson({ openPrediction: first }));
  api.lessonTurn.mockRejectedValueOnce(LOST_CONTACT);
  api.lessonView.mockResolvedValueOnce(lesson({ openPrediction: first }));
  fireEvent.change(screen.getByLabelText("Your prediction"), { target: { value: "It doubles." } });
  await act(async () => { fireEvent.click(screen.getByText("Say it")); });
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("unconfirmed");
  expect(screen.getByTestId("lesson-send-again")).toBeTruthy();
});

it("a check answer whose check moved on is kept for copying; Submit on the new check is held meanwhile", async () => {
  await opened(lesson({ feed: CHECK_FEED, openCheck: CHECK }));
  fireEvent.click(screen.getByTestId("lesson-check-collapsed"));
  fireEvent.change(screen.getByLabelText("Your answer"), { target: { value: "det(A - tI) = 0" } });
  api.lessonTurn.mockRejectedValueOnce(TIMED_OUT);
  const moved = { ...CHECK, checkRef: "c2", question: "And for a 3 by 3 matrix?" };
  api.lessonView.mockResolvedValueOnce(lesson({ feed: [...CHECK_FEED, { kind: "check", checkRef: "c2", node: "n2",
    question: moved.question, form: "free", choices: [], unanchored: false }], openCheck: moved }));
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("moved_on");
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("det(A - tI) = 0");
  expect(screen.queryByTestId("lesson-send-again")).toBeNull();
  expect(api.lessonTurn).toHaveBeenCalledTimes(2);
});

// -- two views of one lesson share its input slot and its unresolved words -----------------------------------------

async function twoViews() {
  api.lessonView.mockResolvedValue(lesson());
  const views: HTMLElement[] = [];
  for (let i = 0; i < 2; i += 1) {
    await act(async () => {
      views.push(render(<LessonView entry={{ kind: "resume", lessonId: "les1" }} frame="window" onError={vi.fn()} />).container);
    });
  }
  return views.map((container) => within(container));
}

it("two views of one lesson: while A's step is in flight B cannot send; A's unknown outcome shows A's words in both", async () => {
  const [a, b] = await twoViews();
  let fail: (error: unknown) => void = () => undefined;
  api.lessonTurn.mockImplementationOnce(() => new Promise((_resolve, reject) => { fail = reject; }));
  fireEvent.change(a.getByLabelText("Reply to the teacher"), { target: { value: "Why does it scale?" } });
  await act(async () => { fireEvent.click(a.getByText("Send")); });
  fireEvent.change(b.getByLabelText("Reply to the teacher"), { target: { value: "Something else." } });
  expect((b.getByText("Send") as HTMLButtonElement).disabled).toBe(true);
  expect(b.getByTestId("lesson-held").textContent).toBe(UNSENT_COPY.elsewhere);
  fireEvent.click(b.getByText("Send"));
  expect(api.lessonTurn).toHaveBeenCalledTimes(1);
  api.lessonView.mockResolvedValue(lesson());
  await act(async () => { fail(TIMED_OUT); });
  for (const view of [a, b]) {
    expect(view.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("unconfirmed");
    expect(view.getByTestId("lesson-unsent-text").textContent).toBe("Why does it scale?");
    expect((view.getByText("Send") as HTMLButtonElement).disabled).toBe(true);
  }
  // B's own words were never sent and are still in its box; nothing overwrote A's.
  expect((b.getByLabelText("Reply to the teacher") as HTMLTextAreaElement).value).toBe("Something else.");
  expect(lessonRecovery.get("les1")?.text).toBe("Why does it scale?");
  expect(api.lessonTurn).toHaveBeenCalledTimes(1);
});

it("two views of one lesson: the words' standing is the entry's, so a view with an older read offers what the newer read showed", async () => {
  const [a, b] = await twoViews();
  api.lessonTurn.mockRejectedValueOnce(TIMED_OUT);
  // A's read after the unknown outcome shows the reply recorded and waiting; B has read nothing since.
  api.lessonView.mockResolvedValue(lesson({ feed: RECORDED_FEED, awaitingTeacher: true }));
  fireEvent.change(a.getByLabelText("Reply to the teacher"), { target: { value: "Why does it scale?" } });
  await act(async () => { fireEvent.click(a.getByText("Send")); });
  expect(api.lessonView).toHaveBeenCalledTimes(3); // two mounts, A's one recovery read
  for (const view of [a, b]) {
    expect(view.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("recorded");
    expect(view.queryByTestId("lesson-send-again")).toBeNull();
    expect(view.getByTestId("lesson-continue")).toBeTruthy();
  }
  expect(lessonRecovery.get("les1")?.judgedFrom).toEqual({ learners: 1, awaitingTeacher: true, openRef: null });
  // A view mounted later shows the same, even before its own read returns.
  api.lessonView.mockImplementationOnce(() => new Promise<LessonViewDto>(() => undefined));
  let c = within(document.body);
  await act(async () => {
    c = within(render(<LessonView entry={{ kind: "resume", lessonId: "les1" }} frame="window" onError={vi.fn()} />).container);
  });
  expect(c.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("recorded");
  expect(c.queryByTestId("lesson-send-again")).toBeNull();
  // Continue from B, which never read the lesson again, asks the teacher once.
  api.lessonTurn.mockResolvedValueOnce(lesson({ feed: [...RECORDED_FEED, { kind: "message", text: "Because…", choices: [] }] }));
  await act(async () => { fireEvent.click(b.getByTestId("lesson-continue")); });
  expect(api.lessonTurn).toHaveBeenLastCalledWith({ action: "resume", lessonId: "les1", frame: "window" });
  expect(api.lessonTurn.mock.calls.filter(([input]) => input.action === "reply")).toHaveLength(1);
  expect(lessonRecovery.get("les1")).toBeNull();
});

it("two views of one lesson: a prediction whose question moved on is withheld in the view that still shows the old one", async () => {
  const first = { node: "n1", prompt: "What happens to the eigenvalue?", choices: [] };
  api.lessonView.mockResolvedValue(lesson({ openPrediction: first }));
  const views: HTMLElement[] = [];
  for (let i = 0; i < 2; i += 1) {
    await act(async () => {
      views.push(render(<LessonView entry={{ kind: "resume", lessonId: "les1" }} frame="window" onError={vi.fn()} />).container);
    });
  }
  const [a, b] = views.map((container) => within(container));
  api.lessonTurn.mockRejectedValueOnce(LOST_CONTACT);
  api.lessonView.mockResolvedValue(lesson({ openPrediction: { node: "n2", prompt: "And the eigenvector?", choices: [] } }));
  fireEvent.change(a.getByLabelText("Your prediction"), { target: { value: "It doubles." } });
  await act(async () => { fireEvent.click(a.getByText("Say it")); });
  // B still shows the first prediction, yet offers no Send again: the entry was judged moved on.
  expect(b.getByLabelText("Your prediction")).toBeTruthy();
  expect(b.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("moved_on");
  expect(b.queryByTestId("lesson-send-again")).toBeNull();
  expect(api.lessonTurn).toHaveBeenCalledTimes(1);
});

// -- read-only (lessons off) keeps the words and Discard -------------------------------------------------------------

it("with lessons off unresolved words stay visible with Discard; only Send again and Continue are withheld, and it says why", async () => {
  lessonRecovery.unresolved({ lessonId: "les1", input: { action: "reply", lessonId: "les1", text: "Why does it scale?" },
                              text: "Why does it scale?", kind: "reply", ref: null, learnersBefore: 1 });
  await resumeEntry(lesson(), { kind: "resume", lessonId: "les1", readOnly: true });
  const panel = screen.getByTestId("lesson-unsent");
  expect(panel.getAttribute("data-state")).toBe("unconfirmed");
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("Why does it scale?");
  expect(panel.textContent).toContain(UNSENT_COPY.lessonsOff);
  expect(findJargon(UNSENT_COPY.lessonsOff)).toEqual([]);
  expect(screen.queryByTestId("lesson-send-again")).toBeNull();
  expect(screen.queryByTestId("lesson-continue")).toBeNull();
  fireEvent.click(screen.getByTestId("lesson-discard"));
  expect(screen.queryByTestId("lesson-unsent")).toBeNull();
  expect(lessonRecovery.get("les1")).toBeNull();
  expect(api.lessonTurn).not.toHaveBeenCalled();
});

// -- an opening whose outcome is unknown, in a desk window ---------------------------------------------------------

function deskPaper() {
  const desk = new LessonDesk({ list: async () => ({ lessons: [] }) }, () => undefined);
  const key = desk.open("w", { kind: "open", entry: "learning_object", learningObjectIds: ["lo_eigen"] });
  const host = { desk, onError: vi.fn(), openLesson: vi.fn() } as LessonsHost;
  const paper = () => (
    <WindowScope lifecycle={{ windowId: "w", state: "active" }} hub={DIRECT_HUB}>
      <LessonPaper host={host} itemKey={key} lessonId={null} entry={desk.entryFor(key)!} additions={null} hasAdditions={false} />
    </WindowScope>
  );
  return { desk, key, paper };
}

it("an opening whose outcome is unknown is shown again when its window comes back, and sent again only on a press", async () => {
  const { paper } = deskPaper();
  api.lessonTurn.mockRejectedValueOnce(TIMED_OUT);
  const first = render(paper());
  await waitFor(() => expect(screen.getByTestId("lesson-opening-unsure")).toBeTruthy());
  expect(screen.getByTestId("lesson-opening-unsure").textContent).toContain(OPENING_UNSURE_COPY.note);
  expect(findJargon(`${OPENING_UNSURE_COPY.line} ${OPENING_UNSURE_COPY.note}`)).toEqual([]);
  expect(api.lessonTurn).toHaveBeenCalledTimes(1);
  first.unmount(); // the desk window closed
  render(paper()); // undo brings it back
  await waitFor(() => expect(screen.getByTestId("lesson-opening-unsure")).toBeTruthy());
  expect(api.lessonTurn).toHaveBeenCalledTimes(1);
  api.lessonTurn.mockResolvedValueOnce(lesson({ lessonId: "les_new" }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-start-again")); });
  expect(api.lessonTurn).toHaveBeenCalledTimes(2);
  expect(screen.queryByTestId("lesson-opening-unsure")).toBeNull();
});

it("an opening that failed outright stays failed when its window comes back; Try again is the press that resends", async () => {
  const { paper } = deskPaper();
  api.lessonTurn.mockRejectedValueOnce({ code: "plan_unavailable", message: "The teacher isn't available right now." });
  const first = render(paper());
  await waitFor(() => expect(screen.getByTestId("lesson-retry")).toBeTruthy());
  first.unmount();
  render(paper());
  await waitFor(() => expect(screen.getByTestId("lesson-retry")).toBeTruthy());
  expect(api.lessonTurn).toHaveBeenCalledTimes(1);
  api.lessonTurn.mockResolvedValueOnce(lesson({ lessonId: "les_new" }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-retry")); });
  expect(api.lessonTurn).toHaveBeenCalledTimes(2);
});

// -- lessons off on a restored desk lesson (UX-112) ------------------------------------------------------------------

it("with lessons off a desk's restored lesson is read-only: no Continue or Stop, the model-free Close", async () => {
  api.lessonView.mockResolvedValue(lesson({ awaitingTeacher: true }));
  const desk = new LessonDesk({ list: async () => ({ lessons: [] }) }, () => undefined);
  const host = { desk, lessonsOff: true, onError: vi.fn(), openLesson: vi.fn() } as LessonsHost;
  await act(async () => {
    render(
      <WindowScope lifecycle={{ windowId: "w", state: "active" }} hub={DIRECT_HUB}>
        <LessonPaper host={host} itemKey="lesson:les1" lessonId="les1" entry={{ kind: "resume", lessonId: "les1" }}
                     additions={null} hasAdditions={false} />
      </WindowScope>,
    );
  });
  expect(screen.queryByTestId("lesson-continue")).toBeNull();
  expect(screen.queryByText("Stop the lesson")).toBeNull();
  expect(screen.queryByLabelText("Reply to the teacher")).toBeNull();
  api.lessonTurn.mockResolvedValueOnce(lesson({ closed: true, closeReason: "learner_stop" }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-close-it")); });
  expect(api.lessonTurn).toHaveBeenCalledTimes(1);
  expect(api.lessonTurn).toHaveBeenCalledWith({ action: "close", lessonId: "les1", frame: "window" });
});

// -- a failed read -------------------------------------------------------------------------------------------------

it("a failed first read offers Read it again (model-free), which then reaches the waiting step's Continue", async () => {
  api.lessonView.mockRejectedValueOnce({ code: "sidecar_unavailable", message: "LearnLoop's local service is unavailable." });
  await act(async () => {
    render(<LessonScreen entry={{ kind: "resume", lessonId: "les1" }} onClose={vi.fn()} onError={vi.fn()} />);
  });
  expect(screen.getByTestId("lesson-read-failed").textContent).toContain(READ_FAILED_LINE);
  api.lessonView.mockResolvedValueOnce(lesson({ awaitingTeacher: true }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-read-again")); });
  expect(api.lessonView).toHaveBeenCalledTimes(2);
  expect(api.lessonTurn).not.toHaveBeenCalled();
  expect(screen.queryByTestId("lesson-read-failed")).toBeNull();
  expect(screen.getByTestId("lesson-continue")).toBeTruthy();
});

it("a failed recovery read keeps the words visible and offers Read it again; the read then decides what is offered", async () => {
  await unknownReply(TIMED_OUT, new Error("read failed"));
  expect(screen.getByTestId("lesson-read-failed")).toBeTruthy();
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("checking");
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("Why does it scale?");
  api.lessonView.mockResolvedValueOnce(lesson({ feed: RECORDED_FEED, awaitingTeacher: true }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-read-again")); });
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("recorded");
  expect(screen.getByTestId("lesson-continue")).toBeTruthy();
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
