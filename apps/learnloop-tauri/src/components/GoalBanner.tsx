// Motivating goal banner for the top of TodayScreen, and the goal card's details. Renders immediately from the
// goalsList summary (report is embedded on GoalDto) and streams in the trajectory
// chart (get_goal_report_series) + at-risk facet checklist (get_goal_report, lazy
// on expand). Two honest progress axes: attainment (mastery-blended predicted
// recall vs target) and certification (evidence-mass coverage), plus earned work,
// attempts-remaining pace, countdown urgency, and certification milestones, all
// said in the glossary's words (app/goalWords.ts).
// Degrades quietly: series/report errors render as small dim text, and every
// dual-axis field is optional-read so a stale sidecar falls back to the legacy
// on-track rendering.

import { useEffect, useMemo, useState } from "react";
import { api } from "../api/client";
import type { ClaimCandidateDto, ExamStatusSnapshot, GoalAtRiskFacetDto, GoalDto, GoalPaceDto, GoalReportSummaryDto, GoalSeriesPointDto } from "../api/dto";
import { GoalTrajectoryChart } from "./GoalTrajectoryChart";
import { Waiting } from "./Waiting";
import { WAITING_COPY } from "../copy/waiting";
import { mintVisitId } from "./ClaimSurface";
import { TrackRecordView } from "./TrackRecordView";
import { BlockBar, COLOR, Faint, FONT_MONO, Pill } from "./term";
import { SKILL_STATE_WORDS, dueWords, goalPaceSentence, partialCauseSentence, perDay, skillActionWords, standingOf, wholeDays, type GoalStanding } from "../app/goalWords";

function daysUntil(dueAt: string | null): number | null {
  if (!dueAt) return null;
  const due = Date.parse(dueAt);
  if (Number.isNaN(due)) return null;
  return Math.ceil((due - Date.now()) / 86_400_000);
}

// Countdown urgency ramp: relaxed → amber → pink → red as the due date nears.
function dueTone(dueAt: string | null): string {
  const d = daysUntil(dueAt);
  if (d == null) return COLOR.textDim;
  if (d < 0) return COLOR.red;
  if (d < 7) return COLOR.pink;
  if (d <= 14) return COLOR.amber;
  return COLOR.textDim;
}

const STANDING_COLOR: Record<GoalStanding, string> = {
  "on track": COLOR.green,
  "getting there": COLOR.amber,
  "needs more practice": COLOR.pink
};

export function statusOf(attainment: number | null): { label: string; color: string } {
  const label = standingOf(attainment);
  return { label, color: STANDING_COLOR[label] };
}

// How the "likely to recall" number was come by (Meas §B2), said after it; a measured one needs no word.
const READY_HOW: Record<string, string> = {
  measured: "",
  inferred: " (estimated from related answers)",
  claimed: " (from what you said you know, not checked)",
  unknown: " (a guess: nothing answered yet)"
};

const pct = (value: number | null | undefined): string =>
  value == null ? "—" : `${Math.round(value * 100)}%`;

/** How long is left, as the end of a sentence; null for an open-ended goal. */
function dueSentence(dueAt: string | null): string | null {
  const d = daysUntil(dueAt);
  if (d == null) return null;
  if (d < 0) return `Its due date passed ${-d} ${d === -1 ? "day" : "days"} ago.`;
  if (d === 0) return "It is due today.";
  if (d === 1) return "It is due tomorrow.";
  return `It is due in ${d} days.`;
}

/**
 * The report of a goal nothing has checked yet, in plain words; null once anything has been checked (or for a
 * sidecar too old to say). Every count is zero there, so the pace sentence's "remaining work is zero" reads as
 * "all certified" and the standing's zero attainment as "BEHIND": both true of the numbers and false of the
 * learner, who has not started. Chooses words only: what the report computed is read, never changed.
 */
export function emptyGoalSentence(goal: GoalDto): string | null {
  const report = goal.report;
  if (!report || report.examinedCount === undefined) return null;
  if ((report.examinedCount ?? 0) > 0 || (report.certifiedCount ?? 0) > 0) return null;
  const answered = report.pace?.attemptsLogged ?? 0;
  const head =
    answered > 0
      ? `You have answered ${answered} ${answered === 1 ? "question" : "questions"}, but none has checked this goal's topics yet.`
      : "Nothing has been checked for this goal yet.";
  const named = goal.facetScope?.concepts?.length ?? 0;
  const hasTopics = named > 0 || (goal.facetScope?.facets?.length ?? 0) > 0 || report.total > 0;
  // Topics in the goal (added from the goal box, or matched in a book) with nothing to answer on them yet: the
  // report's total counts none of them, so "no topics in your books" would deny the topics the goal box just counted.
  const noQuestions = report.total <= 0 || goal.practicableItemCount === 0;
  const next = !hasTopics
    ? "None of the topics in your books is part of it so far: add or read a book that covers it, and its questions will count here."
    : noQuestions
      ? `${topicsWithoutQuestions(named)} Once there are some, the ones you answer on your own count here.`
      : answered > 0
        ? "This goal's questions, answered on your own, are what count here."
        : "Answer its questions on your own and this report will start to fill in.";
  return [head, next, dueSentence(goal.dueAt)].filter(Boolean).join(" ");
}

/** A goal's topics with no questions on them yet, counted when the goal names them. */
function topicsWithoutQuestions(named: number): string {
  if (named === 1) return "This goal has 1 topic, but no questions on it yet.";
  if (named > 1) return `This goal has ${named} topics, but no questions on them yet.`;
  return "This goal's topics have no questions yet.";
}

/** Whether an empty goal has anything to practise: topics in it, and questions unless the count is unknown. */
function emptyGoalCanPractise(goal: GoalDto): boolean {
  return (goal.report?.total ?? 0) > 0 && (goal.practicableItemCount == null || goal.practicableItemCount > 0);
}

// Tri-state monospace coverage bar: certified ▓ / examined ▒ / untouched ░.
function SegmentBar({
  certified,
  examined,
  total,
  width = 24
}: {
  certified: number;
  examined: number;
  total: number;
  width?: number;
}) {
  if (total <= 0) return null;
  const cells = Math.min(width, Math.max(total, 1));
  const certCells = Math.round((certified / total) * cells);
  const examCells = Math.max(Math.round((examined / total) * cells) - certCells, 0);
  const restCells = Math.max(cells - certCells - examCells, 0);
  return (
    <span style={{ fontFamily: FONT_MONO, fontSize: 12, letterSpacing: 1 }}>
      <span style={{ color: COLOR.green }}>{"▓".repeat(certCells)}</span>
      <span style={{ color: COLOR.amber }}>{"▒".repeat(examCells)}</span>
      <span style={{ color: COLOR.borderStrong }}>{"░".repeat(restCells)}</span>
    </span>
  );
}

export function GoalBanner({
  goals,
  onError,
  onPracticeAtRisk,
  onTakeExam,
  onNewGoal,
  onGoalChanged
}: {
  goals: GoalDto[]; // active goals, primary first
  onError: (message: string) => void;
  onPracticeAtRisk: () => void;
  onTakeExam?: (goalId: string) => void;
  onNewGoal: () => void;
  onGoalChanged: () => void;
}) {
  const [selectedId, setSelectedId] = useState<string>(goals[0]?.id ?? "");
  const goal = useMemo(() => goals.find((g) => g.id === selectedId) ?? goals[0], [goals, selectedId]);

  const [series, setSeries] = useState<GoalSeriesPointDto[] | null>(null);
  const [seriesLoading, setSeriesLoading] = useState(false);
  const [seriesError, setSeriesError] = useState<string | null>(null);

  const [expanded, setExpanded] = useState(false);
  const [atRisk, setAtRisk] = useState<GoalAtRiskFacetDto[] | null>(null);
  const [atRiskError, setAtRiskError] = useState<string | null>(null);

  const [exam, setExam] = useState<ExamStatusSnapshot | null>(null);
  // Tracked separately from `exam === null` so a failed status read is never read
  // as "the exam pool is deferred" — those are different facts about the goal.
  const [examStatusFailed, setExamStatusFailed] = useState(false);
  const [celebrateCount, setCelebrateCount] = useState<number | null>(null);
  const [editingIntent, setEditingIntent] = useState(false);
  const [intentDraft, setIntentDraft] = useState("");
  const [intentSaving, setIntentSaving] = useState(false);

  const [showTrackRecord, setShowTrackRecord] = useState(false);
  const [showPlanning, setShowPlanning] = useState(false);
  const [scenarioDays, setScenarioDays] = useState<number | null>(null); // learner's study-days/week
  const [presentationId, setPresentationId] = useState<string | null>(null);
  const [overrideSaved, setOverrideSaved] = useState(false);
  const [visitId] = useState(() => mintVisitId());

  const goalId = goal?.id;
  const report = goal?.report ?? null;

  // Keep selection valid if the active-goal set changes underneath us.
  useEffect(() => {
    if (goalId && !goals.some((g) => g.id === selectedId)) setSelectedId(goalId);
  }, [goals, goalId, selectedId]);

  // Stream in the trajectory series (may take a couple seconds).
  useEffect(() => {
    if (!goalId) return;
    let cancelled = false;
    setSeries(null);
    setSeriesError(null);
    setSeriesLoading(true);
    api
      .getGoalReportSeries(goalId)
      .then((snap) => {
        if (!cancelled) setSeries(snap.series);
      })
      .catch((e) => {
        if (!cancelled) setSeriesError((e as Error).message);
      })
      .finally(() => {
        if (!cancelled) setSeriesLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [goalId]);

  // Exam availability (only when the goal opted into a held-out exam).
  useEffect(() => {
    if (!goalId || !goal?.exam.enabled) {
      setExam(null);
      setExamStatusFailed(false);
      return;
    }
    let cancelled = false;
    api
      .getExamStatus(goalId)
      .then((snap) => {
        if (cancelled) return;
        setExam(snap);
        setExamStatusFailed(false);
      })
      .catch(() => {
        if (cancelled) return;
        setExam(null);
        setExamStatusFailed(true);
      });
    return () => {
      cancelled = true;
    };
  }, [goalId, goal?.exam.enabled]);

  // Lazily load the at-risk facet checklist when the learner expands it.
  useEffect(() => {
    if (!expanded || !goalId || atRisk != null) return;
    let cancelled = false;
    api
      .getGoalReport(goalId)
      .then((snap) => {
        if (!cancelled) setAtRisk(snap.report.atRisk);
      })
      .catch((e) => {
        if (!cancelled) setAtRiskError((e as Error).message);
      });
    return () => {
      cancelled = true;
    };
  }, [expanded, goalId, atRisk]);

  // Reset lazy/streamed state when switching goals.
  useEffect(() => {
    setExpanded(false);
    setAtRisk(null);
    setAtRiskError(null);
    setCelebrateCount(null);
    setShowTrackRecord(false);
    setShowPlanning(false);
    setScenarioDays(null);
    setPresentationId(null);
    setOverrideSaved(false);
    setEditingIntent(false);
    setIntentDraft(goal?.intentSentence ?? "");
  }, [goalId]);

  // Milestone celebration: a facet certified since this goal was last rendered.
  const certifiedCount = report?.certifiedCount;
  useEffect(() => {
    if (!goalId || certifiedCount == null) return;
    const key = `learnloop.goalCertified.${goalId}`;
    const previous = Number(window.localStorage.getItem(key) ?? "0");
    if (certifiedCount > previous && previous > 0) {
      setCelebrateCount(certifiedCount - previous);
    }
    window.localStorage.setItem(key, String(certifiedCount));
  }, [goalId, certifiedCount]);

  if (!goal) return null;

  const hasDualAxis = report?.attainmentFraction !== undefined;
  const attainment = report?.attainmentFraction ?? report?.onTrackFraction ?? null;
  // Nothing checked yet: the zero counts below are not a verdict, so the report says what is true instead.
  const emptySentence = emptyGoalSentence(goal);
  const status = emptySentence ? { label: "not started", color: COLOR.textDim } : statusOf(attainment);
  const targetPct = Math.round(goal.targetRecall * 100);
  const tone = goal.dueAt ? dueTone(goal.dueAt) : status.color;

  // Weekly delta: prefer certification milestones, fall back to attainment movement.
  const lastTwo = series && series.length >= 2 ? series.slice(-2) : null;
  const certDelta =
    lastTwo && lastTwo[0].certifiedCount != null && lastTwo[1].certifiedCount != null
      ? (lastTwo[1].certifiedCount ?? 0) - (lastTwo[0].certifiedCount ?? 0)
      : null;
  const attainDelta =
    lastTwo && lastTwo[0].attainmentFraction != null && lastTwo[1].attainmentFraction != null
      ? (lastTwo[1].attainmentFraction ?? 0) - (lastTwo[0].attainmentFraction ?? 0)
      : lastTwo
        ? (lastTwo[1].onTrackFraction ?? 0) - (lastTwo[0].onTrackFraction ?? 0)
        : null;

  const pace = report?.pace ?? null;
  const atRiskCount = report?.atRiskCount ?? 0;
  // Three distinct exam states, never collapsed: ready (button), deferred (an
  // inactive row that says *why*), and status-read-failed (silent, as before).
  const examWanted = Boolean(onTakeExam && goal.exam.enabled && exam && !examStatusFailed);
  const showExamButton = Boolean(examWanted && exam && exam.poolItemCount > 0);
  const examDeferred = Boolean(examWanted && !showExamButton && exam?.reservationDeferred);
  const examUncovered = exam?.uncoveredFacets ?? [];
  const paceOverdue = (daysUntil(goal.dueAt) ?? 0) < 0;
  const paceZero = pace != null && (pace.attemptsLast14d <= 0 || pace.attemptsPerDay <= 0);
  const paceRemaining = report?.attemptsRemaining ?? pace?.attemptsRemaining ?? null;
  const paceTone = paceOverdue
    ? COLOR.pink
    : paceZero || paceRemaining == null
      ? COLOR.textDim
      : pace?.onPace === false
        ? COLOR.amber
        : COLOR.green;

  // The forecast claim behind the pace sentence. When an open pace forecast row
  // has been issued (session start / maintenance), its id reaches the boundary on
  // report.activeForecasts.pace and the planning-override claim references it
  // directly; otherwise the ref falls back to a goal-scoped one, labeled as such.
  const paceForecast = report?.activeForecasts?.pace ?? null;
  const paceSentence = report && pace ? goalPaceSentence(report, pace, goal.dueAt) : null;

  async function saveIntent() {
    if (intentSaving) return;
    setIntentSaving(true);
    try {
      await api.updateGoalIntent(goal.id, intentDraft.trim() || null);
      setEditingIntent(false);
      onGoalChanged();
    } catch (error) {
      onError((error as Error).message);
    } finally {
      setIntentSaving(false);
    }
  }

  // Planning override: recompute the horizon under "n study days/week", clearly the
  // learner's scenario, and log it to the forecast ledger via respondClaim.
  const canProject = pace != null && pace.attemptsPerDay > 0 && paceRemaining != null && paceRemaining > 0;
  async function applyPlanningOverride(daysPerWeek: number) {
    setScenarioDays(daysPerWeek);
    if (!goalId || !report || !paceSentence) return;
    try {
      let pid = presentationId;
      if (!pid) {
        const candidate: ClaimCandidateDto = {
          claimClass: "estimate",
          claimType: "forecast",
          claimRef: paceForecast
            ? { forecastId: paceForecast.id, issuedAt: paceForecast.issuedAt, goalId, kind: "pace_forecast" }
            : { goalId, kind: "pace_forecast", ref: "goal_scoped" },
          claimVersion: "goal-pace-1",
          producerVersion: "goal_banner_f4",
          surface: "today_goal_hero",
          temperature: "cold",
          claimText: paceSentence
        };
        const result = await api.presentClaims([{ ...candidate, visibleAt: new Date().toISOString() }], { visitId });
        pid = result.claims[0]?.presentationId ?? null;
        setPresentationId(pid);
      }
      if (pid) {
        const rate = pace?.attemptsPerDay ?? 0;
        const projected =
          canProject && rate > 0
            ? Math.max(1, Math.ceil((paceRemaining as number) / (rate * (daysPerWeek / 7))))
            : null;
        await api.respondClaim(pid, {
          response: "planning_override",
          studyDaysPerWeek: daysPerWeek,
          projectedDays: projected,
          basePaceKind: pace?.paceKind ?? null
        });
        setOverrideSaved(true);
      }
    } catch (e) {
      onError((e as Error).message);
    }
  }

  return (
    <div
      style={{
        margin: "16px 24px 0",
        border: `1px solid ${COLOR.borderStrong}`,
        borderLeft: `3px solid ${tone}`,
        background: COLOR.bgElev
      }}
    >
      <style>{`@keyframes llGoalCertPulse { from { background: rgba(80, 200, 120, 0.22); } to { background: transparent; } }`}</style>

      {/* ── header ── */}
      <div style={{ display: "flex", alignItems: "center", gap: 10, padding: "10px 16px", borderBottom: `1px solid ${COLOR.border}` }}>
        <span style={{ fontSize: 10, color: COLOR.textFaint, letterSpacing: "0.18em", textTransform: "uppercase", fontFamily: FONT_MONO }}>
          goal
        </span>
        <div style={{ minWidth: 0 }}>
          <div style={{ fontSize: 14, color: COLOR.text, fontWeight: 600, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
            {goal.title}
          </div>
          {goal.resolvedQuestSentence ? (
            <div style={{ marginTop: 3, color: COLOR.textDim, fontSize: 11, lineHeight: 1.4 }}>
              {goal.resolvedQuestSentence}
              <span style={{ marginLeft: 7, color: COLOR.textFaint, fontFamily: FONT_MONO, fontSize: 10 }}>
                {goal.questBasis === "explicit_intent" ? "your words" : "LearnLoop's summary"}
              </span>
            </div>
          ) : null}
        </div>
        <button
          type="button"
          onClick={() => {
            setIntentDraft(goal.intentSentence ?? "");
            setEditingIntent((value) => !value);
          }}
          style={{
            border: 0,
            background: "transparent",
            color: COLOR.textFaint,
            cursor: "pointer",
            fontFamily: FONT_MONO,
            fontSize: 10
          }}
        >
          {goal.intentSentence ? "edit why" : "add why"}
        </button>
        {goals.length > 1 ? (
          <span style={{ display: "inline-flex", gap: 4, marginLeft: 4 }}>
            {goals.map((g) => (
              <span
                key={g.id}
                onClick={() => setSelectedId(g.id)}
                title={g.title}
                style={{
                  width: 8,
                  height: 8,
                  borderRadius: "50%",
                  cursor: "pointer",
                  background: g.id === goal.id ? COLOR.amber : COLOR.borderStrong
                }}
              />
            ))}
          </span>
        ) : null}
        <span style={{ flex: 1 }} />
        <span
          style={{
            fontFamily: FONT_MONO,
            fontSize: 12,
            fontWeight: 600,
            color: tone,
            border: `1px solid ${goal.dueAt ? tone : COLOR.border}`,
            padding: "2px 8px",
            whiteSpace: "nowrap"
          }}
        >
          {dueWords(goal.dueAt)}
        </span>
      </div>

      {editingIntent ? (
        <div style={{ borderBottom: `1px solid ${COLOR.border}`, padding: "9px 16px", display: "flex", gap: 8 }}>
          <input
            value={intentDraft}
            onChange={(event) => setIntentDraft(event.target.value)}
            placeholder="Why does this goal matter to you?"
            autoFocus
            style={{
              flex: 1,
              border: `1px solid ${COLOR.border}`,
              background: COLOR.bgInput,
              color: COLOR.text,
              fontSize: 12,
              padding: "6px 8px"
            }}
          />
          <button
            type="button"
            onClick={() => void saveIntent()}
            disabled={intentSaving}
            style={{ border: `1px solid ${COLOR.amber}`, background: "transparent", color: COLOR.amber, fontFamily: FONT_MONO, fontSize: 11, padding: "5px 9px" }}
          >
            {intentSaving ? "saving…" : "save"}
          </button>
        </div>
      ) : null}

      {/* ── body ── */}
      <div style={{ display: "flex", gap: 24, padding: "14px 16px", flexWrap: "wrap" }}>
        {/* left: status + dual-axis progress + work remaining + at-risk checklist */}
        <div style={{ flex: "1 1 340px", minWidth: 280 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
            <span
              style={{
                fontFamily: FONT_MONO,
                fontSize: 11,
                fontWeight: 700,
                letterSpacing: "0.12em",
                color: status.color,
                border: `1px solid ${status.color}`,
                padding: "2px 8px"
              }}
              data-testid="goal-status"
            >
              {status.label}
            </span>
            <span style={{ fontSize: 13, color: COLOR.text }}>
              {report == null
                ? "no report yet"
                : hasDualAxis
                  ? `likely to recall ${pct(report.predictedRecallMean)} now · aiming for ${targetPct}%`
                  : `${report.onTrackCount} of ${report.total} skills at ${targetPct}% or more`}
            </span>
            {certDelta != null && certDelta > 0 ? (
              <span style={{ fontFamily: FONT_MONO, fontSize: 12, color: COLOR.green }}>
                ▲ {certDelta} more on your own this week
              </span>
            ) : attainDelta != null && Math.abs(attainDelta) >= 0.01 ? (
              <span style={{ fontFamily: FONT_MONO, fontSize: 12, color: attainDelta > 0 ? COLOR.green : COLOR.pink }}>
                {attainDelta > 0 ? "▲" : "▼"} {attainDelta > 0 ? "+" : ""}
                {Math.round(attainDelta * 100)} points this week
              </span>
            ) : null}
          </div>

          {/* attainment bar */}
          <div style={{ marginTop: 10, display: "flex", alignItems: "center", gap: 10 }}>
            <BlockBar value={attainment ?? 0} width={28} color={status.color} />
            <span style={{ fontFamily: FONT_MONO, fontSize: 13, color: COLOR.text }}>{pct(attainment)}</span>
            <Faint style={{ fontSize: 11 }}>of the way to the aim</Faint>
          </div>

          {/* coverage bar (on your own / tried / not tried yet); all zeros before anything is checked */}
          {hasDualAxis && report && !emptySentence ? (
            <div style={{ marginTop: 6, display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
              <SegmentBar
                certified={report.certifiedCount ?? 0}
                examined={report.examinedCount ?? 0}
                total={report.total}
                width={28}
              />
              <Faint style={{ fontSize: 11, fontFamily: FONT_MONO }}>
                {report.certifiedCount ?? 0} on your own · {Math.max((report.examinedCount ?? 0) - (report.certifiedCount ?? 0), 0)} tried ·{" "}
                {Math.max(report.total - (report.examinedCount ?? 0), 0)} not tried yet
              </Faint>
            </div>
          ) : null}

          {/* earned progress; the empty goal's sentence says its one count */}
          {hasDualAxis && report && !emptySentence ? (
            <div style={{ marginTop: 10, fontSize: 11, color: COLOR.textFaint, fontFamily: FONT_MONO }}>
              {pace ? `${pace.attemptsLogged} ${pace.attemptsLogged === 1 ? "answer" : "answers"}` : null}
              {pace ? " · " : null}
              {report.examinedCount ?? 0} of {report.total} skills tried · {report.certifiedCount ?? 0} on your own
              {report.latestExam?.score != null ? ` · last practice exam ${pct(report.latestExam.score)}` : null}
            </div>
          ) : null}

          {/* work remaining + pace — the honest pace sentence (spec §4.2) */}
          {emptySentence ? (
            <div data-testid="goal-empty-state" style={{ marginTop: 8, fontSize: 12, color: COLOR.textDim, fontFamily: FONT_MONO, lineHeight: 1.55 }}>
              {emptySentence}
            </div>
          ) : hasDualAxis && paceSentence ? (
            <div style={{ marginTop: 8, fontSize: 12, color: paceTone, fontFamily: FONT_MONO, lineHeight: 1.55 }}>
              {paceSentence}
            </div>
          ) : null}

          {/* An under-count has three distinct causes. Do not render all three as
              "no practice items": that sent repeated populate-goal calls at an
              already well-populated goal whenever retention was below target. */}
          {hasDualAxis && report?.attemptsRemainingIsPartial ? (
            (() => {
              const detail = report.attemptsRemainingDetail;
              const unreachable =
                detail?.unreachable ??
                (atRisk
                  ? atRisk.filter((f) => f.certificationReachable === false).length
                  : null);
              const noSupply =
                detail?.noSupply ??
                (atRisk
                  ? atRisk.filter(
                      (f) =>
                        f.attemptsToCertify == null &&
                        f.certificationReachable !== false
                    ).length
                  : null);
              const lowerBound =
                detail?.lowerBound ??
                (atRisk
                  ? atRisk.filter((f) => f.attemptsIsLowerBound === true).length
                  : null);
              const message = partialCauseSentence({ unreachable, noSupply, lowerBound });
              return (
                <div style={{ marginTop: 6, fontSize: 11, color: COLOR.pink, fontFamily: FONT_MONO }}>
                  ⚠ {message}
                </div>
              );
            })()
          ) : null}

          {/* planning override + track record — one tap from the forecast hero */}
          {hasDualAxis && paceSentence ? (
            <div style={{ marginTop: 8, display: "flex", gap: 14, flexWrap: "wrap", alignItems: "center" }}>
              {canProject ? (
                <button
                  type="button"
                  onClick={() => setShowPlanning((v) => !v)}
                  style={{ background: "transparent", border: "none", padding: 0, color: COLOR.amberLink, cursor: "pointer", fontFamily: FONT_MONO, fontSize: 11 }}
                >
                  {showPlanning ? "▾" : "▸"} plan around my week
                </button>
              ) : null}
              <button
                type="button"
                onClick={() => setShowTrackRecord((v) => !v)}
                style={{ background: "transparent", border: "none", padding: 0, color: COLOR.amberLink, cursor: "pointer", fontFamily: FONT_MONO, fontSize: 11 }}
              >
                {showTrackRecord ? "▾" : "▸"} how good are these forecasts?
              </button>
            </div>
          ) : null}

          {showPlanning && canProject && pace ? (
            <div style={{ marginTop: 8, padding: "8px 10px", border: `1px solid ${COLOR.border}`, fontFamily: FONT_MONO, fontSize: 11 }}>
              <div style={{ color: COLOR.textDim, display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
                <span>use my usual</span>
                {[2, 3, 4, 5, 6, 7].map((n) => (
                  <button
                    key={n}
                    type="button"
                    onClick={() => void applyPlanningOverride(n)}
                    aria-pressed={scenarioDays === n}
                    style={{
                      minWidth: 22,
                      padding: "1px 6px",
                      border: `1px solid ${scenarioDays === n ? COLOR.amber : COLOR.borderStrong}`,
                      background: scenarioDays === n ? COLOR.amber : "transparent",
                      color: scenarioDays === n ? COLOR.bg : COLOR.text,
                      cursor: "pointer",
                      fontFamily: FONT_MONO,
                      fontSize: 11
                    }}
                  >
                    {n}
                  </button>
                ))}
                <span>study days a week</span>
              </div>
              {scenarioDays != null ? (
                <div style={{ marginTop: 6, color: COLOR.cyan }}>
                  your what-if: {scenarioDays} days a week at about {perDay(pace.attemptsPerDay)} a study day →{" "}
                  {(() => {
                    const projected = Math.max(1, Math.ceil((paceRemaining as number) / (pace.attemptsPerDay * (scenarioDays / 7))));
                    return `roughly ${projected} ${projected === 1 ? "day" : "days"}`;
                  })()}
                  {pace.daysLeft != null ? `; ${wholeDays(pace.daysLeft)} ${wholeDays(pace.daysLeft) === 1 ? "day is" : "days are"} left before the due date` : ""}.
                  <Faint style={{ display: "block", marginTop: 2, fontSize: 10 }}>
                    your what-if, not LearnLoop's forecast{overrideSaved ? " · saved" : ""}
                  </Faint>
                </div>
              ) : null}
            </div>
          ) : null}

          {showTrackRecord ? (
            <TrackRecordView goalId={goalId} onClose={() => setShowTrackRecord(false)} onError={onError} />
          ) : null}

          {/* milestone celebration */}
          {celebrateCount != null ? (
            <div
              style={{
                marginTop: 10,
                padding: "6px 10px",
                border: `1px solid ${COLOR.green}`,
                color: COLOR.green,
                fontFamily: FONT_MONO,
                fontSize: 12,
                animation: "llGoalCertPulse 2.4s ease-out 1"
              }}
            >
              ▲ {celebrateCount === 1 ? "1 more skill on your own" : `${celebrateCount} more skills on your own`} ({report?.certifiedCount ?? 0} so far)
            </div>
          ) : null}

          {/* at-risk facet checklist (lazy on expand) */}
          {atRiskCount > 0 ? (
            <div style={{ marginTop: 12 }}>
              <span
                onClick={() => setExpanded((v) => !v)}
                style={{ fontSize: 12, color: COLOR.amberLink, cursor: "pointer", fontFamily: FONT_MONO }}
              >
                {expanded ? "▾" : "▸"} to do: {atRiskCount} {atRiskCount === 1 ? "skill needs" : "skills need"} work
              </span>
              {expanded ? (
                <div style={{ marginTop: 6, fontSize: 12, color: COLOR.textDim, lineHeight: 1.7 }}>
                  {atRiskError ? (
                    <Faint style={{ color: COLOR.red }}>{atRiskError}</Faint>
                  ) : atRisk == null ? (
                    <Faint>loading…</Faint>
                  ) : atRisk.length === 0 ? (
                    <Faint>none</Faint>
                  ) : (
                    <>
                      {atRisk.slice(0, 8).map((f) => (
                        <div key={`${f.learningObjectId}:${f.facetId}`} style={{ display: "flex", gap: 8, alignItems: "baseline" }}>
                          <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", flex: 1, minWidth: 80 }}>
                            {f.learningObjectTitle}
                          </span>
                          {/* The skill's own title; its id is never shown (glossary §9), only on hover. */}
                          {f.facetTitle && f.facetTitle !== f.facetId ? (
                            <span title={f.facetId} style={{ color: COLOR.textFaint, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", minWidth: 60 }}>
                              {f.facetTitle}
                            </span>
                          ) : null}
                          {/* KM3 §9.6 display rule: a goal surface leads with
                              Demonstrated (direct evidence), then the Ready
                              prediction — never blended into one number. */}
                          {f.demonstrated ? (
                            <Pill color="green">on your own</Pill>
                            ) : (
                            <Pill color="slate">not yet on your own</Pill>
                          )}
                          {f.evidenceMass != null ? (
                            <BlockBar value={Math.min(f.evidenceMass / 0.5, 1)} width={6} color={f.certified ? COLOR.green : COLOR.amber} />
                          ) : null}
                          {/* Meas §B2: the Ready number is a pooled prediction,
                              and it used to render here indistinguishable from
                              directly measured recall. The provenance label says
                              which it is; it gates nothing. */}
                          <Faint style={{ fontFamily: FONT_MONO, fontSize: 11, whiteSpace: "nowrap" }}>
                            {(f.ready ?? f.predictedAtHorizon) != null
                              ? `likely to recall ${pct(f.ready ?? f.predictedAtHorizon)}${READY_HOW[f.measurementState ?? "unknown"] ?? ""}`
                              : SKILL_STATE_WORDS[f.label] ?? f.label}
                          </Faint>
                          <Faint style={{ fontFamily: FONT_MONO, fontSize: 11, whiteSpace: "nowrap" }}>
                            {f.attemptsToCertify == null
                              ? "no questions yet"
                              : f.attemptsToCertify > 0
                              ? `about ${f.attemptsToCertify} ${f.attemptsToCertify === 1 ? "answer" : "answers"}`
                              : skillActionWords(f.label)}
                          </Faint>
                        </div>
                      ))}
                      {atRisk.length > 8 ? <Faint style={{ fontSize: 11 }}>… and {atRisk.length - 8} more</Faint> : null}
                    </>
                  )}
                </div>
              ) : null}
            </div>
          ) : null}

          {/* actions */}
          <div style={{ marginTop: 14, display: "flex", gap: 10, flexWrap: "wrap" }}>
            {!emptySentence ? (
              <button
                type="button"
                onClick={onPracticeAtRisk}
                title="this goal's questions are already part of today's plan; practising now covers them"
                style={btnStyle(COLOR.amber)}
              >
                practise what needs work ↵
              </button>
            ) : emptyGoalCanPractise(goal) ? (
              // The same action; before anything is checked every topic is still to do, and "at-risk" claims a check.
              <button type="button" onClick={onPracticeAtRisk} style={btnStyle(COLOR.amber)}>
                practise for this goal ↵
              </button>
            ) : null}
            {showExamButton ? (
              <button type="button" onClick={() => onTakeExam?.(goal.id)} style={btnStyle(COLOR.cyan)}>
                take practice exam
              </button>
            ) : examDeferred ? (
              <span
                title={`a practice exam uses questions kept out of your normal practice; it needs spare questions on each skill before it can keep some aside${examUncovered.length ? ` (${examUncovered.join(", ")})` : ""}`}
                style={{
                  ...btnStyle(COLOR.textFaint),
                  cursor: "default",
                  fontWeight: 400,
                  color: COLOR.textDim,
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                  maxWidth: 460
                }}
              >
                practice exam not ready: {exam?.reservableCandidateCount ?? 0}{" "}
                {(exam?.reservableCandidateCount ?? 0) === 1 ? "question" : "questions"} could be kept aside
                {/* The skills are counted, not named by their ids (the ids are in the hover). */}
                {examUncovered.length
                  ? `; none kept aside yet for ${examUncovered.length} ${examUncovered.length === 1 ? "skill" : "skills"}`
                  : "; none kept aside yet"}
              </span>
            ) : null}
            <span style={{ flex: 1 }} />
            <span onClick={onNewGoal} style={{ fontSize: 12, color: COLOR.textFaint, cursor: "pointer", alignSelf: "center", fontFamily: FONT_MONO }}>
              + new goal
            </span>
          </div>
        </div>

        {/* right: trajectory chart */}
        <div style={{ flex: "0 0 auto", minWidth: 260 }}>
          <div style={{ fontSize: 10, color: COLOR.textFaint, letterSpacing: "0.14em", textTransform: "uppercase", fontFamily: FONT_MONO, marginBottom: 4 }}>
            over time · on your own, and likely to recall
          </div>
          {seriesError ? (
            <Faint style={{ color: COLOR.red, fontSize: 11 }}>{seriesError}</Faint>
          ) : seriesLoading || series == null ? (
            // Goal details' longest wait (10 to 14 s uncached in the walks, exam-1 #3, seasoned-2 #14).
            <Waiting testId="trajectory-wait" line={WAITING_COPY.workingOutGoal} style={{ padding: "8px 0" }} />
          ) : (
            <GoalTrajectoryChart series={series} dueAt={goal.dueAt} targetRecall={goal.targetRecall} />
          )}
        </div>
      </div>
    </div>
  );
}

function btnStyle(color: string) {
  return {
    padding: "6px 14px",
    border: `1px solid ${color}`,
    background: "transparent",
    color,
    fontFamily: FONT_MONO,
    fontSize: 12,
    fontWeight: 600,
    cursor: "pointer",
    whiteSpace: "nowrap" as const
  };
}
