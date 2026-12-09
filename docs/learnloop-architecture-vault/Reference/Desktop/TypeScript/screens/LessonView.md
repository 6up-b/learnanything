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
| Source lines | 1748 |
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
- `export const OPENING_UNSURE_COPY = Object.freeze(` — const, line 254
- `export const READ_FAILED_LINE = "Couldn’t read this lesson just now."` — const, line 261
- `export function outcomeUnknown(error:` — function, line 265
- `export interface SubmittedAnswer` — interface, line 283
- `export function submittedAnswer(fields:` — function, line 285
- `export function pendingKey(vault: string, lessonId: string, kind: UnresolvedKind, ref: string | null): string` — function, line 296
- `export type LessonFrame = "screen" | "window"` — type, line 326
- `export interface LessonViewProps` — interface, line 328
- `export function LessonView(` — function, line 361
- `export const LESSON_FIGURE_COPY: Readonly<Record<Exclude<LessonFigureStatus, "shown">, string>> = Object.freeze(` — const, line 1543
- `export const LESSON_FIGURE_CONTRACT: FiguresContract = Object.freeze(` — const, line 1550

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
- `function returnedCopy(disposition: string | null | undefined):` — function, line 244
- `const details = (error.details ??` — const, line 267
- `function unsentWords(step: UnresolvedStep):` — function, line 272
- `const tap = typeof fields.tap === "number" && fields.tap >= 1 && fields.tap <= 5 ? fields.tap : null` — const, line 287
- `function sameAnswer(a: SubmittedAnswer, b: SubmittedAnswer): boolean` — function, line 291
- `type PendingIds = Map<string,` — type, line 302
- `function savedInField(vault: string, input: LessonPendingInputDto, shown: LessonViewDto | null, pendingIds: PendingIds): boolean` — function, line 307
- `const kept = submittedAnswer(input.payload ??` — const, line 310
- `const check = input.action === "answer_check" && shown.openCheck && shown.openCheck.checkRef === input.ref.checkRef && shown.openCheck.submitted && sameAnswer(submittedAnswer(shown.openCheck.submitted), kept) ? shown.openCheck.checkRef : null` — const, line 311
- `const probe = input.action === "answer_probe" && shown.probe && shown.probe.probeRef === input.ref.probeRef && shown.probe.submitted && sameAnswer(submittedAnswer(` — const, line 314
- `const ref = check ?? probe` — const, line 318
- `const windowed = frame === "window"` — const, line 376
- `const framed = windowed ?` — const, line 378
- `const paused = useWindowPaused()` — const, line 380
- `const pausedRef = useRef(paused)` — const, line 381
- `const whenLive = useWhenLive()` — const, line 383
- `const hub = useListenerHub()` — const, line 384
- `const mounted = useRef(true)` — const, line 388
- `const readWhenLive = useCallback((lessonId: string)` — const, line 391
- `const onViewRef = useRef(onView)` — const, line 392
- `const viewRef = useRef<LessonViewDto | null>(null)` — const, line 394
- `const owner = useRef<string>("")` — const, line 395
- `const pendingIds = useRef<PendingIds>(new Map())` — const, line 401
- `const readLesson = useCallback((lessonId: string)` — const, line 402
- `const setView = useCallback((next: LessonViewDto)` — const, line 406
- `const onBusyRef = useRef(onBusy)` — const, line 415
- `const lastFailure = useRef<"error" | "unavailable" | "unknown" | "refused" | "returned" | null>(null)` — const, line 431
- `const lastInput = useRef<string | null>(null)` — const, line 433
- `const lastCode = useRef<string | null>(null)` — const, line 435
- `const openedIn = useRef(lessonRecovery.generation())` — const, line 437
- `const activity = useRef<LessonActivityTracker | null>(null)` — const, line 450
- `const goalPoll = useRef<(()` — const, line 457
- `const goalRequest = useRef(0)` — const, line 459
- `const run = useCallback(async (input: LessonTurnInput, options:` — const, line 467
- `const sending: LessonTurnInput = input.requestId ? input :` — const, line 472
- `const vault = lessonRecovery.vault()` — const, line 473
- `const next = input.action === "open" && shareOpening ? await shareOpening(()` — const, line 486
- `const held = next.input && next.input.state && ["journaled", "done", "settled"].includes(next.input.state)` — const, line 488
- `const err = getCommandError(error)` — const, line 496
- `const code = err?.code ?? ""` — const, line 497
- `const message = err?.message ?? String(error)` — const, line 498
- `const failed = (err?.details ??` — const, line 499
- `const existing = failed.lesson_id` — const, line 502
- `const upgradedAfterJournal = code === "vault_upgraded_while_open" && typeof failed.input === "string" && ["journaled", "done", "settled"].includes(failed.input)` — const, line 549
- `const details = (err?.details ??` — const, line 555
- `const saved = details.lesson_id ?? details.lessonId` — const, line 556
- `const lessonId = typeof saved === "string" && saved ? saved : input.action === "open" ? undefined : input.lessonId` — const, line 560
- `const lessonId = recover` — const, line 582
- `const sendStep = useCallback(async (input: LessonTurnInput, text: string, kind: UnresolvedKind, restore?: (text: string)` — const, line 592
- `const lessonId = input.lessonId` — const, line 594
- `const vault = lessonRecovery.vault()` — const, line 595
- `const before = viewRef.current` — const, line 601
- `const ref = questionRef(kind, before)` — const, line 602
- `const key = pendingKey(vault, lessonId, kind, ref)` — const, line 605
- `const answered = submittedAnswer(kind === "probe" ?` — const, line 606
- `const prior = kind === "check" || kind === "probe" ? pendingIds.current.get(key) : undefined` — const, line 607
- `const same = prior !== undefined && sameAnswer(prior.answer, answered)` — const, line 608
- `const sending: LessonTurnInput = prior && same ?` — const, line 611
- `const shown = kind === "reply" || kind === "prediction"` — const, line 613
- `const step =` — const, line 616
- `const next = await run(sending,` — const, line 617
- `let cancelled = false` — let, line 639
- `const start = ()` — const, line 640
- `const lessonId = view?.lessonId` — const, line 674
- `const openCheck = view?.openCheck ?? null` — const, line 675
- `const recoveryKey = lessonId ?? (entry.kind === "resume" ? entry.lessonId : null)` — const, line 677
- `const unresolved = useSyncExternalStore(lessonRecovery.subscribe, ()` — const, line 678
- `const unresolvedState = unresolved?.state ?? null` — const, line 684
- `const unresolvedId = unresolved?.input.requestId ?? null` — const, line 685
- `const shownLesson = view?.lessonId ?? null` — const, line 686
- `const id = recoveryKey` — const, line 688
- `const step = lessonRecovery.get(id)` — const, line 690
- `const vault = lessonRecovery.vault()` — const, line 692
- `const asking = step && step.input.requestId ? [step.input.requestId] : []` — const, line 693
- `let live = true` — let, line 694
- `let timer: number | undefined` — let, line 695
- `const again = ()` — const, line 696
- `const ticket = lessonRecovery.ticket()` — const, line 697
- `const inputs = found?.inputs ?? []` — const, line 702
- `const unresolvedNow: UnresolvedState | null = unresolved ? unresolved.state : null` — const, line 716
- `const reservedBy = useSyncExternalStore(lessonRecovery.subscribe, ()` — const, line 717
- `const sendingElsewhere = Boolean(reservedBy && reservedBy !== owner.current)` — const, line 719
- `const held = Boolean(unresolved) || sendingElsewhere` — const, line 721
- `const activityLog = Boolean(view?.activityLog) && seenOpen` — const, line 726
- `const inForeground = ()` — const, line 730
- `const tracker = createLessonActivity(` — const, line 731
- `const onInput = ()` — const, line 736
- `const onForeground = ()` — const, line 737
- `const inputs = ["keydown", "pointerdown", "wheel", "scroll"] as const` — const, line 738
- `const removals = [ ...inputs.map((name)` — const, line 741
- `const savedCheck = openCheck?.submitted ?? null` — const, line 765
- `const probe = view?.probe ?? null` — const, line 772
- `const probeOpen = Boolean(probe && probe.status === "open" && !windowed)` — const, line 774
- `const probeWaiting = Boolean(probe && (probe.status === "waiting" || (probe.status === "open" && windowed)))` — const, line 775
- `const probeLockWaiting = Boolean(probe && probe.status === "waiting" && probe.heldBy === "lesson_lock" && !windowed)` — const, line 778
- `const savedProbe = probe?.submitted ?? null` — const, line 783
- `const timer = window.setTimeout(()` — const, line 794
- `const findGoal = useCallback(async ()` — const, line 800
- `const text = goalText.trim()` — const, line 801
- `const requestId = newGoalRequestId()` — const, line 809
- `const generation = goalRequest.current` — const, line 811
- `const settle = (job: LessonGoalJobDto): boolean` — const, line 812
- `const found = job.result` — const, line 816
- `const first = await api.lessonGoal(` — const, line 827
- `const done = settle(job)` — const, line 834
- `const err = getCommandError(error)` — const, line 841
- `const startTyped = useCallback(async ()` — const, line 856
- `const text = goalText.trim()` — const, line 857
- `const accepted = Object.entries(addTopics).filter(([, yes])` — const, line 859
- `const submitProbe = useCallback(async ()` — const, line 864
- `const teachAnyway = useCallback(async ()` — const, line 870
- `const send = useCallback(async ()` — const, line 876
- `const text = reply.trim()` — const, line 878
- `const revision = viewRef.current?.revision` — const, line 881
- `const submitCheck = useCallback(async ()` — const, line 886
- `const submitPrediction = useCallback(async ()` — const, line 893
- `const value = predictionAnswer.trim()` — const, line 895
- `const predictionRef = viewRef.current?.openPrediction?.predictionRef` — const, line 898
- `const stop = useCallback(async ()` — const, line 903
- `const continueLesson = useCallback(async ()` — const, line 908
- `const id = lessonId ?? recoveryKey` — const, line 909
- `const vault = lessonRecovery.vault()` — const, line 910
- `const sendAgain = useCallback(async ()` — const, line 921
- `const step = unresolved` — const, line 924
- `const revision = viewRef.current?.revision` — const, line 926
- `const input: LessonTurnInput = step.state !== "returned" ? step.input :` — const, line 927
- `const again =` — const, line 931
- `const next = await run(input,` — const, line 932
- `const discard = useCallback(async ()` — const, line 942
- `const step = unresolved` — const, line 943
- `const readOnly = entry.kind === "resume" && entry.readOnly === true` — const, line 958
- `const closeIt = useCallback(async ()` — const, line 959
- `const endButton = (className?: string)` — const, line 963
- `const readOnlyLine = readOnly && view && !view.closed ? ( <div role="status" data-testid="lesson-read-only" style=` — const, line 966
- `const startFresh = useCallback(async ()` — const, line 971
- `const learningObjectIds = view?.learningObjectIds ?? []` — const, line 972
- `const feed = useMemo(()` — const, line 977
- `const title = entry.kind === "open" ? entry.title : undefined` — const, line 982
- `const heading = view?.goal ?? title ?? null` — const, line 983
- `const goalStart = entry.kind === "typed" && !view ? ( <section data-testid="lesson-goal-start"> <label htmlFor="lesson-goal-text" style=` — const, line 986
- `const startFreshAction = view && view.closed && view.closeReason === "protection_changed" && view.learningObjectIds?.length && (!windowed || onStartFresh) ? ( <div style=` — const, line 1050
- `const probeSections = ( <>` — const, line 1061
- `const waitLine = busy ? ( busyFor === "goal" ? <Waiting testId="lesson-wait" line=` — const, line 1119
- `const retryStands = Boolean(unavailable && retry)` — const, line 1131
- `const continuing = Boolean(view && !view.closed && !readOnly && view.awaitingTeacher && !retryStands && !busy && !unresolved && !sendingElsewhere)` — const, line 1132
- `const continueBlock = (primary: boolean)` — const, line 1134
- `const buttonClass = (primary: boolean)` — const, line 1147
- `const unsentCopy = unresolved && unresolvedNow ? unsentWords(unresolved) : null` — const, line 1151
- `const unresolvedBlock = (primary: boolean)` — const, line 1152
- `const heldBlock = sendingElsewhere && !unresolved && !readOnly ? ( <div role="status" data-testid="lesson-held" style=` — const, line 1180
- `const openingUnsureBlock = openingUnsure && !busy ? ( <section role="status" data-testid="lesson-opening-unsure" style=` — const, line 1184
- `const readFailedBlock = readFailed && !busy ? ( <div role="status" data-testid="lesson-read-failed" style=` — const, line 1197
- `const plan = view?.plan ?? []` — const, line 1209
- `const step = stepOfPlan(plan)` — const, line 1210
- `const current = step ? plan[step.at - 1] : null` — const, line 1211
- `const closed = Boolean(view?.closed)` — const, line 1212
- `const answering = Boolean(view && !closed && ((openCheck && checkOpen) || probeOpen))` — const, line 1213
- `const predicting = Boolean(view && !closed && view.openPrediction)` — const, line 1214
- `const retrying = Boolean(unavailable && retry)` — const, line 1215
- `const answerIsPrimary = !retrying && answering && !held` — const, line 1218
- `const sayIsPrimary = !retrying && !answering && predicting && !held` — const, line 1219
- `const continueIsPrimary = !retrying && !answering && !predicting && continuing` — const, line 1220
- `const unresolvedIsPrimary = !retrying && !readOnly && Boolean(unresolved && resendable(unresolved))` — const, line 1221
- `const sendIsPrimary = !answering && !predicting && !retrying && !continuing && !unresolved` — const, line 1222
- `const look = WINDOW_LOOK` — const, line 1380
- `function LessonRoot(` — function, line 1511
- `const PLAN_HEADING: CSSProperties =` — const, line 1522
- `type Look = Record<"bar" | "body" | "article" | "plan",` — type, line 1527
- `const WINDOW_LOOK: Look =` — const, line 1529
- `function Prose(` — function, line 1537
- `function useLessonFigureCtl(figure: FigureViewDto): FiguresCtl` — function, line 1553
- `function LessonFigure(` — function, line 1578
- `const shown = useMemo(()` — const, line 1580
- `const ctl = useLessonFigureCtl(shown)` — const, line 1581
- `function OutlineList(` — function, line 1586
- `function FeedEntry(` — function, line 1600
- `const open = item.checkRef === openCheckRef` — const, line 1669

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
