// Lesson steps LS3, the review's fix round (spec_lesson_steps_background_v1 §5.5): the screen and the lesson outbox.
//
// A request id is reused only for an identical input (answer, thinking, confidence, lesson); any change is a new id
// that replaces it. Restoration after a restart matches the whole saved submission. The outbox is read until the
// words' id resolves (a step still working on it is asked again; a failed read is retried); after each resolution the
// lesson's next unsent words are fetched. Unsent words and reservations belong to a vault: a copy of the vault with the
// same lesson ids never shows them, and an answer that arrives after a vault switch is filed under the vault it was
// asked in. Today lists an opening that never opened, sent again under its own id, or discarded.
// No model is called: lesson.turn, lesson.view and the outbox are fakes.
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { LessonInputDto, LessonPendingInputDto, LessonViewDto } from "../api/dto";
import { LessonScreen } from "./LessonScreen";
import { PROBE_POLL_MS, pendingKey } from "./LessonView";
import { lessonRecovery } from "./lessonRecovery";
import { ContinueLessonCard, openingLine, reopening } from "./today/ContinueLessonCard";

const { api } = vi.hoisted(() => ({
  api: { lessonTurn: vi.fn(), lessonView: vi.fn(), lessonActivity: vi.fn(), readerLogActivity: vi.fn(),
         readerFigurePredict: vi.fn(), readerFigureRevise: vi.fn(), figureRequest: vi.fn(),
         lessonPendingInputs: vi.fn(), lessonInputRelease: vi.fn(), lessonOpenLessons: vi.fn() }
}));
vi.mock("../api/client", () => ({ api }));
vi.mock("../render/MarkdownMath", () => ({ MarkdownMath: ({ value }: { value: string }) => <span>{value}</span> }));

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.resetAllMocks();
  lessonRecovery.clearAll();
});

const CHECK = { checkRef: "c1", question: "For a 2 by 2 matrix A, what equation gives its eigenvalues?",
                form: "free" as const, choices: [] };

function lesson(overrides: Partial<LessonViewDto> = {}): LessonViewDto {
  return {
    version: 1, lessonId: "les1", goal: "Eigenvalues", learningObjectIds: ["lo_eigen"], closed: false,
    closeReason: null, revision: 7,
    feed: [{ kind: "message", text: "Here is the map.", choices: [] },
           { kind: "check", checkRef: "c1", node: "n1", question: CHECK.question, form: "free", choices: [],
             unanchored: false }],
    plan: [], openCheck: null, openPrediction: null, quickCheck: { learningObjectIds: ["lo_eigen"] },
    inspector: { doctrine: "d", route: "r", model: "m", forecasts: [] }, ...overrides,
  };
}

function known(requestId: string, state: LessonInputDto["state"]): LessonInputDto {
  return { requestId, lessonId: "les1", state, disposition: null, resultTurnId: null };
}

function row(overrides: Partial<LessonPendingInputDto>): LessonPendingInputDto {
  return { requestId: "req_kept", lessonId: "les1", state: "pending", disposition: null, resultTurnId: null,
           action: "reply", ref: {}, basedOnSeq: 3, replaces: null, payload: { text: "Kept words." },
           createdAt: "2026-12-08T09:00:00Z", lessonExists: true, running: false, ...overrides };
}

async function resumed(view: LessonViewDto = lesson()) {
  api.lessonView.mockResolvedValue(view);
  const onError = vi.fn();
  await act(async () => {
    render(<LessonScreen entry={{ kind: "resume", lessonId: "les1" }} onClose={vi.fn()} onError={onError} />);
  });
  return { onError };
}

const lastTurn = () => api.lessonTurn.mock.calls[api.lessonTurn.mock.calls.length - 1]?.[0] as Record<string, unknown>;
const TIMED_OUT = { code: "sidecar_timeout", message: "No answer in time.", details: { outcome: "unknown" } };
const GRADING = { code: "grading_unavailable", message: "Couldn’t check your answer.",
                  details: { lesson_id: "les1", input: "pending" } };

// -- 5: reuse only an identical input ------------------------------------------------------------------------------

it("after a failed grading, other thinking or another confidence is a new id replacing the old; the same input reuses it", async () => {
  api.lessonPendingInputs.mockResolvedValue({ inputs: [], known: [] });
  await resumed(lesson({ openCheck: CHECK }));
  fireEvent.click(screen.getByTestId("lesson-check-collapsed"));
  fireEvent.change(screen.getByLabelText("Your answer"), { target: { value: "det(A - tI) = 0" } });
  fireEvent.change(screen.getByLabelText("Your thinking (optional)"), { target: { value: "first idea" } });
  api.lessonTurn.mockRejectedValue(GRADING);
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  const first = lastTurn();
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  expect(lastTurn().requestId).toBe(first.requestId);
  fireEvent.change(screen.getByLabelText("Your thinking (optional)"), { target: { value: "a different proof" } });
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  const second = lastTurn();
  expect(second.requestId).not.toBe(first.requestId);
  expect(second).toMatchObject({ replaces: first.requestId, thinking: "a different proof" });
  fireEvent.click(screen.getByRole("button", { name: "4" }));
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  expect(lastTurn().requestId).not.toBe(second.requestId);
  expect(lastTurn()).toMatchObject({ replaces: second.requestId, tap: 4 });
});

it("a pending answer's id is remembered per vault and lesson, never shared by the same question elsewhere", () => {
  expect(pendingKey("A", "les1", "check", "c1")).not.toBe(pendingKey("A", "les2", "check", "c1"));
  expect(pendingKey("A", "les1", "check", "c1")).not.toBe(pendingKey("B", "les1", "check", "c1"));
});

it("restoration matches the whole saved submission: a saved answer with other thinking is shown, not hidden", async () => {
  api.lessonPendingInputs.mockResolvedValue({ inputs: [row({
    requestId: "req_saved", action: "answer_check", ref: { checkRef: "c1" },
    payload: { answer: "det(A - tI) = 0", thinking: "an older proof" } })], known: [] });
  await resumed(lesson({ openCheck: { ...CHECK, submitted: { answer: "det(A - tI) = 0", thinking: "the saved proof" } } }));
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("pending");
});

// -- 6: reconciliation until resolved -------------------------------------------------------------------------------

it("a request a step is still working on is asked about again until it resolves", async () => {
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  let calls = 0;
  api.lessonPendingInputs.mockImplementation(async ({ requestIds }: { requestIds?: string[] }) => {
    const id = requestIds?.[0];
    if (!id) return { inputs: [], known: [] };
    calls += 1;
    if (calls === 1) return { inputs: [row({ requestId: id, running: true })], known: [known(id, "pending")] };
    return { inputs: [], known: [known(id, "journaled")] };
  });
  await resumed();
  api.lessonTurn.mockRejectedValueOnce(TIMED_OUT);
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Why?" } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  expect(screen.getByTestId("lesson-unsent").getAttribute("data-state")).toBe("checking");
  await act(async () => { await vi.advanceTimersByTimeAsync(PROBE_POLL_MS + 10); });
  expect(calls).toBe(2);
  expect(screen.queryByTestId("lesson-unsent")).toBeNull();
  expect((screen.getByText("Send") as HTMLButtonElement).disabled).toBe(true); // empty box, nothing held
});

it("a failed first outbox read is tried again, and the kept words then appear", async () => {
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  api.lessonPendingInputs.mockRejectedValueOnce({ code: "sidecar_unavailable", message: "x" })
    .mockResolvedValue({ inputs: [row({})], known: [] });
  await resumed();
  expect(screen.queryByTestId("lesson-unsent")).toBeNull();
  await act(async () => { await vi.advanceTimersByTimeAsync(PROBE_POLL_MS + 10); });
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("Kept words.");
});

it("after one kept input is resolved the next one is fetched and shown", async () => {
  const rows = [row({ requestId: "req_one", payload: { text: "First words." } }),
                row({ requestId: "req_two", payload: { text: "Second words." } })];
  api.lessonPendingInputs.mockImplementation(async () => ({ inputs: [...rows], known: [] }));
  await resumed();
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("First words.");
  api.lessonInputRelease.mockImplementationOnce(async () => { rows.shift(); return { released: true }; });
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-discard")); });
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("Second words.");
});

// -- 10: a vault's words stay in that vault ---------------------------------------------------------------------------

it("unsent words of one vault never show in another holding the same lesson id, and come back in their own", async () => {
  api.lessonPendingInputs.mockResolvedValue({ inputs: [], known: [] });
  lessonRecovery.setVault("/vaults/a");
  await resumed();
  api.lessonTurn.mockRejectedValueOnce({ code: "lesson_busy", message: "Busy.", details: { lesson_id: "les1" } });
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Vault A words." } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("Vault A words.");
  cleanup();
  lessonRecovery.setVault("/vaults/a-copy");
  await resumed();
  expect(screen.queryByTestId("lesson-unsent")).toBeNull();
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Vault B words." } });
  expect((screen.getByText("Send") as HTMLButtonElement).disabled).toBe(false); // nothing of A holds B's Send
  cleanup();
  lessonRecovery.setVault("/vaults/a");
  await resumed();
  expect(screen.getByTestId("lesson-unsent-text").textContent).toBe("Vault A words.");
});

it("an outbox answer that arrives after a vault switch is filed under the vault it was asked in", async () => {
  let answer: (value: unknown) => void = () => undefined;
  api.lessonPendingInputs.mockResolvedValueOnce({ inputs: [], known: [] });
  lessonRecovery.setVault("/vaults/a");
  await resumed();
  api.lessonPendingInputs.mockImplementationOnce(() => new Promise((resolve) => { answer = resolve; }));
  api.lessonTurn.mockRejectedValueOnce(TIMED_OUT);
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Asked in A." } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  const id = String(lastTurn().requestId);
  lessonRecovery.setVault("/vaults/b");
  await act(async () => { answer({ inputs: [], known: [{ ...known(id, "returned"), disposition: "stale_revision" }] }); });
  expect(lessonRecovery.get("les1", "/vaults/b")).toBeNull();
  // A's words were judged by that answer: returned, with why, still A's.
  const kept = lessonRecovery.get("les1", "/vaults/a");
  expect(kept?.text).toBe("Asked in A.");
  expect(kept?.state).toBe("returned");
  expect(kept?.disposition).toBe("stale_revision");
  expect(kept?.input.requestId).toBe(id);
});

// -- 8: Today's openings that never opened ----------------------------------------------------------------------------

it("Today lists an opening that never opened; Start it again sends it under its own id, Discard lets it go", async () => {
  const typed = row({ requestId: "req_opening", lessonId: "les_minted", action: "open", lessonExists: false,
                      ref: { entry: "typed_goal", learningObjectIds: [], selection: null, origin: "learner_pick",
                             originRef: null, lessonId: null, addTopics: ["when diagonalization fails"],
                             subjectId: "linear-algebra", preferenceId: null, probeEpisodeId: null },
                      payload: { goalText: "how do I find eigenvalues" }, basedOnSeq: null });
  api.lessonOpenLessons.mockResolvedValue({ lessons: [] });
  api.lessonPendingInputs.mockResolvedValue({ inputs: [typed, row({ requestId: "req_reply" })], known: [] });
  const onStartLesson = vi.fn();
  await act(async () => { render(<ContinueLessonCard onStartLesson={onStartLesson} onError={vi.fn()} />); });
  const listed = screen.getAllByTestId("pending-opening");
  expect(listed).toHaveLength(1);
  expect(listed[0].textContent).toContain("A lesson you started didn’t open: “how do I find eigenvalues”");
  fireEvent.click(screen.getByText("Start it again"));
  expect(onStartLesson).toHaveBeenCalledWith({ kind: "reopen", input: {
    action: "open", requestId: "req_opening", entry: "typed_goal", learningObjectIds: [],
    goalText: "how do I find eigenvalues", addTopics: ["when diagonalization fails"], subjectId: "linear-algebra" } });
  api.lessonInputRelease.mockResolvedValueOnce({ released: true });
  await act(async () => { fireEvent.click(screen.getByText("Discard")); });
  expect(api.lessonInputRelease).toHaveBeenCalledWith({ requestId: "req_opening" });
  expect(screen.queryByTestId("pending-opening")).toBeNull();
  expect(openingLine(row({ action: "open", payload: {} }))).toBe("A lesson you started didn’t open.");
});

it("a suggestion's opening is sent again as the suggestion it was", () => {
  const input = reopening(row({ requestId: "req_s", action: "open", lessonExists: false, payload: {}, ref: {
    entry: "learning_object", learningObjectIds: ["lo_eigen"], selection: null, origin: "router", originRef: "rd1",
    lessonId: "les_reserved", addTopics: [], subjectId: null, preferenceId: null, probeEpisodeId: null } }));
  expect(input).toEqual({ action: "open", requestId: "req_s", entry: "learning_object", learningObjectIds: ["lo_eigen"],
                          origin: "router_suggestion", suggestionDecisionId: "rd1", lessonId: "les_reserved" });
});

it("the lesson screen started from Today's list sends the opening under its own request id", async () => {
  api.lessonTurn.mockResolvedValueOnce(lesson({ lessonId: "les_minted",
                                                input: { ...known("req_opening", "journaled"), lessonId: "les_minted" } }));
  api.lessonPendingInputs.mockResolvedValue({ inputs: [], known: [] });
  await act(async () => {
    render(<LessonScreen entry={{ kind: "reopen", input: { action: "open", requestId: "req_opening",
                                                           entry: "typed_goal", goalText: "how do I find eigenvalues" } }}
                         onClose={vi.fn()} onError={vi.fn()} />);
  });
  expect(lastTurn()).toEqual({ action: "open", requestId: "req_opening", entry: "typed_goal",
                               goalText: "how do I find eigenvalues" });
});

// -- second fix round: a retried request is sent verbatim ------------------------------------------------------------

const PROBE = { probeRef: "p1", status: "open" as const, label: "A quick question first",
                question: "Name a vector the map only stretches.", teachAnyway: false };

it("a check: A fails, an edit sends B replacing A, B fails, the unchanged Submit sends B exactly and succeeds", async () => {
  api.lessonPendingInputs.mockResolvedValue({ inputs: [], known: [] });
  await resumed(lesson({ openCheck: CHECK }));
  fireEvent.click(screen.getByTestId("lesson-check-collapsed"));
  fireEvent.change(screen.getByLabelText("Your answer"), { target: { value: "det(A - tI) = 0" } });
  api.lessonTurn.mockRejectedValueOnce(GRADING);
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  const a = lastTurn();
  fireEvent.change(screen.getByLabelText("Your thinking (optional)"), { target: { value: "the characteristic polynomial" } });
  api.lessonTurn.mockRejectedValueOnce(GRADING);
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  const b = lastTurn();
  expect(b).toMatchObject({ replaces: a.requestId });
  api.lessonTurn.mockResolvedValueOnce(lesson({ input: known(String(b.requestId), "journaled") }));
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  expect(lastTurn()).toEqual(b);
});

it("a quick question: A fails, another confidence sends B replacing A, B fails, the unchanged Submit sends B exactly", async () => {
  api.lessonPendingInputs.mockResolvedValue({ inputs: [], known: [] });
  await resumed(lesson({ te2: true, probe: PROBE }));
  fireEvent.change(screen.getByLabelText("Your answer to the question"), { target: { value: "(1, 0), by three" } });
  api.lessonTurn.mockRejectedValueOnce(GRADING);
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-probe-submit")); });
  const a = lastTurn();
  fireEvent.click(screen.getByRole("button", { name: "3" }));
  api.lessonTurn.mockRejectedValueOnce(GRADING);
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-probe-submit")); });
  const b = lastTurn();
  expect(b).toMatchObject({ replaces: a.requestId, tap: 3 });
  api.lessonTurn.mockResolvedValueOnce(lesson({ input: known(String(b.requestId), "journaled") }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-probe-submit")); });
  expect(lastTurn()).toEqual(b);
});

it("after a restart, a saved replacement answer is sent again verbatim, its replaced input named", async () => {
  api.lessonPendingInputs.mockResolvedValue({ inputs: [row({
    requestId: "req_b", action: "answer_check", ref: { checkRef: "c1" }, replaces: "req_a", basedOnSeq: null,
    payload: { answer: "det(A - tI) = 0", thinking: "the characteristic polynomial" } })], known: [] });
  await resumed(lesson({ openCheck: { ...CHECK, submitted: { answer: "det(A - tI) = 0",
                                                             thinking: "the characteristic polynomial" } } }));
  expect(screen.queryByTestId("lesson-unsent")).toBeNull();
  fireEvent.click(screen.getByTestId("lesson-check-collapsed"));
  api.lessonTurn.mockResolvedValueOnce(lesson({ input: known("req_b", "journaled") }));
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  expect(lastTurn()).toEqual({ action: "answer_check", lessonId: "les1", requestId: "req_b", answer: "det(A - tI) = 0",
                               thinking: "the characteristic polynomial", checkRef: "c1", replaces: "req_a" });
});

it("a refused replacement forgets the input it named, keeps the fields, reads the lesson, and the next Submit is new", async () => {
  api.lessonPendingInputs.mockResolvedValue({ inputs: [], known: [] });
  await resumed(lesson({ openCheck: CHECK }));
  fireEvent.click(screen.getByTestId("lesson-check-collapsed"));
  fireEvent.change(screen.getByLabelText("Your answer"), { target: { value: "det(A - tI) = 0" } });
  api.lessonTurn.mockRejectedValueOnce(GRADING);
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  const a = lastTurn();
  fireEvent.change(screen.getByLabelText("Your thinking (optional)"), { target: { value: "edited" } });
  const reads = api.lessonView.mock.calls.length;
  api.lessonTurn.mockRejectedValueOnce({ code: "replacement_refused", message: "These words can’t take the place of the earlier ones.",
                                         details: { input: null, replaces: a.requestId, reason: "already_used" } });
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  expect(api.lessonView.mock.calls.length).toBeGreaterThan(reads);
  expect((screen.getByLabelText("Your thinking (optional)") as HTMLTextAreaElement).value).toBe("edited");
  expect(api.lessonTurn).toHaveBeenCalledTimes(2); // nothing resent by itself
  api.lessonTurn.mockResolvedValueOnce(lesson());
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  const fresh = lastTurn();
  expect(fresh.replaces).toBeUndefined();
  expect(fresh.requestId).not.toBe(a.requestId);
});

it("a pending answer of one lesson is never reused by the same question of a fresh lesson in the same screen", async () => {
  api.lessonPendingInputs.mockResolvedValue({ inputs: [], known: [] });
  await resumed(lesson({ openCheck: CHECK }));
  fireEvent.click(screen.getByTestId("lesson-check-collapsed"));
  fireEvent.change(screen.getByLabelText("Your answer"), { target: { value: "det(A - tI) = 0" } });
  api.lessonTurn.mockRejectedValueOnce(GRADING);
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  const first = lastTurn();
  // The lesson ends for a protection change; "Start a fresh lesson" opens another whose check has the same ref.
  api.lessonTurn.mockResolvedValueOnce(lesson({ closed: true, closeReason: "protection_changed", openCheck: null }));
  await act(async () => { fireEvent.click(screen.getByText("Stop the lesson")); });
  api.lessonTurn.mockResolvedValueOnce(lesson({ lessonId: "les2", openCheck: CHECK }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-start-fresh")); });
  fireEvent.click(screen.getByTestId("lesson-check-collapsed"));
  fireEvent.change(screen.getByLabelText("Your answer"), { target: { value: "det(A - tI) = 0" } });
  api.lessonTurn.mockResolvedValueOnce(lesson({ lessonId: "les2" }));
  await act(async () => { fireEvent.click(screen.getByText("Submit answer")); });
  const fresh = lastTurn();
  expect(fresh).toMatchObject({ action: "answer_check", lessonId: "les2" });
  expect(fresh.requestId).not.toBe(first.requestId);
  expect(fresh.replaces).toBeUndefined();
});

it("a step's late answer from before a vault change is not shown", async () => {
  api.lessonPendingInputs.mockResolvedValue({ inputs: [], known: [] });
  lessonRecovery.setVault("/vaults/a");
  await resumed();
  let answer: (value: unknown) => void = () => undefined;
  api.lessonTurn.mockImplementationOnce(() => new Promise((resolve) => { answer = resolve; }));
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Late?" } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  lessonRecovery.setVault("/vaults/b");
  await act(async () => { answer(lesson({ feed: [{ kind: "message", text: "Vault A's late reply.", choices: [] }] })); });
  expect(screen.queryByText("Vault A's late reply.")).toBeNull();
});

it("Today: an opening still being set up elsewhere says so, offers nothing, and is read again until it settles", async () => {
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  const running = row({ requestId: "req_live", lessonId: "les_minted", action: "open", lessonExists: false, running: true,
                        payload: { goalText: "eigenvalues" }, ref: { entry: "typed_goal" } });
  api.lessonOpenLessons.mockResolvedValue({ lessons: [] });
  api.lessonPendingInputs.mockResolvedValueOnce({ inputs: [running], known: [] })
    .mockResolvedValue({ inputs: [], known: [] });
  await act(async () => { render(<ContinueLessonCard onStartLesson={vi.fn()} onError={vi.fn()} />); });
  const line = screen.getByTestId("pending-opening");
  expect(line.getAttribute("data-state")).toBe("running");
  expect(line.textContent).toContain("still being set up in another LearnLoop window");
  expect(screen.queryByText("Start it again")).toBeNull();
  expect(screen.queryByText("Discard")).toBeNull();
  await act(async () => { await vi.advanceTimersByTimeAsync(3000); });
  expect(api.lessonPendingInputs).toHaveBeenCalledTimes(2);
  expect(screen.queryByTestId("pending-opening")).toBeNull();
});

it("Today: a refused opening keeps its words for copying with Discard, never a same-id restart", async () => {
  const refused = row({ requestId: "req_no", lessonId: "les_minted", action: "open", lessonExists: false,
                        state: "returned", disposition: "unknown_topic", payload: { goalText: "quantum widgets" },
                        ref: { entry: "typed_goal" } });
  api.lessonOpenLessons.mockResolvedValue({ lessons: [] });
  api.lessonPendingInputs.mockResolvedValue({ inputs: [refused], known: [] });
  const onStartLesson = vi.fn();
  await act(async () => { render(<ContinueLessonCard onStartLesson={onStartLesson} onError={vi.fn()} />); });
  const line = screen.getByTestId("pending-opening");
  expect(line.getAttribute("data-state")).toBe("refused");
  expect(line.textContent).toContain("“quantum widgets”");
  expect(screen.queryByText("Start it again")).toBeNull();
  api.lessonInputRelease.mockResolvedValueOnce({ released: true });
  await act(async () => { fireEvent.click(screen.getByText("Discard")); });
  expect(api.lessonInputRelease).toHaveBeenCalledWith({ requestId: "req_no" });
  expect(onStartLesson).not.toHaveBeenCalled();
});
