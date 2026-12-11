---
title: "Desktop module · src/screens/reader/YouTubeWatchPanel.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.reader.YouTubeWatchPanel"
language: "TypeScript"
area: "TypeScript/screens/reader"
source_path: "apps/learnloop-tauri/src/screens/reader/YouTubeWatchPanel.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/reader/YouTubeWatchPanel.tsx"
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

# `src/screens/reader/YouTubeWatchPanel.tsx`

Area: [[Reference/Desktop/TypeScript/screens/reader/_area|TypeScript/screens/reader]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `YouTubeWatchPanel` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/reader/YouTubeWatchPanel.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/YouTubeWatchPanel.tsx) |
| Source lines | 686 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/reader/_area|TypeScript/screens/reader]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/source/types|src/screens/desks/source/types.ts]] → [[Reference/Desktop/TypeScript/screens/reader/YouTubeWatchPanel|src/screens/reader/YouTubeWatchPanel.tsx]]

## Public API

- `export interface WatchLens` — interface, line 124
- `export interface VideoExtras` — interface, line 135
- `export interface WatchPanelHandle` — interface, line 142
- `export const YouTubeWatchPanel = forwardRef<WatchPanelHandle,` — const, line 149

## Internal implementation anchors

- `const CUE_LOOKAHEAD_S = 0.15` — const, line 14
- `const SEEK_LANDING_EARLY_S = CUE_LOOKAHEAD_S` — const, line 21
- `const SEEK_LANDING_LATE_S = 2.5` — const, line 22
- `const SEEK_LANDING_WAIT_MS = 10_000` — const, line 23
- `const YT_ORIGIN = "https://www.youtube-nocookie.com"` — const, line 32
- `function parseTimeLocator(value?: string | null): [number, number] | null` — function, line 34
- `const match = /^t=(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)$/.exec(value.trim())` — const, line 36
- `function formatClock(seconds: number): string` — function, line 40
- `const total = Math.max(0, Math.floor(seconds))` — const, line 41
- `const h = Math.floor(total / 3600)` — const, line 42
- `const m = Math.floor((total % 3600) / 60)` — const, line 43
- `const sec = total % 60` — const, line 44
- `interface TranscriptCue` — interface, line 48
- `function cueAt(cues: TranscriptCue[], time: number): TranscriptCue | null` — function, line 58
- `let active: TranscriptCue | null = null` — let, line 59
- `interface TranscriptSection` — interface, line 67
- `function groupTranscriptCues(cues: TranscriptCue[]): TranscriptSection[]` — function, line 77
- `const sections: TranscriptSection[] = []` — const, line 78
- `const textLength = cue.block.markdown.trim().length` — const, line 80
- `const current = sections[sections.length - 1]` — const, line 81
- `const previous = current.cues[current.cues.length - 1]` — const, line 87
- `const gap = cue.start - previous.end` — const, line 88
- `const projectedDuration = Math.max(current.end, cue.end) - current.start` — const, line 89
- `const previousEndsSentence = /[.!?]["')\]]?$/.test(previous.block.markdown.trim())` — const, line 90
- `const shouldStartSection = gap >= 3 || projectedDuration > 18 || current.characters + textLength + 1 > 260 || (previous.end - current.start >= 10 && previousEndsSentence)` — const, line 91
- `function regroup(cues: TranscriptCue[], groups: string[][]): TranscriptSection[]` — function, line 109
- `const byId = new Map(cues.map((cue)` — const, line 110
- `const members = ids.map((id)` — const, line 112
- `const iframeRef = useRef<HTMLIFrameElement | null>(null)` — const, line 194
- `const transcriptRef = useRef<HTMLDivElement | null>(null)` — const, line 195
- `const resumeSpanRef = useRef(resumeSpan)` — const, line 199
- `const playingRef = useRef<boolean | null>(null)` — const, line 203
- `const seekUntilRef = useRef(0)` — const, line 204
- `const seekRef = useRef<` — const, line 209
- `const placementRef = useRef<string | null | undefined>(undefined)` — const, line 212
- `const cuesRef = useRef<TranscriptCue[]>([])` — const, line 213
- `const noteSeek = useCallback((spanId: string | null, target: number)` — const, line 214
- `const now = Date.now()` — const, line 215
- `const acceptPlayerTime = useCallback((time: number): boolean` — const, line 223
- `const seek = seekRef.current` — const, line 224
- `const now = Date.now()` — const, line 226
- `const landed = time >= seek.target - SEEK_LANDING_EARLY_S && time <= seek.target + SEEK_LANDING_LATE_S` — const, line 228
- `const findInputRef = useRef<HTMLInputElement | null>(null)` — const, line 246
- `const transcriptCues = useMemo<TranscriptCue[]>(()` — const, line 248
- `const cues: TranscriptCue[] = []` — const, line 249
- `const range = parseTimeLocator(block.extractorBlockId)` — const, line 251
- `const grouping = useRef<` — const, line 262
- `const transcriptSections = useMemo(()` — const, line 263
- `const ids = transcriptCues.map((cue)` — const, line 264
- `const key = transcriptCues.map((cue)` — const, line 266
- `const duration = transcriptCues.length ? transcriptCues[transcriptCues.length - 1].end : 0` — const, line 273
- `const timeOf = useCallback((spanIds: string[])` — const, line 274
- `const wanted = new Set(spanIds)` — const, line 275
- `const cues = transcriptCues.filter((cue)` — const, line 276
- `const firstFolded = fold ? transcriptCues.find((cue)` — const, line 279
- `const activeCue = useMemo(()` — const, line 281
- `const onClockRef = useRef(video?.onClock)` — const, line 286
- `const checkHeld = useCheckHeld()` — const, line 293
- `const checkHeldRef = useRef(checkHeld)` — const, line 294
- `const post = useCallback((func: string, args: unknown[] = [])` — const, line 296
- `const handshake = useCallback(()` — const, line 303
- `const resumeCue = transcriptCues.find((cue)` — const, line 305
- `const hub = useListenerHub()` — const, line 314
- `const onMessage = (event: MessageEvent)` — const, line 316
- `const frame = iframeRef.current?.contentWindow ?? null` — const, line 320
- `let data:` — let, line 322
- `const paused = useWindowPaused() || checkHeld` — const, line 349
- `const spanId = activeCue?.block.spanId ?? null` — const, line 360
- `const seek = seekRef.current` — const, line 361
- `const placement = placementRef.current` — const, line 366
- `const placing = placement !== undefined && placement === spanId` — const, line 368
- `const scroller = transcriptRef.current` — const, line 372
- `const cue = scroller?.querySelector(`[data-transcript-span="$` — const, line 373
- `const scrollerRect = scroller.getBoundingClientRect()` — const, line 380
- `const cueRect = cue.getBoundingClientRect()` — const, line 381
- `const top = scroller.scrollTop + cueRect.top - scrollerRect.top - (scroller.clientHeight - cueRect.height) / 2` — const, line 382
- `const pauseAndAsk = useCallback(()` — const, line 388
- `let best: string | null = null` — let, line 390
- `const range = parseTimeLocator(block.extractorBlockId)` — const, line 392
- `const seekToCue = useCallback((cue: TranscriptCue)` — const, line 400
- `const selection = window.getSelection()` — const, line 401
- `const findNeedle = findQuery.trim().toLowerCase()` — const, line 411
- `const findMatches = useMemo(()` — const, line 412
- `const scrollToFindMatch = useCallback((index: number)` — const, line 423
- `const cue = findMatches[index]` — const, line 424
- `const scroller = transcriptRef.current` — const, line 425
- `const el = scroller.querySelector(`[data-transcript-span="$` — const, line 430
- `const scrollerRect = scroller.getBoundingClientRect()` — const, line 432
- `const rect = el.getBoundingClientRect()` — const, line 433
- `const top = scroller.scrollTop + rect.top - scrollerRect.top - (scroller.clientHeight - rect.height) / 2` — const, line 434
- `const gotoFindMatch = useCallback((delta: number)` — const, line 438
- `const openFind = useCallback(()` — const, line 447
- `const closeFind = useCallback(()` — const, line 452
- `const handler = (event: KeyboardEvent)` — const, line 459
- `const cue = transcriptCues.find((c)` — const, line 475
- `const player = ( <iframe ref=` — const, line 486
- `const activeSpanId = activeCue?.block.spanId` — const, line 599
- `const active = section.cues.some((cue)` — const, line 600
- `const annotated = section.cues.some((cue)` — const, line 601
- `const guided = section.cues.some((cue)` — const, line 602
- `const sectionKey = section.cues[0].block.spanId ?? `t-$` — const, line 603
- `const groupSpans = section.cues.map((cue)` — const, line 604
- `const spanId = cue.block.spanId ?? ""` — const, line 621
- `const cueActive = activeSpanId === spanId` — const, line 637
- `const cueAnnotated = annotatedSpans.has(spanId)` — const, line 638
- `const cueGuided = guidanceSpans.has(spanId)` — const, line 639
- `const cueFindHit = findOpen && findNeedle.length >= 2 && (cue.block.markdown ?? "").toLowerCase().includes(findNeedle)` — const, line 640
- `const cueCurrentFind = cueFindHit && findMatches[matchIdx]?.block.spanId === spanId` — const, line 642
- `const sel = window.getSelection()` — const, line 654
- `const quote = sel && !sel.isCollapsed ? sel.toString().replace(/\s+/g, " ").trim() : ""` — const, line 655

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/goal/marks|src/screens/desks/goal/marks.tsx]] — import-or-re-export: `WatchLens`; references `WatchLens`
- [[Reference/Desktop/TypeScript/screens/desks/source/ScopedSource|src/screens/desks/source/ScopedSource.tsx]] — import-or-re-export: `WatchPanelHandle`, `YouTubeWatchPanel`; references `WatchPanelHandle`, `YouTubeWatchPanel`
- [[Reference/Desktop/TypeScript/screens/desks/source/types|src/screens/desks/source/types.ts]] — import-or-re-export: `VideoExtras`, `WatchLens`; references `VideoExtras`, `WatchLens`
- [[Reference/Desktop/TypeScript/screens/desks/video/VideoWindow|src/screens/desks/video/VideoWindow.tsx]] — import-or-re-export: `VideoExtras`; references `VideoExtras`
- [[Reference/Desktop/TypeScript/screens/desks/windows/SourceWindow|src/screens/desks/windows/SourceWindow.tsx]] — import-or-re-export: `VideoExtras`; references `VideoExtras`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `ReaderRenderBlockDto`, `ReaderWatchPlanDto`
- [[Reference/Desktop/TypeScript/app/keymap|src/app/keymap.ts]] — import-or-re-export; imports `screenLeavesKey`
- [[Reference/Desktop/TypeScript/components/PdfReaderPane|src/components/PdfReaderPane.tsx]] — import-or-re-export; imports `TagMenuRequest`
- [[Reference/Desktop/TypeScript/components/goldenpath/shared|src/components/goldenpath/shared.tsx]] — import-or-re-export; imports `SecondaryButton`
- [[Reference/Desktop/TypeScript/components/term|src/components/term.tsx]] — import-or-re-export; imports `COLOR`, `Card`, `FONT_MONO`, `Faint`, `Meta`, `Pill`
- [[Reference/Desktop/TypeScript/screens/desks/checks/holdContext|src/screens/desks/checks/holdContext.ts]] — import-or-re-export; imports `useCheckHeld`
- [[Reference/Desktop/TypeScript/screens/desks/lifecycle|src/screens/desks/lifecycle.tsx]] — import-or-re-export; imports `useListenerHub`, `useWindowPaused`
- [[Reference/Desktop/TypeScript/screens/reader/useReadingProgress|src/screens/reader/useReadingProgress.ts]] — import-or-re-export; imports `SEEN_SETTLE_MS`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Reader to Practice Workflow|Reader to Practice Workflow]] — owns the end-to-end reader sequence.
- [[Concepts/Reader Tutor and Teach-Back#Reader|Reader model]] — owns reader semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/reader/YouTubeWatchPanel.instance.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/YouTubeWatchPanel.instance.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/YouTubeWatchPanel.checkDrafts.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/YouTubeWatchPanel.checkDrafts.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/desks/video/video.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/desks/video/video.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/desks/goal/watch.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/desks/goal/watch.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [tests/test_rw5c_block_policy.py](../../../../../../../tests/test_rw5c_block_policy.py) — cross-boundary name contract: references uniquely owned exported name `YouTubeWatchPanel`; it does **not** directly execute this source module.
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

1. Modify [apps/learnloop-tauri/src/screens/reader/YouTubeWatchPanel.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/YouTubeWatchPanel.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
