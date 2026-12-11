---
title: "Desktop module · src/screens/reader/useReaderWorkbench.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.reader.useReaderWorkbench"
language: "TypeScript"
area: "TypeScript/screens/reader"
source_path: "apps/learnloop-tauri/src/screens/reader/useReaderWorkbench.ts"
source_paths:
  - "apps/learnloop-tauri/src/screens/reader/useReaderWorkbench.ts"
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

# `src/screens/reader/useReaderWorkbench.ts`

Area: [[Reference/Desktop/TypeScript/screens/reader/_area|TypeScript/screens/reader]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `ReaderWorkbenchCheck`, `ReaderWorkbenchProps`, `ReaderWorkbenchResume`, `ActiveWorkbench` and related exports within the desktop's TypeScript/screens/reader ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/reader/useReaderWorkbench.ts](../../../../../../../apps/learnloop-tauri/src/screens/reader/useReaderWorkbench.ts) |
| Source lines | 575 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/reader/_area|TypeScript/screens/reader]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/reader/useReaderWorkbench|src/screens/reader/useReaderWorkbench.ts]]

## Public API

- `export interface ReaderWorkbenchCheck` — interface, line 66
- `export interface ReaderWorkbenchProps` — interface, line 84
- `export interface ReaderWorkbenchResume` — interface, line 116
- `export interface ActiveWorkbench` — interface, line 124
- `export interface ReaderWorkbench` — interface, line 140
- `export function useReaderWorkbench(input:` — function, line 192

## Internal implementation anchors

- `interface Ticket` — interface, line 169
- `const handoffKeys = new WeakMap<object, string>()` — const, line 178
- `function keyOf(handoff: object): string` — function, line 179
- `let key = handoffKeys.get(handoff)` — let, line 180
- `function newKey(): string` — function, line 188
- `const props = input.props` — const, line 200
- `const extractionRef = useRef(extractionId)` — const, line 207
- `const cardRef = useRef(card)` — const, line 209
- `const activeRef = useRef<ActiveWorkbench | null>(null)` — const, line 211
- `const propsRef = useRef(props)` — const, line 213
- `const generation = useRef(0)` — const, line 221
- `const openSeq = useRef(0)` — const, line 222
- `const bump = useCallback(()` — const, line 223
- `const ticket = useCallback((isOpen: boolean): Ticket` — const, line 227
- `const fresh = useCallback((sent: Ticket)` — const, line 234
- `const onOpenBook = useCallback((session: WorkbenchSessionDto, book: Pick<Ticket, "extractionId" | "sourceId">)` — const, line 240
- `const admits = useCallback((sent: Ticket, session: WorkbenchSessionDto)` — const, line 245
- `const refreshSeq = useRef(0)` — const, line 250
- `const refresh = useCallback(async ()` — const, line 251
- `const current = extractionRef.current` — const, line 252
- `const asked = refreshSeq.current` — const, line 255
- `const result = await api.workbenchForSource(` — const, line 257
- `const initialAttemptId = props?.initialAttemptId ?? null` — const, line 275
- `const openedAttemptRef = useRef<string | null>(null)` — const, line 276
- `const sent = ticket(true)` — const, line 280
- `const session = result.session` — const, line 283
- `const shown = cardRef.current` — const, line 284
- `const hub = useListenerHub()` — const, line 293
- `const onResize = ()` — const, line 296
- `const setWidth = useCallback((next: number)` — const, line 300
- `const clamped = clampSplitWidth(next, window.innerWidth)` — const, line 301
- `const resizeBy = useCallback((delta: number)` — const, line 305
- `const clamped = clampSplitWidth(current + delta, window.innerWidth)` — const, line 307
- `const admitting = useRef(new Set<string>())` — const, line 321
- `const admit = useCallback((session: WorkbenchSessionDto)` — const, line 322
- `const book =` — const, line 323
- `const sentGeneration = generation.current` — const, line 328
- `const asked = session.sessionId` — const, line 329
- `type Serve =` — type, line 344
- `const begin = useCallback((session: WorkbenchSessionDto, sent: Ticket, readOnly = false, serve?: Serve)` — const, line 347
- `const shown = cardRef.current` — const, line 348
- `const openSelection = useCallback(async (request:` — const, line 356
- `const sent = ticket(true)` — const, line 358
- `const result = await api.workbenchOpen(` — const, line 360
- `const openItem = useCallback(async (request:` — const, line 371
- `const sent = ticket(true)` — const, line 373
- `const result = await api.workbenchOpen(` — const, line 375
- `const resume = useCallback(async (sessionId: string)` — const, line 385
- `const sent = ticket(true)` — const, line 386
- `const result = await api.workbenchOpen(` — const, line 392
- `const checkMe = props?.checkMe ?? null` — const, line 404
- `const openedCheckRef = useRef<` — const, line 405
- `const sent = ticket(true)` — const, line 417
- `const exercise = props?.exercise ?? null` — const, line 447
- `const openedExerciseRef = useRef<` — const, line 448
- `const sent = ticket(true)` — const, line 453
- `const resumeRequest = props?.resumeProblem ?? null` — const, line 485
- `const resumedRef = useRef<` — const, line 486
- `const reopenAbandoned = useCallback(async ()` — const, line 500
- `const update = useCallback((session: WorkbenchSessionDto, shownIn?: number)` — const, line 509
- `const current = activeRef.current` — const, line 511
- `const close = useCallback((session: WorkbenchSessionDto | null, options?:` — const, line 518
- `const shown = activeRef.current` — const, line 522
- `const target = session ?? shown?.session ?? null` — const, line 525
- `const submitted = useCallback((result: WorkbenchSubmitDto, shownIn?: number)` — const, line 540
- `const current = activeRef.current` — const, line 541
- `const shown = current !== null && (shownIn === undefined || shownIn === generation.current) && current.session.sessionId === result.session.sessionId && (!result.session.extractionId || result.session.extractionId === extractionRef.current)` — const, line 542
- `const spanId = result.session.spanIds[0] ?? current.session.spanIds[0] ?? ""` — const, line 549

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] — import-or-re-export: `ReaderWorkbenchCheck`, `ReaderWorkbenchProps`, `ReaderWorkbenchResume`; references `ReaderWorkbenchCheck`, `ReaderWorkbenchProps`, `ReaderWorkbenchResume`
- [[Reference/Desktop/TypeScript/app/readerWorkbench|src/app/readerWorkbench.ts]] — import-or-re-export: `ReaderWorkbenchCheck`; references `ReaderWorkbenchCheck`
- [[Reference/Desktop/TypeScript/screens/desks/source/ScopedSource|src/screens/desks/source/ScopedSource.tsx]] — import-or-re-export: `ReaderWorkbenchProps`, `useReaderWorkbench`; references `ReaderWorkbenchProps`, `useReaderWorkbench`
- [[Reference/Desktop/TypeScript/screens/reader/ReaderWorkingPosture|src/screens/reader/ReaderWorkingPosture.tsx]] — import-or-re-export: `ActiveWorkbench`, `ReaderWorkbench`; references `ActiveWorkbench`, `ReaderWorkbench`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `ReaderImportExerciseInput`, `SessionSnapshot`, `SourceIdentity`, `SourceLibraryCard`, `WorkbenchSessionDto`, `WorkbenchSubmitDto`, `WorkbenchSummaryDto`
- [[Reference/Desktop/TypeScript/errors|src/errors.ts]] — import-or-re-export; imports `SPAN_MISMATCH_COPY`, `errorMessage`
- [[Reference/Desktop/TypeScript/screens/desks/lifecycle|src/screens/desks/lifecycle.tsx]] — import-or-re-export; imports `useListenerHub`
- [[Reference/Desktop/TypeScript/screens/reader/exerciseCandidates (ts)|src/screens/reader/exerciseCandidates.ts]] — import-or-re-export; imports `ReaderWorkbenchExercise`
- [[Reference/Desktop/TypeScript/screens/reader/readerShared|src/screens/reader/readerShared.ts]] — import-or-re-export; imports `passageKeys`
- [[Reference/Desktop/TypeScript/screens/reader/returnStack|src/screens/reader/returnStack.ts]] — import-or-re-export; imports `ReturnStack`
- [[Reference/Desktop/TypeScript/screens/workbench/splitWidth|src/screens/workbench/splitWidth.ts]] — import-or-re-export; imports `SPLIT_STEP`, `clampSplitWidth`, `defaultSplitWidth`, `isNarrow`, `readSplitWidth`, `writeSplitWidth`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Reader to Practice Workflow|Reader to Practice Workflow]] — owns the end-to-end reader sequence.
- [[Concepts/Reader Tutor and Teach-Back#Reader|Reader model]] — owns reader semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/reader/readerWorkbenchResume.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/readerWorkbenchResume.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/readerWorkbenchQueue.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/readerWorkbenchQueue.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/readerWorkbenchExercise.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/readerWorkbenchExercise.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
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

1. Modify [apps/learnloop-tauri/src/screens/reader/useReaderWorkbench.ts](../../../../../../../apps/learnloop-tauri/src/screens/reader/useReaderWorkbench.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
