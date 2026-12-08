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
| Source lines | 1292 |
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

- `export type LessonEntry = |` — type, line 70
- `export const PROBE_POLL_MS = DIAGNOSIS_POLL_MS` — const, line 86
- `export function delayedCheckWords(check: Pick<LessonDelayedCheckDto, "purpose" | "due" | "state" | "reason">, now: number = Date.now()): string` — function, line 127
- `export const READ_ONLY_LINE = "Lessons are switched off: you can read this lesson or close it."` — const, line 150
- `export const NO_LATER_CHECK = "No later cold check could be set this time."` — const, line 153
- `export const CONTINUE_COPY = Object.freeze(` — const, line 157
- `export const UNSENT_COPY = Object.freeze(` — const, line 164
- `export function outcomeUnknown(error:` — function, line 172
- `export type LessonFrame = "screen" | "window"` — type, line 179
- `export interface LessonViewProps` — interface, line 181
- `export function LessonView(` — function, line 214
- `export const LESSON_FIGURE_COPY: Readonly<Record<Exclude<LessonFigureStatus, "shown">, string>> = Object.freeze(` — const, line 1087
- `export const LESSON_FIGURE_CONTRACT: FiguresContract = Object.freeze(` — const, line 1094

## Internal implementation anchors

- `const TAP_LABELS = ["1", "2", "3", "4", "5"]` — const, line 88
- `const CLOSE_WORDS: Record<string, string> =` — const, line 89
- `function dueWords(due: string | null | undefined, now: number = Date.now()): string | null` — function, line 98
- `const day = new Date(`$` — const, line 100
- `const days = Math.round((day.getTime() - now) / 86_400_000)` — const, line 102
- `const MISSING_WORDS: Record<string, string> =` — const, line 108
- `const EXPOSED_WORDS: Record<string, string> =` — const, line 120
- `const when = dueWords(check.due, now)` — const, line 129
- `const newSituation = check.purpose === "transfer" ? ", in a new situation" : ""` — const, line 130
- `const details = (error.details ??` — const, line 174
- `const windowed = frame === "window"` — const, line 229
- `const framed = windowed ?` — const, line 231
- `const paused = useWindowPaused()` — const, line 233
- `const pausedRef = useRef(paused)` — const, line 234
- `const whenLive = useWhenLive()` — const, line 236
- `const hub = useListenerHub()` — const, line 237
- `const mounted = useRef(true)` — const, line 241
- `const readWhenLive = useCallback((lessonId: string)` — const, line 244
- `const onViewRef = useRef(onView)` — const, line 245
- `const setView = useCallback((next: LessonViewDto)` — const, line 247
- `const onBusyRef = useRef(onBusy)` — const, line 252
- `const lastFailure = useRef<"error" | "unavailable" | "unknown" | null>(null)` — const, line 266
- `const activity = useRef<LessonActivityTracker | null>(null)` — const, line 277
- `const run = useCallback(async (input: LessonTurnInput, onUnknown?: ()` — const, line 289
- `const next = input.action === "open" && shareOpening ? await shareOpening(()` — const, line 299
- `const err = getCommandError(error)` — const, line 303
- `const code = err?.code ?? ""` — const, line 304
- `const message = err?.message ?? String(error)` — const, line 305
- `const existing = ((err?.details ??` — const, line 306
- `const details = (err?.details ??` — const, line 328
- `const saved = details.lesson_id ?? details.lessonId` — const, line 329
- `const lessonId = typeof saved === "string" && saved ? saved : input.action === "open" ? undefined : input.lessonId` — const, line 333
- `const lessonId = recover` — const, line 354
- `const sendShown = useCallback(async (input: LessonTurnInput, text: string, restore: (text: string)` — const, line 362
- `const next = await run(input, ()` — const, line 365
- `const sendAgain = useCallback(async ()` — const, line 369
- `let cancelled = false` — let, line 375
- `const start = ()` — const, line 376
- `const lessonId = view?.lessonId` — const, line 404
- `const openCheck = view?.openCheck ?? null` — const, line 405
- `const activityLog = Boolean(view?.activityLog) && seenOpen` — const, line 410
- `const inForeground = ()` — const, line 414
- `const tracker = createLessonActivity(` — const, line 415
- `const onInput = ()` — const, line 420
- `const onForeground = ()` — const, line 421
- `const inputs = ["keydown", "pointerdown", "wheel", "scroll"] as const` — const, line 422
- `const removals = [ ...inputs.map((name)` — const, line 425
- `const savedCheck = openCheck?.submitted ?? null` — const, line 449
- `const probe = view?.probe ?? null` — const, line 456
- `const probeOpen = Boolean(probe && probe.status === "open" && !windowed)` — const, line 458
- `const probeWaiting = Boolean(probe && (probe.status === "waiting" || (probe.status === "open" && windowed)))` — const, line 459
- `const savedProbe = probe?.submitted ?? null` — const, line 464
- `const timer = window.setTimeout(()` — const, line 474
- `const findGoal = useCallback(async ()` — const, line 480
- `const text = goalText.trim()` — const, line 481
- `const found = await api.lessonGoal(` — const, line 486
- `const startTyped = useCallback(async ()` — const, line 497
- `const text = goalText.trim()` — const, line 498
- `const accepted = Object.entries(addTopics).filter(([, yes])` — const, line 500
- `const submitProbe = useCallback(async ()` — const, line 505
- `const teachAnyway = useCallback(async ()` — const, line 511
- `const send = useCallback(async ()` — const, line 516
- `const text = reply.trim()` — const, line 518
- `const submitCheck = useCallback(async ()` — const, line 523
- `const submitPrediction = useCallback(async ()` — const, line 529
- `const value = predictionAnswer.trim()` — const, line 531
- `const stop = useCallback(async ()` — const, line 537
- `const continueLesson = useCallback(async ()` — const, line 542
- `const readOnly = entry.kind === "resume" && entry.readOnly === true` — const, line 548
- `const closeIt = useCallback(async ()` — const, line 549
- `const endButton = (className?: string)` — const, line 553
- `const readOnlyLine = readOnly && view && !view.closed ? ( <div role="status" data-testid="lesson-read-only" style=` — const, line 556
- `const startFresh = useCallback(async ()` — const, line 561
- `const learningObjectIds = view?.learningObjectIds ?? []` — const, line 562
- `const feed = useMemo(()` — const, line 567
- `const title = entry.kind === "open" ? entry.title : undefined` — const, line 572
- `const heading = view?.goal ?? title ?? null` — const, line 573
- `const goalStart = entry.kind === "typed" && !view ? ( <section data-testid="lesson-goal-start"> <label htmlFor="lesson-goal-text" style=` — const, line 576
- `const startFreshAction = view && view.closed && view.closeReason === "protection_changed" && view.learningObjectIds?.length && (!windowed || onStartFresh) ? ( <div style=` — const, line 640
- `const probeSections = ( <>` — const, line 651
- `const waitLine = busy ? ( busyFor === "goal" ? <Waiting testId="lesson-wait" line=` — const, line 709
- `const continuing = Boolean(view && !view.closed && !readOnly && view.awaitingTeacher && !(unavailable && retry) && !busy)` — const, line 720
- `const continueBlock = (primary: boolean)` — const, line 721
- `const unsentBlock = (primary: boolean)` — const, line 735
- `const plan = view?.plan ?? []` — const, line 759
- `const step = stepOfPlan(plan)` — const, line 760
- `const current = step ? plan[step.at - 1] : null` — const, line 761
- `const closed = Boolean(view?.closed)` — const, line 762
- `const answering = Boolean(view && !closed && ((openCheck && checkOpen) || probeOpen))` — const, line 763
- `const predicting = Boolean(view && !closed && view.openPrediction)` — const, line 764
- `const retrying = Boolean(unavailable && retry)` — const, line 765
- `const answerIsPrimary = !retrying && answering` — const, line 768
- `const sayIsPrimary = !retrying && !answering && predicting` — const, line 769
- `const continueIsPrimary = !retrying && !answering && !predicting && continuing` — const, line 770
- `const sendAgainIsPrimary = !retrying && !answering && !predicting && !continuing && Boolean(unsent)` — const, line 771
- `const sendIsPrimary = !answering && !predicting && !retrying && !continuing && !unsent` — const, line 772
- `const look = WINDOW_LOOK` — const, line 927
- `function LessonRoot(` — function, line 1055
- `const PLAN_HEADING: CSSProperties =` — const, line 1066
- `type Look = Record<"bar" | "body" | "article" | "plan",` — type, line 1071
- `const WINDOW_LOOK: Look =` — const, line 1073
- `function Prose(` — function, line 1081
- `function useLessonFigureCtl(figure: FigureViewDto): FiguresCtl` — function, line 1097
- `function LessonFigure(` — function, line 1122
- `const shown = useMemo(()` — const, line 1124
- `const ctl = useLessonFigureCtl(shown)` — const, line 1125
- `function OutlineList(` — function, line 1130
- `function FeedEntry(` — function, line 1144
- `const open = item.checkRef === openCheckRef` — const, line 1213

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
