---
title: "Desktop module · src/app/progressWords.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.app.progressWords"
language: "TypeScript"
area: "TypeScript/app"
source_path: "apps/learnloop-tauri/src/app/progressWords.ts"
source_paths:
  - "apps/learnloop-tauri/src/app/progressWords.ts"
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

# `src/app/progressWords.ts`

Area: [[Reference/Desktop/TypeScript/app/_area|TypeScript/app]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `MovedOnYourOwn`, `ProgressSummaryRead`, `ProgressWordsInput`, `ProgressLine` and related exports within the desktop's TypeScript/app ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/app/progressWords.ts](../../../../../../apps/learnloop-tauri/src/app/progressWords.ts) |
| Source lines | 154 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/app/_area|TypeScript/app]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/GraphScreen|src/screens/GraphScreen.tsx]] → [[Reference/Desktop/TypeScript/components/ProgressWords|src/components/ProgressWords.tsx]] → [[Reference/Desktop/TypeScript/app/progressWords|src/app/progressWords.ts]]

## Public API

- `export interface MovedOnYourOwn` — interface, line 19
- `export interface ProgressSummaryRead` — interface, line 25
- `export interface ProgressWordsInput` — interface, line 31
- `export interface ProgressLine` — interface, line 39
- `export function primaryGoalOf(goals: GoalDto[]): GoalDto | null` — function, line 59
- `export function progressLines(input: ProgressWordsInput): ProgressLine[]` — function, line 122
- `export function readProgressSummary(raw: Record<string, unknown> | null | undefined): ProgressSummaryRead | null` — function, line 140

## Internal implementation anchors

- `const SHOWN = 3` — const, line 45
- `function listWords(names: string[], total: number = names.length): string` — function, line 47
- `const shown = names.slice(0, SHOWN)` — const, line 48
- `const more = total - shown.length` — const, line 49
- `const head = shown.length <= 1 ? shown.join("") : `$` — const, line 50
- `function unique(names: string[]): string[]` — function, line 54
- `const active = goals.filter((goal)` — const, line 60
- `const da = a.dueAt ? Date.parse(a.dueAt) : Infinity` — const, line 62
- `const db = b.dueAt ? Date.parse(b.dueAt) : Infinity` — const, line 63
- `function ownLine(summary: ProgressSummaryRead | null): ProgressLine | null` — function, line 69
- `const named = summary.movedToDemonstrated.filter((item)` — const, line 72
- `const names = unique(named)` — const, line 73
- `const total = Math.max(names.length, (summary.allMovedCount ?? 0) - (summary.movedToDemonstrated.length - names.length))` — const, line 75
- `const when = summary.days === 7 ? "this week" : `in the last $` — const, line 76
- `function fadingLines(decay: DecayPressureDto | null): ProgressLine[]` — function, line 80
- `const below = unique(decay.facets.filter((facet)` — const, line 82
- `const lines: ProgressLine[] = []` — const, line 83
- `const next = decay.facets.find((facet)` — const, line 90
- `const days = next.crossesInDays` — const, line 92
- `function goalLines(goal: GoalDto | null, atRisk: GoalAtRiskFacetDto[] | null, now: number): ProgressLine[]` — function, line 98
- `const lines: ProgressLine[] = []` — const, line 100
- `const empty = emptyGoalSentence(goal)` — const, line 101
- `const report = goal.report` — const, line 102
- `const attainment = report?.attainmentFraction ?? report?.onTrackFraction ?? null` — const, line 103
- `const head = `$` — const, line 104
- `const pace = report.pace ? ` $` — const, line 109
- `const gaps = unique(atRisk.filter((row)` — const, line 113
- `const untried = unique(atRisk.filter((row)` — const, line 115
- `const now = input.now ?? Date.now()` — const, line 123
- `const own = ownLine(input.summary)` — const, line 124
- `const fading = fadingLines(input.decay)` — const, line 125
- `const goal = goalLines(input.goal, input.atRisk, now)` — const, line 126
- `const lines = [...(own ? [own] : []), ...fading, ...goal]` — const, line 127
- `const moved = (raw.movedToDemonstrated as Array<Record<string, unknown>>) .filter((item)` — const, line 142

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/components/ProgressWords|src/components/ProgressWords.tsx]] — import-or-re-export: `primaryGoalOf`, `progressLines`, `readProgressSummary`; references `primaryGoalOf`, `progressLines`, `readProgressSummary`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `DecayPressureDto`, `GoalAtRiskFacetDto`, `GoalDto`
- [[Reference/Desktop/TypeScript/app/goalWords|src/app/goalWords.ts]] — import-or-re-export; imports `dueWords`, `goalPaceSentence`, `standingOf`
- [[Reference/Desktop/TypeScript/components/GoalBanner|src/components/GoalBanner.tsx]] — import-or-re-export; imports `emptyGoalSentence`

### Assets, platform, and third-party dependencies

No explicit asset, standard-library, package, or crate dependency was detected.

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/app/progressWords.test.ts](../../../../../../apps/learnloop-tauri/src/app/progressWords.test.ts) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change this source at its stated ownership boundary, then check every inbound consumer and outbound dependency listed above.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/app/progressWords.ts](../../../../../../apps/learnloop-tauri/src/app/progressWords.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
