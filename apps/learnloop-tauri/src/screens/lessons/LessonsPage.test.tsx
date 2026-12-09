// The Lessons place: open lessons first, then finished ones; one action per row; a held row names nothing; the empty
// page and the page with lessons switched off; every sentence passes the deny-list. Server-shaped replies only.
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import type { ReactElement } from "react";
import { afterEach, expect, it, vi } from "vitest";
import type { LessonSummaryDto, OpenLessonDto } from "../../api/dto";
import { findJargon } from "../../copy/denyList";
import {
  HELD_ROW_LINE, HELD_ROW_NAME, LESSONS_EMPTY, LESSONS_FAILED, LESSONS_OFF, LessonsPage, NO_LATER_CHECK, finishedRowWords,
  openRowWords
} from "./LessonsPage";
import { dayWords } from "./lessonWords";

const { api } = vi.hoisted(() => ({ api: { lessonList: vi.fn(), lessonOpenLessons: vi.fn() } }));
vi.mock("../../api/client", () => ({ api }));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
  vi.useRealTimers();
});

const NOW = new Date("2026-12-05T15:00:00");
// A finished row repeats its close card's sentence, which the lesson view words with "cold check".
const COLD_CHECK = { "cold check": "the owner's naming decision of 2026-11-23: cold check is the noun for a check on your own" };

function summary(over: Partial<LessonSummaryDto>): LessonSummaryDto {
  return { lessonId: "les", title: "Dot product", goal: null, openedAt: "2026-12-04T09:00:00", closed: false, closeReason: null,
           learningObjectIds: ["lo_dot"], madeFrom: "topic", additionsPadId: null, ...over };
}

const DOT = summary({ lessonId: "les_dot", step: { at: 2, of: 3 }, lastActiveAt: "2026-12-04T10:00:00" });
const EIG = summary({ lessonId: "les_eig", title: "Eigenvalues and eigenvectors", openedAt: "2026-12-05T08:00:00",
                      step: null, lastActiveAt: "2026-12-05T08:00:00", madeFrom: "suggestion" });
const MAPS = summary({ lessonId: "les_maps", title: "Linear maps", closed: true, closeReason: "goal_reached",
                       openedAt: "2026-12-01T08:00:00", lastActiveAt: "2026-12-01T09:00:00", step: { at: 3, of: 3 },
                       laterChecks: [{ purpose: "retention", due: "2026-12-08", state: "ready", reason: null }] });
const BASIS = summary({ lessonId: "les_basis", title: "Change of basis", closed: true, closeReason: "learner_stop",
                        openedAt: "2026-11-28T08:00:00", lastActiveAt: "2026-11-28T09:00:00",
                        laterChecks: [{ purpose: "retention", due: "2026-11-30", state: "answered", reason: null }] });
const HELD = summary({ lessonId: "les_held", title: "A topic", closed: true, closeReason: "goal_reached", held: true,
                       laterChecks: [] });

async function mount(lessons: LessonSummaryDto[], { lessonsOn = true } = {}) {
  api.lessonList.mockResolvedValue({ lessons });
  const onOpenLesson = vi.fn();
  await act(async () => { render(<LessonsPage lessonsOn={lessonsOn} lessonShown={false} onOpenLesson={onOpenLesson} />); });
  return { onOpenLesson };
}

it("lists open lessons first, then finished ones, each with one action", async () => {
  const { onOpenLesson } = await mount([MAPS, DOT, BASIS, EIG]);
  expect(api.lessonList).toHaveBeenCalledWith({});
  const rows = screen.getAllByTestId("lessons-row");
  expect(rows.map((row) => row.getAttribute("data-lesson-id"))).toEqual(["les_dot", "les_eig", "les_maps", "les_basis"]);
  // Open: Continue (the first one is the page's one primary); finished: Look back ▸.
  expect(within(rows[0]).getByRole("button").textContent).toBe("Continue");
  expect(within(rows[0]).getByRole("button").className).toContain("primary");
  expect(within(rows[1]).getByRole("button").className).not.toContain("primary");
  expect(within(rows[2]).getByRole("button").textContent).toBe("Look back ▸");
  for (const row of rows) expect(within(row).getAllByRole("button")).toHaveLength(1);
  fireEvent.click(within(rows[0]).getByRole("button"));
  expect(onOpenLesson).toHaveBeenLastCalledWith({ kind: "resume", lessonId: "les_dot" });
  // Look back is the lesson's replay: lesson.view on the finished lesson, which makes no turn.
  fireEvent.click(within(rows[2]).getByRole("button"));
  expect(onOpenLesson).toHaveBeenLastCalledWith({ kind: "resume", lessonId: "les_maps" });
  fireEvent.click(screen.getByTestId("lessons-learn-new"));
  expect(onOpenLesson).toHaveBeenLastCalledWith({ kind: "typed" });
  for (const row of rows) expect(findJargon(row.textContent ?? "", COLD_CHECK)).toEqual([]);
});

it("says where an open lesson is and how a finished one ended, with its close card's own sentence", () => {
  expect(openRowWords(DOT, NOW)).toBe("step 2 of 3 · used yesterday");
  expect(openRowWords(EIG, NOW)).toBe("started today · not planned yet");
  const maps = finishedRowWords(MAPS, NOW);
  expect(maps).toMatch(/^finished Dec 1 · A cold check comes in about \d+ days\. Answer it on your own\.$/);
  expect(finishedRowWords(BASIS, NOW)).toBe("stopped Nov 28 · You answered the cold check.");
  expect(finishedRowWords({ ...BASIS, closeReason: "budget", laterChecks: [] }, NOW)).toBe(`ended Nov 28 · ${NO_LATER_CHECK}`);
  // UX-135: several later checks each name their step's place (the row shows no lesson text of its own).
  expect(finishedRowWords({ ...BASIS, laterChecks: [
    { purpose: "retention", due: null, state: "missing", reason: null, step: { at: 2 } },
    { purpose: "transfer", due: null, state: "answered", reason: null, step: null },
  ] }, NOW)).toBe("stopped Nov 28 · Step 2: No cold check this time: it couldn’t be set. "
                  + "In a new situation: You answered the cold check.");
  // An older sidecar sends no later checks: the row says how it ended and nothing it cannot know.
  expect(finishedRowWords({ ...BASIS, laterChecks: undefined }, NOW)).toBe("stopped Nov 28");
  expect(openRowWords({ ...DOT, step: undefined, lastActiveAt: undefined }, NOW)).toBe("started yesterday · not planned yet");
  expect(dayWords("2025-11-02T10:00:00", NOW)).toBe("Nov 2, 2025");
});

it("names where an open lesson came from", async () => {
  await mount([EIG]);
  expect(screen.getByTestId("lessons-row-line").textContent).toContain("from Today's suggestion");
});

it("a held row names no topic and has no action until the check is done", async () => {
  await mount([DOT, HELD]);
  const held = screen.getAllByTestId("lessons-row").find((row) => row.getAttribute("data-held") === "true")!;
  expect(held.textContent).toBe(`${HELD_ROW_NAME}${HELD_ROW_LINE}`);
  expect(held.textContent).not.toContain("A topic");
  expect(within(held).queryByRole("button")).toBeNull();
});

it("says so when there is nothing yet, and offers the typed start", async () => {
  await mount([]);
  expect(screen.getByTestId("lessons-empty").textContent).toBe(LESSONS_EMPTY);
  expect(screen.getByTestId("lessons-learn-new")).toBeTruthy();
  expect(findJargon(LESSONS_EMPTY)).toEqual([]);
});

it("with lessons switched off lists the open lessons only, to read or close, and offers no new one", async () => {
  const open: OpenLessonDto = { lessonId: "les_dot", title: "Dot product", goal: null, openedAt: "2026-12-04T09:00:00",
                                learningObjectIds: ["lo_dot"], step: { at: 2, of: 3 }, lastActiveAt: "2026-12-04T10:00:00" };
  api.lessonOpenLessons.mockResolvedValue({ lessons: [open] });
  const onOpenLesson = vi.fn();
  await act(async () => { render(<LessonsPage lessonsOn={false} lessonShown={false} onOpenLesson={onOpenLesson} />); });
  expect(api.lessonList).not.toHaveBeenCalled();
  expect(screen.getByTestId("lessons-off").textContent).toBe(LESSONS_OFF);
  const [row] = screen.getAllByTestId("lessons-row");
  expect(row.textContent).toContain("step 2 of 3");
  expect(within(row).getByRole("button").textContent).toBe("Open");
  fireEvent.click(within(row).getByRole("button"));
  // Opened read only: the lesson is read and may be closed, nothing is sent to the teacher.
  expect(onOpenLesson).toHaveBeenCalledWith({ kind: "resume", lessonId: "les_dot", readOnly: true });
  expect(screen.queryByTestId("lessons-learn-new")).toBeNull();
  expect(findJargon(LESSONS_OFF)).toEqual([]);
});

it("reads the list again when a lesson shown over it closes; a failed read says so with Retry, never the empty words", async () => {
  api.lessonList.mockResolvedValueOnce({ lessons: [DOT] });
  const onOpenLesson = vi.fn();
  let rerender!: (ui: ReactElement) => void;
  await act(async () => { ({ rerender } = render(<LessonsPage lessonsOn lessonShown={false} onOpenLesson={onOpenLesson} />)); });
  expect(screen.getAllByTestId("lessons-row")).toHaveLength(1);
  await act(async () => { rerender(<LessonsPage lessonsOn lessonShown onOpenLesson={onOpenLesson} />); });
  expect(api.lessonList).toHaveBeenCalledTimes(1);
  api.lessonList.mockRejectedValueOnce(new Error("sidecar down"));
  await act(async () => { rerender(<LessonsPage lessonsOn lessonShown={false} onOpenLesson={onOpenLesson} />); });
  expect(api.lessonList).toHaveBeenCalledTimes(2);
  expect(screen.queryByTestId("lessons-empty")).toBeNull();
  expect(screen.getByTestId("lessons-failed").textContent).toContain(LESSONS_FAILED);
  expect(findJargon(LESSONS_FAILED)).toEqual([]);
  api.lessonList.mockResolvedValueOnce({ lessons: [DOT] });
  await act(async () => { fireEvent.click(screen.getByTestId("lessons-retry")); });
  expect(api.lessonList).toHaveBeenCalledTimes(3);
  expect(screen.queryByTestId("lessons-failed")).toBeNull();
  expect(screen.getAllByTestId("lessons-row")).toHaveLength(1);
});
