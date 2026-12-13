---
title: "Desktop module · src/screens/today/ContinueLessonCard.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.today.ContinueLessonCard"
language: "TypeScript"
area: "TypeScript/screens/today"
source_path: "apps/learnloop-tauri/src/screens/today/ContinueLessonCard.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/today/ContinueLessonCard.tsx"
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

# `src/screens/today/ContinueLessonCard.tsx`

Area: [[Reference/Desktop/TypeScript/screens/today/_area|TypeScript/screens/today]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `ContinueLessonCard` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/today/ContinueLessonCard.tsx](../../../../../../../apps/learnloop-tauri/src/screens/today/ContinueLessonCard.tsx) |
| Source lines | 183 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/today/_area|TypeScript/screens/today]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/TodayScreen|src/screens/TodayScreen.tsx]] → [[Reference/Desktop/TypeScript/screens/today/ContinueLessonCard|src/screens/today/ContinueLessonCard.tsx]]

## Public API

- `export function saysNewReply(lesson: Pick<OpenLessonDto, "newReply" | "held">): boolean` — function, line 34
- `export function ContinueLessonCard(` — function, line 38
- `export function openingState(opening: LessonPendingInputDto): "running" | "stopped" | "refused"` — function, line 149
- `export function openingLine(opening: LessonPendingInputDto): string` — function, line 155
- `export function reopening(opening: LessonPendingInputDto): LessonTurnInput` — function, line 165

## Internal implementation anchors

- `const readLessons = useCallback(()` — const, line 55
- `const showLessons = useCallback((result:` — const, line 56
- `const newReply = (lesson: OpenLessonDto)` — const, line 58
- `let cancelled = false` — let, line 61
- `let timer: number | undefined` — let, line 62
- `const listed = (found.inputs ?? []).filter((input)` — const, line 67
- `async function discardOpening(opening: LessonPendingInputDto)` — function, line 78
- `async function closeLesson(lesson: OpenLessonDto)` — function, line 90
- `const words = String(opening.payload?.goalText ?? "").trim()` — const, line 156
- `const quoted = words ? `: “$` — const, line 157
- `const state = openingState(opening)` — const, line 158
- `const ref = opening.ref as Record<string, unknown>` — const, line 166
- `const list = (value: unknown): string[]` — const, line 167
- `const selection = ref.selection as` — const, line 168
- `const suggested = ref.origin === "router"` — const, line 169

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/TodayScreen|src/screens/TodayScreen.tsx]] — import-or-re-export: `ContinueLessonCard`; references `ContinueLessonCard`
- [[Reference/Desktop/TypeScript/screens/today/TodayPlace|src/screens/today/TodayPlace.tsx]] — import-or-re-export: `saysNewReply`; references `saysNewReply`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `LessonPendingInputDto`, `LessonTurnInput`, `OpenLessonDto`
- [[Reference/Desktop/TypeScript/app/useReadAgainOnReturn|src/app/useReadAgainOnReturn.ts]] — import-or-re-export; imports `useReadAgainOnReturn`
- [[Reference/Desktop/TypeScript/components/DiagnosisCard|src/components/DiagnosisCard.tsx]] — import-or-re-export; imports `DIAGNOSIS_POLL_MS`
- [[Reference/Desktop/TypeScript/components/term|src/components/term.tsx]] — import-or-re-export; imports `COLOR`, `FONT_MONO`
- [[Reference/Desktop/TypeScript/copy/lessonReplies|src/copy/lessonReplies.ts]] — import-or-re-export; imports `NEW_REPLY_LEAD`, `NEW_REPLY_TAIL`, `READ_IT`
- [[Reference/Desktop/TypeScript/errors|src/errors.ts]] — import-or-re-export; imports `getCommandError`
- [[Reference/Desktop/TypeScript/screens/LessonScreen|src/screens/LessonScreen.tsx]] — import-or-re-export; imports `LessonEntry`
- [[Reference/Desktop/TypeScript/screens/lessonRecovery|src/screens/lessonRecovery.ts]] — import-or-re-export; imports `newRequestId`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Start a Learning Cycle#Desktop|desktop learning cycle]] — shows the user-facing session path.
- [[Concepts/Learning System#One attempt|one-attempt model]] — owns learning semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/today/ContinueLessonCard.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/today/ContinueLessonCard.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/today/ContinueLessonCard.newReply.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/today/ContinueLessonCard.newReply.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/LessonScreen.outbox.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/LessonScreen.outbox.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/today/ContinueLessonCard.tsx](../../../../../../../apps/learnloop-tauri/src/screens/today/ContinueLessonCard.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
