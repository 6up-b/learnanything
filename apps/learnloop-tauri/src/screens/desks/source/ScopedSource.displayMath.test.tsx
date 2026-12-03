// Display math in a book's passages is never clipped (spec §13.4, an owner rule; the visual and persona walk of
// the workbench v3, WB3V-1): in a source window a wide equation is fitted to the passage's column, or below the
// fitting floor given its own scroller, as in every other container. Before, the book's equations ran past the
// paper sheet's edge and the whole sheet scrolled sideways. jsdom lays nothing out, so the widths are given.
import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import type { ReaderRenderViewDto, SourceLibraryCard } from "../../../api/dto";
import { clear } from "../../../api/queryCache";
import { ScopedSource } from "./ScopedSource";

const { invoke } = vi.hoisted(() => ({ invoke: vi.fn() }));
vi.mock("@tauri-apps/api/core", () => ({ invoke, convertFileSrc: (path: string) => path }));
vi.mock("../../../components/PdfReaderPane", () => ({ PdfReaderPane: () => null }));
// KaTeX's display structure for a `$$…$$` passage; the natural width rides on the element.
vi.mock("../../../render/MarkdownMath", () => ({
  MarkdownMath: ({ value }: { value: string }) => {
    const wide = /^\$\$(\d+)\$\$$/.exec(value);
    return wide
      ? <span className="katex-display" data-test-math=""><span className="katex" data-natural={wide[1]}>x</span></span>
      : <span>{value}</span>;
  }
}));

const SOURCE_ID = "src_math";
const EXTRACTION_ID = "ext_math";
const COLUMN = 480;

function block(spanId: string, markdown: string) {
  return {
    displayNodeId: `node-${spanId}`, spanId, blockType: "Text", markdown, sanitized: false, katexNodes: [], assets: [],
    health: { status: "ok", recommendedView: "derived", reasonFlags: [] }
  };
}

const VIEW: ReaderRenderViewDto = {
  renderViewId: "rv_math", extractionId: EXTRACTION_ID, revisionId: "rev_math", sourceId: SOURCE_ID,
  renderer: "marker_markdown", rendererVersion: "1", contentHash: "sha256:math", status: "ready", layers: {},
  // Wider than the column by a quarter (fits at 0.8), and by more than the 0.75 floor allows (scrolls).
  blocks: [block("s1", "Some words before."), block("s2", "$$600$$"), block("s3", "$$900$$")]
} as ReaderRenderViewDto;

const CARD: SourceLibraryCard = {
  sourceId: SOURCE_ID, title: "A book", acquisitionKind: "html", canonicalUri: null, workId: null,
  currentRevisionId: "rev_math", revisionCount: 1, readiness: "ready", unitCount: 1, blockCount: 3,
  extractionStatus: "completed", suggestedRole: null, readerEnabled: true, updateAvailable: false
};

function sidecar(command: string): unknown {
  switch (command) {
    case "reader_prompt_contract":
      return {
        version: "1", context: "reader", readerEnabled: true, inquiryEnabled: true, notSocraticByDefault: true,
        defaultAnswerMode: "answer_directly", answerModes: ["answer_directly"], mayReveal: [],
        manifestIncludes: [], manifestNeverIncludes: [], citations: "", exposureOnCommit: ""
      };
    case "get_source_library":
      return { version: 1, sources: [CARD] };
    case "reader_render_view":
      return VIEW;
    case "reader_guide_plan":
      return { version: 1, sourceId: SOURCE_ID, extractionId: EXTRACTION_ID, personalized: false, selectionBasis: "",
        goalContext: null, pendingDiagnosisAttemptIds: [], sections: [] };
    case "reader_get_progress":
      return { version: 1, extractionId: EXTRACTION_ID, sections: [] };
    case "reader_pdf_view":
      return { version: 1, available: false, reason: "no_original" };
    case "reader_ask_history":
      return { version: 1, exchanges: [] };
    case "reader_source_annotations":
      return { version: 1, annotations: [] };
    case "reader_source_requests":
      return { version: 1, requests: [] };
    case "reader_source_objects":
      return { version: 1, sourceObjects: [] };
    case "reader_proposal_inbox":
      return { version: 1, proposals: [] };
    case "reader_drain_outbox":
      return { version: 1, drained: [], failed: [] };
    default:
      throw { code: "not_mocked", message: `${command} is not mocked`, retryable: false };
  }
}

const originals = {
  clientWidth: Object.getOwnPropertyDescriptor(HTMLElement.prototype, "clientWidth"),
  scrollWidth: Object.getOwnPropertyDescriptor(Element.prototype, "scrollWidth")
};

beforeEach(() => {
  clear();
  Element.prototype.scrollIntoView = vi.fn();
  invoke.mockReset().mockImplementation(async (command: string) => sidecar(command));
  // The passage column is COLUMN wide; an equation's width scales with the font size fitDisplayMath writes.
  Object.defineProperty(HTMLElement.prototype, "clientWidth", {
    configurable: true,
    get(this: HTMLElement) { return this.classList.contains("katex-display") ? COLUMN : 0; }
  });
  Object.defineProperty(Element.prototype, "scrollWidth", {
    configurable: true,
    get(this: HTMLElement) {
      const natural = Number(this.dataset?.natural ?? 0);
      const size = this.style?.fontSize;
      return size ? Math.round(natural * parseFloat(size) / 1.21) : natural;
    }
  });
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  if (originals.clientWidth) Object.defineProperty(HTMLElement.prototype, "clientWidth", originals.clientWidth);
  if (originals.scrollWidth) Object.defineProperty(Element.prototype, "scrollWidth", originals.scrollWidth);
});

const WINDOWED = { railHost: null, onTitle: () => undefined, onJumpReady: () => undefined, onMediaReady: () => undefined } as never;

it("WB3V-1: a book passage's wide display math is fitted to its column, or scrolls by itself below the floor", async () => {
  render(<ScopedSource onError={() => undefined} initialSource={{ card: CARD, spanId: null }} windowed={WINDOWED} />);
  await screen.findByText("Some words before.");
  await act(async () => { await Promise.resolve(); });
  const [scaled, scrolling] = Array.from(document.querySelectorAll<HTMLElement>("[data-test-math]"));
  expect(scaled.closest("[data-passage-text]")).not.toBeNull();
  // 480 / 600 = 0.8 of KaTeX's 1.21em.
  expect(parseFloat((scaled.querySelector(".katex") as HTMLElement).style.fontSize)).toBeCloseTo(1.21 * 0.8, 3);
  expect(scaled.classList.contains("desk-math-scroll")).toBe(false);
  expect(scrolling.classList.contains("desk-math-scroll")).toBe(true);
  expect((scrolling.querySelector(".katex") as HTMLElement).style.fontSize).toBe("");
});
