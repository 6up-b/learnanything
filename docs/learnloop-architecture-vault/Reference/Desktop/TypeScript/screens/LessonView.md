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
| Source lines | 1240 |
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

- `export type LessonEntry = |` — type, line 71
- `export const PROBE_POLL_MS = DIAGNOSIS_POLL_MS` — const, line 85
- `export function delayedCheckWords(check: Pick<LessonDelayedCheckDto, "purpose" | "due" | "state" | "reason">, now: number = Date.now()): string` — function, line 124
- `export const NO_LATER_CHECK = "No later cold check could be set this time."` — const, line 147
- `export type LessonFrame = "screen" | "window"` — type, line 150
- `export interface LessonViewProps` — interface, line 152
- `export function LessonView(` — function, line 185
- `export const LESSON_FIGURE_COPY: Readonly<Record<Exclude<LessonFigureStatus, "shown">, string>> = Object.freeze(` — const, line 1035
- `export const LESSON_FIGURE_CONTRACT: FiguresContract = Object.freeze(` — const, line 1042

## Internal implementation anchors

- `const TAP_LABELS = ["1", "2", "3", "4", "5"]` — const, line 87
- `const CLOSE_WORDS: Record<string, string> =` — const, line 88
- `function dueWords(due: string | null | undefined, now: number = Date.now()): string | null` — function, line 97
- `const day = new Date(`$` — const, line 99
- `const days = Math.round((day.getTime() - now) / 86_400_000)` — const, line 101
- `const MISSING_WORDS: Record<string, string> =` — const, line 107
- `const EXPOSED_WORDS: Record<string, string> =` — const, line 117
- `const when = dueWords(check.due, now)` — const, line 126
- `const newSituation = check.purpose === "transfer" ? ", in a new situation" : ""` — const, line 127
- `const windowed = frame === "window"` — const, line 200
- `const framed = windowed ?` — const, line 202
- `const paused = useWindowPaused()` — const, line 204
- `const pausedRef = useRef(paused)` — const, line 205
- `const whenLive = useWhenLive()` — const, line 207
- `const hub = useListenerHub()` — const, line 208
- `const mounted = useRef(true)` — const, line 212
- `const readWhenLive = useCallback((lessonId: string)` — const, line 215
- `const onViewRef = useRef(onView)` — const, line 216
- `const setView = useCallback((next: LessonViewDto)` — const, line 218
- `const onBusyRef = useRef(onBusy)` — const, line 223
- `const lastFailure = useRef<"error" | "unavailable" | "cancelled" | null>(null)` — const, line 237
- `const activity = useRef<LessonActivityTracker | null>(null)` — const, line 246
- `const stepJob = useRef<` — const, line 258
- `const run = useCallback(async (input: LessonTurnInput)` — const, line 261
- `const control: StepControl =` — const, line 263
- `const send = async ()` — const, line 274
- `const outcome = await runStep(` — const, line 275
- `const next = input.action === "open" && shareOpening ? await shareOpening(send) : await send()` — const, line 280
- `const err = getCommandError(error)` — const, line 289
- `const code = err?.code ?? ""` — const, line 290
- `const message = err?.message ?? String(error)` — const, line 291
- `const existing = ((err?.details ??` — const, line 296
- `const details = (err?.details ??` — const, line 311
- `const saved = details.lesson_id ?? details.lessonId` — const, line 312
- `const lessonId = typeof saved === "string" && saved ? saved : input.action === "open" ? undefined : input.lessonId` — const, line 316
- `const stopWaiting = useCallback(()` — const, line 342
- `const current = stepJob.current` — const, line 343
- `const lessonId = current.input.lessonId ?? null` — const, line 348
- `const lessonId = recover` — const, line 363
- `const sendShown = useCallback(async (input: LessonTurnInput, text: string, restore: (text: string)` — const, line 370
- `const next = await run(input)` — const, line 372
- `let cancelled = false` — let, line 378
- `const start = ()` — const, line 379
- `const lessonId = view?.lessonId` — const, line 407
- `const openCheck = view?.openCheck ?? null` — const, line 408
- `const activityLog = Boolean(view?.activityLog) && seenOpen` — const, line 413
- `const inForeground = ()` — const, line 417
- `const tracker = createLessonActivity(` — const, line 418
- `const onInput = ()` — const, line 423
- `const onForeground = ()` — const, line 424
- `const inputs = ["keydown", "pointerdown", "wheel", "scroll"] as const` — const, line 425
- `const removals = [ ...inputs.map((name)` — const, line 428
- `const probe = view?.probe ?? null` — const, line 450
- `const probeOpen = Boolean(probe && probe.status === "open" && !windowed)` — const, line 452
- `const probeWaiting = Boolean(probe && (probe.status === "waiting" || (probe.status === "open" && windowed)))` — const, line 453
- `const timer = window.setTimeout(()` — const, line 462
- `const findGoal = useCallback(async ()` — const, line 468
- `const text = goalText.trim()` — const, line 469
- `const found = await api.lessonGoal(` — const, line 474
- `const startTyped = useCallback(async ()` — const, line 485
- `const text = goalText.trim()` — const, line 486
- `const accepted = Object.entries(addTopics).filter(([, yes])` — const, line 488
- `const submitProbe = useCallback(async ()` — const, line 493
- `const teachAnyway = useCallback(async ()` — const, line 499
- `const send = useCallback(async ()` — const, line 504
- `const text = reply.trim()` — const, line 506
- `const submitCheck = useCallback(async ()` — const, line 511
- `const submitPrediction = useCallback(async ()` — const, line 517
- `const value = predictionAnswer.trim()` — const, line 519
- `const stop = useCallback(async ()` — const, line 525
- `const startFresh = useCallback(async ()` — const, line 531
- `const learningObjectIds = view?.learningObjectIds ?? []` — const, line 532
- `const feed = useMemo(()` — const, line 537
- `const title = entry.kind === "open" ? entry.title : undefined` — const, line 542
- `const heading = view?.goal ?? title ?? null` — const, line 543
- `const goalStart = entry.kind === "typed" && !view ? ( <section data-testid="lesson-goal-start"> <label htmlFor="lesson-goal-text" style=` — const, line 546
- `const startFreshAction = view && view.closed && view.closeReason === "protection_changed" && view.learningObjectIds?.length && (!windowed || onStartFresh) ? ( <div style=` — const, line 610
- `const probeSections = ( <>` — const, line 621
- `const cancellable = busy && busyFor !== "goal" && stepJob.current !== null` — const, line 681
- `const waitLine = busy ? ( <div className=` — const, line 682
- `const answeredStop = stopped !== null && (stopped.input.action === "answer_check" || stopped.input.action === "answer_probe")` — const, line 700
- `const stoppedAction:` — const, line 701
- `const stoppedLine = stopped && !busy ? ( <div role="status" data-testid="lesson-stopped" style=` — const, line 706
- `const plan = view?.plan ?? []` — const, line 722
- `const step = stepOfPlan(plan)` — const, line 723
- `const current = step ? plan[step.at - 1] : null` — const, line 724
- `const closed = Boolean(view?.closed)` — const, line 725
- `const answering = Boolean(view && !closed && ((openCheck && checkOpen) || probeOpen))` — const, line 726
- `const predicting = Boolean(view && !closed && view.openPrediction)` — const, line 727
- `const retrying = Boolean(unavailable && retry)` — const, line 728
- `const answerIsPrimary = !stoppedAction && !retrying && answering` — const, line 731
- `const sayIsPrimary = !stoppedAction && !retrying && !answering && predicting` — const, line 732
- `const sendIsPrimary = !answering && !predicting && !retrying && !stoppedAction` — const, line 733
- `const look = WINDOW_LOOK` — const, line 886
- `function LessonRoot(` — function, line 1009
- `type Look = Record<"bar" | "body" | "article" | "plan",` — type, line 1019
- `const WINDOW_LOOK: Look =` — const, line 1021
- `function Prose(` — function, line 1029
- `function useLessonFigureCtl(figure: FigureViewDto): FiguresCtl` — function, line 1045
- `function LessonFigure(` — function, line 1070
- `const shown = useMemo(()` — const, line 1072
- `const ctl = useLessonFigureCtl(shown)` — const, line 1073
- `function OutlineList(` — function, line 1078
- `function FeedEntry(` — function, line 1092
- `const open = item.checkRef === openCheckRef` — const, line 1161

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
- [[Reference/Desktop/TypeScript/screens/lessonStep|src/screens/lessonStep.ts]] — import-or-re-export; imports `STEP_CANCELLED`, `StepControl`, `cancelStep`, `runStep`, `settleOpening`, `stoppedWords`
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
