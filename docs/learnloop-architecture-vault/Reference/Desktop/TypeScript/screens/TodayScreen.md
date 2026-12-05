---
title: "Desktop module · src/screens/TodayScreen.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.TodayScreen"
language: "TypeScript"
area: "TypeScript/screens"
source_path: "apps/learnloop-tauri/src/screens/TodayScreen.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/TodayScreen.tsx"
activation_kind: "entry-reachable build graph"
activation_evidence: "A static TypeScript import path reaches this file from the Vite entry src/main.tsx."
generated: true
generated_at: "2026-08-18"
tags:
  - "learnloop/docs"
  - "learnloop/reference/module"
  - "learnloop/desktop"
  - "learnloop/desktop/typescript"
  - "refactor/active"
---

# `src/screens/TodayScreen.tsx`

Area: [[Reference/Desktop/TypeScript/screens/_area|TypeScript/screens]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `TodayScreen` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/TodayScreen.tsx](../../../../../../apps/learnloop-tauri/src/screens/TodayScreen.tsx) |
| Source lines | 2081 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/_area|TypeScript/screens]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/TodayScreen|src/screens/TodayScreen.tsx]]

## Public API

- `export function TodayScreen(` — function, line 140

## Internal implementation anchors

- `const HOTKEYS = "123456789abcdef"` — const, line 51
- `function fmtDeferredUntil(iso: string): string` — function, line 55
- `function masteryColor(mastery: number): string` — function, line 63
- `function GoalPopulationStrip(` — function, line 67
- `const job = batch.jobs[0]` — const, line 76
- `const active = batch.status === "queued" || batch.status === "running"` — const, line 77
- `const completed = batch.status === "completed"` — const, line 78
- `const failed = batch.status === "failed" || batch.status === "blocked"` — const, line 79
- `const rawCount = job?.result?.appliedCount ?? job?.result?.applied_count` — const, line 80
- `const appliedCount = typeof rawCount === "number" ? rawCount : null` — const, line 81
- `const message = active ? job?.message || "Generating practice for your goal" : completed ? appliedCount === 0 ? "Your goal already has enough practice." : `$` — const, line 82
- `const tone = completed ? COLOR.green : failed ? COLOR.red : COLOR.cyan` — const, line 89
- `const stripActionStyle: CSSProperties =` — const, line 130
- `const queueInput = useMemo( ()` — const, line 206
- `const planQuery = useDailyPlan(session?.sessionId ?? null)` — const, line 214
- `const planData: DailyPlanDto | null = planQuery.data ?? null` — const, line 215
- `const planKnown = planQuery.data !== undefined || planQuery.error !== null` — const, line 216
- `const planEnabled = planData?.enabled === true && planData.plan !== null` — const, line 217
- `const planView = planEnabled && !showFullList` — const, line 219
- `const planDeciding = planView && planData?.plan?.deciding === true` — const, line 224
- `const refetchPlan = planQuery.refetch` — const, line 225
- `let reads = 0` — let, line 228
- `const timer = window.setInterval(()` — const, line 229
- `const planWaitingUntil = planView ? planData?.plan?.waiting?.until ?? null : null` — const, line 241
- `const at = Date.parse(planWaitingUntil)` — const, line 244
- `const timer = window.setTimeout(()` — const, line 246
- `const headlineQuery = useCachedQuery<TodayHeadlineDto>( planEnabled ? ["get_today_headline"] : null, ()` — const, line 251
- `const queueQuery = useCachedQuery( planKnown && !planView ? ["get_today_queue", queueInput] : null, ()` — const, line 259
- `const queue: QueueSnapshot | null = ended ? null : queueQuery.data ?? null` — const, line 267
- `const queueLoading = !ended && (queueQuery.loading || !planKnown)` — const, line 268
- `const adherence = useAdherenceSurface(` — const, line 273
- `const goalsQuery = useCachedQuery(["goals_list"], ()` — const, line 276
- `const goals: GoalDto[] | null = goalsQuery.data?.goals ?? null` — const, line 277
- `const now = useNowMinute()` — const, line 286
- `const visitIdRef = useRef<string>(mintVisitId())` — const, line 289
- `const refetchGoals = goalsQuery.refetch` — const, line 291
- `const refreshGoals = useCallback(()` — const, line 292
- `const queueRefreshing = queueQuery.refreshing` — const, line 306
- `const ids = queueItems(queue).map((item)` — const, line 314
- `const activeGoals = useMemo(()` — const, line 319
- `const active = (goals ?? []).filter((g)` — const, line 320
- `const da = a.dueAt ? Date.parse(a.dueAt) : Infinity` — const, line 322
- `const db = b.dueAt ? Date.parse(b.dueAt) : Infinity` — const, line 323
- `const reviewCandidate = useMemo(():` — const, line 330
- `const duePassed = goal.dueAt != null && !Number.isNaN(Date.parse(goal.dueAt)) && Date.parse(goal.dueAt) < Date.now()` — const, line 333
- `const stale = Date.now() - Date.parse(goal.updatedAt) > 7 * 86_400_000` — const, line 334
- `const frontierClear = goal.report != null && goal.report.atRiskCount === 0 && goal.report.total > 0` — const, line 335
- `const items = useMemo(()` — const, line 343
- `const flatIds = useMemo(()` — const, line 344
- `const focusedItem = useMemo( ()` — const, line 345
- `const followup = useMemo(()` — const, line 349
- `const dueCount = useMemo( ()` — const, line 351
- `const probeCount = useMemo(()` — const, line 355
- `const laterCount = useMemo(()` — const, line 356
- `const primaryGoalId = activeGoals[0]?.id ?? null` — const, line 360
- `const goalReportQuery = useCachedQuery( primaryGoalId ? ["get_goal_report", primaryGoalId] : null, ()` — const, line 361
- `const nextGap = useMemo(()` — const, line 366
- `const readiness = goalReportQuery.data?.report.blueprintReadiness ??` — const, line 367
- `let worst:` — let, line 368
- `const b = lo.bottleneck` — const, line 370
- `const hasActiveGoal = activeGoals.length > 0` — const, line 381
- `const overconfidenceQuery = useCachedQuery( primaryGoalId ? ["get_overconfidence_list", primaryGoalId] : null, ()` — const, line 382
- `const overconfidence: OverconfidentFacetDto[] = overconfidenceQuery.data?.facets ?? []` — const, line 387
- `const reentryQuery = useCachedQuery( primaryGoalId ? ["get_reentry_summary", primaryGoalId] : null, ()` — const, line 388
- `const reentry: ReentrySummaryDto | null = reentryQuery.data?.summary.show ? reentryQuery.data.summary : null` — const, line 393
- `const decayQuery = useCachedQuery( !hasActiveGoal && goals != null ? ["get_decay_pressure", null] : null, ()` — const, line 397
- `const decayPressure: DecayPressureDto | null = hasActiveGoal ? null : decayQuery.data?.pressure ?? null` — const, line 402
- `const startOverconfidenceProbe = useCallback( (facet: OverconfidentFacetDto)` — const, line 404
- `const sessionNarrative = useMemo(()` — const, line 416
- `const followups = items.filter((item)` — const, line 417
- `const reps = Math.max(0, items.length - probeCount - followups)` — const, line 418
- `const parts: string[] = []` — const, line 420
- `const gap = nextGap ? ` — next gap: $` — const, line 425
- `const seenBatchStatusRef = useRef<Map<string, string> | null>(null)` — const, line 441
- `let cancelled = false` — let, line 443
- `const poll = async ()` — const, line 444
- `const previous = seenBatchStatusRef.current` — const, line 448
- `const next = new Map(batches.map((batch)` — const, line 449
- `const newlyCompleted = batches.some( (batch)` — const, line 451
- `const latestPopulation = batches.find( (batch)` — const, line 459
- `const interval = window.setInterval(()` — const, line 473
- `const populationStripStale = useMemo(()` — const, line 502
- `const running = goalPopulation.status === "queued" || goalPopulation.status === "running"` — const, line 504
- `const focusedPracticeItemId = focusedItem?.practiceItemId ?? null` — const, line 515
- `const detailQuery = useCachedQuery( focusedPracticeItemId && !ended ? ["open_queue_item", focusedPracticeItemId] : null, ()` — const, line 516
- `const detail: PracticeItemDetail | null = detailQuery.data ?? null` — const, line 521
- `const loadAdherenceWrapUp = adherence.loadWrapUp` — const, line 526
- `const finishSession = useCallback(async ()` — const, line 527
- `const summary = await api.endSession(session.sessionId)` — const, line 531
- `const openPractice = useCallback( (practiceItemId: string, schedulerCandidateId?: string | null)` — const, line 547
- `const budget = planData?.plan?.minutesBudget` — const, line 554
- `const result = await api.planLearnerPick(practiceItemId, started.sessionId, schedulerCandidateId ?? null)` — const, line 564
- `const step = result.step` — const, line 573
- `const onKey = (event: KeyboardEvent)` — const, line 587
- `const tag = (event.target as HTMLElement | null)?.tagName?.toLowerCase()` — const, line 592
- `const index = focusedItem ? flatIds.indexOf(focusedItem.practiceItemId) : -1` — const, line 601
- `const target = queueRefreshing ? undefined : flatIds[Number(event.key) - 1]` — const, line 612
- `async function refreshQueue(_options:` — function, line 636
- `function refreshAfterGoalChange()` — function, line 646
- `async function practiceAtRisk()` — function, line 651
- `let target = firstGoalFrontierItem(queue)` — let, line 652
- `async function runPlan<T>(work: ()` — function, line 665
- `async function continuePlan()` — function, line 678
- `const budget = planData?.plan?.minutesBudget` — const, line 683
- `const begun = await runPlan(async ()` — const, line 690
- `const started = await startSessionOrAsk(` — const, line 691
- `const first = await api.nextPlanItem(` — const, line 693
- `const result = await runPlan(()` — const, line 699
- `const action = planStepAction(result?.step,` — const, line 700
- `function afterSomethingElse(result: SomethingElseChosenDto)` — function, line 708
- `const entry = lessonEntryFor(result)` — const, line 709
- `const action = planStepAction(result.step,` — const, line 718
- `async function skipPlanItem(practiceItemId: string)` — function, line 725
- `async function skipPlanReading()` — function, line 729
- `async function setPlanMinutes(minutes: number)` — function, line 733
- `async function keepGoing()` — function, line 737
- `async function moreNew(confirm: boolean)` — function, line 742
- `const result = await runPlan(()` — const, line 743
- `async function donePlan()` — function, line 747
- `const planCompleted = Boolean(planView && planData?.plan && planData.plan.status !== "open")` — const, line 752
- `const openWrapUp = useCallback(async ()` — const, line 758
- `const handleStartIgnition = (step: IgnitionStepData)` — const, line 766
- `const wrapUpVisible = !wrapUpDismissed && (ended || wrapUpOpen || planCompleted) && adherence.wrapUpSummary !== null` — const, line 782
- `const showIgnitionCard = adherence.surface !== null && !ended && !wrapUpVisible && !planData?.plan?.waiting` — const, line 784
- `const adherenceBand = adherence.surface || wrapUpVisible ? ( <div data-testid="today-adherence-band" style=` — const, line 790
- `const suggestion = onStartLesson && algoConfig().lessonSuggestions ? <LessonSuggestionCard sessionId=` — const, line 859
- `const continueCard = onStartLesson && algoConfig().lessonGoals ? <ContinueLessonCard onStartLesson=` — const, line 863
- `const suggestionCard = continueCard ? <>` — const, line 866
- `const first = items[0]` — const, line 959
- `const first = items.find((item)` — const, line 964
- `function TodayHero(` — function, line 1169
- `const remainingMinutes = remainingSessionMinutes(rawSession, now)` — const, line 1198
- `const session = rawSession && remainingMinutes != null ?` — const, line 1199
- `const stats: Array<` — const, line 1200
- `const sep = <span style=` — const, line 1206
- `const Stat = (` — const, line 1207
- `function QueueSectionGroup(` — function, line 1306
- `const isProbe = /probe/i.test(section.title)` — const, line 1321
- `const isDue = /due|now|overdue/i.test(section.title)` — const, line 1322
- `const color = isProbe ? COLOR.pink : isDue ? COLOR.amber : COLOR.textDim` — const, line 1323
- `const mark = isProbe ? "◆" : "▸"` — const, line 1324
- `function QueueRow(` — function, line 1353
- `const dueOffset = relativeDue(item, now)` — const, line 1368
- `const overdue = dueOffset.includes("ago")` — const, line 1369
- `const mastery = item.mastery` — const, line 1370
- `const borderLeft = focused || item.isFollowup ? COLOR.amber : item.isProbe ? COLOR.pink : "transparent"` — const, line 1371
- `function SurpriseInsertionBanner(` — function, line 1455
- `const coldProbe = followup.followupKind === "certification_cold_probe"` — const, line 1470
- `const coldRetry = followup.followupKind === "cold_retry"` — const, line 1477
- `const heading = coldProbe ? "validity check - held-out cold probe inserted" : coldRetry ? "unassisted check - answer this one cold" : "intervention gate - diagnostic follow-up inserted"` — const, line 1478
- `const noun = coldProbe ? "cold probe" : coldRetry ? "unassisted check" : "follow-up"` — const, line 1483
- `const WHY_ROWS: Array<` — const, line 1579
- `function WhyRow(` — function, line 1586
- `function QueueDetail(` — function, line 1598
- `const components = detail?.scheduler?.components ?? item.components` — const, line 1641
- `const variance = detail?.mastery?.variance ?? item.masteryVariance ?? 0.1` — const, line 1642
- `const mastery = detail?.mastery?.mean ?? item.mastery` — const, line 1643
- `const evidenceFacetButtonStyle: CSSProperties =` — const, line 1789
- `function QueueRankingStrip(` — function, line 1796
- `function scheduleChoiceClaim(item: ScheduledItemDto, producerVersion: string): ClaimCandidateDto` — function, line 1818
- `function OverconfidenceList(` — function, line 1834
- `const key = `$` — const, line 1865
- `const done = started.has(key)` — const, line 1866
- `function ReentryPanel(` — function, line 1892
- `const named = summary.slippedTop.map((f)` — const, line 1893
- `const sessionLine = reentryRefresherLine(refreshers)` — const, line 1894
- `function NoGoalFallback(` — function, line 1924
- `const action = (label: string, onClick: ()` — const, line 1937
- `const dismiss = ( <button type="button" onClick=` — const, line 1953
- `const dismissBannerButtonStyle: CSSProperties =` — const, line 2011
- `function unique(values: string[]): string[]` — function, line 2022
- `function queueItems(snapshot: QueueSnapshot | null): ScheduledItemDto[]` — function, line 2026
- `function firstGoalFrontierItem(snapshot: QueueSnapshot | null): ScheduledItemDto | null` — function, line 2030
- `function useNowMinute(): Date` — function, line 2034
- `const id = window.setInterval(()` — const, line 2037
- `function remainingSessionMinutes(session: SessionSnapshot | null, now: Date): number | null` — function, line 2043
- `const startedAt = new Date(session.startedAt).getTime()` — const, line 2045
- `const elapsedMinutes = Math.max(0, Math.floor((now.getTime() - startedAt) / 60_000))` — const, line 2047
- `function formatHeroTime(date: Date): string` — function, line 2051
- `function formatSessionNumber(sessionId: string): string` — function, line 2055
- `const matches = sessionId.match(/\d+/g)` — const, line 2056
- `const digits = matches ? matches[matches.length - 1] : undefined` — const, line 2057
- `function relativeDue(item: ScheduledItemDto, now: Date): string` — function, line 2063
- `const due = new Date(item.dueAt).getTime()` — const, line 2066
- `const diffMs = due - now.getTime()` — const, line 2068
- `const past = diffMs < 0` — const, line 2069
- `const minutes = Math.round(Math.abs(diffMs) / 60_000)` — const, line 2070
- `const span = minutes < 1 ? "now" : minutes < 60 ? `$` — const, line 2071

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] — import-or-re-export: `TodayScreen`; references `TodayScreen`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `ClaimCandidateDto`, `DailyPlanDto`, `DecayPressureDto`, `GoalDto`, `IngestBatchDto`, `OverconfidentFacetDto`, `PlanReadingDto`, `PlanStepDto`, `PracticeItemDetail`, `QueueSection`, `QueueSnapshot`, `ReentrySummaryDto`, `ScheduledItemDto`, `SchedulerComponents`, `SessionEndSummary`, `SessionSnapshot`, `SomethingElseChosenDto`, `TodayHeadlineDto`
- [[Reference/Desktop/TypeScript/api/queryTags|src/api/queryTags.ts]] — import-or-re-export; imports `TAG`
- [[Reference/Desktop/TypeScript/api/useCachedQuery|src/api/useCachedQuery.ts]] — import-or-re-export; imports `useCachedQuery`
- [[Reference/Desktop/TypeScript/app/algoConfig|src/app/algoConfig.ts]] — import-or-re-export; imports `algoConfig`, `masteryTone`
- [[Reference/Desktop/TypeScript/app/autoAdvance|src/app/autoAdvance.ts]] — import-or-re-export; imports `todayQueueInput`
- [[Reference/Desktop/TypeScript/app/dailyPlan|src/app/dailyPlan.ts]] — import-or-re-export; imports `planStepAction`, `useDailyPlan`
- [[Reference/Desktop/TypeScript/app/keymap|src/app/keymap.ts]] — import-or-re-export; imports `screenLeavesKey`
- [[Reference/Desktop/TypeScript/app/sessionHandoff|src/app/sessionHandoff.ts]] — import-or-re-export; imports `startSessionOrAsk`
- [[Reference/Desktop/TypeScript/components/AskOverlay|src/components/AskOverlay.tsx]] — import-or-re-export; imports `AskTarget`
- [[Reference/Desktop/TypeScript/components/ClaimSurface|src/components/ClaimSurface.tsx]] — import-or-re-export; imports `ClaimSurface`, `mintVisitId`
- [[Reference/Desktop/TypeScript/components/GoalBanner|src/components/GoalBanner.tsx]] — import-or-re-export; imports `GoalBanner`
- [[Reference/Desktop/TypeScript/components/GoalReviewCard|src/components/GoalReviewCard.tsx]] — import-or-re-export; imports `GoalReviewCard`, `ReviewReason`
- [[Reference/Desktop/TypeScript/components/GoalWizard|src/components/GoalWizard.tsx]] — import-or-re-export; imports `GoalWizard`
- [[Reference/Desktop/TypeScript/components/InboxStrip|src/components/InboxStrip.tsx]] — import-or-re-export; imports `InboxStrip`
- [[Reference/Desktop/TypeScript/components/ItemPresentation|src/components/ItemPresentation.tsx]] — import-or-re-export; imports `ItemPresentation`
- [[Reference/Desktop/TypeScript/components/KnowledgeModel|src/components/KnowledgeModel.tsx]] — import-or-re-export; imports `FacetEvidenceDrawer`
- [[Reference/Desktop/TypeScript/components/QuestionQueue|src/components/QuestionQueue.tsx]] — import-or-re-export; imports `QuestionQueuePanel`
- [[Reference/Desktop/TypeScript/components/WriteCardDialog|src/components/WriteCardDialog.tsx]] — import-or-re-export; imports `WriteCardDialog`
- [[Reference/Desktop/TypeScript/components/term|src/components/term.tsx]] — import-or-re-export; imports `BlockBar`, `COLOR`, `Dim`, `FONT_MONO`, `Faint`, `KeyBar`, `Meta`, `Pill`, `SectionHeader`, `modePillColor`
- [[Reference/Desktop/TypeScript/components/ui|src/components/ui.tsx]] — import-or-re-export; imports `EmptyPlaceholder`, `EntityLink`
- [[Reference/Desktop/TypeScript/render/MarkdownMath|src/render/MarkdownMath.tsx]] — import-or-re-export; imports `MarkdownMath`
- [[Reference/Desktop/TypeScript/screens/LessonScreen|src/screens/LessonScreen.tsx]] — import-or-re-export; imports `LessonEntry`
- [[Reference/Desktop/TypeScript/screens/feedback/FollowupPanel|src/screens/feedback/FollowupPanel.tsx]] — import-or-re-export; imports `RouterDecisionLine`
- [[Reference/Desktop/TypeScript/screens/today/CalmDailyRings|src/screens/today/CalmDailyRings.tsx]] — import-or-re-export; imports `CalmDailyRings`
- [[Reference/Desktop/TypeScript/screens/today/ContinueLessonCard|src/screens/today/ContinueLessonCard.tsx]] — import-or-re-export; imports `ContinueLessonCard`
- [[Reference/Desktop/TypeScript/screens/today/DailyPlanView|src/screens/today/DailyPlanView.tsx]] — import-or-re-export; imports `DailyPlanView`
- [[Reference/Desktop/TypeScript/screens/today/IgnitionLaunchCard|src/screens/today/IgnitionLaunchCard.tsx]] — import-or-re-export; imports `IgnitionLaunchCard`, `IgnitionStepData`
- [[Reference/Desktop/TypeScript/screens/today/LessonSuggestionCard|src/screens/today/LessonSuggestionCard.tsx]] — import-or-re-export; imports `LessonSuggestionCard`
- [[Reference/Desktop/TypeScript/screens/today/SomethingElse|src/screens/today/SomethingElse.tsx]] — import-or-re-export; imports `lessonEntryFor`
- [[Reference/Desktop/TypeScript/screens/today/ZeroSighWrapUp|src/screens/today/ZeroSighWrapUp.tsx]] — import-or-re-export; imports `ZeroSighWrapUp`
- [[Reference/Desktop/TypeScript/screens/today/reentry|src/screens/today/reentry.ts]] — import-or-re-export; imports `reentryRefresherLine`, `reentryRefreshers`
- [[Reference/Desktop/TypeScript/screens/today/useAdherenceSurface|src/screens/today/useAdherenceSurface.ts]] — import-or-re-export; imports `useAdherenceSurface`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Start a Learning Cycle#Desktop|desktop learning cycle]] — shows the user-facing session path.
- [[Concepts/Learning System#One attempt|one-attempt model]] — owns learning semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/today/AdherenceWiring.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/today/AdherenceWiring.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/TodayScreen.suggestion.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/TodayScreen.suggestion.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/TodayScreen.plan.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/TodayScreen.plan.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [tests/test_daily_loop_start_minutes.py](../../../../../../tests/test_daily_loop_start_minutes.py) — cross-boundary name contract: references uniquely owned exported name `TodayScreen`; it does **not** directly execute this source module.
- [tests/test_e2e_tui.py](../../../../../../tests/test_e2e_tui.py) — cross-boundary name contract: references uniquely owned exported name `TodayScreen`; it does **not** directly execute this source module.
- [tests/test_teacher_te6_delayed_check_walk.py](../../../../../../tests/test_teacher_te6_delayed_check_walk.py) — cross-boundary name contract: references uniquely owned exported name `TodayScreen`; it does **not** directly execute this source module.
- [tests/test_tui_app.py](../../../../../../tests/test_tui_app.py) — cross-boundary name contract: references uniquely owned exported name `TodayScreen`; it does **not** directly execute this source module.
- [tests/test_tui_theme.py](../../../../../../tests/test_tui_theme.py) — cross-boundary name contract: references uniquely owned exported name `TodayScreen`; it does **not** directly execute this source module.

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/TodayScreen.tsx](../../../../../../apps/learnloop-tauri/src/screens/TodayScreen.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
