---
title: "Desktop module · src/screens/desks/whispers.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.desks.whispers"
language: "TypeScript"
area: "TypeScript/screens/desks"
source_path: "apps/learnloop-tauri/src/screens/desks/whispers.ts"
source_paths:
  - "apps/learnloop-tauri/src/screens/desks/whispers.ts"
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

# `src/screens/desks/whispers.ts`

Area: [[Reference/Desktop/TypeScript/screens/desks/_area|TypeScript/screens/desks]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `WhisperId`, `MechanicWhisper`, `WhisperStorage`, `WhisperTelemetryEvent` and related exports within the desktop's TypeScript/screens/desks ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/desks/whispers.ts](../../../../../../../apps/learnloop-tauri/src/screens/desks/whispers.ts) |
| Source lines | 166 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/desks/_area|TypeScript/screens/desks]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]] → [[Reference/Desktop/TypeScript/screens/desks/whispers|src/screens/desks/whispers.ts]]

## Public API

- `export type WhisperId = "slot_ping_pong" | "repeated_scroll_back" | "repeated_notation_ask"` — type, line 6
- `export interface MechanicWhisper` — interface, line 8
- `export interface WhisperStorage` — interface, line 14
- `export type WhisperTelemetryEvent = |` — type, line 19
- `export const WHISPER_STORAGE_KEY = "ui_mechanic_whispers"` — const, line 23
- `export const WHISPER_AUTO_DISMISS_MS = 10_000` — const, line 24
- `export const WHISPER_CATALOG: Readonly<Record<WhisperId, MechanicWhisper>> =` — const, line 26
- `export function loadSeenWhispers(storage: WhisperStorage | null = defaultStorage()): Set<WhisperId>` — function, line 52
- `export function saveSeenWhispers(seen: Iterable<WhisperId>, storage: WhisperStorage | null = defaultStorage()): void` — function, line 65
- `export class WhisperDetector` — class, line 86

## Internal implementation anchors

- `function defaultStorage(): WhisperStorage | null` — function, line 44
- `const raw = storage.getItem(WHISPER_STORAGE_KEY)` — const, line 55
- `const parsed = JSON.parse(raw)` — const, line 57
- `interface SlotSwitchRecord` — interface, line 74
- `interface ScrollBackRecord` — interface, line 80
- `const cutoff = nowMs - 30_000` — const, line 115
- `const tail = this.slotSwitches.slice(-4)` — const, line 119
- `const pair = new Set([tail[0].fromWindowId, tail[0].toWindowId])` — const, line 120
- `const alternating = tail.every((entry, idx)` — const, line 121
- `const prev = tail[idx - 1]` — const, line 124
- `const cutoff = nowMs - 90_000` — const, line 133
- `const countForTarget = this.scrollBacks.filter((entry)` — const, line 136

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]] — import-or-re-export: `MechanicWhisper`, `WhisperDetector`, `WhisperId`, `WhisperStorage`; references `MechanicWhisper`, `WhisperDetector`, `WhisperId`, `WhisperStorage`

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
- [apps/learnloop-tauri/src/screens/desks/pads/CompareTableBlock.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/desks/pads/CompareTableBlock.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/desks/whispers.ts](../../../../../../../apps/learnloop-tauri/src/screens/desks/whispers.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
