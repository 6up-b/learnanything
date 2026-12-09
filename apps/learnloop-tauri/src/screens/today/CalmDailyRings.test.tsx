// WB3 Workstream 5 (DA1–DA8) React component tests:
// CalmDailyRings, IgnitionLaunchCard, ZeroSighWrapUp, FrictionReactionChips,
// MotivationAnchorToggle, and PreRevealHunchBox.
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { CalmDailyRings, type DailyRingsData, type HumaneStreakData, type Trends28dData } from "./CalmDailyRings";
import { IgnitionLaunchCard, type IgnitionStepData } from "./IgnitionLaunchCard";
import { ZeroSighWrapUp, type EvergreenRevisitData, type WrapUpSummaryData } from "./ZeroSighWrapUp";
import { FrictionReactionChips } from "../practice/FrictionReactionChips";
import { MotivationAnchorToggle } from "../practice/MotivationAnchorToggle";
import { PreRevealHunchBox } from "../desks/companion/PreRevealHunchBox";

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

const SAMPLE_RINGS: DailyRingsData = {
  day: "2026-11-25",
  rings: {
    showUp: { label: "Show Up", current: 1, target: 1, progress: 1, closed: true },
    activeRecall: { label: "Active Recall", current: 2, target: 3, progress: 0.6667, closed: false },
    readingSynthesis: { label: "Reading & Synthesis", current: 0, target: 1, progress: 0, closed: false }
  },
  allClosed: false
};

const SAMPLE_STREAK: HumaneStreakData = {
  today: "2026-11-25",
  streakDays: 12,
  pausedDaysInStreak: 2,
  todayActive: true,
  todayPaused: false,
  unpausedGapDays: 0,
  freshStartNeeded: false,
  label: "12-day streak · 2 rest days paused",
  rhythm14d: Array.from({ length: 14 }, (_, idx) => ({
    day: `2026-11-${String(12 + idx).padStart(2, "0")}`,
    status: idx === 5 ? "paused" : idx === 13 ? "active" : idx % 3 === 0 ? "missed" : "active",
    reason: idx === 5 ? "travel" : null
  }))
};

const SAMPLE_TRENDS: Trends28dData = {
  windowDays: 28,
  coldCheckFluency: { direction: "up", arrow: "↑", recentMean: 0.88, priorMean: 0.76 },
  practiceRhythm: { direction: "steady", arrow: "→", recentActiveDays: 9, priorActiveDays: 9 },
  summaryLine: "answers on your own ↑ · rhythm steady"
};

describe("CalmDailyRings", () => {
  it("renders 3-arc SVG, honest paused streak label, 14-day rhythm dots, 28d trends, and pause toggle", () => {
    const onTogglePauseDay = vi.fn();
    render(
      <CalmDailyRings
        rings={SAMPLE_RINGS}
        streak={SAMPLE_STREAK}
        trends28d={SAMPLE_TRENDS}
        onTogglePauseDay={onTogglePauseDay}
      />
    );

    expect(screen.getByTestId("calm-rings-svg")).toBeTruthy();
    expect(screen.getByTestId("ring-arc-show-up")).toBeTruthy();
    expect(screen.getByTestId("ring-arc-active-recall")).toBeTruthy();
    expect(screen.getByTestId("ring-arc-reading-synthesis")).toBeTruthy();
    expect(screen.getByTestId("humane-streak-label").textContent).toBe("12-day streak · 2 rest days paused");
    expect(screen.getByTestId("trends-28d-line").textContent).toContain("answers on your own ↑");

    const strip = screen.getByTestId("rhythm-14d-strip");
    expect(strip.children.length).toBe(14);
    expect(screen.getByTestId("rhythm-dot-2026-11-17").getAttribute("data-status")).toBe("paused");

    fireEvent.click(screen.getByTestId("pause-reason-travel"));
    fireEvent.click(screen.getByTestId("pause-day-toggle"));
    expect(onTogglePauseDay).toHaveBeenCalledWith("2026-11-25", "pause", "travel");
  });

  it("UX-165: no pause reason reads as chosen before the learner picks one", () => {
    // UX journey audit part 4 (exam-r4 #3 and three more walks): "rest" looked switched on, read as a rest day.
    const onTogglePauseDay = vi.fn();
    render(<CalmDailyRings rings={SAMPLE_RINGS} streak={SAMPLE_STREAK} trends28d={SAMPLE_TRENDS}
                           onTogglePauseDay={onTogglePauseDay} />);
    for (const value of ["rest", "travel", "crunch", "other"]) {
      expect(screen.getByTestId(`pause-reason-${value}`).getAttribute("aria-pressed"), value).toBe("false");
    }
    fireEvent.click(screen.getByTestId("pause-day-toggle"));
    expect(onTogglePauseDay).toHaveBeenCalledWith("2026-11-25", "pause", "rest");
  });
});

describe("IgnitionLaunchCard", () => {
  const step: IgnitionStepData = {
    kind: "plan_next",
    title: "One warm-up question from today's plan",
    ctaLabel: "Start 60s Ignition",
    estimatedSeconds: 90,
    penFree: true,
    prompt: null
  };

  it("displays cliffhanger headline, Fresh-Start banner, and launches on click or Enter", () => {
    const onStartIgnition = vi.fn();
    const onOpenFullPlan = vi.fn();
    render(
      <IgnitionLaunchCard
        headline="Check why KL drops in §10.1.2"
        headlineSource="cliffhanger"
        eventAnchor="Right after morning coffee"
        ignitionStep={step}
        freshStart={{ needed: true, unpausedGapDays: 4, message: "Fresh start — one calm 60s warm-up." }}
        plannedMinutes={15}
        onStartIgnition={onStartIgnition}
        onOpenFullPlan={onOpenFullPlan}
      />
    );

    expect(screen.getByTestId("fresh-start-banner").textContent).toContain("Fresh Start");
    expect(screen.getByTestId("event-anchor-cue").textContent).toContain("Right after morning coffee");
    expect(screen.getByTestId("ignition-headline").textContent).toBe("Check why KL drops in §10.1.2");

    fireEvent.keyDown(screen.getByTestId("ignition-launch-card"), { key: "Enter" });
    expect(onStartIgnition).toHaveBeenCalledWith(step);

    fireEvent.click(screen.getByTestId("open-full-plan-link"));
    expect(onOpenFullPlan).toHaveBeenCalledOnce();
  });

  it("offers clean Minimum Viable Day exit once Ignition is completed", () => {
    const onKeepGoing = vi.fn();
    const onDoneForToday = vi.fn();
    render(
      <IgnitionLaunchCard
        headline="Active thread"
        ignitionStep={step}
        ignitionCompleted
        onStartIgnition={vi.fn()}
        onKeepGoing={onKeepGoing}
        onDoneForToday={onDoneForToday}
      />
    );
    expect(screen.getByTestId("ignition-mvd-done").textContent).toContain("Show Up ring closed");
    fireEvent.click(screen.getByTestId("ignition-done-today"));
    expect(onDoneForToday).toHaveBeenCalledOnce();
    fireEvent.click(screen.getByTestId("ignition-keep-going"));
    expect(onKeepGoing).toHaveBeenCalledOnce();
  });

  // Owner, 2026-12-07: with a session under way the card stays, its one step continuing the session.
  it("resume variant: one Continue step (click or Enter), no cold step, Fresh-Start or prompt", () => {
    const onResume = vi.fn();
    const onStartIgnition = vi.fn();
    render(
      <IgnitionLaunchCard
        headline="Check why KL drops in §10.1.2"
        headlineSource="cliffhanger"
        ignitionStep={{ ...step, prompt: "Say the ELBO in one line" }}
        freshStart={{ needed: true, unpausedGapDays: 4, message: "Fresh start" }}
        onStartIgnition={onStartIgnition}
        resume={{ label: "Continue · 3 questions left", onResume }}
      />
    );
    const card = screen.getByTestId("ignition-launch-card");
    expect(card.getAttribute("data-variant")).toBe("resume");
    expect(screen.queryByTestId("start-ignition-btn")).toBeNull();
    expect(screen.queryByTestId("fresh-start-banner")).toBeNull();
    expect(screen.queryByTestId("ignition-prompt-preview")).toBeNull();
    expect(screen.getByTestId("ignition-headline").textContent).toBe("Check why KL drops in §10.1.2");
    const button = screen.getByTestId("ignition-resume-btn");
    expect(button.textContent).toContain("Continue · 3 questions left");
    fireEvent.click(button);
    fireEvent.keyDown(card, { key: "Enter" });
    expect(onResume).toHaveBeenCalledTimes(2);
    expect(onStartIgnition).not.toHaveBeenCalled();
  });
});

describe("ZeroSighWrapUp", () => {
  const summary: WrapUpSummaryData = {
    today: "2026-11-25",
    wholeLibrarySolidPct: 91,
    sessionAttempts: 10,
    hardestSharePct: 8,
    contextLine: "Today focused on your hardest 8%. Across your active library, ~91% of concepts remain solid.",
    peakReceipts: [
      { receiptId: "rcpt_certified_lo_elbo", attemptId: "att_1", practiceItemId: "pi_1", label: "ELBO decomposition", badge: "●", kind: "demonstrated_cold" }
    ],
    cliffhangerPrompt: "Handle for tomorrow?"
  };
  const revisit: EvergreenRevisitData = {
    kind: "pad_block",
    blockId: "b_ev",
    padId: "p_ev",
    excerpt: "Mean-field drops posterior covariance.",
    ageDays: 21,
    prompt: "Still believe this? Edit or keep",
    estimatedSeconds: 90
  };

  it("renders whole-library context, Peak-End receipts, cliffhanger form, and evergreen revisit", () => {
    const onSaveCliffhanger = vi.fn();
    const onEvergreenAction = vi.fn();
    render(
      <ZeroSighWrapUp
        summary={summary}
        evergreenRevisit={revisit}
        onSaveCliffhanger={onSaveCliffhanger}
        onEvergreenAction={onEvergreenAction}
      />
    );

    expect(screen.getByTestId("whole-library-context").textContent).toContain("~91% of concepts remain solid");
    expect(screen.getByTestId("peak-receipt-att_1").textContent).toContain("ELBO decomposition");

    // UX journey audit part 4, UX-166 (returner-r4 #112, beginner-r4 #127): the example named a book section the
    // learner does not have.
    expect(screen.getByTestId("cliffhanger-input").getAttribute("placeholder")).not.toMatch(/§|KL/);
    fireEvent.change(screen.getByTestId("cliffhanger-input"), { target: { value: "Verify coordinate update step" } });
    fireEvent.submit(screen.getByTestId("cliffhanger-form"));
    expect(onSaveCliffhanger).toHaveBeenCalledWith("Verify coordinate update step");
    expect(screen.getByTestId("cliffhanger-saved-status").textContent).toContain("Verify coordinate update step");

    fireEvent.click(screen.getByTestId("evergreen-keep"));
    expect(onEvergreenAction).toHaveBeenCalledWith("keep", revisit);
    expect(screen.queryByTestId("evergreen-revisit-card")).toBeNull();
  });
});

describe("FrictionReactionChips", () => {
  it("records reaction and surfaces 1-click Return to passage + c bridge for parroting and fuzzy_why", () => {
    const onSelect = vi.fn();
    const onOpenReturnBridge = vi.fn();
    const bridge = { available: true, label: "Return to passage + c", extractionId: "ext_1", spanId: "span_3" };

    render(
      <FrictionReactionChips
        attemptId="att_7"
        returnBridge={bridge}
        onSelect={onSelect}
        onOpenReturnBridge={onOpenReturnBridge}
      />
    );

    expect(screen.queryByTestId("reaction-return-bridge")).toBeNull();
    fireEvent.click(screen.getByTestId("reaction-chip-parroting"));
    expect(onSelect).toHaveBeenCalledWith("att_7", "parroting");

    const bridgeBtn = screen.getByTestId("reaction-return-bridge");
    expect(bridgeBtn.textContent).toContain("Return to passage + c");
    fireEvent.click(bridgeBtn);
    expect(onOpenReturnBridge).toHaveBeenCalledWith(bridge);

    // Selecting already_solid hides the return bridge.
    fireEvent.click(screen.getByTestId("reaction-chip-already_solid"));
    expect(screen.queryByTestId("reaction-return-bridge")).toBeNull();
  });
});

describe("MotivationAnchorToggle", () => {
  const anchor = {
    practiceItemId: "pi_quest_1",
    toggleLabel: "why I saved this ▸",
    originSummary: "Origin: you asked this on 2026-11-12 while debugging Exercise 5.14."
  };

  it("stays strictly hidden pre-answer and toggles collapsed origin post-answer", () => {
    const { rerender } = render(<MotivationAnchorToggle answered={false} anchor={anchor} />);
    expect(screen.queryByTestId("motivation-anchor")).toBeNull();

    rerender(<MotivationAnchorToggle answered={true} anchor={anchor} />);
    const toggle = screen.getByTestId("motivation-anchor-toggle");
    expect(toggle.textContent).toBe("why I saved this ▸");
    expect(screen.queryByTestId("motivation-anchor-body")).toBeNull();

    fireEvent.click(toggle);
    expect(screen.getByTestId("motivation-anchor-body").textContent).toContain("Exercise 5.14");
  });
});

describe("PreRevealHunchBox", () => {
  it("skips in 1 keystroke on empty Enter, submits text on non-empty Enter, and auto-hides on factual lookup", () => {
    const onSubmitHunch = vi.fn();
    const onSkip = vi.fn();
    const { rerender } = render(
      <PreRevealHunchBox onSubmitHunch={onSubmitHunch} onSkip={onSkip} />
    );

    const input = screen.getByTestId("pre-reveal-hunch-input");
    fireEvent.keyDown(input, { key: "Enter" });
    expect(onSkip).toHaveBeenCalledOnce();

    fireEvent.change(input, { target: { value: "Log concavity gives the lower bound" } });
    fireEvent.keyDown(input, { key: "Enter" });
    expect(onSubmitHunch).toHaveBeenCalledWith("Log concavity gives the lower bound");

    rerender(<PreRevealHunchBox isFactualLookup onSubmitHunch={onSubmitHunch} onSkip={onSkip} />);
    expect(screen.queryByTestId("pre-reveal-hunch-box")).toBeNull();
  });
});
