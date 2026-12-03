---
title: "Desktop module · src/app/goalWords.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.app.goalWords"
language: "TypeScript"
area: "TypeScript/app"
source_path: "apps/learnloop-tauri/src/app/goalWords.ts"
source_paths:
  - "apps/learnloop-tauri/src/app/goalWords.ts"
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

# `src/app/goalWords.ts`

Area: [[Reference/Desktop/TypeScript/app/_area|TypeScript/app]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `GoalStanding`, `standingOf`, `wholeDays`, `perDay` and related exports within the desktop's TypeScript/app ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/app/goalWords.ts](../../../../../../apps/learnloop-tauri/src/app/goalWords.ts) |
| Source lines | 119 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/app/_area|TypeScript/app]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/TodayScreen|src/screens/TodayScreen.tsx]] → [[Reference/Desktop/TypeScript/components/GoalBanner|src/components/GoalBanner.tsx]] → [[Reference/Desktop/TypeScript/app/goalWords|src/app/goalWords.ts]]

## Public API

- `export type GoalStanding = "on track" | "getting there" | "needs more practice"` — type, line 9
- `export function standingOf(attainment: number | null): GoalStanding` — function, line 12
- `export function wholeDays(days: number): number` — function, line 24
- `export function perDay(rate: number): string` — function, line 29
- `export function dueWords(dueAt: string | null, now: number = Date.now()): string` — function, line 41
- `export function goalPaceSentence(report: GoalReportSummaryDto, pace: GoalPaceDto, dueAt: string | null, now: number = Date.now()): string` — function, line 55
- `export function partialCauseSentence(detail:` — function, line 92
- `export const SKILL_STATE_WORDS: Record<GoalAtRiskFacetDto["label"], string> =` — const, line 107
- `export function skillActionWords(label: GoalAtRiskFacetDto["label"]): string` — function, line 115

## Internal implementation anchors

- `const f = attainment ?? 0` — const, line 13
- `function plural(n: number, one: string, many: string): string` — function, line 19
- `function daysUntil(dueAt: string | null, now: number): number | null` — function, line 33
- `const due = Date.parse(dueAt)` — const, line 35
- `const d = daysUntil(dueAt, now)` — const, line 42
- `const remaining = report.attemptsRemaining ?? pace.attemptsRemaining` — const, line 56
- `const partial = report.attemptsRemainingIsPartial === true` — const, line 57
- `const dLeft = pace.daysLeft == null ? null : wholeDays(pace.daysLeft)` — const, line 58
- `const overdue = (daysUntil(dueAt, now) ?? 0) < 0` — const, line 59
- `const head = `$` — const, line 68
- `const paceNoun = pace.paceKind === "qualifying" ? "your recent pace on this goal" : "your recent pace"` — const, line 70
- `const allow = dLeft == null ? "there is no due date" : overdue ? `the due date passed $` — const, line 71
- `const days = Math.max(1, Math.ceil(remaining / pace.attemptsPerDay))` — const, line 82
- `const verdict = overdue ? "Behind: the due date has passed." : pace.onPace ? "On pace." : `Behind pace: about $` — const, line 83
- `const causes: string[] = []` — const, line 93

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/app/progressWords|src/app/progressWords.ts]] — import-or-re-export: `dueWords`, `goalPaceSentence`, `standingOf`; references `dueWords`, `goalPaceSentence`, `standingOf`
- [[Reference/Desktop/TypeScript/components/GoalBanner|src/components/GoalBanner.tsx]] — import-or-re-export: `GoalStanding`, `SKILL_STATE_WORDS`, `dueWords`, `goalPaceSentence`, `partialCauseSentence`, `perDay`, `skillActionWords`, `standingOf`, `wholeDays`; references `GoalStanding`, `SKILL_STATE_WORDS`, `dueWords`, `goalPaceSentence`, `partialCauseSentence`, `perDay`, `skillActionWords`, `standingOf`, `wholeDays`
- [[Reference/Desktop/TypeScript/components/GoalCard|src/components/GoalCard.tsx]] — import-or-re-export: `standingOf`; references `standingOf`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `GoalAtRiskFacetDto`, `GoalPaceDto`, `GoalReportSummaryDto`

### Assets, platform, and third-party dependencies

No explicit asset, standard-library, package, or crate dependency was detected.

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Goals Exams and Certification Workflow|Goals, Exams, and Certification Workflow]] — owns the end-to-end goal path.
- [[Concepts/Goals and Certification|Goals and Certification]] — owns goal and certification semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [tests/test_sidecar_goals.py](../../../../../../tests/test_sidecar_goals.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_sidecar_exams.py](../../../../../../tests/test_sidecar_exams.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_goal_projection.py](../../../../../../tests/test_goal_projection.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_exam_session.py](../../../../../../tests/test_exam_session.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.

## Modification guidance

- Change this source at its stated ownership boundary, then check every inbound consumer and outbound dependency listed above.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/app/goalWords.ts](../../../../../../apps/learnloop-tauri/src/app/goalWords.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
