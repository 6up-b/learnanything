// Daily-loop DL1: routing plan steps (§6.5, §6.10), the reader banner, and
// feedback's Next under the plan, through the real client and query cache.
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { PlanStepDto, SourceLibraryCard } from "../api/dto";
import { clear } from "../api/queryCache";

const { invoke } = vi.hoisted(() => ({ invoke: vi.fn() }));
vi.mock("@tauri-apps/api/core", () => ({ invoke }));

import { algoConfig, setAlgoConfig } from "./algoConfig";
import { getOrFetch, peek } from "../api/queryCache";
import { TAG } from "../api/queryTags";
import { minutesPerDay, nextPlanKeyLabel, planStepAction, questionInProgressLine, readerTargetForReading, rereadPlanAfterWorkbenchClosed, useNextPlanStep, waitingLine } from "./dailyPlan";
import { PlanReadingBanner } from "../components/PlanReadingBanner";

afterEach(() => { cleanup(); clear(); vi.clearAllMocks(); });

const ITEM: PlanStepDto = {
  kind: "item", planId: "p", blockId: "b", blockOrdinal: 1, practiceItemId: "pi_1", learningObjectId: "lo",
  learningObjectTitle: "Eigenvalues", origin: "chooser", schedulerCandidateId: "cand_1", boundary: false
};
const READING: PlanStepDto = {
  kind: "reading", planId: "p", blockId: "b2", blockOrdinal: 2, estMinutes: 12, boundary: false,
  reading: { sourceId: "src_book", extractionId: "ext", sectionId: "s3", sectionTitle: "§3.2", wordsLeft: 1440, partial: false, startSpanId: "span_9" }
};

it("routes an item in the block straight to practice and a new block through the plan", () => {
  expect(planStepAction(ITEM)).toEqual({
    type: "practice", practiceItemId: "pi_1", schedulerCandidateId: "cand_1", planPresentationId: null
  });
  // Router R2a: a served step carries its presentation, the receipt the answer binds to.
  expect(planStepAction({ ...ITEM, presentationId: "pres_1" })).toMatchObject({ planPresentationId: "pres_1" });
  expect(planStepAction({ ...ITEM, boundary: true })).toEqual({ type: "plan" });
  // The plan view's own Continue serves a new block's first item directly.
  expect(planStepAction({ ...ITEM, boundary: true }, { viaBlockLine: false }).type).toBe("practice");
  expect(planStepAction({ kind: "done", planId: "p", status: "complete", stopReason: null })).toEqual({ type: "plan" });
  expect(planStepAction(null)).toEqual({ type: "plan" });
});

it("opens a reading step in the reader at its section's first span", () => {
  const action = planStepAction(READING);
  expect(action.type).toBe("reader");
  const card = { sourceId: "src_book", title: "Book" } as SourceLibraryCard;
  const target = readerTargetForReading((action as { reading: (typeof READING & { kind: "reading" })["reading"] }).reading, [card]);
  // The passage names the reading it was found on (review fix round, major 7).
  expect(target).toEqual({ card, spanId: "span_9", reading: "ext" });
  expect(readerTargetForReading(READING.kind === "reading" ? READING.reading : (null as never), [])).toBeNull();
});

it("names what Next will do under the plan", () => {
  expect(nextPlanKeyLabel(false, ITEM)).toBe("next: Eigenvalues");
  expect(nextPlanKeyLabel(false, { ...ITEM, boundary: true })).toBe("next in today's plan");
  expect(nextPlanKeyLabel(false, READING)).toBe("next: continue reading §3.2");
  expect(nextPlanKeyLabel(false, { kind: "done", planId: "p", status: "complete", stopReason: null })).toBe("today's plan is done");
  expect(nextPlanKeyLabel(true, ITEM)).toBe("opening next…");
});

it("with the plan done, names the book's question Today offers instead, and says the plan is done only when there is none (UX-44)", () => {
  const done = { kind: "done", planId: "p", status: "complete", stopReason: null } as const;
  expect(nextPlanKeyLabel(false, done, { learningObjectTitle: "Construct a diagonalization" })).toBe("next: Construct a diagonalization");
  expect(nextPlanKeyLabel(false, done, "unknown")).toBe("next");
  expect(nextPlanKeyLabel(false, done, null)).toBe("today's plan is done");
  // A step the plan has next is named as before, whatever the books offer.
  expect(nextPlanKeyLabel(false, ITEM, { learningObjectTitle: "Construct a diagonalization" })).toBe("next: Eigenvalues");
});

it("returns to the plan from the reader and records that the learner left it", async () => {
  invoke.mockResolvedValue({ version: 1, enabled: true, plan: null });
  const onBack = vi.fn();
  render(
    <PlanReadingBanner
      reading={READING.kind === "reading" ? READING.reading : (null as never)}
      estMinutes={12}
      sessionId="s1"
      onBack={onBack}
      onError={vi.fn()}
    />
  );
  expect(screen.getByTestId("plan-reading-banner").textContent).toContain("Reading for today's plan · §3.2 · about 12 min");
  await act(async () => {
    fireEvent.click(screen.getByRole("button", { name: "Back to today's plan" }));
  });
  await waitFor(() => expect(onBack).toHaveBeenCalledOnce());
  expect(invoke).toHaveBeenCalledWith("plan_reading_ended", { input: { outcome: "left_reader", sessionId: "s1" } });
});

it("rounds minutes a day honestly: whole from 1, a decimal below, never up to 1", () => {
  expect(minutesPerDay(3.75)).toBe("4");
  expect(minutesPerDay(1)).toBe("1");
  expect(minutesPerDay(0.32)).toBe("0.3");
  expect(minutesPerDay(0.96)).toBe("1");
  expect(minutesPerDay(0.02)).toBe("less than 0.1");
  expect(minutesPerDay(0)).toBe("0");
});

it("UX Phase 4 round 7: Next under a waiting plan promises when it is back, and opens the plan view", () => {
  const step = {
    kind: "waiting" as const,
    planId: "plan",
    until: new Date(Date.now() + 90_000).toISOString(),
    minutes: 2,
    practiceItemId: "pi_cold",
    learningObjectId: "lo",
    learningObjectTitle: "Eigenvalues"
  };
  expect(nextPlanKeyLabel(false, step)).toBe("back in 2 min");
  expect(planStepAction(step)).toEqual({ type: "plan" });
  expect(waitingLine({ ...step, learningObjectTitle: null })).toBe("Nothing to do right now. Back in 2 min: one more question.");
});

describe("a question in progress (IH6)", () => {
  const HELD: PlanStepDto = { kind: "question_in_progress", planId: "p", workbenchSessionId: "wb", practiceItemId: "pi", learningObjectTitle: "ReLU" };

  it("goes to the plan view, and says plainly what is happening", () => {
    expect(planStepAction(HELD)).toEqual({ type: "plan" });
    expect(nextPlanKeyLabel(false, HELD)).toBe("next");
    expect(questionInProgressLine(HELD)).toBe("A question is in progress on ReLU. What comes next is chosen when you finish it or go on.");
    expect(questionInProgressLine({ learningObjectTitle: null })).toContain("A question is in progress. ");
  });

  it("feedback's Next is an explicit step: over a held read it serves, so it decides", async () => {
    const served = { ...ITEM, boundary: true };
    invoke.mockImplementation(async (command: string, args: { input?: { serve?: boolean } }) =>
      command === "next_plan_item"
        ? { version: 1, enabled: true, plan: null, step: args.input?.serve ? served : HELD }
        : null
    );
    let resolve: (() => Promise<PlanStepDto | null>) | null = null;
    function Probe() {
      resolve = useNextPlanStep("s1", true).resolve;
      return null;
    }
    render(<Probe />);
    await act(async () => {
      await Promise.resolve();
    });
    // The serve started its presentation, so its step opens: the block line would leave it running with nothing on screen.
    const step = await resolve!();
    expect(step).toEqual({ ...served, boundary: false });
    expect(planStepAction(step).type).toBe("practice");
    expect(invoke.mock.calls.filter(([command, args]) => command === "next_plan_item" && (args as { input: { serve: boolean } }).input.serve)).toHaveLength(1);
  });

  it("setting a problem aside re-reads the plan while the switch is on, and refetches nothing off", async () => {
    const key = ["get_daily_plan", "s1"] as const;
    await getOrFetch(key, async () => ({ read: 1 }), { tags: [TAG.queue] });
    setAlgoConfig({ workbench: { enabled: true } } as never);
    expect(algoConfig().workbenchOpenItem).toBe(false);
    rereadPlanAfterWorkbenchClosed();
    expect(peek(key).invalidatedAt).toBe(0);
    setAlgoConfig({ workbench: { enabled: true, openItem: true } } as never);
    expect(algoConfig().workbenchOpenItem).toBe(true);
    rereadPlanAfterWorkbenchClosed();
    expect(peek(key).invalidatedAt).toBeGreaterThan(0);
    setAlgoConfig({} as never);
  });
});
