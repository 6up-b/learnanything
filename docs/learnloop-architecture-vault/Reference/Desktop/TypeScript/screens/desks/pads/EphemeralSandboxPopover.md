---
title: "Desktop module · src/screens/desks/pads/EphemeralSandboxPopover.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.desks.pads.EphemeralSandboxPopover"
language: "TypeScript"
area: "TypeScript/screens/desks/pads"
source_path: "apps/learnloop-tauri/src/screens/desks/pads/EphemeralSandboxPopover.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/desks/pads/EphemeralSandboxPopover.tsx"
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

# `src/screens/desks/pads/EphemeralSandboxPopover.tsx`

Area: [[Reference/Desktop/TypeScript/screens/desks/pads/_area|TypeScript/screens/desks/pads]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `EphemeralSandboxPopover` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/desks/pads/EphemeralSandboxPopover.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/pads/EphemeralSandboxPopover.tsx) |
| Source lines | 148 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/desks/pads/_area|TypeScript/screens/desks/pads]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/pads/EphemeralSandboxPopover|src/screens/desks/pads/EphemeralSandboxPopover.tsx]]

## Public API

- `export interface SandboxEvalResult` — interface, line 6
- `export interface EphemeralSandboxPopoverProps` — interface, line 17
- `export function EphemeralSandboxPopover(` — function, line 33

## Internal implementation anchors

- `function summarizeOutput(result: SandboxEvalResult | null): string` — function, line 25
- `const repr = result.resultRepr ?? result.result_repr` — const, line 27
- `const runCode = async ()` — const, line 53
- `const trimmed = code.trim()` — const, line 54
- `const out = await onEval(trimmed)` — const, line 58
- `const keep = ()` — const, line 72
- `const trimmed = code.trim()` — const, line 73
- `const handleKeyDown = (event: React.KeyboardEvent)` — const, line 78
- `const repr = result ? (result.resultRepr ?? result.result_repr ?? null) : null` — const, line 97
- `const vars = result?.variables ? Object.entries(result.variables) : []` — const, line 98

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] — import-or-re-export: `EphemeralSandboxPopover`; references `EphemeralSandboxPopover`
- [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]] — import-or-re-export: `SandboxEvalResult`; references `SandboxEvalResult`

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

1. Modify [apps/learnloop-tauri/src/screens/desks/pads/EphemeralSandboxPopover.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/pads/EphemeralSandboxPopover.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
