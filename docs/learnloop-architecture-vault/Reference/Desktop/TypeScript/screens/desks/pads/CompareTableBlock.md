---
title: "Desktop module · src/screens/desks/pads/CompareTableBlock.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.desks.pads.CompareTableBlock"
language: "TypeScript"
area: "TypeScript/screens/desks/pads"
source_path: "apps/learnloop-tauri/src/screens/desks/pads/CompareTableBlock.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/desks/pads/CompareTableBlock.tsx"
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

# `src/screens/desks/pads/CompareTableBlock.tsx`

Area: [[Reference/Desktop/TypeScript/screens/desks/pads/_area|TypeScript/screens/desks/pads]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `CompareTableBlock` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/desks/pads/CompareTableBlock.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/pads/CompareTableBlock.tsx) |
| Source lines | 318 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/desks/pads/_area|TypeScript/screens/desks/pads]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/pads/PadStackWindow|src/screens/desks/pads/PadStackWindow.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/pads/CompareTableBlock|src/screens/desks/pads/CompareTableBlock.tsx]]

## Public API

- `export interface CompareTableColumn` — interface, line 6
- `export interface CompareTableSourceCell` — interface, line 14
- `export interface CompareTableLearnerCell` — interface, line 24
- `export interface CompareTableRow` — interface, line 28
- `export interface CompareTablePayload` — interface, line 36
- `export type CellSaveOutcome =` — type, line 44
- `export interface CompareTableBlockProps` — interface, line 55
- `export function CompareTableBlock(` — function, line 72

## Internal implementation anchors

- `interface CellEdit` — interface, line 48
- `const columns = Array.isArray(payload?.columns) ? payload.columns : []` — const, line 84
- `const rows = Array.isArray(payload?.rows) ? payload.rows : []` — const, line 85
- `const editsRef = useRef(edits)` — const, line 87
- `const heldRef = useRef(held)` — const, line 89
- `const unresolved: Record<string, CellDraft> =` — const, line 93
- `const cellKey = (rowId: string, colId: string)` — const, line 104
- `const settle = (key: string, saved: string, outcome: CellSaveOutcome)` — const, line 106
- `const edit = prev[key]` — const, line 108
- `const save = (rowId: string, colId: string)` — const, line 121
- `const key = cellKey(rowId, colId)` — const, line 122
- `const edit = editsRef.current[key]` — const, line 123
- `const outcome = onEditYouCell?.(rowId, colId, edit.draft, edit.base)` — const, line 130
- `const submitPoint = ()` — const, line 139
- `const trimmed = pointDraft.trim()` — const, line 140
- `const submitBook = ()` — const, line 147
- `const trimmed = bookDraft.trim()` — const, line 148
- `const cell = row.cells?.[col.col_id] ??` — const, line 181
- `const key = cellKey(row.row_id, col.col_id)` — const, line 183
- `const shown = cell.body_md ?? ""` — const, line 184
- `const edit = edits[key]` — const, line 185
- `const next = event.target.value` — const, line 201
- `const isVeiled = Boolean(veiled || row.veiled || cell.veiled)` — const, line 215
- `const extId = cell.extraction_id ?? col.extraction_id ?? null` — const, line 223
- `const spanId = cell.span_id ?? null` — const, line 224

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/pads/PadStackWindow|src/screens/desks/pads/PadStackWindow.tsx]] — import-or-re-export: `CellSaveOutcome`, `CompareTableBlock`, `CompareTablePayload`; references `CellSaveOutcome`, `CompareTableBlock`, `CompareTablePayload`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/screens/desks/store|src/screens/desks/store.ts]] — import-or-re-export; imports `CellDraft`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/desks/pads/CompareTableBlock.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/pads/CompareTableBlock.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/desks/pads/CompareTableBlock.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/pads/CompareTableBlock.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
