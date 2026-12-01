---
title: "Desktop module · src/screens/knowledgeMap/TransparencyStrip.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.knowledgeMap.TransparencyStrip"
language: "TypeScript"
area: "TypeScript/screens/knowledgeMap"
source_path: "apps/learnloop-tauri/src/screens/knowledgeMap/TransparencyStrip.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/knowledgeMap/TransparencyStrip.tsx"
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

# `src/screens/knowledgeMap/TransparencyStrip.tsx`

Area: [[Reference/Desktop/TypeScript/screens/knowledgeMap/_area|TypeScript/screens/knowledgeMap]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `TransparencyStrip` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/knowledgeMap/TransparencyStrip.tsx](../../../../../../../apps/learnloop-tauri/src/screens/knowledgeMap/TransparencyStrip.tsx) |
| Source lines | 337 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/knowledgeMap/_area|TypeScript/screens/knowledgeMap]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/KnowledgeMapScreen|src/screens/KnowledgeMapScreen.tsx]] → [[Reference/Desktop/TypeScript/screens/knowledgeMap/TransparencyStrip|src/screens/knowledgeMap/TransparencyStrip.tsx]]

## Public API

- `export type KnowledgeMapScope = "library" | "goal"` — type, line 7
- `export type DeltaWindow = "off" | "7d" | "30d"` — type, line 8
- `export type ConeDirection = "none" | "upstream" | "downstream"` — type, line 9
- `export interface ProgressMovedItem` — interface, line 11
- `export interface ProgressSummaryData` — interface, line 20
- `export interface DeltaEntry` — interface, line 28
- `export interface DeltaSnapshotData` — interface, line 39
- `export interface CapabilityReceiptItem` — interface, line 46
- `export interface DependencyConeData` — interface, line 60
- `export function TransparencyStrip(` — function, line 86
- `export function CapabilityReceiptsPanel(` — function, line 220

## Internal implementation anchors

- `function shortDate(iso: string): string` — function, line 68
- `const parsed = new Date(iso)` — const, line 69
- `function chipButtonStyle(active: boolean): CSSProperties` — function, line 74
- `const moved = (summary?.movedToDemonstrated ?? []).slice(0, 4)` — const, line 105
- `const pendingCount = summary?.pendingColdCheckCount ?? 0` — const, line 106
- `const toggleCone = (dir: "upstream" | "downstream")` — const, line 237
- `const color = receipt.stage === "demonstrated_cold" ? COLOR.green : receipt.stage === "teach_back" ? COLOR.cyan : receipt.stage === "worked_with_help" ? COLOR.amber : COLOR.textFaint` — const, line 281

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/KnowledgeMapScreen|src/screens/KnowledgeMapScreen.tsx]] — import-or-re-export: `CapabilityReceiptItem`, `CapabilityReceiptsPanel`, `ConeDirection`, `DeltaSnapshotData`, `DeltaWindow`, `DependencyConeData`, `KnowledgeMapScope`, `ProgressMovedItem`, `ProgressSummaryData`, `TransparencyStrip`; references `CapabilityReceiptItem`, `CapabilityReceiptsPanel`, `ConeDirection`, `DeltaSnapshotData`, `DeltaWindow`, `DependencyConeData`, `KnowledgeMapScope`, `ProgressMovedItem`, `ProgressSummaryData`, `TransparencyStrip`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/components/term|src/components/term.tsx]] — import-or-re-export; imports `COLOR`, `FONT_MONO`, `Faint`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Build a Study Map|Build a Study Map]] — owns the map-building journey.
- [[Concepts/Canonical Knowledge Model#Core entities|canonical knowledge entities]] — owns graph meaning.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/knowledgeMap/TransparencyStrip.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/knowledgeMap/TransparencyStrip.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [tests/test_sidecar_knowledge_model.py](../../../../../../../tests/test_sidecar_knowledge_model.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_graph_editor_reads.py](../../../../../../../tests/test_graph_editor_reads.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_graph_edit_proposals.py](../../../../../../../tests/test_graph_edit_proposals.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_build_study_map_routing.py](../../../../../../../tests/test_build_study_map_routing.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/knowledgeMap/TransparencyStrip.tsx](../../../../../../../apps/learnloop-tauri/src/screens/knowledgeMap/TransparencyStrip.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
