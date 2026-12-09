---
title: "Desktop module · src/screens/reader/intentPalette.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.reader.intentPalette"
language: "TypeScript"
area: "TypeScript/screens/reader"
source_path: "apps/learnloop-tauri/src/screens/reader/intentPalette.ts"
source_paths:
  - "apps/learnloop-tauri/src/screens/reader/intentPalette.ts"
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

# `src/screens/reader/intentPalette.ts`

Area: [[Reference/Desktop/TypeScript/screens/reader/_area|TypeScript/screens/reader]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `INTENT_COPY`, `visiblePalette`, `onlyNamesAnAction`, `filterPalette` and related exports within the desktop's TypeScript/screens/reader ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/reader/intentPalette.ts](../../../../../../../apps/learnloop-tauri/src/screens/reader/intentPalette.ts) |
| Source lines | 108 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/reader/_area|TypeScript/screens/reader]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]] → [[Reference/Desktop/TypeScript/screens/desks/source/ScopedSource|src/screens/desks/source/ScopedSource.tsx]] → [[Reference/Desktop/TypeScript/screens/reader/intentPalette|src/screens/reader/intentPalette.ts]]

## Public API

- `export const INTENT_COPY =` — const, line 10
- `export function visiblePalette( contract: ReaderIntentContractDto, options:` — function, line 27
- `export function onlyNamesAnAction(words: string, groups: ReaderIntentGroupDto[]): boolean` — function, line 49
- `export function filterPalette(groups: ReaderIntentGroupDto[], words: string): ReaderIntentGroupDto[]` — function, line 66
- `export function firstChoices(groups: ReaderIntentGroupDto[]): ReaderIntentActionDto[]` — function, line 81
- `export function paletteActions(groups: ReaderIntentGroupDto[]): ReaderIntentActionDto[]` — function, line 88
- `export const SHOW_ME_LABEL = "show me…"` — const, line 97
- `export function routedLine(action: Pick<ReaderIntentActionDto, "label" | "intention"> &` — function, line 101

## Internal implementation anchors

- `const groups = options.notes ? contract.notesPalette : contract.palette` — const, line 31
- `const said = words.toLowerCase().replace(/\s+/g, " ").trim().replace(/[.!?…:` — const, line 50
- `const names = groups.flatMap((group)` — const, line 52
- `const bare = said.replace(/ (this|it|that)$/, "")` — const, line 54
- `function nameWords(text: string): string[]` — function, line 59
- `const typed = nameWords(words)` — const, line 67
- `const names = (label: string)` — const, line 69
- `const own = nameWords(label)` — const, line 70
- `const narrowed = groups .map((group)` — const, line 73
- `const actions = paletteActions(groups).filter((action)` — const, line 82
- `const highlight = actions.find((action)` — const, line 83
- `const note = actions.find((action)` — const, line 84
- `const GROUP_WORDS: Record<string, string> =` — const, line 92
- `const intention = action.intention ? GROUP_WORDS[action.intention] : null` — const, line 103
- `const showMe = action.label === SHOW_ME_LABEL && action.effect?.kind === "figure"` — const, line 104
- `const label = showMe ? "show me" : action.label` — const, line 105
- `const uses = showMe ? (words?.trim() ? "from your selection and your words" : "from your selection") : null` — const, line 106

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/source/ScopedSource|src/screens/desks/source/ScopedSource.tsx]] — import-or-re-export: `onlyNamesAnAction`; references `onlyNamesAnAction`
- [[Reference/Desktop/TypeScript/screens/reader/IntentBox|src/screens/reader/IntentBox.tsx]] — import-or-re-export: `INTENT_COPY`, `filterPalette`, `firstChoices`, `onlyNamesAnAction`, `routedLine`; references `INTENT_COPY`, `filterPalette`, `firstChoices`, `onlyNamesAnAction`, `routedLine`
- [[Reference/Desktop/TypeScript/screens/reader/useIntentBox|src/screens/reader/useIntentBox.ts]] — import-or-re-export: `paletteActions`, `visiblePalette`; references `paletteActions`, `visiblePalette`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `ReaderIntentActionDto`, `ReaderIntentContractDto`, `ReaderIntentGroupDto`

### Assets, platform, and third-party dependencies

No explicit asset, standard-library, package, or crate dependency was detected.

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Reader to Practice Workflow|Reader to Practice Workflow]] — owns the end-to-end reader sequence.
- [[Concepts/Reader Tutor and Teach-Back#Reader|Reader model]] — owns reader semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/reader/intentNoteWords.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/intentNoteWords.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/highlightNote.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/highlightNote.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/figures/showMe.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/figures/showMe.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/desks/windows/SourceWindow.selectionBox.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/desks/windows/SourceWindow.selectionBox.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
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

1. Modify [apps/learnloop-tauri/src/screens/reader/intentPalette.ts](../../../../../../../apps/learnloop-tauri/src/screens/reader/intentPalette.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
