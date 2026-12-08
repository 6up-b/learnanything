import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { LessonViewDto } from "../api/dto";
import { LessonScreen } from "./LessonScreen";

// Lesson steps LS4 (spec_lesson_steps_background_v1 §8.1, §12 "Reply not saved"): a step whose paid answer arrived but
// couldn't be saved ends `result_unsaved`. Its words are already in the lesson, so they are never put back in the box
// to be sent a second time; the line says so, and Try again does what the sidecar names, only on the press.

const { api } = vi.hoisted(() => ({
  api: { lessonTurn: vi.fn(), lessonView: vi.fn(), lessonActivity: vi.fn(), lessonPendingInputs: vi.fn() }
}));
vi.mock("../api/client", () => ({ api }));
vi.mock("../render/MarkdownMath", () => ({ MarkdownMath: ({ value }: { value: string }) => <span>{value}</span> }));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

const UNSAVED = "The teacher's reply arrived but couldn't be saved. Continue asks again, which may be paid a second time.";

function lesson(overrides: Partial<LessonViewDto> = {}): LessonViewDto {
  return {
    version: 1, lessonId: "les1", goal: "Eigenvalues", learningObjectIds: ["lo_eigen"], closed: false,
    closeReason: null, feed: [{ kind: "message", text: "Here is the map.", choices: [] }],
    plan: [], openCheck: null, openPrediction: null, quickCheck: { learningObjectIds: ["lo_eigen"] },
    inspector: { doctrine: "teacher_doctrine_v1", route: "chatgpt_medium", model: "m", forecasts: [] },
    ...overrides,
  };
}

it("a reply whose paid answer couldn't be saved keeps the box empty, says so, and resumes only on Try again", async () => {
  api.lessonTurn.mockResolvedValueOnce(lesson());
  api.lessonPendingInputs.mockResolvedValue({ inputs: [], known: [] });
  const onError = vi.fn();
  await act(async () => {
    render(<LessonScreen entry={{ kind: "open", entry: "learning_object", learningObjectIds: ["lo_eigen"] }}
                         onClose={vi.fn()} onError={onError} />);
  });
  api.lessonTurn.mockRejectedValueOnce({ code: "result_unsaved", message: UNSAVED,
                                         details: { lesson_id: "les1", retry: "resume", input: "journaled" } });
  api.lessonView.mockResolvedValue(lesson({ feed: [{ kind: "message", text: "Here is the map.", choices: [] },
                                                    { kind: "learner", text: "Go ahead.", checkRef: null }] }));
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Go ahead." } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  expect(screen.getByTestId("lesson-unavailable").textContent).toContain("couldn't be saved");
  expect((screen.getByLabelText("Reply to the teacher") as HTMLTextAreaElement).value).toBe("");
  expect(onError).not.toHaveBeenCalled();
  expect(api.lessonTurn).toHaveBeenCalledTimes(2);  // nothing sent again by itself
  api.lessonTurn.mockResolvedValueOnce(lesson());
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-retry")); });
  expect(api.lessonTurn).toHaveBeenLastCalledWith(expect.objectContaining({ action: "resume", lessonId: "les1" }));
});

async function openLesson() {
  api.lessonTurn.mockResolvedValueOnce(lesson());
  api.lessonPendingInputs.mockResolvedValue({ inputs: [], known: [] });
  const onError = vi.fn();
  await act(async () => {
    render(<LessonScreen entry={{ kind: "open", entry: "learning_object", learningObjectIds: ["lo_eigen"] }}
                         onClose={vi.fn()} onError={onError} />);
  });
  return onError;
}

const UPGRADED = "LearnLoop was upgraded while this vault was open, so that change was not saved. "
  + "The vault has been reloaded: try again.";

it("LS4 review (UX-122): an upgrade refusal after the reply was journaled keeps the words out of the box", async () => {
  const onError = await openLesson();
  api.lessonTurn.mockRejectedValueOnce({ code: "vault_upgraded_while_open", message: UPGRADED, details: {
    lesson_id: "les1", request_id: "req_x", input: "journaled", retry: "resume" } });
  api.lessonView.mockResolvedValue(lesson({ feed: [{ kind: "message", text: "Here is the map.", choices: [] },
                                                    { kind: "learner", text: "Go ahead.", checkRef: null }] }));
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Go ahead." } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  expect(screen.getByTestId("lesson-unavailable").textContent).toContain("Your words are in the lesson");
  expect((screen.getByLabelText("Reply to the teacher") as HTMLTextAreaElement).value).toBe("");
  expect(onError).not.toHaveBeenCalled();
  expect(api.lessonTurn).toHaveBeenCalledTimes(2);
  api.lessonTurn.mockResolvedValueOnce(lesson());
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-retry")); });
  expect(api.lessonTurn).toHaveBeenLastCalledWith(expect.objectContaining({ action: "resume", lessonId: "les1" }));
});

it("LS4 review (UX-122): an upgrade refusal before the words were journaled gives them back, sendable", async () => {
  const onError = await openLesson();
  api.lessonTurn.mockRejectedValueOnce({ code: "vault_upgraded_while_open", message: UPGRADED, details: {
    lesson_id: "les1", request_id: "req_x", input: "pending", retry: "repeat" } });
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Go ahead." } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  expect(screen.queryByTestId("lesson-unavailable")).toBeNull();
  expect((screen.getByLabelText("Reply to the teacher") as HTMLTextAreaElement).value).toBe("Go ahead.");
  expect(onError).toHaveBeenCalledWith(UPGRADED);
});

it("LS4 second review: an upgrade refusal whose input could not be read is reconciled as uncertain, never put back", async () => {
  const onError = await openLesson();
  api.lessonTurn.mockRejectedValueOnce({ code: "vault_upgraded_while_open", message: UPGRADED, details: {
    lesson_id: "les1", request_id: "req_x", input: null, outcome: "unknown" } });
  api.lessonView.mockResolvedValue(lesson());
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Go ahead." } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  expect((screen.getByLabelText("Reply to the teacher") as HTMLTextAreaElement).value).toBe("");
  expect(screen.getByTestId("lesson-unsent-text").textContent).toContain("Go ahead.");
  expect(onError).not.toHaveBeenCalled();
});
