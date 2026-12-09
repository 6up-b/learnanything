import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { LessonDelayedCheckDto, LessonViewDto } from "../api/dto";
import { LessonScreen } from "./LessonScreen";
import { delayedCheckLines, delayedCheckWords } from "./LessonView";

// Teacher TE6: the close card says where each later cold check stands. A check that went missing or was exposed is
// never shown as a promise, a check with no day set says so, and every reason is in plain words.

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

const NOW = new Date("2026-11-10T09:00:00").getTime();

function check(overrides: Partial<LessonDelayedCheckDto> = {}): LessonDelayedCheckDto {
  return { learningObjectId: "lo_eigen", title: "Eigenvalues", purpose: "retention", due: "2026-11-14", ...overrides };
}

it("a ready check names its day, and one due already says now", () => {
  expect(delayedCheckWords(check({ state: "ready" }), NOW)).toBe("A cold check comes in about 4 days. Answer it on your own.");
  expect(delayedCheckWords(check({ state: "ready", due: "2026-11-09" }), NOW)).toBe(
    "A cold check comes now. Answer it on your own.");
  expect(delayedCheckWords(check({ purpose: "transfer" }), NOW)).toContain("in a new situation");
});

it("a check still being written says so, with or without its day", () => {
  expect(delayedCheckWords(check({ state: "being_written" }), NOW)).toBe(
    "A cold check is being written. It comes in about 4 days; answer it on your own.");
  expect(delayedCheckWords(check({ state: "being_written", due: null }), NOW)).toBe(
    "A cold check is being written. Its day is set once it’s ready.");
});

it("a missing or exposed check is never a promise, and says why in plain words", () => {
  const cases: Array<[Partial<LessonDelayedCheckDto>, string]> = [
    [{ state: "missing", reason: "not_written_by_its_date" }, "the question couldn’t be written in time"],
    [{ state: "missing", reason: "screen_uncertain", due: null }, "different enough from the lesson"],
    [{ state: "missing", reason: "restates_lesson" }, "repeated the lesson’s own words"],
    [{ state: "missing", reason: "answer_shown" }, "a lesson reply covered the answer to this question"],
    [{ state: "missing", reason: "displayed_content_unrecoverable" }, "couldn’t check the question against everything the lesson wrote"],
    [{ state: "missing", reason: "content_gone" }, "has since been removed"],
    [{ state: "missing", reason: "not_admitted:criteria_contract_invalid" }, "it couldn’t be set"],
    [{ state: "missing", reason: null, due: null }, "it couldn’t be set"],
    [{ state: "exposed", reason: "retaught_since" }, "taught again after the lesson"],
    [{ state: "exposed", reason: "answer_shown_since" }, "an answer on this topic was shown"],
  ];
  for (const [overrides, words] of cases) {
    const text = delayedCheckWords(check(overrides), NOW);
    expect(text.startsWith("No cold check this time: ")).toBe(true);
    expect(text).toContain(words);
    expect(text).not.toContain("comes");
    expect(text).not.toMatch(/_/);
  }
  expect(delayedCheckWords(check({ state: "answered" }), NOW)).toBe("You answered the cold check.");
});

it("a check withdrawn because a lesson reply covered its answer never says the answer was shown (LS0, §12)", () => {
  // Whether the learner read that reply is not known: the words say what the text did, not what the learner saw.
  for (const reason of ["answer_shown", "restates_lesson", "displayed_content_unrecoverable", "screen_uncertain"]) {
    const text = delayedCheckWords(check({ state: "missing", reason }), NOW);
    expect(text).not.toMatch(/\bshown\b|\bshowed\b|had already/);
  }
});

it("the close card of a numeric lesson whose checks were all too close to call promises none of them", async () => {
  const view: LessonViewDto = {
    version: 1, lessonId: "les1", goal: "Arithmetic of eigenvalues", learningObjectIds: ["lo_eigen"], closed: true,
    closeReason: "goal_reached", plan: [], openCheck: null, openPrediction: null,
    quickCheck: { learningObjectIds: ["lo_eigen"] },
    inspector: { doctrine: "teacher_doctrine_v1", route: "chatgpt_medium", model: "m", forecasts: [] },
    feed: [{ kind: "close", reason: "goal_reached", recap: "2 and 5.", delayedChecks: [
      check({ state: "missing", reason: "screen_uncertain", due: "2026-11-14" }),
      check({ learningObjectId: "lo_trace", title: "Trace", state: "missing", reason: "screen_uncertain", due: null }),
      check({ learningObjectId: "lo_det", title: "Determinant", state: "ready", due: "2099-01-01" }),
    ] }],
  };
  api.lessonTurn.mockResolvedValueOnce(view);
  await act(async () => {
    render(<LessonScreen entry={{ kind: "open", entry: "learning_object", learningObjectIds: ["lo_eigen"] }}
                         onClose={vi.fn()} onQuickCheck={vi.fn()} onError={vi.fn()} />);
  });
  const items = screen.getAllByTestId("lesson-delayed-check");
  expect(items.map((item) => item.getAttribute("data-state"))).toEqual(["missing", "missing", "ready"]);
  expect(items[0].textContent).toContain("No cold check this time");
  expect(items[1].textContent).toContain("No cold check this time");
  expect(items[2].textContent).toContain("A cold check comes in about");
  expect(screen.getByTestId("lesson-close").textContent).not.toContain("Eigenvalues");
});

it("UX-135: several later checks each say which step they are for; a single one needs no label", async () => {
  // UX journey audit part 4 (lesson-r4-base #114): four unlabelled sentences read as contradicting each other.
  const checks = [
    check({ state: "missing", reason: "answer_shown", step: { at: 1, statement: "Read the characteristic polynomial" } }),
    check({ state: "ready", due: "2026-11-19", step: { at: 3, statement: "Find both eigenvalues" } }),
    check({ purpose: "transfer", state: "missing", reason: null, due: null, step: null }),
  ];
  expect(delayedCheckLines(checks, NOW)).toEqual([
    "Step 1, “Read the characteristic polynomial”: No cold check this time: a lesson reply covered the answer to this question.",
    "Step 3, “Find both eigenvalues”: A cold check comes in about 9 days. Answer it on your own.",
    "In a new situation: No cold check this time: it couldn’t be set.",
  ]);
  expect(delayedCheckLines([checks[1]], NOW)).toEqual(["A cold check comes in about 9 days. Answer it on your own."]);
  const view: LessonViewDto = {
    version: 1, lessonId: "les1", goal: "Eigenvalues", learningObjectIds: ["lo_eigen"], closed: true,
    closeReason: "goal_reached", plan: [], openCheck: null, openPrediction: null,
    quickCheck: { learningObjectIds: ["lo_eigen"] },
    inspector: { doctrine: "teacher_doctrine_v1", route: "chatgpt_medium", model: "m", forecasts: [] },
    feed: [{ kind: "close", reason: "goal_reached", recap: "Done.", delayedChecks: checks }],
  };
  api.lessonTurn.mockResolvedValueOnce(view);
  await act(async () => {
    render(<LessonScreen entry={{ kind: "open", entry: "learning_object", learningObjectIds: ["lo_eigen"] }}
                         onClose={vi.fn()} onQuickCheck={vi.fn()} onError={vi.fn()} />);
  });
  const items = screen.getAllByTestId("lesson-delayed-check");
  expect(items.map((item) => item.textContent)).toEqual(delayedCheckLines(checks));
});
