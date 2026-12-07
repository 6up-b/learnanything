// The lesson screen remade in the app's flat look (frame="screen" only; a desk's window keeps its paper): the way back
// named for the place it was opened over, where the lesson is (a position), the three voices, one primary action at a
// time, the close card's way back, details ▸, plain words throughout, and typed text kept across re-renders.
// Server-shaped replies; every model is out of the picture.
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import type { ReactElement } from "react";
import { afterEach, expect, it, vi } from "vitest";
import type { LessonViewDto } from "../api/dto";
import { findJargon } from "../copy/denyList";
import { LessonScreen } from "./LessonScreen";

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

// The close card repeats the lesson view's own sentence for a later check, which says "cold check".
const COLD_CHECK = { "cold check": "the owner's naming decision of 2026-11-23: cold check is the noun for a check on your own" };

function lesson(overrides: Partial<LessonViewDto> = {}): LessonViewDto {
  return {
    version: 1, lessonId: "les1", goal: "Dot product", learningObjectIds: ["lo_dot"], closed: false, closeReason: null,
    feed: [
      { kind: "message", text: "Start from what a dot product measures.", choices: [] },
      { kind: "message", text: "Take a = (3, 2) and b = (1, 4).", choices: [] },
      { kind: "learner", text: "So t only depends on the angle?", checkRef: null },
      { kind: "message", text: "Yes, and before we check that, a prediction.", choices: [] },
    ],
    plan: [{ id: "n1", statement: "What a dot product measures", position: "visited" },
           { id: "n2", statement: "Projection onto a line", position: "current" },
           { id: "n3", statement: "When the projection is zero", position: "upcoming" }],
    openCheck: null, openPrediction: null, quickCheck: { learningObjectIds: ["lo_dot"] },
    inspector: { doctrine: "teacher_doctrine_v1", route: "chatgpt_medium", model: "m", forecasts: ["f1", "f2"] },
    ...overrides,
  };
}

async function open(first: LessonViewDto, props: Record<string, unknown> = {}) {
  api.lessonTurn.mockResolvedValueOnce(first);
  const onClose = vi.fn();
  const onError = vi.fn();
  let rerender!: (ui: ReactElement) => void;
  const ui = (extra: Record<string, unknown> = {}) => (
    <LessonScreen entry={{ kind: "open", entry: "learning_object", learningObjectIds: ["lo_dot"] }}
                  onClose={onClose} onQuickCheck={vi.fn()} onError={onError} {...props} {...extra} />
  );
  await act(async () => { ({ rerender } = render(ui())); });
  return { onClose, onError, rerender: (extra: Record<string, unknown>) => rerender(ui(extra)) };
}

function primaries(): string[] {
  return Array.from(document.querySelectorAll("button.primary")).map((button) => button.textContent ?? "");
}

it("names its way back for the place it was opened over, and says where the lesson is as a position", async () => {
  await open(lesson(), { backTo: "Lessons" });
  expect(screen.getByRole("button", { name: "← Lessons" })).toBeTruthy();
  expect(screen.getByTestId("lesson-step").textContent).toBe("step 2 of 3");
  const strip = screen.getByTestId("lesson-strip");
  expect(strip.textContent).toContain("Step 2 of 3:");
  expect(strip.textContent).toContain("Projection onto a line");
  // The full outline is behind "outline ▸" on a narrow window (a rail on a wide one).
  fireEvent.click(within(strip).getByRole("button", { name: "outline ▸" }));
  expect(document.querySelectorAll('ol.ls-strip-list li').length).toBe(3);
  expect(screen.getByTestId("lesson-plan").textContent).toContain("Where the lesson is, not what you've finished.");
});

it("marks the teacher once per turn, sets the learner's words in their own panel, and the prose in the reading face", async () => {
  await open(lesson());
  const voices = screen.getAllByTestId("lesson-teacher-voice");
  // Two turns of the teacher: the first two messages are one turn, the last after the learner's words another.
  expect(voices.map((voice) => voice.textContent)).toEqual(["◇ the teacher", "◇ the teacher"]);
  expect(document.querySelectorAll(".ls-prose").length).toBe(3);
  const learner = screen.getByTestId("lesson-learner");
  expect(learner.textContent).toBe("›you wroteSo t only depends on the angle?");
  // With nothing else open, Send is the one primary action.
  expect(primaries()).toEqual(["Send"]);
});

it("a prediction makes Say it the one primary; an open check makes Submit answer the one primary", async () => {
  await open(lesson({ openPrediction: { node: "n2", prompt: "If b turns perpendicular to a, what happens?", choices: [] },
                      feed: [...lesson().feed, { kind: "prediction", node: "n2", prompt: "If b turns perpendicular to a, what happens?", choices: [] }] }));
  expect(screen.getByTestId("lesson-prediction").textContent).toContain("Predict");
  expect(primaries()).toEqual(["Say it"]);
  cleanup();
  const check = { checkRef: "c1", question: "Project b = (2, 1) onto a = (1, 1).", form: "free", choices: [] };
  await open(lesson({ openCheck: { ...check, submitted: null } as LessonViewDto["openCheck"],
                      feed: [...lesson().feed, { kind: "check", checkRef: "c1", node: "n2", question: check.question, form: "free",
                                                 choices: [], unanchored: false }] }));
  const row = screen.getByTestId("lesson-check-collapsed");
  expect(row.textContent).toBe("▸ A check on this step · open it when you're ready");
  fireEvent.click(row);
  expect(screen.getByLabelText("Your thinking (optional)").getAttribute("placeholder"))
    .toBe("Your thinking (optional): the teacher can use it; only your answer is graded.");
  expect(screen.queryByTestId("lesson-tap")).toBeNull();
  fireEvent.change(screen.getByLabelText("Your answer"), { target: { value: "t = 3/2" } });
  expect(screen.getByTestId("lesson-tap").textContent).toContain("How sure are you?");
  expect(primaries()).toEqual(["Submit answer"]);
});

it("an outage keeps the lesson and Try again is the one primary", async () => {
  await open(lesson());
  api.lessonTurn.mockRejectedValueOnce({ code: "plan_unavailable", message: "The ChatGPT plan is unavailable. Your lesson is saved. Select Try again to continue.",
                                         details: { lesson_id: "les1", retry: "resume" } });
  api.lessonView.mockResolvedValueOnce({ ...lesson(), awaitingTeacher: true });
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "Go on." } });
  await act(async () => { fireEvent.click(screen.getByText("Send")); });
  expect(screen.getByTestId("lesson-unavailable").textContent).toContain("Your lesson is saved.");
  expect(primaries()).toEqual(["Try again"]);
});

it("a finished lesson shows its close card and Back to the place it came from; details ▸ says how it was made", async () => {
  const { onClose } = await open(lesson({ closed: true, closeReason: "goal_reached", feed: [
    ...lesson().feed,
    { kind: "close", reason: "goal_reached", recap: "The projection is the multiple of a that leaves a perpendicular remainder.",
      delayedChecks: [{ learningObjectId: "lo_dot", title: "Dot product", purpose: "retention", due: "2099-01-01", state: "ready" }] },
  ] }));
  const card = screen.getByTestId("lesson-close");
  expect(card.textContent).toContain("Lesson finished.");
  expect(screen.queryByLabelText("Reply to the teacher")).toBeNull();
  expect(screen.queryByText("Stop the lesson")).toBeNull();
  expect(primaries()).toEqual(["Back to Today"]);
  fireEvent.click(screen.getByRole("button", { name: "Back to Today" }));
  expect(onClose).toHaveBeenCalledWith(false);
  expect(screen.queryByTestId("lesson-details")).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "details ▸" }));
  const details = screen.getByTestId("lesson-details").textContent ?? "";
  expect(details).toContain("How this lesson was made");
  expect(details).toContain("Learning estimates · 2");
  expect(findJargon(screen.getByTestId("lesson-screen").textContent ?? "", COLD_CHECK)).toEqual([]);
});

it("a quick question is on your own: no reply box until it is answered, and Submit answer is the one primary", async () => {
  await open(lesson({ te2: true, probe: { probeRef: "p1", status: "open", label: "A quick question first",
                                          question: "Is the projection of (0, 5) onto (1, 0) zero?", teachAnyway: false } }));
  expect(screen.getByTestId("lesson-probe").textContent).toContain("On your own: no notes or help for this one.");
  expect(screen.queryByLabelText("Reply to the teacher")).toBeNull();
  fireEvent.change(screen.getByLabelText("Your answer to the question"), { target: { value: "yes" } });
  expect(primaries()).toEqual(["Submit answer"]);
});

it("keeps what the learner typed across re-renders: the outline opening, the details, and a new way back", async () => {
  const { rerender } = await open(lesson());
  fireEvent.change(screen.getByLabelText("Reply to the teacher"), { target: { value: "my half-typed question" } });
  fireEvent.click(screen.getByRole("button", { name: "outline ▸" }));
  fireEvent.click(screen.getByRole("button", { name: "details ▸" }));
  await act(async () => { rerender({ backTo: "Lessons" }); });
  expect((screen.getByLabelText("Reply to the teacher") as HTMLTextAreaElement).value).toBe("my half-typed question");
  expect(screen.getByRole("button", { name: "← Lessons" })).toBeTruthy();
});

it("every sentence the screen shows passes the deny-list", async () => {
  await open(lesson());
  expect(findJargon(screen.getByTestId("lesson-screen").textContent ?? "")).toEqual([]);
});
