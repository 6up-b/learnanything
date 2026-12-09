// The book's questions, said in the Reader (UX-185, from the beginner's re-walk): while the open book is being got
// ready for questions, or its questions are being written, the source window says so in Today's own words, from the
// same card Today reads; once some can be asked, it says they are ready and that they are on Today.
//
// After the review: the card is kept current by one watch shared by every window on screen (one read per interval
// however many windows wait, none while the document is hidden, an honest line when the read fails), and read once
// at once after something the learner did that can change it (reading that queued questions, an answer), so a line
// can start for a book that had nothing under way.
import { act, cleanup, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import type { SourceLibraryCard, SourceStatusLineDto } from "../../../api/dto";
import { api } from "../../../api/client";
import { getOrFetch } from "../../../api/queryCache";
import { answers, inputsOf, memoryStorage, mountRealDesk, oneDesk, resetSidecar, settleDesk } from "../../../fixtures/desks/realDesk";
import { FIXTURE_LIBRARY, FIXTURE_SOURCES } from "../../../fixtures/desks/sources";
import { READINESS_POLL_MS } from "../../reader/bookCardWatch";
import { findJargon } from "../../../copy/denyList";

vi.mock("@tauri-apps/api/core", () => ({
  invoke: async (command: string, args?: unknown) => (await import("../../../fixtures/desks/realDesk")).core.invoke(command, args as never),
  convertFileSrc: (path: string) => path,
}));
vi.mock("../../../components/PdfReaderPane", () => ({ PdfReaderPane: () => null }));

const { book, paper } = FIXTURE_SOURCES;
const BOOK_WINDOW = { windowId: "w_book", pane: 0, kind: "source", active: true, view: {}, content: { kind: "source", sourceId: book.sourceId, extractionId: book.extractionId, view: "render" } };
const PAPER_WINDOW = { windowId: "w_paper", pane: 0, kind: "source", active: false, view: {}, content: { kind: "source", sourceId: paper.sourceId, extractionId: paper.extractionId, view: "render" } };
const BUILDING: SourceStatusLineDto = { text: "Getting it ready for questions", tone: "working", action: null, details: null, progress: { done: 9, total: 10 }, minutes: null };
const QUESTIONS = { count: 3, itemIds: ["i1", "i2", "i3"], sections: ["1 Softmax"], writing: [], failed: [], toLookAt: 0, sectionCount: 3 };
const READY: SourceStatusLineDto = { text: "3 questions ready", tone: "quiet", action: null, details: null, questions: QUESTIONS };
const BUILT: SourceStatusLineDto = { text: "Questions come up as you read", tone: "quiet", action: null, details: null,
  questions: { count: 0, itemIds: [], sections: [], writing: [], failed: [], toLookAt: 0, sectionCount: 3 } };
const WRITING: SourceStatusLineDto = { ...BUILT, questions: { ...BUILT.questions!, writing: ["1 Softmax"] } };

const lines = new Map<string, SourceStatusLineDto | null>();
let libraryFails = false;

beforeEach(() => {
  resetSidecar();
  lines.clear();
  libraryFails = false;
  vi.useFakeTimers({ toFake: ["setInterval", "clearInterval"] });
  vi.stubGlobal("localStorage", memoryStorage());
  vi.stubGlobal("ResizeObserver", class { observe() {} unobserve() {} disconnect() {} });
  Element.prototype.scrollIntoView = vi.fn();
  answers.set("get_source_library", () => {
    if (libraryFails) throw { code: "sidecar_unavailable", message: "LearnLoop is not running", retryable: true };
    return { version: 1, sources: FIXTURE_LIBRARY.map((card): SourceLibraryCard => (lines.has(card.sourceId) ? { ...card, statusLine: lines.get(card.sourceId) ?? null } : card)) };
  });
});
afterEach(() => {
  cleanup();
  Object.defineProperty(document, "hidden", { configurable: true, value: false });
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

const winEl = (id = "w_book") => document.querySelector<HTMLElement>(`[data-desk-window="${id}"]`)!;
const said = (id = "w_book") => winEl(id)?.querySelector<HTMLElement>("[data-book-questions]") ?? null;
const reads = () => inputsOf("get_source_library").length;

/** Time passes in small steps, each letting the reads it started answer. */
async function pass(ms: number) {
  for (let left = ms; left > 0; left -= 500) {
    vi.advanceTimersByTime(Math.min(500, left));
    await settleDesk(0, 2);
  }
}

it("says the book is being got ready for questions, then that they are ready and on Today", async () => {
  lines.set(book.sourceId, BUILDING);
  mountRealDesk({ state: oneDesk([[BOOK_WINDOW as never]]) });
  await settleDesk(0, 20);
  await waitFor(() => expect(said()).not.toBeNull());
  expect(within(said()!).getByText("Getting “Softmax, a short book” ready for questions · 9 of 10 steps done")).toBeTruthy();
  expect(said()!.textContent).toContain("Questions are written from the parts you read. Keep reading meanwhile.");
  expect(findJargon(said()!.textContent ?? "")).toEqual([]);
  // The build ends: the next read of the card, at the Reader's readiness cadence, says the questions are ready.
  lines.set(book.sourceId, READY);
  const before = reads();
  await pass(READINESS_POLL_MS);
  expect(reads()).toBeGreaterThan(before);
  await waitFor(() => expect(said()!.textContent).toContain("3 questions on “Softmax, a short book” are ready. They're on Today."));
  expect(findJargon(said()!.textContent ?? "")).toEqual([]);
  // Ready is not a wait: the card is not read again.
  const after = reads();
  await pass(READINESS_POLL_MS * 3);
  expect(reads()).toBe(after);
});

it("a book with nothing on the way and no questions says nothing", async () => {
  mountRealDesk({ state: oneDesk([[BOOK_WINDOW as never]]) });
  await settleDesk(0, 20);
  await waitFor(() => expect(winEl().querySelector("[data-window-source-bar]")).not.toBeNull());
  expect(said()).toBeNull();
});

it("two windows waiting at once share one read per interval, even when they began waiting at different times", async () => {
  lines.set(book.sourceId, BUILDING);
  mountRealDesk({ state: oneDesk([[BOOK_WINDOW as never], [PAPER_WINDOW as never]]) });
  await settleDesk(0, 20);
  await waitFor(() => expect(said()).not.toBeNull());
  // Half an interval later the paper's questions start too.
  await pass(READINESS_POLL_MS / 2);
  lines.set(paper.sourceId, BUILDING);
  await act(async () => {
    await getOrFetch(["get_source_library"], () => api.getSourceLibrary(), { force: true });
  });
  await settleDesk(0, 4);
  await waitFor(() => expect(said("w_paper")).not.toBeNull());
  const before = reads();
  await pass(READINESS_POLL_MS * 3);
  expect(reads() - before).toBeLessThanOrEqual(3);
});

it("nothing is read while the document is hidden", async () => {
  lines.set(book.sourceId, BUILDING);
  mountRealDesk({ state: oneDesk([[BOOK_WINDOW as never]]) });
  await settleDesk(0, 20);
  await waitFor(() => expect(said()).not.toBeNull());
  Object.defineProperty(document, "hidden", { configurable: true, value: true });
  document.dispatchEvent(new Event("visibilitychange"));
  const before = reads();
  await pass(READINESS_POLL_MS * 3);
  expect(reads()).toBe(before);
});

it("a read that fails says so instead of a waiting line, tries again more slowly, and recovers", async () => {
  lines.set(book.sourceId, BUILDING);
  mountRealDesk({ state: oneDesk([[BOOK_WINDOW as never]]) });
  await settleDesk(0, 20);
  await waitFor(() => expect(said()).not.toBeNull());
  libraryFails = true;
  await pass(READINESS_POLL_MS);
  await waitFor(() => expect(said()!.textContent).toContain("Couldn't check on this book's questions just now. Trying again."));
  expect(said()!.textContent).not.toContain("ready for questions");
  expect(findJargon(said()!.textContent ?? "")).toEqual([]);
  const before = reads();
  await pass(READINESS_POLL_MS * 6);
  // Backing off: fewer reads than intervals.
  expect(reads() - before).toBeLessThan(6);
  libraryFails = false;
  await pass(READINESS_POLL_MS * 16);
  await waitFor(() => expect(said()!.textContent).toContain("ready for questions"));
});

it("a line starts for a built book once reading queues its questions, with no poll running before", async () => {
  lines.set(book.sourceId, BUILT);
  answers.set("reader_mark_section_progress", () => ({ version: 1, progress: {}, enqueuedGeneration: false, batchId: null, waitingForBuild: false, queuedFromReading: true }));
  mountRealDesk({ state: oneDesk([[BOOK_WINDOW as never]]) });
  await settleDesk(0, 20);
  await waitFor(() => expect(winEl().querySelector("[data-window-source-bar]")).not.toBeNull());
  expect(said()).toBeNull();
  const before = reads();
  await pass(READINESS_POLL_MS * 2);
  expect(reads()).toBe(before);
  // The learner's reading qualifies a topic: the sidecar queues its first questions and says so.
  lines.set(book.sourceId, WRITING);
  await act(async () => {
    await api.readerNoteReadingProgress({ extractionId: book.extractionId, sectionId: `${book.extractionId}_s1`, seenSpanIds: [`${book.extractionId}_s1_1`] });
  });
  await settleDesk(0, 6);
  await waitFor(() => expect(said()?.textContent).toContain("Writing questions from"));
});

it("a ready count follows the questions answered", async () => {
  lines.set(book.sourceId, READY);
  answers.set("submit_attempt", () => ({ attemptId: "a1" }));
  mountRealDesk({ state: oneDesk([[BOOK_WINDOW as never]]) });
  await settleDesk(0, 20);
  await waitFor(() => expect(said()?.textContent).toContain("3 questions"));
  lines.set(book.sourceId, { ...READY, questions: { ...QUESTIONS, laterItemIds: ["i1"] } });
  await act(async () => {
    await api.submitAttempt({ practiceItemId: "i1" } as never);
  });
  await settleDesk(0, 6);
  await waitFor(() => expect(said()?.textContent).toContain("2 questions on “Softmax, a short book” are ready."));
});
