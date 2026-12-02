---
title: "Desktop module · src/screens/desks/goal/PathView.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.desks.goal.PathView"
language: "TypeScript"
area: "TypeScript/screens/desks/goal"
source_path: "apps/learnloop-tauri/src/screens/desks/goal/PathView.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/desks/goal/PathView.tsx"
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

# `src/screens/desks/goal/PathView.tsx`

Area: [[Reference/Desktop/TypeScript/screens/desks/goal/_area|TypeScript/screens/desks/goal]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `PathView` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/desks/goal/PathView.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/goal/PathView.tsx) |
| Source lines | 618 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/desks/goal/_area|TypeScript/screens/desks/goal]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/goal/GoalLayer|src/screens/desks/goal/GoalLayer.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/goal/PathView|src/screens/desks/goal/PathView.tsx]]

## Public API

- `export interface NotNeeded` — interface, line 9
- `export type PathViewMode = "rail" | "full"` — type, line 15
- `export type PathTab = "spine" | "dag" | "trace"` — type, line 16
- `export type TraceDirection = "upstream" | "downstream"` — type, line 17
- `export interface PathDependencyNode` — interface, line 19
- `export interface PathDependencyTrace` — interface, line 26
- `export interface PathSectionPassInfo` — interface, line 32
- `export interface PathTraceEntry` — interface, line 42
- `export function PathView(` — function, line 97

## Internal implementation anchors

- `type Line = NonNullable<GoalBandDto["path"]>["lines"][number]` — type, line 51
- `function readiness(dot: GoalBandLoDto): string` — function, line 53
- `function readinessGlyph(dot: GoalBandLoDto): string` — function, line 59
- `function paceLine(band: GoalBandDto): string` — function, line 65
- `const pace = band.pace` — const, line 66
- `function ScopeCorrection(` — function, line 76
- `const ref = useRef<HTMLDivElement | null>(null)` — const, line 160
- `const activeMode: PathViewMode = mode ?? uncontrolledMode` — const, line 162
- `const lines = useMemo( ()` — const, line 172
- `const dots = band.learningObjects ?? []` — const, line 176
- `const needed = dots.filter((dot)` — const, line 177
- `const prerequisites = dots.filter((dot)` — const, line 178
- `const depthLabel = band.depths?.find((depth)` — const, line 179
- `const handleToggleMode = ()` — const, line 181
- `const handleTraceToggle = (loId: string, direction: TraceDirection)` — const, line 188
- `const highlightedIds = useMemo<Set<string> | null>(()` — const, line 199
- `const result = new Set<string>([loId])` — const, line 202
- `const trace = dependencyTrace?.[loId]` — const, line 203
- `const list = direction === "upstream" ? trace.upstreamBlockers : trace.downstreamUnlocks` — const, line 205
- `const idx = dots.findIndex((d)` — const, line 210
- `const candidate = dots[i]` — const, line 214
- `const candidate = dots[i]` — const, line 221
- `const derivedTrace = useMemo<readonly PathTraceEntry[]>(()` — const, line 231
- `const out: PathTraceEntry[] = []` — const, line 233
- `const onKeyDown = (event: ReactKeyboardEvent)` — const, line 248
- `const resolvePassInfo = (line: Line | undefined): PathSectionPassInfo | null` — const, line 274
- `const compositeKey = `$` — const, line 276
- `const isRail = activeMode === "rail"` — const, line 280
- `const containerClass = isRail ? "gpath desk-gpath gpath-rail" : "ovl gpath desk-gpath"` — const, line 281
- `const containerStyle = isRail ?` — const, line 282
- `const line = lines.get(dot.learningObjectId)` — const, line 391
- `const later = dot.kind === "later"` — const, line 392
- `const isHere = here === dot.learningObjectId` — const, line 393
- `const isDimmedByTrace = highlightedIds !== null && !highlightedIds.has(dot.learningObjectId)` — const, line 394
- `const isTraceSource = activeTrace?.loId === dot.learningObjectId` — const, line 395
- `const secPass = resolvePassInfo(line)` — const, line 396
- `const line = lines.get(dot.learningObjectId)` — const, line 563
- `const isDimmedByTrace = highlightedIds !== null && !highlightedIds.has(dot.learningObjectId)` — const, line 564

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/goal/GoalLayer|src/screens/desks/goal/GoalLayer.tsx]] — import-or-re-export: `NotNeeded`, `PathDependencyTrace`, `PathSectionPassInfo`, `PathView`, `PathViewMode`, `TraceDirection`; references `NotNeeded`, `PathDependencyTrace`, `PathSectionPassInfo`, `PathView`, `PathViewMode`, `TraceDirection`
- [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]] — import-or-re-export: `PathDependencyNode`, `PathDependencyTrace`, `PathSectionPassInfo`, `PathViewMode`, `TraceDirection`; references `PathDependencyNode`, `PathDependencyTrace`, `PathSectionPassInfo`, `PathViewMode`, `TraceDirection`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `DeliverableSectionDto`, `GoalBandDto`, `GoalBandLoDto`, `GoalLensSectionDto`, `ReadingPathDepth`
- [[Reference/Desktop/TypeScript/screens/desks/goal/model|src/screens/desks/goal/model.ts]] — import-or-re-export; imports `formatDay`, `goalLabel`, `readOrNot`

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

1. Modify [apps/learnloop-tauri/src/screens/desks/goal/PathView.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/goal/PathView.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
