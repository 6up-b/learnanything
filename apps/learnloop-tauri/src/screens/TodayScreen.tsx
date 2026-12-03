import { RouterDecisionLine } from "./feedback/FollowupPanel";
import { useCallback, useEffect, useMemo, useRef, useState, type CSSProperties } from "react";
import { api } from "../api/client";
import { startSessionOrAsk } from "../app/sessionHandoff";
import { useCachedQuery } from "../api/useCachedQuery";
import { TAG } from "../api/queryTags";
import type {
  ClaimCandidateDto,
  DecayPressureDto,
  GoalDto,
  IngestBatchDto,
  OverconfidentFacetDto,
  PracticeItemDetail,
  QueueSection,
  QueueSnapshot,
  ReentrySummaryDto,
  ScheduledItemDto,
  SchedulerComponents,
  SessionEndSummary,
  SessionSnapshot
} from "../api/dto";
import { EmptyPlaceholder, EntityLink } from "../components/ui";
import { BlockBar, COLOR, Dim, Faint, FONT_MONO, KeyBar, Meta, modePillColor, Pill, SectionHeader } from "../components/term";
import { ClaimSurface, mintVisitId } from "../components/ClaimSurface";
import { GoalBanner } from "../components/GoalBanner";
import { GoalWizard } from "../components/GoalWizard";
import { GoalReviewCard, type ReviewReason } from "../components/GoalReviewCard";
import { FacetEvidenceDrawer } from "../components/KnowledgeModel";
import { QuestionQueuePanel } from "../components/QuestionQueue";
import { WriteCardDialog } from "../components/WriteCardDialog";
import { InboxStrip } from "../components/InboxStrip";
import { algoConfig, masteryTone } from "../app/algoConfig";
import { screenLeavesKey } from "../app/keymap";
import { todayQueueInput } from "../app/autoAdvance";
import { MarkdownMath } from "../render/MarkdownMath";
import { ItemPresentation } from "../components/ItemPresentation";
import type { AskTarget } from "../components/AskOverlay";
import { reentryRefresherLine, reentryRefreshers } from "./today/reentry";
import { DailyPlanView } from "./today/DailyPlanView";
import { LessonSuggestionCard } from "./today/LessonSuggestionCard";
import { ContinueLessonCard } from "./today/ContinueLessonCard";
import type { LessonEntry } from "./LessonScreen";
import { planStepAction, useDailyPlan } from "../app/dailyPlan";
import type { DailyPlanDto, PlanReadingDto, PlanStepDto, SomethingElseChosenDto, TodayHeadlineDto } from "../api/dto";
import { lessonEntryFor } from "./today/SomethingElse";
import { CalmDailyRings } from "./today/CalmDailyRings";
import { IgnitionLaunchCard, type IgnitionStepData } from "./today/IgnitionLaunchCard";
import { ZeroSighWrapUp } from "./today/ZeroSighWrapUp";
import { useAdherenceSurface } from "./today/useAdherenceSurface";

const HOTKEYS = "123456789abcdef";

// Day-granular: the deferral is a "come back tomorrow" fact, and a timestamp
// would suggest the queue reopens at a minute it does not promise.
function fmtDeferredUntil(iso: string): string {
  try {
    return new Date(iso).toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" });
  } catch {
    return iso;
  }
}

function masteryColor(mastery: number): string {
  return masteryTone(mastery, COLOR);
}

function GoalPopulationStrip({
  batch,
  onDismiss,
  onShowQueue
}: {
  batch: IngestBatchDto;
  onDismiss: () => void;
  onShowQueue: () => void;
}) {
  const job = batch.jobs[0];
  const active = batch.status === "queued" || batch.status === "running";
  const completed = batch.status === "completed";
  const failed = batch.status === "failed" || batch.status === "blocked";
  const rawCount = job?.result?.appliedCount ?? job?.result?.applied_count;
  const appliedCount = typeof rawCount === "number" ? rawCount : null;
  const message = active
    ? job?.message || "Generating practice for your goal"
    : completed
      ? appliedCount === 0
        ? "Your goal already has enough practice."
        : `${appliedCount ?? "New"} practice item${appliedCount === 1 ? "" : "s"} added to your goal.`
      : job?.error?.message || "Goal practice generation did not finish.";
  const tone = completed ? COLOR.green : failed ? COLOR.red : COLOR.cyan;

  return (
    <div
      role="status"
      style={{
        margin: "0 18px 10px",
        padding: "9px 12px",
        border: `1px solid ${COLOR.border}`,
        borderLeft: `3px solid ${tone}`,
        background: COLOR.bgElev,
        display: "flex",
        alignItems: "center",
        gap: 9,
        fontSize: 12
      }}
    >
      <span style={{ color: tone, fontFamily: FONT_MONO }}>
        {active ? "◐" : completed ? "✓" : "!"}
      </span>
      <span style={{ color: COLOR.text }}>{message}</span>
      <span style={{ flex: 1 }} />
      {completed ? (
        <button type="button" onClick={onShowQueue} style={stripActionStyle}>
          show in queue →
        </button>
      ) : null}
      {!active ? (
        <button
          type="button"
          onClick={onDismiss}
          aria-label="Dismiss goal population status"
          style={{ ...stripActionStyle, color: COLOR.textFaint }}
        >
          ×
        </button>
      ) : null}
    </div>
  );
}

const stripActionStyle: CSSProperties = {
  border: 0,
  background: "transparent",
  color: COLOR.amber,
  cursor: "pointer",
  fontFamily: FONT_MONO,
  fontSize: 11,
  padding: "2px 4px"
};

export function TodayScreen({
  session,
  subjects = [],
  gradingReady = true,
  gradingProvider = "codex",
  algorithmVersion,
  onOpenPractice,
  onOpenPrimedPractice,
  onAsk,
  onPaletteEntities,
  onEndSession,
  onInspect,
  onTakeExam,
  noGoalBannerDismissed = false,
  onDismissNoGoalBanner,
  onGotoReader,
  readerSeedingActive = false,
  onOpenPlanReading,
  onRequireSession,
  onBeginSession,
  onStartLesson,
  onError
}: {
  session: SessionSnapshot | null;
  subjects?: { id: string; title: string }[];
  gradingReady?: boolean;
  gradingProvider?: string;
  algorithmVersion: string;
  onOpenPractice: (
    practiceItemId: string,
    schedulerCandidateId?: string | null,
    proposalOrigin?: null,
    planPresentationId?: string | null
  ) => void;
  onOpenPrimedPractice: (practiceItemId: string) => void;
  onAsk: (target: AskTarget) => void;
  onPaletteEntities?: (ids: { inspectIds: string[]; practiceItemIds: string[] }) => void;
  onEndSession: (summary: SessionEndSummary) => void;
  onInspect: (id: string) => void;
  /** Wired by App.tsx to launch the ExamScreen for a goal; banner hides the exam button when absent. */
  onTakeExam?: (goalId: string) => void;
  noGoalBannerDismissed?: boolean;
  onDismissNoGoalBanner?: () => void;
  /** Jump to the Reader tab (items-off empty state: practice builds from reading). */
  onGotoReader?: () => void;
  /** True when the vault has a study map but zero practice items — the items-off
   * bootstrap state where practice accrues from reading. */
  readerSeedingActive?: boolean;
  /** Daily-loop DL1: open the reader at a plan reading step's section (§6.10). */
  onOpenPlanReading?: (reading: PlanReadingDto) => void;
  /** Daily-loop DL1: the plan was asked to serve without a session (only
   *  when this screen cannot begin one itself: no `onBeginSession`). */
  onRequireSession?: () => void;
  /** Today's begin starts today's plan itself, exactly as Start's does, and
   *  hands the session and its first step to the shell (UX Phase 1 usability
   *  round 2: it bounced the learner to Start with "Begin today's plan on Start
   *  first."). */
  onBeginSession?: (session: SessionSnapshot, firstStep?: PlanStepDto | null) => void;
  /** Teacher TE1b: Start on Today's lesson suggestion card opens this lesson (absent: no card). */
  onStartLesson?: (entry: LessonEntry) => void;
  onError: (message: string) => void;
}) {
  // The scheduler queue is cached by its inputs: returning to Today repaints
  // the last queue at once and revalidates in the background; every queue
  // mutation wrapper (attempts, skips, probes, proposals) invalidates it.
  // Built with the same helper as feedback's auto-advance, so both read one cache entry.
  const queueInput = useMemo(
    () => todayQueueInput(session),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [session?.sessionId, session?.availableMinutes, session?.energy]
  );
  // Daily-loop DL1 (spec §6.7): while the finite plan serves, Today is the
  // plan, and the full list is one key away (`l`). The plan read answers
  // `enabled: false` at once while the plan is off, and Today is then DL0's.
  const planQuery = useDailyPlan(session?.sessionId ?? null);
  const planData: DailyPlanDto | null = planQuery.data ?? null;
  const planKnown = planQuery.data !== undefined || planQuery.error !== null;
  const planEnabled = planData?.enabled === true && planData.plan !== null;
  const [showFullList, setShowFullList] = useState(false);
  const planView = planEnabled && !showFullList;
  // Router R2b: the first block of the day (and each next one) is decided off
  // the hot path. Opening Today starts its prefetch; while the plan says the
  // block is still being chosen, read it again every 1.5 s (up to a minute) so
  // the chosen block appears without a click. Begin decides it at once.
  const planDeciding = planView && planData?.plan?.deciding === true;
  const refetchPlan = planQuery.refetch;
  useEffect(() => {
    if (!planDeciding) return;
    let reads = 0;
    const timer = window.setInterval(() => {
      reads += 1;
      if (reads > 40) {
        window.clearInterval(timer);
        return;
      }
      refetchPlan().catch(() => undefined);
    }, 1500);
    return () => window.clearInterval(timer);
  }, [planDeciding, refetchPlan]);
  // UX Phase 4 round 7: a plan waiting for a hold to lift is read again once
  // it lifts (a second after), so the item appears without a click.
  const planWaitingUntil = planView ? planData?.plan?.waiting?.until ?? null : null;
  useEffect(() => {
    if (!planWaitingUntil) return;
    const at = Date.parse(planWaitingUntil);
    if (!Number.isFinite(at)) return;
    const timer = window.setTimeout(() => {
      refetchPlan().catch(() => undefined);
    }, Math.max(at - Date.now(), 0) + 1000);
    return () => window.clearTimeout(timer);
  }, [planWaitingUntil, refetchPlan]);
  const headlineQuery = useCachedQuery<TodayHeadlineDto>(
    planEnabled ? ["get_today_headline"] : null,
    () => api.getTodayHeadline(),
    { tags: [TAG.queue, TAG.graph] }
  );
  const [planBusy, setPlanBusy] = useState(false);
  const [moreNewPreview, setMoreNewPreview] = useState<DailyPlanDto["preview"] | null>(null);
  // The full list is read only when it is shown (or while the plan is off).
  const queueQuery = useCachedQuery(
    planKnown && !planView ? ["get_today_queue", queueInput] : null,
    () => api.getTodayQueue(queueInput),
    { tags: [TAG.queue] }
  );
  // After "end session" the queue must not repaint for a dead session while
  // the shell navigates away.
  const [ended, setEnded] = useState(false);
  const queue: QueueSnapshot | null = ended ? null : queueQuery.data ?? null;
  const queueLoading = !ended && (queueQuery.loading || !planKnown);
  const [focusedId, setFocusedId] = useState<string | null>(null);
  const [bannerOpen, setBannerOpen] = useState(true);
  const [ending, setEnding] = useState(false);
  // WB3 DA1 / DA4 / DA5: Calm Daily Rings, 60s Ignition Launch Card, and Zero-Sigh Wrap-Up.
  const adherence = useAdherenceSurface({ refreshKey: session?.sessionId ?? null });
  const [wrapUpOpen, setWrapUpOpen] = useState(false);
  const [wrapUpDismissed, setWrapUpDismissed] = useState(false);
  const goalsQuery = useCachedQuery(["goals_list"], () => api.goalsList(), { tags: [TAG.goals] });
  const goals: GoalDto[] | null = goalsQuery.data?.goals ?? null;
  const [wizardOpen, setWizardOpen] = useState(false);
  const [goalPopulation, setGoalPopulation] =
    useState<IngestBatchDto | null>(null);
  const [dismissedPopulationId, setDismissedPopulationId] =
    useState<string | null>(null);
  const [writeCardOpen, setWriteCardOpen] = useState(false);
  const [evidenceFacetId, setEvidenceFacetId] = useState<string | null>(null);
  const [dismissedReview, setDismissedReview] = useState<Set<string>>(() => new Set());
  const now = useNowMinute();
  // F5/F7 hypothesis surfaces: one visit id per Today visit for schedule_choice
  // claim telemetry (§2.2 — outside a practice session).
  const visitIdRef = useRef<string>(mintVisitId());

  const refetchGoals = goalsQuery.refetch;
  const refreshGoals = useCallback(() => {
    refetchGoals().catch((error) => onError((error as Error).message));
  }, [refetchGoals, onError]);

  useEffect(() => {
    if (goalsQuery.error) onError(goalsQuery.error.message);
  }, [goalsQuery.error, onError]);
  useEffect(() => {
    if (queueQuery.error) onError(queueQuery.error.message);
  }, [queueQuery.error, onError]);

  // The cached queue can predate an invalidation (an attempt was just
  // submitted): it paints, but its rows must not be actionable until the
  // replacement lands, or Enter re-serves the item the scheduler just moved.
  const queueRefreshing = queueQuery.refreshing;

  // Keep the focused row valid across cached paints and revalidations: only
  // move focus when the focused item left the queue (a no-change refresh
  // must not yank j/k focus back to the top). Focus is not (re)assigned from
  // a queue known to be out of date.
  useEffect(() => {
    if (!queue || queueRefreshing) return;
    const ids = queueItems(queue).map((item) => item.practiceItemId);
    setFocusedId((current) => (current && ids.includes(current) ? current : ids[0] ?? null));
  }, [queue, queueRefreshing]);

  // Active goals ordered for the banner: nearest due first, ties by higher priority.
  const activeGoals = useMemo(() => {
    const active = (goals ?? []).filter((g) => g.status === "active");
    return active.slice().sort((a, b) => {
      const da = a.dueAt ? Date.parse(a.dueAt) : Infinity;
      const db = b.dueAt ? Date.parse(b.dueAt) : Infinity;
      if (da !== db) return da - db;
      return b.priority - a.priority;
    });
  }, [goals]);

  // First active goal that needs a weekly-review decision (and isn't session-dismissed).
  const reviewCandidate = useMemo((): { goal: GoalDto; reason: ReviewReason } | null => {
    for (const goal of activeGoals) {
      if (dismissedReview.has(goal.id)) continue;
      const duePassed = goal.dueAt != null && !Number.isNaN(Date.parse(goal.dueAt)) && Date.parse(goal.dueAt) < Date.now();
      const stale = Date.now() - Date.parse(goal.updatedAt) > 7 * 86_400_000;
      const frontierClear = goal.report != null && goal.report.atRiskCount === 0 && goal.report.total > 0;
      if (duePassed) return { goal, reason: "due_passed" };
      if (frontierClear) return { goal, reason: "frontier_clear" };
      if (stale) return { goal, reason: "stale" };
    }
    return null;
  }, [activeGoals, dismissedReview]);

  const items = useMemo(() => queue?.sections.flatMap((section) => section.items) ?? [], [queue]);
  const flatIds = useMemo(() => items.map((item) => item.practiceItemId), [items]);
  const focusedItem = useMemo(
    () => items.find((item) => item.practiceItemId === focusedId) ?? items[0] ?? null,
    [items, focusedId]
  );
  const followup = useMemo(() => items.find((item) => item.isFollowup) ?? null, [items]);

  const dueCount = useMemo(
    () => items.filter((item) => !item.isProbe && /due|overdue|now|followup/i.test(item.dueStatus ?? "")).length,
    [items]
  );
  const probeCount = useMemo(() => items.filter((item) => item.isProbe).length, [items]);
  const laterCount = useMemo(() => items.filter((item) => /later/i.test(item.dueStatus ?? "")).length, [items]);

  // KM3b §9.6 session narrative: the primary active goal's next-gap bottleneck
  // (deterministic; from the KM3a blueprint readiness projection, no LLM).
  const primaryGoalId = activeGoals[0]?.id ?? null;
  const goalReportQuery = useCachedQuery(
    primaryGoalId ? ["get_goal_report", primaryGoalId] : null,
    () => api.getGoalReport(primaryGoalId as string),
    { tags: [TAG.goals] }
  );
  const nextGap = useMemo(() => {
    const readiness = goalReportQuery.data?.report.blueprintReadiness ?? {};
    let worst: { facet: string; predicted: number } | null = null;
    for (const lo of Object.values(readiness)) {
      const b = lo.bottleneck;
      if (b && (!worst || b.predictedRecall < worst.predicted)) {
        worst = { facet: b.facet, predicted: b.predictedRecall };
      }
    }
    return worst ? worst.facet.replace(/^facet_/, "") : null;
  }, [goalReportQuery.data]);

  // F5 overconfidence list + F7 welcome-back diff, both anchored on the primary
  // active goal (§4.3, §4.4). Tagged with the queue so attempts refresh them;
  // a failed read degrades to "nothing to show", as before.
  const hasActiveGoal = activeGoals.length > 0;
  const overconfidenceQuery = useCachedQuery(
    primaryGoalId ? ["get_overconfidence_list", primaryGoalId] : null,
    () => api.getOverconfidenceList(primaryGoalId as string),
    { tags: [TAG.goals, TAG.queue] }
  );
  const overconfidence: OverconfidentFacetDto[] = overconfidenceQuery.data?.facets ?? [];
  const reentryQuery = useCachedQuery(
    primaryGoalId ? ["get_reentry_summary", primaryGoalId] : null,
    () => api.getReentrySummary(primaryGoalId as string),
    { tags: [TAG.goals, TAG.queue] }
  );
  const reentry: ReentrySummaryDto | null = reentryQuery.data?.summary.show ? reentryQuery.data.summary : null;

  // F7 no-goal / fresh-vault fallback (§4.5): decay pressure fills the hero slot
  // only when there is no active goal.
  const decayQuery = useCachedQuery(
    !hasActiveGoal && goals != null ? ["get_decay_pressure", null] : null,
    () => api.getDecayPressure(null),
    { tags: [TAG.goals, TAG.queue] }
  );
  const decayPressure: DecayPressureDto | null = hasActiveGoal ? null : decayQuery.data?.pressure ?? null;

  const startOverconfidenceProbe = useCallback(
    (facet: OverconfidentFacetDto) => {
      api
        .startOverconfidenceProbe(facet.learningObjectId, facet.facetId)
        .then(() => refreshQueue({ force: true }))
        .catch((error) => onError((error as Error).message));
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [onError]
  );

  // One deterministic line from the built queue composition (§9.6, §11.2).
  const sessionNarrative = useMemo(() => {
    const followups = items.filter((item) => item.isFollowup).length;
    const reps = Math.max(0, items.length - probeCount - followups);
    if (items.length === 0) return null;
    const parts: string[] = [];
    if (probeCount > 0) parts.push(`${probeCount} diagnostic`);
    if (reps > 0) parts.push(`${reps} retrieval rep${reps === 1 ? "" : "s"}`);
    if (followups > 0) parts.push(`${followups} follow-up${followups === 1 ? "" : "s"}`);
    if (parts.length === 0) return null;
    const gap = nextGap ? ` — next gap: ${nextGap}` : "";
    return `Today: ${parts.join(", ")}${gap}`;
  }, [items, probeCount, nextGap]);

  // Foreground mutations (Open questions, Ask overlay, proposal acceptance)
  // reach the cached queue through notifyQueueChanged -> invalidate(queue),
  // which refetches the mounted query without a subscription here.

  // Background authoring and the phone reach the cached queue the same way: the
  // app-level queue-revision poll (useQueueRevisionPoll) invalidates it on a change.

  // Background-applied content (rung variants, reader-driven practice
  // expansion, synthesis) lands via durable batches, not user actions on this
  // screen. Poll the batch list — the RPC itself also triggers the sidecar's
  // vault reload — and refetch the queue when a batch newly completes, so a
  // freshly minted item pops into the queue without re-opening the screen.
  const seenBatchStatusRef = useRef<Map<string, string> | null>(null);
  useEffect(() => {
    let cancelled = false;
    const poll = async () => {
      try {
        const { batches } = await api.listIngestBatches(8);
        if (cancelled) return;
        const previous = seenBatchStatusRef.current;
        const next = new Map(batches.map((batch) => [batch.id, batch.status] as const));
        if (previous !== null) {
          const newlyCompleted = batches.some(
            (batch) => batch.status === "completed" && previous.get(batch.id) !== "completed"
          );
          if (newlyCompleted) {
            void refreshQueue({ force: true });
            refreshGoals();
          }
        }
        const latestPopulation = batches.find(
          (batch) => batch.workflowType === "goal_population"
        );
        setGoalPopulation(
          latestPopulation?.id === dismissedPopulationId
            ? null
            : latestPopulation ?? null
        );
        seenBatchStatusRef.current = next;
      } catch {
        /* transient poll failure — try again next tick */
      }
    };
    void poll();
    const interval = window.setInterval(() => void poll(), 7000);
    return () => {
      cancelled = true;
      window.clearInterval(interval);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dismissedPopulationId, refreshGoals]);

  useEffect(() => {
    onPaletteEntities?.({
      inspectIds: unique(items.flatMap((item) => [item.practiceItemId, item.learningObjectId])),
      practiceItemIds: unique(items.map((item) => item.practiceItemId))
    });
  }, [items, onPaletteEntities]);

  // The goal-population strip describes the state of a goal's practice supply,
  // but `listIngestBatches` has no recency bound — so the newest population
  // batch stays on screen indefinitely, and a FAILED one keeps asserting a
  // condition that may have been resolved hours ago (observed: a batch that
  // failed at 14:23Z still claiming "no active learning objects in scope" that
  // evening, long after the goal had 15 practicable items).
  //
  // Once the goal has practicable supply the strip has nothing left to say, so
  // retire it. Two deliberate narrowings:
  //   * a still-running batch keeps its strip — that is live progress about
  //     work in flight, not a stale claim about finished work;
  //   * with several active goals this clears only when they ALL have supply,
  //     since the batch payload does not identify its goal here. Conservative
  //     by construction: a goal that still has nothing keeps the strip visible.
  const populationStripStale = useMemo(() => {
    if (!goalPopulation) return false;
    const running =
      goalPopulation.status === "queued" || goalPopulation.status === "running";
    if (running) return false;
    if (activeGoals.length === 0) return false;
    // `null` means the sidecar could not compute supply — never treat that as
    // "has supply", or an uncomputable read would silently hide a real failure.
    return activeGoals.every((goal) => (goal.practicableItemCount ?? 0) > 0);
  }, [goalPopulation, activeGoals]);

  // The focused item's detail is a guarded read (no budget spend), cached per
  // item so moving focus back and forth is instant.
  const focusedPracticeItemId = focusedItem?.practiceItemId ?? null;
  const detailQuery = useCachedQuery(
    focusedPracticeItemId && !ended ? ["open_queue_item", focusedPracticeItemId] : null,
    () => api.openQueueItem(focusedPracticeItemId as string),
    { tags: [TAG.queue] }
  );
  const detail: PracticeItemDetail | null = detailQuery.data ?? null;
  useEffect(() => {
    if (detailQuery.error) onError(detailQuery.error.message);
  }, [detailQuery.error, onError]);

  const loadAdherenceWrapUp = adherence.loadWrapUp;
  const finishSession = useCallback(async () => {
    if (!session || ending) return;
    setEnding(true);
    try {
      const summary = await api.endSession(session.sessionId);
      setEnded(true);
      setWrapUpDismissed(false);
      await loadAdherenceWrapUp(session.sessionId);
      onEndSession(summary);
    } catch (error) {
      onError((error as Error).message);
    } finally {
      setEnding(false);
    }
  }, [ending, loadAdherenceWrapUp, onEndSession, onError, session]);

  // Daily-loop DL1 (L3, §6.1): opening an item from the full list while the
  // plan serves is a learner pick -- a one-item block that displaces the
  // plan's tail -- served with the offer the learner picked it from (the full
  // list's own, published when the list was shown). Off: DL0's open.
  const openPractice = useCallback(
    (practiceItemId: string, schedulerCandidateId?: string | null) => {
      if (!planEnabled) {
        onOpenPractice(practiceItemId, schedulerCandidateId);
        return;
      }
      if (!session) {
        const budget = planData?.plan?.minutesBudget;
        if (!onBeginSession || budget == null) {
          onRequireSession?.();
          return;
        }
        // A pick from the full list with no session yet begins today's plan
        // with that pick as its first step.
        api
          .startSession({ availableMinutes: Math.round(budget) })
          .then(async (started) => {
            const result = await api.planLearnerPick(practiceItemId, started.sessionId, schedulerCandidateId ?? null);
            onBeginSession(started, result.step ?? null);
          })
          .catch((error) => onError((error as Error).message));
        return;
      }
      api
        .planLearnerPick(practiceItemId, session.sessionId, schedulerCandidateId ?? null)
        .then((result) => {
          const step = result.step;
          onOpenPractice(
            practiceItemId,
            step && step.kind === "item" ? step.schedulerCandidateId ?? schedulerCandidateId ?? null : schedulerCandidateId ?? null,
            null,
            step && step.kind === "item" ? step.presentationId ?? null : null
          );
        })
        .catch((error) => onError((error as Error).message));
    },
    [onBeginSession, onError, onOpenPractice, onRequireSession, planData, planEnabled, session]
  );

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      // Simple shell: Alt+2 is the Library, not "practise item 2"; Ctrl+K and
      // Ctrl+P are the palette, not "up" and "back to the plan" (fix round 2).
      // Classic keeps the base keys exactly.
      if (screenLeavesKey(event)) return;
      const tag = (event.target as HTMLElement | null)?.tagName?.toLowerCase();
      if (tag === "input" || tag === "textarea") return;
      // The plan view owns the keys while it is shown; `p` returns to it from the list.
      if (planView) return;
      if (planEnabled && event.key === "p") {
        setShowFullList(false);
        event.preventDefault();
        return;
      }
      const index = focusedItem ? flatIds.indexOf(focusedItem.practiceItemId) : -1;
      if (["j", "ArrowDown"].includes(event.key)) {
        setFocusedId(flatIds[Math.min(flatIds.length - 1, index + 1)] ?? null);
        event.preventDefault();
      } else if (["k", "ArrowUp"].includes(event.key)) {
        setFocusedId(flatIds[Math.max(0, index - 1)] ?? null);
        event.preventDefault();
      } else if (["Enter", "l", "ArrowRight"].includes(event.key) && focusedItem) {
        if (!queueRefreshing) openPractice(focusedItem.practiceItemId, focusedItem.schedulerCandidateId);
        event.preventDefault();
      } else if (/^[1-9]$/.test(event.key)) {
        const target = queueRefreshing ? undefined : flatIds[Number(event.key) - 1];
        if (target) {
          setFocusedId(target);
          openPractice(target, items.find((item) => item.practiceItemId === target)?.schedulerCandidateId);
          event.preventDefault();
        }
      } else if (event.key.toLowerCase() === "e") {
        void finishSession();
        event.preventDefault();
      } else if (event.key.toLowerCase() === "r") {
        void refreshQueue({ force: true });
        event.preventDefault();
      } else if (event.key.toLowerCase() === "w") {
        setWriteCardOpen(true);
        event.preventDefault();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [finishSession, flatIds, focusedItem, items, openPractice, planEnabled, planView, queueRefreshing]);

  // Force a fresh scheduler pass (shares a request already in flight). The
  // `force` option is kept for call-site compatibility; the cache handles the
  // mount read itself.
  async function refreshQueue(_options: { force?: boolean } = {}): Promise<QueueSnapshot | null> {
    try {
      // Under the plan view the full list is turned off: nothing to refresh.
      return (await queueQuery.refetch()) ?? null;
    } catch (error) {
      onError((error as Error).message);
      return null;
    }
  }

  function refreshAfterGoalChange() {
    refreshGoals();
    void refreshQueue({ force: true });
  }

  async function practiceAtRisk() {
    let target = firstGoalFrontierItem(queue);
    if (!target) {
      target = firstGoalFrontierItem(await refreshQueue({ force: true }));
    }
    if (!target) {
      onError("No at-risk goal practice item is scheduled yet.");
      return;
    }
    setFocusedId(target.practiceItemId);
    openPractice(target.practiceItemId, target.schedulerCandidateId);
  }

  // ── Daily-loop DL1: the plan's actions ────────────────────────────────────
  async function runPlan<T>(work: () => Promise<T>): Promise<T | null> {
    if (planBusy) return null;
    setPlanBusy(true);
    try {
      return await work();
    } catch (error) {
      onError((error as Error).message);
      return null;
    } finally {
      setPlanBusy(false);
    }
  }

  async function continuePlan() {
    // UX Phase 4 round 8: a plan waiting for a hold to lift has nothing to
    // begin; no session is started for it (Today reads it again on the lift).
    if (planData?.plan?.waiting) return;
    if (!session) {
      const budget = planData?.plan?.minutesBudget;
      if (!onBeginSession || budget == null) {
        onRequireSession?.();
        return;
      }
      // Begin today's plan here, as Start's begin does: a session for the
      // plan's minutes, then its first step (usability round 2).
      const begun = await runPlan(async () => {
        const started = await startSessionOrAsk({ availableMinutes: Math.round(budget) });
        if (!started) return null;
        const first = await api.nextPlanItem({ sessionId: started.sessionId, serve: true });
        return { started, step: first.step ?? null };
      });
      if (begun) onBeginSession(begun.started, begun.step);
      return;
    }
    const result = await runPlan(() => api.nextPlanItem({ sessionId: session.sessionId, serve: true }));
    const action = planStepAction(result?.step, { viaBlockLine: false });
    if (action.type === "practice")
      onOpenPractice(action.practiceItemId, action.schedulerCandidateId, null, action.planPresentationId);
    else if (action.type === "reader") onOpenPlanReading?.(action.reading);
  }

  // IH3: "Something else would help" was chosen at this plan boundary and served. A lesson opens as the learner's own start,
  // the plan's own pick (an agreement) is served as Continue serves it, and anything else is the step the choice placed.
  function afterSomethingElse(result: SomethingElseChosenDto) {
    const entry = lessonEntryFor(result);
    if (entry) {
      onStartLesson?.(entry);
      return;
    }
    if (result.preference?.outcome === "agreed") {
      void continuePlan();
      return;
    }
    const action = planStepAction(result.step, { viaBlockLine: false });
    if (action.type === "practice")
      onOpenPractice(action.practiceItemId, action.schedulerCandidateId, null, action.planPresentationId);
    else if (action.type === "reader") onOpenPlanReading?.(action.reading);
    else void refetchPlan().catch(() => undefined);
  }

  async function skipPlanItem(practiceItemId: string) {
    await runPlan(() => api.nextPlanItem({ sessionId: session?.sessionId ?? null, skipPracticeItemId: practiceItemId }));
  }

  async function skipPlanReading() {
    await runPlan(() => api.planReadingEnded("skipped", session?.sessionId ?? null));
  }

  async function setPlanMinutes(minutes: number) {
    await runPlan(() => api.setPlanMinutes(minutes, session?.sessionId ?? null));
  }

  async function keepGoing() {
    setMoreNewPreview(null);
    await runPlan(() => api.planKeepGoing({ sessionId: session?.sessionId ?? null }));
  }

  async function moreNew(confirm: boolean) {
    const result = await runPlan(() => api.planMoreNew({ sessionId: session?.sessionId ?? null, confirm }));
    setMoreNewPreview(confirm ? null : result?.preview ?? null);
  }

  async function donePlan() {
    await runPlan(() => api.planKeepGoing({ sessionId: session?.sessionId ?? null, stop: true }));
    void finishSession();
  }

  const planCompleted = Boolean(planView && planData?.plan && planData.plan.status !== "open");
  useEffect(() => {
    if (!planCompleted) return;
    void loadAdherenceWrapUp(session?.sessionId ?? null);
  }, [loadAdherenceWrapUp, planCompleted, session?.sessionId]);

  const openWrapUp = useCallback(async () => {
    setWrapUpDismissed(false);
    setWrapUpOpen(true);
    await loadAdherenceWrapUp(session?.sessionId ?? null);
  }, [loadAdherenceWrapUp, session?.sessionId]);

  // The step never opens a question by id: the plan's next step (or the list's head, with its candidate) is the
  // router's pick, recorded as served; only with neither does it open the desk.
  const handleStartIgnition = (step: IgnitionStepData) => {
    if (step.kind === "desk_resume" && onGotoReader) {
      onGotoReader();
      return;
    }
    if (planView) {
      void continuePlan();
      return;
    }
    if (focusedItem) {
      openPractice(focusedItem.practiceItemId, focusedItem.schedulerCandidateId);
      return;
    }
    onGotoReader?.();
  };

  const wrapUpVisible =
    !wrapUpDismissed && (ended || wrapUpOpen || planCompleted) && adherence.wrapUpSummary !== null;
  const showIgnitionCard =
    adherence.surface !== null &&
    !ended &&
    !wrapUpVisible &&
    !planData?.plan?.waiting;

  const adherenceBand =
    adherence.surface || wrapUpVisible ? (
      <div
        data-testid="today-adherence-band"
        style={{
          padding: "12px 24px 0",
          display: "flex",
          flexDirection: "column",
          gap: 10,
          flexShrink: 0
        }}
      >
        {adherence.surface ? (
          <CalmDailyRings
            rings={adherence.surface.rings}
            streak={adherence.surface.streak}
            trends28d={adherence.surface.trends28d}
            busy={adherence.busy}
            onTogglePauseDay={adherence.togglePauseDay}
          />
        ) : null}
        {showIgnitionCard && adherence.surface ? (
          <IgnitionLaunchCard
            headline={adherence.surface.headline}
            headlineSource={adherence.surface.headlineSource}
            eventAnchor={adherence.surface.eventAnchor}
            ignitionStep={adherence.surface.ignitionStep}
            freshStart={adherence.surface.freshStart}
            plannedMinutes={planData?.plan?.minutesBudget ?? session?.availableMinutes ?? null}
            ignitionCompleted={Boolean(session) && adherence.surface.rings.rings.showUp.closed}
            busy={planBusy || adherence.busy}
            onStartIgnition={handleStartIgnition}
            onOpenFullPlan={
              planView
                ? () => void continuePlan()
                : () => {
                    document
                      .getElementById("today-practice-queue")
                      ?.scrollIntoView({ behavior: "smooth", block: "start" });
                  }
            }
            onKeepGoing={() => {
              if (planView) void continuePlan();
              else if (focusedItem) openPractice(focusedItem.practiceItemId, focusedItem.schedulerCandidateId);
            }}
            onDoneForToday={() => void openWrapUp()}
          />
        ) : null}
        {wrapUpVisible && adherence.wrapUpSummary ? (
          <ZeroSighWrapUp
            summary={adherence.wrapUpSummary}
            evergreenRevisit={adherence.surface?.evergreenRevisit ?? null}
            onSaveCliffhanger={(text) =>
              adherence.saveCliffhanger(text, {
                sessionId: session?.sessionId ?? null,
                goalId: primaryGoalId
              })
            }
            onClose={() => {
              setWrapUpDismissed(true);
              setWrapUpOpen(false);
            }}
          />
        ) : null}
      </div>
    ) : null;

  // Teacher TE1b: the router's lesson suggestion card (at most one a day), only while the sidecar says
  // Today may suggest one; otherwise nothing is asked and Today is exactly what it was.
  const suggestion = onStartLesson && algoConfig().lessonSuggestions
    ? <LessonSuggestionCard sessionId={session?.sessionId ?? null} onStartLesson={onStartLesson} onError={onError} />
    : null;
  // Teacher TE2: "Continue your lesson" and "Learn something new", only while the sidecar says TE2 serves.
  const continueCard = onStartLesson && algoConfig().lessonGoals
    ? <ContinueLessonCard onStartLesson={onStartLesson} onError={onError} />
    : null;
  const suggestionCard = continueCard ? <>{suggestion}{continueCard}</> : suggestion;

  if (planView && planData) {
    return (
      <div style={{ display: "flex", flexDirection: "column", flex: 1, minHeight: 0 }}>
        <InboxStrip subjects={subjects} onAsk={onAsk} />
        {adherenceBand}
        {suggestionCard}
        {planData.routerDecision ? (
          <div style={{ padding: "0 24px" }}><RouterDecisionLine decision={planData.routerDecision} /></div>
        ) : null}
        <DailyPlanView
          data={planData}
          headline={headlineQuery.data ?? null}
          busy={planBusy}
          onContinue={() => void continuePlan()}
          onSetMinutes={(minutes) => void setPlanMinutes(minutes)}
          onKeepGoing={() => void keepGoing()}
          onDone={() => void donePlan()}
          onMoreNew={(confirm) => void moreNew(confirm)}
          moreNewPreview={moreNewPreview}
          onShowList={() => setShowFullList(true)}
          onSkip={(id) => void skipPlanItem(id)}
          onSkipReading={() => void skipPlanReading()}
          sessionId={session?.sessionId ?? null}
          onStartLesson={onStartLesson}
          onOfferAnswered={() => void refetchPlan().catch(() => undefined)}
          onSomethingElse={afterSomethingElse}
          onResumeQuestion={(practiceItemId) => onOpenPractice(practiceItemId, null)}
          onError={onError}
        />
      </div>
    );
  }

  if (queueLoading && !queue) {
    return (
      <div style={{ display: "flex", flexDirection: "column", flex: 1, minHeight: 0 }}>
        <InboxStrip subjects={subjects} onAsk={onAsk} />
        {adherenceBand}
        <EmptyPlaceholder title="Loading today's queue" />
      </div>
    );
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", flex: 1, minHeight: 0 }}>
      <InboxStrip subjects={subjects} onAsk={onAsk} />
      {adherenceBand}
      {suggestionCard}
      {/* F7 welcome-back diff (§4.4): survival-first, BEFORE the hero. */}
      {reentry && !planEnabled ? <ReentryPanel summary={reentry} refreshers={reentryRefreshers(reentry, queue)} /> : null}
      {planEnabled ? (
        <div style={{ margin: "0 18px 8px", fontSize: 12, color: COLOR.textDim, fontFamily: FONT_MONO }}>
          the full list · opening an item adds it to today's plan as your pick ·{" "}
          <button type="button" onClick={() => setShowFullList(false)} style={{ ...stripActionStyle, color: COLOR.amberLink }}>
            back to the plan (p)
          </button>
        </div>
      ) : null}

      <TodayHero
        session={session}
        now={now}
        dueCount={dueCount}
        probeCount={probeCount}
        laterCount={laterCount}
        narrative={sessionNarrative}
        overconfidence={overconfidence}
        onProbe={startOverconfidenceProbe}
        queueReady={Boolean(queue?.totalItems)}
        gradingReady={gradingReady}
        gradingProvider={gradingProvider}
        ending={ending}
        onFinish={finishSession}
      />

      {goals != null ? (
        activeGoals.length > 0 ? (
          <GoalBanner
            goals={activeGoals}
            onError={onError}
            onPracticeAtRisk={practiceAtRisk}
            onTakeExam={onTakeExam}
            onNewGoal={() => setWizardOpen(true)}
            onGoalChanged={refreshAfterGoalChange}
          />
        ) : !noGoalBannerDismissed ? (
          <NoGoalFallback
            pressure={decayPressure}
            onDismiss={onDismissNoGoalBanner ?? (() => undefined)}
            onSetGoal={() => setWizardOpen(true)}
            onReadFirst={() => {
              const first = items[0];
              if (first) onInspect(first.learningObjectId);
              else onError("Nothing to read yet — import a source first.");
            }}
            onDiagnostic={() => {
              const first = items.find((item) => !item.isProbe) ?? items[0];
              if (first) {
                api
                  .startOverconfidenceProbe(first.learningObjectId, null)
                  .then(() => refreshQueue({ force: true }))
                  .catch((error) => onError((error as Error).message));
              } else {
                onError("No learning objects to diagnose yet.");
              }
            }}
          />
        ) : null
      ) : null}

      {goalPopulation && !populationStripStale ? (
        <GoalPopulationStrip
          batch={goalPopulation}
          onDismiss={() => {
            setDismissedPopulationId(goalPopulation.id);
            setGoalPopulation(null);
          }}
          onShowQueue={() => {
            void refreshQueue({ force: true }).then(() => {
              document
                .getElementById("today-practice-queue")
                ?.scrollIntoView({ behavior: "smooth", block: "start" });
            });
          }}
        />
      ) : null}

      {reviewCandidate ? (
        <GoalReviewCard
          goal={reviewCandidate.goal}
          reason={reviewCandidate.reason}
          onKeep={(id) => setDismissedReview((prev) => new Set(prev).add(id))}
          onChanged={refreshAfterGoalChange}
          onError={onError}
        />
      ) : null}

      <div
        id="today-practice-queue"
        className={wizardOpen ? "modal-underlay-obscured" : undefined}
        style={{ flex: 1, display: "flex", minHeight: 0 }}
      >
        {/* Master list */}
        <div className="library-tree" style={{ flex: 1, overflowY: "auto", minHeight: 0 }}>
          {bannerOpen && followup ? (
            <SurpriseInsertionBanner
              followup={followup}
              onDismiss={() => setBannerOpen(false)}
              onOpen={(id) => {
                setFocusedId(id);
                openPractice(id, items.find((item) => item.practiceItemId === id)?.schedulerCandidateId);
              }}
              onInspect={onInspect}
            />
          ) : null}

          {queue?.sections.map((section) => (
            <QueueSectionGroup
              key={section.title}
              section={section}
              now={now}
              focusedId={focusedItem?.practiceItemId ?? null}
              hotkeyOf={(id) => HOTKEYS[flatIds.indexOf(id)] ?? "·"}
              onSelect={setFocusedId}
              onInspect={onInspect}
            />
          ))}

          {/* Cold checks the scheduler is holding back. They are not offered —
              they were removed before ranking — but a queue that silently drops
              a scheduled measurement is indistinguishable from one that lost
              it, so it says so, calmly, and says why. */}
          {queue?.deferredColdChecks?.length ? (
            <div
              style={{
                margin: "10px 24px 0",
                padding: "8px 12px",
                borderLeft: `2px solid ${COLOR.border}`,
                fontSize: 11,
                lineHeight: 1.7,
                color: COLOR.textFaint
              }}
            >
              {queue.deferredColdChecks.map((row) => (
                <div key={row.followupTaskId}>
                  unassisted check on{" "}
                  <span style={{ color: COLOR.textDim }}>
                    {row.learningObjectTitle ?? row.learningObjectId ?? "a repaired idea"}
                  </span>{" "}
                  waiting until {fmtDeferredUntil(row.deferredTo)} — recent tutor help covered this
                  answer.
                </div>
              ))}
            </div>
          ) : null}

          {queue && queue.totalItems === 0 ? (
            readerSeedingActive ? (
              <div style={{ padding: 30, fontSize: 13, lineHeight: 1.7 }}>
                <div style={{ color: COLOR.text }}>Your study map is ready.</div>
                <div style={{ color: COLOR.textDim, marginTop: 6 }}>
                  Start reading — practice builds itself as you complete sections.
                </div>
                {onGotoReader ? (
                  <button
                    type="button"
                    onClick={onGotoReader}
                    style={{
                      marginTop: 14,
                      padding: "8px 16px",
                      border: `1px solid ${COLOR.amber}`,
                      background: "#241d12",
                      color: COLOR.amber,
                      fontFamily: FONT_MONO,
                      fontSize: 12,
                      cursor: "pointer"
                    }}
                  >
                    open the reader →
                  </button>
                ) : null}
              </div>
            ) : (
              <div style={{ padding: 30, color: COLOR.textFaint, fontSize: 13 }}>No scheduled items.</div>
            )
          ) : null}

          <QuestionQueuePanel
            onContinueDialogue={onAsk}
            onOpenPrimedPractice={onOpenPrimedPractice}
            onError={onError}
          />

          <QueueRankingStrip algorithmVersion={algorithmVersion} />
        </div>

        {/* Detail pane */}
        <div
          className="ll-scroll"
          style={{
            width: 380,
            flexShrink: 0,
            borderLeft: `1px solid ${COLOR.border}`,
            background: COLOR.bg,
            overflowY: "auto"
          }}
        >
          <QueueDetail
            item={focusedItem}
            detail={detail}
            sessionId={session?.sessionId ?? null}
            visitId={visitIdRef.current}
            producerVersion={algorithmVersion}
            onPractice={() => focusedItem && openPractice(focusedItem.practiceItemId, focusedItem.schedulerCandidateId)}
            onWriteCard={() => setWriteCardOpen(true)}
            onInspect={onInspect}
            onOpenFacet={setEvidenceFacetId}
            onError={onError}
          />
        </div>
      </div>

      <KeyBar
        keys={[
          { key: "j/k", label: "Move" },
          { key: "enter", label: "Practice" },
          { key: "1-9", label: "Quick open" },
          { key: "w", label: "Write a card" },
          { key: "e", label: "End session" },
          { key: "r", label: "Refresh" }
        ]}
        right={{ key: "^p", label: "palette" }}
      />

      {wizardOpen ? (
        <GoalWizard onClose={() => setWizardOpen(false)} onCreated={refreshAfterGoalChange} onError={onError} />
      ) : null}

      {writeCardOpen ? (
        <WriteCardDialog
          defaultLearningObjectId={focusedItem?.learningObjectId ?? null}
          defaultLearningObjectTitle={focusedItem?.learningObjectTitle ?? null}
          onClose={() => setWriteCardOpen(false)}
          onCreated={() => void refreshQueue({ force: true })}
        />
      ) : null}

      {evidenceFacetId ? (
        <FacetEvidenceDrawer
          facetId={evidenceFacetId}
          onClose={() => setEvidenceFacetId(null)}
          onInspect={(entityId) => {
            setEvidenceFacetId(null);
            onInspect(entityId);
          }}
        />
      ) : null}
    </div>
  );
}

function TodayHero({
  session: rawSession,
  now,
  dueCount,
  probeCount,
  laterCount,
  narrative,
  overconfidence,
  onProbe,
  queueReady,
  gradingReady,
  gradingProvider,
  ending,
  onFinish
}: {
  session: SessionSnapshot | null;
  now: Date;
  dueCount: number;
  probeCount: number;
  laterCount: number;
  narrative: string | null;
  overconfidence: OverconfidentFacetDto[];
  onProbe: (facet: OverconfidentFacetDto) => void;
  queueReady: boolean;
  gradingReady: boolean;
  gradingProvider: string;
  ending: boolean;
  onFinish: () => void;
}) {
  const remainingMinutes = remainingSessionMinutes(rawSession, now);
  const session = rawSession && remainingMinutes != null ? { ...rawSession, availableMinutes: remainingMinutes } : rawSession;
  const stats: Array<{ label: string; val: string | number; color: string }> = [
    { label: "DUE", val: dueCount, color: COLOR.amber },
    { label: "PROBE", val: probeCount, color: COLOR.pink },
    { label: "LATER", val: laterCount, color: COLOR.textDim },
    { label: "BUDGET", val: session?.availableMinutes ? `${session.availableMinutes}m` : "—", color: COLOR.green }
  ];
  const sep = <span style={{ color: COLOR.textFaint, margin: "0 8px" }}>·</span>;
  const Stat = ({ value, label, color }: { value: string | number; label: string; color: string }) => (
    <span style={{ whiteSpace: "nowrap" }}>
      <span style={{ color, fontWeight: 600 }}>{value}</span> <span style={{ color: COLOR.textDim }}>{label}</span>
    </span>
  );

  return (
    <div
      style={{
        padding: "24px 32px 22px",
        background: COLOR.bg,
        borderBottom: `1px solid ${COLOR.border}`,
        display: "flex",
        gap: 32,
        alignItems: "flex-end",
        flexShrink: 0
      }}
    >
      <div style={{ flex: 1, minWidth: 0 }}>
        <div
          style={{
            fontSize: 13,
            color: COLOR.textFaint,
            display: "flex",
            flexWrap: "wrap",
            alignItems: "baseline",
            rowGap: 4
          }}
        >
          <span style={{ textTransform: "uppercase", letterSpacing: "0.18em", color: COLOR.textFaint, fontSize: 11 }}>
            today · session {session ? formatSessionNumber(session.sessionId) : "none"} · {formatHeroTime(now)}
          </span>
          {sep}
          <Stat value={`${dueCount} ${dueCount === 1 ? "item" : "items"}`} label="due" color={COLOR.amber} />
          {sep}
          <Stat value={probeCount} label="probe" color={COLOR.pink} />
          {sep}
          <Stat value={session?.availableMinutes ? `${session.availableMinutes} min` : "—"} label="budget" color={COLOR.green} />
        </div>

        {narrative && (
          <div style={{ marginTop: 10, fontSize: 13, color: COLOR.amber }}>{narrative}</div>
        )}

        <OverconfidenceList facets={overconfidence} onProbe={onProbe} />

        <div style={{ marginTop: 12, fontSize: 13, color: COLOR.textDim, lineHeight: 1.65 }}>
          vault <span style={{ color: COLOR.green }}>● healthy</span>
          {"  ·  "}
          ai:{gradingProvider}{" "}
          <span style={{ color: gradingReady ? COLOR.green : COLOR.red }}>● {gradingReady ? "ready" : "down"}</span>
          {"  ·  "}
          queue{" "}
          <span style={{ color: queueReady ? COLOR.green : COLOR.textFaint }}>● {queueReady ? "ready" : "empty"}</span>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, auto)", border: `1px solid ${COLOR.border}`, flexShrink: 0 }}>
        {stats.map((s, i) => (
          <div
            key={s.label}
            style={{
              padding: "10px 16px",
              borderRight: i < stats.length - 1 ? `1px solid ${COLOR.border}` : "none",
              minWidth: 78,
              textAlign: "right",
              background: COLOR.bgElev
            }}
          >
            <div style={{ fontSize: 10, color: COLOR.textFaint, letterSpacing: "0.14em" }}>{s.label}</div>
            <div style={{ fontSize: 20, color: s.color, fontFamily: FONT_MONO, marginTop: 3, lineHeight: 1.1 }}>{s.val}</div>
          </div>
        ))}
      </div>

      {session ? (
        <button
          type="button"
          onClick={onFinish}
          disabled={ending}
          style={{
            alignSelf: "flex-end",
            padding: "8px 14px",
            border: `1px solid ${COLOR.borderStrong}`,
            background: "transparent",
            color: COLOR.textDim,
            fontFamily: FONT_MONO,
            fontSize: 12,
            cursor: ending ? "default" : "pointer",
            whiteSpace: "nowrap"
          }}
        >
          {ending ? "ending…" : "finish session"}
        </button>
      ) : null}
    </div>
  );
}

function QueueSectionGroup({
  section,
  now,
  focusedId,
  hotkeyOf,
  onSelect,
  onInspect
}: {
  section: QueueSection;
  now: Date;
  focusedId: string | null;
  hotkeyOf: (id: string) => string;
  onSelect: (id: string) => void;
  onInspect: (id: string) => void;
}) {
  const isProbe = /probe/i.test(section.title);
  const isDue = /due|now|overdue/i.test(section.title);
  const color = isProbe ? COLOR.pink : isDue ? COLOR.amber : COLOR.textDim;
  const mark = isProbe ? "◆" : "▸";

  return (
    <div>
      <div style={{ padding: "20px 24px 10px", display: "flex", alignItems: "center", gap: 12 }}>
        <span style={{ color, fontFamily: FONT_MONO, fontSize: 12 }}>{mark}</span>
        <span style={{ color, fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.18em" }}>
          {section.title}
        </span>
        <span style={{ fontFamily: FONT_MONO, fontSize: 10, color: COLOR.textFaint, padding: "1px 7px", border: `1px solid ${COLOR.border}` }}>
          {String(section.items.length).padStart(2, "0")}
        </span>
        <span style={{ flex: 1, height: 1, background: COLOR.border, opacity: 0.6 }} />
      </div>
      {section.items.map((item) => (
        <QueueRow
          key={item.practiceItemId}
          item={item}
          now={now}
          focused={focusedId === item.practiceItemId}
          hotkey={hotkeyOf(item.practiceItemId)}
          onSelect={() => onSelect(item.practiceItemId)}
          onInspect={onInspect}
        />
      ))}
    </div>
  );
}

function QueueRow({
  item,
  now,
  focused,
  hotkey,
  onSelect,
  onInspect
}: {
  item: ScheduledItemDto;
  now: Date;
  focused: boolean;
  hotkey: string;
  onSelect: () => void;
  onInspect: (id: string) => void;
}) {
  const dueOffset = relativeDue(item, now);
  const overdue = dueOffset.includes("ago");
  const mastery = item.mastery;
  const borderLeft = focused || item.isFollowup ? COLOR.amber : item.isProbe ? COLOR.pink : "transparent";

  return (
    <div
      onClick={onSelect}
      style={{
        padding: "14px 24px",
        background: focused ? COLOR.bgElev : "transparent",
        borderLeft: `3px solid ${borderLeft}`,
        cursor: "pointer",
        display: "grid",
        gridTemplateColumns: "34px minmax(0, 1fr) 200px 130px",
        gap: 18,
        alignItems: "center",
        transition: "background 100ms ease"
      }}
    >
      <span
        style={{
          color: focused ? COLOR.amber : COLOR.textFaint,
          fontFamily: FONT_MONO,
          fontSize: 12,
          fontWeight: 700,
          textAlign: "center",
          padding: "4px 0",
          border: `1px solid ${focused ? COLOR.amber : COLOR.borderStrong}`,
          background: focused ? "#241d12" : "transparent"
        }}
      >
        {hotkey}
      </span>

      <div style={{ minWidth: 0 }}>
        <div
          style={{
            fontSize: 14,
            color: COLOR.text,
            fontWeight: 600,
            display: "flex",
            alignItems: "center",
            gap: 8,
            flexWrap: "wrap",
            rowGap: 4,
            lineHeight: 1.35
          }}
        >
          <span style={{ overflowWrap: "anywhere" }}>{item.learningObjectTitle}</span>
          {item.isProbe ? <Pill color="pink">probe</Pill> : null}
          {item.isFollowup ? <Pill color="amber">intervention</Pill> : null}
        </div>
        
        <div style={{ marginTop: 3, display: "flex", alignItems: "center", gap: 8 }}>
          <EntityLink id={item.practiceItemId} onInspect={onInspect} style={{ textDecorationColor: COLOR.textFaint }}>
            <Meta style={{ fontSize: 11 }}>{item.practiceItemId}</Meta>
          </EntityLink>
          <Faint>·</Faint>
          <Pill color={modePillColor(item.practiceMode)}>{item.practiceMode}</Pill>
        </div>
      </div>

      <span style={{ display: "inline-flex", gap: 10, alignItems: "center", fontSize: 12 }}>
        <Faint style={{ fontSize: 10, letterSpacing: "0.1em", textTransform: "uppercase" }}>mastery estimate</Faint>
        {mastery == null ? (
          <Faint>—</Faint>
        ) : (
          <>
            <BlockBar value={mastery} width={10} color={masteryColor(mastery)} />
            <span style={{ fontFamily: FONT_MONO, color: COLOR.text }}>{mastery.toFixed(2)}</span>
          </>
        )}
      </span>

      <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", gap: 3 }}>
        <div style={{ fontFamily: FONT_MONO, fontSize: 13, color: overdue ? COLOR.amber : item.isProbe ? COLOR.pink : COLOR.text }}>
          {dueOffset}
        </div>
        <span style={{ fontSize: 10, color: COLOR.textFaint, letterSpacing: "0.08em", textTransform: "uppercase" }}>
          {overdue ? "overdue" : item.isProbe ? "probe" : "scheduled"}
        </span>
      </div>
    </div>
  );
}

function SurpriseInsertionBanner({
  followup,
  onDismiss,
  onOpen,
  onInspect
}: {
  followup: ScheduledItemDto;
  onDismiss: () => void;
  onOpen: (id: string) => void;
  onInspect: (id: string) => void;
}) {
  // A certification cold probe is a validity check on something the system
  // already claimed — the opposite errand from a repair retry. Same banner,
  // honest copy: don't tell the learner they tripped an intervention gate when
  // what actually happened is we came back to audit a certification.
  const coldProbe = followup.followupKind === "certification_cold_probe";
  // A repair cold retry is the delayed unassisted measurement of an earlier
  // repair — not a diagnostic insertion, and calling it one hid the one rule
  // that matters here: hints or a primed open void the retry. What it does NOT
  // say is which repair it verifies: the check measures unaided retrieval, and
  // naming the episode here would hand the learner the very material under
  // test. That belongs after the attempt, on the feedback banner.
  const coldRetry = followup.followupKind === "cold_retry";
  const heading = coldProbe
    ? "validity check - held-out cold probe inserted"
    : coldRetry
      ? "unassisted check - answer this one cold"
      : "intervention gate - diagnostic follow-up inserted";
  const noun = coldProbe ? "cold probe" : coldRetry ? "unassisted check" : "follow-up";
  return (
    <div
      style={{
        margin: "18px 24px 0",
        padding: "14px 18px",
        border: `1px solid ${COLOR.borderStrong}`,
        borderLeft: `3px solid ${COLOR.amber}`,
        background: "#231a0e",
        display: "flex",
        alignItems: "flex-start",
        gap: 16
      }}
    >
      <div
        style={{
          width: 36,
          height: 36,
          flexShrink: 0,
          border: `1px solid ${COLOR.amber}`,
          background: "#0a0a0a",
          color: COLOR.amber,
          fontFamily: FONT_MONO,
          fontSize: 14,
          fontWeight: 700,
          display: "flex",
          alignItems: "center",
          justifyContent: "center"
        }}
      >
        +1
      </div>
      <div style={{ flex: 1, minWidth: 0 }}>
        <div style={{ fontSize: 11, color: COLOR.amber, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.14em" }}>
          {heading}
        </div>
        <div style={{ marginTop: 6, fontSize: 13, color: COLOR.text, lineHeight: 1.55 }}>
          {coldProbe ? (
            <>
              A held-out check on{" "}
              <EntityLink id={followup.practiceItemId} onInspect={onInspect}>
                {followup.learningObjectTitle}
              </EntityLink>
              , a skill you certified — no prep, that&apos;s the point. It is here to test the
              claim, not to repair it.
            </>
          ) : coldRetry ? (
            <>
              An unassisted check on{" "}
              <EntityLink id={followup.practiceItemId} onInspect={onInspect}>
                {followup.learningObjectTitle}
              </EntityLink>
              . Answer it cold:{" "}
              <span style={{ color: COLOR.amber }}>using a hint (or opening it primed) voids the measurement</span>{" "}
              and the attempt will be rejected, because only an unassisted answer earns Demonstrated
              credit. What it confirms is reported once you have answered.
            </>
          ) : (
            <>
              A diagnostic follow-up on{" "}
              <EntityLink id={followup.practiceItemId} onInspect={onInspect}>
                {followup.learningObjectTitle}
              </EntityLink>{" "}
              was queued after the latest attempt crossed an intervention trigger.
            </>
          )}
        </div>
        <div style={{ marginTop: 10, display: "flex", gap: 16, flexWrap: "wrap", fontSize: 11, alignItems: "center" }}>
          <span>
            <Faint>{noun}</Faint> <Meta>{followup.practiceItemId}</Meta>
          </span>
          <span style={{ flex: 1 }} />
          <span
            onClick={() => onOpen(followup.practiceItemId)}
            style={{
              padding: "5px 14px",
              border: `1px solid ${COLOR.amber}`,
              background: "#241d12",
              color: COLOR.amber,
              fontFamily: FONT_MONO,
              fontSize: 11,
              fontWeight: 600,
              cursor: "pointer"
            }}
          >
            open {noun} →
          </span>
        </div>
      </div>
      <span onClick={onDismiss} title="dismiss" style={{ color: COLOR.textFaint, cursor: "pointer", fontSize: 16, padding: "0 4px" }}>
        ×
      </span>
    </div>
  );
}

const WHY_ROWS: Array<{ key: keyof SchedulerComponents; label: string; color: string }> = [
  { key: "forgettingRisk", label: "forgetting_risk", color: COLOR.amber },
  { key: "goalFrontier", label: "goal_frontier", color: COLOR.green },
  { key: "recentError", label: "recent_error", color: COLOR.red },
  { key: "probeEig", label: "probe_eig", color: COLOR.pink }
];

function WhyRow({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div style={{ display: "grid", gridTemplateColumns: "130px 1fr 50px", gap: 10, alignItems: "center", padding: "4px 0", fontSize: 12 }}>
      <span style={{ color, fontFamily: FONT_MONO }}>{label}</span>
      <div style={{ height: 6, background: COLOR.bgInput, border: `1px solid ${COLOR.border}`, position: "relative" }}>
        <div style={{ position: "absolute", inset: 0, width: `${Math.min(100, value * 100)}%`, background: color }} />
      </div>
      <span style={{ fontFamily: FONT_MONO, color, textAlign: "right" }}>{value.toFixed(2)}</span>
    </div>
  );
}

function QueueDetail({
  item,
  detail,
  sessionId,
  visitId,
  producerVersion,
  onPractice,
  onWriteCard,
  onInspect,
  onOpenFacet,
  onError
}: {
  item: ScheduledItemDto | null;
  detail: PracticeItemDetail | null;
  sessionId: string | null;
  visitId: string | null;
  producerVersion: string;
  onPractice: () => void;
  onWriteCard: () => void;
  onInspect: (id: string) => void;
  onOpenFacet: (facetId: string) => void;
  onError: (message: string) => void;
}) {
  if (!item) {
    return (
      <div style={{ padding: 30, color: COLOR.textFaint, fontSize: 13, display: "flex", flexDirection: "column", gap: 14 }}>
        <span>no item selected</span>
        <span
          onClick={onWriteCard}
          style={{
            alignSelf: "flex-start",
            padding: "6px 14px",
            border: `1px solid ${COLOR.borderStrong}`,
            color: COLOR.textDim,
            fontSize: 12,
            cursor: "pointer"
          }}
        >
          write a card <Faint>w</Faint>
        </span>
      </div>
    );
  }
  const components = detail?.scheduler?.components ?? item.components;
  const variance = detail?.mastery?.variance ?? item.masteryVariance ?? 0.1;
  const mastery = detail?.mastery?.mean ?? item.mastery;

  return (
    <div className = "ll-scroll" style={{ padding: "20px 22px" }}>
      <div style={{ fontSize: 11, color: COLOR.textFaint, marginBottom: 4, fontFamily: FONT_MONO }}>
        <EntityLink id={item.practiceItemId} onInspect={onInspect}>
          {item.practiceItemId}
        </EntityLink>
      </div>
      <div style={{ fontSize: 17, fontWeight: 600, color: COLOR.text, lineHeight: 1.3 }}>{item.learningObjectTitle}</div>
      <div style={{ marginTop: 8, display: "flex", gap: 6, flexWrap: "wrap" }}>
        <Pill color={modePillColor(item.practiceMode)}>{item.practiceMode}</Pill>
        {item.isProbe ? <Pill color="pink">probe</Pill> : null}
        {item.subject ? <Pill color="slate">{item.subject}</Pill> : null}
      </div>

      <SectionHeader>Prompt</SectionHeader>
      <div style={{ padding: "12px 14px", background: COLOR.bgInput, border: `1px solid ${COLOR.border}`, fontSize: 13, lineHeight: 1.6, color: COLOR.text }}>
        {/* The shared presentation: the statement and, for a method item, the
            instruction rendered from its required method (never stored in the
            statement), exactly as the practice screen shows them. */}
        {detail ? (
          detail.presentation ? (
            <ItemPresentation presentation={detail.presentation} />
          ) : (
            <MarkdownMath value={detail.prompt} />
          )
        ) : (
          <Faint>loading…</Faint>
        )}
      </div>

      <div style={{ marginTop: 22, display: "flex", gap: 10, flexWrap: "wrap" }}>
        <span
          onClick={onPractice}
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 8,
            padding: "8px 16px",
            border: `1px solid ${COLOR.amber}`,
            background: "#241d12",
            color: COLOR.amber,
            fontSize: 13,
            fontWeight: 600,
            cursor: "pointer"
          }}
        >
          start practice
          <Faint style={{ color: COLOR.amber }}>↵</Faint>
        </span>
        <span
          onClick={onWriteCard}
          title="write your own card for this learning object — saved to your vault, no review step"
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 8,
            padding: "8px 16px",
            border: `1px solid ${COLOR.borderStrong}`,
            background: "transparent",
            color: COLOR.textDim,
            fontSize: 13,
            cursor: "pointer"
          }}
        >
          write a card
          <Faint>w</Faint>
        </span>
      </div>

      <SectionHeader>Mastery estimate</SectionHeader>
      <div style={{ display: "flex", alignItems: "center", gap: 12, fontSize: 12 }}>
        {mastery == null ? (
          <Faint>no evidence yet</Faint>
        ) : (
          <>
            <BlockBar value={mastery} width={14} color={masteryColor(mastery)} />
            <span style={{ fontFamily: FONT_MONO, color: COLOR.text }}>{mastery.toFixed(2)}</span>
            <Faint>±{Math.sqrt(variance).toFixed(2)}</Faint>
          </>
        )}
        <span style={{ flex: 1 }} />
        {detail?.difficulty != null ? (
          <>
            <Faint>difficulty</Faint>
            <Dim style={{ fontFamily: FONT_MONO }}>{detail.difficulty.toFixed(2)}</Dim>
          </>
        ) : null}
      </div>

      {/* F5 reason column as a schedule_choice policy claim (§4.3). Affordances
          only on the focused/expanded row, keeping the queue itself light. */}
      {item.dominantReason ? (
        <>
          <SectionHeader>Scheduler choice</SectionHeader>
          <ClaimSurface
            key={`${item.practiceItemId}:${item.dominantReason}`}
            claim={scheduleChoiceClaim(item, producerVersion)}
            sessionId={sessionId}
            visitId={visitId}
            variant="detail-panel"
            onError={onError}
          />
        </>
      ) : null}

      <SectionHeader>Why this position</SectionHeader>
      {WHY_ROWS.map((row) => (
        <WhyRow key={row.key} label={row.label} value={components[row.key] ?? 0} color={row.color} />
      ))}
      <div style={{ marginTop: 8, fontSize: 11, color: COLOR.textFaint }}>
        <Faint>priority</Faint> <Dim style={{ fontFamily: FONT_MONO }}>{item.priority.toFixed(3)}</Dim>
        <span style={{ margin: "0 10px" }}>·</span>
        <Faint>full breakdown</Faint>{" "}
        <EntityLink id={item.practiceItemId} onInspect={onInspect}>
          <span style={{ color: COLOR.amberLink, textDecoration: "underline", textUnderlineOffset: 2 }}>show</span>
        </EntityLink>
        {detail?.hints?.length ? (
          <>
            <span style={{ margin: "0 10px" }}>·</span>
            <Faint>{detail.hints.length} hints available</Faint>
          </>
        ) : null}
      </div>

      {detail?.evidenceFacets?.length ? (
        <>
          <SectionHeader>Evidence facets</SectionHeader>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
            {detail.evidenceFacets.map((facet) => (
              <button
                key={facet}
                type="button"
                onClick={() => onOpenFacet(facet)}
                title={`learnloop show ${facet}`}
                aria-label={`Open evidence receipt for ${facet}`}
                style={evidenceFacetButtonStyle}
              >
                <Pill color="cyan" style={{ cursor: "pointer" }}>↗ {facet}</Pill>
              </button>
            ))}
          </div>
        </>
      ) : null}




    </div>
  );
}

const evidenceFacetButtonStyle: CSSProperties = {
  padding: 0,
  border: 0,
  background: "transparent",
  cursor: "pointer"
};

function QueueRankingStrip({ algorithmVersion }: { algorithmVersion: string }) {
  return (
    <div style={{ margin: "28px 24px", padding: "14px 18px", border: `1px dashed ${COLOR.border}`, fontSize: 12, color: COLOR.textDim, lineHeight: 1.7 }}>
      <span style={{ color: COLOR.amber, fontSize: 10, textTransform: "uppercase", letterSpacing: "0.14em", fontWeight: 700 }}>
        queue ranking · priority = Σ wᵢ · componentᵢ
      </span>
      <div style={{ marginTop: 8, fontFamily: FONT_MONO }}>
        forgetting_risk × 1.00 {"  +  "}goal_frontier × 0.25 {"  +  "}recent_error × 0.50 {"  +  "}probe_eig × 0.25
      </div>
      <div style={{ marginTop: 6 }}>
        <Faint>algorithm</Faint> <Dim>{algorithmVersion}</Dim>
        <span style={{ margin: "0 10px" }}>·</span>
        <Faint>focus a row to see its per-component breakdown</Faint>
      </div>
    </div>
  );
}

// F5: build a schedule_choice policy claim for a queue item (§2.1, §4.3). The
// claim_ref is the structured item identity; claim_version keys on the reason so
// a materially changed reason re-presents (§2.2). producer_version stamps the
// selection policy that produced the reason.
function scheduleChoiceClaim(item: ScheduledItemDto, producerVersion: string): ClaimCandidateDto {
  return {
    claimClass: "policy",
    claimType: "schedule_choice",
    claimRef: { practiceItemId: item.practiceItemId, learningObjectId: item.learningObjectId },
    claimVersion: `reason:${item.dominantReason ?? ""}`,
    producerVersion,
    surface: "today",
    temperature: "cold",
    claimText: `Chosen next because ${item.dominantReason}`,
    provenance: item.practiceItemId
  };
}

// F5 overconfidence list (§4.3): compact expandable list anchored on the session
// narrative. One tap starts a probe (origin='overconfidence_list').
function OverconfidenceList({
  facets,
  onProbe
}: {
  facets: OverconfidentFacetDto[];
  onProbe: (facet: OverconfidentFacetDto) => void;
}) {
  const [open, setOpen] = useState(false);
  const [started, setStarted] = useState<Set<string>>(() => new Set());
  if (facets.length === 0) return null;
  return (
    <div style={{ marginTop: 8, fontSize: 12 }}>
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        style={{
          background: "transparent",
          border: "none",
          padding: 0,
          color: COLOR.pink,
          cursor: "pointer",
          fontFamily: FONT_MONO,
          fontSize: 12
        }}
        aria-expanded={open}
      >
        {open ? "▾" : "▸"} {facets.length} facet{facets.length === 1 ? "" : "s"} you may be overconfident about
      </button>
      {open ? (
        <div style={{ marginTop: 6, display: "flex", flexDirection: "column", gap: 4 }}>
          {facets.map((facet) => {
            const key = `${facet.learningObjectId}:${facet.facetId}`;
            const done = started.has(key);
            return (
              <div key={key} style={{ display: "flex", alignItems: "center", gap: 10 }}>
                <span style={{ color: COLOR.text }}>{facet.facetId.replace(/^facet_/, "")}</span>
                <Faint style={{ fontSize: 11 }}>ready {facet.ready.toFixed(2)} · not demonstrated</Faint>
                <span style={{ flex: 1 }} />
                <button
                  type="button"
                  disabled={done}
                  onClick={() => { onProbe(facet); setStarted((prev) => new Set(prev).add(key)); }}
                  className="queue-row"
                  style={{ fontSize: 11 }}
                >
                  {done ? "probe queued" : "probe this"}
                </button>
              </div>
            );
          })}
        </div>
      ) : null}
    </div>
  );
}

// F7 welcome-back diff (§4.4): survival-first ordering. Never leads with losses;
// never mentions the streak.
function ReentryPanel({ summary, refreshers }: { summary: ReentrySummaryDto; refreshers: number }) {
  const named = summary.slippedTop.map((f) => f.facetId.replace(/^facet_/, "")).join(", ");
  const sessionLine = reentryRefresherLine(refreshers);
  return (
    <div
      style={{
        margin: "16px 24px 0",
        padding: "14px 18px",
        border: `1px solid ${COLOR.borderStrong}`,
        borderLeft: `3px solid ${COLOR.green}`,
        background: COLOR.bgElev
      }}
    >
      <div style={{ fontSize: 11, color: COLOR.green, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.14em" }}>
        welcome back — {summary.gapDays} days away
      </div>
      <div style={{ marginTop: 8, fontSize: 13, color: COLOR.text, lineHeight: 1.6 }}>
        <span style={{ color: COLOR.green }}>Still solid: {summary.solidCount} facets.</span>{" "}
        {summary.slippedCount > 0 ? (
          <>
            Slipped below target while you were away: {summary.slippedCount}
            {named ? <Faint> — {named}</Faint> : null}.{" "}
          </>
        ) : null}
        {sessionLine ? <span style={{ color: COLOR.amber }}>{sessionLine}</span> : null}
      </div>
    </div>
  );
}

// F7 no-goal / fresh-vault fallback (§4.5). With FSRS history: the decay-pressure
// list fills the hero slot. Fresh vault (no history): three real actions.
function NoGoalFallback({
  pressure,
  onDismiss,
  onSetGoal,
  onReadFirst,
  onDiagnostic
}: {
  pressure: DecayPressureDto | null;
  onDismiss: () => void;
  onSetGoal: () => void;
  onReadFirst: () => void;
  onDiagnostic: () => void;
}) {
  const action = (label: string, onClick: () => void) => (
    <span
      onClick={onClick}
      style={{
        padding: "6px 14px",
        border: `1px solid ${COLOR.amber}`,
        background: "#241d12",
        color: COLOR.amber,
        fontFamily: FONT_MONO,
        fontSize: 12,
        cursor: "pointer"
      }}
    >
      {label}
    </span>
  );
  const dismiss = (
    <button type="button" onClick={onDismiss} title="dismiss" aria-label="Dismiss no active goal banner" style={dismissBannerButtonStyle}>
      ×
    </button>
  );

  if (pressure && pressure.hasHistory && pressure.facets.length > 0) {
    return (
      <div style={{ margin: "16px 24px 0", padding: "14px 18px", border: `1px solid ${COLOR.border}` }}>
        <div style={{ display: "flex", alignItems: "flex-start", gap: 12 }}>
          <div style={{ fontSize: 11, color: COLOR.amber, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.14em", flex: 1 }}>
            decay pressure — no active goal
          </div>
          {dismiss}
        </div>
        <div style={{ marginTop: 4, fontSize: 11, color: COLOR.textFaint }}>
          facets crossing the recall target soonest
          {pressure.heldFlatCount > 0 ? ` · ${pressure.heldFlatCount} held flat (not enough history)` : ""}
        </div>
        <div style={{ marginTop: 10, display: "flex", flexDirection: "column", gap: 5 }}>
          {pressure.facets.slice(0, 8).map((facet) => (
            <div key={`${facet.learningObjectId}:${facet.facetId}`} style={{ display: "grid", gridTemplateColumns: "1fr 130px", gap: 12, fontSize: 12, alignItems: "baseline" }}>
              <span style={{ color: COLOR.text, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                {facet.facetId.replace(/^facet_/, "")} <Faint style={{ fontSize: 11 }}>· {facet.learningObjectTitle}</Faint>
              </span>
              <span style={{ fontFamily: FONT_MONO, color: COLOR.amber, textAlign: "right" }}>
                {facet.crossesInDays == null
                  ? "stable"
                  : facet.crossesInDays === 0
                    ? "below target"
                    : `crosses in ~${facet.crossesInDays}d`}
              </span>
            </div>
          ))}
        </div>
        <div style={{ marginTop: 12 }}>{action("set a goal ↵", onSetGoal)}</div>
      </div>
    );
  }

  // Fresh vault: no goal, no history.
  return (
    <div style={{ margin: "16px 24px 0", padding: "14px 18px", border: `1px dashed ${COLOR.border}` }}>
      <div style={{ display: "flex", alignItems: "flex-start", gap: 12 }}>
        <div style={{ fontSize: 13, color: COLOR.textDim, lineHeight: 1.6, flex: 1 }}>
          No goal yet, and not enough practice history to project decay. Start here:
        </div>
        {dismiss}
      </div>
      <div style={{ marginTop: 12, display: "flex", gap: 10, flexWrap: "wrap" }}>
        {action("read first", onReadFirst)}
        {action("set a goal", onSetGoal)}
        {action("run a short diagnostic", onDiagnostic)}
      </div>
    </div>
  );
}

const dismissBannerButtonStyle: CSSProperties = {
  border: 0,
  background: "transparent",
  color: COLOR.textFaint,
  padding: "0 4px",
  fontFamily: FONT_MONO,
  fontSize: 16,
  lineHeight: 1,
  cursor: "pointer"
};

function unique(values: string[]): string[] {
  return Array.from(new Set(values.filter(Boolean)));
}

function queueItems(snapshot: QueueSnapshot | null): ScheduledItemDto[] {
  return snapshot?.sections.flatMap((section) => section.items) ?? [];
}

function firstGoalFrontierItem(snapshot: QueueSnapshot | null): ScheduledItemDto | null {
  return queueItems(snapshot).find((item) => (item.components.goalFrontier ?? 0) > 0) ?? null;
}

function useNowMinute(): Date {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const id = window.setInterval(() => setNow(new Date()), 60_000);
    return () => window.clearInterval(id);
  }, []);
  return now;
}

function remainingSessionMinutes(session: SessionSnapshot | null, now: Date): number | null {
  if (!session?.availableMinutes) return null;
  const startedAt = new Date(session.startedAt).getTime();
  if (Number.isNaN(startedAt)) return session.availableMinutes;
  const elapsedMinutes = Math.max(0, Math.floor((now.getTime() - startedAt) / 60_000));
  return Math.max(0, session.availableMinutes - elapsedMinutes);
}

function formatHeroTime(date: Date): string {
  return new Intl.DateTimeFormat(undefined, { weekday: "short", hour: "2-digit", minute: "2-digit" }).format(date);
}

function formatSessionNumber(sessionId: string): string {
  const matches = sessionId.match(/\d+/g);
  const digits = matches ? matches[matches.length - 1] : undefined;
  return digits ? digits.padStart(3, "0") : sessionId.slice(0, 6);
}

// Relative due offset ("3h ago" / "in 2h" / "now") from the item's dueAt; falls
// back to the scheduler's coarse dueStatus when no timestamp is available.
function relativeDue(item: ScheduledItemDto, now: Date): string {
  if (item.isProbe && !item.dueAt) return "probe";
  if (!item.dueAt) return item.dueStatus ?? "—";
  const due = new Date(item.dueAt).getTime();
  if (Number.isNaN(due)) return item.dueStatus ?? "—";
  const diffMs = due - now.getTime();
  const past = diffMs < 0;
  const minutes = Math.round(Math.abs(diffMs) / 60_000);
  const span =
    minutes < 1
      ? "now"
      : minutes < 60
        ? `${minutes}m`
        : minutes < 60 * 24
          ? `${Math.round(minutes / 60)}h`
          : `${Math.round(minutes / (60 * 24))}d`;
  if (span === "now") return "now";
  return past ? `${span} ago` : `in ${span}`;
}
