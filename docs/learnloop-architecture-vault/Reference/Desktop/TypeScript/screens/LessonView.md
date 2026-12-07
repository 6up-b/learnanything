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
| Source lines | 1338 |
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

- `export type LessonEntry = |` — type, line 72
- `export const PROBE_POLL_MS = DIAGNOSIS_POLL_MS` — const, line 86
- `export function delayedCheckWords(check: Pick<LessonDelayedCheckDto, "purpose" | "due" | "state" | "reason">, now: number = Date.now()): string` — function, line 125
- `export const NO_LATER_CHECK = "No later cold check could be set this time."` — const, line 148
- `export type LessonFrame = "screen" | "window"` — type, line 151
- `export interface LessonViewProps` — interface, line 153
- `export function LessonView(` — function, line 186
- `export const LESSON_FIGURE_COPY: Readonly<Record<Exclude<LessonFigureStatus, "shown">, string>> = Object.freeze(` — const, line 1133
- `export const LESSON_FIGURE_CONTRACT: FiguresContract = Object.freeze(` — const, line 1140

## Internal implementation anchors

- `type StepControl } from "./lessonStep"` — type, line 66
- `const TAP_LABELS = ["1", "2", "3", "4", "5"]` — const, line 88
- `const CLOSE_WORDS: Record<string, string> =` — const, line 89
- `function dueWords(due: string | null | undefined, now: number = Date.now()): string | null` — function, line 98
- `const day = new Date(`$` — const, line 100
- `const days = Math.round((day.getTime() - now) / 86_400_000)` — const, line 102
- `const MISSING_WORDS: Record<string, string> =` — const, line 108
- `const EXPOSED_WORDS: Record<string, string> =` — const, line 118
- `const when = dueWords(check.due, now)` — const, line 127
- `const newSituation = check.purpose === "transfer" ? ", in a new situation" : ""` — const, line 128
- `const windowed = frame === "window"` — const, line 201
- `const framed = windowed ?` — const, line 203
- `const paused = useWindowPaused()` — const, line 205
- `const pausedRef = useRef(paused)` — const, line 206
- `const whenLive = useWhenLive()` — const, line 208
- `const hub = useListenerHub()` — const, line 209
- `const mounted = useRef(true)` — const, line 213
- `const readWhenLive = useCallback((lessonId: string)` — const, line 216
- `const onViewRef = useRef(onView)` — const, line 217
- `const setView = useCallback((next: LessonViewDto)` — const, line 219
- `const onBusyRef = useRef(onBusy)` — const, line 224
- `const lastFailure = useRef<"error" | "unavailable" | "cancelled" | null>(null)` — const, line 238
- `const activity = useRef<LessonActivityTracker | null>(null)` — const, line 247
- `const stepJob = useRef<` — const, line 259
- `const resumeWhenFree = useRef(false)` — const, line 265
- `const run = useCallback(async (input: LessonTurnInput, hooks?:` — const, line 267
- `const control: StepControl = newControl()` — const, line 269
- `const send = async ()` — const, line 280
- `const outcome = await runStep(` — const, line 282
- `const next = input.action === "open" && shareOpening ? await shareOpening(send) : await send()` — const, line 288
- `const err = getCommandError(error)` — const, line 299
- `const code = err?.code ?? ""` — const, line 300
- `const message = err?.message ?? String(error)` — const, line 301
- `const existing = ((err?.details ??` — const, line 306
- `const details = (err?.details ??` — const, line 321
- `const saved = details.lesson_id ?? details.lessonId` — const, line 322
- `const lessonId = typeof saved === "string" && saved ? saved : input.action === "open" ? undefined : input.lessonId` — const, line 326
- `const stopWaiting = useCallback(()` — const, line 355
- `const current = stepJob.current` — const, line 356
- `const opening = current.input.action === "open" && !current.input.lessonId` — const, line 361
- `const lessonId = current.input.lessonId ?? null` — const, line 362
- `const kept = Boolean(current.control.keptInput) || opening || !["reply", "answer_prediction", "answer_check", "answer_probe"].includes(current.input.action)` — const, line 363
- `const mine = (now: typeof stopped)` — const, line 367
- `const reserved = done.lessonId` — const, line 383
- `const next = await api.lessonView(` — const, line 389
- `const missing = getCommandError(error)?.code === "not_found"` — const, line 395
- `const lessonId = recover` — const, line 402
- `const sendShown = useCallback(async (input: LessonTurnInput, text: string, clear: (text: string)` — const, line 409
- `let kept = false` — let, line 412
- `const next = await run(input,` — const, line 413
- `let cancelled = false` — let, line 424
- `const start = ()` — const, line 425
- `const lessonId = view?.lessonId` — const, line 458
- `const openCheck = view?.openCheck ?? null` — const, line 459
- `const activityLog = Boolean(view?.activityLog) && seenOpen` — const, line 464
- `const inForeground = ()` — const, line 468
- `const tracker = createLessonActivity(` — const, line 469
- `const onInput = ()` — const, line 474
- `const onForeground = ()` — const, line 475
- `const inputs = ["keydown", "pointerdown", "wheel", "scroll"] as const` — const, line 476
- `const removals = [ ...inputs.map((name)` — const, line 479
- `const saved = openCheck?.submitted ?? null` — const, line 497
- `const saved = openCheck?.submitted ?? null` — const, line 506
- `const timer = window.setTimeout(()` — const, line 517
- `const probe = view?.probe ?? null` — const, line 529
- `const probeOpen = Boolean(probe && probe.status === "open" && !windowed)` — const, line 531
- `const probeWaiting = Boolean(probe && (probe.status === "waiting" || (probe.status === "open" && windowed)))` — const, line 532
- `const saved = probe?.submitted ?? null` — const, line 534
- `const saved = probe?.submitted ?? null` — const, line 540
- `const timer = window.setTimeout(()` — const, line 549
- `const findGoal = useCallback(async ()` — const, line 555
- `const text = goalText.trim()` — const, line 556
- `const found = await api.lessonGoal(` — const, line 561
- `const startTyped = useCallback(async ()` — const, line 572
- `const text = goalText.trim()` — const, line 573
- `const accepted = Object.entries(addTopics).filter(([, yes])` — const, line 575
- `const submitProbe = useCallback(async ()` — const, line 580
- `const teachAnyway = useCallback(async ()` — const, line 586
- `const send = useCallback(async ()` — const, line 591
- `const text = reply.trim()` — const, line 593
- `const submitCheck = useCallback(async ()` — const, line 599
- `const submitPrediction = useCallback(async ()` — const, line 605
- `const value = predictionAnswer.trim()` — const, line 607
- `const stop = useCallback(async ()` — const, line 613
- `const startFresh = useCallback(async ()` — const, line 619
- `const learningObjectIds = view?.learningObjectIds ?? []` — const, line 620
- `const feed = useMemo(()` — const, line 625
- `const title = entry.kind === "open" ? entry.title : undefined` — const, line 630
- `const heading = view?.goal ?? title ?? null` — const, line 631
- `const goalStart = entry.kind === "typed" && !view ? ( <section data-testid="lesson-goal-start"> <label htmlFor="lesson-goal-text" style=` — const, line 634
- `const startFreshAction = view && view.closed && view.closeReason === "protection_changed" && view.learningObjectIds?.length && (!windowed || onStartFresh) ? ( <div style=` — const, line 698
- `const probeSections = ( <>` — const, line 709
- `const cancellable = busy && busyFor !== "goal" && stepJob.current !== null` — const, line 769
- `const waitLine = busy ? ( <div className=` — const, line 770
- `const stoppedAction:` — const, line 788
- `const stoppedLine = stopped && !busy ? ( <div role="status" data-testid="lesson-stopped" style=` — const, line 803
- `const plan = view?.plan ?? []` — const, line 820
- `const step = stepOfPlan(plan)` — const, line 821
- `const current = step ? plan[step.at - 1] : null` — const, line 822
- `const closed = Boolean(view?.closed)` — const, line 823
- `const answering = Boolean(view && !closed && ((openCheck && checkOpen) || probeOpen))` — const, line 824
- `const predicting = Boolean(view && !closed && view.openPrediction)` — const, line 825
- `const retrying = Boolean(unavailable && retry)` — const, line 826
- `const answerIsPrimary = !stoppedAction && !retrying && answering` — const, line 829
- `const sayIsPrimary = !stoppedAction && !retrying && !answering && predicting` — const, line 830
- `const sendIsPrimary = !answering && !predicting && !retrying && !stoppedAction` — const, line 831
- `const look = WINDOW_LOOK` — const, line 984
- `function LessonRoot(` — function, line 1107
- `type Look = Record<"bar" | "body" | "article" | "plan",` — type, line 1117
- `const WINDOW_LOOK: Look =` — const, line 1119
- `function Prose(` — function, line 1127
- `function useLessonFigureCtl(figure: FigureViewDto): FiguresCtl` — function, line 1143
- `function LessonFigure(` — function, line 1168
- `const shown = useMemo(()` — const, line 1170
- `const ctl = useLessonFigureCtl(shown)` — const, line 1171
- `function OutlineList(` — function, line 1176
- `function FeedEntry(` — function, line 1190
- `const open = item.checkRef === openCheckRef` — const, line 1259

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
- [[Reference/Desktop/TypeScript/screens/lessonStep|src/screens/lessonStep.ts]] — import-or-re-export; imports `STEP_CANCELLED`, `STEP_POLL_MS`, `StepControl`, `cancelStep`, `newControl`, `runStep`, `settleStep`, `stoppedWords`, `submitWords`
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
- [apps/learnloop-tauri/src/screens/LessonScreen.cancel.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonScreen.cancel.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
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
