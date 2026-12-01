---
title: "Desktop module · src/screens/desks/deskEventBus.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.desks.deskEventBus"
language: "TypeScript"
area: "TypeScript/screens/desks"
source_path: "apps/learnloop-tauri/src/screens/desks/deskEventBus.ts"
source_paths:
  - "apps/learnloop-tauri/src/screens/desks/deskEventBus.ts"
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

# `src/screens/desks/deskEventBus.ts`

Area: [[Reference/Desktop/TypeScript/screens/desks/_area|TypeScript/screens/desks]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `ElasticHighlightPayload`, `ElasticClearPayload`, `FlowSymbolLookupPayload`, `FlowPinChangePayload` and related exports within the desktop's TypeScript/screens/desks ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/desks/deskEventBus.ts](../../../../../../../apps/learnloop-tauri/src/screens/desks/deskEventBus.ts) |
| Source lines | 129 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/desks/_area|TypeScript/screens/desks]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]] → [[Reference/Desktop/TypeScript/screens/desks/deskEventBus|src/screens/desks/deskEventBus.ts]]

## Public API

- `export interface ElasticHighlightPayload` — interface, line 5
- `export interface ElasticClearPayload` — interface, line 13
- `export interface FlowSymbolLookupPayload` — interface, line 18
- `export interface FlowPinChangePayload` — interface, line 28
- `export interface DeskEventMap` — interface, line 33
- `export type DeskEventName = keyof DeskEventMap` — type, line 40
- `export const deskEventBus = new DeskEventBus()` — const, line 125
- `export function resetDeskEventBusForTests(): void` — function, line 127

## Internal implementation anchors

- `type Listener<K extends DeskEventName> = (payload: DeskEventMap[K])` — type, line 41
- `const LOOKUP_WINDOW_MS = 120_000` — const, line 43
- `const MAX_RECENT_LOOKUPS = 3` — const, line 44
- `class DeskEventBus` — class, line 46
- `const item = payload as FlowSymbolLookupPayload` — const, line 53
- `const now = item.timestampMs ?? Date.now()` — const, line 54
- `const pin = payload as FlowPinChangePayload` — const, line 60
- `const set = this.listeners.get(event)` — const, line 68
- `let set = this.listeners.get(event)` — let, line 80
- `const wrapped = listener as Listener<DeskEventName>` — const, line 85
- `const off = this.on(event, (payload)` — const, line 93
- `const all: string[] = []` — const, line 111

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/source/FormulaDagCard|src/screens/desks/source/FormulaDagCard.tsx]] — import-or-re-export: `deskEventBus`; references `deskEventBus`
- [[Reference/Desktop/TypeScript/screens/desks/source/PinStrip|src/screens/desks/source/PinStrip.tsx]] — import-or-re-export: `deskEventBus`; references `deskEventBus`
- [[Reference/Desktop/TypeScript/screens/desks/source/SymbolGlossPopover|src/screens/desks/source/SymbolGlossPopover.tsx]] — import-or-re-export: `deskEventBus`; references `deskEventBus`
- [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]] — import-or-re-export: `ElasticHighlightPayload`, `deskEventBus`; references `ElasticHighlightPayload`, `deskEventBus`

## Dependencies

### Desktop source modules

No local TypeScript/TSX or Rust module dependency was detected.

### Assets, platform, and third-party dependencies

No explicit asset, standard-library, package, or crate dependency was detected.

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/desks/useWb3Desk.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/desks/useWb3Desk.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/desks/source/FormulaDagCard.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/desks/source/FormulaDagCard.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/desks/deskEventBus.ts](../../../../../../../apps/learnloop-tauri/src/screens/desks/deskEventBus.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
