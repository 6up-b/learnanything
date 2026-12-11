---
title: "Desktop module · src/app/todayPlan.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.app.todayPlan"
language: "TypeScript"
area: "TypeScript/app"
source_path: "apps/learnloop-tauri/src/app/todayPlan.ts"
source_paths:
  - "apps/learnloop-tauri/src/app/todayPlan.ts"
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

# `src/app/todayPlan.ts`

Area: [[Reference/Desktop/TypeScript/app/_area|TypeScript/app]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `dayPhrase`, `TodayRow`, `onYourOwnItem`, `todayRows` and related exports within the desktop's TypeScript/app ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/app/todayPlan.ts](../../../../../../apps/learnloop-tauri/src/app/todayPlan.ts) |
| Source lines | 435 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/app/_area|TypeScript/app]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/app/todayPlan|src/app/todayPlan.ts]]

## Public API

- `export function dayPhrase(now: Date = new Date()): string` — function, line 33
- `export interface TodayRow` — interface, line 94
- `export function onYourOwnItem(item: PlanItemDto): boolean` — function, line 151
- `export function todayRows(plan: Plan): TodayRow[]` — function, line 157
- `export function planSentence(plan: Plan): string | null` — function, line 200
- `export function questionsLeft(plan: Plan): number` — function, line 243
- `export function resumeLabel(plan: Plan): string` — function, line 254
- `export function reentrySentence(plan: Plan): string` — function, line 261
- `export function reentryWhy(plan: Plan): string | null` — function, line 267
- `export function splitWhy(plan: Plan): string[]` — function, line 276
- `export function doneLine(data: DailyPlanDto): string` — function, line 295
- `export const GOAL_NOTHING_READY = "Nothing for this goal is ready to practise yet."` — const, line 303
- `export function planWasEmpty(data: DailyPlanDto): boolean` — function, line 306
- `export function streakLine(streak: StreakSummary | null | undefined): string | null` — function, line 311
- `export const THREADS_SHOWN = 3` — const, line 319
- `export type TodayThread = |` — type, line 321
- `export function questionThread(row: QuestionQueueRowDto): TodayThread` — function, line 332
- `export function problemThread(problem: WorkbenchOpenProblemDto): TodayThread` — function, line 343
- `export function todayThreads(questionRows: readonly QuestionQueueRowDto[], problems: readonly WorkbenchOpenProblemDto[]): TodayThread[]` — function, line 349
- `export function fullListWhy(item: ScheduledItemDto, now: number = Date.now(), next?: NextPracticeDto | null): string` — function, line 368
- `export function onYourOwnWhy(item: ScheduledItemDto): string | null` — function, line 406
- `export async function implicitSessionMinutes(): Promise<number | null>` — function, line 421

## Internal implementation anchors

- `type Plan = DailyPlanBodyDto` — type, line 30
- `const weekday = now.toLocaleDateString(undefined,` — const, line 34
- `const hour = now.getHours()` — const, line 35
- `const part = hour < 5 ? "night" : hour < 12 ? "morning" : hour < 17 ? "afternoon" : hour < 22 ? "evening" : "night"` — const, line 37
- `function titles(list: readonly string[]): string` — function, line 41
- `const unique = [...new Set(list.filter(Boolean))]` — const, line 42
- `function questions(count: number): string` — function, line 47
- `function lanePhrase(lane: PlanLane | null, itemCount: number, loTitles: readonly string[]): string` — function, line 52
- `const about = titles(loTitles)` — const, line 53
- `function laneRow(lane: PlanLane | null, itemCount: number, loTitles: readonly string[]): string` — function, line 69
- `const about = titles(loTitles)` — const, line 70
- `function readingStarted(block: PlanBlockDto): boolean` — function, line 85
- `function readingTitle(title: string | null | undefined): string` — function, line 89
- `function chosenRow(block: PlanBlockDto, current: boolean): TodayRow` — function, line 111
- `let text: string` — let, line 112
- `const items = block.items.filter((item)` — const, line 121
- `function projectedRow(block: PlanProjectedBlockDto): TodayRow` — function, line 136
- `const text = block.readingTitle ? `Read $` — const, line 137
- `const rows: TodayRow[] = []` — const, line 158
- `function sentencePhrase(row:` — function, line 167
- `function joinPhrases(phrases: string[]): string` — function, line 174
- `function minutesWord(minutes: number): string` — function, line 180
- `function roomWords(minutesLeft: number): string` — function, line 185
- `const minutes = Math.max(1, Math.round(minutesLeft))` — const, line 186
- `const phrases: string[] = []` — const, line 201
- `const begun = plan.blocks.some((block)` — const, line 222
- `const list = `$` — const, line 223
- `const past = Math.round(plan.minutesPastPlan ?? 0)` — const, line 226
- `const suggested = begun ? past > 0 ? `About $` — const, line 227
- `const head = begun ? `Room for $` — const, line 234
- `let count = 0` — let, line 244
- `const left = questionsLeft(plan)` — const, line 255
- `const minutes = plan.reentry ? Math.max(1, Math.round(plan.reentry.planMinutes)) : Math.max(1, Math.round(plan.minutesBudget))` — const, line 262
- `const reentry = plan.reentry` — const, line 268
- `const away = `You were away $` — const, line 270
- `const named = reentry.slippedNames.length ? ` Today's catch-up starts with what faded most: $` — const, line 271
- `const words: Record<PlanLane, string> =` — const, line 277
- `const lines = plan.split.lanes .filter((lane)` — const, line 283
- `const minutes = wholeMinutes(data.day?.actualMinutes)` — const, line 296
- `const reading = (data.day?.readingBlocks ?? 0) > 0 ? " and reading" : ""` — const, line 298
- `const days = `$` — const, line 313
- `function oneLine(markdown: string, limit = 80): string` — function, line 326
- `const text = plainMathLine(markdown)` — const, line 327
- `const steps = problem.stepCount === 1 ? "1 step written" : problem.stepCount > 1 ? `$` — const, line 344
- `const open = questionRows.filter((row)` — const, line 350
- `const dated: Array<` — const, line 351
- `function localDay(time: number): string` — function, line 389
- `const date = new Date(time)` — const, line 390
- `function laterWhy(dueAt: string | null, now: number): string` — function, line 394
- `const due = dueAt ? Date.parse(dueAt) : Number.NaN` — const, line 395
- `const today = localDay(now)` — const, line 398
- `const day = localDay(due)` — const, line 399
- `const days = daysFrom(today, day) ?? 0` — const, line 400
- `const plan = await api.getDailyPlan(null)` — const, line 423
- `const summary = await api.getStartSummary()` — const, line 429

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] — import-or-re-export: `implicitSessionMinutes`; references `implicitSessionMinutes`
- [[Reference/Desktop/TypeScript/screens/today/TodayPlace|src/screens/today/TodayPlace.tsx]] — import-or-re-export: `GOAL_NOTHING_READY`, `THREADS_SHOWN`, `TodayThread`, `dayPhrase`, `doneLine`, `fullListWhy`, `onYourOwnWhy`, `planSentence`, `planWasEmpty`, `reentrySentence`, `reentryWhy`, `resumeLabel`, `splitWhy`, `streakLine`, `todayRows`, `todayThreads`; references `GOAL_NOTHING_READY`, `THREADS_SHOWN`, `TodayThread`, `dayPhrase`, `doneLine`, `fullListWhy`, `onYourOwnWhy`, `planSentence`, `planWasEmpty`, `reentrySentence`, `reentryWhy`, `resumeLabel`, `splitWhy`, `streakLine`, `todayRows`, `todayThreads`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `DailyPlanBodyDto`, `DailyPlanDto`, `NextPracticeDto`, `PlanBlockDto`, `PlanItemDto`, `PlanLane`, `PlanProjectedBlockDto`, `QuestionQueueRowDto`, `ScheduledItemDto`, `StreakSummary`, `WorkbenchOpenProblemDto`
- [[Reference/Desktop/TypeScript/app/dailyPlan|src/app/dailyPlan.ts]] — import-or-re-export; imports `aboutMinutes`, `wholeMinutes`
- [[Reference/Desktop/TypeScript/app/nextPractice|src/app/nextPractice.ts]] — import-or-re-export; imports `dayName`, `daysFrom`, `nextPracticeRowWhy`
- [[Reference/Desktop/TypeScript/render/mathSnippet|src/render/mathSnippet.ts]] — import-or-re-export; imports `plainMathLine`

### Assets, platform, and third-party dependencies

No explicit asset, standard-library, package, or crate dependency was detected.

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Start a Learning Cycle#Desktop|desktop learning cycle]] — shows the user-facing session path.
- [[Concepts/Learning System#One attempt|one-attempt model]] — owns learning semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/today/LessonOfferBlock.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/today/LessonOfferBlock.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/render/sourceMacros.test.tsx](../../../../../../apps/learnloop-tauri/src/render/sourceMacros.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/app/todayPlan.test.ts](../../../../../../apps/learnloop-tauri/src/app/todayPlan.test.ts) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change this source at its stated ownership boundary, then check every inbound consumer and outbound dependency listed above.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/app/todayPlan.ts](../../../../../../apps/learnloop-tauri/src/app/todayPlan.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
