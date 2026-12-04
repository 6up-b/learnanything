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
| Source lines | 248 |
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

- `export interface CompareTableColumn` — interface, line 5
- `export interface CompareTableSourceCell` — interface, line 13
- `export interface CompareTableLearnerCell` — interface, line 23
- `export interface CompareTableRow` — interface, line 27
- `export interface CompareTablePayload` — interface, line 35
- `export interface CompareTableBlockProps` — interface, line 41
- `export function CompareTableBlock(` — function, line 54

## Internal implementation anchors

- `const columns = Array.isArray(payload?.columns) ? payload.columns : []` — const, line 65
- `const rows = Array.isArray(payload?.rows) ? payload.rows : []` — const, line 66
- `const cellKey = (rowId: string, colId: string)` — const, line 73
- `const submitPoint = ()` — const, line 75
- `const trimmed = pointDraft.trim()` — const, line 76
- `const submitBook = ()` — const, line 83
- `const trimmed = bookDraft.trim()` — const, line 84
- `const cell = row.cells?.[col.col_id] ??` — const, line 117
- `const key = cellKey(row.row_id, col.col_id)` — const, line 119
- `const value = drafts[key] ?? cell.body_md ?? ""` — const, line 120
- `const next = event.target.value` — const, line 132
- `const committed = drafts[key]` — const, line 136
- `const isVeiled = Boolean(veiled || row.veiled || cell.veiled)` — const, line 145
- `const extId = cell.extraction_id ?? col.extraction_id ?? null` — const, line 153
- `const spanId = cell.span_id ?? null` — const, line 154

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/pads/PadStackWindow|src/screens/desks/pads/PadStackWindow.tsx]] — import-or-re-export: `CompareTableBlock`, `CompareTablePayload`; references `CompareTableBlock`, `CompareTablePayload`

## Dependencies

### Desktop source modules

No local TypeScript/TSX or Rust module dependency was detected.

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
