---
title: "Desktop module · src/screens/reader/useLibraryAsk.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.reader.useLibraryAsk"
language: "TypeScript"
area: "TypeScript/screens/reader"
source_path: "apps/learnloop-tauri/src/screens/reader/useLibraryAsk.ts"
source_paths:
  - "apps/learnloop-tauri/src/screens/reader/useLibraryAsk.ts"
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

# `src/screens/reader/useLibraryAsk.ts`

Area: [[Reference/Desktop/TypeScript/screens/reader/_area|TypeScript/screens/reader]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `LIBRARY_COPY`, `SCOPE_COPY`, `CompareRequest`, `comparePayload` and related exports within the desktop's TypeScript/screens/reader ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/reader/useLibraryAsk.ts](../../../../../../../apps/learnloop-tauri/src/screens/reader/useLibraryAsk.ts) |
| Source lines | 939 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/reader/_area|TypeScript/screens/reader]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/windows/PanelWindow|src/screens/desks/windows/PanelWindow.tsx]] → [[Reference/Desktop/TypeScript/screens/reader/useLibraryAsk|src/screens/reader/useLibraryAsk.ts]]

## Public API

- `export const LIBRARY_COPY =` — const, line 60
- `export const SCOPE_COPY =` — const, line 90
- `export interface CompareRequest` — interface, line 133
- `export function comparePayload(request: CompareRequest): Required<CompareRequestDto>` — function, line 154
- `export interface ScopeChips` — interface, line 171
- `export type SourceCaller =` — type, line 191
- `export interface LibraryAskRequest` — interface, line 193
- `export const JOB_POLL_MS = 250` — const, line 221
- `export type LibraryAskIntent =` — type, line 243
- `export interface LibraryAskState` — interface, line 245
- `export function notesPhase(status: string): ModelActionPhase` — function, line 281
- `export function comparePhase(status: string): ModelActionPhase` — function, line 290
- `export function useLibraryAsk(` — function, line 305
- `export type LibraryAskController = ReturnType<typeof useLibraryAsk>` — type, line 939

## Internal implementation anchors

- `const COUNT_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight"]` — const, line 127
- `function countWord(n: number): string` — function, line 128
- `interface Stage<T>` — interface, line 207
- `const IDLE =` — const, line 215
- `const CANCELLED =` — const, line 216
- `type JobStage = "ask" | "notes" | "compare" | "tutor" | "scope"` — type, line 218
- `const JOB_STAGES: JobStage[] = ["ask", "notes", "compare", "tutor", "scope"]` — const, line 219
- `function pause(ms: number): Promise<void>` — function, line 223
- `const SAYS_WHY = new Set(["exam_material", "comparison_withheld"])` — const, line 229
- `function failureLine(error: unknown, fallback: string): string` — function, line 232
- `const code = getCommandError(error)?.code` — const, line 233
- `function shownCompared(current: LibraryAskState): string[]` — function, line 299
- `const table = current.compare.value ?? current.previous?.[current.previous.length - 1] ?? null` — const, line 301
- `const openSourceRef = useRef(openSourceId)` — const, line 317
- `const openOf = useCallback((state: LibraryAskState | null | undefined): string | null` — const, line 319
- `const settings = contract?.libraryAsk ?? null` — const, line 321
- `const enabled = Boolean(settings)` — const, line 322
- `const keep = settings && contract?.compareKeep?.library ? contract.compareKeep : null` — const, line 324
- `const scopeOn = Boolean(settings?.compare && settings?.compareScope)` — const, line 326
- `const byPoint = Boolean(settings?.compare && settings?.compareByPoint)` — const, line 328
- `const keyRef = useRef(0)` — const, line 330
- `const stateRef = useRef<LibraryAskState | null>(null)` — const, line 331
- `const update = useCallback((key: number, patch: (current: LibraryAskState)` — const, line 334
- `const jobsRef = useRef<Partial<Record<JobStage, string>>>(` — const, line 340
- `const whenLive = useWhenLive()` — const, line 341
- `const epochsRef = useRef<Record<JobStage, number>>(` — const, line 342
- `const cancelStage = useCallback((stage: JobStage)` — const, line 344
- `const jobId = jobsRef.current[stage]` — const, line 346
- `const runJob = useCallback(async <T,>(stage: JobStage, start: ()` — const, line 354
- `const epoch = epochsRef.current[stage]` — const, line 356
- `const live = ()` — const, line 357
- `let job = await start()` — let, line 359
- `const loadNotes = useCallback(async (key: number, askId: string)` — const, line 383
- `const notes = await runJob("notes", ()` — const, line 386
- `const runCompareRef = useRef<(key: number, askId: string, pins: string[])` — const, line 395
- `const run = useCallback(async (request: LibraryAskRequest, personalized: boolean, intent: LibraryAskIntent =` — const, line 397
- `const key = ++keyRef.current` — const, line 402
- `const comparing = intent.kind === "compare"` — const, line 403
- `const ask = await runJob("ask", ()` — const, line 411
- `const ask = useCallback((request: LibraryAskRequest)` — const, line 430
- `const retry = useCallback(()` — const, line 435
- `const current = stateRef.current` — const, line 436
- `const setPersonalized = useCallback((on: boolean)` — const, line 441
- `const current = stateRef.current` — const, line 442
- `const retryNotes = useCallback(()` — const, line 446
- `const current = stateRef.current` — const, line 447
- `const cancelNotes = useCallback(()` — const, line 452
- `const current = stateRef.current` — const, line 453
- `const cancelCompare = useCallback(()` — const, line 457
- `const current = stateRef.current` — const, line 458
- `const cancelTutor = useCallback(()` — const, line 462
- `const current = stateRef.current` — const, line 463
- `const togglePin = useCallback((hitKey: string)` — const, line 468
- `const current = stateRef.current` — const, line 469
- `const pinned = s.pinned.includes(hitKey) ? s.pinned.filter((k)` — const, line 472
- `const canCompare = (()` — const, line 479
- `const sources = new Set(state.pinned.map((k)` — const, line 481
- `const runCompare = useCallback(async (key: number, request: CompareRequest)` — const, line 486
- `const about = stateRef.current?.key === key ? stateRef.current.tutorBasis : null` — const, line 489
- `const table = await runJob("compare", ()` — const, line 498
- `const phase = comparePhase(table.status)` — const, line 500
- `const runPinsCompare = useCallback(async (key: number, askId: string, pinnedSpanKeys: string[], perspectives: string[] = [])` — const, line 512
- `const requested = keep?.perspectives ? perspectives.slice(0, keep.maxPerspectives) : []` — const, line 513
- `const openSourceId = openOf(stateRef.current)` — const, line 514
- `const table = await runJob("compare", ()` — const, line 523
- `const phase = comparePhase(table.status)` — const, line 526
- `const compare = useCallback(async (perspectives: string[] = [])` — const, line 535
- `const current = stateRef.current` — const, line 536
- `const compareWith = useCallback(async (request: LibraryAskRequest, pins: string[])` — const, line 547
- `const compareFrom = useCallback((request: CompareRequest, chips: ScopeChips | null = null, library: LibraryBookDto[] = [])` — const, line 553
- `const key = ++keyRef.current` — const, line 557
- `const query = request.question ?? ""` — const, line 558
- `const askBox = useCallback(async (request: LibraryAskRequest)` — const, line 572
- `const key = ++keyRef.current` — const, line 579
- `let reading: CompareScopeReadingDto | null = null` — let, line 584
- `const titles = new Map((reading.library ?? []).map((book)` — const, line 592
- `const missed = !reading || reading.status === "fallback" && reading.reason !== "too_few_books" && reading.reason !== "cold_attempt"` — const, line 604
- `const compareAll = useCallback(()` — const, line 609
- `const current = stateRef.current` — const, line 610
- `const compareBooks = useCallback(()` — const, line 620
- `const current = stateRef.current` — const, line 621
- `const ask = current?.ask.value` — const, line 622
- `const seen = new Map<string, string>()` — const, line 624
- `const books = [...seen].map(([sourceId, title])` — const, line 626
- `const comparisonAskId = (current: LibraryAskState): string | null` — const, line 635
- `const compareChosen = useCallback((current: LibraryAskState, books: LibraryBookDto[], chips: Partial<ScopeChips> =` — const, line 642
- `const key = current.key` — const, line 644
- `const last = current.lastCompare ?? current.direct ?? null` — const, line 645
- `const askId = comparisonAskId(current)` — const, line 658
- `const sourceIds = books.map((book)` — const, line 659
- `const requestedPerspectives = perspectives ?? last?.requestedPerspectives ?? []` — const, line 660
- `const base = stateRef.current?.chips ?? current.chips` — const, line 666
- `const setBooks = useCallback((books: LibraryBookDto[])` — const, line 672
- `const current = stateRef.current` — const, line 673
- `const judgmentId = current.chips.judgmentId` — const, line 676
- `const reword = useCallback((): string | null` — const, line 684
- `const current = stateRef.current` — const, line 685
- `const chips = current?.chips` — const, line 686
- `const judgmentId = chips?.askJudgmentId ?? null` — const, line 688
- `const refine = useCallback(async (words: string)` — const, line 696
- `const current = stateRef.current` — const, line 697
- `const text = words.trim()` — const, line 698
- `const key = current.key` — const, line 700
- `const compared = current.chips.books.length ? current.chips.books : (current.compare.value?.rows ?? []).flatMap((row)` — const, line 701
- `let reading: CompareScopeReadingDto | null = null` — let, line 704
- `const now = stateRef.current?.key === key ? stateRef.current : null` — const, line 712
- `const askId = now ? comparisonAskId(now) : null` — const, line 713
- `const titles = new Map([...(reading.library ?? []), ...compared].map((book)` — const, line 715
- `const named = reading.sourceIds` — const, line 716
- `const ids = reading.change === "add" ? [...new Set([...compared.map((book)` — const, line 717
- `const books = ids.map((sourceId)` — const, line 719
- `const before = now.lastCompare?.requestedPerspectives ?? []` — const, line 728
- `const requested = [...before.filter((value)` — const, line 735
- `const replaceView = useCallback((remove: string)` — const, line 746
- `const current = stateRef.current` — const, line 747
- `const limit = current?.viewLimit` — const, line 748
- `const askId = current ? comparisonAskId(current) : null` — const, line 749
- `const compared = shownCompared(current)` — const, line 751
- `const keepViews = useCallback(()` — const, line 756
- `const current = stateRef.current` — const, line 757
- `const askTutor = useCallback(async (question: string, about?: "pins" | "comparison")` — const, line 768
- `const current = stateRef.current` — const, line 769
- `const basis = about ?? (current.pinned.length || !current.direct ? "pins" : "comparison")` — const, line 771
- `const shown = basis === "comparison" ? current.compare.value : null` — const, line 772
- `const comparisonId = shown?.comparisonId ?? null` — const, line 773
- `const passagesId = comparisonId ? null : shown?.passagesId ?? null` — const, line 774
- `const pins = basis !== "comparison" ? current.pinned : []` — const, line 775
- `const askIdOf = basis === "comparison" ? shown?.askId ?? null : current.ask.value?.askId ?? null` — const, line 776
- `const key = current.key` — const, line 778
- `const askId = askIdOf` — const, line 780
- `const pinnedSpanKeys = pins` — const, line 781
- `const answer = await runJob("tutor", ()` — const, line 783
- `const practice = useCallback(async ()` — const, line 795
- `const current = stateRef.current` — const, line 796
- `const ask = current?.ask.value ?? (current?.direct ?` — const, line 798
- `const key = current.key` — const, line 802
- `const result = await api.findPractice(` — const, line 805
- `const peek = useCallback(async (hitKey: string, title: string | null = null)` — const, line 823
- `const current = stateRef.current` — const, line 824
- `const hit = current?.ask.value?.hits.find((h)` — const, line 825
- `const at = hitKey.indexOf(":")` — const, line 828
- `const target = hit ?` — const, line 829
- `const key = current.key` — const, line 832
- `const closePeek = useCallback(()` — const, line 843
- `const current = stateRef.current` — const, line 844
- `const close = useCallback(()` — const, line 849
- `const retryCompare = useCallback(()` — const, line 872
- `const current = stateRef.current` — const, line 873
- `const last = current?.lastCompare` — const, line 874
- `const compareAgain = useCallback((table: CompareTableDto)` — const, line 880
- `const current = stateRef.current` — const, line 881
- `const pinnedSpanKeys = table.rows.map((row)` — const, line 883
- `const requested = keep?.perspectives ? (table.requestedPerspectives ?? []).slice(0, keep.maxPerspectives) : []` — const, line 885
- `const openSourceId = openOf(current)` — const, line 886
- `const sourceIds = [...new Set(table.rows.map((row)` — const, line 891
- `const key = current.key` — const, line 896
- `const next = await runJob("compare", ()` — const, line 900
- `const phase = comparePhase(next.status)` — const, line 904
- `const whereElse = useCallback((words: string, asked: string | null = null)` — const, line 917
- `const current = stateRef.current` — const, line 918
- `const view = words.trim()` — const, line 919
- `const question = (asked ?? current.compare.value?.scope?.question ?? current.compare.value?.query ?? current.request.query ?? "").trim()` — const, line 921

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/source/ScopedSource|src/screens/desks/source/ScopedSource.tsx]] — import-or-re-export: `CompareRequest`, `SCOPE_COPY`, `useLibraryAsk`; references `CompareRequest`, `SCOPE_COPY`, `useLibraryAsk`
- [[Reference/Desktop/TypeScript/screens/desks/windows/PanelWindow|src/screens/desks/windows/PanelWindow.tsx]] — import-or-re-export: `useLibraryAsk`; references `useLibraryAsk`
- [[Reference/Desktop/TypeScript/screens/reader/CompareScope|src/screens/reader/CompareScope.tsx]] — import-or-re-export: `LIBRARY_COPY`, `LibraryAskController`, `SCOPE_COPY`, `ScopeChips`; references `LIBRARY_COPY`, `LibraryAskController`, `SCOPE_COPY`, `ScopeChips`
- [[Reference/Desktop/TypeScript/screens/reader/LibraryAnswer|src/screens/reader/LibraryAnswer.tsx]] — import-or-re-export: `LIBRARY_COPY`, `LibraryAskController`, `SCOPE_COPY`; references `LIBRARY_COPY`, `LibraryAskController`, `SCOPE_COPY`
- [[Reference/Desktop/TypeScript/screens/reader/LibraryPane|src/screens/reader/LibraryPane.tsx]] — import-or-re-export: `LIBRARY_COPY`, `LibraryAskController`; references `LIBRARY_COPY`, `LibraryAskController`
- [[Reference/Desktop/TypeScript/screens/reader/useLibraryExercises|src/screens/reader/useLibraryExercises.ts]] — import-or-re-export: `JOB_POLL_MS`; references `JOB_POLL_MS`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `CompareDoor`, `CompareRequestDto`, `CompareScopeReadingDto`, `CompareTableDto`, `FindPracticeResultDto`, `LibraryAskDto`, `LibraryAskEntry`, `LibraryBookDto`, `LibraryJobDto`, `LibraryNotesDto`, `LibraryTutorDto`, `ReaderPromptContractDto`, `SourceIdentity`, `SpanViewDto`
- [[Reference/Desktop/TypeScript/errors|src/errors.ts]] — import-or-re-export; imports `errorMessage`, `getCommandError`
- [[Reference/Desktop/TypeScript/screens/desks/lifecycle|src/screens/desks/lifecycle.tsx]] — import-or-re-export; imports `useWhenLive`
- [[Reference/Desktop/TypeScript/screens/reader/ModelActionState|src/screens/reader/ModelActionState.tsx]] — import-or-re-export; imports `ModelActionPhase`, `phaseForError`
- [[Reference/Desktop/TypeScript/screens/reader/readerShared|src/screens/reader/readerShared.ts]] — import-or-re-export; imports `passageKeys`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Reader to Practice Workflow|Reader to Practice Workflow]] — owns the end-to-end reader sequence.
- [[Concepts/Reader Tutor and Teach-Back#Reader|Reader model]] — owns reader semantics.
- [[Workflows/Import Canonical Sources|Import Canonical Sources]] — owns import sequencing.
- [[Architecture/Content Pipeline#Durable checkpoint ladder|content checkpoint ladder]] — owns pipeline persistence semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/reader/pausedProducers.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/pausedProducers.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/libraryExercises.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/libraryExercises.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/libraryAskJobs.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/libraryAskJobs.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/findSectionReader.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/findSectionReader.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/figures/advancedPanels.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/figures/advancedPanels.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/compareScopeCodexReview.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/compareScopeCodexReview.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/compareScope.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/compareScope.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/comparePointTableCodexReview.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/comparePointTableCodexReview.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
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

1. Modify [apps/learnloop-tauri/src/screens/reader/useLibraryAsk.ts](../../../../../../../apps/learnloop-tauri/src/screens/reader/useLibraryAsk.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
