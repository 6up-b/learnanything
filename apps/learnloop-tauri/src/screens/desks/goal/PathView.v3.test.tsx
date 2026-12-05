import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { FixtureGoal } from "../../../fixtures/desks/goal";
import { FIXTURE_SOURCES } from "../../../fixtures/desks/sources";
import { StackedSpines, type StackedSpineItem } from "../StackedSpines";
import { GoalBand } from "./GoalBand";
import { indexLens } from "./model";
import { PathView } from "./PathView";

const BOOK = FIXTURE_SOURCES.book.extractionId;
afterEach(cleanup);

function makePathProps(overrides: Partial<Parameters<typeof PathView>[0]> = {}) {
  const goal = new FixtureGoal();
  const skippable = indexLens(goal.lens(BOOK))!.bySpan.get(`${BOOK}_s6_1`)!;
  return {
    band: goal.band(),
    here: "lo_fx_softmax",
    notNeeded: [{ extractionId: BOOK, book: "Softmax, a short book", section: skippable }],
    onClose: vi.fn(),
    onDepth: vi.fn(),
    onOpen: vi.fn(),
    onUseInstead: vi.fn(),
    onReadAnyway: vi.fn(),
    onAddPhrase: vi.fn(),
    onCorrect: vi.fn(),
    ...overrides,
  };
}

describe("PathView v3 (RP1–RP4)", () => {
  it("renders non-modal Side-Peek rail mode, toggles expand/collapse with shift+p, and supports Dock as slot", () => {
    const onToggleMode = vi.fn();
    const onDockAsSlot = vi.fn();
    render(
      <PathView
        {...makePathProps({
          docked: true,
          onToggleMode,
          onDockAsSlot,
        })}
      />,
    );

    const rail = screen.getByRole("complementary", { name: "your path" });
    expect(rail.getAttribute("data-path-mode")).toBe("rail");
    expect(screen.queryByRole("dialog", { name: "your path" })).toBeNull();

    // Shift+P expands from rail -> full dialog
    fireEvent.keyDown(rail, { key: "P", shiftKey: true });
    expect(onToggleMode).toHaveBeenCalledTimes(1);
    const expanded = screen.getByRole("dialog", { name: "your path" });
    expect(expanded.getAttribute("data-path-mode")).toBe("full");

    // Dock as slot action works
    fireEvent.click(screen.getByRole("button", { name: "open as a window" }));
    expect(onDockAsSlot).toHaveBeenCalledTimes(1);
  });

  it("switches between Spine, DAG, and Trace views", () => {
    const onOpen = vi.fn();
    render(
      <PathView
        {...makePathProps({
          onOpen,
          traceEntries: [
            {
              extractionId: BOOK,
              sectionId: `${BOOK}_s1`,
              title: "1 Scores into weights",
              book: "Softmax, a short book",
              visitedAt: "2026-11-20T12:00:00Z",
              startSpanId: `${BOOK}_s1_h`,
            },
          ],
        })}
      />,
    );

    expect(screen.getByRole("tab", { name: "path" }).getAttribute("aria-selected")).toBe("true");
    fireEvent.click(screen.getByRole("tab", { name: "what needs what" }));
    expect(document.querySelector("[data-gp-dag]")).toBeTruthy();
    expect(document.querySelectorAll("[data-gp-dag-node]").length).toBeGreaterThan(0);

    fireEvent.click(screen.getByRole("tab", { name: "read so far" }));
    expect(document.querySelector("[data-gp-trace-view]")).toBeTruthy();
    fireEvent.click(document.querySelector(`[data-gp-trace-item='${BOOK}_s1']`)!);
    expect(onOpen).toHaveBeenCalledWith({ extractionId: BOOK, startSpanId: `${BOOK}_s1_h` });
  });

  it("activates Marimo asymmetric upstream/downstream trace and clears on Esc", () => {
    const onRequestTrace = vi.fn();
    const onClose = vi.fn();
    render(
      <PathView
        {...makePathProps({
          onClose,
          onRequestTrace,
          dependencyTrace: {
            lo_fx_softmax: {
              upstreamBlockers: [{ learningObjectId: "lo_fx_xent" }],
              downstreamUnlocks: [{ learningObjectId: "lo_fx_attend" }],
            },
          },
        })}
      />,
    );

    fireEvent.click(document.querySelector("[data-gp-trace-up='lo_fx_softmax']")!);
    expect(onRequestTrace).toHaveBeenCalledWith("lo_fx_softmax", "upstream");
    expect(document.querySelector("[data-gp-lo='lo_fx_xent']")!.getAttribute("data-trace-state")).toBe("highlighted");
    expect(document.querySelector("[data-gp-lo='lo_fx_attend']")!.getAttribute("data-trace-state")).toBe("dimmed");

    // First Esc clears the trace filter instead of closing the path view
    fireEvent.keyDown(screen.getByRole("dialog", { name: "your path" }), { key: "Escape" });
    expect(document.querySelector("[data-gp-trace-banner]")).toBeNull();
    expect(onClose).not.toHaveBeenCalled();

    // Downstream toggle highlights downstream unlocks
    fireEvent.click(document.querySelector("[data-gp-trace-down='lo_fx_softmax']")!);
    expect(document.querySelector("[data-gp-lo='lo_fx_attend']")!.getAttribute("data-trace-state")).toBe("highlighted");
    expect(document.querySelector("[data-gp-lo='lo_fx_xent']")!.getAttribute("data-trace-state")).toBe("dimmed");
  });

  it("launches inline cold checks directly via 'Answer cold check here' and renders Timeful Pass-1 / Pass-2 strip", () => {
    const goal = new FixtureGoal();
    const baseBand = goal.band();
    const bandWithDue = {
      ...baseBand,
      learningObjects: baseBand.learningObjects!.map((dot, idx) =>
        idx === 1 ? { ...dot, check: "due" as const } : dot,
      ),
    };
    const onStartColdCheck = vi.fn();
    const onOpenPass2 = vi.fn();
    render(
      <PathView
        {...makePathProps({
          band: bandWithDue,
          onStartColdCheck,
          onOpenPass2,
          passInfo: {
            [`${BOOK}/${BOOK}_s1`]: {
              currentPass: 2,
              pass2Eligible: true,
              connectWithSection: "4 Cross-entropy",
              contrastPrompt: "Compare normalization with cross-entropy loss",
            },
          },
        })}
      />,
    );

    expect(screen.queryByText(/Open Today to answer on your own/)).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "answer it here" }));
    expect(onStartColdCheck).toHaveBeenCalledWith("lo_fx_softmax");

    expect(screen.getByText(/Pass 2 · Connect with §4 Cross-entropy/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Open Pass 2" }));
    expect(onOpenPass2).toHaveBeenCalledWith(BOOK, `${BOOK}_s1`);
  });
});

describe("GoalBand posture toggle (RP5) & StackedSpines (RP2)", () => {
  it("toggles Syllabus / Quest posture and displays compact ● / ◌ / ○ counts in quest mode", () => {
    const goal = new FixtureGoal();
    const onPostureChange = vi.fn();
    const { rerender } = render(
      <GoalBand
        band={goal.band()}
        goals={goal.goals().goals}
        here={null}
        dimOn={true}
        onToggleDim={vi.fn()}
        onPath={vi.fn()}
        onDepth={vi.fn()}
        onOpenLo={vi.fn()}
        onNext={vi.fn()}
        onChooseGoal={vi.fn()}
        onMapIt={vi.fn()}
        posture="syllabus"
        onPostureChange={onPostureChange}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "problems first" }));
    expect(onPostureChange).toHaveBeenCalledWith("quest");

    rerender(
      <GoalBand
        band={goal.band()}
        goals={goal.goals().goals}
        here={null}
        dimOn={true}
        onToggleDim={vi.fn()}
        onPath={vi.fn()}
        onDepth={vi.fn()}
        onOpenLo={vi.fn()}
        onNext={vi.fn()}
        onChooseGoal={vi.fn()}
        onMapIt={vi.fn()}
        posture="quest"
        onPostureChange={onPostureChange}
      />,
    );
    expect(document.querySelector("[data-quest-readiness]")!.textContent).toBe("0 ● · 1 ◌ · 4 ○");
  });

  it("renders up to 4 Matuschak vertical detour spines with overflow indicator and click-to-snap-back", () => {
    const spines: StackedSpineItem[] = [
      { windowId: "w1", title: "Bishop Ch 1", readiness: "demonstrated", locationLabel: "p. 12" },
      { windowId: "w2", title: "Bishop Ch 2", readiness: "in_progress", locationLabel: "¶4" },
      { windowId: "w3", title: "Murphy Ch 21", readiness: "untested", locationLabel: "p. 731" },
      { windowId: "w4", title: "Blei VI Review", readiness: "in_progress", locationLabel: "¶18" },
      { windowId: "w5", title: "MacKay Ch 33", readiness: "untested", locationLabel: "p. 422" },
    ];
    const onSelectSpine = vi.fn();
    const onShowOverflow = vi.fn();
    render(<StackedSpines spines={spines} onSelectSpine={onSelectSpine} onShowOverflow={onShowOverflow} />);

    expect(document.querySelectorAll("[data-spine-window]")).toHaveLength(4);
    const overflowBtn = document.querySelector("[data-spine-overflow]")!;
    expect(overflowBtn.textContent).toBe("+1");
    fireEvent.click(overflowBtn);
    expect(onShowOverflow).toHaveBeenCalledWith([spines[0]]);

    fireEvent.click(document.querySelector("[data-spine-window='w5']")!);
    expect(onSelectSpine).toHaveBeenCalledWith("w5");
  });
});
