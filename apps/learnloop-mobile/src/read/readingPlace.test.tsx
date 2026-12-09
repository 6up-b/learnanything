// The phone keeps its own place in a book (UX audit part 4, the phone re-walk, phone-r4b #53 and #81: reading always
// opened at the top of the section, after the Read tab was left and opened again). The place is the first passage on
// screen once the learner has moved the page themselves; the Reader opens at it again, in that section. A section
// with no place kept opens at its top.
import { vi } from "vitest";
import { act, answers, App, describe, expect, fireEvent, installFakeHost, it, render, screen, waitFor } from "../test/fakeHost";
import { readPlaces, rememberPlace } from "./readerCache";

installFakeHost();

/** The browser's IntersectionObserver, driven by the test: `screenShows` says which passages are on screen. */
class FakeObserver {
  static all: FakeObserver[] = [];
  readonly targets = new Set<HTMLElement>();
  constructor(readonly callback: IntersectionObserverCallback) {
    FakeObserver.all.push(this);
  }
  observe(target: Element) {
    this.targets.add(target as HTMLElement);
  }
  unobserve(target: Element) {
    this.targets.delete(target as HTMLElement);
  }
  disconnect() {
    this.targets.clear();
    FakeObserver.all = FakeObserver.all.filter((one) => one !== this);
  }
  takeRecords() {
    return [];
  }
}

function screenShows(shown: string[], gone: string[] = []) {
  for (const observer of [...FakeObserver.all]) {
    const entries = [...observer.targets]
      .filter((target) => shown.includes(target.dataset.span ?? "") || gone.includes(target.dataset.span ?? ""))
      .map((target) => ({ target, isIntersecting: shown.includes(target.dataset.span ?? "") }) as unknown as IntersectionObserverEntry);
    if (entries.length) act(() => observer.callback(entries, observer as unknown as IntersectionObserver));
  }
}

function scrollByHand() {
  fireEvent.touchMove(window);
  fireEvent.scroll(document.querySelector(".book") as Element);
}

const guide = {
  version: 1, sourceId: "src1", extractionId: "ext1", personalized: false, selectionBasis: "x", goalContext: null,
  sections: [
    { id: "u1", label: "1 Vectors", startSpanId: "b0", endSpanId: "b3", spanIds: ["b0", "b1", "b2", "b3"], question: null, suggestedPassages: [] },
    { id: "u2", label: "2 Spans", startSpanId: "b4", endSpanId: "b5", spanIds: ["b4", "b5"], question: null, suggestedPassages: [] }
  ]
};
const block = (span: string, markdown: string) => ({
  displayNodeId: `node-${span}`, spanId: span, blockType: "Text", markdown, sanitized: false, katexNodes: [], assets: [],
  health: { status: "ok", recommendedView: "derived", reasonFlags: [] }, page: 0
});
const section = (sectionId: string, blocks: unknown[]) => ({
  version: 1, renderViewId: "rv1", extractionId: "ext1", revisionId: "rev1", sourceId: "src1", renderer: "r", rendererVersion: "1",
  contentHash: "c1", status: "ok", blocks, layers: {}, protection: { withheld: false, heldOutSpanIds: [], message: null },
  range: { sectionId, fromSpanId: null, toSpanId: null, blockCount: 6 }
});
const SECTIONS: Record<string, unknown> = {
  u1: section("u1", [block("b0", "# 1 Vectors"), block("b1", "Addition commutes."), block("b2", "Scaling distributes."),
    block("b3", "Every space has a zero.")]),
  u2: section("u2", [block("b4", "# 2 Spans"), block("b5", "A span is a subspace.")])
};

/** Which passage the Reader scrolled to the top of the screen, each time it did. */
const scrolledTo: string[] = [];

async function openBook() {
  fireEvent.click(await screen.findByRole("button", { name: /Linear Algebra Done Right/ }));
  await screen.findByText("Every space has a zero.");
}

function setUp() {
  FakeObserver.all = [];
  scrolledTo.length = 0;
  vi.stubGlobal("IntersectionObserver", FakeObserver);
  Element.prototype.scrollIntoView = function scrollIntoView(this: Element) {
    scrolledTo.push((this as HTMLElement).dataset.span ?? "?");
  };
  Object.assign(answers, {
    get_source_library: { sources: [{ sourceId: "src1", title: "Linear Algebra Done Right", extractionId: "ext1", readerEnabled: true }] },
    "reader.guide_plan": guide,
    "reader.render_view": (call: { params: Record<string, unknown> }) => SECTIONS[String(call.params.sectionId)],
    "reader.get_progress": { version: 1, extractionId: "ext1", sections: [] },
    "reader.mark_section_progress": { progress: {}, enqueuedGeneration: false, batchId: null },
    "reader.log_activity": { recorded: 1 },
    "reader.dose_offer": { version: 1, eligible: false, reason: "switch_off", drawId: null, offer: null }
  });
}

describe("the phone Reader keeps this phone's place", () => {
  it("opens the book again at the first passage that was on screen when the learner left it", async () => {
    setUp();
    render(<App />);
    fireEvent.click(await screen.findByRole("button", { name: "Read" }));
    await openBook();
    expect(scrolledTo).toEqual([]);
    scrollByHand();
    screenShows(["b2", "b3"]);
    await waitFor(() => expect(readPlaces()[0]).toMatchObject({ extractionId: "ext1", sectionId: "u1", spanId: "b2" }));
    fireEvent.click(screen.getByRole("button", { name: "Back to your books" }));
    await openBook();
    await waitFor(() => expect(scrolledTo).toEqual(["b2"]));
  });

  it("leaving the Read tab and coming back keeps the place too", async () => {
    setUp();
    render(<App />);
    fireEvent.click(await screen.findByRole("button", { name: "Read" }));
    await openBook();
    scrollByHand();
    screenShows(["b1", "b2"]);
    await waitFor(() => expect(readPlaces()[0]?.spanId).toBe("b1"));
    fireEvent.click(screen.getByRole("button", { name: "Capture" }));
    await screen.findByLabelText("A thought, a problem or a link");
    fireEvent.click(screen.getByRole("button", { name: "Read" }));
    await screen.findByText("Every space has a zero.");
    await waitFor(() => expect(scrolledTo).toEqual(["b1"]));
  });

  it("what comes on screen without the learner's hand (the section opening) moves no place", async () => {
    setUp();
    render(<App />);
    fireEvent.click(await screen.findByRole("button", { name: "Read" }));
    await openBook();
    screenShows(["b2", "b3"]);
    await new Promise((resolve) => setTimeout(resolve, 30));
    expect(readPlaces()[0]).toMatchObject({ sectionId: "u1", spanId: null });
  });

  // The review of the re-walk's fixes: the section was chosen from the shared history's furthest section first, so a
  // learner back in chapter 1 reopened in chapter 2, and that opening overwrote chapter 1's place.
  async function readOnInChapterOneAfterChapterTwo() {
    setUp();
    answers["reader.get_progress"] = { version: 1, extractionId: "ext1", sections: [
      { extractionId: "ext1", sectionId: "u2", spansSeen: 1, spanCount: 2, revealedAt: null, completedAt: null, generationBatchId: null }
    ] };
    render(<App />);
    fireEvent.click(await screen.findByRole("button", { name: "Read" }));
    fireEvent.click(await screen.findByRole("button", { name: /Linear Algebra Done Right/ }));
    await screen.findByText("A span is a subspace.");
    fireEvent.click(screen.getByRole("button", { name: "Sections" }));
    fireEvent.click(await screen.findByRole("button", { name: /1 Vectors/ }));
    await screen.findByText("Every space has a zero.");
    scrollByHand();
    screenShows(["b2", "b3"]);
    await waitFor(() => expect(readPlaces()[0]).toMatchObject({ sectionId: "u1", spanId: "b2" }));
    scrolledTo.length = 0;
  }

  it("reopened from the list, the book opens in the section this phone was in, at its passage, not the furthest one", async () => {
    await readOnInChapterOneAfterChapterTwo();
    fireEvent.click(screen.getByRole("button", { name: "Back to your books" }));
    fireEvent.click(await screen.findByRole("button", { name: /Linear Algebra Done Right/ }));
    await screen.findByText("Every space has a zero.");
    await waitFor(() => expect(scrolledTo).toEqual(["b2"]));
    expect(screen.queryByText("A span is a subspace.")).toBeNull();
    expect(readPlaces()[0]).toMatchObject({ sectionId: "u1", spanId: "b2" });
  });

  it("after another tab, the Reader is back in the section it showed, at its passage", async () => {
    await readOnInChapterOneAfterChapterTwo();
    fireEvent.click(screen.getByRole("button", { name: "Capture" }));
    await screen.findByLabelText("A thought, a problem or a link");
    fireEvent.click(screen.getByRole("button", { name: "Read" }));
    await screen.findByText("Every space has a zero.");
    await waitFor(() => expect(scrolledTo).toEqual(["b2"]));
    expect(readPlaces()[0]).toMatchObject({ sectionId: "u1", spanId: "b2" });
  });

  it("a place in a section the book no longer has is passed over for the shared history", async () => {
    setUp();
    answers["reader.get_progress"] = { version: 1, extractionId: "ext1", sections: [
      { extractionId: "ext1", sectionId: "u2", spansSeen: 1, spanCount: 2, revealedAt: null, completedAt: null, generationBatchId: null }
    ] };
    rememberPlace({ extractionId: "ext1", sectionId: "gone", spanId: "b9", title: "Linear Algebra Done Right", sourceId: "src1" });
    render(<App />);
    fireEvent.click(await screen.findByRole("button", { name: "Read" }));
    fireEvent.click(await screen.findByRole("button", { name: /Linear Algebra Done Right/ }));
    expect(await screen.findByText("A span is a subspace.")).toBeTruthy();
    expect(scrolledTo).toEqual([]);
  });
});
