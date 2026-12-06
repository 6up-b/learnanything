---
title: "Desktop module · src/screens/desks/pen/PenLayer.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.desks.pen.PenLayer"
language: "TypeScript"
area: "TypeScript/screens/desks/pen"
source_path: "apps/learnloop-tauri/src/screens/desks/pen/PenLayer.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/desks/pen/PenLayer.tsx"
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

# `src/screens/desks/pen/PenLayer.tsx`

Area: [[Reference/Desktop/TypeScript/screens/desks/pen/_area|TypeScript/screens/desks/pen]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `PenLayer` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/desks/pen/PenLayer.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/pen/PenLayer.tsx) |
| Source lines | 864 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/desks/pen/_area|TypeScript/screens/desks/pen]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/windows/SourceWindow|src/screens/desks/windows/SourceWindow.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/pen/PenLayer|src/screens/desks/pen/PenLayer.tsx]]

## Public API

- `export const PEN_WIDTH = 2.2` — const, line 43
- `export const STRIKE_WORDS = "I disagree / doesn't make sense"` — const, line 44
- `export function PenLayer(` — function, line 248

## Internal implementation anchors

- `type LocalRect, } from "./geometry"` — type, line 38
- `const WHOLE_BLOCK = 1_000_000` — const, line 46
- `type MarkKind = Exclude<StrokeKind, "ink">` — type, line 48
- `interface InkStroke` — interface, line 50
- `interface Mark` — interface, line 57
- `interface NoteState` — interface, line 72
- `function localStroke(host: HTMLElement, samples: Sample[], id: string): InkStroke` — function, line 83
- `const at = toLocal(host, s.x, s.y)` — const, line 87
- `function round(value: number): number` — function, line 95
- `function pathOf(points: ReadonlyArray<readonly number[]>): string` — function, line 99
- `const STROKE_CLASS: Record<Mark["kind"], string> =` — const, line 103
- `function chipAt(kind: MarkKind | "ink", box: Box): Point` — function, line 108
- `function chipOf(body: HTMLElement, kind: MarkKind | "ink", box: Box, text: string): NonNullable<Mark["chip"]>` — function, line 120
- `const at = chipAt(kind, box)` — const, line 121
- `const local = toLocal(body, at.x, at.y)` — const, line 122
- `function boxFrom(x0: number, y0: number, x1: number, y1: number): Box` — function, line 126
- `function grown(box: Box, by: number): Box` — function, line 130
- `function overlaps(a: Box, b: Box): boolean` — function, line 134
- `function union(a: Box, b: Box): Box` — function, line 138
- `function lineHeightOf(passage: HTMLElement): number` — function, line 144
- `const computed = parseFloat(passage.ownerDocument.defaultView?.getComputedStyle(passage).lineHeight ?? "")` — const, line 145
- `const walker = passage.ownerDocument.createTreeWalker(passage, NodeFilter.SHOW_TEXT)` — const, line 147
- `const range = passage.ownerDocument.createRange()` — const, line 150
- `const height = range.getClientRects()[0]?.height ?? 0` — const, line 153
- `const NOTE_BOX_WIDTH = 230` — const, line 160
- `function notePlace(body: HTMLElement, box: Box): Point` — function, line 164
- `const at = toLocal(body, box.x0, box.y1 + 4)` — const, line 165
- `const room = body.clientWidth + body.scrollLeft - NOTE_BOX_WIDTH` — const, line 166
- `interface ListedRow` — interface, line 170
- `interface ListedAnnotation` — interface, line 178
- `function anchorSegments(row: ListedRow): ListedAnnotation["segments"]` — function, line 187
- `const placed = row.placement` — const, line 188
- `const segments = (placed ? placed.segments : row.segments) ?? []` — const, line 191
- `const found = segments.flatMap((segment)` — const, line 192
- `function fold(text: string): string` — function, line 196
- `function moved(strokes: InkStroke[], dx: number, dy: number): InkStroke[]` — function, line 200
- `function restoreMark(body: HTMLElement, surface: PenSurface, annotationId: string, strokes: InkStroke[], annotation: ListedAnnotation): Omit<Mark, "inkId"> | null` — function, line 209
- `const client = (list: InkStroke[])` — const, line 210
- `const box = boxOf(client(strokes))` — const, line 211
- `const base =` — const, line 212
- `const segments = annotation.segments` — const, line 213
- `const element = (spanId: string)` — const, line 214
- `const place = (kind: Mark["kind"], dx: number, dy: number, rects: LocalRect[])` — const, line 215
- `const shifted = moved(strokes, dx, dy)` — const, line 216
- `const anchored = segments ? element(segments[0].spanId) : null` — const, line 220
- `const tall = box.y1 - box.y0 >= RECOGNIZER.bracket.minHeight && box.x1 - box.x0 <= RECOGNIZER.bracket.maxWidth` — const, line 225
- `const spanned = (segments ?? []).flatMap((segment)` — const, line 227
- `const rects = localRects(body, spanned.map((each)` — const, line 228
- `const today = passagesSpanned(body, box)` — const, line 229
- `const same = spanned.length === today.length && spanned.every((each, index)` — const, line 230
- `const kind = annotation.type === "disposition" ? "strike" : "underline"` — const, line 233
- `const ranges = (segments ?? []).flatMap((segment)` — const, line 234
- `const rects = ranges.flatMap((range)` — const, line 235
- `const first = ranges[0]?.getClientRects()[0]` — const, line 236
- `const middle = (box.y0 + box.y1) / 2` — const, line 239
- `const lineY = kind === "strike" ? middle : middle - RECOGNIZER.underlineAbove` — const, line 240
- `const today = rangeBetween(body,` — const, line 241
- `const todayText = today ? fold(today.toString()) : ""` — const, line 242
- `const target = first.top + first.height / 2 + (kind === "strike" ? 0 : RECOGNIZER.underlineAbove)` — const, line 244
- `const host = usePenHost()` — const, line 249
- `function PenLayerOn(` — function, line 254
- `const checkReads = useCheckReads()` — const, line 255
- `const body = surface.body` — const, line 256
- `const lifecycle = useWindowLifecycle()` — const, line 257
- `const paused = useWindowPaused()` — const, line 258
- `const hostRef = useRef(host)` — const, line 262
- `const pausedRef = useRef(paused)` — const, line 264
- `const marksRef = useRef(marks)` — const, line 266
- `const input = useMemo(()` — const, line 268
- `const update = useCallback((id: string, change: (mark: Mark)` — const, line 270
- `const next = change(mark)` — const, line 273
- `const previous = body.style.isolation` — const, line 280
- `const measure = ()` — const, line 283
- `const observer = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(measure)` — const, line 285
- `const penTypeRef = useRef<"pen" | "mouse">("pen")` — const, line 294
- `const openNote = useRef<` — const, line 296
- `const endNoteRef = useRef<(learnerText?: string)` — const, line 298
- `const undone = useRef(new Set<string>())` — const, line 300
- `const disposed = useRef(false)` — const, line 302
- `const removeAnnotation = useCallback((mark: Mark, annotationId: string)` — const, line 311
- `const text = "couldn't take this mark back · undo to try again"` — const, line 314
- `const persist = useCallback(async (mark: Mark, nodes: ReaderRawSelectionNode[], action: "highlight" | "disposition" | "interpretation", learnerText: string)` — const, line 319
- `const h = hostRef.current` — const, line 320
- `const inkId = h.mintId("ink")` — const, line 321
- `const receipt = await h.api.readerCapture(` — const, line 323
- `const annotationId = receipt.annotationId` — const, line 330
- `const finish = useCallback((samples: Sample[], pointerType: "pen" | "mouse")` — const, line 352
- `const points = samples.map((s)` — const, line 354
- `const recognition = recognize(points, pageOf(body))` — const, line 355
- `const h = hostRef.current` — const, line 357
- `const stroke = localStroke(body, samples, h.mintId("stroke"))` — const, line 358
- `const box = recognition.box` — const, line 359
- `const id = h.mintId("mark")` — const, line 360
- `const chipFor = (kind: MarkKind | "ink", text: string)` — const, line 361
- `const base: Mark =` — const, line 362
- `const open = openNote.current` — const, line 367
- `const beside = recognition.kind === "note" ? passageBeside(body, box) : null` — const, line 368
- `const at = notePlace(body, open.box)` — const, line 372
- `const grownBox = open.box` — const, line 373
- `const plainInk = (why: string)` — const, line 378
- `const inkId = h.mintId("ink")` — const, line 379
- `const range = wordsInLoop(body, points)` — const, line 386
- `const selection = body.ownerDocument.getSelection()` — const, line 391
- `const y = recognition.lineY ?? (box.y0 + box.y1) / 2` — const, line 399
- `const range = rangeBetween(body,` — const, line 400
- `const kind = recognition.kind` — const, line 405
- `const mark: Mark =` — const, line 406
- `const spanned = passagesSpanned(body, box)` — const, line 412
- `const mark: Mark =` — const, line 417
- `const nodes: ReaderRawSelectionNode[] = spanned.flatMap((element)` — const, line 420
- `const at = notePlace(body, box)` — const, line 430
- `const mark: Mark =` — const, line 431
- `const polls = useRef(new Map<string, ()` — const, line 448
- `const jobs = useRef(new Map<string, string>())` — const, line 450
- `const gone = (markId: string)` — const, line 451
- `const readNote = useCallback(async (markId: string, inkId: string)` — const, line 452
- `const h = hostRef.current` — const, line 453
- `const apply = (job: InkTranscribeJobDto): boolean` — const, line 462
- `const note = mark.note` — const, line 466
- `const words = job.result.latexMd` — const, line 468
- `const nothing = job.result.confidenceLabel === "nothing_read"` — const, line 469
- `const code = job.error?.code ?? job.status` — const, line 473
- `const refusal = inkRefusal(code)` — const, line 474
- `const first = await h.api.inkTranscribe(` — const, line 483
- `const jobId = first.jobId` — const, line 490
- `const remove = h.poller.register<InkTranscribeJobDto>(` — const, line 492
- `const done = apply(job)` — const, line 497
- `const code = error && typeof error === "object" && "code" in error ? String((error as` — const, line 512
- `const stopReading = useCallback((markId: string)` — const, line 519
- `const jobId = jobs.current.get(markId)` — const, line 522
- `const open = openNote.current` — const, line 532
- `const mark = marksRef.current.find((each)` — const, line 535
- `const kept: Mark =` — const, line 537
- `const nodes: ReaderRawSelectionNode[] = [` — const, line 539
- `const onKey = (event: KeyboardEvent)` — const, line 546
- `const target = event.target as Element | null` — const, line 548
- `const doc = body.ownerDocument` — const, line 552
- `const eraseStrokes = useCallback((mark: Mark, strokeIds: string[])` — const, line 562
- `const strokes = current.strokes.filter((stroke)` — const, line 565
- `const dropFromOpenNote = useCallback((mark: Mark, strokeIds: string[])` — const, line 571
- `const open = openNote.current` — const, line 572
- `const strokes = open.strokes` — const, line 581
- `const box = open.box` — const, line 582
- `const undo = useCallback((mark: Mark)` — const, line 586
- `const open = openNote.current` — const, line 591
- `const keepNote = useCallback((mark: Mark, text: string)` — const, line 604
- `const words = text.trim()` — const, line 605
- `let live = true` — let, line 621
- `const h = hostRef.current` — const, line 622
- `const known = new Map<string, ListedAnnotation>()` — const, line 626
- `const id = row?.annotation?.id` — const, line 628
- `const restored: Mark[] = []` — const, line 631
- `const strokes: InkStroke[] = owner.strokes.map((stroke)` — const, line 634
- `const box = boxOf(strokes.flatMap((stroke)` — const, line 635
- `const annotation = known.get(owner.ownerId)` — const, line 640
- `const saved = restoreMark(body, surface, owner.ownerId, owner.strokes.map((stroke)` — const, line 642
- `const mark: Mark =` — const, line 644
- `const at = notePlace(body, mark.box)` — const, line 646
- `const reading = owner.transcription` — const, line 647
- `const asPointer = (event: PointerEvent): PointerLike` — const, line 662
- `const erased = new Set<string>()` — const, line 663
- `const onDown = (event: PointerEvent)` — const, line 664
- `const target = event.target as Element | null` — const, line 667
- `const outcome = input.down(asPointer(event), hostRef.current.on)` — const, line 669
- `const onMove = (event: PointerEvent)` — const, line 680
- `const samples = input.move(asPointer(event))` — const, line 686
- `const onUp = (event: PointerEvent)` — const, line 694
- `const stroke = input.up(asPointer(event))` — const, line 695
- `const onCancel = ()` — const, line 700
- `const erase = (samples: Sample[])` — const, line 704
- `const at = toLocal(body, sample.x, sample.y)` — const, line 706
- `const hit = mark.strokes.filter((stroke)` — const, line 709
- `const lassoShown = marks.some((mark)` — const, line 742
- `const layer: ReactNode = ( <> <div className="desk-pen-marks" aria-hidden="true" style=` — const, line 756
- `function Chip(` — function, line 797
- `const ref = useRef<HTMLDivElement | null>(null)` — const, line 798
- `const width = ref.current?.offsetWidth ?? 0` — const, line 801
- `const left = Math.max(body.scrollLeft, Math.min(x, body.clientWidth + body.scrollLeft - width))` — const, line 802
- `const top = left < x ? Math.max(y, below) : y` — const, line 804
- `function NoteBox(` — function, line 810
- `const note = mark.note!` — const, line 811
- `const dirtyRef = useRef(dirty)` — const, line 816
- `const offered = dirty && note.source === "reading" && note.text && note.text !== text ? note.text : null` — const, line 821
- `const keep = (words: string)` — const, line 822
- `const label = note.readingLabel ?? (note.reading === "reading" ? "reading your handwriting…" : mark.state === "saving" ? "keeping your note…" : "handwritten")` — const, line 826

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/windows/SourceWindow|src/screens/desks/windows/SourceWindow.tsx]] — import-or-re-export: `PenLayer`; references `PenLayer`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `InkTranscribeJobDto`, `ReaderRawSelectionNode`
- [[Reference/Desktop/TypeScript/screens/desks/checks/holdContext|src/screens/desks/checks/holdContext.ts]] — import-or-re-export; imports `useCheckReads`
- [[Reference/Desktop/TypeScript/screens/desks/lifecycle|src/screens/desks/lifecycle.tsx]] — import-or-re-export; imports `useWindowLifecycle`, `useWindowPaused`
- [[Reference/Desktop/TypeScript/screens/desks/pen/geometry|src/screens/desks/pen/geometry.ts]] — import-or-re-export; imports `LocalRect`, `distanceToPolyline`, `localRects`, `pageOf`, `passageBeside`, `passages`, `passagesSpanned`, `rangeBetween`, `rangeOfQuote`, `toClient`, `toLocal`, `wordsInLoop`
- [[Reference/Desktop/TypeScript/screens/desks/pen/host|src/screens/desks/pen/host.ts]] — import-or-re-export; imports `PenHost`, `usePenHost`
- [[Reference/Desktop/TypeScript/screens/desks/pen/inkCache|src/screens/desks/pen/inkCache.ts]] — import-or-re-export; imports `inkRefusal`
- [[Reference/Desktop/TypeScript/screens/desks/pen/input|src/screens/desks/pen/input.ts]] — import-or-re-export; imports `PenInput`, `PointerLike`, `Sample`
- [[Reference/Desktop/TypeScript/screens/desks/pen/recognizer|src/screens/desks/pen/recognizer.ts]] — import-or-re-export; imports `Box`, `Point`, `RECOGNIZED_AS`, `RECOGNIZER`, `StrokeKind`, `boxOf`, `recognize`
- [[Reference/Desktop/TypeScript/screens/desks/source/types|src/screens/desks/source/types.ts]] — import-or-re-export; imports `PenSurface`

### Assets, platform, and third-party dependencies

- Local asset: [apps/learnloop-tauri/src/screens/desks/pen/pen.css](../../../../../../../../apps/learnloop-tauri/src/screens/desks/pen/pen.css)
- Imported packages/crates: `react`, `react-dom`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/desks/pen/PenLayer.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/pen/PenLayer.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/desks/pen/PenLayer.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/pen/PenLayer.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
