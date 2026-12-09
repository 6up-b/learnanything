// Lesson steps LS2, review fix round 1 (spec_lesson_steps_background_v1 §7.2): a step the sidecar refused before writing
// anything (`lesson_busy`: another lesson step holds the vault's lesson lock; `lessons_unavailable`: the lock can't be
// opened) never loses the learner's words. They are kept in the shared recovery store as known not sent, offered with
// Send again and Discard (no Continue), never put over a newer draft in the box, and kept when the view is left, for a
// reply, a prediction, a check answer and a quick-question answer, on the lesson screen and in desk windows.
// No model is called: lesson.turn and lesson.view are fakes.
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { LessonViewDto } from "../api/dto";
import { findJargon } from "../copy/denyList";
import { LessonScreen } from "./LessonScreen";
import { LessonView, UNSENT_COPY } from "./LessonView";
import { lessonRecovery } from "./lessonRecovery";

const { api } = vi.hoisted(() => ({
  api: { lessonTurn: vi.fn(), lessonView: vi.fn(), lessonActivity: vi.fn(), readerLogActivity: vi.fn(),
         readerFigurePredict: vi.fn(), readerFigureRevise: vi.fn(), figureRequest: vi.fn(),
         lessonPendingInputs: vi.fn(), lessonInputRelease: vi.fn() }
}));
vi.mock("../api/client", () => ({ api }));
vi.mock("../render/MarkdownMath", () => ({ MarkdownMath: ({ value }: { value: string }) => <span>{value}</span> }));

afterEach(() => {
  cleanup();
  vi.resetAllMocks();
  lessonRecovery.clearAll();
});

const BUSY = { code: "lesson_busy", message: "The teacher is writing in another lesson or another LearnLoop window.",
               retryable: true, details: { lesson_id: "les1", retry: "repeat", step: { running: true, lesson_id: "les2" } } };
const UNAVAILABLE = { code: "lessons_unavailable", message: "Lessons can't be changed on this vault right now.",
                      retryable: false, details: { lesson_id: "les1", retry: "repeat" } };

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

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (error: unknown) => void;
  const promise = new Promise<T>((done, fail) => { resolve = done; reject = fail; });
  return { promise, resolve, reject };
}

async function resumed(view: LessonViewDto = lesson()) {
  api.lessonView.mockResolvedValue(view);
  const onError = vi.fn();
  await act(async () => {
    render(<LessonScreen entry={{ kind: "resume", lessonId: "les1" }} onClose={vi.fn()} onError={onError} />);
  });
  return { onError };
}

const replyBox = () => screen.getByLabelText("Reply to the teacher") as HTMLTextAreaElement;

it("a reply refused because the lesson was busy is kept as not sent, beside a newer draft typed meanwhile", async () => {
  await resumed();
  const refused = deferred<LessonViewDto>();
  api.lessonTurn.mockReturnValueOnce(refused.promise);
  fireEvent.change(replyBox(), { target: { value: "Why does it scale?" } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  // While the admission waits, the learner starts the next thing.
  fireEvent.change(replyBox(), { target: { value: "And what about rotations?" } });
  await act(async () => { refused.reject(BUSY); });
  const panel = screen.getByTestId("lesson-unsent");
  expect(panel.getAttribute("data-state")).toBe("not_sent");
  expect(panel.textContent).toContain(UNSENT_COPY.not_sent.line);
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("Why does it scale?");
  expect(replyBox().value).toBe("And what about rotations?");
  expect(screen.queryByTestId("lesson-continue")).toBeNull();
  expect(findJargon(`${UNSENT_COPY.not_sent.line} ${UNSENT_COPY.not_sent.note}`)).toEqual([]);
  expect(findJargon(`${UNSENT_COPY.not_sent_unavailable.line} ${UNSENT_COPY.not_sent_unavailable.note}`)).toEqual([]);
  // Send again sends the refused words (not the draft); accepted, they are let go and the draft stays.
  api.lessonTurn.mockResolvedValueOnce(lesson({ feed: [...lesson().feed,
    { kind: "learner", text: "Why does it scale?", checkRef: null }, { kind: "message", text: "Because…", choices: [] }] }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-send-again")); });
  expect(api.lessonTurn).toHaveBeenLastCalledWith(expect.objectContaining({ action: "reply", lessonId: "les1", text: "Why does it scale?" }));
  expect(screen.queryByTestId("lesson-unsent")).toBeNull();
  expect(replyBox().value).toBe("And what about rotations?");
});

it("busy again on Send again keeps the words; Discard lets them go", async () => {
  await resumed();
  api.lessonTurn.mockRejectedValueOnce(BUSY);
  fireEvent.change(replyBox(), { target: { value: "Why does it scale?" } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  api.lessonTurn.mockRejectedValueOnce(BUSY);
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-send-again")); });
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("not_sent");
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("Why does it scale?");
  fireEvent.click(screen.getByTestId("lesson-discard"));
  expect(lessonRecovery.get("les1")).toBeNull();
});

it("words refused after the view was left are kept, and shown when the lesson is opened again", async () => {
  await resumed();
  const refused = deferred<LessonViewDto>();
  api.lessonTurn.mockReturnValueOnce(refused.promise);
  fireEvent.change(replyBox(), { target: { value: "Why does it scale?" } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  cleanup(); // Back, while the admission waits
  await act(async () => { refused.reject(BUSY); });
  await resumed();
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("not_sent");
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("Why does it scale?");
});

it("words refused before anything was written are never counted recorded, whatever a later read shows", async () => {
  await resumed();
  api.lessonTurn.mockRejectedValueOnce(BUSY);
  fireEvent.change(replyBox(), { target: { value: "Why does it scale?" } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  // LS3: only the outbox's word on their own id could resolve them, and nothing of them reached it.
  const words = lessonRecovery.get("les1");
  expect(words?.input.requestId).toBeTruthy();
  api.lessonView.mockResolvedValueOnce(lesson({ awaitingTeacher: true, feed: [...lesson().feed,
    { kind: "learner", text: "Something another window sent.", checkRef: null }] }));
  lessonRecovery.reconcile("", "les1", [{ requestId: "req_another_window", lessonId: "les1", state: "journaled",
                                      disposition: null, resultTurnId: "lt_x" }], lessonRecovery.ticket());
  expect(lessonRecovery.get("les1")?.state).toBe("not_sent");
});

it("lessons that can't be changed say so in plain words", async () => {
  await resumed();
  api.lessonTurn.mockRejectedValueOnce(UNAVAILABLE);
  fireEvent.change(replyBox(), { target: { value: "Why does it scale?" } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  expect(screen.getByTestId("lesson-unsent").textContent).toContain(UNSENT_COPY.not_sent_unavailable.note);
});

const CHECK = { checkRef: "c1", question: "Find the eigenvalues of [[2,0],[0,3]].", form: "free" as const, choices: [] };
const CHECK_FEED = [...lesson().feed, { kind: "check" as const, checkRef: "c1", node: "n1", question: CHECK.question,
                                       form: "free" as const, choices: [], unanchored: false }];

it("a prediction refused because the lesson was busy is kept as not sent", async () => {
  await resumed(lesson({ openPrediction: { node: "n1", prompt: "What happens to (1, 0)?", choices: [] } }));
  api.lessonTurn.mockRejectedValueOnce(BUSY);
  fireEvent.change(screen.getByLabelText("Your prediction"), { target: { value: "It doubles." } });
  await act(async () => { fireEvent.click(screen.getByText("Say it")); });
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("not_sent");
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("It doubles.");
  expect(lessonRecovery.get("les1")?.input).toEqual({ action: "answer_prediction", lessonId: "les1", answer: "It doubles.",
                                                     requestId: expect.stringMatching(/^req_/) });
});

it("a check answer refused because the lesson was busy is kept as not sent", async () => {
  await resumed(lesson({ feed: CHECK_FEED, openCheck: CHECK }));
  fireEvent.click(screen.getByTestId("lesson-check-collapsed"));
  fireEvent.change(screen.getByLabelText("Your answer"), { target: { value: "2 and 3" } });
  api.lessonTurn.mockRejectedValueOnce(BUSY);
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("not_sent");
  expect(lessonRecovery.get("les1")?.input).toMatchObject({ action: "answer_check", checkRef: "c1", answer: "2 and 3" });
});

it("a quick question's answer refused because the lesson was busy is kept as not sent", async () => {
  await resumed(lesson({ te2: true, probe: { probeRef: "p1", status: "open", label: "A quick question first",
                                             question: "Name a vector it only stretches.", teachAnyway: false } }));
  fireEvent.change(screen.getByLabelText("Your answer to the question"), { target: { value: "(1, 0)" } });
  api.lessonTurn.mockRejectedValueOnce(BUSY);
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-probe-submit")); });
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("not_sent");
  expect(lessonRecovery.get("les1")?.input).toMatchObject({ action: "answer_probe", probeRef: "p1", answer: "(1, 0)" });
});

it("two desk windows of one lesson: words refused in one are shown, and kept, in both", async () => {
  api.lessonView.mockResolvedValue(lesson());
  const views: HTMLElement[] = [];
  for (let i = 0; i < 2; i += 1) {
    await act(async () => {
      views.push(render(<LessonView entry={{ kind: "resume", lessonId: "les1" }} frame="window" onError={vi.fn()} />).container);
    });
  }
  const [a, b] = views.map((container) => within(container));
  api.lessonTurn.mockRejectedValueOnce(BUSY);
  fireEvent.change(a.getByLabelText("Reply to the teacher"), { target: { value: "Why does it scale?" } });
  await act(async () => { fireEvent.click(a.getByText("Send")); });
  for (const view of [a, b]) {
    expect(view.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("not_sent");
    expect(view.getByTestId("lesson-unsent-text").textContent).toBe("Why does it scale?");
  }
});

it("LS5: a reply refused because an item file was being saved is kept as not sent, with its own words", async () => {
  await resumed();
  api.lessonTurn.mockRejectedValueOnce({
    code: "vault_unsettled", message: "One of your files is being saved; try again in a moment.", retryable: true,
    details: { lesson_id: "les1", retry: "repeat", input: null,
               files: ["subjects/linear-algebra/practice-items/pi_eig_3.yaml"] } });
  fireEvent.change(replyBox(), { target: { value: "Why does it scale?" } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  const panel = screen.getByTestId("lesson-unsent");
  expect(panel.getAttribute("data-state")).toBe("not_sent");
  expect(panel.textContent).toContain(UNSENT_COPY.not_sent_unsettled.line);
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("Why does it scale?");
  expect(screen.queryByTestId("lesson-continue")).toBeNull();
  expect(findJargon(`${UNSENT_COPY.not_sent_unsettled.line} ${UNSENT_COPY.not_sent_unsettled.note}`)).toEqual([]);
});
