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
| Source lines | 171 |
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

- `export type UnresolvedKind = "reply" | "prediction" | "check" | "probe"` — type, line 22
- `export type UnresolvedState = /** No lesson read since the outcome became unknown: nothing is offered yet. */ | "checking" /** A learner step was recorded after the send and waits for the teacher: Continue asks the teacher about it. */ | "recorded" /** The qu…` — type, line 25
- `export type NotSentReason = "lesson_busy" | "lessons_unavailable"` — type, line 38
- `export interface UnresolvedStep` — interface, line 40
- `export function learnerCount(view: LessonViewDto | null | undefined): number` — function, line 59
- `export function questionRef(kind: UnresolvedKind, view: LessonViewDto | null | undefined): string | null` — function, line 64
- `export function judge(step: UnresolvedStep, view: LessonViewDto): UnresolvedState | "resolved"` — function, line 74
- `export const lessonRecovery = new LessonRecoveryStore()` — const, line 171

## Internal implementation anchors

- `class LessonRecoveryStore` — class, line 80
- `const step = this.steps.get(view.lessonId)` — const, line 134
- `const state = judge(step, view)` — const, line 143

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/LessonView|src/screens/LessonView.tsx]] — import-or-re-export: `NotSentReason`, `UnresolvedKind`, `UnresolvedState`, `learnerCount`, `lessonRecovery`, `questionRef`; references `NotSentReason`, `UnresolvedKind`, `UnresolvedState`, `learnerCount`, `lessonRecovery`, `questionRef`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `LessonTurnInput`, `LessonViewDto`

### Assets, platform, and third-party dependencies

No explicit asset, standard-library, package, or crate dependency was detected.

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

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
