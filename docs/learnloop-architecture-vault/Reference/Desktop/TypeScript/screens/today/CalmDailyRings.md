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
| Source lines | 306 |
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

- `export type PauseReason = "rest" | "travel" | "crunch" | "other"` — type, line 6
- `export interface RingMetric` — interface, line 8
- `export interface DailyRingsData` — interface, line 16
- `export interface RhythmDot` — interface, line 26
- `export interface HumaneStreakData` — interface, line 32
- `export interface Trends28dData` — interface, line 44
- `export function CalmDailyRings(` — function, line 122

## Internal implementation anchors

- `interface CalmDailyRingsProps` — interface, line 61
- `function RingArc(` — function, line 69
- `const clamped = Math.max(0, Math.min(1, progress))` — const, line 84
- `const circumference = 2 * Math.PI * radius` — const, line 85
- `const dashOffset = circumference * (1 - clamped)` — const, line 86
- `const PAUSE_REASONS:` — const, line 115
- `const isPaused = dot.status === "paused"` — const, line 271
- `const isActive = dot.status === "active"` — const, line 272
- `const isOpen = dot.status === "today_open"` — const, line 273
- `const title = isPaused ? `$` — const, line 274

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/TodayScreen|src/screens/TodayScreen.tsx]] — import-or-re-export: `CalmDailyRings`; references `CalmDailyRings`
- [[Reference/Desktop/TypeScript/screens/today/TodayPlace|src/screens/today/TodayPlace.tsx]] — import-or-re-export: `CalmDailyRings`; references `CalmDailyRings`
- [[Reference/Desktop/TypeScript/screens/today/useAdherenceSurface|src/screens/today/useAdherenceSurface.ts]] — import-or-re-export: `DailyRingsData`, `HumaneStreakData`, `PauseReason`, `RhythmDot`, `RingMetric`, `Trends28dData`; references `DailyRingsData`, `HumaneStreakData`, `PauseReason`, `RhythmDot`, `RingMetric`, `Trends28dData`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/components/term|src/components/term.tsx]] — import-or-re-export; imports `COLOR`, `FONT_MONO`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Start a Learning Cycle#Desktop|desktop learning cycle]] — shows the user-facing session path.
- [[Concepts/Learning System#One attempt|one-attempt model]] — owns learning semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/today/CalmDailyRings.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/today/CalmDailyRings.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/today/CalmDailyRings.tsx](../../../../../../../apps/learnloop-tauri/src/screens/today/CalmDailyRings.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
