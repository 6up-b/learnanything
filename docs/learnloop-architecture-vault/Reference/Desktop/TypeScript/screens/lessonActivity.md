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

Provides `LessonActivityBatch`, `LessonActivityTracker`, `HeldLessonActivity`, `lessonActivityInFlight` and related exports within the desktop's TypeScript/screens ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/lessonActivity.ts](../../../../../../apps/learnloop-tauri/src/screens/lessonActivity.ts) |
| Source lines | 276 |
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
- `export function lessonActivityInFlight(): Promise<void> | null` — function, line 77
- `export function createLessonActivity(options:` — function, line 90

## Internal implementation anchors

- `type Kind = "active" | "idle" | "hidden"` — type, line 50
- `const heldAfterStop: HeldLessonActivity[] = []` — const, line 63
- `const closingRounds = new Set<Promise<void>>()` — const, line 70
- `function newSessionId(): string` — function, line 82
- `const now = options.now ?? (()` — const, line 99
- `const session = options.screenSession ?? newSessionId()` — const, line 100
- `const held = options.held ?? heldAfterStop` — const, line 101
- `const vault = vaultKey()` — const, line 103
- `let seq = 0` — let, line 104
- `let stopped = false` — let, line 105
- `let sendingOwn = false` — let, line 106
- `let ownRound: Promise<void> = Promise.resolve()` — let, line 108
- `let sendingCarried = false` — let, line 109
- `let pending: LessonActivityIntervalDto[] = []` — let, line 110
- `let carried: HeldLessonActivity[] = []` — let, line 112
- `let start = now()` — let, line 113
- `let kind: Kind = options.foreground === false ? "hidden" : "active"` — let, line 114
- `let lastInput = start` — let, line 115
- `function emit(from: number, to: number, foreground: boolean): void` — function, line 117
- `function settle(at: number): void` — function, line 125
- `const last = Math.max(start, lastInput)` — const, line 127
- `function cut(at: number): void` — function, line 135
- `function inVault(gatheredIn: string | null): boolean` — function, line 141
- `function adopt(): void` — function, line 150
- `function deliver(lessonId: string, intervals: LessonActivityIntervalDto[]): Promise<unknown>` — function, line 155
- `async function drainOwn(): Promise<void>` — function, line 166
- `const batch = pending` — const, line 168
- `async function drainCarried(): Promise<void>` — function, line 190
- `const failed: HeldLessonActivity[] = []` — const, line 191
- `const other = carried.shift()` — const, line 194
- `function send(): void` — function, line 209
- `const at = now()` — const, line 228
- `const at = now()` — const, line 238
- `const at = now()` — const, line 252
- `const at = now()` — const, line 259
- `const round = ownRound` — const, line 269
- `const done = ()` — const, line 271

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/app/useReadAgainOnReturn|src/app/useReadAgainOnReturn.ts]] — import-or-re-export: `lessonActivityInFlight`; references `lessonActivityInFlight`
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

- [apps/learnloop-tauri/src/screens/today/ContinueLessonCard.newReply.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/today/ContinueLessonCard.newReply.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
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
