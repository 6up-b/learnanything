// Progress in words (P10; docs/specs/ux_learnloop_v1.md §7.6, "what can I do on my own now? what's fading? what's
// next?"): the lines Progress shows above its map, from reads the sidecar already makes, each kept to that read's
// own classification so no number here decides what counts as solid or shaky:
//
//  - on your own lately: `knowledge_map.progress_summary`'s topics answered on your own (unaided, unprimed, at its
//    own pass mark) or shown on your own in the last week;
//  - fading: `get_decay_pressure`'s skills already below the recall it aims for (`crossesInDays` 0), and the next one
//    to cross, with its own day count;
//  - a gap found, not tried yet: the primary goal's report rows by their own labels (`known_gap`, `unexamined`);
//  - how far the goal is: the goal report's standing and pace (app/goalWords.ts).
//
// A topic is named by its title; a row whose title is only its id is left out rather than shown as an id.

import type { DecayPressureDto, GoalAtRiskFacetDto, GoalDto } from "../api/dto";
import { emptyGoalSentence } from "../components/GoalBanner";
import { dueWords, goalPaceSentence, standingOf } from "./goalWords";

/** One topic `knowledge_map.progress_summary` lists as newly on your own. */
export interface MovedOnYourOwn {
  id: string;
  kind: "lo" | "facet";
  title: string;
}

export interface ProgressSummaryRead {
  days: number;
  movedToDemonstrated: MovedOnYourOwn[];
  allMovedCount?: number;
}

export interface ProgressWordsInput {
  summary: ProgressSummaryRead | null;
  decay: DecayPressureDto | null;
  goal: GoalDto | null;
  atRisk: GoalAtRiskFacetDto[] | null;
  now?: number;
}

export interface ProgressLine {
  key: "own" | "fading" | "next_to_fade" | "gap" | "not_tried" | "goal" | "too_early";
  text: string;
}

/** Names shown in one line before "and N more". */
const SHOWN = 3;

function listWords(names: string[], total: number = names.length): string {
  const shown = names.slice(0, SHOWN);
  const more = total - shown.length;
  const head = shown.length <= 1 ? shown.join("") : `${shown.slice(0, -1).join(", ")}${more > 0 ? ", " : " and "}${shown[shown.length - 1]}`;
  return more > 0 ? `${head} and ${more} more` : head;
}

function unique(names: string[]): string[] {
  return [...new Set(names.filter((name) => name.trim().length > 0))];
}

/** The goal Today leads with: the active goal due soonest, then the higher priority. */
export function primaryGoalOf(goals: GoalDto[]): GoalDto | null {
  const active = goals.filter((goal) => goal.status === "active");
  active.sort((a, b) => {
    const da = a.dueAt ? Date.parse(a.dueAt) : Infinity;
    const db = b.dueAt ? Date.parse(b.dueAt) : Infinity;
    return da !== db ? da - db : b.priority - a.priority;
  });
  return active[0] ?? null;
}

function ownLine(summary: ProgressSummaryRead | null): ProgressLine | null {
  if (!summary) return null;
  // A row titled by its own id has no title to show: it is counted, never named.
  const named = summary.movedToDemonstrated.filter((item) => item.title && item.title !== item.id).map((item) => item.title);
  const names = unique(named);
  if (names.length === 0) return null;
  const total = Math.max(names.length, (summary.allMovedCount ?? 0) - (summary.movedToDemonstrated.length - names.length));
  const when = summary.days === 7 ? "this week" : `in the last ${summary.days} days`;
  return { key: "own", text: `On your own ${when}: ${listWords(names, total)}.` };
}

function fadingLines(decay: DecayPressureDto | null): ProgressLine[] {
  if (!decay || !decay.hasHistory) return [];
  const below = unique(decay.facets.filter((facet) => facet.crossesInDays === 0).map((facet) => facet.learningObjectTitle));
  const lines: ProgressLine[] = [];
  if (below.length > 0) {
    lines.push({
      key: "fading",
      text: `Fading: ${listWords(below)}. ${below.length === 1 ? "It is" : "They are"} now below what LearnLoop aims for you to recall.`
    });
  }
  const next = decay.facets.find((facet) => facet.crossesInDays != null && facet.crossesInDays > 0 && !below.includes(facet.learningObjectTitle));
  if (next && next.crossesInDays != null) {
    const days = next.crossesInDays;
    lines.push({ key: "next_to_fade", text: `Next to fade: ${next.learningObjectTitle}, in about ${days} ${days === 1 ? "day" : "days"}.` });
  }
  return lines;
}

function goalLines(goal: GoalDto | null, atRisk: GoalAtRiskFacetDto[] | null, now: number): ProgressLine[] {
  if (!goal) return [];
  const lines: ProgressLine[] = [];
  const empty = emptyGoalSentence(goal);
  const report = goal.report;
  const attainment = report?.attainmentFraction ?? report?.onTrackFraction ?? null;
  const head = `${goal.title} · ${dueWords(goal.dueAt, now)}`;
  if (empty) {
    // The empty goal's own sentence already says how long is left.
    lines.push({ key: "goal", text: `${goal.title}: not started. ${empty}` });
  } else if (report && report.total > 0) {
    const pace = report.pace ? ` ${goalPaceSentence(report, report.pace, goal.dueAt, now)}` : "";
    lines.push({ key: "goal", text: `${head}: ${standingOf(attainment)}.${pace}` });
  }
  if (atRisk && !empty) {
    const gaps = unique(atRisk.filter((row) => row.label === "known_gap").map((row) => row.learningObjectTitle));
    if (gaps.length > 0) lines.push({ key: "gap", text: `A recent answer showed a gap in: ${listWords(gaps)}.` });
    const untried = unique(atRisk.filter((row) => row.label === "unexamined").map((row) => row.learningObjectTitle));
    if (untried.length > 0) lines.push({ key: "not_tried", text: `Not tried yet for this goal: ${listWords(untried)}.` });
  }
  return lines;
}

/** The lines Progress shows, in the order of the well's three questions; one honest line when there is nothing yet. */
export function progressLines(input: ProgressWordsInput): ProgressLine[] {
  const now = input.now ?? Date.now();
  const own = ownLine(input.summary);
  const fading = fadingLines(input.decay);
  const goal = goalLines(input.goal, input.atRisk, now);
  const lines = [...(own ? [own] : []), ...fading, ...goal];
  if (!own && fading.length === 0) {
    lines.push({
      key: "too_early",
      text: input.decay?.hasHistory
        ? "Nothing new on your own this week, and nothing is fading."
        : "Not enough answers yet to say what is solid or fading. Answer a few questions on your own and this fills in."
    });
  }
  return lines;
}

/** `knowledge_map.progress_summary`'s reply, read defensively (it is typed loosely in the client). */
export function readProgressSummary(raw: Record<string, unknown> | null | undefined): ProgressSummaryRead | null {
  if (!raw || !Array.isArray(raw.movedToDemonstrated)) return null;
  const moved = (raw.movedToDemonstrated as Array<Record<string, unknown>>)
    .filter((item) => typeof item?.id === "string")
    .map((item) => ({
      id: String(item.id),
      kind: item.kind === "facet" ? ("facet" as const) : ("lo" as const),
      title: typeof item.title === "string" ? item.title : String(item.id)
    }));
  return {
    days: typeof raw.days === "number" ? raw.days : 7,
    movedToDemonstrated: moved,
    allMovedCount: typeof raw.allMovedCount === "number" ? raw.allMovedCount : undefined
  };
}
