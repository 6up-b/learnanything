---
title: "Desktop module · src/screens/lessonActivity.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.lessonActivity"
language: "TypeScript"
area: "TypeScript/screens"
source_path: "apps/learnloop-tauri/src/screens/lessonActivity.ts"
source_paths:
  - "apps/learnloop-tauri/src/screens/lessonActivity.ts"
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

# `src/screens/lessonActivity.ts`

Area: [[Reference/Desktop/TypeScript/screens/_area|TypeScript/screens]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `LessonActivityBatch`, `LessonActivityTracker`, `HeldLessonActivity`, `createLessonActivity` within the desktop's TypeScript/screens ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/lessonActivity.ts](../../../../../../apps/learnloop-tauri/src/screens/lessonActivity.ts) |
| Source lines | 249 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/_area|TypeScript/screens]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/LessonScreen|src/screens/LessonScreen.tsx]] → [[Reference/Desktop/TypeScript/screens/LessonView|src/screens/LessonView.tsx]] → [[Reference/Desktop/TypeScript/screens/lessonActivity|src/screens/lessonActivity.ts]]

## Public API

- `export interface LessonActivityBatch` — interface, line 33
- `export interface LessonActivityTracker` — interface, line 39
- `export interface HeldLessonActivity` — interface, line 53
- `export function createLessonActivity(options:` — function, line 73

## Internal implementation anchors

- `type Kind = "active" | "idle" | "hidden"` — type, line 50
- `const heldAfterStop: HeldLessonActivity[] = []` — const, line 63
- `function newSessionId(): string` — function, line 65
- `const now = options.now ?? (()` — const, line 82
- `const session = options.screenSession ?? newSessionId()` — const, line 83
- `const held = options.held ?? heldAfterStop` — const, line 84
- `const vault = vaultKey()` — const, line 86
- `let seq = 0` — let, line 87
- `let stopped = false` — let, line 88
- `let sendingOwn = false` — let, line 89
- `let sendingCarried = false` — let, line 90
- `let pending: LessonActivityIntervalDto[] = []` — let, line 91
- `let carried: HeldLessonActivity[] = []` — let, line 93
- `let start = now()` — let, line 94
- `let kind: Kind = options.foreground === false ? "hidden" : "active"` — let, line 95
- `let lastInput = start` — let, line 96
- `function emit(from: number, to: number, foreground: boolean): void` — function, line 98
- `function settle(at: number): void` — function, line 106
- `const last = Math.max(start, lastInput)` — const, line 108
- `function cut(at: number): void` — function, line 116
- `function inVault(gatheredIn: string | null): boolean` — function, line 122
- `function adopt(): void` — function, line 131
- `function deliver(lessonId: string, intervals: LessonActivityIntervalDto[]): Promise<unknown>` — function, line 136
- `async function drainOwn(): Promise<void>` — function, line 147
- `const batch = pending` — const, line 149
- `async function drainCarried(): Promise<void>` — function, line 171
- `const failed: HeldLessonActivity[] = []` — const, line 172
- `const other = carried.shift()` — const, line 175
- `function send(): void` — function, line 190
- `const at = now()` — const, line 209
- `const at = now()` — const, line 219
- `const at = now()` — const, line 233
- `const at = now()` — const, line 240

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/LessonView|src/screens/LessonView.tsx]] — import-or-re-export: `LessonActivityTracker`, `createLessonActivity`; references `LessonActivityTracker`, `createLessonActivity`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `LessonActivityIntervalDto`
- [[Reference/Desktop/TypeScript/app/vaultTransition|src/app/vaultTransition.ts]] — import-or-re-export; imports `vaultKey`
- [[Reference/Desktop/TypeScript/screens/reader/useReaderVisit|src/screens/reader/useReaderVisit.ts]] — import-or-re-export; imports `VISIT_IDLE_MS`

### Assets, platform, and third-party dependencies

No explicit asset, standard-library, package, or crate dependency was detected.

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/lessonActivity.test.ts](../../../../../../apps/learnloop-tauri/src/screens/lessonActivity.test.ts) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/lessonActivity.ts](../../../../../../apps/learnloop-tauri/src/screens/lessonActivity.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
