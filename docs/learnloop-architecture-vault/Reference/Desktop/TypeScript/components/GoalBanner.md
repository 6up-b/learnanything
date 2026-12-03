---
title: "Desktop module · src/components/GoalBanner.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.components.GoalBanner"
language: "TypeScript"
area: "TypeScript/components"
source_path: "apps/learnloop-tauri/src/components/GoalBanner.tsx"
source_paths:
  - "apps/learnloop-tauri/src/components/GoalBanner.tsx"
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

# `src/components/GoalBanner.tsx`

Area: [[Reference/Desktop/TypeScript/components/_area|TypeScript/components]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides the reusable `GoalBanner` interaction surface used by one or more desktop workflows.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/components/GoalBanner.tsx](../../../../../../apps/learnloop-tauri/src/components/GoalBanner.tsx) |
| Source lines | 844 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/components/_area|TypeScript/components]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/TodayScreen|src/screens/TodayScreen.tsx]] → [[Reference/Desktop/TypeScript/components/GoalBanner|src/components/GoalBanner.tsx]]

## Public API

- `export function statusOf(attainment: number | null):` — function, line 46
- `export function emptyGoalSentence(goal: GoalDto): string | null` — function, line 78
- `export function GoalBanner(` — function, line 140

## Internal implementation anchors

- `function daysUntil(dueAt: string | null): number | null` — function, line 23
- `const due = Date.parse(dueAt)` — const, line 25
- `function dueTone(dueAt: string | null): string` — function, line 31
- `const d = daysUntil(dueAt)` — const, line 32
- `const STANDING_COLOR: Record<GoalStanding, string> =` — const, line 40
- `const label = standingOf(attainment)` — const, line 47
- `const READY_HOW: Record<string, string> =` — const, line 52
- `const pct = (value: number | null | undefined): string` — const, line 59
- `function dueSentence(dueAt: string | null): string | null` — function, line 63
- `const d = daysUntil(dueAt)` — const, line 64
- `const report = goal.report` — const, line 79
- `const answered = report.pace?.attemptsLogged ?? 0` — const, line 82
- `const head = answered > 0 ? `You have answered $` — const, line 83
- `const named = goal.facetScope?.concepts?.length ?? 0` — const, line 87
- `const hasTopics = named > 0 || (goal.facetScope?.facets?.length ?? 0) > 0 || report.total > 0` — const, line 88
- `const noQuestions = report.total <= 0 || goal.practicableItemCount === 0` — const, line 91
- `const next = !hasTopics ? "None of the topics in your books is part of it so far: add or read a book that covers it, and its questions will count here." : noQuestions ? `$` — const, line 92
- `function topicsWithoutQuestions(named: number): string` — function, line 103
- `function emptyGoalCanPractise(goal: GoalDto): boolean` — function, line 110
- `function SegmentBar(` — function, line 115
- `const cells = Math.min(width, Math.max(total, 1))` — const, line 127
- `const certCells = Math.round((certified / total) * cells)` — const, line 128
- `const examCells = Math.max(Math.round((examined / total) * cells) - certCells, 0)` — const, line 129
- `const restCells = Math.max(cells - certCells - examCells, 0)` — const, line 130
- `const goal = useMemo(()` — const, line 156
- `const goalId = goal?.id` — const, line 182
- `const report = goal?.report ?? null` — const, line 183
- `let cancelled = false` — let, line 193
- `let cancelled = false` — let, line 220
- `let cancelled = false` — let, line 241
- `const certifiedCount = report?.certifiedCount` — const, line 271
- `const key = `learnloop.goalCertified.$` — const, line 274
- `const previous = Number(window.localStorage.getItem(key) ?? "0")` — const, line 275
- `const hasDualAxis = report?.attainmentFraction !== undefined` — const, line 284
- `const attainment = report?.attainmentFraction ?? report?.onTrackFraction ?? null` — const, line 285
- `const emptySentence = emptyGoalSentence(goal)` — const, line 287
- `const status = emptySentence ?` — const, line 288
- `const targetPct = Math.round(goal.targetRecall * 100)` — const, line 289
- `const tone = goal.dueAt ? dueTone(goal.dueAt) : status.color` — const, line 290
- `const lastTwo = series && series.length >= 2 ? series.slice(-2) : null` — const, line 293
- `const certDelta = lastTwo && lastTwo[0].certifiedCount != null && lastTwo[1].certifiedCount != null ? (lastTwo[1].certifiedCount ?? 0) - (lastTwo[0].certifiedCount ?? 0) : null` — const, line 294
- `const attainDelta = lastTwo && lastTwo[0].attainmentFraction != null && lastTwo[1].attainmentFraction != null ? (lastTwo[1].attainmentFraction ?? 0) - (lastTwo[0].attainmentFraction ?? 0) : lastTwo ? (lastTwo[1].onTrackFraction ?? 0) - (lastTwo[0].onTrackFrac…` — const, line 298
- `const pace = report?.pace ?? null` — const, line 305
- `const atRiskCount = report?.atRiskCount ?? 0` — const, line 306
- `const examWanted = Boolean(onTakeExam && goal.exam.enabled && exam && !examStatusFailed)` — const, line 309
- `const showExamButton = Boolean(examWanted && exam && exam.poolItemCount > 0)` — const, line 310
- `const examDeferred = Boolean(examWanted && !showExamButton && exam?.reservationDeferred)` — const, line 311
- `const examUncovered = exam?.uncoveredFacets ?? []` — const, line 312
- `const paceOverdue = (daysUntil(goal.dueAt) ?? 0) < 0` — const, line 313
- `const paceZero = pace != null && (pace.attemptsLast14d <= 0 || pace.attemptsPerDay <= 0)` — const, line 314
- `const paceRemaining = report?.attemptsRemaining ?? pace?.attemptsRemaining ?? null` — const, line 315
- `const paceTone = paceOverdue ? COLOR.pink : paceZero || paceRemaining == null ? COLOR.textDim : pace?.onPace === false ? COLOR.amber : COLOR.green` — const, line 316
- `const paceForecast = report?.activeForecasts?.pace ?? null` — const, line 328
- `const paceSentence = report && pace ? goalPaceSentence(report, pace, goal.dueAt) : null` — const, line 329
- `async function saveIntent()` — function, line 331
- `const canProject = pace != null && pace.attemptsPerDay > 0 && paceRemaining != null && paceRemaining > 0` — const, line 347
- `async function applyPlanningOverride(daysPerWeek: number)` — function, line 348
- `let pid = presentationId` — let, line 352
- `const candidate: ClaimCandidateDto =` — const, line 354
- `const result = await api.presentClaims([` — const, line 366
- `const rate = pace?.attemptsPerDay ?? 0` — const, line 371
- `const projected = canProject && rate > 0 ? Math.max(1, Math.ceil((paceRemaining as number) / (rate * (daysPerWeek / 7)))) : null` — const, line 372
- `const detail = report.attemptsRemainingDetail` — const, line 583
- `const unreachable = detail?.unreachable ?? (atRisk ? atRisk.filter((f)` — const, line 584
- `const noSupply = detail?.noSupply ?? (atRisk ? atRisk.filter( (f)` — const, line 589
- `const lowerBound = detail?.lowerBound ?? (atRisk ? atRisk.filter((f)` — const, line 598
- `const message = partialCauseSentence(` — const, line 603
- `const projected = Math.max(1, Math.ceil((paceRemaining as number) / (pace.attemptsPerDay * (scenarioDays / 7))))` — const, line 664
- `function btnStyle(color: string)` — function, line 832

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/app/progressWords|src/app/progressWords.ts]] — import-or-re-export: `emptyGoalSentence`; references `emptyGoalSentence`
- [[Reference/Desktop/TypeScript/components/GoalCard|src/components/GoalCard.tsx]] — import-or-re-export: `GoalBanner`; references `GoalBanner`
- [[Reference/Desktop/TypeScript/screens/TodayScreen|src/screens/TodayScreen.tsx]] — import-or-re-export: `GoalBanner`; references `GoalBanner`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `ClaimCandidateDto`, `ExamStatusSnapshot`, `GoalAtRiskFacetDto`, `GoalDto`, `GoalPaceDto`, `GoalReportSummaryDto`, `GoalSeriesPointDto`
- [[Reference/Desktop/TypeScript/app/goalWords|src/app/goalWords.ts]] — import-or-re-export; imports `GoalStanding`, `SKILL_STATE_WORDS`, `dueWords`, `goalPaceSentence`, `partialCauseSentence`, `perDay`, `skillActionWords`, `standingOf`, `wholeDays`
- [[Reference/Desktop/TypeScript/components/ClaimSurface|src/components/ClaimSurface.tsx]] — import-or-re-export; imports `mintVisitId`
- [[Reference/Desktop/TypeScript/components/GoalTrajectoryChart|src/components/GoalTrajectoryChart.tsx]] — import-or-re-export; imports `GoalTrajectoryChart`
- [[Reference/Desktop/TypeScript/components/TrackRecordView|src/components/TrackRecordView.tsx]] — import-or-re-export; imports `TrackRecordView`
- [[Reference/Desktop/TypeScript/components/Waiting|src/components/Waiting.tsx]] — import-or-re-export; imports `Waiting`
- [[Reference/Desktop/TypeScript/components/term|src/components/term.tsx]] — import-or-re-export; imports `BlockBar`, `COLOR`, `FONT_MONO`, `Faint`, `Pill`
- [[Reference/Desktop/TypeScript/copy/waiting|src/copy/waiting.ts]] — import-or-re-export; imports `WAITING_COPY`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Goals Exams and Certification Workflow|Goals, Exams, and Certification Workflow]] — owns the end-to-end goal path.
- [[Concepts/Goals and Certification|Goals and Certification]] — owns goal and certification semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/copy/denyList.test.tsx](../../../../../../apps/learnloop-tauri/src/copy/denyList.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/components/GoalBanner.waiting.test.tsx](../../../../../../apps/learnloop-tauri/src/components/GoalBanner.waiting.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/components/GoalBanner.plainWords.test.tsx](../../../../../../apps/learnloop-tauri/src/components/GoalBanner.plainWords.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/components/GoalBanner.emptyGoal.test.tsx](../../../../../../apps/learnloop-tauri/src/components/GoalBanner.emptyGoal.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [tests/test_sidecar_goals.py](../../../../../../tests/test_sidecar_goals.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_sidecar_exams.py](../../../../../../tests/test_sidecar_exams.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_goal_projection.py](../../../../../../tests/test_goal_projection.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_exam_session.py](../../../../../../tests/test_exam_session.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/components/GoalBanner.tsx](../../../../../../apps/learnloop-tauri/src/components/GoalBanner.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
