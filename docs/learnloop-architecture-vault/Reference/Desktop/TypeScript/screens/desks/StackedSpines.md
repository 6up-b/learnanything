---
title: "Desktop module · src/screens/desks/StackedSpines.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.desks.StackedSpines"
language: "TypeScript"
area: "TypeScript/screens/desks"
source_path: "apps/learnloop-tauri/src/screens/desks/StackedSpines.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/desks/StackedSpines.tsx"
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

# `src/screens/desks/StackedSpines.tsx`

Area: [[Reference/Desktop/TypeScript/screens/desks/_area|TypeScript/screens/desks]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `StackedSpines` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/desks/StackedSpines.tsx](../../../../../../../apps/learnloop-tauri/src/screens/desks/StackedSpines.tsx) |
| Source lines | 148 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/desks/_area|TypeScript/screens/desks]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/StackedSpines|src/screens/desks/StackedSpines.tsx]]

## Public API

- `export type SpineReadiness = "untested" | "in_progress" | "demonstrated"` — type, line 6
- `export interface StackedSpineItem` — interface, line 8
- `export interface StackedSpinesProps` — interface, line 17
- `export function StackedSpines(` — function, line 74

## Internal implementation anchors

- `const MAX_SPINES_DEFAULT = 4` — const, line 25
- `function readinessDot(readiness: SpineReadiness | undefined): string` — function, line 27
- `const RAIL_STYLE: CSSProperties =` — const, line 33
- `const SPINE_BUTTON_STYLE: CSSProperties =` — const, line 42
- `const ROTATED_TITLE_STYLE: CSSProperties =` — const, line 62
- `const limit = Math.max(1, maxVisible)` — const, line 82
- `const overflowCount = Math.max(0, spines.length - limit)` — const, line 83
- `const hiddenSpines = overflowCount > 0 ? spines.slice(0, overflowCount) : []` — const, line 84
- `const visibleSpines = overflowCount > 0 ? spines.slice(overflowCount) : spines` — const, line 85
- `const dot = readinessDot(spine.readiness)` — const, line 116
- `const label = [spine.title, spine.locationLabel].filter(Boolean).join(" · ")` — const, line 117

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] — import-or-re-export: `StackedSpines`; references `StackedSpines`
- [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]] — import-or-re-export: `StackedSpineItem`; references `StackedSpineItem`

## Dependencies

### Desktop source modules

No local TypeScript/TSX or Rust module dependency was detected.

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/desks/goal/PathView.v3.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/desks/goal/PathView.v3.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/desks/StackedSpines.tsx](../../../../../../../apps/learnloop-tauri/src/screens/desks/StackedSpines.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
