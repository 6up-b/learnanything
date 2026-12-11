---
title: "Desktop module · src/screens/reader/FindSection.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.reader.FindSection"
language: "TypeScript"
area: "TypeScript/screens/reader"
source_path: "apps/learnloop-tauri/src/screens/reader/FindSection.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/reader/FindSection.tsx"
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

# `src/screens/reader/FindSection.tsx`

Area: [[Reference/Desktop/TypeScript/screens/reader/_area|TypeScript/screens/reader]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `FindSection` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/reader/FindSection.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/FindSection.tsx) |
| Source lines | 477 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/reader/_area|TypeScript/screens/reader]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]] → [[Reference/Desktop/TypeScript/screens/desks/source/ScopedSource|src/screens/desks/source/ScopedSource.tsx]] → [[Reference/Desktop/TypeScript/screens/reader/FindSection|src/screens/reader/FindSection.tsx]]

## Public API

- `export const FIND_COPY =` — const, line 44
- `export interface FindSectionOrigin` — interface, line 70
- `export interface FindSectionProps` — interface, line 77
- `export function sectionShort(title: string): string` — function, line 107
- `export function bookShort(title: string): string` — function, line 114
- `export interface PeekCrumb` — interface, line 120
- `export function peekCrumb(hit: Pick<CorrespondentSectionDto, "sourceTitle" | "title">): PeekCrumb` — function, line 124
- `export function hitKey(hit: Pick<CorrespondentSectionDto, "extractionId" | "sectionId">): string` — function, line 128
- `export function newOperationId(): string` — function, line 133
- `export function FindSection(` — function, line 144

## Internal implementation anchors

- `type Pressed = |` — type, line 95
- `interface Peek` — interface, line 100
- `const trimmed = sectionWords(title).trim().replace(/^(section|chapter|§)\s*/i, "")` — const, line 108
- `const match = /^([0-9]+(?:[.\-–][0-9A-Za-z]+)*|[A-Z](?:\.[0-9]+)+)(?=[\s.:)]|$)/.exec(trimmed)` — const, line 109
- `const head = title.split(/\s[:—–-]\s|:\s/)[0]?.trim() || title.trim()` — const, line 115
- `const id = globalThis.crypto?.randomUUID?.() ?? `$` — const, line 134
- `const LINK: CSSProperties =` — const, line 138
- `const HEAD: CSSProperties =` — const, line 142
- `const sectionId = section?.id ?? null` — const, line 147
- `const lineRefs = useRef<Map<string, HTMLButtonElement>>(new Map())` — const, line 156
- `const token = useRef(0)` — const, line 159
- `const search = useRef(0)` — const, line 160
- `const pendingOps = useRef<Map<string, string>>(new Map())` — const, line 163
- `const mine = ++token.current` — const, line 166
- `const press = useCallback(()` — const, line 189
- `const mine = token.current` — const, line 191
- `const searching = ++search.current` — const, line 192
- `const live = ()` — const, line 193
- `const fold = useCallback(()` — const, line 210
- `const view = pressed?.phase === "landed" ? pressed.view : null` — const, line 217
- `const sources = (view?.search?.sources ?? []).map((source)` — const, line 218
- `const lines = sources.flatMap((source)` — const, line 221
- `const liveLines = lines.filter((hit)` — const, line 222
- `const focusLine = (key: string)` — const, line 224
- `const openPeek = useCallback(async (hit: CorrespondentSectionDto)` — const, line 226
- `const key = hitKey(hit)` — const, line 227
- `const mine = token.current` — const, line 229
- `const closePeek = useCallback(()` — const, line 244
- `const key = peek?.key` — const, line 245
- `const peekChange = useRef(onPeekChange)` — const, line 252
- `const seenClose = useRef(closePeekToken)` — const, line 258
- `const goThere = useCallback((hit: CorrespondentSectionDto)` — const, line 265
- `const sideBySide = useCallback((hit: CorrespondentSectionDto)` — const, line 271
- `const runOperation = useCallback(async (key: string, act: string, request: (operationId: string)` — const, line 279
- `const mine = token.current` — const, line 281
- `const opKey = `$` — const, line 282
- `const operationId = pendingOps.current.get(opKey) ?? newOperationId()` — const, line 283
- `const notAbout = useCallback(async (hit: CorrespondentSectionDto)` — const, line 299
- `const key = hitKey(hit)` — const, line 301
- `let recorded: string | null = null` — let, line 302
- `const operationId = recorded` — const, line 309
- `const undo = useCallback(async (key: string)` — const, line 316
- `const entry = dismissed.get(key)` — const, line 317
- `const next = new Map(current)` — const, line 324
- `const onListKey = (event: KeyboardEvent<HTMLDivElement>)` — const, line 331
- `const target = event.target as HTMLElement` — const, line 334
- `const keyOf = target.closest<HTMLElement>("[data-find-line]")?.dataset.findLine ?? null` — const, line 335
- `const index = keyOf ? liveLines.findIndex((hit)` — const, line 336
- `const hit = index >= 0 && target.dataset.findTitle !== undefined ? liveLines[index] : null` — const, line 339
- `const consume = ()` — const, line 340
- `const next = index < 0 ? 0 : (index + (event.key === "ArrowDown" ? 1 : -1) + liveLines.length) % liveLines.length` — const, line 347
- `const key = hitKey(hit)` — const, line 399
- `const gone = dismissed.get(key)` — const, line 400
- `const peeking = peek?.key === key` — const, line 411

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/source/ScopedSource|src/screens/desks/source/ScopedSource.tsx]] — import-or-re-export: `FindSection`; references `FindSection`
- [[Reference/Desktop/TypeScript/screens/reader/AlsoInBooks|src/screens/reader/AlsoInBooks.tsx]] — import-or-re-export: `FIND_COPY`, `FindSectionOrigin`, `PeekCrumb`, `bookShort`, `hitKey`, `newOperationId`, `peekCrumb`, `sectionShort`; references `FIND_COPY`, `FindSectionOrigin`, `PeekCrumb`, `bookShort`, `hitKey`, `newOperationId`, `peekCrumb`, `sectionShort`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `CorrespondentPeekDto`, `CorrespondentSectionDto`, `CorrespondentsDto`
- [[Reference/Desktop/TypeScript/components/term|src/components/term.tsx]] — import-or-re-export; imports `COLOR`, `FONT_MONO`
- [[Reference/Desktop/TypeScript/errors|src/errors.ts]] — import-or-re-export; imports `errorMessage`
- [[Reference/Desktop/TypeScript/screens/reader/correspondenceEvents|src/screens/reader/correspondenceEvents.ts]] — import-or-re-export; imports `logCorrespondentAct`
- [[Reference/Desktop/TypeScript/screens/reader/correspondentsRead|src/screens/reader/correspondentsRead.ts]] — import-or-re-export; imports `quietCorrespondents`
- [[Reference/Desktop/TypeScript/screens/reader/readerShared|src/screens/reader/readerShared.ts]] — import-or-re-export; imports `clip`, `sectionWords`
- [[Reference/Desktop/TypeScript/screens/reader/voices|src/screens/reader/voices.tsx]] — import-or-re-export; imports `MeaningLabel`, `SourceVoice`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Reader to Practice Workflow|Reader to Practice Workflow]] — owns the end-to-end reader sequence.
- [[Concepts/Reader Tutor and Teach-Back#Reader|Reader model]] — owns reader semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/reader/sideBySideReader.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/sideBySideReader.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/sideBySideCorrespondence.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/sideBySideCorrespondence.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/findSectionSideBySide.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/findSectionSideBySide.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/findSectionReader.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/findSectionReader.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/findSectionByPoint.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/findSectionByPoint.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/findSection.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/findSection.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/alsoInBooksReader.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/alsoInBooksReader.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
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

1. Modify [apps/learnloop-tauri/src/screens/reader/FindSection.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/FindSection.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
