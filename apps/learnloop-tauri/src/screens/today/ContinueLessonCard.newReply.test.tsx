// Today's lesson row when the lesson answered after the learner last had it on screen: "Your lesson on X has a new
// reply" with "Read it", which opens the lesson exactly as Continue does. Nothing new for a held lesson. The row is
// read again when the lesson over Today closes (after that lesson screen's last activity is delivered) and when the
// window comes back, so the label goes once the reply has been on screen.
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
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

it("closing the lesson overlay reads the lessons again and the label goes", async () => {
  api.lessonOpenLessons.mockResolvedValueOnce(lessons(lesson({ newReply: true })));
  const props = { onStartLesson: vi.fn(), onError: vi.fn() };
  const view = render(<ContinueLessonCard {...props} />);
  await screen.findByRole("button", { name: READ_IT });
  // The lesson opens over Today: nothing is read meanwhile.
  view.rerender(<ContinueLessonCard {...props} lessonOpen />);
  expect(api.lessonOpenLessons).toHaveBeenCalledTimes(1);
  // The lesson screen closes with its last intervals still on their way (its close issued them behind a send
  // already pending).
  let releaseEarlier!: () => void;
  let releaseLast!: () => void;
  const sends: string[] = [];
  const send = vi.fn((batch: { intervals: unknown[] }) => new Promise<void>((resolve) => {
    sends.push(`batch of ${batch.intervals.length}`);
    if (!releaseEarlier) releaseEarlier = resolve;
    else releaseLast = resolve;
  }));
  let clock = Date.parse("2026-12-13T10:00:00.000Z");
  const tracker = createLessonActivity({ lessonId: "les1", send, now: () => clock, screenSession: "s1", held: [] });
  clock += 20_000;
  tracker.flush();
  clock += 5_000;
  tracker.stop();
  expect(send).toHaveBeenCalledTimes(1);
  api.lessonOpenLessons.mockResolvedValueOnce(lessons(lesson({ newReply: false })));
  view.rerender(<ContinueLessonCard {...props} lessonOpen={false} />);
  await act(async () => { await Promise.resolve(); });
  // Not read while the screen's intervals are still on their way: the sidecar would not yet know the lesson was on
  // screen, and the label would linger.
  expect(api.lessonOpenLessons).toHaveBeenCalledTimes(1);
  await act(async () => { releaseEarlier(); await Promise.resolve(); });
  await waitFor(() => expect(send).toHaveBeenCalledTimes(2));
  expect(api.lessonOpenLessons).toHaveBeenCalledTimes(1);
  await act(async () => { releaseLast(); });
  await waitFor(() => expect(api.lessonOpenLessons).toHaveBeenCalledTimes(2));
  expect(sends).toEqual(["batch of 1", "batch of 1"]);
  await waitFor(() => expect(screen.getByRole("button", { name: "Continue" })).toBeTruthy());
  expect(screen.queryByRole("button", { name: READ_IT })).toBeNull();
  expect(screen.getByTestId("continue-lesson").textContent).toContain("Continue your lesson on Eigenvalues");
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

it("only the latest read is shown", async () => {
  api.lessonOpenLessons.mockResolvedValueOnce(lessons(lesson({ newReply: true })));
  await act(async () => { render(<ContinueLessonCard onStartLesson={vi.fn()} onError={vi.fn()} />); });
  let slow!: (value: unknown) => void;
  api.lessonOpenLessons.mockImplementationOnce(() => new Promise((resolve) => { slow = resolve; }));
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  api.lessonOpenLessons.mockResolvedValueOnce(lessons(lesson({ newReply: false })));
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  await screen.findByRole("button", { name: "Continue" });
  // The earlier, slower answer arrives last and changes nothing.
  await act(async () => { slow(lessons(lesson({ newReply: true }))); });
  expect(screen.getByRole("button", { name: "Continue" })).toBeTruthy();
  expect(screen.queryByRole("button", { name: READ_IT })).toBeNull();
});

it("says the new reply in plain words", async () => {
  api.lessonOpenLessons.mockResolvedValue(lessons(lesson({ newReply: true }), lesson({ lessonId: "les2", title: "A lesson", held: true })));
  await act(async () => { render(<ContinueLessonCard onStartLesson={vi.fn()} onError={vi.fn()} />); });
  expect(findJargon(screen.getByTestId("continue-lesson-card").textContent ?? "")).toEqual([]);
});
