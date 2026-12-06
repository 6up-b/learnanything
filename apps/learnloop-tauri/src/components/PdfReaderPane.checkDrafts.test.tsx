// The original's pane while an inline check is open: an opening or the close hands it the same original's blocks read
// again (a held passage's extraction text arrives, or goes). The real pane (over a stub document) keeps everything it
// owns: the inline editors under a passage (a quick check's answer, the "still unclear" line) and what is typed in
// them, its zoom, its find query, and its document (not loaded again).
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import type { ReaderInquiryQuestionDto, ReaderPdfBlockDto } from "../api/dto";
import { InquiryQuickCheck } from "../screens/reader/InquiryQuickCheck";
import { ReconnectLine } from "../screens/reader/ReconnectLine";
import { PdfReaderPane } from "./PdfReaderPane";
import { scrollIntoViewWithin } from "./scrollWithin";

vi.mock("./scrollWithin", () => ({ scrollIntoViewWithin: vi.fn() }));
const { acquirePdfDocument } = vi.hoisted(() => ({ acquirePdfDocument: vi.fn() }));
vi.mock("./pdfDocumentCache", () => ({ acquirePdfDocument }));
vi.mock("pdfjs-dist", () => ({ GlobalWorkerOptions: {}, TextLayer: class { render() { return Promise.resolve(); } } }));
vi.mock("pdfjs-dist/build/pdf.worker.min.mjs?url", () => ({ default: "pdf.worker.js" }));
vi.mock("pdfjs-dist/web/pdf_viewer.css", () => ({}));
vi.mock("../render/MarkdownMath", () => ({ MarkdownMath: ({ value }: { value: string }) => <span>{value}</span> }));

const observed: Array<{ callback: IntersectionObserverCallback; node: Element }> = [];
const fakeDoc = {
  numPages: 2,
  getPage: async () => ({
    getViewport: ({ scale }: { scale: number }) => ({ width: 612 * scale, height: 792 * scale }),
    render: () => ({ promise: Promise.resolve() }),
    streamTextContent: () => ({}),
    getTextContent: async () => ({ items: [{ str: "the softmax weighs the scores" }] }),
  }),
};

function blocks(opened: boolean): ReaderPdfBlockDto[] {
  return [
    { spanId: "s1", page: 0, bbox: [50, 100, 550, 200], blockType: "Text", text: opened ? "The exponential cancels." : "" },
    { spanId: "s2", page: 1, bbox: [50, 300, 550, 400], blockType: "Text", text: "Divide by a half." },
  ];
}

const QUESTION = {
  id: "iq_1", extractionId: "ext_b", sectionId: "sec_1", status: "proposed", questionMd: "Why does the constant cancel?",
  expectedAnswerMd: "It divides out.", spanIds: ["s2"], practiceItemId: null, answeredAt: null, scopeKind: "inquiry",
  questionStyle: "explain", anchorSpanIds: ["s2"], inquiryRootEventId: null, responseMd: null, selfCheck: null,
  escalationLearningObjectId: null,
} as unknown as ReaderInquiryQuestionDto;

// Stable, as the window's are: a new onError each render would load the document again (the pane's own contract).
const noop = () => undefined;
const SPANS = new Set<string>();

function Pane({ opened }: { opened: boolean }) {
  return (
    <PdfReaderPane
      fileUrl="llpdf://sha256-book" blocks={blocks(opened)} guidanceSpans={SPANS} activeSpan={null}
      onTextSelection={noop} onTagMenu={noop} onError={noop}
      inlineNote={{ spanId: "s2", node: (
        <>
          <InquiryQuickCheck phase="landed" question={QUESTION} onAnswer={() => undefined} onSelfCheck={() => undefined} onDismiss={() => undefined} />
          <ReconnectLine question="does the constant cancel?" placement="inline" onYes={() => undefined} onStillUnclear={() => undefined} />
        </>
      ) }}
    />
  );
}

async function flush(ms = 0) {
  for (let i = 0; i < 6; i += 1) {
    await act(async () => { await vi.advanceTimersByTimeAsync(i === 0 ? ms : 50); });
  }
}

async function drawPages() {
  for (const { callback, node } of observed) {
    callback([{ isIntersecting: true, target: node } as unknown as IntersectionObserverEntry], {} as IntersectionObserver);
  }
  await flush(200);
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout", "setInterval", "clearInterval", "requestAnimationFrame", "cancelAnimationFrame"] });
  observed.length = 0;
  acquirePdfDocument.mockReset().mockResolvedValue({ doc: fakeDoc, pageTexts: new Map() });
  vi.stubGlobal("ResizeObserver", class { observe() {} disconnect() {} });
  vi.stubGlobal("IntersectionObserver", class {
    constructor(private callback: IntersectionObserverCallback) {}
    observe(node: Element) { observed.push({ callback: this.callback, node }); }
    disconnect() {}
  });
  HTMLCanvasElement.prototype.getContext = vi.fn(() => ({})) as unknown as typeof HTMLCanvasElement.prototype.getContext;
  Object.defineProperty(HTMLElement.prototype, "clientWidth", { configurable: true, get: () => 642 });
  vi.spyOn(Element.prototype, "getBoundingClientRect").mockImplementation(function (this: Element) {
    const page = (this as HTMLElement).dataset?.pdfPage;
    const top = page !== undefined ? Number(page) * 400 : 0;
    return { top, bottom: top + (page !== undefined ? 400 : 0), height: page !== undefined ? 400 : 0, width: 320, left: 0, right: 320, x: 0, y: top, toJSON: () => ({}) } as DOMRect;
  });
});
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

it("an opening and the close hand the same pane new blocks: its inline editors, zoom, find and document stay", async () => {
  const view = render(<Pane opened={false} />);
  await flush();
  await flush(200);
  await drawPages();
  await drawPages();
  await flush(500);
  fireEvent.change(screen.getByPlaceholderText("Answer in your own words…"), { target: { value: "it divides out of both" } });
  fireEvent.click(screen.getByRole("button", { name: "still unclear…" }));
  fireEvent.change(screen.getByPlaceholderText("What's still unclear?"), { target: { value: "why the same factor" } });
  fireEvent.click(screen.getByRole("button", { name: "+" }));
  act(() => { window.dispatchEvent(new KeyboardEvent("keydown", { key: "f", ctrlKey: true, bubbles: true })); });
  await flush();
  fireEvent.change(screen.getByPlaceholderText("find in pdf…"), { target: { value: "softmax" } });
  await flush(300);
  const zoomBefore = screen.getByText(/^\d+%$/).textContent;
  // The find has its match; nothing may move the view to it again (a rebuilt match list starts at the first).
  const scrolled = vi.mocked(scrollIntoViewWithin).mock.calls.length;
  // The opening: the held passage's text arrives. Then held again, and the close.
  view.rerender(<Pane opened />);
  await flush(300);
  view.rerender(<Pane opened={false} />);
  await flush(300);
  view.rerender(<Pane opened />);
  await flush(300);
  expect(screen.getByPlaceholderText<HTMLTextAreaElement>("Answer in your own words…").value).toBe("it divides out of both");
  expect(screen.getByPlaceholderText<HTMLTextAreaElement>("What's still unclear?").value).toBe("why the same factor");
  expect(screen.getByText(/^\d+%$/).textContent).toBe(zoomBefore);
  expect(zoomBefore).not.toBe("100%");
  expect(screen.getByPlaceholderText<HTMLInputElement>("find in pdf…").value).toBe("softmax");
  expect(acquirePdfDocument).toHaveBeenCalledTimes(1);
  expect(vi.mocked(scrollIntoViewWithin).mock.calls.length).toBe(scrolled);
});
