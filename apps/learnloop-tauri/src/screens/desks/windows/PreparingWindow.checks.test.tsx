// A book still being prepared (its extraction pending or stopped) while an inline check begins and closes, with real
// bodies: its window reads its manifest again at each read epoch, shows a closed line and fetches nothing while the
// server sends no file name (originalClosed), and fetches the original again after the close; loaded while the check
// is cold, the same.
import { act, cleanup, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import type { CheckCardDto, SourceLibraryCard } from "../../../api/dto";
import { answers, inputsOf, memoryStorage, mountRealDesk, oneDesk, resetSidecar, settleDesk } from "../../../fixtures/desks/realDesk";
import { FIXTURE_LIBRARY, FIXTURE_SOURCES } from "../../../fixtures/desks/sources";
import { PREPARING_ORIGINAL_CLOSED_WORDS } from "../../reader/PreparingView";
import { CheckDesk, type CheckTransport } from "../checks/controller";

vi.mock("@tauri-apps/api/core", () => ({
  invoke: async (command: string, args?: unknown) => (await import("../../../fixtures/desks/realDesk")).core.invoke(command, args as never),
  convertFileSrc: (path: string) => path,
}));
// The pane stands in as the file it was asked for: an empty name would be a request the protocol refuses.
vi.mock("../../../components/PdfReaderPane", () => ({ PdfReaderPane: (props: { fileUrl: string }) => <div data-testid="original-pages" data-file={props.fileUrl} /> }));

const { paper } = FIXTURE_SOURCES;
const PREP = { windowId: "w_prep", pane: 0, kind: "preparing", active: true, view: {}, content: { kind: "preparing", sourceId: paper.sourceId } };
const backend = { cold: false };

function card(): CheckCardDto {
  return { administrationToken: "cad_1", commitmentId: "cm_1", itemRef: "pi_1", contractHash: "h", cold: true, state: "open",
    protection: { veilSetId: "cvs_1", method: "structural", groups: [], opened: [], veiled: [] }, prompt: { prompt: "Why?" }, host: null };
}

function checks(open = false): CheckDesk {
  let n = 0;
  const transport: CheckTransport = {
    dueFor: async () => ({ version: 1, checks: [{ handle: "chk_1" }] }),
    begin: async () => { backend.cold = true; return card(); },
    protectMore: async () => ({ veilAdditions: [], standing: [], revision: 1 }),
    expose: async () => ({ protectionStatus: { exposure: [], coldNow: true } }),
    submit: async () => { backend.cold = false; return { administrationToken: "cad_1", attemptId: "at_1", cold: true, reason: "on_your_own" as const }; },
    abandon: async () => { backend.cold = false; return {}; },
    openInline: async () => ({ administration: open ? card() : null }),
  };
  return new CheckDesk(transport, (prefix) => `${prefix}_${++n}`, { get: () => null, set: () => undefined });
}

function libraryWith(status: "running" | "failed"): SourceLibraryCard[] {
  return FIXTURE_LIBRARY.map((each) => (each.sourceId !== paper.sourceId ? each : {
    ...each, readiness: (status === "running" ? "processing" : "needs_extraction") as SourceLibraryCard["readiness"], extractionStatus: status,
    statusLine: { text: status === "running" ? "Reading the pages · 3 of 12" : "Preparing stopped", tone: status === "running" ? "working" : "error", action: null } as SourceLibraryCard["statusLine"],
  }));
}

let library: SourceLibraryCard[];

beforeEach(() => {
  resetSidecar();
  backend.cold = false;
  library = libraryWith("running");
  answers.set("get_source_library", () => ({ version: 1, sources: library }));
  // As the door sends it: no file name for a book it cannot place while a check is cold.
  answers.set("reader_pdf_view", () => (backend.cold
    ? { available: true, preparing: true, fileName: null, originalClosed: true, extractionId: null, blocks: [] }
    : { available: true, preparing: true, fileName: "sha256-paper", extractionId: null, blocks: [] }));
  vi.stubGlobal("localStorage", memoryStorage());
  vi.stubGlobal("ResizeObserver", class { observe() {} unobserve() {} disconnect() {} });
  Element.prototype.scrollIntoView = vi.fn();
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const prepEl = () => document.querySelector<HTMLElement>('[data-desk-window="w_prep"]')!;
const pages = () => prepEl()?.querySelector<HTMLElement>('[data-testid="original-pages"]') ?? null;

for (const status of ["running", "failed"] as const) {
  it(`a book whose preparing is ${status === "running" ? "pending" : "stopped"}: its pages close at the begin, fetch nothing, and come back after the close`, async () => {
    library = libraryWith(status);
    const desk = checks();
    mountRealDesk({ state: oneDesk([[PREP as never]]), props: { checks: desk } });
    await settleDesk(0, 20);
    await waitFor(() => expect(pages()?.getAttribute("data-file")).toBe("sha256-paper"));
    const reads = inputsOf("reader_pdf_view").length;
    await act(async () => { await desk.begin("chk_1", null, { windows: [] }); });
    await settleDesk(0, 12);
    expect(inputsOf("reader_pdf_view").length).toBeGreaterThan(reads);
    await waitFor(() => expect(prepEl().textContent).toContain(PREPARING_ORIGINAL_CLOSED_WORDS));
    expect(pages()).toBeNull();
    await act(async () => { await desk.abandon(); });
    await settleDesk(0, 12);
    await waitFor(() => expect(pages()?.getAttribute("data-file")).toBe("sha256-paper"));
    expect(prepEl().textContent).not.toContain(PREPARING_ORIGINAL_CLOSED_WORDS);
  });
}

it("a preparing book loaded while a check is cold shows the closed line (no request with an empty name), and its pages after the answer", async () => {
  backend.cold = true;
  const desk = checks(true);
  mountRealDesk({ state: oneDesk([[PREP as never]]), props: { checks: desk } });
  await settleDesk(0, 20);
  await waitFor(() => expect(prepEl().textContent).toContain(PREPARING_ORIGINAL_CLOSED_WORDS));
  expect(pages()).toBeNull();
  await act(async () => { desk.setAnswer("p - y"); });
  await act(async () => { await desk.submit(); });
  await settleDesk(0, 12);
  await waitFor(() => expect(pages()?.getAttribute("data-file")).toBe("sha256-paper"));
});
