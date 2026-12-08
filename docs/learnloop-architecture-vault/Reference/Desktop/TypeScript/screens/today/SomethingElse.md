---
title: "Desktop module · src/screens/today/SomethingElse.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.today.SomethingElse"
language: "TypeScript"
area: "TypeScript/screens/today"
source_path: "apps/learnloop-tauri/src/screens/today/SomethingElse.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/today/SomethingElse.tsx"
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

# `src/screens/today/SomethingElse.tsx`

Area: [[Reference/Desktop/TypeScript/screens/today/_area|TypeScript/screens/today]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `SomethingElse` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/today/SomethingElse.tsx](../../../../../../../apps/learnloop-tauri/src/screens/today/SomethingElse.tsx) |
| Source lines | 203 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/today/_area|TypeScript/screens/today]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/today/SomethingElse|src/screens/today/SomethingElse.tsx]]

## Public API

- `export type SomethingElseSurface = "feedback" | "offer_page" | "today"` — type, line 19
- `export const SOMETHING_ELSE_LINK = "Something else would help"` — const, line 22
- `export const STALE_LESSON_LINE = "That lesson is no longer offered. Here is what the plan can do now."` — const, line 26
- `export function staleLesson(error: unknown): boolean` — function, line 29
- `export function useSomethingElseOn(sessionId: string | null, enabled?: boolean): boolean` — function, line 35
- `export function lessonEntryFor(result: SomethingElseChosenDto): LessonEntry | null` — function, line 41
- `export function SomethingElse(` — function, line 61

## Internal implementation anchors

- `const details = getCommandError(error)?.details as` — const, line 30
- `const plan = useDailyPlan(sessionId, enabled === undefined && Boolean(sessionId))` — const, line 36
- `const lesson = result.preference?.outcome === "lesson" ? result.preference.lesson : null` — const, line 42
- `function newKey(): string` — function, line 51
- `const c = (globalThis as` — const, line 52
- `const linkStyle =` — const, line 56
- `const on = useSomethingElseOn(sessionId, enabled)` — const, line 85
- `const key = useRef<` — const, line 94
- `async function show()` — function, line 97
- `async function choose(option: SomethingElseOptionDto)` — function, line 112
- `const result = await api.planSomethingElse(` — const, line 117
- `const shown = (options?.options ?? []).filter( (option)` — const, line 148
- `const lesson = shown.find((option)` — const, line 151
- `const lessonWhy = lesson && lesson.why ? offerReasonLine(lesson) : ""` — const, line 153

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] — import-or-re-export: `lessonEntryFor`; references `lessonEntryFor`
- [[Reference/Desktop/TypeScript/screens/FeedbackScreen|src/screens/FeedbackScreen.tsx]] — import-or-re-export: `SomethingElse`, `lessonEntryFor`; references `SomethingElse`, `lessonEntryFor`
- [[Reference/Desktop/TypeScript/screens/TodayScreen|src/screens/TodayScreen.tsx]] — import-or-re-export: `lessonEntryFor`; references `lessonEntryFor`
- [[Reference/Desktop/TypeScript/screens/today/DailyPlanView|src/screens/today/DailyPlanView.tsx]] — import-or-re-export: `SomethingElse`; references `SomethingElse`
- [[Reference/Desktop/TypeScript/screens/today/LessonOfferPage|src/screens/today/LessonOfferPage.tsx]] — import-or-re-export: `SomethingElse`; references `SomethingElse`
- [[Reference/Desktop/TypeScript/screens/today/TodayPlace|src/screens/today/TodayPlace.tsx]] — import-or-re-export: `SomethingElse`, `lessonEntryFor`; references `SomethingElse`, `lessonEntryFor`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `SomethingElseChosenDto`, `SomethingElseOptionDto`, `SomethingElseOptionsDto`
- [[Reference/Desktop/TypeScript/app/dailyPlan|src/app/dailyPlan.ts]] — import-or-re-export; imports `useDailyPlan`
- [[Reference/Desktop/TypeScript/components/Waiting|src/components/Waiting.tsx]] — import-or-re-export; imports `Waiting`
- [[Reference/Desktop/TypeScript/components/term|src/components/term.tsx]] — import-or-re-export; imports `COLOR`, `FONT_MONO`
- [[Reference/Desktop/TypeScript/copy/waiting|src/copy/waiting.ts]] — import-or-re-export; imports `WAITING_COPY`
- [[Reference/Desktop/TypeScript/errors|src/errors.ts]] — import-or-re-export; imports `getCommandError`
- [[Reference/Desktop/TypeScript/screens/LessonScreen|src/screens/LessonScreen.tsx]] — import-or-re-export; imports `LessonEntry`
- [[Reference/Desktop/TypeScript/screens/today/offerWords|src/screens/today/offerWords.tsx]] — import-or-re-export; imports `offerReasonLine`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Start a Learning Cycle#Desktop|desktop learning cycle]] — shows the user-facing session path.
- [[Concepts/Learning System#One attempt|one-attempt model]] — owns learning semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/today/SomethingElse.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/today/SomethingElse.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [tests/test_ih3_phone_host.py](../../../../../../../tests/test_ih3_phone_host.py) — cross-boundary name contract: references uniquely owned exported name `SomethingElse`; it does **not** directly execute this source module.

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/today/SomethingElse.tsx](../../../../../../../apps/learnloop-tauri/src/screens/today/SomethingElse.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
