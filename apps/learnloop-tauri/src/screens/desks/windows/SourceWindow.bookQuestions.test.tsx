// The book's questions, said in the Reader (UX-148's companion finding from the beginner's re-walk): while the open
// book is being got ready for questions, or its questions are being written, the source window says so in Today's own
// words, from the same card Today reads; once some can be asked, it says they are ready and that they are on Today.
// The card is read again while the wait lasts, at the cadence the Reader already reads a book's readiness, and not
// once it ends.
import { cleanup, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import type { SourceLibraryCard, SourceStatusLineDto } from "../../../api/dto";
import { answers, inputsOf, memoryStorage, mountRealDesk, oneDesk, resetSidecar, settleDesk } from "../../../fixtures/desks/realDesk";
import { FIXTURE_LIBRARY, FIXTURE_SOURCES } from "../../../fixtures/desks/sources";
import { findJargon } from "../../../copy/denyList";
import { READINESS_POLL_MS } from "../../reader/PreparingView";

vi.mock("@tauri-apps/api/core", () => ({
  invoke: async (command: string, args?: unknown) => (await import("../../../fixtures/desks/realDesk")).core.invoke(command, args as never),
  convertFileSrc: (path: string) => path,
}));
vi.mock("../../../components/PdfReaderPane", () => ({ PdfReaderPane: () => null }));

const { book } = FIXTURE_SOURCES;
const BOOK_WINDOW = { windowId: "w_book", pane: 0, kind: "source", active: true, view: {}, content: { kind: "source", sourceId: book.sourceId, extractionId: book.extractionId, view: "render" } };
const BUILDING: SourceStatusLineDto = { text: "Getting it ready for questions", tone: "working", action: null, details: null, progress: { done: 9, total: 10 }, minutes: null };
const QUESTIONS = { count: 3, itemIds: ["i1", "i2", "i3"], sections: ["1 Softmax"], writing: [], failed: [], toLookAt: 0, sectionCount: 3 };
const READY: SourceStatusLineDto = { text: "3 questions ready", tone: "quiet", action: null, details: null, questions: QUESTIONS };

let line: SourceStatusLineDto | null = null;

beforeEach(() => {
  resetSidecar();
  vi.useFakeTimers({ toFake: ["setInterval", "clearInterval"] });
  vi.stubGlobal("localStorage", memoryStorage());
  vi.stubGlobal("ResizeObserver", class { observe() {} unobserve() {} disconnect() {} });
  Element.prototype.scrollIntoView = vi.fn();
  answers.set("get_source_library", () => ({
    version: 1,
    sources: FIXTURE_LIBRARY.map((card): SourceLibraryCard => (card.sourceId === book.sourceId ? { ...card, statusLine: line } : card)),
  }));
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

const winEl = () => document.querySelector<HTMLElement>('[data-desk-window="w_book"]')!;
const said = () => winEl().querySelector<HTMLElement>("[data-book-questions]");

it("says the book is being got ready for questions, then that they are ready and on Today", async () => {
  line = BUILDING;
  mountRealDesk({ state: oneDesk([[BOOK_WINDOW as never]]) });
  await settleDesk(0, 20);
  await waitFor(() => expect(said()).not.toBeNull());
  expect(within(said()!).getByText("Getting “Softmax, a short book” ready for questions · 9 of 10 steps done")).toBeTruthy();
  expect(said()!.textContent).toContain("Questions are written from the parts you read. Keep reading meanwhile.");
  // The build ends: the next read of the card, at the Reader's readiness cadence, says the questions are ready.
  line = READY;
  const reads = inputsOf("get_source_library").length;
  vi.advanceTimersByTime(READINESS_POLL_MS);
  await settleDesk(0, 8);
  expect(inputsOf("get_source_library").length).toBeGreaterThan(reads);
  await waitFor(() => expect(said()!.textContent).toContain("3 questions on “Softmax, a short book” are ready. They're on Today."));
  // Ready is not a wait: the card is not read again.
  const after = inputsOf("get_source_library").length;
  vi.advanceTimersByTime(READINESS_POLL_MS * 3);
  await settleDesk(0, 4);
  expect(inputsOf("get_source_library").length).toBe(after);
});

it("a book with nothing on the way and no questions says nothing", async () => {
  line = null;
  mountRealDesk({ state: oneDesk([[BOOK_WINDOW as never]]) });
  await settleDesk(0, 20);
  await waitFor(() => expect(winEl().querySelector("[data-window-source-bar]")).not.toBeNull());
  expect(said()).toBeNull();
});

it("its words are plain", () => {
  for (const words of ["3 questions on “Softmax, a short book” are ready. They're on Today.", "1 question on “A” is ready. It's on Today."]) {
    expect(findJargon(words)).toEqual([]);
  }
});
