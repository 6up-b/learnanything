// WB3 DA1 / DA4 / DA5 / DA7 / DA8: Typed normalization and React hook for the
// Daily Adherence & Practice Craft RPCs. All RPC calls are feature-guarded so
// unit-test mocks without WB3 stubs degrade quietly without firing onError.
import { useCallback, useEffect, useState } from "react";
import { api } from "../../api/client";
import {
  SYNTHESIS_SOURCES,
  type DailyRingsData,
  type HumaneStreakData,
  type PauseReason,
  type RhythmDot,
  type RingMetric,
  type SynthesisSource,
  type Trends28dData
} from "./CalmDailyRings";
import type { FreshStartData, IgnitionStepData } from "./IgnitionLaunchCard";
import type { EvergreenRevisitData, PeakReceipt, WrapUpSummaryData } from "./ZeroSighWrapUp";
import type { ReturnBridgeInfo } from "../practice/FrictionReactionChips";
import type { MotivationAnchorData } from "../practice/MotivationAnchorToggle";

export interface AdherenceLaunchSurface {
  enabled: boolean;
  today: string;
  headline: string;
  headlineSource: "cliffhanger" | "active_desk" | "default";
  eventAnchor: string | null;
  ignitionStep: IgnitionStepData;
  rings: DailyRingsData;
  streak: HumaneStreakData;
  trends28d: Trends28dData | null;
  freshStart: FreshStartData | null;
  evergreenRevisit: EvergreenRevisitData | null;
}

export interface PracticeDeferralResult {
  deferCountInRun: number;
  backoffDays: number;
  backoffUntil: string | null;
  needsTriage: boolean;
  triagePrompt: string | null;
}

type AnyRecord = Record<string, unknown>;

function asRecord(value: unknown): AnyRecord | null {
  return value && typeof value === "object" && !Array.isArray(value) ? (value as AnyRecord) : null;
}

function pick<T = unknown>(obj: AnyRecord, camel: string, snake?: string): T | undefined {
  if (camel in obj && obj[camel] !== undefined) return obj[camel] as T;
  if (snake && snake in obj && obj[snake] !== undefined) return obj[snake] as T;
  return undefined;
}

function asString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function asNumber(value: unknown, fallback = 0): number {
  return typeof value === "number" && Number.isFinite(value) ? value : fallback;
}

function asNullableNumber(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function asBool(value: unknown, fallback = false): boolean {
  return typeof value === "boolean" ? value : fallback;
}

function parseSynthesisSources(raw: unknown): SynthesisSource[] {
  if (!Array.isArray(raw)) return [];
  return SYNTHESIS_SOURCES.filter((source) => raw.includes(source));
}

function parseRingMetric(raw: unknown, fallbackLabel: string): RingMetric | null {
  const obj = asRecord(raw);
  if (!obj) return null;
  const metric: RingMetric = {
    label: asString(obj.label) ?? fallbackLabel,
    current: asNumber(obj.current, 0),
    target: asNumber(obj.target, 1),
    progress: asNumber(obj.progress, 0),
    closed: asBool(obj.closed, false)
  };
  // Reading & Synthesis (owner, 2026-12-07): what closed it, and the reading minutes so far and to close.
  if ("sources" in obj) metric.sources = parseSynthesisSources(obj.sources);
  const readingMinutes = asNullableNumber(pick(obj, "readingMinutes", "reading_minutes"));
  if (readingMinutes !== null) metric.readingMinutes = readingMinutes;
  const toClose = asNullableNumber(pick(obj, "readingMinutesToClose", "reading_minutes_to_close"));
  if (toClose !== null) metric.readingMinutesToClose = toClose;
  return metric;
}

function parseRings(raw: unknown): DailyRingsData | null {
  const obj = asRecord(raw);
  if (!obj) return null;
  const nested = asRecord(obj.rings);
  if (!nested) return null;
  const showUp = parseRingMetric(pick(nested, "showUp", "show_up"), "Show Up");
  const activeRecall = parseRingMetric(pick(nested, "activeRecall", "active_recall"), "Active Recall");
  const readingSynthesis = parseRingMetric(
    pick(nested, "readingSynthesis", "reading_synthesis"),
    "Reading & Synthesis"
  );
  if (!showUp || !activeRecall || !readingSynthesis) return null;
  return {
    day: asString(obj.day) ?? "",
    rings: { showUp, activeRecall, readingSynthesis },
    allClosed: asBool(pick(obj, "allClosed", "all_closed"), false)
  };
}

function parseRhythmDots(raw: unknown): RhythmDot[] {
  if (!Array.isArray(raw)) return [];
  const dots: RhythmDot[] = [];
  for (const entry of raw) {
    const obj = asRecord(entry);
    if (!obj) continue;
    const day = asString(obj.day);
    const status = asString(obj.status);
    if (!day) continue;
    const normalizedStatus: RhythmDot["status"] =
      status === "active" || status === "paused" || status === "missed" || status === "today_open"
        ? status
        : "missed";
    dots.push({
      day,
      status: normalizedStatus,
      reason: asString(obj.reason)
    });
  }
  return dots;
}

export function parseHumaneStreak(raw: unknown): HumaneStreakData | null {
  const obj = asRecord(raw);
  if (!obj) return null;
  const today = asString(obj.today);
  if (!today) return null;
  return {
    today,
    streakDays: asNumber(pick(obj, "streakDays", "streak_days"), 0),
    pausedDaysInStreak: asNumber(pick(obj, "pausedDaysInStreak", "paused_days_in_streak"), 0),
    todayActive: asBool(pick(obj, "todayActive", "today_active"), false),
    todayPaused: asBool(pick(obj, "todayPaused", "today_paused"), false),
    unpausedGapDays: asNumber(pick(obj, "unpausedGapDays", "unpaused_gap_days"), 0),
    freshStartNeeded: asBool(pick(obj, "freshStartNeeded", "fresh_start_needed"), false),
    label: asString(obj.label) ?? "Ready for today",
    rhythm14d: parseRhythmDots(pick(obj, "rhythm14d", "rhythm_14d"))
  };
}

function parseDirection(raw: unknown): "up" | "down" | "steady" | "insufficient_data" {
  return raw === "up" || raw === "down" || raw === "steady" || raw === "insufficient_data"
    ? raw
    : "insufficient_data";
}

function parseTrends28d(raw: unknown): Trends28dData | null {
  const obj = asRecord(raw);
  if (!obj) return null;
  const fluency = asRecord(pick(obj, "coldCheckFluency", "cold_check_fluency"));
  const rhythm = asRecord(pick(obj, "practiceRhythm", "practice_rhythm"));
  if (!fluency || !rhythm) return null;
  return {
    windowDays: asNumber(pick(obj, "windowDays", "window_days"), 28),
    coldCheckFluency: {
      direction: parseDirection(fluency.direction),
      arrow: asString(fluency.arrow) ?? "·",
      recentMean: asNullableNumber(pick(fluency, "recentMean", "recent_mean")),
      priorMean: asNullableNumber(pick(fluency, "priorMean", "prior_mean"))
    },
    practiceRhythm: {
      direction: parseDirection(rhythm.direction),
      arrow: asString(rhythm.arrow) ?? "·",
      recentActiveDays: asNumber(pick(rhythm, "recentActiveDays", "recent_active_days"), 0),
      priorActiveDays: asNumber(pick(rhythm, "priorActiveDays", "prior_active_days"), 0)
    },
    summaryLine: asString(pick(obj, "summaryLine", "summary_line")) ?? ""
  };
}

function parseIgnitionStep(raw: unknown): IgnitionStepData | null {
  const obj = asRecord(raw);
  if (!obj) return null;
  const rawKind = asString(obj.kind);
  const kind: IgnitionStepData["kind"] =
    rawKind === "plan_next" || rawKind === "desk_resume" || rawKind === "quick_reflection"
      ? rawKind
      : "quick_reflection";
  return {
    kind,
    title: asString(obj.title) ?? "60s Quick Start",
    ctaLabel: asString(pick(obj, "ctaLabel", "cta_label")) ?? "Start 60s Ignition",
    estimatedSeconds: asNumber(pick(obj, "estimatedSeconds", "estimated_seconds"), 60),
    penFree: asBool(pick(obj, "penFree", "pen_free"), true),
    prompt: asString(obj.prompt),
    deskId: asString(pick(obj, "deskId", "desk_id"))
  };
}

function parseFreshStart(raw: unknown): FreshStartData | null {
  const obj = asRecord(raw);
  if (!obj) return null;
  return {
    needed: asBool(obj.needed, false),
    unpausedGapDays: asNumber(pick(obj, "unpausedGapDays", "unpaused_gap_days"), 0),
    message: asString(obj.message)
  };
}

function parseEvergreenRevisit(raw: unknown): EvergreenRevisitData | null {
  const obj = asRecord(raw);
  if (!obj) return null;
  const excerpt = asString(obj.excerpt);
  if (!excerpt) return null;
  const rawKind = asString(obj.kind);
  return {
    kind: rawKind === "carried_question" ? "carried_question" : "pad_block",
    blockId: asString(pick(obj, "blockId", "block_id")),
    padId: asString(pick(obj, "padId", "pad_id")),
    carriedId: asString(pick(obj, "carriedId", "carried_id")),
    excerpt,
    ageDays: asNumber(pick(obj, "ageDays", "age_days"), 14),
    prompt: asString(obj.prompt) ?? "Still believe this? Edit or keep",
    estimatedSeconds: asNumber(pick(obj, "estimatedSeconds", "estimated_seconds"), 90)
  };
}

export function parseLaunchSurface(raw: unknown): AdherenceLaunchSurface | null {
  const obj = asRecord(raw);
  if (!obj) return null;
  if (obj.enabled === false) return null;
  const rings = parseRings(obj.rings);
  const streak = parseHumaneStreak(obj.streak);
  const ignitionStep = parseIgnitionStep(pick(obj, "ignitionStep", "ignition_step"));
  if (!rings || !streak || !ignitionStep) return null;
  const rawSource = asString(pick(obj, "headlineSource", "headline_source"));
  const headlineSource: AdherenceLaunchSurface["headlineSource"] =
    rawSource === "cliffhanger" || rawSource === "active_desk" ? rawSource : "default";
  return {
    enabled: true,
    today: asString(obj.today) ?? streak.today,
    headline: asString(obj.headline) ?? "Start with one 60-second step",
    headlineSource,
    eventAnchor: asString(pick(obj, "eventAnchor", "event_anchor")),
    ignitionStep,
    rings,
    streak,
    trends28d: parseTrends28d(pick(obj, "trends28d", "trends_28d")),
    freshStart: parseFreshStart(pick(obj, "freshStart", "fresh_start")),
    evergreenRevisit: parseEvergreenRevisit(pick(obj, "evergreenRevisit", "evergreen_revisit"))
  };
}

export function parseWrapUpSummary(raw: unknown): WrapUpSummaryData | null {
  const obj = asRecord(raw);
  if (!obj) return null;
  const contextLine = asString(pick(obj, "contextLine", "context_line"));
  if (!contextLine) return null;
  const rawReceipts = pick<unknown[]>(obj, "peakReceipts", "peak_receipts");
  const peakReceipts: PeakReceipt[] = [];
  if (Array.isArray(rawReceipts)) {
    for (const item of rawReceipts) {
      const rec = asRecord(item);
      if (!rec) continue;
      const attemptId = asString(pick(rec, "attemptId", "attempt_id"));
      const practiceItemId = asString(pick(rec, "practiceItemId", "practice_item_id"));
      const label = asString(rec.label);
      // A certification receipt need not name an attempt: it names one only when this session's answer made it.
      const receiptId = asString(pick(rec, "receiptId", "receipt_id")) ?? attemptId;
      if (!receiptId || !label) continue;
      peakReceipts.push({
        receiptId,
        attemptId: attemptId ?? null,
        practiceItemId: practiceItemId ?? "",
        label,
        badge: asString(rec.badge) ?? "●",
        kind: asString(rec.kind) ?? "demonstrated_cold"
      });
    }
  }
  const latest = asRecord(pick(obj, "latestCliffhanger", "latest_cliffhanger"));
  const latestText = latest ? asString(latest.text) : null;
  return {
    today: asString(obj.today) ?? "",
    wholeLibrarySolidPct: asNullableNumber(pick(obj, "wholeLibrarySolidPct", "whole_library_solid_pct")),
    sessionAttempts: asNumber(pick(obj, "sessionAttempts", "session_attempts"), 0),
    hardestSharePct: asNullableNumber(pick(obj, "hardestSharePct", "hardest_share_pct")),
    contextLine,
    peakReceipts,
    cliffhangerPrompt: asString(pick(obj, "cliffhangerPrompt", "cliffhanger_prompt")) ?? "Handle for tomorrow?",
    latestCliffhanger: latestText ? { text: latestText } : null
  };
}

export function parseDeferralResult(raw: unknown): PracticeDeferralResult {
  const obj = asRecord(raw) ?? {};
  const deferCountInRun = asNumber(pick(obj, "deferCountInRun", "defer_count_in_run"), 1);
  return {
    deferCountInRun,
    backoffDays: asNumber(pick(obj, "backoffDays", "backoff_days"), 1),
    backoffUntil: asString(pick(obj, "backoffUntil", "backoff_until")),
    needsTriage: asBool(pick(obj, "needsTriage", "needs_triage"), deferCountInRun >= 3),
    triagePrompt: asString(pick(obj, "triagePrompt", "triage_prompt"))
  };
}

export function parseReturnBridge(raw: unknown): ReturnBridgeInfo | null {
  const obj = asRecord(raw);
  if (!obj) return null;
  const bridge = asRecord(pick(obj, "returnBridge", "return_bridge")) ?? (obj.available !== undefined ? obj : null);
  if (!bridge || !asBool(bridge.available, false)) return null;
  return {
    available: true,
    label: asString(bridge.label) ?? "Return to passage + c",
    extractionId: asString(pick(bridge, "extractionId", "extraction_id")),
    spanId: asString(pick(bridge, "spanId", "span_id")),
    deskId: asString(pick(bridge, "deskId", "desk_id")),
    deepLink: asString(pick(bridge, "deepLink", "deep_link"))
  };
}

export function parseMotivationAnchor(raw: unknown): MotivationAnchorData | null {
  const obj = asRecord(raw);
  if (!obj) return null;
  if (obj.visible === false) return null;
  const anchor = asRecord(obj.anchor) ?? (obj.originSummary || obj.origin_summary ? obj : null);
  if (!anchor) return null;
  const practiceItemId = asString(pick(anchor, "practiceItemId", "practice_item_id"));
  const originSummary = asString(pick(anchor, "originSummary", "origin_summary"));
  if (!practiceItemId || !originSummary) return null;
  return {
    practiceItemId,
    toggleLabel: asString(pick(anchor, "toggleLabel", "toggle_label")) ?? "why I saved this ▸",
    originSummary,
    excerpt: asString(anchor.excerpt),
    originKind: asString(pick(anchor, "originKind", "origin_kind")) ?? undefined,
    createdAt: asString(pick(anchor, "createdAt", "created_at"))
  };
}

export function useAdherenceSurface({
  enabled = true,
  refreshKey
}: {
  enabled?: boolean;
  refreshKey?: string | null;
} = {}) {
  const [surface, setSurface] = useState<AdherenceLaunchSurface | null>(null);
  const [wrapUpSummary, setWrapUpSummary] = useState<WrapUpSummaryData | null>(null);
  const [busy, setBusy] = useState(false);

  const loadSurface = useCallback(async () => {
    if (!enabled || typeof api.adherenceLaunchSurface !== "function") return null;
    try {
      const raw = await api.adherenceLaunchSurface({});
      const parsed = parseLaunchSurface(raw);
      setSurface(parsed);
      return parsed;
    } catch {
      return null;
    }
  }, [enabled]);

  useEffect(() => {
    if (!enabled || typeof api.adherenceLaunchSurface !== "function") {
      setSurface(null);
      return;
    }
    let cancelled = false;
    api
      .adherenceLaunchSurface({})
      .then((raw) => {
        if (!cancelled) setSurface(parseLaunchSurface(raw));
      })
      .catch(() => {
        if (!cancelled) setSurface(null);
      });
    return () => {
      cancelled = true;
    };
  }, [enabled, refreshKey]);

  const togglePauseDay = useCallback(
    async (day: string, action: "pause" | "cancel", reason: PauseReason) => {
      if (typeof api.adherenceSetPauseDay !== "function") return;
      setBusy(true);
      try {
        const raw = await api.adherenceSetPauseDay({ day, action, reason });
        const obj = asRecord(raw);
        const nextStreak = obj ? parseHumaneStreak(obj.streak) : null;
        if (nextStreak) {
          setSurface((prev) =>
            prev
              ? {
                  ...prev,
                  streak: nextStreak,
                  freshStart: prev.freshStart
                    ? {
                        ...prev.freshStart,
                        needed: nextStreak.freshStartNeeded,
                        unpausedGapDays: nextStreak.unpausedGapDays
                      }
                    : prev.freshStart
                }
              : prev
          );
        } else {
          await loadSurface();
        }
      } catch {
        /* keep calm surface intact on transient failure */
      } finally {
        setBusy(false);
      }
    },
    [loadSurface]
  );

  const loadWrapUp = useCallback(async (sessionId?: string | null): Promise<WrapUpSummaryData | null> => {
    if (typeof api.adherenceWrapUpSummary !== "function") return null;
    try {
      const raw = await api.adherenceWrapUpSummary({ sessionId: sessionId ?? null });
      const parsed = parseWrapUpSummary(raw);
      if (parsed) setWrapUpSummary(parsed);
      return parsed;
    } catch {
      return null;
    }
  }, []);

  const saveCliffhanger = useCallback(
    async (
      text: string,
      opts?: { sessionId?: string | null; deskId?: string | null; goalId?: string | null }
    ) => {
      if (typeof api.adherenceSetCliffhanger !== "function") return;
      try {
        await api.adherenceSetCliffhanger({
          text,
          sessionId: opts?.sessionId ?? null,
          deskId: opts?.deskId ?? null,
          goalId: opts?.goalId ?? null
        });
        setSurface((prev) =>
          prev
            ? {
                ...prev,
                headline: text,
                headlineSource: "cliffhanger"
              }
            : prev
        );
      } catch {
        /* silent fail — non-blocking handle save */
      }
    },
    []
  );

  const clearWrapUp = useCallback(() => setWrapUpSummary(null), []);

  return {
    surface,
    wrapUpSummary,
    busy,
    refreshSurface: loadSurface,
    togglePauseDay,
    loadWrapUp,
    saveCliffhanger,
    clearWrapUp
  };
}
