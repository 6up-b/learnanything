---
title: "Desktop module · src/screens/desks/goal/GoalLayer.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.desks.goal.GoalLayer"
language: "TypeScript"
area: "TypeScript/screens/desks/goal"
source_path: "apps/learnloop-tauri/src/screens/desks/goal/GoalLayer.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/desks/goal/GoalLayer.tsx"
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

# `src/screens/desks/goal/GoalLayer.tsx`

Area: [[Reference/Desktop/TypeScript/screens/desks/goal/_area|TypeScript/screens/desks/goal]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `GoalLayer` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/desks/goal/GoalLayer.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/goal/GoalLayer.tsx) |
| Source lines | 355 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/desks/goal/_area|TypeScript/screens/desks/goal]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/goal/GoalLayer|src/screens/desks/goal/GoalLayer.tsx]]

## Public API

- `export interface GoalReading` — interface, line 44
- `export interface GoalPadAnchor` — interface, line 54
- `export interface GoalDesk` — interface, line 62
- `export function useGoalDesk(` — function, line 86

## Internal implementation anchors

- `type NotNeeded, type PathDependencyTrace, type PathSectionPassInfo, type PathViewMode, type TraceDirection, } from "./PathView"` — type, line 18
- `type PathDependencyTrace, type PathSectionPassInfo, type PathViewMode, type TraceDirection, } from "./PathView"` — type, line 19
- `type PathSectionPassInfo, type PathViewMode, type TraceDirection, } from "./PathView"` — type, line 20
- `type PathViewMode, type TraceDirection, } from "./PathView"` — type, line 21
- `type TraceDirection, } from "./PathView"` — type, line 22
- `function readFlag(key: string | null): boolean` — function, line 25
- `function writeFlag(key: string | null, on: boolean): void` — function, line 34
- `const asked = useMemo(()` — const, line 140
- `const chooseGoal = useCallback((goalId: string | null)` — const, line 146
- `const goal = useGoalLens(` — const, line 151
- `const pending = useRef<unknown>(null)` — const, line 155
- `const shownRef = useRef<WhyState | null>(null)` — const, line 156
- `const handlers = useMemo<MarkHandlers>(()` — const, line 158
- `const now = shownRef.current` — const, line 166
- `const lenses = useMemo(()` — const, line 177
- `const out = new Map<string, ReaderLens | null>()` — const, line 178
- `const lensFor = useCallback((windowId: string)` — const, line 187
- `const focusedWindowId = focused?.windowId ?? null` — const, line 192
- `const focusedReading = focused?.extractionId ?? null` — const, line 193
- `let frame = 0` — let, line 197
- `const read = ()` — const, line 198
- `const host = document.querySelector(`[$` — const, line 200
- `const line = host.getBoundingClientRect().top + 80` — const, line 202
- `const passages = [...host.querySelectorAll<HTMLElement>("[data-span-id]")]` — const, line 203
- `const at = passages.find((element)` — const, line 204
- `const span = at?.getAttribute("data-span-id") ?? null` — const, line 205
- `const schedule = ()` — const, line 208
- `const remove = hubFor(focusedWindowId).listen("document", "scroll", schedule, true)` — const, line 209
- `const handle = timers.set(schedule, 600)` — const, line 211
- `const focusedIndex: LensIndex | null = focused?.extractionId ? indexFor(focused.extractionId) : null` — const, line 216
- `const here: HereView | null = focused ? (focused.extractionId ? hereLine(focusedIndex, topSpan ?? focused.readingSpan, topSpan ? null : focused.where, band) :` — const, line 217
- `const togglePath = useCallback(()` — const, line 222
- `const openLo = useCallback((learningObjectId: string)` — const, line 228
- `const dot = band?.learningObjects?.find((each)` — const, line 229
- `const onNext = useCallback(()` — const, line 233
- `const next = band?.next` — const, line 234
- `const host = (next.check?.host ?? null) as` — const, line 238
- `const notNeeded = useMemo<NotNeeded[]>(()` — const, line 243
- `const out: NotNeeded[] = []` — const, line 244
- `const seen = new Set<string>()` — const, line 245
- `const padLine = useCallback((padIds: readonly string[])` — const, line 256
- `const wanted = new Set(padIds)` — const, line 258
- `const rank = ["core", "supporting", "later", "already_shown", "partial", "skippable", "unmapped"]` — const, line 259
- `let best:` — let, line 260
- `const section = indexFor(anchor.extractionId)?.bySpan.get(anchor.spanId)` — const, line 263
- `const lo = section.learningObjects.find((entry)` — const, line 268
- `const kind = markKind(section.level)` — const, line 269
- `const text = section.held ? "Details are hidden while a cold check is due." : section.level === "skippable" ? `Not needed for your goal · $` — const, line 270
- `const hasBand = Boolean(band)` — const, line 281
- `const bandNode = band ? ( <GoalBand band=` — const, line 282
- `const topChip = !goal.goalId && goal.goals !== null ? <GoalTopChip goals=` — const, line 300
- `const overlays = ( <>` — const, line 301
- `const rowGoal = useCallback((extractionId: string | null, padIds: readonly string[]): ShelfGoal | null` — const, line 332
- `const wanted = new Set(padIds)` — const, line 336
- `const rank = ["core", "supporting", "later", "already_shown", "partial", "skippable", "unmapped"]` — const, line 337
- `let best: ReturnType<LensIndex["bySpan"]["get"]> = undefined` — let, line 338
- `const section = indexFor(anchor.extractionId)?.bySpan.get(anchor.spanId)` — const, line 341
- `const lo = best.learningObjects.find((entry)` — const, line 345
- `const mark = markKind(best.level)` — const, line 346
- `const primaryFor = useCallback((learningObjectId: string)` — const, line 350
- `const primary = band?.learningObjects?.find((dot)` — const, line 351

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] — import-or-re-export: `GoalReading`, `useGoalDesk`; references `GoalReading`, `useGoalDesk`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `DeliverableSectionDto`, `GoalBandDto`
- [[Reference/Desktop/TypeScript/screens/desks/goal/GoalBand|src/screens/desks/goal/GoalBand.tsx]] — import-or-re-export; imports `DeskPosture`, `GoalBand`, `GoalTopChip`, `HereView`
- [[Reference/Desktop/TypeScript/screens/desks/goal/PathView|src/screens/desks/goal/PathView.tsx]] — import-or-re-export; imports `NotNeeded`, `PathDependencyTrace`, `PathSectionPassInfo`, `PathView`, `PathViewMode`, `TraceDirection`
- [[Reference/Desktop/TypeScript/screens/desks/goal/controller|src/screens/desks/goal/controller.ts]] — import-or-re-export; imports `GoalTransport`, `WhyState`, `useGoalLens`
- [[Reference/Desktop/TypeScript/screens/desks/goal/marks|src/screens/desks/goal/marks.tsx]] — import-or-re-export; imports `MarkHandlers`, `WHY_HIDE_MS`, `WHY_OPEN_MS`, `WhyCard`, `readerLens`
- [[Reference/Desktop/TypeScript/screens/desks/goal/model|src/screens/desks/goal/model.ts]] — import-or-re-export; imports `LensIndex`, `ShelfGoal`, `hereLine`, `markKind`, `shelfGoal`
- [[Reference/Desktop/TypeScript/screens/desks/keys/listeners|src/screens/desks/keys/listeners.ts]] — import-or-re-export; imports `WINDOW_ATTRIBUTE`
- [[Reference/Desktop/TypeScript/screens/desks/keys/router|src/screens/desks/keys/router.ts]] — import-or-re-export; imports `Timers`
- [[Reference/Desktop/TypeScript/screens/desks/lifecycle|src/screens/desks/lifecycle.tsx]] — import-or-re-export; imports `ListenerHub`
- [[Reference/Desktop/TypeScript/screens/desks/source/types|src/screens/desks/source/types.ts]] — import-or-re-export; imports `ReaderLens`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Goals Exams and Certification Workflow|Goals, Exams, and Certification Workflow]] — owns the end-to-end goal path.
- [[Concepts/Goals and Certification|Goals and Certification]] — owns goal and certification semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/desks/goal/components.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/goal/components.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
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

1. Modify [apps/learnloop-tauri/src/screens/desks/goal/GoalLayer.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/goal/GoalLayer.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
