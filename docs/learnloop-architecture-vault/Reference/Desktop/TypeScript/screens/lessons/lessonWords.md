---
title: "Desktop module · src/screens/lessons/lessonWords.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.lessons.lessonWords"
language: "TypeScript"
area: "TypeScript/screens/lessons"
source_path: "apps/learnloop-tauri/src/screens/lessons/lessonWords.ts"
source_paths:
  - "apps/learnloop-tauri/src/screens/lessons/lessonWords.ts"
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

# `src/screens/lessons/lessonWords.ts`

Area: [[Reference/Desktop/TypeScript/screens/lessons/_area|TypeScript/screens/lessons]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `stepOfPlan`, `stepWords`, `dayWords` within the desktop's TypeScript/screens/lessons ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/lessons/lessonWords.ts](../../../../../../../apps/learnloop-tauri/src/screens/lessons/lessonWords.ts) |
| Source lines | 31 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/lessons/_area|TypeScript/screens/lessons]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/lessons/LessonsPage|src/screens/lessons/LessonsPage.tsx]] → [[Reference/Desktop/TypeScript/screens/lessons/lessonWords|src/screens/lessons/lessonWords.ts]]

## Public API

- `export function stepOfPlan(plan: ReadonlyArray<` — function, line 6
- `export function stepWords(step: LessonStepDto | null | undefined): string | null` — function, line 16
- `export function dayWords(iso: string | null | undefined, now: Date = new Date()): string | null` — function, line 21

## Internal implementation anchors

- `const index = plan.findIndex((node)` — const, line 9
- `const when = new Date(iso)` — const, line 23
- `const midnight = (date: Date)` — const, line 25
- `const days = Math.round((midnight(now) - midnight(when)) / 86_400_000)` — const, line 26
- `const month = when.toLocaleDateString("en-US",` — const, line 29

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/LessonView|src/screens/LessonView.tsx]] — import-or-re-export: `stepOfPlan`, `stepWords`; references `stepOfPlan`, `stepWords`
- [[Reference/Desktop/TypeScript/screens/lessons/LessonsPage|src/screens/lessons/LessonsPage.tsx]] — import-or-re-export: `dayWords`, `stepWords`; references `dayWords`, `stepWords`
- [[Reference/Desktop/TypeScript/screens/today/TodayPlace|src/screens/today/TodayPlace.tsx]] — import-or-re-export: `stepWords`; references `stepWords`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `LessonStepDto`

### Assets, platform, and third-party dependencies

No explicit asset, standard-library, package, or crate dependency was detected.

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/lessons/LessonsPage.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/lessons/LessonsPage.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/lessons/lessonWords.ts](../../../../../../../apps/learnloop-tauri/src/screens/lessons/lessonWords.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
