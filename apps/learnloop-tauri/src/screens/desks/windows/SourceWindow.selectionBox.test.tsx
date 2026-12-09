// The selection box over a passage in a source window on a desk, after the beginner's re-walk (UX-148): highlight and
// note are its first choices, visible without opening the list; note opens the note editor for that passage; typing
// filters the list of actions; the box stays inside the window, and a wheel over it never scrolls the book behind it.
import { cleanup, fireEvent, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { answers, inputsOf, memoryStorage, mountRealDesk, oneDesk, resetSidecar, settleDesk } from "../../../fixtures/desks/realDesk";
import { FIXTURE_SOURCES } from "../../../fixtures/desks/sources";
import { readerIntentContractFixture } from "../../../fixtures/readerIntentContract";
import { findJargon } from "../../../copy/denyList";
import { INTENT_COPY } from "../../reader/intentPalette";

vi.mock("@tauri-apps/api/core", () => ({
  invoke: async (command: string, args?: unknown) => (await import("../../../fixtures/desks/realDesk")).core.invoke(command, args as never),
  convertFileSrc: (path: string) => path,
}));
vi.mock("../../../components/PdfReaderPane", () => ({ PdfReaderPane: () => null }));

const { book } = FIXTURE_SOURCES;
const FIRST = `${book.extractionId}_s1_1`;
const BOX = "What do you want to do with this?";
const BOOK_WINDOW = { windowId: "w_book", pane: 0, kind: "source", active: true, view: {}, content: { kind: "source", sourceId: book.sourceId, extractionId: book.extractionId, view: "render" } };

beforeEach(() => {
  resetSidecar();
  vi.stubGlobal("localStorage", memoryStorage());
  vi.stubGlobal("ResizeObserver", class { observe() {} unobserve() {} disconnect() {} });
  Element.prototype.scrollIntoView = vi.fn();
  answers.set("reader_prompt_contract", () => ({
    version: "fixture", context: "reader", readerEnabled: true, notSocraticByDefault: true, defaultAnswerMode: "answer_directly",
    answerModes: ["answer_directly", "help_me_reason"], mayReveal: [], manifestIncludes: [], manifestNeverIncludes: [], citations: "spans",
    exposureOnCommit: "none", inquiryEnabled: true, intent: readerIntentContractFixture, activeReading: { foldBlocks: 2 },
  }));
  answers.set("reader_intent_outcome", () => ({ routingId: "r", recorded: true }));
});
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  window.getSelection()?.removeAllRanges();
});

const winEl = () => document.querySelector<HTMLElement>('[data-desk-window="w_book"]')!;
const blockIn = (spanId: string) => winEl().querySelector<HTMLElement>(`[data-span-id="${spanId}"]`)!;
const boxEl = () => winEl().querySelector<HTMLElement>("[data-intent-box]")!;

async function openAndSelect(before: () => void = () => undefined) {
  mountRealDesk({ state: oneDesk([[BOOK_WINDOW as never]]) });
  await settleDesk(0, 20);
  await waitFor(() => expect(blockIn(FIRST)).toBeTruthy());
  before();
  const range = document.createRange();
  range.selectNodeContents(blockIn(FIRST));
  window.getSelection()!.removeAllRanges();
  window.getSelection()!.addRange(range);
  fireEvent.mouseUp(blockIn(FIRST));
  return (await within(winEl()).findByRole("textbox", { name: BOX })) as HTMLInputElement;
}

it("highlight and note are the box's first choices, shown before any list is opened", async () => {
  await openAndSelect();
  const box = boxEl();
  expect(within(box).queryByRole("group", { name: INTENT_COPY.paletteLabel })).toBeNull();
  const highlight = within(box).getByRole("button", { name: "highlight" });
  const note = within(box).getByRole("button", { name: "note" });
  // First: before the key line that offers asking and the rest of the actions.
  const keys = within(box).getByText(INTENT_COPY.keys);
  expect(highlight.compareDocumentPosition(note) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  expect(note.compareDocumentPosition(keys) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  fireEvent.click(highlight);
  await settleDesk(0, 6);
  expect(inputsOf("reader_capture")).toEqual([expect.objectContaining({ action: "highlight", learnerText: "" })]);
});

it("note opens the note editor for that passage, and what is written there is saved on it", async () => {
  await openAndSelect();
  fireEvent.click(within(boxEl()).getByRole("button", { name: "note" }));
  await settleDesk(0, 8);
  expect(inputsOf("reader_capture")).toEqual([expect.objectContaining({ action: "highlight", learnerText: "" })]);
  // The box is gone, so nothing covers the editor; the editor is open under the passage, with the focus in it.
  expect(winEl().querySelector("[data-intent-box]")).toBeNull();
  const card = within(winEl()).getByRole("group", { name: "your notes on this passage" });
  const editor = await within(card).findByPlaceholderText("your note…");
  expect(document.activeElement).toBe(editor);
  fireEvent.change(editor, { target: { value: "the soul of statistics" } });
  fireEvent.click(within(card).getByRole("button", { name: "save ↵" }));
  await settleDesk(0, 6);
  expect(inputsOf("reader_edit_annotation")).toEqual([expect.objectContaining({ learnerText: "the soul of statistics" })]);
});

it("typing filters the list of actions to those it names; other words keep the whole list", async () => {
  const input = await openAndSelect();
  fireEvent.change(input, { target: { value: "remember" } });
  fireEvent.keyDown(input, { key: "Tab" });
  const palette = await within(winEl()).findByRole("group", { name: INTENT_COPY.paletteLabel });
  const rows = () => Array.from(palette.querySelectorAll<HTMLElement>("[data-intent-action]")).map((row) => row.textContent);
  expect(rows()).toEqual(["help me remember", "not worth remembering"]);
  fireEvent.change(input, { target: { value: "high" } });
  expect(rows()).toEqual(["highlight"]);
  // Words that name no action are a question or a note: every action stays on offer for them.
  fireEvent.change(input, { target: { value: "why are the weights positive?" } });
  expect(rows().length).toBeGreaterThan(10);
});

it("the box stays inside the window when its list opens near the window's foot", async () => {
  // The window's text shows 400 px; the selection sits near its foot; the box with its list is 300 px tall.
  let host: HTMLElement | null = null;
  const input = await openAndSelect(() => {
    host = blockIn(FIRST).closest<HTMLElement>(".ll-scroll")!;
    vi.spyOn(host, "clientHeight", "get").mockReturnValue(400);
    vi.spyOn(host, "getBoundingClientRect").mockReturnValue({ top: 0, bottom: 400, left: 0, right: 600, width: 600, height: 400, x: 0, y: 0, toJSON: () => ({}) });
    vi.spyOn(blockIn(FIRST), "getBoundingClientRect").mockReturnValue({ top: 350, bottom: 370, left: 40, right: 500, width: 460, height: 20, x: 40, y: 350, toJSON: () => ({}) });
    const realHeight = Object.getOwnPropertyDescriptor(HTMLElement.prototype, "offsetHeight")!;
    vi.spyOn(HTMLElement.prototype, "offsetHeight", "get").mockImplementation(function (this: HTMLElement) {
      return this.hasAttribute("data-intent-box") ? 300 : (realHeight.get!.call(this) as number);
    });
  });
  expect(boxEl().parentElement).toBe(host);
  fireEvent.keyDown(input, { key: "Tab" });
  await within(winEl()).findByRole("group", { name: INTENT_COPY.paletteLabel });
  await settleDesk(0, 4);
  const top = parseFloat(boxEl().style.top);
  expect(top).toBeGreaterThanOrEqual(0);
  expect(top + 300).toBeLessThanOrEqual(400);
});

it("with no room for the whole box on either side, the list shrinks to the larger side and never covers the selection", async () => {
  // The reviewer's case: a 400 px window, the selection at 180-200 px, the box with its list 300 px tall (its list 260).
  const input = await openAndSelect(() => {
    const host = blockIn(FIRST).closest<HTMLElement>(".ll-scroll")!;
    vi.spyOn(host, "clientHeight", "get").mockReturnValue(400);
    vi.spyOn(host, "getBoundingClientRect").mockReturnValue({ top: 0, bottom: 400, left: 0, right: 600, width: 600, height: 400, x: 0, y: 0, toJSON: () => ({}) });
    vi.spyOn(blockIn(FIRST), "getBoundingClientRect").mockReturnValue({ top: 180, bottom: 200, left: 40, right: 500, width: 460, height: 20, x: 40, y: 180, toJSON: () => ({}) });
    const realHeight = Object.getOwnPropertyDescriptor(HTMLElement.prototype, "offsetHeight")!;
    vi.spyOn(HTMLElement.prototype, "offsetHeight", "get").mockImplementation(function (this: HTMLElement) {
      if (this.hasAttribute("data-intent-box")) return 300;
      if (this.classList.contains("ll-intent-menu-rows")) return 260;
      return realHeight.get!.call(this) as number;
    });
  });
  fireEvent.keyDown(input, { key: "Tab" });
  await within(winEl()).findByRole("group", { name: INTENT_COPY.paletteLabel });
  await settleDesk(0, 4);
  const top = parseFloat(boxEl().style.top);
  const maxHeight = parseFloat(boxEl().style.maxHeight);
  // Below the selection (186 px free there, 166 above), kept to that room: the selection stays in sight.
  expect(top).toBeGreaterThanOrEqual(200);
  expect(maxHeight).toBeGreaterThan(0);
  expect(top + maxHeight).toBeLessThanOrEqual(400);
});

it("a wheel over the box never scrolls the book behind it; its list, while it can scroll that way, takes the wheel", async () => {
  const input = await openAndSelect();
  fireEvent.keyDown(input, { key: "Tab" });
  await within(winEl()).findByRole("group", { name: INTENT_COPY.paletteLabel });
  const rows = boxEl().querySelector<HTMLElement>(".ll-intent-menu-rows")!;
  // The list holds 600 px of rows in 200 px.
  vi.spyOn(rows, "scrollHeight", "get").mockReturnValue(600);
  vi.spyOn(rows, "clientHeight", "get").mockReturnValue(200);
  const row = rows.querySelector<HTMLElement>("[data-intent-action]")!;
  const wheel = (target: HTMLElement, deltaY: number) => {
    const event = new WheelEvent("wheel", { deltaY, bubbles: true, cancelable: true });
    target.dispatchEvent(event);
    return event.defaultPrevented;
  };
  // Over the words: the book behind never moves.
  expect(wheel(input, 120)).toBe(true);
  // At the list's top: down scrolls the list (left to the browser); up would go on to the book, so it stops here.
  rows.scrollTop = 0;
  expect(wheel(row, 120)).toBe(false);
  expect(wheel(row, -120)).toBe(true);
  // At the list's foot: down would go on to the book; up scrolls the list.
  rows.scrollTop = 400;
  expect(wheel(row, 120)).toBe(true);
  expect(wheel(row, -120)).toBe(false);
});

it("its words, as the box shows them, are plain", async () => {
  const input = await openAndSelect();
  fireEvent.keyDown(input, { key: "Tab" });
  await within(winEl()).findByRole("group", { name: INTENT_COPY.paletteLabel });
  const shown = boxEl().querySelector<HTMLElement>("[data-intent-first]")!.textContent ?? "";
  expect(shown).toBe("highlightnote");
  // Everything the open box says, its first choices and its list included.
  expect(findJargon(boxEl().textContent ?? "")).toEqual([]);
});
