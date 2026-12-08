---
title: "Desktop module · src/screens/today/CalmDailyRings.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.today.CalmDailyRings"
language: "TypeScript"
area: "TypeScript/screens/today"
source_path: "apps/learnloop-tauri/src/screens/today/CalmDailyRings.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/today/CalmDailyRings.tsx"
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

# `src/screens/today/CalmDailyRings.tsx`

Area: [[Reference/Desktop/TypeScript/screens/today/_area|TypeScript/screens/today]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `CalmDailyRings` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/today/CalmDailyRings.tsx](../../../../../../../apps/learnloop-tauri/src/screens/today/CalmDailyRings.tsx) |
| Source lines | 426 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/today/_area|TypeScript/screens/today]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/TodayScreen|src/screens/TodayScreen.tsx]] → [[Reference/Desktop/TypeScript/screens/today/CalmDailyRings|src/screens/today/CalmDailyRings.tsx]]

## Public API

- `export type PauseReason = "rest" | "travel" | "crunch" | "other"` — type, line 10
- `export type SynthesisSource = "pad" | "ink" | "note" | "teach_back" | "reading_time" | "section"` — type, line 13
- `export const SYNTHESIS_SOURCES: readonly SynthesisSource[] = ["pad", "ink", "note", "teach_back", "reading_time", "section"]` — const, line 14
- `export interface RingMetric` — interface, line 16
- `export interface DailyRingsData` — interface, line 28
- `export interface RhythmDot` — interface, line 38
- `export interface HumaneStreakData` — interface, line 44
- `export interface Trends28dData` — interface, line 56
- `export function synthesisClosedLine(ring: RingMetric): string` — function, line 104
- `export function synthesisHint(ring: RingMetric): string` — function, line 110
- `export function CalmDailyRings(` — function, line 210

## Internal implementation anchors

- `interface CalmDailyRingsProps` — interface, line 73
- `const DEFAULT_READING_MINUTES = 5` — const, line 84
- `function sourcePhrase(source: SynthesisSource, ring: RingMetric): string` — function, line 86
- `const phrases = (ring.sources ?? []).map((source)` — const, line 105
- `const toClose = ring.readingMinutesToClose ?? DEFAULT_READING_MINUTES` — const, line 111
- `const read = ring.readingMinutes ?? 0` — const, line 112
- `const left = Math.max(1, Math.ceil(toClose - read))` — const, line 113
- `function shownClosed(closed: boolean, motion: RingMotion, phase: RingPhase): boolean` — function, line 118
- `function RingArc(` — function, line 122
- `const circumference = 2 * Math.PI * radius` — const, line 139
- `const shown = motion.moving && phase === "from" ? motion.from : motion.to` — const, line 140
- `const dashOffset = circumference * (1 - Math.max(0, Math.min(1, shown)))` — const, line 141
- `const running = motion.moving && phase !== "from"` — const, line 142
- `const arcStyle: CSSProperties =` — const, line 143
- `const hintButton: CSSProperties =` — const, line 192
- `const PAUSE_REASONS:` — const, line 203
- `const showUpClosed = shownClosed(showUp.closed, motion.showUp, phase)` — const, line 225
- `const recallClosed = shownClosed(activeRecall.closed, motion.activeRecall, phase)` — const, line 226
- `const synthesisClosed = shownClosed(readingSynthesis.closed, motion.readingSynthesis, phase)` — const, line 227
- `const isPaused = dot.status === "paused"` — const, line 391
- `const isActive = dot.status === "active"` — const, line 392
- `const isOpen = dot.status === "today_open"` — const, line 393
- `const title = isPaused ? `$` — const, line 394

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/TodayScreen|src/screens/TodayScreen.tsx]] — import-or-re-export: `CalmDailyRings`; references `CalmDailyRings`
- [[Reference/Desktop/TypeScript/screens/today/TodayPlace|src/screens/today/TodayPlace.tsx]] — import-or-re-export: `CalmDailyRings`; references `CalmDailyRings`
- [[Reference/Desktop/TypeScript/screens/today/useAdherenceSurface|src/screens/today/useAdherenceSurface.ts]] — import-or-re-export: `DailyRingsData`, `HumaneStreakData`, `PauseReason`, `RhythmDot`, `RingMetric`, `SYNTHESIS_SOURCES`, `SynthesisSource`, `Trends28dData`; references `DailyRingsData`, `HumaneStreakData`, `PauseReason`, `RhythmDot`, `RingMetric`, `SYNTHESIS_SOURCES`, `SynthesisSource`, `Trends28dData`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/components/term|src/components/term.tsx]] — import-or-re-export; imports `COLOR`, `FONT_MONO`
- [[Reference/Desktop/TypeScript/screens/today/ringMotion|src/screens/today/ringMotion.ts]] — import-or-re-export; imports `RING_EASING`, `RING_MOTION_MS`, `RingMotion`, `RingPhase`, `useRingMotion`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Start a Learning Cycle#Desktop|desktop learning cycle]] — shows the user-facing session path.
- [[Concepts/Learning System#One attempt|one-attempt model]] — owns learning semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/today/CalmDailyRingsMotion.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/today/CalmDailyRingsMotion.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/today/CalmDailyRings.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/today/CalmDailyRings.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [tests/test_daily_rings_reading_synthesis.py](../../../../../../../tests/test_daily_rings_reading_synthesis.py) — cross-boundary name contract: references uniquely owned exported name `SYNTHESIS_SOURCES`; it does **not** directly execute this source module.

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/today/CalmDailyRings.tsx](../../../../../../../apps/learnloop-tauri/src/screens/today/CalmDailyRings.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
