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
| Source lines | 1496 |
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
- `export function delayedCheckWords(check: Pick<LessonDelayedCheckDto, "purpose" | "due" | "state" | "reason">, now: number = Date.now()): string` — function, line 146
- `export const READ_ONLY_LINE = "Lessons are switched off: you can read this lesson or close it."` — const, line 169
- `export const NO_LATER_CHECK = "No later cold check could be set this time."` — const, line 172
- `export const CONTINUE_COPY = Object.freeze(` — const, line 176
- `export const UNSENT_COPY = Object.freeze(` — const, line 184
- `export const OPENING_UNSURE_COPY = Object.freeze(` — const, line 208
- `export const READ_FAILED_LINE = "Couldn’t read this lesson just now."` — const, line 215
- `export function outcomeUnknown(error:` — function, line 219
- `export type LessonFrame = "screen" | "window"` — type, line 226
- `export interface LessonViewProps` — interface, line 228
- `export function LessonView(` — function, line 261
- `export const LESSON_FIGURE_COPY: Readonly<Record<Exclude<LessonFigureStatus, "shown">, string>> = Object.freeze(` — const, line 1291
- `export const LESSON_FIGURE_CONTRACT: FiguresContract = Object.freeze(` — const, line 1298

## Internal implementation anchors

- `let viewCount = 0` — let, line 56
- `const GOAL_STOPPED = "Finding these topics stopped. Select Find again."` — const, line 59
- `function newGoalRequestId(): string` — function, line 62
- `const TAP_LABELS = ["1", "2", "3", "4", "5"]` — const, line 107
- `const CLOSE_WORDS: Record<string, string> =` — const, line 108
- `function dueWords(due: string | null | undefined, now: number = Date.now()): string | null` — function, line 117
- `const day = new Date(`$` — const, line 119
- `const days = Math.round((day.getTime() - now) / 86_400_000)` — const, line 121
- `const MISSING_WORDS: Record<string, string> =` — const, line 127
- `const EXPOSED_WORDS: Record<string, string> =` — const, line 139
- `const when = dueWords(check.due, now)` — const, line 148
- `const newSituation = check.purpose === "transfer" ? ", in a new situation" : ""` — const, line 149
- `const details = (error.details ??` — const, line 221
- `const windowed = frame === "window"` — const, line 276
- `const framed = windowed ?` — const, line 278
- `const paused = useWindowPaused()` — const, line 280
- `const pausedRef = useRef(paused)` — const, line 281
- `const whenLive = useWhenLive()` — const, line 283
- `const hub = useListenerHub()` — const, line 284
- `const mounted = useRef(true)` — const, line 288
- `const readWhenLive = useCallback((lessonId: string)` — const, line 291
- `const onViewRef = useRef(onView)` — const, line 292
- `const viewRef = useRef<LessonViewDto | null>(null)` — const, line 294
- `const owner = useRef<string>("")` — const, line 295
- `const readLesson = useCallback((lessonId: string)` — const, line 299
- `const ticket = lessonRecovery.ticket()` — const, line 300
- `const setView = useCallback((next: LessonViewDto)` — const, line 307
- `const onBusyRef = useRef(onBusy)` — const, line 314
- `const lastFailure = useRef<"error" | "unavailable" | "unknown" | null>(null)` — const, line 328
- `const activity = useRef<LessonActivityTracker | null>(null)` — const, line 341
- `const goalPoll = useRef<(()` — const, line 348
- `const run = useCallback(async (input: LessonTurnInput, options:` — const, line 356
- `const ticket = lessonRecovery.ticket()` — const, line 365
- `const next = input.action === "open" && shareOpening ? await shareOpening(()` — const, line 369
- `const err = getCommandError(error)` — const, line 374
- `const code = err?.code ?? ""` — const, line 375
- `const message = err?.message ?? String(error)` — const, line 376
- `const existing = ((err?.details ??` — const, line 377
- `const details = (err?.details ??` — const, line 400
- `const saved = details.lesson_id ?? details.lessonId` — const, line 401
- `const lessonId = typeof saved === "string" && saved ? saved : input.action === "open" ? undefined : input.lessonId` — const, line 405
- `const lessonId = recover` — const, line 426
- `const sendStep = useCallback(async (input: LessonTurnInput, text: string, kind: UnresolvedKind, restore?: (text: string)` — const, line 436
- `const lessonId = input.lessonId` — const, line 438
- `const before = viewRef.current` — const, line 444
- `const shown = kind === "reply" || kind === "prediction"` — const, line 445
- `const next = await run(input,` — const, line 448
- `let cancelled = false` — let, line 460
- `const start = ()` — const, line 461
- `const lessonId = view?.lessonId` — const, line 493
- `const openCheck = view?.openCheck ?? null` — const, line 494
- `const recoveryKey = lessonId ?? (entry.kind === "resume" ? entry.lessonId : null)` — const, line 496
- `const unresolved = useSyncExternalStore(lessonRecovery.subscribe, ()` — const, line 497
- `const unresolvedNow: UnresolvedState | null = unresolved ? unresolved.state : null` — const, line 499
- `const reservedBy = useSyncExternalStore(lessonRecovery.subscribe, ()` — const, line 500
- `const sendingElsewhere = Boolean(reservedBy && reservedBy !== owner.current)` — const, line 502
- `const held = Boolean(unresolved) || sendingElsewhere` — const, line 504
- `const activityLog = Boolean(view?.activityLog) && seenOpen` — const, line 509
- `const inForeground = ()` — const, line 513
- `const tracker = createLessonActivity(` — const, line 514
- `const onInput = ()` — const, line 519
- `const onForeground = ()` — const, line 520
- `const inputs = ["keydown", "pointerdown", "wheel", "scroll"] as const` — const, line 521
- `const removals = [ ...inputs.map((name)` — const, line 524
- `const savedCheck = openCheck?.submitted ?? null` — const, line 548
- `const probe = view?.probe ?? null` — const, line 555
- `const probeOpen = Boolean(probe && probe.status === "open" && !windowed)` — const, line 557
- `const probeWaiting = Boolean(probe && (probe.status === "waiting" || (probe.status === "open" && windowed)))` — const, line 558
- `const savedProbe = probe?.submitted ?? null` — const, line 563
- `const timer = window.setTimeout(()` — const, line 573
- `const findGoal = useCallback(async ()` — const, line 579
- `const text = goalText.trim()` — const, line 580
- `const requestId = newGoalRequestId()` — const, line 588
- `const settle = (job: LessonGoalJobDto): boolean` — const, line 589
- `const found = job.result` — const, line 592
- `const first = await api.lessonGoal(` — const, line 603
- `const done = settle(job)` — const, line 609
- `const err = getCommandError(error)` — const, line 616
- `const startTyped = useCallback(async ()` — const, line 630
- `const text = goalText.trim()` — const, line 631
- `const accepted = Object.entries(addTopics).filter(([, yes])` — const, line 633
- `const submitProbe = useCallback(async ()` — const, line 638
- `const teachAnyway = useCallback(async ()` — const, line 644
- `const send = useCallback(async ()` — const, line 649
- `const text = reply.trim()` — const, line 651
- `const submitCheck = useCallback(async ()` — const, line 656
- `const submitPrediction = useCallback(async ()` — const, line 663
- `const value = predictionAnswer.trim()` — const, line 665
- `const stop = useCallback(async ()` — const, line 671
- `const continueLesson = useCallback(async ()` — const, line 677
- `const id = lessonId ?? recoveryKey` — const, line 678
- `const next = await run(` — const, line 681
- `const sendAgain = useCallback(async ()` — const, line 689
- `const step = unresolved` — const, line 691
- `const next = await run(step.input,` — const, line 693
- `const readOnly = entry.kind === "resume" && entry.readOnly === true` — const, line 703
- `const closeIt = useCallback(async ()` — const, line 704
- `const endButton = (className?: string)` — const, line 708
- `const readOnlyLine = readOnly && view && !view.closed ? ( <div role="status" data-testid="lesson-read-only" style=` — const, line 711
- `const startFresh = useCallback(async ()` — const, line 716
- `const learningObjectIds = view?.learningObjectIds ?? []` — const, line 717
- `const feed = useMemo(()` — const, line 722
- `const title = entry.kind === "open" ? entry.title : undefined` — const, line 727
- `const heading = view?.goal ?? title ?? null` — const, line 728
- `const goalStart = entry.kind === "typed" && !view ? ( <section data-testid="lesson-goal-start"> <label htmlFor="lesson-goal-text" style=` — const, line 731
- `const startFreshAction = view && view.closed && view.closeReason === "protection_changed" && view.learningObjectIds?.length && (!windowed || onStartFresh) ? ( <div style=` — const, line 795
- `const probeSections = ( <>` — const, line 806
- `const waitLine = busy ? ( busyFor === "goal" ? <Waiting testId="lesson-wait" line=` — const, line 864
- `const retryStands = Boolean(unavailable && retry)` — const, line 876
- `const continuing = Boolean(view && !view.closed && !readOnly && view.awaitingTeacher && !retryStands && !busy && !unresolved && !sendingElsewhere)` — const, line 877
- `const continueBlock = (primary: boolean)` — const, line 879
- `const buttonClass = (primary: boolean)` — const, line 892
- `const unresolvedBlock = (primary: boolean)` — const, line 895
- `const heldBlock = sendingElsewhere && !unresolved && !readOnly ? ( <div role="status" data-testid="lesson-held" style=` — const, line 928
- `const openingUnsureBlock = openingUnsure && !busy ? ( <section role="status" data-testid="lesson-opening-unsure" style=` — const, line 932
- `const readFailedBlock = readFailed && !busy ? ( <div role="status" data-testid="lesson-read-failed" style=` — const, line 945
- `const plan = view?.plan ?? []` — const, line 957
- `const step = stepOfPlan(plan)` — const, line 958
- `const current = step ? plan[step.at - 1] : null` — const, line 959
- `const closed = Boolean(view?.closed)` — const, line 960
- `const answering = Boolean(view && !closed && ((openCheck && checkOpen) || probeOpen))` — const, line 961
- `const predicting = Boolean(view && !closed && view.openPrediction)` — const, line 962
- `const retrying = Boolean(unavailable && retry)` — const, line 963
- `const answerIsPrimary = !retrying && answering && !held` — const, line 966
- `const sayIsPrimary = !retrying && !answering && predicting && !held` — const, line 967
- `const continueIsPrimary = !retrying && !answering && !predicting && continuing` — const, line 968
- `const unresolvedIsPrimary = !retrying && !readOnly && (unresolvedNow === "unconfirmed" || unresolvedNow === "recorded")` — const, line 969
- `const sendIsPrimary = !answering && !predicting && !retrying && !continuing && !unresolved` — const, line 970
- `const look = WINDOW_LOOK` — const, line 1128
- `function LessonRoot(` — function, line 1259
- `const PLAN_HEADING: CSSProperties =` — const, line 1270
- `type Look = Record<"bar" | "body" | "article" | "plan",` — type, line 1275
- `const WINDOW_LOOK: Look =` — const, line 1277
- `function Prose(` — function, line 1285
- `function useLessonFigureCtl(figure: FigureViewDto): FiguresCtl` — function, line 1301
- `function LessonFigure(` — function, line 1326
- `const shown = useMemo(()` — const, line 1328
- `const ctl = useLessonFigureCtl(shown)` — const, line 1329
- `function OutlineList(` — function, line 1334
- `function FeedEntry(` — function, line 1348
- `const open = item.checkRef === openCheckRef` — const, line 1417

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
- [[Reference/Desktop/TypeScript/screens/lessonRecovery|src/screens/lessonRecovery.ts]] — import-or-re-export; imports `UnresolvedKind`, `UnresolvedState`, `learnerCount`, `lessonRecovery`, `questionRef`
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
- [apps/learnloop-tauri/src/screens/LessonScreen.readOnly.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonScreen.readOnly.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/LessonScreen.continue.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonScreen.continue.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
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
