---
title: "Desktop module · src/screens/today/ringMotion.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.today.ringMotion"
language: "TypeScript"
area: "TypeScript/screens/today"
source_path: "apps/learnloop-tauri/src/screens/today/ringMotion.ts"
source_paths:
  - "apps/learnloop-tauri/src/screens/today/ringMotion.ts"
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

# `src/screens/today/ringMotion.ts`

Area: [[Reference/Desktop/TypeScript/screens/today/_area|TypeScript/screens/today]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `RingKey`, `RING_KEYS`, `RingProgress`, `RING_MOTION_MS` and related exports within the desktop's TypeScript/screens/today ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/today/ringMotion.ts](../../../../../../../apps/learnloop-tauri/src/screens/today/ringMotion.ts) |
| Source lines | 138 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/today/_area|TypeScript/screens/today]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/TodayScreen|src/screens/TodayScreen.tsx]] → [[Reference/Desktop/TypeScript/screens/today/CalmDailyRings|src/screens/today/CalmDailyRings.tsx]] → [[Reference/Desktop/TypeScript/screens/today/ringMotion|src/screens/today/ringMotion.ts]]

## Public API

- `export type RingKey = "showUp" | "activeRecall" | "readingSynthesis"` — type, line 9
- `export const RING_KEYS: readonly RingKey[] = ["showUp", "activeRecall", "readingSynthesis"]` — const, line 10
- `export type RingProgress = Record<RingKey, number>` — type, line 11
- `export const RING_MOTION_MS = 700` — const, line 14
- `export const RING_EASING = "cubic-bezier(0.22, 1, 0.36, 1)"` — const, line 16
- `export const RINGS_SEEN_PREFIX = "learnloop.today.rings-seen."` — const, line 18
- `export interface RingMotion` — interface, line 20
- `export function readSeen(day: string): RingProgress | null` — function, line 42
- `export function writeSeen(day: string, progress: RingProgress): void` — function, line 62
- `export function planMotion(seen: RingProgress | null, now: RingProgress, still: boolean): Record<RingKey, RingMotion>` — function, line 77
- `export type RingPhase = "from" | "to" | "settled"` — type, line 88
- `export function useRingMotion(day: string, now: RingProgress):` — function, line 109

## Internal implementation anchors

- `function storage(): Storage | null` — function, line 29
- `function clamp(value: number): number` — function, line 37
- `const store = storage()` — const, line 43
- `const raw = store.getItem(RINGS_SEEN_PREFIX + day)` — const, line 46
- `const parsed = JSON.parse(raw) as Partial<Record<RingKey, unknown>>` — const, line 48
- `const out =` — const, line 49
- `const value = parsed[key]` — const, line 51
- `const store = storage()` — const, line 63
- `const key = store.key(index)` — const, line 67
- `const out =` — const, line 78
- `const to = clamp(now[key])` — const, line 80
- `const from = seen ? clamp(seen[key]) : to` — const, line 81
- `const moving = !still && seen !== null && to > from + 1e-6` — const, line 82
- `function nextFrame(run: ()` — function, line 90
- `let inner = 0` — let, line 93
- `const outer = window.requestAnimationFrame(()` — const, line 94
- `const timer = setTimeout(run, 16)` — const, line 102
- `const signature = `$` — const, line 110
- `const motion = useMemo(()` — const, line 113
- `const anyMoving = RING_KEYS.some((key)` — const, line 114
- `let settle: ReturnType<typeof setTimeout> | undefined` — let, line 124
- `const cancel = nextFrame(()` — const, line 125
- `const phase: RingPhase = state.signature === signature ? state.phase : anyMoving ? "from" : "settled"` — const, line 136

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/today/CalmDailyRings|src/screens/today/CalmDailyRings.tsx]] — import-or-re-export: `RING_EASING`, `RING_MOTION_MS`, `RingMotion`, `RingPhase`, `useRingMotion`; references `RING_EASING`, `RING_MOTION_MS`, `RingMotion`, `RingPhase`, `useRingMotion`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/components/Waiting|src/components/Waiting.tsx]] — import-or-re-export; imports `reducedMotion`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Start a Learning Cycle#Desktop|desktop learning cycle]] — shows the user-facing session path.
- [[Concepts/Learning System#One attempt|one-attempt model]] — owns learning semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/today/CalmDailyRingsMotion.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/today/CalmDailyRingsMotion.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/today/ringMotion.ts](../../../../../../../apps/learnloop-tauri/src/screens/today/ringMotion.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
