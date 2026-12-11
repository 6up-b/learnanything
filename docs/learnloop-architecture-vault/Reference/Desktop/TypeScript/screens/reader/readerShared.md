---
title: "Desktop module · src/screens/reader/readerShared.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.reader.readerShared"
language: "TypeScript"
area: "TypeScript/screens/reader"
source_path: "apps/learnloop-tauri/src/screens/reader/readerShared.ts"
source_paths:
  - "apps/learnloop-tauri/src/screens/reader/readerShared.ts"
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

# `src/screens/reader/readerShared.ts`

Area: [[Reference/Desktop/TypeScript/screens/reader/_area|TypeScript/screens/reader]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `SECTION_DONE`, `SECTION_DONE_LINE`, `READ_NEXT_SECTION`, `BACK_TO_TODAY` and related exports within the desktop's TypeScript/screens/reader ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/reader/readerShared.ts](../../../../../../../apps/learnloop-tauri/src/screens/reader/readerShared.ts) |
| Source lines | 190 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/reader/_area|TypeScript/screens/reader]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/components/AskOverlay|src/components/AskOverlay.tsx]] → [[Reference/Desktop/TypeScript/screens/reader/readerShared|src/screens/reader/readerShared.ts]]

## Public API

- `export const SECTION_DONE = "I’ve read this section"` — const, line 7
- `export const SECTION_DONE_LINE = "Section finished"` — const, line 9
- `export const READ_NEXT_SECTION = "Read the next section"` — const, line 11
- `export const BACK_TO_TODAY = "Back to Today"` — const, line 13
- `export const CHECK_DONE = "Done with this check"` — const, line 15
- `export const SECTION_ENDED_LINE = "Section finished: you read to the end."` — const, line 18
- `export const END_PRESS_GUARD_MS = 1000` — const, line 22
- `export function closedCheckSummary(sectionLabel: string): string` — function, line 24
- `export const ANSWER_MODE_OPTIONS = [` — const, line 28
- `export function answerModeLabel(mode: string): string` — function, line 35
- `export function clip(text: string, max: number): string` — function, line 39
- `export function sectionWords(label: string): string` — function, line 51
- `export function citationWords(label: string): string` — function, line 65
- `export interface SelectionNode` — interface, line 77
- `export interface ReaderSelection` — interface, line 94
- `export function passageKeys(reading: string, spanIds: ReadonlyArray<string | null | undefined>): string[]` — function, line 111
- `export function selectionNodes(sel:` — function, line 115
- `export interface AnnotationSegment` — interface, line 123
- `export interface MarginAnnotation` — interface, line 133
- `export function placedSpanIds(annotation: MarginAnnotation): string[]` — function, line 148
- `export function groundingProtected(protection: ReaderProtectionDto | null | undefined, spanIds: readonly string[]): boolean` — function, line 161
- `export function selectionProtected( protection: ReaderProtectionDto | null | undefined, selection:` — function, line 171
- `export function askGroundingSpans( parent:` — function, line 182

## Internal implementation anchors

- `const SLUG = /^[a-z0-9]+(?:-[a-z0-9]+)*$/` — const, line 43
- `const trimmed = label.trim()` — const, line 52
- `const words = trimmed.split("-").map((word)` — const, line 56
- `const at = label.lastIndexOf(" · ")` — const, line 66
- `const title = label.slice(0, at)` — const, line 68
- `const section = label.slice(at + 3).trim()` — const, line 69
- `const held = new Set(protection.heldOutSpanIds)` — const, line 165

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/components/AskOverlay|src/components/AskOverlay.tsx]] — import-or-re-export: `citationWords`, `passageKeys`; references `citationWords`, `passageKeys`
- [[Reference/Desktop/TypeScript/screens/desks/source/ScopedSource|src/screens/desks/source/ScopedSource.tsx]] — import-or-re-export: `AnnotationSegment`, `MarginAnnotation`, `ReaderSelection`, `askGroundingSpans`, `clip`, `groundingProtected`, `passageKeys`, `placedSpanIds`, `sectionWords`, `selectionNodes`, `selectionProtected`; references `AnnotationSegment`, `MarginAnnotation`, `ReaderSelection`, `askGroundingSpans`, `clip`, `groundingProtected`, `passageKeys`, `placedSpanIds`, `sectionWords`, `selectionNodes`, `selectionProtected`
- [[Reference/Desktop/TypeScript/screens/reader/AlsoInBooks|src/screens/reader/AlsoInBooks.tsx]] — import-or-re-export: `clip`, `sectionWords`; references `clip`, `sectionWords`
- [[Reference/Desktop/TypeScript/screens/reader/AskRail|src/screens/reader/AskRail.tsx]] — import-or-re-export: `ANSWER_MODE_OPTIONS`, `ReaderSelection`, `answerModeLabel`, `clip`; references `ANSWER_MODE_OPTIONS`, `ReaderSelection`, `answerModeLabel`, `clip`
- [[Reference/Desktop/TypeScript/screens/reader/FindSection|src/screens/reader/FindSection.tsx]] — import-or-re-export: `clip`, `sectionWords`; references `clip`, `sectionWords`
- [[Reference/Desktop/TypeScript/screens/reader/GuideRail|src/screens/reader/GuideRail.tsx]] — import-or-re-export: `BACK_TO_TODAY`, `CHECK_DONE`, `END_PRESS_GUARD_MS`, `READ_NEXT_SECTION`, `SECTION_DONE`, `SECTION_DONE_LINE`, `SECTION_ENDED_LINE`, `clip`, `closedCheckSummary`, `sectionWords`; references `BACK_TO_TODAY`, `CHECK_DONE`, `END_PRESS_GUARD_MS`, `READ_NEXT_SECTION`, `SECTION_DONE`, `SECTION_DONE_LINE`, `SECTION_ENDED_LINE`, `clip`, `closedCheckSummary`, `sectionWords`
- [[Reference/Desktop/TypeScript/screens/reader/LibraryAnswer|src/screens/reader/LibraryAnswer.tsx]] — import-or-re-export: `citationWords`; references `citationWords`
- [[Reference/Desktop/TypeScript/screens/reader/NotesRail|src/screens/reader/NotesRail.tsx]] — import-or-re-export: `MarginAnnotation`, `ReaderSelection`, `clip`, `placedSpanIds`, `selectionNodes`; references `MarginAnnotation`, `ReaderSelection`, `clip`, `placedSpanIds`, `selectionNodes`
- [[Reference/Desktop/TypeScript/screens/reader/ReaderAskBranches|src/screens/reader/ReaderAskBranches.tsx]] — import-or-re-export: `answerModeLabel`, `citationWords`; references `answerModeLabel`, `citationWords`
- [[Reference/Desktop/TypeScript/screens/reader/ReadingPathCard|src/screens/reader/ReadingPathCard.tsx]] — import-or-re-export: `sectionWords`; references `sectionWords`
- [[Reference/Desktop/TypeScript/screens/reader/ReadingPathMap|src/screens/reader/ReadingPathMap.tsx]] — import-or-re-export: `sectionWords`; references `sectionWords`
- [[Reference/Desktop/TypeScript/screens/reader/ReconnectLine|src/screens/reader/ReconnectLine.tsx]] — import-or-re-export: `clip`; references `clip`
- [[Reference/Desktop/TypeScript/screens/reader/SideBySidePane|src/screens/reader/SideBySidePane.tsx]] — import-or-re-export: `clip`, `sectionWords`; references `clip`, `sectionWords`
- [[Reference/Desktop/TypeScript/screens/reader/TutorOffers|src/screens/reader/TutorOffers.tsx]] — import-or-re-export: `clip`; references `clip`
- [[Reference/Desktop/TypeScript/screens/reader/deliverableSlice|src/screens/reader/deliverableSlice.ts]] — import-or-re-export: `sectionWords`; references `sectionWords`
- [[Reference/Desktop/TypeScript/screens/reader/figures/useFigures|src/screens/reader/figures/useFigures.ts]] — import-or-re-export: `passageKeys`; references `passageKeys`
- [[Reference/Desktop/TypeScript/screens/reader/returnStack|src/screens/reader/returnStack.ts]] — import-or-re-export: `ReaderSelection`; references `ReaderSelection`
- [[Reference/Desktop/TypeScript/screens/reader/sideBySide|src/screens/reader/sideBySide.ts]] — import-or-re-export: `sectionWords`; references `sectionWords`
- [[Reference/Desktop/TypeScript/screens/reader/useActiveReading|src/screens/reader/useActiveReading.ts]] — import-or-re-export: `passageKeys`; references `passageKeys`
- [[Reference/Desktop/TypeScript/screens/reader/useIntentBox|src/screens/reader/useIntentBox.ts]] — import-or-re-export: `passageKeys`; references `passageKeys`
- [[Reference/Desktop/TypeScript/screens/reader/useLibraryAsk|src/screens/reader/useLibraryAsk.ts]] — import-or-re-export: `passageKeys`; references `passageKeys`
- [[Reference/Desktop/TypeScript/screens/reader/useReaderInquiry|src/screens/reader/useReaderInquiry.ts]] — import-or-re-export: `MarginAnnotation`, `ReaderSelection`, `clip`, `passageKeys`, `sectionWords`, `selectionNodes`; references `MarginAnnotation`, `ReaderSelection`, `clip`, `passageKeys`, `sectionWords`, `selectionNodes`
- [[Reference/Desktop/TypeScript/screens/reader/useReaderWorkbench|src/screens/reader/useReaderWorkbench.ts]] — import-or-re-export: `passageKeys`; references `passageKeys`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `ReaderAnnotationPlacementDto`, `ReaderProtectionDto`

### Assets, platform, and third-party dependencies

No explicit asset, standard-library, package, or crate dependency was detected.

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Reader to Practice Workflow|Reader to Practice Workflow]] — owns the end-to-end reader sequence.
- [[Concepts/Reader Tutor and Teach-Back#Reader|Reader model]] — owns reader semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/reader/sectionWords.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/sectionWords.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/citationWords.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/citationWords.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/copy/denyList.test.tsx](../../../../../../../apps/learnloop-tauri/src/copy/denyList.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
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

1. Modify [apps/learnloop-tauri/src/screens/reader/readerShared.ts](../../../../../../../apps/learnloop-tauri/src/screens/reader/readerShared.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
