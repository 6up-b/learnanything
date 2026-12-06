---
title: "Desktop module · src/screens/reader/NotesRail.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.reader.NotesRail"
language: "TypeScript"
area: "TypeScript/screens/reader"
source_path: "apps/learnloop-tauri/src/screens/reader/NotesRail.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/reader/NotesRail.tsx"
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

# `src/screens/reader/NotesRail.tsx`

Area: [[Reference/Desktop/TypeScript/screens/reader/_area|TypeScript/screens/reader]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `NotesRail` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/reader/NotesRail.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/NotesRail.tsx) |
| Source lines | 765 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/reader/_area|TypeScript/screens/reader]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]] → [[Reference/Desktop/TypeScript/screens/desks/source/ScopedSource|src/screens/desks/source/ScopedSource.tsx]] → [[Reference/Desktop/TypeScript/screens/reader/NotesRail|src/screens/reader/NotesRail.tsx]]

## Public API

- `export const PALETTE: Array<` — const, line 19
- `export interface ExerciseImportState` — interface, line 46
- `export interface NotesRailProps` — interface, line 60
- `export const HELD_WORDS = "closed while you answer · back when you answer"` — const, line 158
- `export function NotesRail(props: NotesRailProps)` — function, line 162
- `export type AnnotationCardProps = Pick<NotesRailProps, "offline" | "busy" | "selection" | "jumpToAnnotation" | "reanchorAnnotation" | "manualAnchorToSelection" | "reanchorNotes" | "editingAnnotationId" | "setEditingAnnotationId" | "editingAnnotationText" | "s…` — type, line 572
- `export function AnnotationCard(` — function, line 577
- `export type AuthoringCardProps = Pick<NotesRailProps, "offline" | "authoringQuote" | "authoredQuestion" | "setAuthoredQuestion" | "authoredAnswer" | "setAuthoredAnswer" | "authoredCardId" | "setAuthoredCardId" | "authoredStatus" | "authoringBusy" | "saveOwnQu…` — type, line 681
- `export function AuthoringCard(` — function, line 687

## Internal implementation anchors

- `const MODEL_GROUPS: ReadonlySet<string> = new Set(["Request · answered in background", "Remember later"])` — const, line 160
- `const highlighted = highlightNote !== null` — const, line 179
- `const unsaved = note.trim() !== ""` — const, line 181
- `const spanId = selection?.spanId ?? activeSpan` — const, line 404
- `const requestError = parseRequestError(request.errorJson)` — const, line 441
- `const result = sourceObjectId ? synthesizedObjects.get(sourceObjectId) : undefined` — const, line 442
- `const expanded = expandedRequests.has(request.id)` — const, line 443
- `const proposalOpen = proposalId !== null && openProposalIds.has(proposalId)` — const, line 444
- `const next = new Set(ids)` — const, line 463

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/source/ScopedSource|src/screens/desks/source/ScopedSource.tsx]] — import-or-re-export: `AnnotationCard`, `AuthoringCard`, `ExerciseImportState`, `NotesRail`; references `AnnotationCard`, `AuthoringCard`, `ExerciseImportState`, `NotesRail`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `ReaderArcDto`, `ReaderCoachLintDto`, `ReaderExerciseImportResult`, `ReaderRenderBlockDto`, `SourceIdentity`
- [[Reference/Desktop/TypeScript/components/goldenpath/shared|src/components/goldenpath/shared.tsx]] — import-or-re-export; imports `PrimaryButton`, `SecondaryButton`
- [[Reference/Desktop/TypeScript/components/term|src/components/term.tsx]] — import-or-re-export; imports `COLOR`, `Card`, `FONT_MONO`, `Faint`, `Pill`, `SectionHeader`
- [[Reference/Desktop/TypeScript/render/MarkdownMath|src/render/MarkdownMath.tsx]] — import-or-re-export; imports `MarkdownMath`
- [[Reference/Desktop/TypeScript/screens/reader/authoredQuestion|src/screens/reader/authoredQuestion.ts]] — import-or-re-export; imports `AuthoredQuestionStatus`, `authoredQuestionMessage`
- [[Reference/Desktop/TypeScript/screens/reader/readerShared|src/screens/reader/readerShared.ts]] — import-or-re-export; imports `MarginAnnotation`, `ReaderSelection`, `clip`, `placedSpanIds`, `selectionNodes`
- [[Reference/Desktop/TypeScript/screens/reader/useReaderRequests|src/screens/reader/useReaderRequests.ts]] — import-or-re-export; imports `BackgroundRequest`, `SynthesizedObject`, `parseRequestError`, `parseRequestResult`
- [[Reference/Desktop/TypeScript/screens/reader/voices|src/screens/reader/voices.tsx]] — import-or-re-export; imports `MeaningLabel`, `ModelVoice`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Reader to Practice Workflow|Reader to Practice Workflow]] — owns the end-to-end reader sequence.
- [[Concepts/Reader Tutor and Teach-Back#Reader|Reader model]] — owns reader semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/reader/splitRails.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/splitRails.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/scopeFromPassage.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/scopeFromPassage.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/NotesRail.checks.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/NotesRail.checks.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [tests/test_menu_protected_material.py](../../../../../../../tests/test_menu_protected_material.py) — cross-boundary name contract: references uniquely owned exported name `HELD_WORDS`; it does **not** directly execute this source module.
- [tests/test_reader_intentions.py](../../../../../../../tests/test_reader_intentions.py) — cross-boundary name contract: references uniquely owned exported name `NotesRail`; it does **not** directly execute this source module.
- [tests/test_sidecar_reader.py](../../../../../../../tests/test_sidecar_reader.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_sidecar_reader_pdf_view.py](../../../../../../../tests/test_sidecar_reader_pdf_view.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_reader_render_views.py](../../../../../../../tests/test_reader_render_views.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_reader_requests.py](../../../../../../../tests/test_reader_requests.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/reader/NotesRail.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/NotesRail.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
