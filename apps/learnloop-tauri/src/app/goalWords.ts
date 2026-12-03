// A goal's report in plain words, shared by the goal report (GoalBanner, behind the goal card's details), the goal
// card and Progress. Words only: every number here is one the sidecar's goal report computed (`GoalReportSummaryDto`,
// `GoalPaceDto`, `GoalAtRiskFacetDto`), read and never changed, and the standing keeps the banner's one rule so the
// card, the report and Progress can never disagree. The glossary is docs/specs/ux_learnloop_v1.md §9: a facet is a
// skill, certified is "on your own", a probe is a quick question.

import type { GoalAtRiskFacetDto, GoalPaceDto, GoalReportSummaryDto } from "../api/dto";

export type GoalStanding = "on track" | "getting there" | "needs more practice";

/** The goal's standing from the report's attainment, by the banner's one rule (unchanged cut-offs). */
export function standingOf(attainment: number | null): GoalStanding {
  const f = attainment ?? 0;
  if (f >= 0.97) return "on track";
  if (f >= 0.8) return "getting there";
  return "needs more practice";
}

function plural(n: number, one: string, many: string): string {
  return `${n} ${n === 1 ? one : many}`;
}

/** Whole days for the words: the report keeps two decimals ("20.42 days", F6), a sentence says "20 days". */
export function wholeDays(days: number): number {
  return Math.round(days);
}

/** A rate a day for the words: one decimal at most ("1.4 a day"), whole from ten up. */
export function perDay(rate: number): string {
  return rate >= 10 ? String(Math.round(rate)) : String(Math.round(rate * 10) / 10);
}

function daysUntil(dueAt: string | null, now: number): number | null {
  if (!dueAt) return null;
  const due = Date.parse(dueAt);
  if (Number.isNaN(due)) return null;
  return Math.ceil((due - now) / 86_400_000);
}

/** The due chip: "due in 5 days", "due today", "3 days past due", "no due date". */
export function dueWords(dueAt: string | null, now: number = Date.now()): string {
  const d = daysUntil(dueAt, now);
  if (d == null) return "no due date";
  if (d < 0) return `${plural(-d, "day", "days")} past due`;
  if (d === 0) return "due today";
  if (d === 1) return "due tomorrow";
  return `due in ${d} days`;
}

/**
 * How far the goal is, from the report's own count of answers still needed and the learner's recent pace (spec
 * §4.2's honest pace sentence, in the glossary's words): every edge state (no pace, a passed due date, work that
 * cannot be counted) said out loud, days not minutes, "about" and never a date.
 */
export function goalPaceSentence(report: GoalReportSummaryDto, pace: GoalPaceDto, dueAt: string | null, now: number = Date.now()): string {
  const remaining = report.attemptsRemaining ?? pace.attemptsRemaining;
  const partial = report.attemptsRemainingIsPartial === true;
  const dLeft = pace.daysLeft == null ? null : wholeDays(pace.daysLeft);
  const overdue = (daysUntil(dueAt, now) ?? 0) < 0;

  if (remaining == null) {
    return "How much is left can't be counted yet: some of this goal's skills have no questions, so there is nothing to count them by.";
  }
  if (remaining === 0) {
    return "Every skill in this goal is shown on your own: keep it fresh until the due date.";
  }

  const head = `${partial ? "At least" : "About"} ${plural(remaining, "more answer", "more answers")} on your own would get you there`;
  // The pace counts every answer until it can count only this goal's (paceKind), so the words say which.
  const paceNoun = pace.paceKind === "qualifying" ? "your recent pace on this goal" : "your recent pace";
  const allow =
    dLeft == null
      ? "there is no due date"
      : overdue
        ? `the due date passed ${plural(Math.abs(dLeft), "day", "days")} ago`
        : `${plural(dLeft, "day is", "days are")} left before the due date`;

  // No recent pace: nothing to project from, so no finishing time is made up.
  if (pace.attemptsLast14d <= 0 || pace.attemptsPerDay <= 0) {
    return `${head}. No practice on it in the last 14 days, so there's no pace to go by; ${allow}.`;
  }
  const days = Math.max(1, Math.ceil(remaining / pace.attemptsPerDay));
  const verdict = overdue
    ? "Behind: the due date has passed."
    : pace.onPace
      ? "On pace."
      : `Behind pace: about ${pace.neededPerDay == null ? "?" : perDay(pace.neededPerDay)} a day would be needed.`;
  return `${head}: at ${paceNoun} of ${perDay(pace.attemptsPerDay)} a day, that's about ${plural(days, "day", "days")}, and ${allow}. ${verdict}`;
}

/** Why the count of answers still needed is only "at least": each of the report's three causes, in words. */
export function partialCauseSentence(detail: { unreachable: number | null; noSupply: number | null; lowerBound: number | null }): string {
  const causes: string[] = [];
  if (detail.unreachable != null && detail.unreachable > 0) {
    causes.push(`${plural(detail.unreachable, "skill", "skills")} can't be shown on your own yet with the kind of question this goal needs`);
  }
  if (detail.noSupply != null && detail.noSupply > 0) {
    causes.push(`${plural(detail.noSupply, "skill has", "skills have")} no questions yet, so they can't count until some are written`);
  }
  if (detail.lowerBound != null && detail.lowerBound > 0) {
    causes.push(`${plural(detail.lowerBound, "skill has", "skills have")} been answered enough but ${detail.lowerBound === 1 ? "is" : "are"} still below the aim`);
  }
  return causes.length > 0 ? `${causes.join("; ")}.` : "What's left is at least this much; the list below says more.";
}

/** One skill's state in the report's list, for a row with no number to show (the report's own label). */
export const SKILL_STATE_WORDS: Record<GoalAtRiskFacetDto["label"], string> = {
  unexamined: "not tried yet",
  uncertain: "not sure yet",
  known_gap: "a gap was found",
  solid: "solid"
};

/** What a row in the report's list suggests, by its label. */
export function skillActionWords(label: GoalAtRiskFacetDto["label"]): string {
  if (label === "known_gap") return "fix it";
  if (label === "solid") return "review";
  return "a quick question";
}
