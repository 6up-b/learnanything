---
title: "Desktop module · src/screens/LessonView.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.LessonView"
language: "TypeScript"
area: "TypeScript/screens"
source_path: "apps/learnloop-tauri/src/screens/LessonView.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/LessonView.tsx"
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

# `src/screens/LessonView.tsx`

Area: [[Reference/Desktop/TypeScript/screens/_area|TypeScript/screens]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `LessonView` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/LessonView.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonView.tsx) |
| Source lines | 1738 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/_area|TypeScript/screens]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/LessonScreen|src/screens/LessonScreen.tsx]] → [[Reference/Desktop/TypeScript/screens/LessonView|src/screens/LessonView.tsx]]

## Public API

- `export type LessonEntry = |` — type, line 90
- `export const PROBE_POLL_MS = DIAGNOSIS_POLL_MS` — const, line 109
- `export const PROBE_LOCK_WAITING = "A quick question is waiting. It appears here as soon as the teacher has finished writing."` — const, line 111
- `export const UPGRADED_AFTER_JOURNAL = "LearnLoop was upgraded while the teacher was writing, so the reply wasn't saved. " + "Your words are in the lesson. Try again asks the teacher again, which may be paid a second time."` — const, line 113
- `export function delayedCheckWords(check: Pick<LessonDelayedCheckDto, "purpose" | "due" | "state" | "reason">, now: number = Date.now()): string` — function, line 155
- `export const READ_ONLY_LINE = "Lessons are switched off: you can read this lesson or close it."` — const, line 178
- `export const NO_LATER_CHECK = "No later cold check could be set this time."` — const, line 181
- `export const CONTINUE_COPY = Object.freeze(` — const, line 185
- `export const UNSENT_COPY = Object.freeze(` — const, line 193
- `export const OPENING_UNSURE_COPY = Object.freeze(` — const, line 250
- `export const READ_FAILED_LINE = "Couldn’t read this lesson just now."` — const, line 257
- `export function outcomeUnknown(error:` — function, line 261
- `export interface SubmittedAnswer` — interface, line 277
- `export function submittedAnswer(fields:` — function, line 279
- `export function pendingKey(vault: string, lessonId: string, kind: UnresolvedKind, ref: string | null): string` — function, line 290
- `export type LessonFrame = "screen" | "window"` — type, line 320
- `export interface LessonViewProps` — interface, line 322
- `export function LessonView(` — function, line 355
- `export const LESSON_FIGURE_COPY: Readonly<Record<Exclude<LessonFigureStatus, "shown">, string>> = Object.freeze(` — const, line 1533
- `export const LESSON_FIGURE_CONTRACT: FiguresContract = Object.freeze(` — const, line 1540

## Internal implementation anchors

- `type UnresolvedState, type UnresolvedStep, } from "./lessonRecovery"` — type, line 53
- `let viewCount = 0` — let, line 57
- `const GOAL_STOPPED = "Finding these topics stopped. Select Find again."` — const, line 60
- `function newGoalRequestId(): string` — function, line 63
- `const TAP_LABELS = ["1", "2", "3", "4", "5"]` — const, line 116
- `const CLOSE_WORDS: Record<string, string> =` — const, line 117
- `function dueWords(due: string | null | undefined, now: number = Date.now()): string | null` — function, line 126
- `const day = new Date(`$` — const, line 128
- `const days = Math.round((day.getTime() - now) / 86_400_000)` — const, line 130
- `const MISSING_WORDS: Record<string, string> =` — const, line 136
- `const EXPOSED_WORDS: Record<string, string> =` — const, line 148
- `const when = dueWords(check.due, now)` — const, line 157
- `const newSituation = check.purpose === "transfer" ? ", in a new situation" : ""` — const, line 158
- `function returnedCopy(disposition: string | null | undefined):` — function, line 240
- `const details = (error.details ??` — const, line 263
- `function unsentWords(step: UnresolvedStep):` — function, line 268
- `const tap = typeof fields.tap === "number" && fields.tap >= 1 && fields.tap <= 5 ? fields.tap : null` — const, line 281
- `function sameAnswer(a: SubmittedAnswer, b: SubmittedAnswer): boolean` — function, line 285
- `type PendingIds = Map<string,` — type, line 296
- `function savedInField(vault: string, input: LessonPendingInputDto, shown: LessonViewDto | null, pendingIds: PendingIds): boolean` — function, line 301
- `const kept = submittedAnswer(input.payload ??` — const, line 304
- `const check = input.action === "answer_check" && shown.openCheck && shown.openCheck.checkRef === input.ref.checkRef && shown.openCheck.submitted && sameAnswer(submittedAnswer(shown.openCheck.submitted), kept) ? shown.openCheck.checkRef : null` — const, line 305
- `const probe = input.action === "answer_probe" && shown.probe && shown.probe.probeRef === input.ref.probeRef && shown.probe.submitted && sameAnswer(submittedAnswer(` — const, line 308
- `const ref = check ?? probe` — const, line 312
- `const windowed = frame === "window"` — const, line 370
- `const framed = windowed ?` — const, line 372
- `const paused = useWindowPaused()` — const, line 374
- `const pausedRef = useRef(paused)` — const, line 375
- `const whenLive = useWhenLive()` — const, line 377
- `const hub = useListenerHub()` — const, line 378
- `const mounted = useRef(true)` — const, line 382
- `const readWhenLive = useCallback((lessonId: string)` — const, line 385
- `const onViewRef = useRef(onView)` — const, line 386
- `const viewRef = useRef<LessonViewDto | null>(null)` — const, line 388
- `const owner = useRef<string>("")` — const, line 389
- `const pendingIds = useRef<PendingIds>(new Map())` — const, line 395
- `const readLesson = useCallback((lessonId: string)` — const, line 396
- `const setView = useCallback((next: LessonViewDto)` — const, line 400
- `const onBusyRef = useRef(onBusy)` — const, line 409
- `const lastFailure = useRef<"error" | "unavailable" | "unknown" | "refused" | "returned" | null>(null)` — const, line 425
- `const lastInput = useRef<string | null>(null)` — const, line 427
- `const lastCode = useRef<string | null>(null)` — const, line 429
- `const openedIn = useRef(lessonRecovery.generation())` — const, line 431
- `const activity = useRef<LessonActivityTracker | null>(null)` — const, line 444
- `const goalPoll = useRef<(()` — const, line 451
- `const goalRequest = useRef(0)` — const, line 453
- `const run = useCallback(async (input: LessonTurnInput, options:` — const, line 461
- `const sending: LessonTurnInput = input.requestId ? input :` — const, line 466
- `const vault = lessonRecovery.vault()` — const, line 467
- `const next = input.action === "open" && shareOpening ? await shareOpening(()` — const, line 480
- `const held = next.input && next.input.state && ["journaled", "done", "settled"].includes(next.input.state)` — const, line 482
- `const err = getCommandError(error)` — const, line 490
- `const code = err?.code ?? ""` — const, line 491
- `const message = err?.message ?? String(error)` — const, line 492
- `const failed = (err?.details ??` — const, line 493
- `const existing = failed.lesson_id` — const, line 496
- `const upgradedAfterJournal = code === "vault_upgraded_while_open" && typeof failed.input === "string" && ["journaled", "done", "settled"].includes(failed.input)` — const, line 539
- `const details = (err?.details ??` — const, line 545
- `const saved = details.lesson_id ?? details.lessonId` — const, line 546
- `const lessonId = typeof saved === "string" && saved ? saved : input.action === "open" ? undefined : input.lessonId` — const, line 550
- `const lessonId = recover` — const, line 572
- `const sendStep = useCallback(async (input: LessonTurnInput, text: string, kind: UnresolvedKind, restore?: (text: string)` — const, line 582
- `const lessonId = input.lessonId` — const, line 584
- `const vault = lessonRecovery.vault()` — const, line 585
- `const before = viewRef.current` — const, line 591
- `const ref = questionRef(kind, before)` — const, line 592
- `const key = pendingKey(vault, lessonId, kind, ref)` — const, line 595
- `const answered = submittedAnswer(kind === "probe" ?` — const, line 596
- `const prior = kind === "check" || kind === "probe" ? pendingIds.current.get(key) : undefined` — const, line 597
- `const same = prior !== undefined && sameAnswer(prior.answer, answered)` — const, line 598
- `const sending: LessonTurnInput = prior && same ?` — const, line 601
- `const shown = kind === "reply" || kind === "prediction"` — const, line 603
- `const step =` — const, line 606
- `const next = await run(sending,` — const, line 607
- `let cancelled = false` — let, line 629
- `const start = ()` — const, line 630
- `const lessonId = view?.lessonId` — const, line 664
- `const openCheck = view?.openCheck ?? null` — const, line 665
- `const recoveryKey = lessonId ?? (entry.kind === "resume" ? entry.lessonId : null)` — const, line 667
- `const unresolved = useSyncExternalStore(lessonRecovery.subscribe, ()` — const, line 668
- `const unresolvedState = unresolved?.state ?? null` — const, line 674
- `const unresolvedId = unresolved?.input.requestId ?? null` — const, line 675
- `const shownLesson = view?.lessonId ?? null` — const, line 676
- `const id = recoveryKey` — const, line 678
- `const step = lessonRecovery.get(id)` — const, line 680
- `const vault = lessonRecovery.vault()` — const, line 682
- `const asking = step && step.input.requestId ? [step.input.requestId] : []` — const, line 683
- `let live = true` — let, line 684
- `let timer: number | undefined` — let, line 685
- `const again = ()` — const, line 686
- `const ticket = lessonRecovery.ticket()` — const, line 687
- `const inputs = found?.inputs ?? []` — const, line 692
- `const unresolvedNow: UnresolvedState | null = unresolved ? unresolved.state : null` — const, line 706
- `const reservedBy = useSyncExternalStore(lessonRecovery.subscribe, ()` — const, line 707
- `const sendingElsewhere = Boolean(reservedBy && reservedBy !== owner.current)` — const, line 709
- `const held = Boolean(unresolved) || sendingElsewhere` — const, line 711
- `const activityLog = Boolean(view?.activityLog) && seenOpen` — const, line 716
- `const inForeground = ()` — const, line 720
- `const tracker = createLessonActivity(` — const, line 721
- `const onInput = ()` — const, line 726
- `const onForeground = ()` — const, line 727
- `const inputs = ["keydown", "pointerdown", "wheel", "scroll"] as const` — const, line 728
- `const removals = [ ...inputs.map((name)` — const, line 731
- `const savedCheck = openCheck?.submitted ?? null` — const, line 755
- `const probe = view?.probe ?? null` — const, line 762
- `const probeOpen = Boolean(probe && probe.status === "open" && !windowed)` — const, line 764
- `const probeWaiting = Boolean(probe && (probe.status === "waiting" || (probe.status === "open" && windowed)))` — const, line 765
- `const probeLockWaiting = Boolean(probe && probe.status === "waiting" && probe.heldBy === "lesson_lock" && !windowed)` — const, line 768
- `const savedProbe = probe?.submitted ?? null` — const, line 773
- `const timer = window.setTimeout(()` — const, line 784
- `const findGoal = useCallback(async ()` — const, line 790
- `const text = goalText.trim()` — const, line 791
- `const requestId = newGoalRequestId()` — const, line 799
- `const generation = goalRequest.current` — const, line 801
- `const settle = (job: LessonGoalJobDto): boolean` — const, line 802
- `const found = job.result` — const, line 806
- `const first = await api.lessonGoal(` — const, line 817
- `const done = settle(job)` — const, line 824
- `const err = getCommandError(error)` — const, line 831
- `const startTyped = useCallback(async ()` — const, line 846
- `const text = goalText.trim()` — const, line 847
- `const accepted = Object.entries(addTopics).filter(([, yes])` — const, line 849
- `const submitProbe = useCallback(async ()` — const, line 854
- `const teachAnyway = useCallback(async ()` — const, line 860
- `const send = useCallback(async ()` — const, line 866
- `const text = reply.trim()` — const, line 868
- `const revision = viewRef.current?.revision` — const, line 871
- `const submitCheck = useCallback(async ()` — const, line 876
- `const submitPrediction = useCallback(async ()` — const, line 883
- `const value = predictionAnswer.trim()` — const, line 885
- `const predictionRef = viewRef.current?.openPrediction?.predictionRef` — const, line 888
- `const stop = useCallback(async ()` — const, line 893
- `const continueLesson = useCallback(async ()` — const, line 898
- `const id = lessonId ?? recoveryKey` — const, line 899
- `const vault = lessonRecovery.vault()` — const, line 900
- `const sendAgain = useCallback(async ()` — const, line 911
- `const step = unresolved` — const, line 914
- `const revision = viewRef.current?.revision` — const, line 916
- `const input: LessonTurnInput = step.state !== "returned" ? step.input :` — const, line 917
- `const again =` — const, line 921
- `const next = await run(input,` — const, line 922
- `const discard = useCallback(async ()` — const, line 932
- `const step = unresolved` — const, line 933
- `const readOnly = entry.kind === "resume" && entry.readOnly === true` — const, line 948
- `const closeIt = useCallback(async ()` — const, line 949
- `const endButton = (className?: string)` — const, line 953
- `const readOnlyLine = readOnly && view && !view.closed ? ( <div role="status" data-testid="lesson-read-only" style=` — const, line 956
- `const startFresh = useCallback(async ()` — const, line 961
- `const learningObjectIds = view?.learningObjectIds ?? []` — const, line 962
- `const feed = useMemo(()` — const, line 967
- `const title = entry.kind === "open" ? entry.title : undefined` — const, line 972
- `const heading = view?.goal ?? title ?? null` — const, line 973
- `const goalStart = entry.kind === "typed" && !view ? ( <section data-testid="lesson-goal-start"> <label htmlFor="lesson-goal-text" style=` — const, line 976
- `const startFreshAction = view && view.closed && view.closeReason === "protection_changed" && view.learningObjectIds?.length && (!windowed || onStartFresh) ? ( <div style=` — const, line 1040
- `const probeSections = ( <>` — const, line 1051
- `const waitLine = busy ? ( busyFor === "goal" ? <Waiting testId="lesson-wait" line=` — const, line 1109
- `const retryStands = Boolean(unavailable && retry)` — const, line 1121
- `const continuing = Boolean(view && !view.closed && !readOnly && view.awaitingTeacher && !retryStands && !busy && !unresolved && !sendingElsewhere)` — const, line 1122
- `const continueBlock = (primary: boolean)` — const, line 1124
- `const buttonClass = (primary: boolean)` — const, line 1137
- `const unsentCopy = unresolved && unresolvedNow ? unsentWords(unresolved) : null` — const, line 1141
- `const unresolvedBlock = (primary: boolean)` — const, line 1142
- `const heldBlock = sendingElsewhere && !unresolved && !readOnly ? ( <div role="status" data-testid="lesson-held" style=` — const, line 1170
- `const openingUnsureBlock = openingUnsure && !busy ? ( <section role="status" data-testid="lesson-opening-unsure" style=` — const, line 1174
- `const readFailedBlock = readFailed && !busy ? ( <div role="status" data-testid="lesson-read-failed" style=` — const, line 1187
- `const plan = view?.plan ?? []` — const, line 1199
- `const step = stepOfPlan(plan)` — const, line 1200
- `const current = step ? plan[step.at - 1] : null` — const, line 1201
- `const closed = Boolean(view?.closed)` — const, line 1202
- `const answering = Boolean(view && !closed && ((openCheck && checkOpen) || probeOpen))` — const, line 1203
- `const predicting = Boolean(view && !closed && view.openPrediction)` — const, line 1204
- `const retrying = Boolean(unavailable && retry)` — const, line 1205
- `const answerIsPrimary = !retrying && answering && !held` — const, line 1208
- `const sayIsPrimary = !retrying && !answering && predicting && !held` — const, line 1209
- `const continueIsPrimary = !retrying && !answering && !predicting && continuing` — const, line 1210
- `const unresolvedIsPrimary = !retrying && !readOnly && Boolean(unresolved && resendable(unresolved))` — const, line 1211
- `const sendIsPrimary = !answering && !predicting && !retrying && !continuing && !unresolved` — const, line 1212
- `const look = WINDOW_LOOK` — const, line 1370
- `function LessonRoot(` — function, line 1501
- `const PLAN_HEADING: CSSProperties =` — const, line 1512
- `type Look = Record<"bar" | "body" | "article" | "plan",` — type, line 1517
- `const WINDOW_LOOK: Look =` — const, line 1519
- `function Prose(` — function, line 1527
- `function useLessonFigureCtl(figure: FigureViewDto): FiguresCtl` — function, line 1543
- `function LessonFigure(` — function, line 1568
- `const shown = useMemo(()` — const, line 1570
- `const ctl = useLessonFigureCtl(shown)` — const, line 1571
- `function OutlineList(` — function, line 1576
- `function FeedEntry(` — function, line 1590
- `const open = item.checkRef === openCheckRef` — const, line 1659

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/fixtures/desks/harness|src/fixtures/desks/harness.tsx]] — import-or-re-export: `LessonEntry`; references `LessonEntry`
- [[Reference/Desktop/TypeScript/screens/LessonScreen|src/screens/LessonScreen.tsx]] — import-or-re-export: `LESSON_FIGURE_CONTRACT`, `LESSON_FIGURE_COPY`, `LessonEntry`, `LessonView`, `LessonViewProps`, `PROBE_POLL_MS`; references `LessonView`, `LessonViewProps`
- [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] — import-or-re-export: `LessonEntry`; references `LessonEntry`
- [[Reference/Desktop/TypeScript/screens/desks/lesson/LessonPaper|src/screens/desks/lesson/LessonPaper.tsx]] — import-or-re-export: `LessonEntry`, `LessonView`; references `LessonEntry`, `LessonView`
- [[Reference/Desktop/TypeScript/screens/desks/lesson/host|src/screens/desks/lesson/host.ts]] — import-or-re-export: `LessonEntry`; references `LessonEntry`
- [[Reference/Desktop/TypeScript/screens/desks/menu/verbs|src/screens/desks/menu/verbs.ts]] — import-or-re-export: `LessonEntry`; references `LessonEntry`
- [[Reference/Desktop/TypeScript/screens/lessons/LessonsPage|src/screens/lessons/LessonsPage.tsx]] — import-or-re-export: `LessonEntry`, `NO_LATER_CHECK`, `delayedCheckWords`; references `LessonEntry`, `NO_LATER_CHECK`, `delayedCheckWords`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `FigureViewDto`, `LessonDelayedCheckDto`, `LessonFeedEntryDto`, `LessonFigureStatus`, `LessonGoalDto`, `LessonGoalJobDto`, `LessonPendingInputDto`, `LessonPendingInputsDto`, `LessonTurnInput`, `LessonViewDto`
- [[Reference/Desktop/TypeScript/api/poller|src/api/poller.ts]] — import-or-re-export; imports `poller`
- [[Reference/Desktop/TypeScript/components/DiagnosisCard|src/components/DiagnosisCard.tsx]] — import-or-re-export; imports `DIAGNOSIS_POLL_MS`
- [[Reference/Desktop/TypeScript/components/PlainParts|src/components/PlainParts.tsx]] — import-or-re-export; imports `DetailsToggle`
- [[Reference/Desktop/TypeScript/components/Waiting|src/components/Waiting.tsx]] — import-or-re-export; imports `Waiting`
- [[Reference/Desktop/TypeScript/components/term|src/components/term.tsx]] — import-or-re-export; imports `COLOR`, `FONT_MONO`, `Faint`
- [[Reference/Desktop/TypeScript/copy/waiting|src/copy/waiting.ts]] — import-or-re-export; imports `WAITING_COPY`
- [[Reference/Desktop/TypeScript/errors|src/errors.ts]] — import-or-re-export; imports `getCommandError`
- [[Reference/Desktop/TypeScript/render/MarkdownMath|src/render/MarkdownMath.tsx]] — import-or-re-export; imports `MarkdownMath`
- [[Reference/Desktop/TypeScript/screens/desks/fitMath|src/screens/desks/fitMath.tsx]] — import-or-re-export; imports `FitMath`
- [[Reference/Desktop/TypeScript/screens/desks/lifecycle|src/screens/desks/lifecycle.tsx]] — import-or-re-export; imports `useListenerHub`, `useWhenLive`, `useWindowPaused`
- [[Reference/Desktop/TypeScript/screens/lessonActivity|src/screens/lessonActivity.ts]] — import-or-re-export; imports `LessonActivityTracker`, `createLessonActivity`
- [[Reference/Desktop/TypeScript/screens/lessonRecovery|src/screens/lessonRecovery.ts]] — import-or-re-export; imports `NotSentReason`, `UnresolvedKind`, `UnresolvedState`, `UnresolvedStep`, `inputFromRow`, `lessonRecovery`, `newRequestId`, `questionRef`, `resendable`
- [[Reference/Desktop/TypeScript/screens/lessons/lessonWords|src/screens/lessons/lessonWords.ts]] — import-or-re-export; imports `stepOfPlan`, `stepWords`
- [[Reference/Desktop/TypeScript/screens/reader/figures/FigureInline|src/screens/reader/figures/FigureInline.tsx]] — import-or-re-export; imports `FigureInline`
- [[Reference/Desktop/TypeScript/screens/reader/figures/useFigures|src/screens/reader/figures/useFigures.ts]] — import-or-re-export; imports `FiguresContract`, `FiguresCtl`, `figurePlacementKey`

### Assets, platform, and third-party dependencies

- Local asset: [apps/learnloop-tauri/src/styles/lessonScreen.css](../../../../../../apps/learnloop-tauri/src/styles/lessonScreen.css)
- Imported packages/crates: `@fontsource-variable/literata`, `@fontsource-variable/literata/wght-italic.css`, `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/desks/lesson/lessonWindows.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/desks/lesson/lessonWindows.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/desks/lesson/deskLessons.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/desks/lesson/deskLessons.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/LessonView.delayedChecks.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonView.delayedChecks.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/LessonScreen.te2.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonScreen.te2.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/LessonScreen.readOnly.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonScreen.readOnly.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/LessonScreen.outbox.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonScreen.outbox.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/LessonScreen.inputs.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonScreen.inputs.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/LessonScreen.continue.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonScreen.continue.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/LessonView.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonView.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
