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
| Source lines | 1772 |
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
- `export const UNSENT_COPY = Object.freeze(` — const, line 194
- `export const OPENING_UNSURE_COPY = Object.freeze(` — const, line 255
- `export const READ_FAILED_LINE = "Couldn’t read this lesson just now."` — const, line 262
- `export function outcomeUnknown(error:` — function, line 266
- `export interface SubmittedAnswer` — interface, line 284
- `export function submittedAnswer(fields:` — function, line 286
- `export function pendingKey(vault: string, lessonId: string, kind: UnresolvedKind, ref: string | null): string` — function, line 297
- `export type LessonFrame = "screen" | "window"` — type, line 327
- `export interface LessonViewProps` — interface, line 329
- `export function LessonView(` — function, line 362
- `export const LESSON_FIGURE_COPY: Readonly<Record<Exclude<LessonFigureStatus, "shown">, string>> = Object.freeze(` — const, line 1567
- `export const LESSON_FIGURE_CONTRACT: FiguresContract = Object.freeze(` — const, line 1574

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
- `function returnedCopy(disposition: string | null | undefined):` — function, line 245
- `const details = (error.details ??` — const, line 268
- `function unsentWords(step: UnresolvedStep):` — function, line 273
- `const tap = typeof fields.tap === "number" && fields.tap >= 1 && fields.tap <= 5 ? fields.tap : null` — const, line 288
- `function sameAnswer(a: SubmittedAnswer, b: SubmittedAnswer): boolean` — function, line 292
- `type PendingIds = Map<string,` — type, line 303
- `function savedInField(vault: string, input: LessonPendingInputDto, shown: LessonViewDto | null, pendingIds: PendingIds): boolean` — function, line 308
- `const kept = submittedAnswer(input.payload ??` — const, line 311
- `const check = input.action === "answer_check" && shown.openCheck && shown.openCheck.checkRef === input.ref.checkRef && shown.openCheck.submitted && sameAnswer(submittedAnswer(shown.openCheck.submitted), kept) ? shown.openCheck.checkRef : null` — const, line 312
- `const probe = input.action === "answer_probe" && shown.probe && shown.probe.probeRef === input.ref.probeRef && shown.probe.submitted && sameAnswer(submittedAnswer(` — const, line 315
- `const ref = check ?? probe` — const, line 319
- `const windowed = frame === "window"` — const, line 377
- `const framed = windowed ?` — const, line 379
- `const paused = useWindowPaused()` — const, line 381
- `const pausedRef = useRef(paused)` — const, line 382
- `const whenLive = useWhenLive()` — const, line 384
- `const hub = useListenerHub()` — const, line 385
- `const mounted = useRef(true)` — const, line 389
- `const readWhenLive = useCallback((lessonId: string)` — const, line 392
- `const onViewRef = useRef(onView)` — const, line 393
- `const viewRef = useRef<LessonViewDto | null>(null)` — const, line 395
- `const owner = useRef<string>("")` — const, line 396
- `const pendingIds = useRef<PendingIds>(new Map())` — const, line 402
- `const readLesson = useCallback((lessonId: string)` — const, line 403
- `const setView = useCallback((next: LessonViewDto)` — const, line 407
- `const onBusyRef = useRef(onBusy)` — const, line 416
- `const lastFailure = useRef<"error" | "unavailable" | "unknown" | "refused" | "returned" | null>(null)` — const, line 432
- `const lastInput = useRef<string | null>(null)` — const, line 434
- `const lastCode = useRef<string | null>(null)` — const, line 436
- `const openedIn = useRef(lessonRecovery.generation())` — const, line 438
- `const activity = useRef<LessonActivityTracker | null>(null)` — const, line 451
- `const goalPoll = useRef<(()` — const, line 458
- `const goalRequest = useRef(0)` — const, line 460
- `const run = useCallback(async (input: LessonTurnInput, options:` — const, line 468
- `const sending: LessonTurnInput = input.requestId ? input :` — const, line 473
- `const vault = lessonRecovery.vault()` — const, line 474
- `const next = input.action === "open" && shareOpening ? await shareOpening(()` — const, line 487
- `const held = next.input && next.input.state && ["journaled", "done", "settled"].includes(next.input.state)` — const, line 489
- `const err = getCommandError(error)` — const, line 497
- `const code = err?.code ?? ""` — const, line 498
- `const message = err?.message ?? String(error)` — const, line 499
- `const failed = (err?.details ??` — const, line 500
- `const existing = failed.lesson_id` — const, line 503
- `const upgradedAfterJournal = code === "vault_upgraded_while_open" && typeof failed.input === "string" && ["journaled", "done", "settled"].includes(failed.input)` — const, line 550
- `const details = (err?.details ??` — const, line 556
- `const saved = details.lesson_id ?? details.lessonId` — const, line 557
- `const lessonId = typeof saved === "string" && saved ? saved : input.action === "open" ? undefined : input.lessonId` — const, line 561
- `const lessonId = recover` — const, line 583
- `const sendStep = useCallback(async (input: LessonTurnInput, text: string, kind: UnresolvedKind, restore?: (text: string)` — const, line 593
- `const lessonId = input.lessonId` — const, line 595
- `const vault = lessonRecovery.vault()` — const, line 596
- `const before = viewRef.current` — const, line 602
- `const ref = questionRef(kind, before)` — const, line 603
- `const key = pendingKey(vault, lessonId, kind, ref)` — const, line 606
- `const answered = submittedAnswer(kind === "probe" ?` — const, line 607
- `const prior = kind === "check" || kind === "probe" ? pendingIds.current.get(key) : undefined` — const, line 608
- `const same = prior !== undefined && sameAnswer(prior.answer, answered)` — const, line 609
- `const sending: LessonTurnInput = prior && same ?` — const, line 612
- `const shown = kind === "reply" || kind === "prediction"` — const, line 614
- `const step =` — const, line 617
- `const next = await run(sending,` — const, line 618
- `let cancelled = false` — let, line 640
- `const start = ()` — const, line 641
- `const lessonId = view?.lessonId` — const, line 675
- `const openCheck = view?.openCheck ?? null` — const, line 676
- `const recoveryKey = lessonId ?? (entry.kind === "resume" ? entry.lessonId : null)` — const, line 678
- `const unresolved = useSyncExternalStore(lessonRecovery.subscribe, ()` — const, line 679
- `const unresolvedState = unresolved?.state ?? null` — const, line 685
- `const unresolvedId = unresolved?.input.requestId ?? null` — const, line 686
- `const shownLesson = view?.lessonId ?? null` — const, line 687
- `const id = recoveryKey` — const, line 689
- `const step = lessonRecovery.get(id)` — const, line 691
- `const vault = lessonRecovery.vault()` — const, line 693
- `const asking = step && step.input.requestId ? [step.input.requestId] : []` — const, line 694
- `let live = true` — let, line 695
- `let timer: number | undefined` — let, line 696
- `const again = ()` — const, line 697
- `const ticket = lessonRecovery.ticket()` — const, line 698
- `const inputs = found?.inputs ?? []` — const, line 703
- `const unresolvedNow: UnresolvedState | null = unresolved ? unresolved.state : null` — const, line 717
- `const reservedBy = useSyncExternalStore(lessonRecovery.subscribe, ()` — const, line 718
- `const sendingElsewhere = Boolean(reservedBy && reservedBy !== owner.current)` — const, line 720
- `const held = Boolean(unresolved) || sendingElsewhere` — const, line 722
- `const activityLog = Boolean(view?.activityLog) && seenOpen` — const, line 727
- `const inForeground = ()` — const, line 731
- `const tracker = createLessonActivity(` — const, line 732
- `const onInput = ()` — const, line 737
- `const onForeground = ()` — const, line 738
- `const inputs = ["keydown", "pointerdown", "wheel", "scroll"] as const` — const, line 739
- `const removals = [ ...inputs.map((name)` — const, line 742
- `const savedCheck = openCheck?.submitted ?? null` — const, line 766
- `const probe = view?.probe ?? null` — const, line 773
- `const preparingSeen = useRef(new Set<string>())` — const, line 775
- `const wentOnAfter = useRef(new Set<string>())` — const, line 776
- `const probeOpen = Boolean(probe && probe.status === "open" && !windowed)` — const, line 779
- `const probeWaiting = Boolean(probe && (probe.status === "waiting" || (probe.status === "open" && windowed)))` — const, line 780
- `const probeLockWaiting = Boolean(probe && probe.status === "waiting" && probe.heldBy === "lesson_lock" && !windowed)` — const, line 783
- `const savedProbe = probe?.submitted ?? null` — const, line 788
- `const timer = window.setTimeout(()` — const, line 799
- `const findGoal = useCallback(async ()` — const, line 805
- `const text = goalText.trim()` — const, line 806
- `const requestId = newGoalRequestId()` — const, line 814
- `const generation = goalRequest.current` — const, line 816
- `const settle = (job: LessonGoalJobDto): boolean` — const, line 817
- `const found = job.result` — const, line 821
- `const first = await api.lessonGoal(` — const, line 832
- `const done = settle(job)` — const, line 839
- `const err = getCommandError(error)` — const, line 846
- `const startTyped = useCallback(async ()` — const, line 861
- `const text = goalText.trim()` — const, line 862
- `const accepted = Object.entries(addTopics).filter(([, yes])` — const, line 864
- `const submitProbe = useCallback(async ()` — const, line 869
- `const teachAnyway = useCallback(async ()` — const, line 875
- `const send = useCallback(async ()` — const, line 881
- `const text = reply.trim()` — const, line 883
- `const revision = viewRef.current?.revision` — const, line 886
- `const submitCheck = useCallback(async ()` — const, line 891
- `const submitPrediction = useCallback(async ()` — const, line 898
- `const value = predictionAnswer.trim()` — const, line 900
- `const predictionRef = viewRef.current?.openPrediction?.predictionRef` — const, line 903
- `const stop = useCallback(async ()` — const, line 908
- `const continueLesson = useCallback(async ()` — const, line 913
- `const id = lessonId ?? recoveryKey` — const, line 914
- `const vault = lessonRecovery.vault()` — const, line 915
- `const sendAgain = useCallback(async ()` — const, line 926
- `const step = unresolved` — const, line 929
- `const revision = viewRef.current?.revision` — const, line 931
- `const input: LessonTurnInput = step.state !== "returned" ? step.input :` — const, line 932
- `const again =` — const, line 936
- `const next = await run(input,` — const, line 937
- `const discard = useCallback(async ()` — const, line 947
- `const step = unresolved` — const, line 948
- `const readOnly = entry.kind === "resume" && entry.readOnly === true` — const, line 963
- `const closeIt = useCallback(async ()` — const, line 964
- `const endButton = (className?: string)` — const, line 968
- `const readOnlyLine = readOnly && view && !view.closed ? ( <div role="status" data-testid="lesson-read-only" style=` — const, line 971
- `const startFresh = useCallback(async ()` — const, line 976
- `const learningObjectIds = view?.learningObjectIds ?? []` — const, line 977
- `const feed = useMemo(()` — const, line 982
- `const title = entry.kind === "open" ? entry.title : undefined` — const, line 987
- `const heading = view?.goal ?? title ?? null` — const, line 988
- `const goalStart = entry.kind === "typed" && !view ? ( <section data-testid="lesson-goal-start"> <label htmlFor="lesson-goal-text" style=` — const, line 991
- `const startFreshAction = view && view.closed && view.closeReason === "protection_changed" && view.learningObjectIds?.length && (!windowed || onStartFresh) ? ( <div style=` — const, line 1055
- `const probeSections = ( <>` — const, line 1066
- `const waitLine = busy ? ( busyFor === "goal" ? <Waiting testId="lesson-wait" line=` — const, line 1124
- `const retryStands = Boolean(unavailable && retry)` — const, line 1136
- `const continuing = Boolean(view && !view.closed && !readOnly && view.awaitingTeacher && !retryStands && !busy && !unresolved && !sendingElsewhere)` — const, line 1137
- `const refused = view?.goesOnAfterRefusedQuestion ?? null` — const, line 1145
- `const refusedRef = refused?.probeRef ?? null` — const, line 1146
- `const refusalTurn = refused?.turn ?? null` — const, line 1147
- `const goesOnByItself = Boolean(continuing && refused && !refused.claimed && refusedRef && preparingSeen.current.has(refusedRef) && refusalTurn && !wentOnAfter.current.has(refusalTurn))` — const, line 1148
- `const vault = lessonRecovery.vault()` — const, line 1153
- `const continueBlock = (primary: boolean)` — const, line 1158
- `const buttonClass = (primary: boolean)` — const, line 1171
- `const unsentCopy = unresolved && unresolvedNow ? unsentWords(unresolved) : null` — const, line 1175
- `const unresolvedBlock = (primary: boolean)` — const, line 1176
- `const heldBlock = sendingElsewhere && !unresolved && !readOnly ? ( <div role="status" data-testid="lesson-held" style=` — const, line 1204
- `const openingUnsureBlock = openingUnsure && !busy ? ( <section role="status" data-testid="lesson-opening-unsure" style=` — const, line 1208
- `const readFailedBlock = readFailed && !busy ? ( <div role="status" data-testid="lesson-read-failed" style=` — const, line 1221
- `const plan = view?.plan ?? []` — const, line 1233
- `const step = stepOfPlan(plan)` — const, line 1234
- `const current = step ? plan[step.at - 1] : null` — const, line 1235
- `const closed = Boolean(view?.closed)` — const, line 1236
- `const answering = Boolean(view && !closed && ((openCheck && checkOpen) || probeOpen))` — const, line 1237
- `const predicting = Boolean(view && !closed && view.openPrediction)` — const, line 1238
- `const retrying = Boolean(unavailable && retry)` — const, line 1239
- `const answerIsPrimary = !retrying && answering && !held` — const, line 1242
- `const sayIsPrimary = !retrying && !answering && predicting && !held` — const, line 1243
- `const continueIsPrimary = !retrying && !answering && !predicting && continuing` — const, line 1244
- `const unresolvedIsPrimary = !retrying && !readOnly && Boolean(unresolved && resendable(unresolved))` — const, line 1245
- `const sendIsPrimary = !answering && !predicting && !retrying && !continuing && !unresolved` — const, line 1246
- `const look = WINDOW_LOOK` — const, line 1404
- `function LessonRoot(` — function, line 1535
- `const PLAN_HEADING: CSSProperties =` — const, line 1546
- `type Look = Record<"bar" | "body" | "article" | "plan",` — type, line 1551
- `const WINDOW_LOOK: Look =` — const, line 1553
- `function Prose(` — function, line 1561
- `function useLessonFigureCtl(figure: FigureViewDto): FiguresCtl` — function, line 1577
- `function LessonFigure(` — function, line 1602
- `const shown = useMemo(()` — const, line 1604
- `const ctl = useLessonFigureCtl(shown)` — const, line 1605
- `function OutlineList(` — function, line 1610
- `function FeedEntry(` — function, line 1624
- `const open = item.checkRef === openCheckRef` — const, line 1693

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
