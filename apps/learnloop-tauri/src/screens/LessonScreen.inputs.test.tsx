// Lesson steps LS3 (spec_lesson_steps_background_v1 §5, §13.5): the lesson screen's words, by the lesson outbox.
//
// Every step carries a request id minted before it is sent (a reply its revision, a prediction the turn that posed it,
// Teach it anyway the question being prepared). What becomes of the words is read from the outbox by that id, never
// guessed from the feed: held by the lesson (journaled, done, settled), they are done with; pending (never used, or
// never received), Send sends the same id; returned (newer output, a question that moved on, a closed lesson), the words
// stay with the refusal's line, never over a newer draft, and Send sends a new id replacing them, bound to the lesson as
// it is now; nothing sends them by itself. LS3-7's half here: words the outbox keeps come back after LearnLoop restarts
// (the app's store is empty then), rendering them never lets them go, and only Discard (or a recorded replacement)
// does. No model is called: lesson.turn, lesson.view and the outbox reads are fakes.
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { LessonInputDto, LessonPendingInputDto, LessonViewDto } from "../api/dto";
import { findJargon } from "../copy/denyList";
import { LessonScreen } from "./LessonScreen";
import { LessonView, UNSENT_COPY } from "./LessonView";
import { lessonRecovery, newRequestId } from "./lessonRecovery";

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

function lesson(overrides: Partial<LessonViewDto> = {}): LessonViewDto {
  return {
    version: 1, lessonId: "les1", goal: "Eigenvalues", learningObjectIds: ["lo_eigen"], closed: false,
    closeReason: null, revision: 7,
    feed: [{ kind: "message", text: "Here is the map.", choices: [] }],
    plan: [{ id: "n1", statement: "An eigenvalue scales its eigenvector.", position: "current" }],
    openCheck: null, openPrediction: null, quickCheck: { learningObjectIds: ["lo_eigen"] },
    inspector: { doctrine: "teacher_doctrine_v1", route: "chatgpt_medium", model: "m", forecasts: [] },
    ...overrides,
  };
}

const TIMED_OUT = { code: "sidecar_timeout", message: "LearnLoop's local service did not answer in time.",
                    details: { method: "lesson.turn", outcome: "unknown" } };

function known(requestId: string, state: LessonInputDto["state"], disposition: string | null = null): LessonInputDto {
  return { requestId, lessonId: "les1", state, disposition, resultTurnId: state && state !== "returned" ? "lt_1" : null };
}

function row(overrides: Partial<LessonPendingInputDto>): LessonPendingInputDto {
  return { requestId: "req_kept", lessonId: "les1", state: "returned", disposition: "stale_revision", resultTurnId: null,
           action: "reply", ref: {}, basedOnSeq: 3, replaces: null, payload: { text: "My kept words." },
           createdAt: "2026-12-08T09:00:00Z", lessonExists: true, running: false, ...overrides };
}

function outbox(inputs: LessonPendingInputDto[] = [], states: LessonInputDto[] = []) {
  api.lessonPendingInputs.mockImplementation(async ({ requestIds }: { requestIds?: string[] }) => ({
    inputs, known: (requestIds ?? []).map((id) => states.find((entry) => entry.requestId === id) ?? known(id, null)),
  }));
}

async function resumed(view: LessonViewDto = lesson(), readOnly = false) {
  api.lessonView.mockResolvedValue(view);
  const onError = vi.fn();
  await act(async () => {
    render(<LessonScreen entry={{ kind: "resume", lessonId: "les1", ...(readOnly ? { readOnly } : {}) }}
                         onClose={vi.fn()} onError={onError} />);
  });
  return { onError };
}

const replyBox = () => screen.getByLabelText("Reply to the teacher") as HTMLTextAreaElement;
const lastTurn = () => api.lessonTurn.mock.calls[api.lessonTurn.mock.calls.length - 1]?.[0] as Record<string, unknown>;

async function sendReply(text: string) {
  fireEvent.change(replyBox(), { target: { value: text } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
}

// -- every step carries its request id and its exact binding -------------------------------------------------------

it("a reply carries a new request id and the revision the screen showed; the next reply a new id", async () => {
  outbox();
  await resumed();
  api.lessonTurn.mockResolvedValue(lesson({ revision: 9, input: known("x", "journaled") }));
  await sendReply("Why does it scale?");
  const first = lastTurn();
  expect(first).toMatchObject({ action: "reply", lessonId: "les1", text: "Why does it scale?", basedOnSeq: 7 });
  expect(String(first.requestId)).toMatch(/^req_[0-9A-Z]{26}$/);
  await sendReply("And then?");
  expect(lastTurn()).toMatchObject({ basedOnSeq: 9 });
  expect(lastTurn().requestId).not.toBe(first.requestId);
});

it("a prediction names the turn that posed it, and Teach it anyway the question being prepared", async () => {
  outbox();
  await resumed(lesson({ openPrediction: { node: "n1", prompt: "What happens to (1, 0)?", choices: [],
                                           predictionRef: "lt_pose_1" } }));
  api.lessonTurn.mockResolvedValueOnce(lesson());
  fireEvent.change(screen.getByLabelText("Your prediction"), { target: { value: "It doubles." } });
  await act(async () => { fireEvent.click(screen.getByText("Say it")); });
  expect(lastTurn()).toMatchObject({ action: "answer_prediction", answer: "It doubles.", predictionRef: "lt_pose_1" });
  cleanup();
  await resumed(lesson({ te2: true, probe: { probeRef: "p7", status: "preparing", label: "Preparing a question on this…",
                                             teachAnyway: true } }));
  api.lessonTurn.mockResolvedValueOnce(lesson());
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-teach-anyway")); });
  expect(lastTurn()).toMatchObject({ action: "teach_anyway", probeRef: "p7" });
  expect(String(lastTurn().requestId)).toMatch(/^req_/);
});

it("request ids are ULIDs, distinct per input", () => {
  const ids = new Set(Array.from({ length: 50 }, () => newRequestId()));
  expect(ids.size).toBe(50);
  for (const id of ids) expect(id).toMatch(/^req_[0-9A-HJKMNP-TV-Z]{26}$/);
});

// -- an unknown outcome: the outbox decides, by id ------------------------------------------------------------------

it("an unknown outcome the outbox never received is pending: Send again sends the same id, once, on the press", async () => {
  outbox();
  const { onError } = await resumed();
  api.lessonTurn.mockRejectedValueOnce(TIMED_OUT);
  await sendReply("Why does it scale?");
  const sent = lastTurn();
  expect(replyBox().value).toBe("");
  const panel = screen.getByTestId("lesson-unsent");
  expect(panel.getAttribute("data-state")).toBe("pending");
  expect(panel.textContent).toContain(UNSENT_COPY.pending.line);
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("Why does it scale?");
  expect(api.lessonPendingInputs).toHaveBeenLastCalledWith({ lessonId: "les1", requestIds: [sent.requestId] });
  expect(onError).not.toHaveBeenCalled();
  expect(api.lessonTurn).toHaveBeenCalledTimes(1);
  api.lessonTurn.mockResolvedValueOnce(lesson({ input: known(String(sent.requestId), "journaled") }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-send-again")); });
  expect(api.lessonTurn).toHaveBeenCalledTimes(2);
  expect(lastTurn()).toEqual(sent);
  expect(screen.queryByTestId("lesson-unsent")).toBeNull();
});

it("an unknown outcome the lesson holds is done with: nothing is offered but the lesson's own Continue", async () => {
  let id = "";
  api.lessonPendingInputs.mockImplementation(async ({ requestIds }: { requestIds?: string[] }) => {
    id = requestIds?.[0] ?? id;
    return { inputs: [], known: (requestIds ?? []).map((rid) => known(rid, "journaled")) };
  });
  await resumed();
  api.lessonTurn.mockRejectedValueOnce(TIMED_OUT);
  api.lessonView.mockResolvedValue(lesson({ awaitingTeacher: true }));
  await sendReply("Why does it scale?");
  expect(id).toBe(lastTurn().requestId);
  expect(screen.queryByTestId("lesson-unsent")).toBeNull();
  expect(lessonRecovery.get("les1")).toBeNull();
  expect(screen.getByTestId("lesson-continue-waiting")).toBeTruthy();
  expect(api.lessonTurn).toHaveBeenCalledTimes(1);
});

it("nothing is offered until the outbox has been read for the words' id", async () => {
  let answer: (value: unknown) => void = () => undefined;
  api.lessonPendingInputs.mockImplementationOnce(async () => ({ inputs: [], known: [] }));
  await resumed();
  api.lessonPendingInputs.mockImplementationOnce(() => new Promise((resolve) => { answer = resolve; }));
  api.lessonTurn.mockRejectedValueOnce(TIMED_OUT);
  await sendReply("Why does it scale?");
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("checking");
  expect(screen.queryByTestId("lesson-send-again")).toBeNull();
  const id = String(lastTurn().requestId);
  await act(async () => { answer({ inputs: [], known: [known(id, "pending")] }); });
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("pending");
});

it("an answer the outbox returned because its question moved on is kept for copying, never sent to the new one", async () => {
  await resumed(lesson({ openPrediction: { node: "n1", prompt: "What happens to (1, 0)?", choices: [],
                                           predictionRef: "lt_p1" } }));
  api.lessonTurn.mockRejectedValueOnce(TIMED_OUT);
  api.lessonPendingInputs.mockImplementation(async ({ requestIds }: { requestIds?: string[] }) => ({
    inputs: [], known: (requestIds ?? []).map((rid) => known(rid, "returned", "stale_prediction")) }));
  fireEvent.change(screen.getByLabelText("Your prediction"), { target: { value: "It doubles." } });
  await act(async () => { fireEvent.click(screen.getByText("Say it")); });
  const panel = screen.getByTestId("lesson-unsent");
  expect(panel.getAttribute("data-state")).toBe("returned");
  expect(panel.textContent).toContain(UNSENT_COPY.moved_on.line);
  expect(screen.queryByTestId("lesson-send-again")).toBeNull();
  expect(api.lessonTurn).toHaveBeenCalledTimes(1);
});

// -- an answered refusal: returned words stay, never over a newer draft ----------------------------------------------

it("a reply returned for newer output keeps its words beside a newer draft; Send again is a new id replacing them", async () => {
  outbox();
  await resumed();
  let refuse: (error: unknown) => void = () => undefined;
  api.lessonTurn.mockImplementationOnce(() => new Promise((_resolve, reject) => { refuse = reject; }));
  await sendReply("About the first part…");
  const old = lastTurn();
  fireEvent.change(replyBox(), { target: { value: "a newer draft" } });
  api.lessonView.mockResolvedValue(lesson({ revision: 12, feed: [...lesson().feed,
    { kind: "message", text: "Something new.", choices: [] }] }));
  api.lessonTurn.mockResolvedValueOnce(lesson({ revision: 14 }));
  await act(async () => {
    refuse({ code: "stale_revision", message: "The teacher said something new. Read it, then send your message again.",
             details: { lesson_id: "les1", request_id: old.requestId, input: "returned", disposition: "stale_revision" } });
  });
  expect(replyBox().value).toBe("a newer draft");
  const panel = screen.getByTestId("lesson-unsent");
  expect(panel.getAttribute("data-state")).toBe("returned");
  expect(panel.textContent).toContain(UNSENT_COPY.stale_revision.line);
  expect(panel.textContent).toContain(UNSENT_COPY.stale_revision.note);
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("About the first part…");
  expect(api.lessonInputRelease).not.toHaveBeenCalled(); // shown is not let go
  // The screen read the lesson again, so the new output is shown; Send again is a new input, based on what is shown
  // now, that replaces the old one.
  expect(screen.getByText("Something new.")).toBeTruthy();
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-send-again")); });
  const again = lastTurn();
  expect(again.requestId).not.toBe(old.requestId);
  expect(again).toMatchObject({ action: "reply", text: "About the first part…", replaces: old.requestId,
                                basedOnSeq: 12 });
  expect(replyBox().value).toBe("a newer draft");
});

it("returned and pending words come back after LearnLoop restarts, and only Discard lets them go", async () => {
  // A restart: the app's store is empty; the outbox kept the words.
  outbox([row({})]);
  await resumed();
  const panel = screen.getByTestId("lesson-unsent");
  expect(panel.getAttribute("data-state")).toBe("returned");
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("My kept words.");
  expect(panel.textContent).toContain(UNSENT_COPY.kept);
  expect(api.lessonPendingInputs).toHaveBeenCalledWith({ lessonId: "les1", requestIds: [] });
  // Shown, read again, the screen left and opened again: nothing lets them go.
  cleanup();
  await resumed();
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("My kept words.");
  expect(api.lessonInputRelease).not.toHaveBeenCalled();
  api.lessonInputRelease.mockResolvedValueOnce({ requestId: "req_kept", released: true, state: "returned" });
  outbox([]); // the outbox no longer lists the discarded words
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-discard")); });
  expect(api.lessonInputRelease).toHaveBeenCalledWith({ requestId: "req_kept" });
  expect(screen.queryByTestId("lesson-unsent")).toBeNull();
});

it("a Discard the outbox could not take keeps the words and says why", async () => {
  outbox([row({})]);
  const { onError } = await resumed();
  api.lessonInputRelease.mockRejectedValueOnce({ code: "lesson_busy", message: "The teacher is writing in another lesson." });
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-discard")); });
  expect(onError).toHaveBeenCalledWith("The teacher is writing in another lesson.");
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("My kept words.");
});

it("a pending reply found after a restart is sent again under its own id", async () => {
  outbox([row({ requestId: "req_orphan", state: "pending", disposition: null, payload: { text: "Never arrived." },
                basedOnSeq: 7 })]);
  await resumed();
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("pending");
  api.lessonTurn.mockResolvedValueOnce(lesson({ input: known("req_orphan", "journaled") }));
  outbox([]);
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-send-again")); });
  expect(lastTurn()).toMatchObject({ action: "reply", lessonId: "les1", text: "Never arrived.", requestId: "req_orphan",
                                     basedOnSeq: 7 });
  expect(screen.queryByTestId("lesson-unsent")).toBeNull();
});

it("LS5: a pending reply whose retry meets a file being saved stays pending, and Discard lets the outbox row go", async () => {
  outbox([row({ requestId: "req_orphan", state: "pending", disposition: null, payload: { text: "Never arrived." },
                basedOnSeq: 7 })]);
  const { onError } = await resumed();
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("pending");
  api.lessonTurn.mockRejectedValueOnce({
    code: "vault_unsettled", message: "One of your files is being saved; try again in a moment.", retryable: true,
    details: { lesson_id: "les1", retry: "repeat", request_id: "req_orphan", input: "pending" } });
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-send-again")); });
  expect(lastTurn()).toMatchObject({ requestId: "req_orphan" });
  expect(onError).toHaveBeenCalledWith("One of your files is being saved; try again in a moment.");
  // Still the outbox's pending input, not words "never sent": its Discard asks the outbox to let them go.
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("pending");
  api.lessonInputRelease.mockResolvedValueOnce({ released: true });
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-discard")); });
  expect(api.lessonInputRelease).toHaveBeenCalledWith({ requestId: "req_orphan" });
});

const CHECK = { checkRef: "c1", question: "For a 2 by 2 matrix A, what equation gives its eigenvalues?",
                form: "free" as const, choices: [] };
const CHECK_FEED = [...lesson().feed, { kind: "check" as const, checkRef: "c1", node: "n1", question: CHECK.question,
                                       form: "free" as const, choices: [], unanchored: false }];

it("a saved, ungraded answer found after a restart stays in its field, and Submit sends it under the same id", async () => {
  outbox([row({ requestId: "req_saved", state: "pending", disposition: null, action: "answer_check",
                ref: { checkRef: "c1" }, payload: { answer: "det(A - tI) = 0" } })]);
  await resumed(lesson({ feed: CHECK_FEED, openCheck: { ...CHECK, submitted: { answer: "det(A - tI) = 0" } } }));
  expect(screen.queryByTestId("lesson-unsent")).toBeNull();
  fireEvent.click(screen.getByTestId("lesson-check-collapsed"));
  api.lessonTurn.mockResolvedValueOnce(lesson({ input: known("req_saved", "journaled") }));
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  expect(lastTurn()).toMatchObject({ action: "answer_check", checkRef: "c1", answer: "det(A - tI) = 0",
                                     requestId: "req_saved" });
});

it("a check answer whose grading failed is sent again under its id; edited words are a new id replacing it", async () => {
  outbox();
  await resumed(lesson({ feed: CHECK_FEED, openCheck: CHECK }));
  fireEvent.click(screen.getByTestId("lesson-check-collapsed"));
  fireEvent.change(screen.getByLabelText("Your answer"), { target: { value: "det(A - tI) = 0" } });
  const grading = { code: "grading_unavailable", message: "Couldn’t check your answer. Select Submit answer again.",
                    details: { lesson_id: "les1", input: "pending" } };
  api.lessonTurn.mockRejectedValueOnce(grading);
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  const first = lastTurn();
  api.lessonTurn.mockRejectedValueOnce(grading);
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  expect(lastTurn().requestId).toBe(first.requestId);
  fireEvent.change(screen.getByLabelText("Your answer"), { target: { value: "the characteristic polynomial's roots" } });
  api.lessonTurn.mockResolvedValueOnce(lesson());
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  expect(lastTurn().requestId).not.toBe(first.requestId);
  expect(lastTurn()).toMatchObject({ replaces: first.requestId, answer: "the characteristic polynomial's roots" });
});

// -- two views, lessons off, the copy --------------------------------------------------------------------------------

it("two views of one lesson show the same standing, read once from the outbox for the words' id", async () => {
  outbox();
  api.lessonView.mockResolvedValue(lesson());
  const views: HTMLElement[] = [];
  for (let i = 0; i < 2; i += 1) {
    await act(async () => {
      views.push(render(<LessonView entry={{ kind: "resume", lessonId: "les1" }} frame="window" onError={vi.fn()} />).container);
    });
  }
  const [a, b] = views.map((container) => within(container));
  api.lessonTurn.mockRejectedValueOnce(TIMED_OUT);
  fireEvent.change(a.getByLabelText("Reply to the teacher"), { target: { value: "Why does it scale?" } });
  await act(async () => { fireEvent.click(a.getByText("Send")); });
  for (const view of [a, b]) {
    expect(view.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("pending");
    expect((view.getByText("Send") as HTMLButtonElement).disabled).toBe(true);
  }
  api.lessonTurn.mockResolvedValueOnce(lesson({ input: known(String(lastTurn().requestId), "journaled") }));
  await act(async () => { fireEvent.click(b.getByTestId("lesson-send-again")); });
  expect(a.queryByTestId("lesson-unsent")).toBeNull();
  expect(b.queryByTestId("lesson-unsent")).toBeNull();
});

it("with lessons off kept words stay visible with Discard; Send again is withheld, and it says why", async () => {
  outbox([row({ state: "pending", disposition: null })]);
  await resumed(lesson(), true);
  const panel = screen.getByTestId("lesson-unsent");
  expect(panel.textContent).toContain(UNSENT_COPY.lessonsOff);
  expect(screen.queryByTestId("lesson-send-again")).toBeNull();
  expect(api.lessonTurn).not.toHaveBeenCalled();
});

it("the panel's words name no internal machinery", () => {
  for (const copy of [UNSENT_COPY.checking, UNSENT_COPY.pending, UNSENT_COPY.stale_revision, UNSENT_COPY.lesson_closed,
                      UNSENT_COPY.probe_open, UNSENT_COPY.returned, UNSENT_COPY.moved_on]) {
    expect(findJargon(`${copy.line} ${copy.note}`)).toEqual([]);
  }
  expect(findJargon(`${UNSENT_COPY.kept} ${UNSENT_COPY.keptHere}`)).toEqual([]);
});
