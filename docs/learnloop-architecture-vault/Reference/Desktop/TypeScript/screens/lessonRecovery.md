---
title: "Desktop module · src/screens/lessonRecovery.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.lessonRecovery"
language: "TypeScript"
area: "TypeScript/screens"
source_path: "apps/learnloop-tauri/src/screens/lessonRecovery.ts"
source_paths:
  - "apps/learnloop-tauri/src/screens/lessonRecovery.ts"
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

# `src/screens/lessonRecovery.ts`

Area: [[Reference/Desktop/TypeScript/screens/_area|TypeScript/screens]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `UnresolvedKind`, `UnresolvedState`, `NotSentReason`, `UnresolvedStep` and related exports within the desktop's TypeScript/screens ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/lessonRecovery.ts](../../../../../../apps/learnloop-tauri/src/screens/lessonRecovery.ts) |
| Source lines | 218 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/_area|TypeScript/screens]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/LessonScreen|src/screens/LessonScreen.tsx]] → [[Reference/Desktop/TypeScript/screens/LessonView|src/screens/LessonView.tsx]] → [[Reference/Desktop/TypeScript/screens/lessonRecovery|src/screens/lessonRecovery.ts]]

## Public API

- `export type UnresolvedKind = "reply" | "prediction" | "check" | "probe"` — type, line 23
- `export type UnresolvedState = "checking" | "pending" | "returned" | "not_sent"` — type, line 26
- `export type NotSentReason = "lesson_busy" | "lessons_unavailable"` — type, line 29
- `export interface UnresolvedStep` — interface, line 31
- `export function newRequestId(now: number = Date.now()): string` — function, line 55
- `export function questionRef(kind: UnresolvedKind, view: LessonViewDto | null | undefined): string | null` — function, line 72
- `export function resendable(step: UnresolvedStep): boolean` — function, line 82
- `export const lessonRecovery = new LessonRecoveryStore()` — const, line 218

## Internal implementation anchors

- `const HELD = new Set(["journaled", "done", "settled"])` — const, line 49
- `const ULID_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"` — const, line 52
- `let time = ""` — let, line 56
- `let rest = now` — let, line 57
- `const bytes = new Uint8Array(16)` — const, line 62
- `const KINDS: Partial<Record<LessonTurnInput["action"], UnresolvedKind>> =` — const, line 87
- `class LessonRecoveryStore` — class, line 91
- `const step = this.steps.get(lessonId)` — const, line 147
- `const found = known.find((entry)` — const, line 149
- `const state: UnresolvedState = running.has(found.requestId) ? "checking" : "pending"` — const, line 159
- `const row = inputs.find((entry)` — const, line 169
- `const kind = KINDS[row.action] as UnresolvedKind` — const, line 172
- `const text = String(row.payload?.text ?? row.payload?.answer ?? "")` — const, line 173
- `const ref = (row.ref.checkRef ?? row.ref.probeRef ?? row.ref.predictionRef ?? null) as string | null` — const, line 174
- `const input: LessonTurnInput =` — const, line 175
- `const step = this.steps.get(lessonId)` — const, line 194

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/LessonView|src/screens/LessonView.tsx]] — import-or-re-export: `NotSentReason`, `UnresolvedKind`, `UnresolvedState`, `UnresolvedStep`, `lessonRecovery`, `newRequestId`, `questionRef`, `resendable`; references `NotSentReason`, `UnresolvedKind`, `UnresolvedState`, `UnresolvedStep`, `lessonRecovery`, `newRequestId`, `questionRef`, `resendable`
- [[Reference/Desktop/TypeScript/screens/today/ContinueLessonCard|src/screens/today/ContinueLessonCard.tsx]] — import-or-re-export: `newRequestId`; references `newRequestId`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `LessonInputDto`, `LessonPendingInputDto`, `LessonTurnInput`, `LessonViewDto`

### Assets, platform, and third-party dependencies

No explicit asset, standard-library, package, or crate dependency was detected.

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/LessonScreen.inputs.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonScreen.inputs.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/LessonScreen.continue.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonScreen.continue.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/LessonScreen.busy.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonScreen.busy.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/lessonRecovery.ts](../../../../../../apps/learnloop-tauri/src/screens/lessonRecovery.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
