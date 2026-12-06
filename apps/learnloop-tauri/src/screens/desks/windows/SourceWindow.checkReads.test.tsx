// A book's window while an inline check begins, opens and closes, through the real desks (the shell, the source
// window, the app's api client and its query cache, over the fixture sidecar):
//
// * one read generation: the check's state change starts a new one before any window fetches, so a read cached
//   before the begin (a warm cache) is never served after it, and a read still out when the generation moves is
//   replaced by one at the current generation; the same at the close. The cache is not cleared by the test.
// * no remount: the window reads again in place, so text the learner is typing (a note being edited) stays, is not
//   saved empty when the note becomes held, and is saved as typed.
import { act, cleanup, fireEvent, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import type { CheckCardDto, ReaderRenderViewDto } from "../../../api/dto";
import { answers, inputsOf, memoryStorage, mountRealDesk, oneDesk, resetSidecar, settleDesk } from "../../../fixtures/desks/realDesk";
import { FIXTURE_SOURCES, FIXTURE_VIEWS } from "../../../fixtures/desks/sources";
import { CheckDesk, type CheckTransport } from "../checks/controller";

vi.mock("@tauri-apps/api/core", () => ({
  invoke: async (command: string, args?: unknown) => (await import("../../../fixtures/desks/realDesk")).core.invoke(command, args as never),
  convertFileSrc: (path: string) => path,
}));
vi.mock("../../../components/PdfReaderPane", () => ({ PdfReaderPane: () => null }));

const { book } = FIXTURE_SOURCES;
const VIEW = FIXTURE_VIEWS[book.sourceId];
const FIRST = `${book.extractionId}_s1_1`;
const WORDS = "PLANTWHOLEWORDS the passage as read before the check";
const BOOK_WINDOW = { windowId: "w_book", pane: 0, kind: "source", active: true, view: {}, content: { kind: "source", sourceId: book.sourceId, extractionId: book.extractionId, view: "render" } };

/** The book as the server sends it: whole, or (while the check is cold) its first passage a placeholder. */
function view(cold: boolean): ReaderRenderViewDto {
  return { ...VIEW, blocks: VIEW.blocks.map((block) => (block.spanId !== FIRST ? block
    : cold ? { ...block, markdown: "", checkHidden: true } as typeof block : { ...block, markdown: WORDS })) };
}

const backend = { cold: false, hold: null as null | Promise<void>, note: "scores are not trust" };

function noteHead() {
  return {
    annotation: { id: "ann_note" },
    version: backend.cold ? { annotationType: "interpretation", learnerText: "", checkHidden: true } : { annotationType: "interpretation", learnerText: backend.note },
    anchor: { status: "exact", extractionId: book.extractionId },
    segments: [{ spanId: FIRST, exactQuote: "a score", geometryJson: null }],
    placement: { state: "here", flagSpanId: null, segments: [{ spanId: FIRST, codepointStart: 0, codepointEnd: 10, exactQuote: "A classifi" }] },
  };
}

function card(): CheckCardDto {
  return {
    administrationToken: "cad_1", commitmentId: "cm_1", itemRef: "pi_1", contractHash: "h", cold: true, state: "open",
    protection: { veilSetId: "cvs_1", method: "structural", groups: [], opened: [], veiled: [] },
    prompt: { prompt: "What is the gradient of the loss?" }, host: null,
  };
}

function checks(): CheckDesk {
  let n = 0;
  const transport: CheckTransport = {
    dueFor: async () => ({ version: 1, checks: [{ handle: "chk_1" }] }),
    begin: async () => {
      backend.cold = true;
      return card();
    },
    protectMore: async () => ({ veilAdditions: [], standing: [], revision: 1 }),
    expose: async () => ({ protectionStatus: { exposure: [], coldNow: true } }),
    submit: async () => {
      backend.cold = false;
      return { administrationToken: "cad_1", attemptId: "at_1", cold: true, reason: "on_your_own" as const };
    },
    abandon: async () => {
      backend.cold = false;
      return {};
    },
    openInline: async () => ({ administration: null }),
  };
  return new CheckDesk(transport, (prefix) => `${prefix}_${++n}`, { get: () => null, set: () => undefined });
}

beforeEach(() => {
  resetSidecar();
  backend.cold = false;
  backend.hold = null;
  vi.stubGlobal("localStorage", memoryStorage());
  vi.stubGlobal("ResizeObserver", class { observe() {} unobserve() {} disconnect() {} });
  Element.prototype.scrollIntoView = vi.fn();
  // A read sent while `hold` is set waits for it, and answers with what was true when it was sent.
  answers.set("reader_render_view", async () => {
    const cold = backend.cold;
    const hold = backend.hold;
    if (hold) await hold;
    return view(cold);
  });
  answers.set("reader_source_annotations", () => ({ annotations: [noteHead()] }));
  answers.set("reader_edit_annotation", (input) => ({ annotationId: input.annotationId, status: "exact" }));
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const winEl = () => document.querySelector<HTMLElement>('[data-desk-window="w_book"]')!;
const shows = () => winEl().textContent?.includes("PLANTWHOLEWORDS") ?? false;

async function openBook(desk: CheckDesk) {
  mountRealDesk({ state: oneDesk([[BOOK_WINDOW as never]]), props: { checks: desk } });
  await settleDesk(0, 20);
  await waitFor(() => expect(winEl().querySelector(`[data-span-id="${FIRST}"]`)).toBeTruthy());
}

it("a read cached before the begin is not served after it, and the release reads the whole book again (warm cache)", async () => {
  const desk = checks();
  await openBook(desk);
  await waitFor(() => expect(shows()).toBe(true));
  const before = inputsOf("reader_render_view").length;
  await act(async () => { await desk.begin("chk_1", null, { windows: [] }); });
  await settleDesk(0, 12);
  // The cache held the whole book, fresh: the begin's new generation read it again, and the placeholder replaced it.
  expect(inputsOf("reader_render_view").length).toBeGreaterThan(before);
  await waitFor(() => expect(shows()).toBe(false));
  expect(winEl().querySelector(`[data-span-id="${FIRST}"]`)).toBeTruthy();
  // The close: the cached placeholder is not served under the next generation either.
  await act(async () => { await desk.abandon(); });
  await settleDesk(0, 12);
  await waitFor(() => expect(shows()).toBe(true));
});

it("a read still out when the check begins is replaced by one at the current generation (and at its close)", async () => {
  const desk = checks();
  let release!: () => void;
  backend.hold = new Promise<void>((resolve) => { release = resolve; });
  mountRealDesk({ state: oneDesk([[BOOK_WINDOW as never]]), props: { checks: desk } });
  await settleDesk(0, 6);
  // The window's first read (the whole book) is still out when the check begins.
  await act(async () => { await desk.begin("chk_1", null, { windows: [] }); });
  backend.hold = null;
  release();
  await settleDesk(0, 20);
  await waitFor(() => expect(winEl().querySelector(`[data-span-id="${FIRST}"]`)).toBeTruthy());
  expect(shows()).toBe(false);
  // At the close, a read sent under the cold generation and answering late is not laid over the whole book.
  let late!: () => void;
  backend.hold = new Promise<void>((resolve) => { late = resolve; });
  await act(async () => { await desk.expose({ group: "source passages", kind: "span", extraction_id: book.extractionId, span_id: FIRST }); });
  await settleDesk(0, 4);
  backend.hold = null;
  await act(async () => { await desk.abandon(); });
  await settleDesk(0, 12);
  late();
  await settleDesk(0, 12);
  await waitFor(() => expect(shows()).toBe(true));
});

it("a note being edited keeps the learner's text through the begin, the held read and the answer, and saves it as typed", async () => {
  const desk = checks();
  await openBook(desk);
  const mark = () => winEl().querySelector<HTMLButtonElement>(`[data-span-id="${FIRST}"] [data-window-note-mark]`);
  await waitFor(() => expect(mark()).not.toBeNull());
  fireEvent.click(mark()!);
  const cardEl = await within(winEl()).findByRole("group", { name: "your notes on this passage" });
  fireEvent.click(within(cardEl).getByRole("button", { name: "edit note" }));
  fireEvent.change(within(cardEl).getByPlaceholderText("your note…"), { target: { value: "softmax weighs, it does not rank" } });
  await act(async () => { await desk.begin("chk_1", null, { windows: [] }); });
  await settleDesk(0, 12);
  // The note is held now (its words are not sent), but the editor is the learner's and keeps what they typed.
  expect(within(winEl()).getByPlaceholderText<HTMLTextAreaElement>("your note…").value).toBe("softmax weighs, it does not rank");
  expect(inputsOf("reader_edit_annotation")).toEqual([]);
  await act(async () => { desk.setAnswer("p - y"); });
  await act(async () => { await desk.submit(); });
  await settleDesk(0, 12);
  const editor = within(winEl()).getByPlaceholderText<HTMLTextAreaElement>("your note…");
  expect(editor.value).toBe("softmax weighs, it does not rank");
  fireEvent.click(within(winEl()).getByRole("button", { name: "save ↵" }));
  await settleDesk(0, 4);
  expect(inputsOf("reader_edit_annotation")).toEqual([{ annotationId: "ann_note", learnerText: "softmax weighs, it does not rank" }]);
});

it("the window is not remounted by the begin, an opening or the close (anything typed in it stays)", async () => {
  const desk = checks();
  await openBook(desk);
  const root = winEl().querySelector(`[data-span-id="${FIRST}"]`)?.closest("[data-desk-pane-body]") ?? winEl().firstElementChild;
  const probe = document.createElement("input");
  probe.value = "typed and not sent";
  root?.appendChild(probe);
  await act(async () => { await desk.begin("chk_1", null, { windows: [] }); });
  await settleDesk(0, 12);
  await act(async () => { await desk.expose({ group: "source passages", kind: "span", extraction_id: book.extractionId, span_id: FIRST }); });
  await settleDesk(0, 12);
  await act(async () => { await desk.abandon(); });
  await settleDesk(0, 12);
  expect(probe.isConnected).toBe(true);
  expect(probe.value).toBe("typed and not sent");
});
