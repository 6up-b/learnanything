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
| Source lines | 1659 |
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
- `export const PROBE_POLL_MS = DIAGNOSIS_POLL_MS` — const, line 106
- `export const PROBE_LOCK_WAITING = "A quick question is waiting. It appears here as soon as the teacher has finished writing."` — const, line 108
- `export function delayedCheckWords(check: Pick<LessonDelayedCheckDto, "purpose" | "due" | "state" | "reason">, now: number = Date.now()): string` — function, line 149
- `export const READ_ONLY_LINE = "Lessons are switched off: you can read this lesson or close it."` — const, line 172
- `export const NO_LATER_CHECK = "No later cold check could be set this time."` — const, line 175
- `export const CONTINUE_COPY = Object.freeze(` — const, line 179
- `export const UNSENT_COPY = Object.freeze(` — const, line 187
- `export const OPENING_UNSURE_COPY = Object.freeze(` — const, line 244
- `export const READ_FAILED_LINE = "Couldn’t read this lesson just now."` — const, line 251
- `export function outcomeUnknown(error:` — function, line 255
- `export type LessonFrame = "screen" | "window"` — type, line 287
- `export interface LessonViewProps` — interface, line 289
- `export function LessonView(` — function, line 322
- `export const LESSON_FIGURE_COPY: Readonly<Record<Exclude<LessonFigureStatus, "shown">, string>> = Object.freeze(` — const, line 1454
- `export const LESSON_FIGURE_CONTRACT: FiguresContract = Object.freeze(` — const, line 1461

## Internal implementation anchors

- `type UnresolvedStep, } from "./lessonRecovery"` — type, line 53
- `let viewCount = 0` — let, line 57
- `const GOAL_STOPPED = "Finding these topics stopped. Select Find again."` — const, line 60
- `function newGoalRequestId(): string` — function, line 63
- `const TAP_LABELS = ["1", "2", "3", "4", "5"]` — const, line 110
- `const CLOSE_WORDS: Record<string, string> =` — const, line 111
- `function dueWords(due: string | null | undefined, now: number = Date.now()): string | null` — function, line 120
- `const day = new Date(`$` — const, line 122
- `const days = Math.round((day.getTime() - now) / 86_400_000)` — const, line 124
- `const MISSING_WORDS: Record<string, string> =` — const, line 130
- `const EXPOSED_WORDS: Record<string, string> =` — const, line 142
- `const when = dueWords(check.due, now)` — const, line 151
- `const newSituation = check.purpose === "transfer" ? ", in a new situation" : ""` — const, line 152
- `function returnedCopy(disposition: string | null | undefined):` — function, line 234
- `const details = (error.details ??` — const, line 257
- `function unsentWords(step: UnresolvedStep):` — function, line 262
- `function savedInField(input: LessonPendingInputDto, shown: LessonViewDto | null, pendingIds: Map<string,` — function, line 272
- `const answer = String(input.payload?.answer ?? "")` — const, line 275
- `const check = input.action === "answer_check" && shown.openCheck && shown.openCheck.checkRef === input.ref.checkRef && shown.openCheck.submitted?.answer === answer ? shown.openCheck.checkRef : null` — const, line 276
- `const probe = input.action === "answer_probe" && shown.probe && shown.probe.probeRef === input.ref.probeRef && shown.probe.submitted?.answer === answer ? shown.probe.probeRef : null` — const, line 278
- `const ref = check ?? probe` — const, line 280
- `const windowed = frame === "window"` — const, line 337
- `const framed = windowed ?` — const, line 339
- `const paused = useWindowPaused()` — const, line 341
- `const pausedRef = useRef(paused)` — const, line 342
- `const whenLive = useWhenLive()` — const, line 344
- `const hub = useListenerHub()` — const, line 345
- `const mounted = useRef(true)` — const, line 349
- `const readWhenLive = useCallback((lessonId: string)` — const, line 352
- `const onViewRef = useRef(onView)` — const, line 353
- `const viewRef = useRef<LessonViewDto | null>(null)` — const, line 355
- `const owner = useRef<string>("")` — const, line 356
- `const pendingIds = useRef(new Map<string,` — const, line 362
- `const restored = useRef(new Set<string>())` — const, line 365
- `const checkOutbox = useCallback((lessonId: string, shown: LessonViewDto | null)` — const, line 366
- `const step = lessonRecovery.get(lessonId)` — const, line 367
- `const asking = step && step.state === "checking" && step.input.requestId ? [step.input.requestId] : []` — const, line 368
- `const ticket = lessonRecovery.ticket()` — const, line 371
- `const inputs = found.inputs ?? []` — const, line 376
- `const readLesson = useCallback((lessonId: string)` — const, line 386
- `const setView = useCallback((next: LessonViewDto)` — const, line 393
- `const onBusyRef = useRef(onBusy)` — const, line 400
- `const lastFailure = useRef<"error" | "unavailable" | "unknown" | "refused" | "returned" | null>(null)` — const, line 416
- `const lastInput = useRef<string | null>(null)` — const, line 418
- `const activity = useRef<LessonActivityTracker | null>(null)` — const, line 431
- `const goalPoll = useRef<(()` — const, line 438
- `const goalRequest = useRef(0)` — const, line 440
- `const run = useCallback(async (input: LessonTurnInput, options:` — const, line 448
- `const sending: LessonTurnInput = input.requestId ? input :` — const, line 453
- `const next = input.action === "open" && shareOpening ? await shareOpening(()` — const, line 465
- `const held = next.input && next.input.state && ["journaled", "done", "settled"].includes(next.input.state)` — const, line 467
- `const err = getCommandError(error)` — const, line 472
- `const code = err?.code ?? ""` — const, line 473
- `const message = err?.message ?? String(error)` — const, line 474
- `const failed = (err?.details ??` — const, line 475
- `const existing = failed.lesson_id` — const, line 477
- `const details = (err?.details ??` — const, line 517
- `const saved = details.lesson_id ?? details.lessonId` — const, line 518
- `const lessonId = typeof saved === "string" && saved ? saved : input.action === "open" ? undefined : input.lessonId` — const, line 522
- `const lessonId = recover` — const, line 544
- `const sendStep = useCallback(async (input: LessonTurnInput, text: string, kind: UnresolvedKind, restore?: (text: string)` — const, line 554
- `const lessonId = input.lessonId` — const, line 556
- `const before = viewRef.current` — const, line 562
- `const ref = questionRef(kind, before)` — const, line 563
- `const key = `$` — const, line 566
- `const prior = kind === "check" || kind === "probe" ? pendingIds.current.get(key) : undefined` — const, line 567
- `const sending: LessonTurnInput =` — const, line 568
- `const shown = kind === "reply" || kind === "prediction"` — const, line 570
- `const step =` — const, line 573
- `const next = await run(sending,` — const, line 574
- `let cancelled = false` — let, line 590
- `const start = ()` — const, line 591
- `const lessonId = view?.lessonId` — const, line 623
- `const openCheck = view?.openCheck ?? null` — const, line 624
- `const recoveryKey = lessonId ?? (entry.kind === "resume" ? entry.lessonId : null)` — const, line 626
- `const unresolved = useSyncExternalStore(lessonRecovery.subscribe, ()` — const, line 627
- `const unresolvedNow: UnresolvedState | null = unresolved ? unresolved.state : null` — const, line 629
- `const reservedBy = useSyncExternalStore(lessonRecovery.subscribe, ()` — const, line 630
- `const sendingElsewhere = Boolean(reservedBy && reservedBy !== owner.current)` — const, line 632
- `const held = Boolean(unresolved) || sendingElsewhere` — const, line 634
- `const activityLog = Boolean(view?.activityLog) && seenOpen` — const, line 639
- `const inForeground = ()` — const, line 643
- `const tracker = createLessonActivity(` — const, line 644
- `const onInput = ()` — const, line 649
- `const onForeground = ()` — const, line 650
- `const inputs = ["keydown", "pointerdown", "wheel", "scroll"] as const` — const, line 651
- `const removals = [ ...inputs.map((name)` — const, line 654
- `const savedCheck = openCheck?.submitted ?? null` — const, line 678
- `const probe = view?.probe ?? null` — const, line 685
- `const probeOpen = Boolean(probe && probe.status === "open" && !windowed)` — const, line 687
- `const probeWaiting = Boolean(probe && (probe.status === "waiting" || (probe.status === "open" && windowed)))` — const, line 688
- `const probeLockWaiting = Boolean(probe && probe.status === "waiting" && probe.heldBy === "lesson_lock" && !windowed)` — const, line 691
- `const savedProbe = probe?.submitted ?? null` — const, line 696
- `const timer = window.setTimeout(()` — const, line 707
- `const findGoal = useCallback(async ()` — const, line 713
- `const text = goalText.trim()` — const, line 714
- `const requestId = newGoalRequestId()` — const, line 722
- `const generation = goalRequest.current` — const, line 724
- `const settle = (job: LessonGoalJobDto): boolean` — const, line 725
- `const found = job.result` — const, line 729
- `const first = await api.lessonGoal(` — const, line 740
- `const done = settle(job)` — const, line 747
- `const err = getCommandError(error)` — const, line 754
- `const startTyped = useCallback(async ()` — const, line 769
- `const text = goalText.trim()` — const, line 770
- `const accepted = Object.entries(addTopics).filter(([, yes])` — const, line 772
- `const submitProbe = useCallback(async ()` — const, line 777
- `const teachAnyway = useCallback(async ()` — const, line 783
- `const send = useCallback(async ()` — const, line 789
- `const text = reply.trim()` — const, line 791
- `const revision = viewRef.current?.revision` — const, line 794
- `const submitCheck = useCallback(async ()` — const, line 799
- `const submitPrediction = useCallback(async ()` — const, line 806
- `const value = predictionAnswer.trim()` — const, line 808
- `const predictionRef = viewRef.current?.openPrediction?.predictionRef` — const, line 811
- `const stop = useCallback(async ()` — const, line 816
- `const continueLesson = useCallback(async ()` — const, line 821
- `const id = lessonId ?? recoveryKey` — const, line 822
- `const sendAgain = useCallback(async ()` — const, line 833
- `const step = unresolved` — const, line 835
- `const revision = viewRef.current?.revision` — const, line 837
- `const input: LessonTurnInput = step.state !== "returned" ? step.input :` — const, line 838
- `const again =` — const, line 842
- `const next = await run(input,` — const, line 843
- `const discard = useCallback(async ()` — const, line 853
- `const step = unresolved` — const, line 854
- `const readOnly = entry.kind === "resume" && entry.readOnly === true` — const, line 869
- `const closeIt = useCallback(async ()` — const, line 870
- `const endButton = (className?: string)` — const, line 874
- `const readOnlyLine = readOnly && view && !view.closed ? ( <div role="status" data-testid="lesson-read-only" style=` — const, line 877
- `const startFresh = useCallback(async ()` — const, line 882
- `const learningObjectIds = view?.learningObjectIds ?? []` — const, line 883
- `const feed = useMemo(()` — const, line 888
- `const title = entry.kind === "open" ? entry.title : undefined` — const, line 893
- `const heading = view?.goal ?? title ?? null` — const, line 894
- `const goalStart = entry.kind === "typed" && !view ? ( <section data-testid="lesson-goal-start"> <label htmlFor="lesson-goal-text" style=` — const, line 897
- `const startFreshAction = view && view.closed && view.closeReason === "protection_changed" && view.learningObjectIds?.length && (!windowed || onStartFresh) ? ( <div style=` — const, line 961
- `const probeSections = ( <>` — const, line 972
- `const waitLine = busy ? ( busyFor === "goal" ? <Waiting testId="lesson-wait" line=` — const, line 1030
- `const retryStands = Boolean(unavailable && retry)` — const, line 1042
- `const continuing = Boolean(view && !view.closed && !readOnly && view.awaitingTeacher && !retryStands && !busy && !unresolved && !sendingElsewhere)` — const, line 1043
- `const continueBlock = (primary: boolean)` — const, line 1045
- `const buttonClass = (primary: boolean)` — const, line 1058
- `const unsentCopy = unresolved && unresolvedNow ? unsentWords(unresolved) : null` — const, line 1062
- `const unresolvedBlock = (primary: boolean)` — const, line 1063
- `const heldBlock = sendingElsewhere && !unresolved && !readOnly ? ( <div role="status" data-testid="lesson-held" style=` — const, line 1091
- `const openingUnsureBlock = openingUnsure && !busy ? ( <section role="status" data-testid="lesson-opening-unsure" style=` — const, line 1095
- `const readFailedBlock = readFailed && !busy ? ( <div role="status" data-testid="lesson-read-failed" style=` — const, line 1108
- `const plan = view?.plan ?? []` — const, line 1120
- `const step = stepOfPlan(plan)` — const, line 1121
- `const current = step ? plan[step.at - 1] : null` — const, line 1122
- `const closed = Boolean(view?.closed)` — const, line 1123
- `const answering = Boolean(view && !closed && ((openCheck && checkOpen) || probeOpen))` — const, line 1124
- `const predicting = Boolean(view && !closed && view.openPrediction)` — const, line 1125
- `const retrying = Boolean(unavailable && retry)` — const, line 1126
- `const answerIsPrimary = !retrying && answering && !held` — const, line 1129
- `const sayIsPrimary = !retrying && !answering && predicting && !held` — const, line 1130
- `const continueIsPrimary = !retrying && !answering && !predicting && continuing` — const, line 1131
- `const unresolvedIsPrimary = !retrying && !readOnly && Boolean(unresolved && resendable(unresolved))` — const, line 1132
- `const sendIsPrimary = !answering && !predicting && !retrying && !continuing && !unresolved` — const, line 1133
- `const look = WINDOW_LOOK` — const, line 1291
- `function LessonRoot(` — function, line 1422
- `const PLAN_HEADING: CSSProperties =` — const, line 1433
- `type Look = Record<"bar" | "body" | "article" | "plan",` — type, line 1438
- `const WINDOW_LOOK: Look =` — const, line 1440
- `function Prose(` — function, line 1448
- `function useLessonFigureCtl(figure: FigureViewDto): FiguresCtl` — function, line 1464
- `function LessonFigure(` — function, line 1489
- `const shown = useMemo(()` — const, line 1491
- `const ctl = useLessonFigureCtl(shown)` — const, line 1492
- `function OutlineList(` — function, line 1497
- `function FeedEntry(` — function, line 1511
- `const open = item.checkRef === openCheckRef` — const, line 1580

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
- [[Reference/Desktop/TypeScript/screens/lessonRecovery|src/screens/lessonRecovery.ts]] — import-or-re-export; imports `NotSentReason`, `UnresolvedKind`, `UnresolvedState`, `UnresolvedStep`, `lessonRecovery`, `newRequestId`, `questionRef`, `resendable`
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
- [apps/learnloop-tauri/src/screens/LessonScreen.inputs.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonScreen.inputs.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/LessonScreen.continue.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonScreen.continue.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/LessonScreen.busy.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonScreen.busy.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/LessonView.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonView.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
