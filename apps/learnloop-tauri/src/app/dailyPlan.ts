// Daily-loop DL1: the finite daily plan on the desktop (spec_daily_loop_v1.md §6.5-§6.7, §6.10).
//
// The plan DTO is the only source of every number shown (gate G3): these
// helpers format and route what the sidecar returns and compute nothing new.
// While the plan is off (`enabled: false`), Start, Today and feedback's Next
// behave exactly as DL0 (gate G1).

import { useCallback, useMemo } from "react";
import { api } from "../api/client";
import type { DailyPlanDto, PlanItemStepDto, PlanReadingDto, PlanStepDto, SourceLibraryCard } from "../api/dto";
import { getOrFetch, hashKey, invalidate, isStale, peek, type QueryKey } from "../api/queryCache";
import { TAG } from "../api/queryTags";
import { useCachedQuery } from "../api/useCachedQuery";
import { algoConfig } from "./algoConfig";

/** "about 8 min": estimates are always labelled as estimates (L1). */
export function aboutMinutes(minutes: number | null | undefined): string {
  const value = Math.max(1, Math.round(minutes ?? 0));
  return `about ${value} min`;
}

/**
 * Minutes a day as computed, rounded honestly (L1): whole minutes from 1 up,
 * one decimal below ("0.3"), never rounded up to 1.
 */
export function minutesPerDay(minutes: number | null | undefined): string {
  const value = Math.max(0, minutes ?? 0);
  if (value >= 1) return String(Math.round(value));
  if (value > 0 && value < 0.05) return "less than 0.1";
  return String(Math.round(value * 10) / 10);
}

/** Whole minutes for actual time ("26 min"), never below zero. */
export function wholeMinutes(minutes: number | null | undefined): number {
  return Math.max(0, Math.round(minutes ?? 0));
}

export function dailyPlanKey(sessionId: string | null | undefined): QueryKey {
  return ["get_daily_plan", sessionId ?? null];
}

/** Today's plan, cached with the queue (attempts and plan writes invalidate it). */
export function useDailyPlan(sessionId: string | null | undefined, enabled = true) {
  const id = sessionId ?? null;
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const key = useMemo(() => dailyPlanKey(id), [id]);
  // A client without the RPC (an older sidecar) reads as "plan off", never a crash.
  return useCachedQuery<DailyPlanDto>(enabled ? key : null, () => Promise.resolve().then(() => api.getDailyPlan(id)), {
    tags: [TAG.queue]
  });
}

export type PlanStepAction =
  | { type: "practice"; practiceItemId: string; schedulerCandidateId: string | null; planPresentationId: string | null }
  | { type: "reader"; reading: PlanReadingDto }
  | { type: "plan" };

/**
 * Where a plan step takes the learner. An item inside the current block opens
 * directly (auto-advance, §6.5); the first item of a new block goes through the
 * plan view's block line ("Block 2 of about 3 · …", continue on Enter); a
 * reading step opens the reader at its section; "done" shows the done screen.
 */
export function planStepAction(step: PlanStepDto | null | undefined, { viaBlockLine = true } = {}): PlanStepAction {
  if (!step) return { type: "plan" };
  if (step.kind === "item") {
    if (step.boundary && viaBlockLine) return { type: "plan" };
    return {
      type: "practice",
      practiceItemId: step.practiceItemId,
      schedulerCandidateId: step.schedulerCandidateId ?? null,
      planPresentationId: step.presentationId ?? null
    };
  }
  if (step.kind === "reading") {
    if (step.boundary && viaBlockLine) return { type: "plan" };
    return { type: "reader", reading: step.reading };
  }
  return { type: "plan" };
}

/** The library card and span a reading step opens the reader at. */
export function readerTargetForReading(
  reading: PlanReadingDto,
  library: SourceLibraryCard[] | null | undefined
): { card: SourceLibraryCard; spanId: string | null; reading?: string | null } | null {
  const card = (library ?? []).find((entry) => entry.sourceId === reading.sourceId);
  // The passage travels with the reading it was named on: the desks translate it onto the book's current reading.
  return card ? { card, spanId: reading.startSpanId ?? null, reading: reading.extractionId ?? null } : null;
}

/**
 * What an explicit step does with what a read named. Inside the block the read's item is served now, with the offer that
 * ranked it: an item opened unserved binds its attempt to no presentation and skips the serve's eligibility decision. A
 * boundary held for an open problem (IH6) decides, since the learner asked to go on, and that decision's step opens: it
 * is served already, so the block line would leave its presentation running with nothing on screen. Anything else is
 * already the step.
 */
export async function servedForExplicitStep(sessionId: string, next: PlanStepDto | null): Promise<PlanStepDto | null> {
  if (next && next.kind === "question_in_progress") {
    const served = (await api.nextPlanItem({ sessionId, serve: true })).step ?? null;
    return served && (served.kind === "item" || served.kind === "reading") ? { ...served, boundary: false } : served;
  }
  if (next && next.kind === "item" && !next.boundary) {
    const served = await api.nextPlanItem({ sessionId, serve: true });
    return served.step ?? null;
  }
  return next;
}

export interface NextPlanStep {
  /** The prefetched next step (read while feedback shows), when current. */
  readonly step: PlanStepDto | null;
  /** Serve the next step when it continues the current block; otherwise name it. */
  readonly resolve: () => Promise<PlanStepDto | null>;
}

const MAX_STEP_READS = 4;

/**
 * Feedback's Next under the plan (§6.5): the next step is computed while
 * feedback shows (the boundary decision itself happens then, §6.8 rule 5),
 * and Next serves it. Mirrors `useNextQueueItem`: a step read before the latest
 * invalidation (an answer, a regrade, a forced follow-up) names nothing.
 */
export function useNextPlanStep(sessionId: string | null, prefetch: boolean): NextPlanStep {
  const hash = sessionId ? hashKey(["next_plan_item", sessionId]) : null;
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const key = useMemo<QueryKey | null>(() => (sessionId ? ["next_plan_item", sessionId] : null), [hash]);
  const query = useCachedQuery<DailyPlanDto>(
    prefetch ? key : null,
    () => api.nextPlanItem({ sessionId, serve: false }),
    { tags: [TAG.queue] }
  );
  const current = query.data !== undefined && !query.refreshing;
  const step = current ? query.data?.step ?? null : null;

  const resolve = useCallback(async (): Promise<PlanStepDto | null> => {
    if (!key || !sessionId) return null;
    for (let read = 0; read < MAX_STEP_READS; read += 1) {
      const snapshot = await getOrFetch<DailyPlanDto>(key, () => api.nextPlanItem({ sessionId, serve: false }), {
        tags: [TAG.queue],
        staleAfterMs: Infinity
      });
      const state = peek<DailyPlanDto>(key);
      if (isStale(state, Infinity)) continue;
      return servedForExplicitStep(sessionId, (state.data ?? snapshot)?.step ?? null);
    }
    return null;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  return { step, resolve };
}

/** Whole minutes until a waiting plan's hold lifts (at least 1), read from
 *  its time when it parses, else the server's count. */
export function waitingMinutes(until: string, fallback: number, now: number = Date.now()): number {
  const at = Date.parse(until);
  if (!Number.isFinite(at)) return Math.max(1, fallback);
  return Math.max(1, Math.ceil((at - now) / 60000));
}

/** The plain line for a waiting plan: when it resumes, and on what. */
export function waitingLine(waiting: { until: string; minutes: number; learningObjectTitle: string | null }, now: number = Date.now()): string {
  const minutes = waitingMinutes(waiting.until, waiting.minutes, now);
  const what = waiting.learningObjectTitle ? `a question on ${waiting.learningObjectTitle}` : "one more question";
  return `Nothing to do right now. Back in ${minutes} min: ${what}.`;
}

/** IH6: the plan view's line while a read holds its boundary for an open workbench. */
export function questionInProgressLine(question: { learningObjectTitle: string | null }): string {
  const what = question.learningObjectTitle ? ` on ${question.learningObjectTitle}` : "";
  return `A question is in progress${what}. What comes next is chosen when you finish it or go on.`;
}

/**
 * IH6: a problem closed without an answer ("Set aside"). The plan may have been holding its boundary for it, and nothing
 * else re-reads the plan (a submit invalidates the queue itself). The App's plan read is the read that lets the job start.
 * Off (or below the tag) this refetches nothing, as before.
 */
export function rereadPlanAfterWorkbenchClosed(): void {
  if (algoConfig().workbenchOpenItem) invalidate({ tags: [TAG.queue] });
}

/** The key bar's promise for Next under the plan. With the plan done, Next goes on to the question Today offers with
 *  Begin (`reading`: its title; null: none; "unknown": not read yet), so "today's plan is done" is said only when Today
 *  offers no question either. */
export function nextPlanKeyLabel(
  advancing: boolean,
  step: PlanStepDto | null,
  reading: { learningObjectTitle: string } | null | "unknown" = null
): string {
  if (advancing) return "opening next…";
  if (!step) return "next";
  if (step.kind === "done") {
    if (reading === "unknown") return "next";
    return reading ? `next: ${reading.learningObjectTitle}` : "today's plan is done";
  }
  if (step.kind === "waiting") return `back in ${waitingMinutes(step.until, step.minutes)} min`;
  if (step.kind === "reading") return `next: continue reading ${step.reading.sectionTitle ?? ""}`.trim();
  // Teacher TE3b: a lesson offer's block (its card is on Today).
  if (step.kind === "lesson_offer") return `next: a lesson you could take on ${step.offer.suggestion.title}`;
  if (step.kind === "question_in_progress") return "next";
  if (step.boundary) return "next in today's plan";
  return `next: ${(step as PlanItemStepDto).learningObjectTitle ?? "next item"}`;
}
