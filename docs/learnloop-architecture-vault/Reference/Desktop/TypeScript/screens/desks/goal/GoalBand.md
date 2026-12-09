---
title: "Desktop module · src/screens/desks/goal/GoalBand.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.desks.goal.GoalBand"
language: "TypeScript"
area: "TypeScript/screens/desks/goal"
source_path: "apps/learnloop-tauri/src/screens/desks/goal/GoalBand.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/desks/goal/GoalBand.tsx"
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

# `src/screens/desks/goal/GoalBand.tsx`

Area: [[Reference/Desktop/TypeScript/screens/desks/goal/_area|TypeScript/screens/desks/goal]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `GoalBand` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/desks/goal/GoalBand.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/goal/GoalBand.tsx) |
| Source lines | 223 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/desks/goal/_area|TypeScript/screens/desks/goal]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/goal/GoalLayer|src/screens/desks/goal/GoalLayer.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/goal/GoalBand|src/screens/desks/goal/GoalBand.tsx]]

## Public API

- `export type DeskPosture = "syllabus" | "quest"` — type, line 8
- `export interface HereView` — interface, line 10
- `export function GoalBand(` — function, line 31
- `export const NEW_GOAL_LABEL = "a new goal…"` — const, line 200
- `export function GoalTopChip(` — function, line 204

## Internal implementation anchors

- `function choiceLabel(labels: Record<string, string> | null, goal: GoalsListSnapshot["goals"][number], index: number): string` — function, line 19
- `function questReadinessLine(band: GoalBandDto): string` — function, line 23
- `const dots = band.learningObjects ?? []` — const, line 24
- `const demonstrated = dots.filter((dot)` — const, line 25
- `const inProgress = dots.filter((dot)` — const, line 26
- `const untested = dots.filter((dot)` — const, line 27
- `const mapped = band.status !== "no_scope" && band.status !== "not_a_deliverable"` — const, line 68
- `const dots = band.learningObjects ?? []` — const, line 69
- `const next = nextLine(band)` — const, line 70
- `const active = (goals ?? []).filter((goal)` — const, line 71
- `const activePosture: DeskPosture = posture ?? "syllabus"` — const, line 72
- `const showPostureToggle = posture !== undefined || onPostureChange !== undefined` — const, line 73
- `const active = (goals ?? []).filter((goal)` — const, line 206

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/goal/GoalLayer|src/screens/desks/goal/GoalLayer.tsx]] — import-or-re-export: `DeskPosture`, `GoalBand`, `GoalTopChip`, `HereView`; references `DeskPosture`, `GoalBand`, `GoalTopChip`, `HereView`
- [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]] — import-or-re-export: `DeskPosture`; references `DeskPosture`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `GoalBandDto`, `GoalsListSnapshot`, `ReadingPathDepth`
- [[Reference/Desktop/TypeScript/screens/desks/goal/model|src/screens/desks/goal/model.ts]] — import-or-re-export; imports `countsLine`, `dotClasses`, `dotTitle`, `formatDay`, `goalLabel`, `nextLine`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Goals Exams and Certification Workflow|Goals, Exams, and Certification Workflow]] — owns the end-to-end goal path.
- [[Concepts/Goals and Certification|Goals and Certification]] — owns goal and certification semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/desks/goal/protection.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/goal/protection.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/desks/goal/components.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/goal/components.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/desks/goal/PathView.v3.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/goal/PathView.v3.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [tests/test_sidecar_goals.py](../../../../../../../../tests/test_sidecar_goals.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_sidecar_exams.py](../../../../../../../../tests/test_sidecar_exams.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_goal_projection.py](../../../../../../../../tests/test_goal_projection.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_exam_session.py](../../../../../../../../tests/test_exam_session.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/desks/goal/GoalBand.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/goal/GoalBand.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
