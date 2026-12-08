// Owner, 2026-12-07: the Calm Daily Rings' Reading & Synthesis line is a hint with one click while open and says
// what closed it once closed; an arc moves only from the progress last seen today on this device to the current one
// (about 700 ms, ease-out), a just-closed ring glows once and its line then says "closed", nothing moves when nothing
// changed, and nothing moves under prefers-reduced-motion.
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { CalmDailyRings, type DailyRingsData, type HumaneStreakData, type RingMetric } from "./CalmDailyRings";
import { RINGS_SEEN_PREFIX, RING_MOTION_MS, planMotion, readSeen } from "./ringMotion";

const DAY = "2026-12-07";
const SEEN_KEY = RINGS_SEEN_PREFIX + DAY;
// The outer arc's circumference (r = 35): its dash offset is this at 0 and 0 at 1.
const OUTER = 2 * Math.PI * 35;

const STREAK: HumaneStreakData = {
  today: DAY,
  streakDays: 3,
  pausedDaysInStreak: 0,
  todayActive: true,
  todayPaused: false,
  unpausedGapDays: 0,
  freshStartNeeded: false,
  label: "3-day streak",
  rhythm14d: []
};

function rings(synthesis: Partial<RingMetric> = {}, recall = 1 / 3): DailyRingsData {
  return {
    day: DAY,
    rings: {
      showUp: { label: "Show Up", current: 1, target: 1, progress: 1, closed: true },
      activeRecall: { label: "Active Recall", current: Math.round(recall * 3), target: 3, progress: recall, closed: recall >= 1 },
      readingSynthesis: {
        label: "Reading & Synthesis",
        current: 0,
        target: 1,
        progress: 0,
        closed: false,
        sources: [],
        readingMinutes: 0,
        readingMinutesToClose: 5,
        ...synthesis
      }
    },
    allClosed: false
  };
}

const CLOSED_BY_INK_AND_NOTE: Partial<RingMetric> = { current: 2, progress: 1, closed: true, sources: ["ink", "note"] };

function seen(showUp: number, activeRecall: number, readingSynthesis: number) {
  window.localStorage.setItem(SEEN_KEY, JSON.stringify({ showUp, activeRecall, readingSynthesis }));
}

function outerArc(): HTMLElement {
  return screen.getByTestId("ring-arc-reading-synthesis");
}

function reduceMotion(on: boolean) {
  Object.defineProperty(window, "matchMedia", {
    configurable: true,
    writable: true,
    value: on ? vi.fn((query: string) => ({ matches: query.includes("reduce"), media: query, addEventListener: vi.fn(), removeEventListener: vi.fn() })) : undefined
  });
}

// A per-test in-memory localStorage (this runner has none of its own), with the key walk pruning uses.
const store = new Map<string, string>();
const storage = {
  get length() {
    return store.size;
  },
  key: (index: number) => [...store.keys()][index] ?? null,
  getItem: (key: string) => store.get(key) ?? null,
  setItem: (key: string, value: string) => void store.set(key, String(value)),
  removeItem: (key: string) => void store.delete(key),
  clear: () => store.clear()
};

beforeEach(() => {
  store.clear();
  vi.stubGlobal("localStorage", storage);
  Object.defineProperty(window, "localStorage", { configurable: true, value: storage });
  reduceMotion(false);
});

afterEach(() => {
  cleanup();
  store.clear();
  reduceMotion(false);
});

describe("Reading & Synthesis line", () => {
  it("open: a hint with one click that calls the Reader handler", () => {
    const onOpenReading = vi.fn();
    render(<CalmDailyRings rings={rings()} streak={STREAK} onOpenReading={onOpenReading} />);
    const hint = screen.getByTestId("reading-synthesis-hint");
    expect(hint.textContent).toContain("Reading & Synthesis · write a line in a pad, note a passage, or read 5 min");
    expect(hint.textContent).toContain("▸");
    fireEvent.click(hint);
    expect(onOpenReading).toHaveBeenCalledTimes(1);
  });

  it("open after some reading: the minutes left; without a handler, the hint is words only", () => {
    render(<CalmDailyRings rings={rings({ readingMinutes: 3.2 })} streak={STREAK} />);
    expect(screen.queryByTestId("reading-synthesis-hint")).toBeNull();
    expect(screen.getByTestId("ring-line-reading-synthesis").textContent).toContain("or read 2 more min");
  });

  it("closed: says what closed it, and offers no click", () => {
    seen(1, 1 / 3, 1);
    const onOpenReading = vi.fn();
    render(<CalmDailyRings rings={rings(CLOSED_BY_INK_AND_NOTE)} streak={STREAK} onOpenReading={onOpenReading} />);
    const line = screen.getByTestId("ring-line-reading-synthesis");
    expect(line.textContent).toContain("Reading & Synthesis: closed · your handwriting, a note in the Reader");
    expect(line.getAttribute("data-closed")).toBe("true");
    expect(screen.queryByTestId("reading-synthesis-hint")).toBeNull();
  });

  it("closed by reading time names the minutes; an older sidecar's closed ring just says closed", () => {
    seen(1, 1 / 3, 1);
    const { unmount } = render(
      <CalmDailyRings rings={rings({ progress: 1, closed: true, sources: ["reading_time"], readingMinutes: 6.4 })} streak={STREAK} />
    );
    expect(screen.getByTestId("ring-line-reading-synthesis").textContent).toContain("closed · 6 min reading");
    unmount();
    render(<CalmDailyRings rings={rings({ progress: 1, closed: true, sources: undefined })} streak={STREAK} />);
    expect(screen.getByTestId("ring-line-reading-synthesis").textContent).toMatch(/Reading & Synthesis: closed$/);
  });
});

describe("ring motion after completion", () => {
  it("the first showing of a day moves nothing and remembers what it showed", () => {
    render(<CalmDailyRings rings={rings(CLOSED_BY_INK_AND_NOTE)} streak={STREAK} />);
    expect(outerArc().getAttribute("data-motion")).toBe("still");
    expect(outerArc().style.transition).toBe("none");
    expect(outerArc().getAttribute("stroke-dashoffset")).toBe("0.00");
    expect(screen.queryByTestId("ring-arc-reading-synthesis-glow")).toBeNull();
    expect(readSeen(DAY)).toEqual({ showUp: 1, activeRecall: 1 / 3, readingSynthesis: 1 });
  });

  it("runs from the last-seen value to now, then the just-closed ring glows once and its line says closed", async () => {
    seen(1, 1 / 3, 0);
    render(<CalmDailyRings rings={rings(CLOSED_BY_INK_AND_NOTE)} streak={STREAK} onOpenReading={vi.fn()} />);
    // Drawn first where it was last seen, with no transition yet; the line still the open hint.
    expect(outerArc().getAttribute("data-from")).toBe("0.0000");
    expect(outerArc().getAttribute("data-to")).toBe("1.0000");
    expect(outerArc().getAttribute("stroke-dashoffset")).toBe(OUTER.toFixed(2));
    expect(outerArc().style.transition).toBe("none");
    expect(screen.getByTestId("ring-line-reading-synthesis").getAttribute("data-closed")).toBe("false");
    // Remembered at once: leaving and coming back does not replay it.
    expect(readSeen(DAY)?.readingSynthesis).toBe(1);
    // Then it runs to now, ease-out over the motion's length.
    await waitFor(() => expect(outerArc().getAttribute("stroke-dashoffset")).toBe("0.00"));
    expect(outerArc().style.transition).toContain(`stroke-dashoffset ${RING_MOTION_MS}ms`);
    expect(outerArc().style.transition).toContain("cubic-bezier");
    expect(outerArc().getAttribute("data-motion")).toBe("moving");
    // Arrived: one glow, and the line switches to closed.
    await waitFor(() => expect(outerArc().getAttribute("data-motion")).toBe("arrived"), { timeout: RING_MOTION_MS + 1500 });
    expect(screen.getByTestId("ring-arc-reading-synthesis-glow").getAttribute("class")).toBe("ll-ring-glow");
    expect(screen.getByTestId("ring-line-reading-synthesis").textContent).toContain("closed · your handwriting");
    // The rings that did not change never moved.
    expect(screen.getByTestId("ring-arc-show-up").getAttribute("data-motion")).toBe("still");
    expect(screen.getByTestId("ring-arc-active-recall").style.transition).toBe("none");
  });

  it("a ring that grew without closing runs but neither glows nor says closed", async () => {
    seen(1, 0, 0);
    render(<CalmDailyRings rings={rings({}, 2 / 3)} streak={STREAK} />);
    const recall = screen.getByTestId("ring-arc-active-recall");
    expect(recall.getAttribute("data-from")).toBe("0.0000");
    await waitFor(() => expect(recall.getAttribute("data-motion")).toBe("arrived"), { timeout: RING_MOTION_MS + 1500 });
    expect(screen.queryByTestId("ring-arc-active-recall-glow")).toBeNull();
    expect(screen.getByTestId("ring-line-active-recall").textContent).not.toContain("closed");
  });

  it("nothing moves when nothing changed since last seen", () => {
    seen(1, 1 / 3, 1);
    render(<CalmDailyRings rings={rings(CLOSED_BY_INK_AND_NOTE)} streak={STREAK} />);
    for (const id of ["ring-arc-show-up", "ring-arc-active-recall", "ring-arc-reading-synthesis"]) {
      expect(screen.getByTestId(id).getAttribute("data-motion")).toBe("still");
      expect(screen.getByTestId(id).style.transition).toBe("none");
    }
    expect(screen.queryByTestId("ring-arc-reading-synthesis-glow")).toBeNull();
  });

  it("new progress while Today stays open runs from what was on screen", async () => {
    seen(1, 1 / 3, 0);
    const { rerender } = render(<CalmDailyRings rings={rings()} streak={STREAK} />);
    expect(outerArc().getAttribute("data-motion")).toBe("still");
    rerender(<CalmDailyRings rings={rings(CLOSED_BY_INK_AND_NOTE)} streak={STREAK} />);
    expect(outerArc().getAttribute("data-from")).toBe("0.0000");
    await waitFor(() => expect(outerArc().getAttribute("data-motion")).toBe("arrived"), { timeout: RING_MOTION_MS + 1500 });
    expect(screen.getByTestId("ring-arc-reading-synthesis-glow")).toBeTruthy();
  });

  it("under prefers-reduced-motion nothing moves or glows, and the seen value still updates", () => {
    reduceMotion(true);
    seen(1, 1 / 3, 0);
    render(<CalmDailyRings rings={rings(CLOSED_BY_INK_AND_NOTE)} streak={STREAK} />);
    expect(outerArc().getAttribute("data-motion")).toBe("still");
    expect(outerArc().style.transition).toBe("none");
    expect(outerArc().getAttribute("stroke-dashoffset")).toBe("0.00");
    expect(screen.queryByTestId("ring-arc-reading-synthesis-glow")).toBeNull();
    expect(screen.getByTestId("ring-line-reading-synthesis").getAttribute("data-closed")).toBe("true");
    expect(readSeen(DAY)?.readingSynthesis).toBe(1);
  });

  it("keeps only today's last-seen key", () => {
    window.localStorage.setItem(`${RINGS_SEEN_PREFIX}2026-12-06`, JSON.stringify({ showUp: 1, activeRecall: 1, readingSynthesis: 1 }));
    window.localStorage.setItem("learnloop.other", "kept");
    render(<CalmDailyRings rings={rings()} streak={STREAK} />);
    expect(window.localStorage.getItem(`${RINGS_SEEN_PREFIX}2026-12-06`)).toBeNull();
    expect(window.localStorage.getItem(SEEN_KEY)).not.toBeNull();
    expect(window.localStorage.getItem("learnloop.other")).toBe("kept");
  });

  it("planMotion: grows only forward, never from an unseen day", () => {
    const now = { showUp: 1, activeRecall: 0.5, readingSynthesis: 1 };
    expect(planMotion(null, now, false).readingSynthesis).toEqual({ from: 1, to: 1, moving: false, justClosed: false });
    const shrunk = planMotion({ showUp: 1, activeRecall: 1, readingSynthesis: 1 }, now, false).activeRecall;
    expect(shrunk).toEqual({ from: 0.5, to: 0.5, moving: false, justClosed: false });
    expect(planMotion({ showUp: 0, activeRecall: 0, readingSynthesis: 0 }, now, true).showUp.moving).toBe(false);
    expect(planMotion({ showUp: 0, activeRecall: 0, readingSynthesis: 0 }, now, false).showUp).toEqual({ from: 0, to: 1, moving: true, justClosed: true });
  });
});
