// A book's window while an inline check is open, through the real desks (the shell, the source window, the app's api
// client and its query cache, over the fixture sidecar; the cache is never cleared by a test): after an opening the
// server recorded, and at the check's close, the window reads what the door veils again in place.
//
// * Nothing remounts: text the learner is typing in the window stays and saves as typed, and the window's own state
//   (where it is in the book) is the same component's.
// * The opened passage's words appear; a render cached before the opening is not shown after it, and a reply still
//   out when the opening is recorded is replaced by a read under the current word.
// * The original's pane keeps its identity (its document, page, zoom and find are its own state) and receives the
//   blocks read again.
import { act, cleanup, fireEvent, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import type { CheckCardDto, ReaderRenderViewDto } from "../../../api/dto";
import { answers, inputsOf, memoryStorage, mountRealDesk, oneDesk, resetSidecar, settleDesk } from "../../../fixtures/desks/realDesk";
import { FIXTURE_SOURCES, FIXTURE_VIEWS } from "../../../fixtures/desks/sources";
import { CheckDesk, type CheckTransport } from "../checks/controller";
import { CHECK_REFRESH_FAILED_WORDS } from "../source/ScopedSource";

const pane = vi.hoisted(() => ({ mounts: 0, props: null as null | Record<string, unknown> }));
vi.mock("@tauri-apps/api/core", () => ({
  invoke: async (command: string, args?: unknown) => (await import("../../../fixtures/desks/realDesk")).core.invoke(command, args as never),
  convertFileSrc: (path: string) => path,
}));
vi.mock("../../../components/PdfReaderPane", async () => {
  const { forwardRef, useEffect, useImperativeHandle } = await import("react");
  return {
    PdfReaderPane: forwardRef(function FakePane(props: Record<string, unknown>, ref) {
      pane.props = props;
      useEffect(() => { pane.mounts += 1; }, []);
      useImperativeHandle(ref, () => ({ scrollToPage: () => undefined, scrollToSegment: () => undefined }));
      return <div data-testid="pdf-pane" />;
    }),
  };
});

const { book } = FIXTURE_SOURCES;
const VIEW = FIXTURE_VIEWS[book.sourceId];
const FIRST = `${book.extractionId}_s1_1`;
const WORDS = "PLANTOPENEDWORDS the passage the learner opened";
const BOOK_WINDOW = { windowId: "w_book", pane: 0, kind: "source", active: true, view: {}, content: { kind: "source", sourceId: book.sourceId, extractionId: book.extractionId, view: "render" } };

/** What the door sends: while the passage is held, its placeholder; once opened (or the check closed), its words. */
const backend = { opened: false, hold: null as null | Promise<void>, pdf: false, fail: 0 };

function view(opened: boolean): ReaderRenderViewDto {
  return { ...VIEW, blocks: VIEW.blocks.map((block) => (block.spanId !== FIRST ? block
    : opened ? { ...block, markdown: WORDS } : { ...block, markdown: "", checkHidden: true } as typeof block)) };
}

function noteHead() {
  return {
    annotation: { id: "ann_note" }, version: { annotationType: "interpretation", learnerText: "scores are not trust" },
    anchor: { status: "exact", extractionId: book.extractionId },
    segments: [{ spanId: FIRST, exactQuote: "a score", geometryJson: null }],
    placement: { state: "here", flagSpanId: null, segments: [{ spanId: FIRST, codepointStart: 0, codepointEnd: 10, exactQuote: "A classifi" }] },
  };
}

function card(): CheckCardDto {
  return { administrationToken: "cad_1", commitmentId: "cm_1", itemRef: "pi_1", contractHash: "h", cold: true, state: "open",
    protection: { veilSetId: "cvs_1", method: "structural", groups: [], opened: [], veiled: [] }, prompt: { prompt: "Why?" }, host: null };
}

function checks(): CheckDesk {
  let n = 0;
  const transport: CheckTransport = {
    dueFor: async () => ({ version: 1, checks: [{ handle: "chk_1" }] }),
    begin: async () => card(),
    protectMore: async () => ({ veilAdditions: [], standing: [], revision: 1 }),
    expose: async () => { backend.opened = true; return { protectionStatus: { exposure: [], coldNow: true } }; },
    submit: async () => { backend.opened = true; return { administrationToken: "cad_1", attemptId: "at_1", cold: true, reason: "on_your_own" as const }; },
    abandon: async () => { backend.opened = true; return {}; },
    openInline: async () => ({ administration: null }),
  };
  return new CheckDesk(transport, (prefix) => `${prefix}_${++n}`, { get: () => null, set: () => undefined });
}

const OPENING = { group: "source passages", kind: "span", extraction_id: book.extractionId, span_id: FIRST } as const;

beforeEach(() => {
  resetSidecar();
  backend.opened = false;
  backend.hold = null;
  backend.pdf = false;
  backend.fail = 0;
  pane.mounts = 0;
  pane.props = null;
  vi.stubGlobal("localStorage", memoryStorage());
  vi.stubGlobal("ResizeObserver", class { observe() {} unobserve() {} disconnect() {} });
  Element.prototype.scrollIntoView = vi.fn();
  // A read sent while `hold` is set waits for it, and answers with what was true when it was sent.
  answers.set("reader_render_view", async () => {
    if (backend.fail > 0) {
      backend.fail -= 1;
      throw { code: "sidecar_unavailable", message: "restarting", retryable: true };
    }
    const opened = backend.opened;
    const hold = backend.hold;
    if (hold) await hold;
    return view(opened);
  });
  answers.set("reader_source_annotations", () => ({ annotations: [noteHead()] }));
  answers.set("reader_edit_annotation", (input) => ({ annotationId: input.annotationId, status: "exact" }));
  answers.set("reader_pdf_view", () => (backend.pdf ? {
    version: 1, available: true, fileName: "sha256-fx", extractionId: book.extractionId, sourceId: book.sourceId, revisionId: VIEW.revisionId,
    blocks: [{ spanId: FIRST, page: 0, bbox: [72, 100, 540, 160], blockType: "Text", text: backend.opened ? WORDS : "" }],
    pageSpans: [{ spanId: FIRST, page: 0 }],
  } : { available: false }));
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const winEl = () => document.querySelector<HTMLElement>('[data-desk-window="w_book"]')!;
const shows = () => winEl().textContent?.includes("PLANTOPENEDWORDS") ?? false;

async function openBook(desk: CheckDesk) {
  mountRealDesk({ state: oneDesk([[BOOK_WINDOW as never]]), props: { checks: desk } });
  await settleDesk(0, 20);
  await waitFor(() => expect(winEl().querySelector(`[data-span-id="${FIRST}"]`) ?? winEl().querySelector('[data-testid="pdf-pane"]')).toBeTruthy());
}

async function editNote(words: string) {
  const mark = () => winEl().querySelector<HTMLButtonElement>(`[data-span-id="${FIRST}"] [data-window-note-mark]`);
  await waitFor(() => expect(mark()).not.toBeNull());
  fireEvent.click(mark()!);
  const cardEl = await within(winEl()).findByRole("group", { name: "your notes on this passage" });
  fireEvent.click(within(cardEl).getByRole("button", { name: "edit note" }));
  fireEvent.change(within(cardEl).getByPlaceholderText("your note…"), { target: { value: words } });
}

async function savesAsTyped(words: string) {
  const editor = within(winEl()).getByPlaceholderText<HTMLTextAreaElement>("your note…");
  expect(editor.value).toBe(words);
  fireEvent.click(within(winEl()).getByRole("button", { name: "save ↵" }));
  await settleDesk(0, 4);
  expect(inputsOf("reader_edit_annotation")).toEqual([{ annotationId: "ann_note", learnerText: words }]);
}

// The learner was writing when the check began (while it is open the window is held: nothing in it takes input).
it("a note being edited stays through an opening the server recorded, and saves as typed; the opened words show", async () => {
  const desk = checks();
  backend.opened = false;
  await openBook(desk);
  await editNote("softmax weighs, it does not rank");
  await act(async () => { await desk.begin("chk_1", null, { windows: [] }); });
  await settleDesk(0, 4);
  const passage = winEl().querySelector(`[data-span-id="${FIRST}"]`);
  await act(async () => { await desk.expose(OPENING); });
  await settleDesk(0, 12);
  // The render cached before the opening (the placeholder, fresh) is not served: the opened words show in place.
  await waitFor(() => expect(shows()).toBe(true));
  expect(winEl().querySelector(`[data-span-id="${FIRST}"]`)?.closest("[data-desk-window]")).toBe(passage?.closest("[data-desk-window]"));
  // Still the learner's while the check stays open (held: nothing takes input then), and saved as typed after it.
  expect(within(winEl()).getByPlaceholderText<HTMLTextAreaElement>("your note…").value).toBe("softmax weighs, it does not rank");
  await act(async () => { desk.setAnswer("p - y"); });
  await act(async () => { await desk.submit(); });
  await settleDesk(0, 8);
  await savesAsTyped("softmax weighs, it does not rank");
});

it("a note being edited stays through the check's close (the answer), and saves as typed", async () => {
  const desk = checks();
  await openBook(desk);
  await editNote("weights, not votes");
  await act(async () => { await desk.begin("chk_1", null, { windows: [] }); });
  await settleDesk(0, 4);
  await act(async () => { desk.setAnswer("p - y"); });
  await act(async () => { await desk.submit(); });
  await settleDesk(0, 12);
  await waitFor(() => expect(shows()).toBe(true));
  await savesAsTyped("weights, not votes");
});

it("the window's element is the same through an opening and the close (a field placed in it and the scroll offset stay)", async () => {
  const desk = checks();
  await act(async () => { await desk.begin("chk_1", null, { windows: [] }); });
  await openBook(desk);
  const body = winEl().querySelector(`[data-span-id="${FIRST}"]`)!.parentElement!;
  const probe = document.createElement("textarea");
  probe.value = "typed and not sent";
  body.appendChild(probe);
  // Where the learner is in the book: the window's scroller keeps its offset (it is the same element).
  const scroller = body.closest("[data-desk-pane-body]") ?? body;
  scroller.scrollTop = 240;
  await act(async () => { await desk.expose(OPENING); });
  await settleDesk(0, 12);
  await act(async () => { await desk.abandon(); });
  await settleDesk(0, 12);
  expect(probe.isConnected).toBe(true);
  expect(probe.value).toBe("typed and not sent");
  expect(scroller.isConnected && scroller.scrollTop).toBe(240);
});

it("a read still out when the opening is recorded is replaced by one under the current word", async () => {
  const desk = checks();
  await act(async () => { await desk.begin("chk_1", null, { windows: [] }); });
  let release!: () => void;
  backend.hold = new Promise<void>((resolve) => { release = resolve; });
  mountRealDesk({ state: oneDesk([[BOOK_WINDOW as never]]), props: { checks: desk } });
  await settleDesk(0, 6);
  // The window's first read (sent while the passage was held) is still out when the opening is recorded.
  await act(async () => { await desk.expose(OPENING); });
  backend.hold = null;
  release();
  await settleDesk(0, 20);
  await waitFor(() => expect(winEl().querySelector(`[data-span-id="${FIRST}"]`)).toBeTruthy());
  await waitFor(() => expect(shows()).toBe(true));
});

it("the original's pane (a stand-in here) is not remounted by an opening and receives the blocks read again", async () => {
  backend.pdf = true;
  const desk = checks();
  await act(async () => { await desk.begin("chk_1", null, { windows: [] }); });
  await openBook(desk);
  await waitFor(() => expect(pane.props).not.toBeNull());
  const mounts = pane.mounts;
  expect((pane.props!.blocks as Array<{ text: string }>)[0].text).toBe("");
  await act(async () => { await desk.expose(OPENING); });
  await settleDesk(0, 12);
  await waitFor(() => expect((pane.props!.blocks as Array<{ text: string }>)[0].text).toBe(WORDS));
  expect(pane.mounts).toBe(mounts);
  expect(pane.props!.fileUrl).toBe("sha256-fx");
});

it("an opening's in-place re-read reads the view and nothing else: no history hydration, no notes read, no reopening", async () => {
  // What the learner is typing in the window lives in state only an opening of the source resets (the new note, the
  // authored question, the ask composer, the history's expanded answers and their drafts): the window must not be
  // reopened, and the history and notes, which the door does not veil, are not read again (an in-place re-read of
  // either would fold the history's expanded answers or replace the notes under an editor).
  answers.set("reader_ask_history", () => ({ version: 1, exchanges: [] }));
  const desk = checks();
  await act(async () => { await desk.begin("chk_1", null, { windows: [] }); });
  await openBook(desk);
  await settleDesk(0, 8);
  const before = ["reader_ask_history", "reader_source_annotations", "reader_guide_plan", "reader_get_progress"].map((c) => inputsOf(c).length);
  await act(async () => { await desk.expose(OPENING); });
  await settleDesk(0, 12);
  await waitFor(() => expect(shows()).toBe(true));
  await act(async () => { await desk.abandon(); });
  await settleDesk(0, 12);
  expect(["reader_ask_history", "reader_source_annotations", "reader_guide_plan", "reader_get_progress"].map((c) => inputsOf(c).length)).toEqual(before);
});

it("a re-read that fails says so in the window, and try again reads it", async () => {
  const desk = checks();
  await act(async () => { await desk.begin("chk_1", null, { windows: [] }); });
  await openBook(desk);
  backend.fail = 1;
  await act(async () => { await desk.abandon(); });
  await settleDesk(0, 12);
  await waitFor(() => expect(winEl().textContent).toContain(CHECK_REFRESH_FAILED_WORDS));
  expect(shows()).toBe(false);
  fireEvent.click(within(winEl()).getByRole("button", { name: "try again" }));
  await settleDesk(0, 12);
  await waitFor(() => expect(shows()).toBe(true));
  expect(winEl().textContent).not.toContain(CHECK_REFRESH_FAILED_WORDS);
});
