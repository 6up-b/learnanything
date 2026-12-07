---
title: "Desktop module · src/screens/lessonStep.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.lessonStep"
language: "TypeScript"
area: "TypeScript/screens"
source_path: "apps/learnloop-tauri/src/screens/lessonStep.ts"
source_paths:
  - "apps/learnloop-tauri/src/screens/lessonStep.ts"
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

# `src/screens/lessonStep.ts`

Area: [[Reference/Desktop/TypeScript/screens/_area|TypeScript/screens]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `STEP_POLL_MS`, `StepOutcome`, `StepControl`, `newControl` and related exports within the desktop's TypeScript/screens ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/lessonStep.ts](../../../../../../apps/learnloop-tauri/src/screens/lessonStep.ts) |
| Source lines | 165 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/_area|TypeScript/screens]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/LessonScreen|src/screens/LessonScreen.tsx]] → [[Reference/Desktop/TypeScript/screens/LessonView|src/screens/LessonView.tsx]] → [[Reference/Desktop/TypeScript/screens/lessonStep|src/screens/lessonStep.ts]]

## Public API

- `export const STEP_POLL_MS = 1000` — const, line 13
- `export type StepOutcome = |` — type, line 15
- `export interface StepControl` — interface, line 22
- `export function newControl(): StepControl` — function, line 32
- `export async function runStep(input: LessonTurnInput, control: StepControl, pollMs: number = STEP_POLL_MS, onStarted?: (control: StepControl)` — function, line 52
- `export const STEP_CANCELLED = "step_cancelled"` — const, line 90
- `export interface Settled` — interface, line 94
- `export async function settleStep(control: StepControl, pollMs: number = STEP_POLL_MS, tries = 600): Promise<Settled>` — function, line 101
- `export function stoppedWords(action: LessonTurnInput["action"], lessonId: string | null, known: boolean, kept = true, settled = true, owed = true): string` — function, line 120
- `export function cancelStep(control: StepControl | null): void` — function, line 149
- `export const GRADE_SAVED = "Grade my saved answer"` — const, line 158
- `export function submitWords(current: string, saved: LessonSubmittedDto | null | undefined): string` — function, line 162

## Internal implementation anchors

- `function newRequestId(): string` — function, line 36
- `const c = (globalThis as` — const, line 37
- `const sleep = (ms: number)` — const, line 41
- `function failure(job: LessonStepJobDto): Record<string, unknown>` — function, line 44
- `const error = job.error ??` — const, line 45
- `const details =` — const, line 46
- `const requestId = newRequestId()` — const, line 56
- `let job: LessonStepJobDto` — let, line 57
- `const known = control.lessonId ?? null` — const, line 103
- `let job: LessonStepJobDto | undefined` — let, line 106
- `const finishing = settled ? "" : " What was already sent is still finishing."` — const, line 122
- `const answer = (saved?.answer ?? "").trim()` — const, line 163

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/LessonView|src/screens/LessonView.tsx]] — import-or-re-export: `STEP_CANCELLED`, `STEP_POLL_MS`, `StepControl`, `cancelStep`, `newControl`, `runStep`, `settleStep`, `stoppedWords`, `submitWords`; references `STEP_CANCELLED`, `STEP_POLL_MS`, `StepControl`, `cancelStep`, `newControl`, `runStep`, `settleStep`, `stoppedWords`, `submitWords`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `LessonStepJobDto`, `LessonSubmittedDto`, `LessonTurnInput`, `LessonViewDto`
- [[Reference/Desktop/TypeScript/errors|src/errors.ts]] — import-or-re-export; imports `getCommandError`

### Assets, platform, and third-party dependencies

No explicit asset, standard-library, package, or crate dependency was detected.

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/LessonScreen.cancel.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LessonScreen.cancel.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/lessonStep.ts](../../../../../../apps/learnloop-tauri/src/screens/lessonStep.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
