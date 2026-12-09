---
title: "Desktop module · src/screens/lessons/LessonsPage.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.lessons.LessonsPage"
language: "TypeScript"
area: "TypeScript/screens/lessons"
source_path: "apps/learnloop-tauri/src/screens/lessons/LessonsPage.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/lessons/LessonsPage.tsx"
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

# `src/screens/lessons/LessonsPage.tsx`

Area: [[Reference/Desktop/TypeScript/screens/lessons/_area|TypeScript/screens/lessons]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `LessonsPage` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/lessons/LessonsPage.tsx](../../../../../../../apps/learnloop-tauri/src/screens/lessons/LessonsPage.tsx) |
| Source lines | 180 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/lessons/_area|TypeScript/screens/lessons]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/lessons/LessonsPage|src/screens/lessons/LessonsPage.tsx]]

## Public API

- `export const LESSONS_TITLE = "Your lessons"` — const, line 19
- `export const LESSONS_EMPTY = "No lessons yet. Press “Teach me this” after a miss, or learn something new."` — const, line 20
- `export const LESSONS_OFF = "Lessons are switched off. You can still read or close a lesson."` — const, line 21
- `export const LESSONS_FAILED = "Your lessons couldn't be read just now."` — const, line 22
- `export const HELD_ROW_NAME = "A lesson on a topic a check is waiting on"` — const, line 23
- `export const HELD_ROW_LINE = "shown after the check"` — const, line 24
- `export const LEARN_SOMETHING_NEW = "Learn something new ▸"` — const, line 25
- `export function openRowWords(lesson: Pick<LessonSummaryDto, "step" | "lastActiveAt" | "openedAt">, now?: Date): string` — function, line 37
- `export function finishedRowWords(lesson: Pick<LessonSummaryDto, "closeReason" | "lastActiveAt" | "openedAt" | "laterChecks">, now?: Date): string` — function, line 48
- `export function LessonsPage(` — function, line 65

## Internal implementation anchors

- `const MADE_FROM: Record<LessonSummaryDto["madeFrom"], string> =` — const, line 28
- `const step = stepWords(lesson.step)` — const, line 38
- `const used = dayWords(lesson.lastActiveAt ?? lesson.openedAt, now)` — const, line 40
- `const started = dayWords(lesson.openedAt, now)` — const, line 43
- `const verb = lesson.closeReason === "goal_reached" ? "finished" : lesson.closeReason === "learner_stop" ? "stopped" : "ended"` — const, line 50
- `const day = dayWords(lesson.lastActiveAt ?? lesson.openedAt, now)` — const, line 51
- `const head = day ? `$` — const, line 52
- `const checks: LessonLaterCheckDto[] = lesson.laterChecks ?? []` — const, line 53
- `const later = checks.length ? delayedCheckLines(checks, now?.getTime()).join(" ") : NO_LATER_CHECK` — const, line 55
- `type Row = LessonSummaryDto &` — type, line 59
- `function fromOpenLesson(lesson: OpenLessonDto): Row` — function, line 61
- `let cancelled = false` — let, line 83
- `const read = lessonsOn ? api.lessonList(` — const, line 84
- `const open = (rows ?? []).filter((row)` — const, line 92
- `const finished = (rows ?? []).filter((row)` — const, line 93
- `const firstOpen = open.find((row)` — const, line 94
- `function LessonRow(` — function, line 148
- `const made = !row.closed && !row.readOnly ? MADE_FROM[row.madeFrom] : null` — const, line 160
- `const groupLabel: CSSProperties =` — const, line 174
- `const rowsBox: CSSProperties =` — const, line 175
- `const rowStyle: CSSProperties =` — const, line 176
- `const lineStyle: CSSProperties =` — const, line 180

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] — dynamic import: dynamic import; no named call claim

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `LessonLaterCheckDto`, `LessonSummaryDto`, `OpenLessonDto`
- [[Reference/Desktop/TypeScript/components/PlainParts|src/components/PlainParts.tsx]] — import-or-re-export; imports `quietLink`
- [[Reference/Desktop/TypeScript/components/term|src/components/term.tsx]] — import-or-re-export; imports `COLOR`, `FONT_MONO`
- [[Reference/Desktop/TypeScript/screens/LessonView|src/screens/LessonView.tsx]] — import-or-re-export; imports `LessonEntry`, `NO_LATER_CHECK`, `delayedCheckLines`
- [[Reference/Desktop/TypeScript/screens/lessons/lessonWords|src/screens/lessons/lessonWords.ts]] — import-or-re-export; imports `dayWords`, `stepWords`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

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

1. Modify [apps/learnloop-tauri/src/screens/lessons/LessonsPage.tsx](../../../../../../../apps/learnloop-tauri/src/screens/lessons/LessonsPage.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
