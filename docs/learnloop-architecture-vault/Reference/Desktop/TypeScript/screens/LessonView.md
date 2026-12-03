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
| Source lines | 900 |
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

- `export type LessonEntry = |` — type, line 65
- `export const PROBE_POLL_MS = DIAGNOSIS_POLL_MS` — const, line 79
- `export function delayedCheckWords(check: LessonDelayedCheckDto, now: number = Date.now()): string` — function, line 117
- `export type LessonFrame = "screen" | "window"` — type, line 139
- `export interface LessonViewProps` — interface, line 141
- `export function LessonView(` — function, line 172
- `export const LESSON_FIGURE_COPY: Readonly<Record<Exclude<LessonFigureStatus, "shown">, string>> = Object.freeze(` — const, line 762
- `export const LESSON_FIGURE_CONTRACT: FiguresContract = Object.freeze(` — const, line 769

## Internal implementation anchors

- `const TAP_LABELS = ["1", "2", "3", "4", "5"]` — const, line 81
- `const CLOSE_WORDS: Record<string, string> =` — const, line 82
- `function dueWords(due: string | null | undefined, now: number = Date.now()): string | null` — function, line 91
- `const day = new Date(`$` — const, line 93
- `const days = Math.round((day.getTime() - now) / 86_400_000)` — const, line 95
- `const MISSING_WORDS: Record<string, string> =` — const, line 101
- `const EXPOSED_WORDS: Record<string, string> =` — const, line 111
- `const when = dueWords(check.due, now)` — const, line 118
- `const newSituation = check.purpose === "transfer" ? ", in a new situation" : ""` — const, line 119
- `const windowed = frame === "window"` — const, line 186
- `const framed = windowed ?` — const, line 188
- `const paused = useWindowPaused()` — const, line 190
- `const pausedRef = useRef(paused)` — const, line 191
- `const whenLive = useWhenLive()` — const, line 193
- `const hub = useListenerHub()` — const, line 194
- `const mounted = useRef(true)` — const, line 198
- `const readWhenLive = useCallback((lessonId: string)` — const, line 201
- `const onViewRef = useRef(onView)` — const, line 202
- `const setView = useCallback((next: LessonViewDto)` — const, line 204
- `const onBusyRef = useRef(onBusy)` — const, line 209
- `const lastFailure = useRef<"error" | "unavailable" | null>(null)` — const, line 223
- `const activity = useRef<LessonActivityTracker | null>(null)` — const, line 232
- `const run = useCallback(async (input: LessonTurnInput)` — const, line 241
- `const next = input.action === "open" && shareOpening ? await shareOpening(()` — const, line 251
- `const err = getCommandError(error)` — const, line 255
- `const code = err?.code ?? ""` — const, line 256
- `const message = err?.message ?? String(error)` — const, line 257
- `const existing = ((err?.details ??` — const, line 258
- `const details = (err?.details ??` — const, line 271
- `const saved = details.lesson_id ?? details.lessonId` — const, line 272
- `const lessonId = typeof saved === "string" && saved ? saved : input.action === "open" ? undefined : input.lessonId` — const, line 276
- `const lessonId = recover` — const, line 297
- `const sendShown = useCallback(async (input: LessonTurnInput, text: string, restore: (text: string)` — const, line 304
- `const next = await run(input)` — const, line 306
- `let cancelled = false` — let, line 312
- `const start = ()` — const, line 313
- `const lessonId = view?.lessonId` — const, line 341
- `const openCheck = view?.openCheck ?? null` — const, line 342
- `const activityLog = Boolean(view?.activityLog) && seenOpen` — const, line 347
- `const inForeground = ()` — const, line 351
- `const tracker = createLessonActivity(` — const, line 352
- `const onInput = ()` — const, line 357
- `const onForeground = ()` — const, line 358
- `const inputs = ["keydown", "pointerdown", "wheel", "scroll"] as const` — const, line 359
- `const removals = [ ...inputs.map((name)` — const, line 362
- `const probe = view?.probe ?? null` — const, line 384
- `const probeOpen = Boolean(probe && probe.status === "open" && !windowed)` — const, line 386
- `const probeWaiting = Boolean(probe && (probe.status === "waiting" || (probe.status === "open" && windowed)))` — const, line 387
- `const timer = window.setTimeout(()` — const, line 396
- `const findGoal = useCallback(async ()` — const, line 402
- `const text = goalText.trim()` — const, line 403
- `const found = await api.lessonGoal(` — const, line 408
- `const startTyped = useCallback(async ()` — const, line 419
- `const text = goalText.trim()` — const, line 420
- `const accepted = Object.entries(addTopics).filter(([, yes])` — const, line 422
- `const submitProbe = useCallback(async ()` — const, line 427
- `const teachAnyway = useCallback(async ()` — const, line 433
- `const send = useCallback(async ()` — const, line 438
- `const text = reply.trim()` — const, line 440
- `const submitCheck = useCallback(async ()` — const, line 445
- `const submitPrediction = useCallback(async ()` — const, line 451
- `const value = predictionAnswer.trim()` — const, line 453
- `const stop = useCallback(async ()` — const, line 459
- `const startFresh = useCallback(async ()` — const, line 465
- `const learningObjectIds = view?.learningObjectIds ?? []` — const, line 466
- `const feed = useMemo(()` — const, line 471
- `const title = entry.kind === "open" ? entry.title : undefined` — const, line 476
- `const look = windowed ? WINDOW_LOOK : SCREEN_LOOK` — const, line 477
- `const heading = view?.goal ?? title ?? null` — const, line 478
- `function LessonRoot(` — function, line 729
- `type Look = Record<"bar" | "body" | "article" | "plan",` — type, line 739
- `const SCREEN_LOOK: Look =` — const, line 741
- `const WINDOW_LOOK: Look =` — const, line 748
- `function Prose(` — function, line 756
- `function useLessonFigureCtl(figure: FigureViewDto): FiguresCtl` — function, line 772
- `function LessonFigure(` — function, line 797
- `const shown = useMemo(()` — const, line 799
- `const ctl = useLessonFigureCtl(shown)` — const, line 800
- `function FeedEntry(` — function, line 804
- `const open = item.checkRef === openCheckRef` — const, line 823

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/fixtures/desks/harness|src/fixtures/desks/harness.tsx]] — import-or-re-export: `LessonEntry`; references `LessonEntry`
- [[Reference/Desktop/TypeScript/screens/LessonScreen|src/screens/LessonScreen.tsx]] — import-or-re-export: `LESSON_FIGURE_CONTRACT`, `LESSON_FIGURE_COPY`, `LessonEntry`, `LessonView`, `LessonViewProps`, `PROBE_POLL_MS`; references `LessonView`, `LessonViewProps`
- [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] — import-or-re-export: `LessonEntry`; references `LessonEntry`
- [[Reference/Desktop/TypeScript/screens/desks/lesson/LessonPaper|src/screens/desks/lesson/LessonPaper.tsx]] — import-or-re-export: `LessonEntry`, `LessonView`; references `LessonEntry`, `LessonView`
- [[Reference/Desktop/TypeScript/screens/desks/lesson/host|src/screens/desks/lesson/host.ts]] — import-or-re-export: `LessonEntry`; references `LessonEntry`
- [[Reference/Desktop/TypeScript/screens/desks/menu/verbs|src/screens/desks/menu/verbs.ts]] — import-or-re-export: `LessonEntry`; references `LessonEntry`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `FigureViewDto`, `LessonDelayedCheckDto`, `LessonFeedEntryDto`, `LessonFigureStatus`, `LessonGoalDto`, `LessonTurnInput`, `LessonViewDto`
- [[Reference/Desktop/TypeScript/components/DiagnosisCard|src/components/DiagnosisCard.tsx]] — import-or-re-export; imports `DIAGNOSIS_POLL_MS`
- [[Reference/Desktop/TypeScript/components/Waiting|src/components/Waiting.tsx]] — import-or-re-export; imports `Waiting`
- [[Reference/Desktop/TypeScript/components/term|src/components/term.tsx]] — import-or-re-export; imports `COLOR`, `FONT_MONO`, `Faint`
- [[Reference/Desktop/TypeScript/copy/waiting|src/copy/waiting.ts]] — import-or-re-export; imports `WAITING_COPY`
- [[Reference/Desktop/TypeScript/errors|src/errors.ts]] — import-or-re-export; imports `getCommandError`
- [[Reference/Desktop/TypeScript/render/MarkdownMath|src/render/MarkdownMath.tsx]] — import-or-re-export; imports `MarkdownMath`
- [[Reference/Desktop/TypeScript/screens/desks/fitMath|src/screens/desks/fitMath.tsx]] — import-or-re-export; imports `FitMath`
- [[Reference/Desktop/TypeScript/screens/desks/lifecycle|src/screens/desks/lifecycle.tsx]] — import-or-re-export; imports `useListenerHub`, `useWhenLive`, `useWindowPaused`
- [[Reference/Desktop/TypeScript/screens/lessonActivity|src/screens/lessonActivity.ts]] — import-or-re-export; imports `LessonActivityTracker`, `createLessonActivity`
- [[Reference/Desktop/TypeScript/screens/reader/figures/FigureInline|src/screens/reader/figures/FigureInline.tsx]] — import-or-re-export; imports `FigureInline`
- [[Reference/Desktop/TypeScript/screens/reader/figures/useFigures|src/screens/reader/figures/useFigures.ts]] — import-or-re-export; imports `FiguresContract`, `FiguresCtl`, `figurePlacementKey`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/desks/lesson/lessonWindows.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/desks/lesson/lessonWindows.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/desks/lesson/deskLessons.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/desks/lesson/deskLessons.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/LessonView.delayedChecks.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonView.delayedChecks.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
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
