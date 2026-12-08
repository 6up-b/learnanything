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
| Source lines | 1400 |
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

- `export type LessonEntry = |` — type, line 73
- `export const PROBE_POLL_MS = DIAGNOSIS_POLL_MS` — const, line 89
- `export function delayedCheckWords(check: Pick<LessonDelayedCheckDto, "purpose" | "due" | "state" | "reason">, now: number = Date.now()): string` — function, line 130
- `export const READ_ONLY_LINE = "Lessons are switched off: you can read this lesson or close it."` — const, line 153
- `export const NO_LATER_CHECK = "No later cold check could be set this time."` — const, line 156
- `export const CONTINUE_COPY = Object.freeze(` — const, line 160
- `export const UNSENT_COPY = Object.freeze(` — const, line 168
- `export const OPENING_UNSURE_COPY = Object.freeze(` — const, line 190
- `export const READ_FAILED_LINE = "Couldn’t read this lesson just now."` — const, line 197
- `export function outcomeUnknown(error:` — function, line 201
- `export type LessonFrame = "screen" | "window"` — type, line 208
- `export interface LessonViewProps` — interface, line 210
- `export function LessonView(` — function, line 243
- `export const LESSON_FIGURE_COPY: Readonly<Record<Exclude<LessonFigureStatus, "shown">, string>> = Object.freeze(` — const, line 1195
- `export const LESSON_FIGURE_CONTRACT: FiguresContract = Object.freeze(` — const, line 1202

## Internal implementation anchors

- `const TAP_LABELS = ["1", "2", "3", "4", "5"]` — const, line 91
- `const CLOSE_WORDS: Record<string, string> =` — const, line 92
- `function dueWords(due: string | null | undefined, now: number = Date.now()): string | null` — function, line 101
- `const day = new Date(`$` — const, line 103
- `const days = Math.round((day.getTime() - now) / 86_400_000)` — const, line 105
- `const MISSING_WORDS: Record<string, string> =` — const, line 111
- `const EXPOSED_WORDS: Record<string, string> =` — const, line 123
- `const when = dueWords(check.due, now)` — const, line 132
- `const newSituation = check.purpose === "transfer" ? ", in a new situation" : ""` — const, line 133
- `const details = (error.details ??` — const, line 203
- `const windowed = frame === "window"` — const, line 258
- `const framed = windowed ?` — const, line 260
- `const paused = useWindowPaused()` — const, line 262
- `const pausedRef = useRef(paused)` — const, line 263
- `const whenLive = useWhenLive()` — const, line 265
- `const hub = useListenerHub()` — const, line 266
- `const mounted = useRef(true)` — const, line 270
- `const readWhenLive = useCallback((lessonId: string)` — const, line 273
- `const onViewRef = useRef(onView)` — const, line 274
- `const viewRef = useRef<LessonViewDto | null>(null)` — const, line 276
- `const setView = useCallback((next: LessonViewDto)` — const, line 277
- `const onBusyRef = useRef(onBusy)` — const, line 286
- `const lastFailure = useRef<"error" | "unavailable" | "unknown" | null>(null)` — const, line 300
- `const activity = useRef<LessonActivityTracker | null>(null)` — const, line 313
- `const run = useCallback(async (input: LessonTurnInput, options:` — const, line 325
- `const next = input.action === "open" && shareOpening ? await shareOpening(()` — const, line 337
- `const err = getCommandError(error)` — const, line 341
- `const code = err?.code ?? ""` — const, line 342
- `const message = err?.message ?? String(error)` — const, line 343
- `const existing = ((err?.details ??` — const, line 344
- `const details = (err?.details ??` — const, line 367
- `const saved = details.lesson_id ?? details.lessonId` — const, line 368
- `const lessonId = typeof saved === "string" && saved ? saved : input.action === "open" ? undefined : input.lessonId` — const, line 372
- `const lessonId = recover` — const, line 393
- `const sendStep = useCallback(async (input: LessonTurnInput, text: string, kind: UnresolvedKind, restore?: (text: string)` — const, line 403
- `const lessonId = input.lessonId` — const, line 405
- `const before = viewRef.current` — const, line 406
- `const shown = kind === "reply" || kind === "prediction"` — const, line 407
- `const next = await run(input,` — const, line 409
- `let cancelled = false` — let, line 418
- `const start = ()` — const, line 419
- `const lessonId = view?.lessonId` — const, line 451
- `const openCheck = view?.openCheck ?? null` — const, line 452
- `const recoveryKey = lessonId ?? (entry.kind === "resume" ? entry.lessonId : null)` — const, line 454
- `const unresolved = useSyncExternalStore(lessonRecovery.subscribe, ()` — const, line 455
- `const unresolvedNow: UnresolvedState | null = unresolved ? unresolvedState(unresolved, view) : null` — const, line 456
- `const held = Boolean(unresolved)` — const, line 462
- `const activityLog = Boolean(view?.activityLog) && seenOpen` — const, line 467
- `const inForeground = ()` — const, line 471
- `const tracker = createLessonActivity(` — const, line 472
- `const onInput = ()` — const, line 477
- `const onForeground = ()` — const, line 478
- `const inputs = ["keydown", "pointerdown", "wheel", "scroll"] as const` — const, line 479
- `const removals = [ ...inputs.map((name)` — const, line 482
- `const savedCheck = openCheck?.submitted ?? null` — const, line 506
- `const probe = view?.probe ?? null` — const, line 513
- `const probeOpen = Boolean(probe && probe.status === "open" && !windowed)` — const, line 515
- `const probeWaiting = Boolean(probe && (probe.status === "waiting" || (probe.status === "open" && windowed)))` — const, line 516
- `const savedProbe = probe?.submitted ?? null` — const, line 521
- `const timer = window.setTimeout(()` — const, line 531
- `const findGoal = useCallback(async ()` — const, line 537
- `const text = goalText.trim()` — const, line 538
- `const found = await api.lessonGoal(` — const, line 543
- `const startTyped = useCallback(async ()` — const, line 554
- `const text = goalText.trim()` — const, line 555
- `const accepted = Object.entries(addTopics).filter(([, yes])` — const, line 557
- `const submitProbe = useCallback(async ()` — const, line 562
- `const teachAnyway = useCallback(async ()` — const, line 568
- `const send = useCallback(async ()` — const, line 573
- `const text = reply.trim()` — const, line 575
- `const submitCheck = useCallback(async ()` — const, line 580
- `const submitPrediction = useCallback(async ()` — const, line 587
- `const value = predictionAnswer.trim()` — const, line 589
- `const stop = useCallback(async ()` — const, line 595
- `const continueLesson = useCallback(async ()` — const, line 601
- `const next = await run(` — const, line 603
- `const sendAgain = useCallback(async ()` — const, line 608
- `const step = unresolved` — const, line 610
- `const next = await run(step.input,` — const, line 611
- `const readOnly = entry.kind === "resume" && entry.readOnly === true` — const, line 616
- `const closeIt = useCallback(async ()` — const, line 617
- `const endButton = (className?: string)` — const, line 621
- `const readOnlyLine = readOnly && view && !view.closed ? ( <div role="status" data-testid="lesson-read-only" style=` — const, line 624
- `const startFresh = useCallback(async ()` — const, line 629
- `const learningObjectIds = view?.learningObjectIds ?? []` — const, line 630
- `const feed = useMemo(()` — const, line 635
- `const title = entry.kind === "open" ? entry.title : undefined` — const, line 640
- `const heading = view?.goal ?? title ?? null` — const, line 641
- `const goalStart = entry.kind === "typed" && !view ? ( <section data-testid="lesson-goal-start"> <label htmlFor="lesson-goal-text" style=` — const, line 644
- `const startFreshAction = view && view.closed && view.closeReason === "protection_changed" && view.learningObjectIds?.length && (!windowed || onStartFresh) ? ( <div style=` — const, line 708
- `const probeSections = ( <>` — const, line 719
- `const waitLine = busy ? ( busyFor === "goal" ? <Waiting testId="lesson-wait" line=` — const, line 777
- `const retryStands = Boolean(unavailable && retry)` — const, line 789
- `const continuing = Boolean(view && !view.closed && !readOnly && view.awaitingTeacher && !retryStands && !busy && !unresolved)` — const, line 790
- `const continueBlock = (primary: boolean)` — const, line 791
- `const buttonClass = (primary: boolean)` — const, line 804
- `const unresolvedBlock = (primary: boolean)` — const, line 807
- `const openingUnsureBlock = openingUnsure && !busy ? ( <section role="status" data-testid="lesson-opening-unsure" style=` — const, line 838
- `const readFailedBlock = readFailed && !busy ? ( <div role="status" data-testid="lesson-read-failed" style=` — const, line 851
- `const plan = view?.plan ?? []` — const, line 863
- `const step = stepOfPlan(plan)` — const, line 864
- `const current = step ? plan[step.at - 1] : null` — const, line 865
- `const closed = Boolean(view?.closed)` — const, line 866
- `const answering = Boolean(view && !closed && ((openCheck && checkOpen) || probeOpen))` — const, line 867
- `const predicting = Boolean(view && !closed && view.openPrediction)` — const, line 868
- `const retrying = Boolean(unavailable && retry)` — const, line 869
- `const answerIsPrimary = !retrying && answering && !held` — const, line 872
- `const sayIsPrimary = !retrying && !answering && predicting && !held` — const, line 873
- `const continueIsPrimary = !retrying && !answering && !predicting && continuing` — const, line 874
- `const unresolvedIsPrimary = !retrying && (unresolvedNow === "unconfirmed" || unresolvedNow === "recorded")` — const, line 875
- `const sendIsPrimary = !answering && !predicting && !retrying && !continuing && !unresolved` — const, line 876
- `const look = WINDOW_LOOK` — const, line 1033
- `function LessonRoot(` — function, line 1163
- `const PLAN_HEADING: CSSProperties =` — const, line 1174
- `type Look = Record<"bar" | "body" | "article" | "plan",` — type, line 1179
- `const WINDOW_LOOK: Look =` — const, line 1181
- `function Prose(` — function, line 1189
- `function useLessonFigureCtl(figure: FigureViewDto): FiguresCtl` — function, line 1205
- `function LessonFigure(` — function, line 1230
- `const shown = useMemo(()` — const, line 1232
- `const ctl = useLessonFigureCtl(shown)` — const, line 1233
- `function OutlineList(` — function, line 1238
- `function FeedEntry(` — function, line 1252
- `const open = item.checkRef === openCheckRef` — const, line 1321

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
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `FigureViewDto`, `LessonDelayedCheckDto`, `LessonFeedEntryDto`, `LessonFigureStatus`, `LessonGoalDto`, `LessonTurnInput`, `LessonViewDto`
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
- [[Reference/Desktop/TypeScript/screens/lessonRecovery|src/screens/lessonRecovery.ts]] — import-or-re-export; imports `UnresolvedKind`, `UnresolvedState`, `learnerCount`, `lessonRecovery`, `questionRef`, `unresolvedState`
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
