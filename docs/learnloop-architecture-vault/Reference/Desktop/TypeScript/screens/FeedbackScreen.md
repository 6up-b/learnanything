---
title: "Desktop module · src/screens/FeedbackScreen.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.FeedbackScreen"
language: "TypeScript"
area: "TypeScript/screens"
source_path: "apps/learnloop-tauri/src/screens/FeedbackScreen.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/FeedbackScreen.tsx"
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

# `src/screens/FeedbackScreen.tsx`

Area: [[Reference/Desktop/TypeScript/screens/_area|TypeScript/screens]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `FeedbackScreen` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/FeedbackScreen.tsx](../../../../../../apps/learnloop-tauri/src/screens/FeedbackScreen.tsx) |
| Source lines | 3828 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/_area|TypeScript/screens]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/FeedbackScreen|src/screens/FeedbackScreen.tsx]]

## Public API

- `export function FeedbackScreen(` — function, line 1522

## Internal implementation anchors

- `type FeedbackOrigin, simplePracticeFeedback, UNASSESSED_ROUTE_LINE, unestablishedRepairCopy, VERDICT_TEXT, verdictOf } from "../app/practiceFeedback"` — type, line 65
- `type FeedbackNextStep, type RedoContext } from "./feedback/FeedbackSurface"` — type, line 80
- `type RedoContext } from "./feedback/FeedbackSurface"` — type, line 81
- `type AttemptReactionCode, type ReturnBridgeInfo } from "./practice/FrictionReactionChips"` — type, line 92
- `type ReturnBridgeInfo } from "./practice/FrictionReactionChips"` — type, line 93
- `const C =` — const, line 99
- `const WHY_CAUSES_SHOWN = 3` — const, line 117
- `const MONO = '"JetBrains Mono", "Fira Code", ui-monospace, SFMono-Regular, Menlo, monospace'` — const, line 118
- `function Faint(` — function, line 121
- `function Dim(` — function, line 124
- `function Meta(` — function, line 127
- `function FbHeader(` — function, line 132
- `function EvidenceHeader(` — function, line 151
- `function BlockBar(` — function, line 168
- `const filled = Math.max(0, Math.min(width, Math.round((value / max) * width)))` — const, line 171
- `function fmtDue(iso: string | null): string` — function, line 181
- `const d = new Date(iso)` — const, line 184
- `const now = new Date()` — const, line 185
- `const diffH = (d.getTime() - now.getTime()) / 3_600_000` — const, line 186
- `const tomorrow = new Date(now)` — const, line 187
- `function fmtDay(iso: string | null | undefined): string` — function, line 207
- `function ColdCheckBanner(` — function, line 220
- `const confirmed = result.claim === "repair_confirmed"` — const, line 221
- `const failed = result.claim === "escalated_unrepaired"` — const, line 222
- `const tone = confirmed ? C.green : failed ? C.amber : C.textDim` — const, line 223
- `const heading = confirmed ? "unassisted check · passed" : failed ? "unassisted check · did not hold" : result.claim === "repair_effect_unestablished" ? "unassisted check" : "unassisted check · no verdict"` — const, line 224
- `const when = fmtDay(result.instructedAt)` — const, line 231
- `const body = confirmed ? `This was the unassisted check for the repair you did on $` — const, line 232
- `function AutoPrimedNote(` — function, line 267
- `function LessonReplyNote()` — function, line 299
- `function ElicitingRepairCard(` — function, line 325
- `const anchor = suggestion.targetRefs?.[0] ?? null` — const, line 337
- `const answered = outcome != null` — const, line 338
- `function ratingPill(r: string): string` — function, line 428
- `function modePillTone(mode: string): string` — function, line 435
- `function ScoreBlock(` — function, line 440
- `const tone = score === max ? C.green : score >= max * 0.75 ? C.greenSoft : score >= max * 0.5 ? C.amber : C.red` — const, line 442
- `const label = score === max ? "perfect" : score >= max * 0.75 ? "good" : score >= max * 0.5 ? "partial credit" : "needs work"` — const, line 446
- `function CriterionRow(` — function, line 488
- `const assessed = criterionAssessed(row)` — const, line 502
- `const ok = maxKnown && row.pointsAwarded === row.pointsPossible` — const, line 503
- `const partial = maxKnown && row.pointsAwarded > 0 && row.pointsAwarded < row.pointsPossible` — const, line 504
- `const mark = !assessed ? "–" : !maxKnown ? "·" : ok ? "✓" : partial ? "◐" : "✗"` — const, line 505
- `const tone = !assessed || !maxKnown ? C.textDim : ok ? C.green : partial ? C.amber : C.red` — const, line 506
- `function ErrorAttribution(` — function, line 544
- `const plan = ea.repairPlan` — const, line 545
- `const resolutionStatus = typeof plan?.resolutionStatus === "string" ? plan.resolutionStatus : null` — const, line 546
- `const causeScope = typeof plan?.causeScope === "string" ? plan.causeScope : null` — const, line 548
- `const operation = typeof plan?.operation === "string" ? plan.operation : null` — const, line 549
- `const abstentionReason = typeof plan?.abstentionReason === "string" ? plan.abstentionReason : null` — const, line 550
- `const targetRef = plan?.targetRef && typeof plan.targetRef === "object" && !Array.isArray(plan.targetRef) ? plan.targetRef as Parameters<typeof formatCausalTarget>[0] : null` — const, line 552
- `const firstDivergence = plan?.firstDivergence && typeof plan.firstDivergence === "object" && !Array.isArray(plan.firstDivergence) ? plan.firstDivergence as Parameters<typeof formatDivergenceAnchor>[0] : null` — const, line 556
- `const SQRT_2PI = Math.sqrt(2 * Math.PI)` — const, line 622
- `const PROB_TICKS = [0.1, 0.25, 0.5, 0.75, 0.9]` — const, line 623
- `function logit(p: number): number` — function, line 625
- `const c = Math.min(1 - 1e-4, Math.max(1e-4, p))` — const, line 626
- `function toLogitSpace(mean: number, variance: number):` — function, line 632
- `const m = Math.min(1 - 1e-4, Math.max(1e-4, mean))` — const, line 633
- `const slope = m * (1 - m)` — const, line 634
- `const logitVar = Math.max(1e-4, variance / (slope * slope))` — const, line 635
- `function gaussianPdf(x: number, mu: number, sd: number): number` — function, line 639
- `const z = (x - mu) / sd` — const, line 640
- `function BeliefShiftChart(` — function, line 649
- `const prior = toLogitSpace(before.mean, before.variance)` — const, line 664
- `const post = toLogitSpace(after.mean, after.variance)` — const, line 665
- `const padL = 8` — const, line 667
- `const padR = 8` — const, line 668
- `const padT = 20` — const, line 669
- `const padB = 20` — const, line 670
- `const plotW = width - padL - padR` — const, line 671
- `const plotH = height - padT - padB` — const, line 672
- `const lo = Math.min(prior.mu - 3.4 * prior.sd, post.mu - 3.4 * post.sd, logit(0.15))` — const, line 676
- `const hi = Math.max(prior.mu + 3.4 * prior.sd, post.mu + 3.4 * post.sd, logit(0.85))` — const, line 677
- `const span = Math.max(1e-3, hi - lo)` — const, line 678
- `const xOf = (t: number)` — const, line 679
- `const peak = Math.max(gaussianPdf(prior.mu, prior.mu, prior.sd), gaussianPdf(post.mu, post.mu, post.sd))` — const, line 682
- `const yMax = peak * 1.12` — const, line 683
- `const baseY = padT + plotH` — const, line 684
- `const yOf = (d: number)` — const, line 685
- `const N = 72` — const, line 687
- `const curvePath = (mu: number, sd: number, close: boolean): string` — const, line 688
- `let d = ""` — let, line 689
- `const x = lo + (span * i) / N` — const, line 691
- `const y = gaussianPdf(x, mu, sd)` — const, line 692
- `const postColor = masteryTone(after.mean, C)` — const, line 699
- `const shift = post.mu - prior.mu` — const, line 700
- `const showArrow = bayesianSurprise > tau && Math.abs(shift) > 1e-3` — const, line 701
- `const arrowColor = shift >= 0 ? C.green : C.red` — const, line 702
- `const arrowY = 11` — const, line 703
- `const xPrior = xOf(prior.mu)` — const, line 704
- `const xPost = xOf(post.mu)` — const, line 705
- `const yPrior = yOf(gaussianPdf(prior.mu, prior.mu, prior.sd))` — const, line 706
- `const yPost = yOf(gaussianPdf(post.mu, post.mu, post.sd))` — const, line 707
- `const t = logit(p)` — const, line 713
- `const x = xOf(t)` — const, line 715
- `const mid = p === 0.5` — const, line 716
- `function MasteryStepBreakdown(` — function, line 771
- `const pct = (v: number)` — const, line 773
- `const dominant = factor.key === step.dominantFactorKey` — const, line 789
- `const removed = 1 - factor.multiplier` — const, line 792
- `const color = dominant ? C.amber : removed < 0 ? C.greenSoft : C.textDim` — const, line 793
- `function MasteryDelta(` — function, line 843
- `const tau = surprise.followupThresholdNats ?? algoConfig().tauFollowupNats` — const, line 849
- `const bayes = surprise.bayesianSurprise ?? 0` — const, line 850
- `const hasSurprise = bayes > tau` — const, line 851
- `const postColor = masteryTone(after.mean, C)` — const, line 852
- `const evidence = f.criterionEvidence ?? []` — const, line 853
- `const assessed = criterionAssessed(row)` — const, line 901
- `const ok = row.pointsAwarded === row.pointsPossible` — const, line 902
- `const partial = row.pointsAwarded > 0 && row.pointsAwarded < row.pointsPossible` — const, line 903
- `const mark = !assessed ? "–" : ok ? "✓" : partial ? "◐" : "✗"` — const, line 904
- `const tone = !assessed ? C.textDim : ok ? C.green : partial ? C.amber : C.red` — const, line 905
- `function followupStatus(f: FeedbackBundle, tau: number): string` — function, line 934
- `const gate = f.surprise.gateDiagnostics` — const, line 938
- `const reasons = interventionReasons(f.surprise.triggeredActions ?? [])` — const, line 941
- `const suppressed = f.surprise.suppressedActions ?? []` — const, line 950
- `const GATE_SIGNAL_LABELS: Record<string, string> =` — const, line 959
- `const GATE_COMPARATORS: Record<string, string> =` — const, line 971
- `function gateNum(value: number | boolean | null): string | null` — function, line 975
- `function describeSignal(sig: FollowupGateSignalDto): string` — function, line 981
- `const name = sig.name ?? ""` — const, line 982
- `const label = GATE_SIGNAL_LABELS[name] ?? name.replace(/_/g, " ")` — const, line 988
- `const value = gateNum(sig.value)` — const, line 989
- `const cmp = sig.comparator ? GATE_COMPARATORS[sig.comparator] ?? sig.comparator : ""` — const, line 990
- `let threshold = gateNum(sig.threshold)` — let, line 991
- `const unit = sig.unit === "nats" ? " nats" : ""` — const, line 1000
- `function describeGate(gate: FollowupGateDiagnosticsDto): string` — function, line 1008
- `const sig = gate.decisiveSignal` — const, line 1009
- `const signalText = sig ? describeSignal(sig) : gate.decisiveReason.replace(/_/g, " ")` — const, line 1010
- `const scoreSuffix = typeof gate.gateScore === "number" && sig?.name !== "gate_score" ? ` · score $` — const, line 1013
- `const base = (()` — const, line 1018
- `const trigger = gate.triggeredReasons.find((r)` — const, line 1028
- `const trigText = trigger ? trigger.replace(/_/g, " ") : "trigger"` — const, line 1029
- `const v = gateNum(sig.value)` — const, line 1039
- `function interventionReasons(actions: string[]): string[]` — function, line 1048
- `const reasons = actions .map((action)` — const, line 1049
- `function formatInterventionAction(action: string): string` — function, line 1060
- `function fmtTimestamp(seconds: number): string` — function, line 1072
- `const total = Math.max(0, Math.floor(seconds))` — const, line 1073
- `const h = Math.floor(total / 3600)` — const, line 1074
- `const m = Math.floor((total % 3600) / 60)` — const, line 1075
- `const s = total % 60` — const, line 1076
- `const mm = h > 0 ? String(m).padStart(2, "0") : String(m)` — const, line 1077
- `function timeRangeLabel(video:` — function, line 1081
- `function SourceRefCard(` — function, line 1087
- `const video = sourceRef.video` — const, line 1096
- `const openExternal = async (url: string)` — const, line 1098
- `const externalVideoUrl = video ? `https://www.youtube.com/watch?v=$` — const, line 1107
- `const openInReader = !externalVideoUrl && sourceId && onOpenPassage ? ()` — const, line 1112
- `const embedUrl = video ? `https://www.youtube-nocookie.com/embed/$` — const, line 1117
- `function SourceReviewPanel(` — function, line 1192
- `const refs = (f.sourceRefs ?? []).filter((ref)` — const, line 1201
- `const missed = f.rubricScore < f.maxPoints` — const, line 1204
- `function statementPairCopy(m: MatchedMisconceptionDto): string` — function, line 1264
- `const correction = m.correctionStatement.trim()` — const, line 1265
- `const x = m.targetFacet?.trim()` — const, line 1266
- `const y = m.confusedWithFacet?.trim()` — const, line 1267
- `const head = x && y ? `Your last answer was consistent with confusing $` — const, line 1268
- `function MisconceptionStatementCard(` — function, line 1275
- `const claim: ClaimCandidateDto = useMemo( ()` — const, line 1290
- `type RegradeSide =` — type, line 1337
- `type RegradeReceipt =` — type, line 1338
- `function gradeSide(f: FeedbackBundle): RegradeSide` — function, line 1340
- `function newClientKey(prefix: "contest"): string` — function, line 1349
- `const random = globalThis.crypto?.randomUUID?.()` — const, line 1350
- `function regradeHistoryLine(` — function, line 1356
- `const words = (side: RegradeSide)` — const, line 1358
- `const side = (s: RegradeSide)` — const, line 1365
- `function RegradeLedgerCard(` — function, line 1369
- `const claim: ClaimCandidateDto = useMemo( ()` — const, line 1383
- `const PROVISIONAL_PENDING_CLARIFICATION = "provisional_pending_clarification"` — const, line 1413
- `const CLARIFICATION_REASON_COPY: Record<string, string> =` — const, line 1417
- `function clarificationOutcomeCopy(result: AnswerGradingClarificationResultDto): string` — function, line 1425
- `function ClarificationCard(` — function, line 1437
- `const simple = simplePracticeFeedback()` — const, line 1610
- `const reactionAvailable = typeof api.practiceRecordReaction === "function"` — const, line 1634
- `const itemId = feedback?.practiceItemId` — const, line 1637
- `const attemptId = feedback?.attemptId` — const, line 1638
- `let cancelled = false` — let, line 1640
- `const handleRecordReaction = useCallback( async (id: string, reaction: AttemptReactionCode): Promise<ReturnBridgeInfo | null>` — const, line 1654
- `const raw = await api.practiceRecordReaction(` — const, line 1657
- `const parsed = parseReturnBridge(raw)` — const, line 1658
- `const ref = feedback?.sourceRefs?.find((entry)` — const, line 1661
- `const handleOpenReturnBridge = useCallback( (bridge: ReturnBridgeInfo)` — const, line 1676
- `const matchedRef = feedback?.sourceRefs?.find( (ref)` — const, line 1678
- `const sourceId = matchedRef?.sourceId ?? null` — const, line 1682
- `const visitId = useRef(mintVisitId()).current` — const, line 1710
- `const planMode = Boolean(nextPlan && onPlanStep)` — const, line 1715
- `const autoAdvance = Boolean(nextQueue && onOpenNext) && !planMode` — const, line 1716
- `const nextItem = useNextQueueItem(autoAdvance ? nextQueue : null, feedback !== null)` — const, line 1717
- `const nextPlanStep = useNextPlanStep(planMode && nextPlan ? nextPlan.sessionId : null, feedback !== null)` — const, line 1718
- `const planDone = planMode && nextPlanStep.step?.kind === "done"` — const, line 1721
- `const nextReading = useNextReadingQuestion(planMode ? nextQueue : null, planDone, feedback?.practiceItemId ?? null)` — const, line 1722
- `const readingLabel = !planDone ? null : nextReading.known ? nextReading.item : "unknown"` — const, line 1723
- `const nothingNext = planDone && readingLabel === null` — const, line 1727
- `const planRead = useDailyPlan(nothingNext && nextPlan ? nextPlan.sessionId : null, nothingNext)` — const, line 1728
- `const books = useCachedQuery<SourceLibrarySnapshot>(nothingNext ? ["get_source_library"] : null, ()` — const, line 1729
- `const keptNote = nothingNext ? keptForCheckLine(planRead.data?.nextPractice, readingItemIds(books.data?.sources)) : null` — const, line 1730
- `const advanceGeneration = useRef(0)` — const, line 1732
- `const advancingRef = useRef(false)` — const, line 1733
- `const pendingQueueWrites = useRef(new Set<Promise<void>>())` — const, line 1739
- `const trackQueueWrite = useCallback(<T,>(write: Promise<T>): Promise<T>` — const, line 1740
- `const settledWrite: Promise<void> = write.then(()` — const, line 1741
- `const resolveNext = nextItem.resolve` — const, line 1746
- `const resolvePlanStep = nextPlanStep.resolve` — const, line 1747
- `const openNextReading = nextReading.open` — const, line 1748
- `const followup = followupRead && followupRead.workflowId === feedback?.followup?.workflowId ? followupRead : feedback?.followup ?? null` — const, line 1758
- `const followupRef = useRef<FollowupDto | null>(null)` — const, line 1762
- `const followupHeldRef = useRef(false)` — const, line 1763
- `const goOn = useCallback(async ()` — const, line 1766
- `const generation = ++advanceGeneration.current` — const, line 1770
- `let step: PlanStepDto | null = null` — let, line 1772
- `const picked = await openNextReading(nextPlan.sessionId).catch(()` — const, line 1779
- `const generation = ++advanceGeneration.current` — const, line 1797
- `let head: ScheduledItemDto | null = null` — let, line 1799
- `const actOnNext = useCallback((next: FollowupNextDto | null)` — const, line 1814
- `const actOnNextRef = useRef(actOnNext)` — const, line 1826
- `const advance = useCallback(async ()` — const, line 1828
- `const owner = followupRef.current` — const, line 1829
- `let next: FollowupNextDto | null = null` — let, line 1831
- `const somethingElseChosen = useCallback((result: SomethingElseChosenDto)` — const, line 1844
- `const entry = lessonEntryFor(result)` — const, line 1845
- `const teachMe = useCallback(async (bundle: FeedbackBundle)` — const, line 1859
- `const followupOpen = followup !== null && (followup.state === "pending" || followup.held)` — const, line 1869
- `let stopped = false` — let, line 1872
- `const timer = window.setInterval(()` — const, line 1873
- `const asked = nextWaiting ? api.followupNext(attemptId).then((next)` — const, line 1876
- `const wasHeld = useRef(false)` — const, line 1896
- `const continueWithout = useCallback(async ()` — const, line 1904
- `const status = await api.followupStatus(attemptId).catch(()` — const, line 1907
- `const showAnyway = useCallback(async ()` — const, line 1914
- `const status = await api.followupStatus(attemptId).catch(()` — const, line 1916
- `const goBack = useCallback(()` — const, line 1922
- `const refreshAfterDiagnosis = useCallback(()` — const, line 1931
- `const diagnosis = useDiagnosisCard(attemptId, simple ? feedback?.diagnosisStatus : null, refreshAfterDiagnosis, onError)` — const, line 1940
- `const contestKey = useRef<` — const, line 1952
- `const marksKept = useRef<` — const, line 1958
- `const marksRead = marksKept.current?.attemptId === attemptId ? marksKept.current.marks : null` — const, line 1960
- `const tapReplaced = marksRead !== null && marksRead.attemptId === feedback?.attemptId && marksRead.replacesCardTap` — const, line 1961
- `const listsOn = marksRead !== null && feedback?.attemptId === attemptId` — const, line 1962
- `const causalHypotheses = feedback?.causalFeedback?.causalHypotheses ?? []` — const, line 1963
- `const errorInputRef = useRef<HTMLInputElement>(null)` — const, line 2008
- `const noteTitleRef = useRef<HTMLInputElement>(null)` — const, line 2017
- `const noteBodyRef = useRef<HTMLTextAreaElement>(null)` — const, line 2018
- `const suggestions = useMemo<CandidateErrorTypeDto[]>(()` — const, line 2020
- `const all = item?.candidateErrorTypes ?? []` — const, line 2021
- `const q = errorTypeInput.trim().toLowerCase()` — const, line 2022
- `const filtered = q ? all.filter((e)` — const, line 2023
- `let cancelled = false` — let, line 2030
- `let cancelled = false` — let, line 2066
- `const handleAnswerClarification = async ()` — const, line 2085
- `const answer = clarificationAnswer.trim()` — const, line 2086
- `const result = await trackQueueWrite(api.answerGradingClarification(feedback.attemptId, answer))` — const, line 2090
- `const handleSkipClarification = ()` — const, line 2110
- `const applyRepairStatus = useCallback( (next: CausalRepairStatusDto)` — const, line 2122
- `const repairCaseId = useMemo(()` — const, line 2134
- `const causal = feedback?.causalFeedback` — const, line 2135
- `const need = causal?.probeNeed` — const, line 2136
- `const repairAttemptId = feedback?.attemptId ?? null` — const, line 2152
- `let cancelled = false` — let, line 2157
- `const rereadRepairStatus = useCallback(()` — const, line 2177
- `const inspectIds = feedback ? uniqueIds([ feedback.attemptId, feedback.practiceItemId, feedback.learningObjectId, ...feedback.errorAttributions.map((event)` — const, line 2205
- `const practiceItemIds = feedback ? uniqueIds([feedback.practiceItemId]) : []` — const, line 2214
- `const shownAttempt = useRef(attemptId)` — const, line 2234
- `const refreshItemAfterRegrade = useCallback((bundle: FeedbackBundle)` — const, line 2236
- `const handleRegrade = async ()` — const, line 2245
- `const before = gradeSide(feedback)` — const, line 2248
- `const updated = await trackQueueWrite(api.triggerRegrade(feedback.attemptId))` — const, line 2250
- `const handleContest = async ()` — const, line 2269
- `const before = verdictOf(` — const, line 2273
- `const prior = gradeSide(feedback)` — const, line 2276
- `const reason = contestReason.trim()` — const, line 2277
- `const bound = contestKey.current` — const, line 2278
- `const key = bound && bound.reason === reason ? bound.key : newClientKey("contest")` — const, line 2279
- `const updated = await trackQueueWrite(api.triggerRegrade(feedback.attemptId, reason, key))` — const, line 2282
- `const outcome = updated.contest` — const, line 2286
- `const reviewed = outcome?.reviewRequested ? " It's marked for review." : ""` — const, line 2287
- `const after = verdictOf(` — const, line 2292
- `const contestCausal = (reason: UnresolvedCauseSelfReportResponse, factorId: string | null | undefined)` — const, line 2313
- `const handleTriggerFollowup = async ()` — const, line 2336
- `const updated = await trackQueueWrite(api.triggerFollowup(feedback.attemptId))` — const, line 2340
- `const handlePrimedRetry = async ()` — const, line 2353
- `const result = await api.startPrimedRetry(feedback.attemptId)` — const, line 2357
- `const handleGuidedRedo = async ()` — const, line 2375
- `const redo = await api.startGuidedRedo(feedback.attemptId)` — const, line 2379
- `const handleRateFollowup = async (useful: boolean)` — const, line 2391
- `const updated = await api.rateFollowup(feedback.attemptId, useful)` — const, line 2395
- `const handleElicitingResponse = async (suggestionIndex: number, responseMd: string)` — const, line 2410
- `const result = await trackQueueWrite(api.submitElicitingResponse(` — const, line 2414
- `const doAddError = async (errorType: string, severity?: number)` — const, line 2431
- `const updated = await api.addErrorEvent(feedback.attemptId, errorType.trim(), severity)` — const, line 2439
- `const handleAddError = ()` — const, line 2450
- `const sel = selectedSuggestionIdx >= 0 ? suggestions[selectedSuggestionIdx] : null` — const, line 2451
- `const handleUnresolvedCauseReport = async ( factorId: string, response: UnresolvedCauseSelfReportResponse, candidateIndex?: number | null, )` — const, line 2455
- `const resetNote = ()` — const, line 2472
- `const openNoteCapture = ()` — const, line 2479
- `const doSaveNote = async ()` — const, line 2485
- `const title = noteTitle.trim()` — const, line 2487
- `const body = noteBody.trim()` — const, line 2488
- `const subjectId = item?.subject ?? item?.subjects?.[0] ?? null` — const, line 2493
- `const stamp = new Date().toISOString().replace(/[-:T.]/g, "").slice(0, 14)` — const, line 2501
- `const noteId = `$` — const, line 2502
- `const result = await api.addNote(` — const, line 2505
- `const onKey = (event: KeyboardEvent)` — const, line 2524
- `const tag = (event.target as HTMLElement | null)?.tagName?.toLowerCase()` — const, line 2528
- `const right = verdictOf(` — const, line 2544
- `function simpleScreen( f: FeedbackBundle, matchedMisconception: FeedbackBundle["matchedMisconception"] | null, elicitingIndex: number, elicitingSuggestion: FeedbackBundle["repairSuggestions"][number] | null, errorPanel: ReactNode, notePanel: ReactNode, )` — function, line 2569
- `const held = f.heldForReview === true` — const, line 2577
- `const verdict = verdictOf(` — const, line 2578
- `const contestAvailable = f.gradingSource !== "self" && verdict !== "right"` — const, line 2580
- `const fixId = matchedMisconception?.id ?? (!repairStatus ? f.causalFeedback?.commonRepair?.misconceptionId ?? null : null)` — const, line 2584
- `let step: FeedbackNextStep | null = null` — let, line 2587
- `let stepIsRetry = false` — let, line 2588
- `const probeIsNext = followup !== null && (followup.state === "pending" || followup.state === "ready")` — const, line 2590
- `const teach: FeedbackNextStep | null = step && onStartLesson && !lessonsRefused && !f.assessmentHold ?` — const, line 2604
- `const card = diagnosis.status === "done" ? diagnosis.card : null` — const, line 2610
- `const causal = f.causalFeedback ?? null` — const, line 2611
- `const canSayNotRight = !tapReplaced && Boolean(card?.diagnosisId && card.responses.some((option)` — const, line 2613
- `const causalNotRightOk = Boolean(causal?.contestAction?.available && causal.contestAction.reasons.includes("diagnosis_wrong"))` — const, line 2614
- `const why =` — const, line 2615
- `const nextLabel = nextWaiting ? "preparing a question…" : origin === "reader" ? "back to the book" : planMode ? nextPlanKeyLabel(advancing, nextPlanStep.step, readingLabel) : autoAdvance ? nextKeyLabel(autoAdvance, advancing, nextItem.head, nextItem.empty) :…` — const, line 2641
- `const regradeHistory: RegradeReceipt | null = regradeReceipt ?? (f.regrade ?` — const, line 2651
- `const criteria = answeredCriterionRows(f)` — const, line 2663
- `const showTier = f.criterionEvidence.some((row)` — const, line 2664
- `const f = feedback` — const, line 3039
- `const subject = item?.subject ?? item?.subjects?.[0] ?? null` — const, line 3040
- `const tau = f.surprise.followupThresholdNats ?? algoConfig().tauFollowupNats` — const, line 3042
- `const interventionNeed = f.interventionNeed` — const, line 3043
- `const elicitingIndex = f.repairSuggestions.findIndex((s)` — const, line 3047
- `const elicitingSuggestion = elicitingIndex >= 0 ? f.repairSuggestions[elicitingIndex] : null` — const, line 3048
- `const matchedMisconception = f.matchedMisconception && f.matchedMisconception.correctionStatement?.trim() ? f.matchedMisconception : null` — const, line 3052
- `const errorPanel = addingError ? ( <div style=` — const, line 3059
- `const s = suggestions[selectedSuggestionIdx]` — const, line 3106
- `const notePanel = addingNote ? ( <div style=` — const, line 3134
- `const receipt: RegradeReceipt | null = regradeReceipt ?? (f.regrade ?` — const, line 3567
- `function nextKeyLabel( autoAdvance: boolean, advancing: boolean, head: ScheduledItemDto | null, empty: boolean ): string` — function, line 3810
- `const title = head.learningObjectTitle` — const, line 3819
- `function uniqueIds(values: Array<string | null | undefined>): string[]` — function, line 3826

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] — import-or-re-export: `FeedbackScreen`; references `FeedbackScreen`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `AnswerGradingClarificationResultDto`, `AttemptTraceDto`, `AttemptTraceEvidenceDto`, `CandidateErrorTypeDto`, `CausalRepairStatusDto`, `ClaimCandidateDto`, `ColdCheckResultDto`, `CriterionEvidenceRowDto`, `ElicitingResponseResultDto`, `ErrorEventDto`, `FeedbackBundle`, `FollowupDto`, `FollowupGateDiagnosticsDto`, `FollowupGateSignalDto`, `FollowupNextDto`, `GradingClarificationDto`, `HypothesisMarksDto`, `IntentRestorationDto`, `MasteryDto`, `MasteryStepDto`, `MatchedMisconceptionDto`, `NOT_ASSESSED_LABEL`, `PlanStepDto`, `PracticeItemDetail`, `QueueInput`, `RepairSuggestionDto`, `ResolvedSourceRefDto`, `ScheduledItemDto`, `SomethingElseChosenDto`, `SourceLibrarySnapshot`, `UNVERIFIED_ROUTE_REVIEW_REASON`, `UnresolvedCauseSelfReportResponse`, `criterionAssessed`
- [[Reference/Desktop/TypeScript/api/queryTags|src/api/queryTags.ts]] — import-or-re-export; imports `TAG`
- [[Reference/Desktop/TypeScript/api/useCachedQuery|src/api/useCachedQuery.ts]] — import-or-re-export; imports `useCachedQuery`
- [[Reference/Desktop/TypeScript/app/algoConfig|src/app/algoConfig.ts]] — import-or-re-export; imports `algoConfig`, `masteryTone`
- [[Reference/Desktop/TypeScript/app/autoAdvance|src/app/autoAdvance.ts]] — import-or-re-export; imports `useNextQueueItem`, `useNextReadingQuestion`
- [[Reference/Desktop/TypeScript/app/dailyPlan|src/app/dailyPlan.ts]] — import-or-re-export; imports `nextPlanKeyLabel`, `useDailyPlan`, `useNextPlanStep`
- [[Reference/Desktop/TypeScript/app/keymap|src/app/keymap.ts]] — import-or-re-export; imports `screenLeavesKey`
- [[Reference/Desktop/TypeScript/app/nextPractice|src/app/nextPractice.ts]] — import-or-re-export; imports `keptForCheckLine`
- [[Reference/Desktop/TypeScript/app/practiceFeedback|src/app/practiceFeedback.ts]] — import-or-re-export; imports `FIX_MIX_UP_LABEL`, `FeedbackOrigin`, `UNASSESSED_ROUTE_LINE`, `VERDICT_TEXT`, `simplePracticeFeedback`, `unestablishedRepairCopy`, `verdictOf`
- [[Reference/Desktop/TypeScript/app/todayCause|src/app/todayCause.ts]] — import-or-re-export; imports `readingItemIds`
- [[Reference/Desktop/TypeScript/components/AsPrinted|src/components/AsPrinted.tsx]] — import-or-re-export; imports `PrintedAfterFeedback`, `printedPageInReader`
- [[Reference/Desktop/TypeScript/components/CardControls|src/components/CardControls.tsx]] — import-or-re-export; imports `CardControls`, `ProbeRemintAction`
- [[Reference/Desktop/TypeScript/components/CausalAttribution|src/components/CausalAttribution.tsx]] — import-or-re-export; imports `CausalFeedbackPanel`, `formatCausalTarget`, `formatDivergenceAnchor`, `useCausalRepairActions`, `useRouterDecisionPoll`
- [[Reference/Desktop/TypeScript/components/ClaimCheckFeedback|src/components/ClaimCheckFeedback.tsx]] — import-or-re-export; imports `ClaimCheckFeedback`
- [[Reference/Desktop/TypeScript/components/ClaimSurface|src/components/ClaimSurface.tsx]] — import-or-re-export; imports `ClaimSurface`, `mintVisitId`
- [[Reference/Desktop/TypeScript/components/DiagnosisCard|src/components/DiagnosisCard.tsx]] — import-or-re-export; imports `DiagnosisCard`, `useDiagnosisCard`
- [[Reference/Desktop/TypeScript/components/IntentCheckFeedback|src/components/IntentCheckFeedback.tsx]] — import-or-re-export; imports `IntentCheckFeedback`
- [[Reference/Desktop/TypeScript/components/KnowledgeModel|src/components/KnowledgeModel.tsx]] — import-or-re-export; imports `AttemptTraceView`, `UnresolvedCauseCard`
- [[Reference/Desktop/TypeScript/components/PlainParts|src/components/PlainParts.tsx]] — import-or-re-export; imports `PrimaryAction`, `QuietAction`
- [[Reference/Desktop/TypeScript/components/RepairAffordances|src/components/RepairAffordances.tsx]] — import-or-re-export; imports `CommonRepairCard`, `GuidedRedoAffordance`
- [[Reference/Desktop/TypeScript/components/RepairTrace|src/components/RepairTrace.tsx]] — import-or-re-export; imports `RepairTraceBlocks`
- [[Reference/Desktop/TypeScript/components/Waiting|src/components/Waiting.tsx]] — import-or-re-export; imports `Waiting`
- [[Reference/Desktop/TypeScript/components/term|src/components/term.tsx]] — import-or-re-export; imports `modePillColor`
- [[Reference/Desktop/TypeScript/components/ui|src/components/ui.tsx]] — import-or-re-export; imports `EntityLink`, `KeyBar`, `Pill`
- [[Reference/Desktop/TypeScript/copy/lessonReplies|src/copy/lessonReplies.ts]] — import-or-re-export; imports `LESSON_REPLY_FEEDBACK_LINE`
- [[Reference/Desktop/TypeScript/copy/refusals|src/copy/refusals.ts]] — import-or-re-export; imports `NOTE_NO_SUBJECT`
- [[Reference/Desktop/TypeScript/copy/waiting|src/copy/waiting.ts]] — import-or-re-export; imports `WAITING_COPY`
- [[Reference/Desktop/TypeScript/errors|src/errors.ts]] — import-or-re-export; imports `errorMessage`
- [[Reference/Desktop/TypeScript/render/MarkdownMath|src/render/MarkdownMath.tsx]] — import-or-re-export; imports `MarkdownMath`
- [[Reference/Desktop/TypeScript/screens/LessonScreen|src/screens/LessonScreen.tsx]] — import-or-re-export; imports `LessonEntry`
- [[Reference/Desktop/TypeScript/screens/feedback/CompareMethods|src/screens/feedback/CompareMethods.tsx]] — import-or-re-export; imports `CompareMethods`
- [[Reference/Desktop/TypeScript/screens/feedback/FeedbackSurface|src/screens/feedback/FeedbackSurface.tsx]] — import-or-re-export; imports `FeedbackNextStep`, `FeedbackSurface`, `RedoContext`, `TEACH_ME_LABEL`, `answeredCriterionRows`, `answeredMaxPoints`, `gradedVersionUnrecorded`, `missedRubricLines`, `scoreOutOf`
- [[Reference/Desktop/TypeScript/screens/feedback/FollowupPanel|src/screens/feedback/FollowupPanel.tsx]] — import-or-re-export; imports `FollowupPanel`
- [[Reference/Desktop/TypeScript/screens/feedback/HypothesisMarks|src/screens/feedback/HypothesisMarks.tsx]] — import-or-re-export; imports `HypothesisMarksPanel`, `useHypothesisListExposure`
- [[Reference/Desktop/TypeScript/screens/practice/FrictionReactionChips|src/screens/practice/FrictionReactionChips.tsx]] — import-or-re-export; imports `AttemptReactionCode`, `FrictionReactionChips`, `ReturnBridgeInfo`
- [[Reference/Desktop/TypeScript/screens/practice/MotivationAnchorToggle|src/screens/practice/MotivationAnchorToggle.tsx]] — import-or-re-export; imports `MotivationAnchorData`, `MotivationAnchorToggle`
- [[Reference/Desktop/TypeScript/screens/today/SomethingElse|src/screens/today/SomethingElse.tsx]] — import-or-re-export; imports `SomethingElse`, `lessonEntryFor`
- [[Reference/Desktop/TypeScript/screens/today/useAdherenceSurface|src/screens/today/useAdherenceSurface.ts]] — import-or-re-export; imports `parseMotivationAnchor`, `parseReturnBridge`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `@tauri-apps/plugin-opener`, `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Start a Learning Cycle#Desktop|desktop learning cycle]] — shows the user-facing session path.
- [[Concepts/Learning System#One attempt|one-attempt model]] — owns learning semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/today/AdherenceWiring.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/today/AdherenceWiring.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/RepairOverFeedback.phase4.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/RepairOverFeedback.phase4.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/FeedbackScreen.waiting.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/FeedbackScreen.waiting.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/FeedbackScreen.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/FeedbackScreen.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/FeedbackScreen.teachMe.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/FeedbackScreen.teachMe.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/FeedbackScreen.somethingElse.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/FeedbackScreen.somethingElse.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/FeedbackScreen.refusals.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/FeedbackScreen.refusals.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/FeedbackScreen.plan.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/FeedbackScreen.plan.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [tests/test_review_log.py](../../../../../../tests/test_review_log.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_learner_review_system_entries.py](../../../../../../tests/test_learner_review_system_entries.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_forecast_ledger.py](../../../../../../tests/test_forecast_ledger.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/FeedbackScreen.tsx](../../../../../../apps/learnloop-tauri/src/screens/FeedbackScreen.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
