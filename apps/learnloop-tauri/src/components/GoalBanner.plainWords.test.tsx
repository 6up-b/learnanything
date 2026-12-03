// The goal report in plain words (F6, P10; walks student-1 #128, beginner-1 #84, seasoned-1 #12): the report behind
// the goal card's details said "BEHIND" beside "on track / getting there" on the card, "≈ 1 qualifying attempts
// outstanding", "certified · examined · untouched", "held-out coverage", facet ids and "probe". Every line it can
// show, with a report that fills each of them, now meets the glossary, and the standing is the card's.
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import type { ExamStatusSnapshot, GoalAtRiskFacetDto, GoalDto, GoalPaceDto, GoalReportSummaryDto } from "../api/dto";
import { findJargon } from "../copy/denyList";
import { GoalBanner } from "./GoalBanner";
import { goalStanding } from "./GoalCard";

const { api } = vi.hoisted(() => ({
  api: {
    getGoalReportSeries: vi.fn(),
    getExamStatus: vi.fn(),
    getGoalReport: vi.fn()
  }
}));
vi.mock("../api/client", () => ({ api }));

const NOW = Date.parse("2026-11-17T18:00:00Z");

beforeEach(() => {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(NOW);
  const store = new Map<string, string>([["learnloop.goalCertified.goal_1", "2"]]);
  vi.stubGlobal("localStorage", {
    getItem: (key: string) => store.get(key) ?? null,
    setItem: (key: string, value: string) => void store.set(key, value),
    removeItem: (key: string) => void store.delete(key),
    clear: () => store.clear()
  });
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.clearAllMocks();
});

function pace(overrides: Partial<GoalPaceDto> = {}): GoalPaceDto {
  return {
    attemptsPerDay: 3,
    attemptsLast14d: 30,
    daysLeft: 22,
    attemptsRemaining: 12,
    neededPerDay: 1,
    onPace: true,
    attemptsLogged: 41,
    paceKind: "qualifying",
    ...overrides
  };
}

function report(overrides: Partial<GoalReportSummaryDto> = {}): GoalReportSummaryDto {
  return {
    onTrackCount: 5,
    total: 9,
    onTrackFraction: 0.55,
    atRiskCount: 3,
    horizon: "2026-12-09T00:00:00Z",
    dueAt: "2026-12-09T18:00:00Z",
    certifiedCount: 4,
    examinedCount: 6,
    attainmentFraction: 0.85,
    predictedRecallMean: 0.71,
    attemptsRemaining: 12,
    attemptsRemainingIsPartial: true,
    attemptsRemainingDetail: { unreachable: 1, noSupply: 1, lowerBound: 1 },
    pace: pace(),
    latestExam: { score: 0.7, completedAt: "2026-11-10T10:00:00Z" },
    ...overrides
  };
}

function goal(summary: GoalReportSummaryDto, overrides: Partial<GoalDto> = {}): GoalDto {
  return {
    id: "goal_1",
    title: "Linear algebra midterm",
    intentSentence: "Pass the midterm",
    creationSource: "learner",
    resolvedQuestSentence: "Be ready for the midterm on eigenvalues",
    questBasis: "explicit_intent",
    status: "active",
    priority: 1,
    targetRecall: 0.8,
    dueAt: "2026-12-09T18:00:00Z",
    facetScope: { concepts: ["eigen"], facets: [] },
    exam: { enabled: true, itemCount: 10 },
    practicableItemCount: 14,
    createdAt: "2026-11-01T10:00:00Z",
    updatedAt: "2026-11-01T10:00:00Z",
    report: summary,
    ...overrides
  };
}

const AT_RISK: GoalAtRiskFacetDto[] = [
  {
    learningObjectId: "lo_eigen", learningObjectTitle: "Eigenvalues", facetId: "eigen_char_poly", facetTitle: "The characteristic polynomial",
    label: "known_gap", currentRecall: 0.4, projectedRecall: 0.3, ready: 0.42, measurementState: "measured", evidenceMass: 0.3,
    certified: false, attemptsToCertify: 3, demonstrated: false
  },
  {
    learningObjectId: "lo_diag", learningObjectTitle: "Diagonalising", facetId: "diag_basis", facetTitle: null,
    label: "unexamined", currentRecall: null, projectedRecall: null, measurementState: "unknown",
    certified: false, attemptsToCertify: null, demonstrated: false
  },
  {
    learningObjectId: "lo_trace", learningObjectTitle: "Trace", facetId: "trace_sum", facetTitle: "trace_sum",
    label: "solid", currentRecall: 0.7, projectedRecall: 0.6, ready: 0.66, measurementState: "inferred", evidenceMass: 0.6,
    certified: true, attemptsToCertify: 0, demonstrated: true
  }
];

const EXAM: ExamStatusSnapshot = {
  version: 1, goalId: "goal_1", inWindow: true, daysUntilDue: 22, pastDueGrace: false, existingSessionId: null,
  poolItemCount: 0, uncoveredFacets: ["eigen_char_poly", "diag_basis"], reservationDeferred: true, reservableCandidateCount: 1
};

async function showFull(g: GoalDto): Promise<HTMLElement> {
  api.getGoalReportSeries.mockReturnValue(new Promise(() => undefined));
  api.getExamStatus.mockResolvedValue(EXAM);
  api.getGoalReport.mockResolvedValue({ version: 1, goal: g, report: { ...g.report, atRisk: AT_RISK } });
  const view = render(
    <GoalBanner goals={[g]} onError={() => undefined} onPracticeAtRisk={() => undefined} onTakeExam={() => undefined}
      onNewGoal={() => undefined} onGoalChanged={() => undefined} />
  );
  await screen.findByText(/practice exam not ready/);
  await act(async () => {
    fireEvent.click(screen.getByText(/to do: 3 skills need work/));
  });
  await screen.findByText("Eigenvalues");
  return view.container;
}

it("every line of a filled-in goal report is in plain words, with no skill id on it", async () => {
  const container = await showFull(goal(report()));
  const text = container.textContent ?? "";
  expect(findJargon(text)).toEqual([]);
  expect(text).not.toMatch(/eigen_char_poly|diag_basis|trace_sum/);
  expect(text).not.toMatch(/qualifying|attempts outstanding|untouched|examined|held-out|reservable|≈|pp this week|OVERDUE/);
});

it("the standing is the goal card's words, never the old capitals", async () => {
  const g = goal(report());
  await showFull(g);
  expect(screen.getByTestId("goal-status").textContent).toBe("getting there");
  expect(goalStanding(g)).toBe("getting there");
});

it("says how far the goal is in a sentence, with each reason the count is only 'at least'", async () => {
  await showFull(goal(report()));
  expect(
    screen.getByText(
      "At least 12 more answers on your own would get you there: at your recent pace on this goal of 3 a day, that's about 4 days, and 22 days are left before the due date. On pace."
    )
  ).toBeTruthy();
  expect(
    screen.getByText(
      /1 skill can't be shown on your own yet with the kind of question this goal needs; 1 skill has no questions yet, so they can't count until some are written; 1 skill has been answered enough but is still below the aim\./
    )
  ).toBeTruthy();
  expect(screen.getByText(/4 on your own · 2 tried/)).toBeTruthy();
  expect(screen.getByText(/3 not tried yet/)).toBeTruthy();
  expect(screen.getByText(/2 more on your own|1 more skill on your own|2 more skills on your own/)).toBeTruthy();
});

it("names each skill in the list by its title and says what it needs", async () => {
  await showFull(goal(report()));
  expect(screen.getByText("The characteristic polynomial")).toBeTruthy();
  expect(screen.getByText("about 3 answers")).toBeTruthy();
  expect(screen.getByText("no questions yet")).toBeTruthy();
  expect(screen.getByText("likely to recall 66% (estimated from related answers)")).toBeTruthy();
  expect(screen.getByText(/practice exam not ready: 1 question could be kept aside; none kept aside yet for 2 skills/)).toBeTruthy();
  expect(screen.getByRole("button", { name: "practise what needs work ↵" })).toBeTruthy();
});

it("a passed due date and no recent practice are said plainly", async () => {
  vi.setSystemTime(Date.parse("2026-12-12T18:00:00Z"));
  const g = goal(report({ attemptsRemainingIsPartial: false, attemptsRemainingDetail: undefined, pace: pace({ attemptsLast14d: 0, attemptsPerDay: 0, daysLeft: -3 }) }));
  render(<GoalBanner goals={[g]} onError={() => undefined} onPracticeAtRisk={() => undefined} onNewGoal={() => undefined} onGoalChanged={() => undefined} />);
  expect(screen.getByText("3 days past due")).toBeTruthy();
  expect(
    screen.getByText(
      "About 12 more answers on your own would get you there. No practice on it in the last 14 days, so there's no pace to go by; the due date passed 3 days ago."
    )
  ).toBeTruthy();
});

it("days and rates read as whole days and one decimal, never the report's 20.42 (F6)", async () => {
  const g = goal(report({ attemptsRemainingIsPartial: false, attemptsRemainingDetail: undefined, pace: pace({ daysLeft: 20.42, attemptsPerDay: 1.43, onPace: false, neededPerDay: 2.35 }) }));
  render(<GoalBanner goals={[g]} onError={() => undefined} onPracticeAtRisk={() => undefined} onNewGoal={() => undefined} onGoalChanged={() => undefined} />);
  expect(
    screen.getByText(
      "About 12 more answers on your own would get you there: at your recent pace on this goal of 1.4 a day, that's about 9 days, and 20 days are left before the due date. Behind pace: about 2.4 a day would be needed."
    )
  ).toBeTruthy();
});
