// A lesson opened with lessons switched off (the Lessons place's open lessons): it is read, and closed with the
// lesson's own close. Nothing is sent to the teacher: no resume (no Continue even for a reply still waiting), no reply,
// answer or prediction controls, and no stop (which asks the teacher for a recap and is refused with lessons off).
// Server-shaped replies.
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { LessonViewDto } from "../api/dto";
import { findJargon } from "../copy/denyList";
import { LessonScreen } from "./LessonScreen";
import { READ_ONLY_LINE } from "./LessonView";

const { api } = vi.hoisted(() => ({
  api: { lessonTurn: vi.fn(), lessonView: vi.fn(), lessonActivity: vi.fn(), readerLogActivity: vi.fn(),
         readerFigurePredict: vi.fn(), readerFigureRevise: vi.fn(), figureRequest: vi.fn() }
}));
vi.mock("../api/client", () => ({ api }));
vi.mock("../render/MarkdownMath", () => ({ MarkdownMath: ({ value }: { value: string }) => <span>{value}</span> }));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

function lesson(overrides: Partial<LessonViewDto> = {}): LessonViewDto {
  return {
    version: 1, lessonId: "les1", goal: "Eigenvalues", learningObjectIds: ["lo_eigen"], closed: false, closeReason: null,
    feed: [{ kind: "message", text: "Here is the map.", choices: [] },
           { kind: "check", checkRef: "c1", node: "n1", question: "Which equation?", form: "free", choices: [], unanchored: false }],
    plan: [{ id: "n1", statement: "An eigenvalue scales its eigenvector.", position: "current" }],
    openCheck: { checkRef: "c1", question: "Which equation?", form: "free", choices: [] },
    openPrediction: { node: "n1", prompt: "What happens?", choices: [] }, quickCheck: { learningObjectIds: ["lo_eigen"] },
    inspector: { doctrine: "teacher_doctrine_v1", route: "chatgpt_medium", model: "m", forecasts: [] },
    ...overrides,
  };
}

async function openReadOnly(view: LessonViewDto) {
  api.lessonView.mockResolvedValue(view);
  const onClose = vi.fn();
  await act(async () => {
    render(<LessonScreen entry={{ kind: "resume", lessonId: "les1", readOnly: true }} onClose={onClose} onError={vi.fn()} />);
  });
  return { onClose };
}

it("with lessons off a lesson waiting for the teacher is not resumed, and offers no teaching control", async () => {
  await openReadOnly(lesson({ awaitingTeacher: true }));
  expect(api.lessonView).toHaveBeenCalledWith({ lessonId: "les1" });
  expect(api.lessonTurn).not.toHaveBeenCalled();
  expect(screen.getByText("Here is the map.")).toBeTruthy();
  expect(screen.getByTestId("lesson-read-only").textContent).toBe(READ_ONLY_LINE);
  expect(findJargon(READ_ONLY_LINE)).toEqual([]);
  expect(screen.queryByLabelText("Reply to the teacher")).toBeNull();
  expect(screen.queryByLabelText("Your prediction")).toBeNull();
  expect(screen.queryByTestId("lesson-check-answer")).toBeNull();
  expect(screen.queryByText("Stop the lesson")).toBeNull();
  expect(screen.queryByTestId("lesson-quick-check")).toBeNull();
});

it("with lessons off Close the lesson sends the lesson's own close, never stop", async () => {
  await openReadOnly(lesson());
  api.lessonTurn.mockResolvedValueOnce(lesson({ closed: true, closeReason: "learner_stop", openCheck: null, openPrediction: null }));
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-close-it")); });
  expect(api.lessonTurn).toHaveBeenCalledTimes(1);
  expect(api.lessonTurn).toHaveBeenCalledWith(expect.objectContaining({ action: "close", lessonId: "les1" }));
  expect(screen.queryByTestId("lesson-close-it")).toBeNull();
});

it("with lessons on the same lesson offers Continue for a waiting reply (sent only when pressed) and Stop the lesson", async () => {
  api.lessonView.mockResolvedValue(lesson({ awaitingTeacher: true }));
  await act(async () => {
    render(<LessonScreen entry={{ kind: "resume", lessonId: "les1" }} onClose={vi.fn()} onError={vi.fn()} />);
  });
  expect(api.lessonTurn).not.toHaveBeenCalled();
  expect(screen.getByText("Stop the lesson")).toBeTruthy();
  expect(screen.queryByTestId("lesson-read-only")).toBeNull();
  api.lessonTurn.mockResolvedValueOnce(lesson());
  await act(async () => { fireEvent.click(screen.getByTestId("lesson-continue")); });
  expect(api.lessonTurn).toHaveBeenCalledWith(expect.objectContaining({ action: "resume", lessonId: "les1" }));
});
