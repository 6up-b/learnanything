// Today's lesson row when the lesson answered after the learner last had it on screen: "Your lesson on X has a new
// reply" with "Read it", which opens the lesson exactly as Continue does. Nothing new for a held lesson. The row is
// read again when the lesson over Today closes (after that lesson screen's last activity is delivered) and when the
// window comes back, so the label goes once the reply has been on screen.
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { useEffect } from "react";
import { afterEach, expect, it, vi } from "vitest";
import type { OpenLessonDto } from "../../api/dto";
import { findJargon } from "../../copy/denyList";
import { READ_IT, lessonNewReplyLine } from "../../copy/lessonReplies";
import { createLessonActivity } from "../lessonActivity";
import { ContinueLessonCard } from "./ContinueLessonCard";

const { api } = vi.hoisted(() => ({ api: { lessonOpenLessons: vi.fn(), lessonTurn: vi.fn(), lessonPendingInputs: vi.fn() } }));
vi.mock("../../api/client", () => ({ api }));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

function lesson(overrides: Partial<OpenLessonDto> = {}): OpenLessonDto {
  return { lessonId: "les1", title: "Eigenvalues", goal: "Eigenvalues", openedAt: "t", learningObjectIds: ["lo_eigen"],
           ...overrides };
}

function lessons(...rows: OpenLessonDto[]) {
  return { lessons: rows };
}

it("a new reply turns Continue into Read it", async () => {
  api.lessonOpenLessons.mockResolvedValue(lessons(lesson({ newReply: true })));
  const onStartLesson = vi.fn();
  await act(async () => { render(<ContinueLessonCard onStartLesson={onStartLesson} onError={vi.fn()} />); });
  const row = screen.getByTestId("continue-lesson");
  expect(row.textContent).toContain(lessonNewReplyLine("Eigenvalues"));
  expect(row.textContent).not.toContain("Continue your lesson");
  expect(screen.queryByRole("button", { name: "Continue" })).toBeNull();
  // Read it is Continue: the same entry, nothing else.
  fireEvent.click(screen.getByRole("button", { name: READ_IT }));
  expect(onStartLesson).toHaveBeenCalledTimes(1);
  expect(onStartLesson).toHaveBeenCalledWith({ kind: "resume", lessonId: "les1" });
  expect(api.lessonTurn).not.toHaveBeenCalled();
  // Close it stays beside it.
  expect(screen.getByRole("button", { name: "Close it" })).toBeTruthy();
});

it("Read it and Continue open a lesson the same way", async () => {
  api.lessonOpenLessons.mockResolvedValue(lessons(lesson({ newReply: true }), lesson({ lessonId: "les2", title: "Dot product", newReply: false })));
  const onStartLesson = vi.fn();
  await act(async () => { render(<ContinueLessonCard onStartLesson={onStartLesson} onError={vi.fn()} />); });
  fireEvent.click(screen.getByRole("button", { name: READ_IT }));
  fireEvent.click(screen.getByRole("button", { name: "Continue" }));
  expect(onStartLesson.mock.calls).toEqual([[{ kind: "resume", lessonId: "les1" }], [{ kind: "resume", lessonId: "les2" }]]);
});

it("a held lesson keeps Continue and says nothing new", async () => {
  // The server forces the flag false for a held lesson; the row also never trusts a stray true beside `held`.
  api.lessonOpenLessons.mockResolvedValue(lessons(lesson({ title: "A lesson", held: true, newReply: true })));
  await act(async () => { render(<ContinueLessonCard onStartLesson={vi.fn()} onError={vi.fn()} />); });
  const row = screen.getByTestId("continue-lesson");
  expect(row.textContent).toContain("Continue your lesson on A lesson");
  expect(row.textContent).not.toContain("new reply");
  expect(screen.getByRole("button", { name: "Continue" })).toBeTruthy();
  expect(screen.queryByRole("button", { name: READ_IT })).toBeNull();
});

it("a lesson nothing can be known about keeps Continue", async () => {
  api.lessonOpenLessons.mockResolvedValue(lessons(lesson({ newReply: null }), lesson({ lessonId: "les2", title: "Dot product" })));
  await act(async () => { render(<ContinueLessonCard onStartLesson={vi.fn()} onError={vi.fn()} />); });
  expect(screen.getAllByRole("button", { name: "Continue" })).toHaveLength(2);
  expect(screen.queryByRole("button", { name: READ_IT })).toBeNull();
});

/** The lesson screen's activity as LessonView keeps it: a tracker made on mount and stopped in its effect cleanup. */
function LessonScreenStandIn({ send }: { send: (batch: { intervals: unknown[] }) => Promise<unknown> }) {
  useEffect(() => {
    let clock = Date.parse("2026-12-13T10:00:00.000Z");
    const tracker = createLessonActivity({ lessonId: "les1", send, now: () => (clock += 10_000), screenSession: "s1",
                                           held: [] });
    tracker.flush();
    return () => tracker.stop();
  }, [send]);
  return null;
}

it("closing the lesson overlay reads the lessons again and the label goes", async () => {
  api.lessonOpenLessons.mockResolvedValueOnce(lessons(lesson({ newReply: true })));
  const props = { onStartLesson: vi.fn(), onError: vi.fn() };
  const answers: (() => void)[] = [];
  const send = vi.fn((batch: { intervals: unknown[] }) => new Promise<void>((resolve) => {
    expect(batch.intervals).toHaveLength(1);
    answers.push(resolve);
  }));
  // Today with the lesson over it, as App renders them: the card and the lesson screen in one tree.
  const tree = (open: boolean) => (
    <>
      <ContinueLessonCard {...props} lessonOpen={open} />
      {open ? <LessonScreenStandIn send={send} /> : null}
    </>
  );
  const view = render(tree(false));
  await screen.findByRole("button", { name: READ_IT });
  view.rerender(tree(true));
  expect(send).toHaveBeenCalledTimes(1);  // the screen's first intervals, still on their way
  // While the lesson is over Today nothing is read, and nothing new is claimed.
  expect(api.lessonOpenLessons).toHaveBeenCalledTimes(1);
  expect(screen.queryByRole("button", { name: READ_IT })).toBeNull();
  // The lesson closes: its screen unmounts, and its own cleanup stops its tracker, queueing its last intervals.
  api.lessonOpenLessons.mockResolvedValueOnce(lessons(lesson({ newReply: false })));
  view.rerender(tree(false));
  await act(async () => { await Promise.resolve(); await Promise.resolve(); });
  // Not read while those intervals are on their way: the sidecar would not yet know the lesson was on screen.
  expect(api.lessonOpenLessons).toHaveBeenCalledTimes(1);
  expect(screen.queryByRole("button", { name: READ_IT })).toBeNull();
  await act(async () => { answers[0](); });
  await waitFor(() => expect(send).toHaveBeenCalledTimes(2));
  expect(api.lessonOpenLessons).toHaveBeenCalledTimes(1);
  await act(async () => { answers[1](); });
  await waitFor(() => expect(api.lessonOpenLessons).toHaveBeenCalledTimes(2));
  await waitFor(() => expect(screen.getByRole("button", { name: "Continue" })).toBeTruthy());
  expect(screen.queryByRole("button", { name: READ_IT })).toBeNull();
  expect(screen.getByTestId("continue-lesson").textContent).toContain("Continue your lesson on Eigenvalues");
});

it("from a return until a read succeeds, the row says only Continue; a failed read keeps it so", async () => {
  api.lessonOpenLessons.mockResolvedValueOnce(lessons(lesson({ newReply: true })));
  await act(async () => { render(<ContinueLessonCard onStartLesson={vi.fn()} onError={vi.fn()} />); });
  expect(screen.getByRole("button", { name: READ_IT })).toBeTruthy();
  // Back to the window: the read is on its way; whether a check begun meanwhile holds the lesson is not known.
  let fail!: (error: Error) => void;
  api.lessonOpenLessons.mockImplementationOnce(() => new Promise((_resolve, reject) => { fail = reject; }));
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  await waitFor(() => expect(api.lessonOpenLessons).toHaveBeenCalledTimes(2));
  expect(screen.getByTestId("continue-lesson").textContent).toContain("Continue your lesson on Eigenvalues");
  expect(screen.queryByRole("button", { name: READ_IT })).toBeNull();
  // It fails: the row stays (Continue, Close it), the claim stays held back.
  await act(async () => { fail(new Error("sidecar busy")); });
  expect(screen.getByRole("button", { name: "Continue" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "Close it" })).toBeTruthy();
  expect(screen.queryByRole("button", { name: READ_IT })).toBeNull();
  // A later read that succeeds says it again.
  api.lessonOpenLessons.mockResolvedValueOnce(lessons(lesson({ newReply: true })));
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  await screen.findByRole("button", { name: READ_IT });
});

it("closing a lesson with nothing on its way reads again at once", async () => {
  api.lessonOpenLessons.mockResolvedValueOnce(lessons(lesson({ newReply: true })));
  const props = { onStartLesson: vi.fn(), onError: vi.fn() };
  const view = render(<ContinueLessonCard {...props} lessonOpen={false} />);
  await screen.findByRole("button", { name: READ_IT });
  view.rerender(<ContinueLessonCard {...props} lessonOpen />);
  api.lessonOpenLessons.mockResolvedValueOnce(lessons(lesson({ newReply: false })));
  view.rerender(<ContinueLessonCard {...props} lessonOpen={false} />);
  await screen.findByRole("button", { name: "Continue" });
  expect(api.lessonOpenLessons).toHaveBeenCalledTimes(2);
});

it("returning to the window reads them again", async () => {
  api.lessonOpenLessons.mockResolvedValueOnce(lessons(lesson({ newReply: false })));
  await act(async () => { render(<ContinueLessonCard onStartLesson={vi.fn()} onError={vi.fn()} />); });
  expect(screen.getByRole("button", { name: "Continue" })).toBeTruthy();
  // The lesson answered while the window was away.
  api.lessonOpenLessons.mockResolvedValueOnce(lessons(lesson({ newReply: true })));
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  await screen.findByRole("button", { name: READ_IT });
  expect(api.lessonOpenLessons).toHaveBeenCalledTimes(2);
  // A visible window coming back reads too; a hidden one does not.
  api.lessonOpenLessons.mockResolvedValueOnce(lessons(lesson({ newReply: false })));
  await act(async () => { document.dispatchEvent(new Event("visibilitychange")); });
  await screen.findByRole("button", { name: "Continue" });
  expect(api.lessonOpenLessons).toHaveBeenCalledTimes(3);
});

it("a window coming back while a lesson is open over Today reads nothing", async () => {
  api.lessonOpenLessons.mockResolvedValue(lessons(lesson({ newReply: true })));
  const props = { onStartLesson: vi.fn(), onError: vi.fn() };
  const view = render(<ContinueLessonCard {...props} />);
  await screen.findByRole("button", { name: READ_IT });
  view.rerender(<ContinueLessonCard {...props} lessonOpen />);
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  expect(api.lessonOpenLessons).toHaveBeenCalledTimes(1);
});

it("a return while a read is on its way is read once more after it, and the later answer is shown", async () => {
  api.lessonOpenLessons.mockResolvedValueOnce(lessons(lesson({ newReply: true })));
  await act(async () => { render(<ContinueLessonCard onStartLesson={vi.fn()} onError={vi.fn()} />); });
  let slow!: (value: unknown) => void;
  api.lessonOpenLessons.mockImplementationOnce(() => new Promise((resolve) => { slow = resolve; }));
  await act(async () => { window.dispatchEvent(new Event("focus")); document.dispatchEvent(new Event("visibilitychange")); });
  await waitFor(() => expect(api.lessonOpenLessons).toHaveBeenCalledTimes(2));
  // Another return while that read is on its way: one more read after it, not one per signal.
  api.lessonOpenLessons.mockResolvedValueOnce(lessons(lesson({ newReply: false })));
  await act(async () => { window.dispatchEvent(new Event("focus")); window.dispatchEvent(new Event("focus")); });
  await act(async () => { slow(lessons(lesson({ newReply: true }))); });
  await waitFor(() => expect(api.lessonOpenLessons).toHaveBeenCalledTimes(3));
  await screen.findByRole("button", { name: "Continue" });
  expect(screen.queryByRole("button", { name: READ_IT })).toBeNull();
});

it("says the new reply in plain words", async () => {
  api.lessonOpenLessons.mockResolvedValue(lessons(lesson({ newReply: true }), lesson({ lessonId: "les2", title: "A lesson", held: true })));
  await act(async () => { render(<ContinueLessonCard onStartLesson={vi.fn()} onError={vi.fn()} />); });
  expect(findJargon(screen.getByTestId("continue-lesson-card").textContent ?? "")).toEqual([]);
});
