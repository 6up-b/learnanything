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
| Source lines | 1534 |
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

- `export type LessonEntry = |` — type, line 89
- `export const PROBE_POLL_MS = DIAGNOSIS_POLL_MS` — const, line 105
- `export const PROBE_LOCK_WAITING = "A quick question is waiting. It appears here as soon as the teacher has finished writing."` — const, line 107
- `export function delayedCheckWords(check: Pick<LessonDelayedCheckDto, "purpose" | "due" | "state" | "reason">, now: number = Date.now()): string` — function, line 148
- `export const READ_ONLY_LINE = "Lessons are switched off: you can read this lesson or close it."` — const, line 171
- `export const NO_LATER_CHECK = "No later cold check could be set this time."` — const, line 174
- `export const CONTINUE_COPY = Object.freeze(` — const, line 178
- `export const UNSENT_COPY = Object.freeze(` — const, line 186
- `export const OPENING_UNSURE_COPY = Object.freeze(` — const, line 220
- `export const READ_FAILED_LINE = "Couldn’t read this lesson just now."` — const, line 227
- `export function outcomeUnknown(error:` — function, line 231
- `export type LessonFrame = "screen" | "window"` — type, line 238
- `export interface LessonViewProps` — interface, line 240
- `export function LessonView(` — function, line 273
- `export const LESSON_FIGURE_COPY: Readonly<Record<Exclude<LessonFigureStatus, "shown">, string>> = Object.freeze(` — const, line 1329
- `export const LESSON_FIGURE_CONTRACT: FiguresContract = Object.freeze(` — const, line 1336

## Internal implementation anchors

- `let viewCount = 0` — let, line 56
- `const GOAL_STOPPED = "Finding these topics stopped. Select Find again."` — const, line 59
- `function newGoalRequestId(): string` — function, line 62
- `const TAP_LABELS = ["1", "2", "3", "4", "5"]` — const, line 109
- `const CLOSE_WORDS: Record<string, string> =` — const, line 110
- `function dueWords(due: string | null | undefined, now: number = Date.now()): string | null` — function, line 119
- `const day = new Date(`$` — const, line 121
- `const days = Math.round((day.getTime() - now) / 86_400_000)` — const, line 123
- `const MISSING_WORDS: Record<string, string> =` — const, line 129
- `const EXPOSED_WORDS: Record<string, string> =` — const, line 141
- `const when = dueWords(check.due, now)` — const, line 150
- `const newSituation = check.purpose === "transfer" ? ", in a new situation" : ""` — const, line 151
- `const details = (error.details ??` — const, line 233
- `const windowed = frame === "window"` — const, line 288
- `const framed = windowed ?` — const, line 290
- `const paused = useWindowPaused()` — const, line 292
- `const pausedRef = useRef(paused)` — const, line 293
- `const whenLive = useWhenLive()` — const, line 295
- `const hub = useListenerHub()` — const, line 296
- `const mounted = useRef(true)` — const, line 300
- `const readWhenLive = useCallback((lessonId: string)` — const, line 303
- `const onViewRef = useRef(onView)` — const, line 304
- `const viewRef = useRef<LessonViewDto | null>(null)` — const, line 306
- `const owner = useRef<string>("")` — const, line 307
- `const readLesson = useCallback((lessonId: string)` — const, line 311
- `const ticket = lessonRecovery.ticket()` — const, line 312
- `const setView = useCallback((next: LessonViewDto)` — const, line 319
- `const onBusyRef = useRef(onBusy)` — const, line 326
- `const lastFailure = useRef<"error" | "unavailable" | "unknown" | "refused" | null>(null)` — const, line 341
- `const activity = useRef<LessonActivityTracker | null>(null)` — const, line 354
- `const goalPoll = useRef<(()` — const, line 361
- `const goalRequest = useRef(0)` — const, line 363
- `const run = useCallback(async (input: LessonTurnInput, options:` — const, line 371
- `const ticket = lessonRecovery.ticket()` — const, line 381
- `const next = input.action === "open" && shareOpening ? await shareOpening(()` — const, line 385
- `const err = getCommandError(error)` — const, line 390
- `const code = err?.code ?? ""` — const, line 391
- `const message = err?.message ?? String(error)` — const, line 392
- `const existing = ((err?.details ??` — const, line 393
- `const details = (err?.details ??` — const, line 423
- `const saved = details.lesson_id ?? details.lessonId` — const, line 424
- `const lessonId = typeof saved === "string" && saved ? saved : input.action === "open" ? undefined : input.lessonId` — const, line 428
- `const lessonId = recover` — const, line 449
- `const sendStep = useCallback(async (input: LessonTurnInput, text: string, kind: UnresolvedKind, restore?: (text: string)` — const, line 459
- `const lessonId = input.lessonId` — const, line 461
- `const before = viewRef.current` — const, line 467
- `const shown = kind === "reply" || kind === "prediction"` — const, line 468
- `const step =` — const, line 471
- `const next = await run(input,` — const, line 472
- `let cancelled = false` — let, line 483
- `const start = ()` — const, line 484
- `const lessonId = view?.lessonId` — const, line 516
- `const openCheck = view?.openCheck ?? null` — const, line 517
- `const recoveryKey = lessonId ?? (entry.kind === "resume" ? entry.lessonId : null)` — const, line 519
- `const unresolved = useSyncExternalStore(lessonRecovery.subscribe, ()` — const, line 520
- `const unresolvedNow: UnresolvedState | null = unresolved ? unresolved.state : null` — const, line 522
- `const reservedBy = useSyncExternalStore(lessonRecovery.subscribe, ()` — const, line 523
- `const sendingElsewhere = Boolean(reservedBy && reservedBy !== owner.current)` — const, line 525
- `const held = Boolean(unresolved) || sendingElsewhere` — const, line 527
- `const activityLog = Boolean(view?.activityLog) && seenOpen` — const, line 532
- `const inForeground = ()` — const, line 536
- `const tracker = createLessonActivity(` — const, line 537
- `const onInput = ()` — const, line 542
- `const onForeground = ()` — const, line 543
- `const inputs = ["keydown", "pointerdown", "wheel", "scroll"] as const` — const, line 544
- `const removals = [ ...inputs.map((name)` — const, line 547
- `const savedCheck = openCheck?.submitted ?? null` — const, line 571
- `const probe = view?.probe ?? null` — const, line 578
- `const probeOpen = Boolean(probe && probe.status === "open" && !windowed)` — const, line 580
- `const probeWaiting = Boolean(probe && (probe.status === "waiting" || (probe.status === "open" && windowed)))` — const, line 581
- `const probeLockWaiting = Boolean(probe && probe.status === "waiting" && probe.heldBy === "lesson_lock" && !windowed)` — const, line 584
- `const savedProbe = probe?.submitted ?? null` — const, line 589
- `const timer = window.setTimeout(()` — const, line 600
- `const findGoal = useCallback(async ()` — const, line 606
- `const text = goalText.trim()` — const, line 607
- `const requestId = newGoalRequestId()` — const, line 615
- `const generation = goalRequest.current` — const, line 617
- `const settle = (job: LessonGoalJobDto): boolean` — const, line 618
- `const found = job.result` — const, line 622
- `const first = await api.lessonGoal(` — const, line 633
- `const done = settle(job)` — const, line 640
- `const err = getCommandError(error)` — const, line 647
- `const startTyped = useCallback(async ()` — const, line 662
- `const text = goalText.trim()` — const, line 663
- `const accepted = Object.entries(addTopics).filter(([, yes])` — const, line 665
- `const submitProbe = useCallback(async ()` — const, line 670
- `const teachAnyway = useCallback(async ()` — const, line 676
- `const send = useCallback(async ()` — const, line 681
- `const text = reply.trim()` — const, line 683
- `const submitCheck = useCallback(async ()` — const, line 688
- `const submitPrediction = useCallback(async ()` — const, line 695
- `const value = predictionAnswer.trim()` — const, line 697
- `const stop = useCallback(async ()` — const, line 703
- `const continueLesson = useCallback(async ()` — const, line 709
- `const id = lessonId ?? recoveryKey` — const, line 710
- `const next = await run(` — const, line 713
- `const sendAgain = useCallback(async ()` — const, line 721
- `const step = unresolved` — const, line 723
- `const again =` — const, line 725
- `const next = await run(step.input,` — const, line 727
- `const readOnly = entry.kind === "resume" && entry.readOnly === true` — const, line 736
- `const closeIt = useCallback(async ()` — const, line 737
- `const endButton = (className?: string)` — const, line 741
- `const readOnlyLine = readOnly && view && !view.closed ? ( <div role="status" data-testid="lesson-read-only" style=` — const, line 744
- `const startFresh = useCallback(async ()` — const, line 749
- `const learningObjectIds = view?.learningObjectIds ?? []` — const, line 750
- `const feed = useMemo(()` — const, line 755
- `const title = entry.kind === "open" ? entry.title : undefined` — const, line 760
- `const heading = view?.goal ?? title ?? null` — const, line 761
- `const goalStart = entry.kind === "typed" && !view ? ( <section data-testid="lesson-goal-start"> <label htmlFor="lesson-goal-text" style=` — const, line 764
- `const startFreshAction = view && view.closed && view.closeReason === "protection_changed" && view.learningObjectIds?.length && (!windowed || onStartFresh) ? ( <div style=` — const, line 828
- `const probeSections = ( <>` — const, line 839
- `const waitLine = busy ? ( busyFor === "goal" ? <Waiting testId="lesson-wait" line=` — const, line 897
- `const retryStands = Boolean(unavailable && retry)` — const, line 909
- `const continuing = Boolean(view && !view.closed && !readOnly && view.awaitingTeacher && !retryStands && !busy && !unresolved && !sendingElsewhere)` — const, line 910
- `const continueBlock = (primary: boolean)` — const, line 912
- `const buttonClass = (primary: boolean)` — const, line 925
- `const unsentCopy = unresolved && unresolvedNow ? (unresolvedNow === "not_sent" && unresolved.reason === "lessons_unavailable" ? UNSENT_COPY.not_sent_unavailable : UNSENT_COPY[unresolvedNow]) : null` — const, line 929
- `const unresolvedBlock = (primary: boolean)` — const, line 932
- `const heldBlock = sendingElsewhere && !unresolved && !readOnly ? ( <div role="status" data-testid="lesson-held" style=` — const, line 965
- `const openingUnsureBlock = openingUnsure && !busy ? ( <section role="status" data-testid="lesson-opening-unsure" style=` — const, line 969
- `const readFailedBlock = readFailed && !busy ? ( <div role="status" data-testid="lesson-read-failed" style=` — const, line 982
- `const plan = view?.plan ?? []` — const, line 994
- `const step = stepOfPlan(plan)` — const, line 995
- `const current = step ? plan[step.at - 1] : null` — const, line 996
- `const closed = Boolean(view?.closed)` — const, line 997
- `const answering = Boolean(view && !closed && ((openCheck && checkOpen) || probeOpen))` — const, line 998
- `const predicting = Boolean(view && !closed && view.openPrediction)` — const, line 999
- `const retrying = Boolean(unavailable && retry)` — const, line 1000
- `const answerIsPrimary = !retrying && answering && !held` — const, line 1003
- `const sayIsPrimary = !retrying && !answering && predicting && !held` — const, line 1004
- `const continueIsPrimary = !retrying && !answering && !predicting && continuing` — const, line 1005
- `const unresolvedIsPrimary = !retrying && !readOnly && (unresolvedNow === "unconfirmed" || unresolvedNow === "recorded" || unresolvedNow === "not_sent")` — const, line 1006
- `const sendIsPrimary = !answering && !predicting && !retrying && !continuing && !unresolved` — const, line 1008
- `const look = WINDOW_LOOK` — const, line 1166
- `function LessonRoot(` — function, line 1297
- `const PLAN_HEADING: CSSProperties =` — const, line 1308
- `type Look = Record<"bar" | "body" | "article" | "plan",` — type, line 1313
- `const WINDOW_LOOK: Look =` — const, line 1315
- `function Prose(` — function, line 1323
- `function useLessonFigureCtl(figure: FigureViewDto): FiguresCtl` — function, line 1339
- `function LessonFigure(` — function, line 1364
- `const shown = useMemo(()` — const, line 1366
- `const ctl = useLessonFigureCtl(shown)` — const, line 1367
- `function OutlineList(` — function, line 1372
- `function FeedEntry(` — function, line 1386
- `const open = item.checkRef === openCheckRef` — const, line 1455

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
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `FigureViewDto`, `LessonDelayedCheckDto`, `LessonFeedEntryDto`, `LessonFigureStatus`, `LessonGoalDto`, `LessonGoalJobDto`, `LessonTurnInput`, `LessonViewDto`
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
- [[Reference/Desktop/TypeScript/screens/lessonRecovery|src/screens/lessonRecovery.ts]] — import-or-re-export; imports `NotSentReason`, `UnresolvedKind`, `UnresolvedState`, `learnerCount`, `lessonRecovery`, `questionRef`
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
- [apps/learnloop-tauri/src/screens/LessonScreen.continue.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonScreen.continue.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/LessonScreen.busy.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonScreen.busy.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [tests/test_teacher_te6_screen.py](../../../../../../tests/test_teacher_te6_screen.py) — cross-boundary name contract: references uniquely owned exported name `LessonView`; it does **not** directly execute this source module.

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/LessonView.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonView.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
