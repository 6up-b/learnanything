// Progress in words (P10, F5): the lines above Progress's map say what is on your own, what is fading, where a goal
// stands and what is not tried yet, each from its read's own classification, or one honest line when nothing says.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { DecayPressureDto, GoalAtRiskFacetDto, GoalDto } from "../api/dto";
import { findJargon } from "../copy/denyList";
import { primaryGoalOf, progressLines, readProgressSummary } from "./progressWords";

const NOW = Date.parse("2026-11-17T18:00:00Z");

function goal(overrides: Partial<GoalDto> = {}): GoalDto {
  return {
    id: "goal_1", title: "Linear algebra midterm", intentSentence: null, creationSource: "learner", resolvedQuestSentence: null,
    questBasis: null, status: "active", priority: 1, targetRecall: 0.8, dueAt: "2026-12-09T18:00:00Z",
    facetScope: { concepts: ["eigen"], facets: [] }, exam: { enabled: false, itemCount: 0 }, practicableItemCount: 12,
    createdAt: "2026-11-01T10:00:00Z", updatedAt: "2026-11-01T10:00:00Z",
    report: {
      onTrackCount: 3, total: 9, onTrackFraction: 0.33, atRiskCount: 6, horizon: "2026-12-09T00:00:00Z", dueAt: "2026-12-09T18:00:00Z",
      certifiedCount: 3, examinedCount: 5, attainmentFraction: 0.82, predictedRecallMean: 0.7, attemptsRemaining: 8,
      attemptsRemainingIsPartial: false,
      pace: { attemptsPerDay: 2, attemptsLast14d: 20, daysLeft: 22, attemptsRemaining: 8, neededPerDay: 1, onPace: true, attemptsLogged: 30, paceKind: "qualifying" }
    },
    ...overrides
  };
}

function row(learningObjectTitle: string, label: GoalAtRiskFacetDto["label"]): GoalAtRiskFacetDto {
  return { learningObjectId: `lo_${learningObjectTitle}`, learningObjectTitle, facetId: `f_${learningObjectTitle}`, label, currentRecall: null, projectedRecall: null };
}

const DECAY: DecayPressureDto = {
  hasHistory: true,
  heldFlatCount: 1,
  facets: [
    { learningObjectId: "lo_dot", learningObjectTitle: "Dot product", facetId: "dot_a", readyNow: 0.6, crossesInDays: 0, hasHistory: true },
    { learningObjectId: "lo_dot", learningObjectTitle: "Dot product", facetId: "dot_b", readyNow: 0.62, crossesInDays: 0, hasHistory: true },
    { learningObjectId: "lo_proj", learningObjectTitle: "Projections", facetId: "proj", readyNow: 0.83, crossesInDays: 4, hasHistory: true },
    { learningObjectId: "lo_norm", learningObjectTitle: "Norms", facetId: "norm", readyNow: 0.95, crossesInDays: null, hasHistory: true }
  ]
};

const SUMMARY = readProgressSummary({
  version: 1, days: 7, since: "2026-11-10T18:00:00Z", pendingColdCheckCount: 0, allMovedCount: 5,
  movedToDemonstrated: [
    { id: "lo_sym", kind: "lo", title: "Symmetric matrices", movedAt: "2026-11-16T10:00:00Z" },
    { id: "lo_eig", kind: "lo", title: "Eigenvalues", movedAt: "2026-11-15T10:00:00Z" },
    { id: "facet_raw_id", kind: "facet", title: "facet_raw_id", movedAt: "2026-11-14T10:00:00Z" },
    { id: "lo_basis", kind: "lo", title: "Change of basis", movedAt: "2026-11-13T10:00:00Z" }
  ]
});

describe("progress in words", () => {
  // The empty goal's own sentence reads the clock for its days left.
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(NOW);
  });
  afterEach(() => vi.useRealTimers());

  it("says what is on your own, what is fading, what fades next, where the goal stands and what is left", () => {
    const lines = progressLines({
      summary: SUMMARY,
      decay: DECAY,
      goal: goal(),
      atRisk: [row("Eigenvectors", "known_gap"), row("Diagonalising", "unexamined"), row("Trace", "unexamined"), row("Trace", "unexamined")],
      now: NOW
    });
    expect(lines.map((line) => line.text)).toEqual([
      "On your own this week: Symmetric matrices, Eigenvalues, Change of basis and 1 more.",
      "Fading: Dot product. It is now below what LearnLoop aims for you to recall.",
      "Next to fade: Projections, in about 4 days.",
      "Linear algebra midterm · due in 22 days: getting there. About 8 more answers on your own would get you there: at your recent pace on this goal of 2 a day, that's about 4 days, and 22 days are left before the due date. On pace.",
      "A recent answer showed a gap in: Eigenvectors.",
      "Not tried yet for this goal: Diagonalising and Trace."
    ]);
    for (const line of lines) expect(findJargon(line.text)).toEqual([]);
  });

  it("never names a topic by its id", () => {
    const text = progressLines({ summary: SUMMARY, decay: null, goal: null, atRisk: null, now: NOW }).map((line) => line.text).join(" ");
    expect(text).not.toContain("facet_raw_id");
  });

  it("with no answers yet, says it is too early rather than showing empty sections", () => {
    const lines = progressLines({
      summary: readProgressSummary({ days: 7, movedToDemonstrated: [], allMovedCount: 0 }),
      decay: { hasHistory: false, facets: [], heldFlatCount: 4 },
      goal: null,
      atRisk: null,
      now: NOW
    });
    expect(lines).toEqual([
      { key: "too_early", text: "Not enough answers yet to say what is solid or fading. Answer a few questions on your own and this fills in." }
    ]);
  });

  it("a goal nothing has checked yet says so, and gives no verdict or list", () => {
    const empty = goal({
      report: { ...goal().report!, certifiedCount: 0, examinedCount: 0, attainmentFraction: 0, attemptsRemaining: 0, pace: { ...goal().report!.pace!, attemptsLogged: 0 } }
    });
    const lines = progressLines({ summary: null, decay: DECAY, goal: empty, atRisk: [row("Trace", "unexamined")], now: NOW });
    const goalLine = lines.find((line) => line.key === "goal")!;
    expect(goalLine.text).toBe(
      "Linear algebra midterm: not started. Nothing has been checked for this goal yet. Answer its questions on your own and this report will start to fill in. It is due in 22 days."
    );
    expect(lines.some((line) => line.key === "not_tried")).toBe(false);
  });

  it("the goal it speaks for is the one Today leads with: the active goal due soonest", () => {
    const later = goal({ id: "later", dueAt: "2027-01-01T00:00:00Z" });
    const sooner = goal({ id: "sooner", dueAt: "2026-11-30T00:00:00Z" });
    const paused = goal({ id: "paused", status: "paused", dueAt: "2026-11-20T00:00:00Z" });
    expect(primaryGoalOf([later, paused, sooner])?.id).toBe("sooner");
  });
});
