---
title: "Desktop module · src/screens/desks/pads/PadStackWindow.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.desks.pads.PadStackWindow"
language: "TypeScript"
area: "TypeScript/screens/desks/pads"
source_path: "apps/learnloop-tauri/src/screens/desks/pads/PadStackWindow.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/desks/pads/PadStackWindow.tsx"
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

# `src/screens/desks/pads/PadStackWindow.tsx`

Area: [[Reference/Desktop/TypeScript/screens/desks/pads/_area|TypeScript/screens/desks/pads]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `PadStackWindow` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/desks/pads/PadStackWindow.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/pads/PadStackWindow.tsx) |
| Source lines | 1428 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/desks/pads/_area|TypeScript/screens/desks/pads]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/pads/PadStackWindow|src/screens/desks/pads/PadStackWindow.tsx]]

## Public API

- `export const CARD_MS =` — const, line 82
- `export const FLASH_MS = 1800` — const, line 84
- `export function stackPadIds(stack: PadStackEntryDto[], view: Record<string, unknown> | undefined): string[]` — function, line 109
- `export function tabMeta(state: PadState, today: string): string` — function, line 116
- `export function backLink(block: PadBlockDto, anchors: PadAnchorDto[] = []):` — function, line 128
- `export interface PadStackProps` — interface, line 150
- `export const PadStackWindow = forwardRef<PadStackHandle, PadStackProps>(function PadStackWindow(` — const, line 162
- `export function readSplit(view: Record<string, unknown>, padIds: string[]):` — function, line 1392
- `export function moveDivider(ratios: number[], index: number, dy: number, total = 600): number[]` — function, line 1402

## Internal implementation anchors

- `interface StaleUpstreamEntry` — interface, line 28
- `function blockStaleUpstream(block: PadBlockDto): Array<` — function, line 35
- `const fromBlock = (block as PadBlockDto &` — const, line 36
- `const fromPayload = (block.payload as` — const, line 38
- `const raw = Array.isArray(fromBlock) ? fromBlock : Array.isArray(fromPayload) ? fromPayload : []` — const, line 39
- `function isDistilledVisible(block: PadBlockDto): boolean` — function, line 48
- `const p = (block.payload ??` — const, line 50
- `function hasCompareTableLearnerText(payload: Record<string, unknown> | undefined): boolean` — function, line 55
- `const cols = Array.isArray(payload.columns) ? (payload.columns as Array<` — const, line 57
- `const learnerCols = cols.filter((c)` — const, line 58
- `const targetCols = learnerCols.length > 0 ? learnerCols : ["you"]` — const, line 59
- `const TURN_INTO_WORDS: Record<"text" | "note" | "cell" | "compare_table", string> =` — const, line 70
- `const NO_OPENINGS: string[] = []` — const, line 77
- `const noSubscribe = ()` — const, line 78
- `const noVersion = ()` — const, line 79
- `const GRADE_KEY = "learnloop.desks.tabGrade"` — const, line 85
- `function readGrade(): TabGrade` — function, line 87
- `const stored = window.localStorage.getItem(GRADE_KEY)` — const, line 89
- `function shortDate(iso: string | null | undefined): string` — function, line 96
- `const date = new Date(iso.length === 10 ? `$` — const, line 98
- `function clock(seconds: number): string` — function, line 102
- `const s = Math.max(0, Math.floor(seconds))` — const, line 103
- `const own = stack.filter((entry): entry is Extract<PadStackEntryDto,` — const, line 110
- `const added = Array.isArray(view?.addedPads) ? (view?.addedPads as unknown[]).filter((id): id is string` — const, line 111
- `const pad = state.pad` — const, line 117
- `const when = new Date(pad.updatedAt)` — const, line 119
- `const updated = Number.isNaN(when.getTime()) ? pad.updatedAt.slice(0, 10) : localDay(when)` — const, line 120
- `const p = block.payload as Record<string, unknown>` — const, line 129
- `const link = anchors.find((anchor)` — const, line 131
- `const sourceId = typeof p.source_id === "string" ? p.source_id : link?.sourceId ?? null` — const, line 132
- `const title = typeof p.source_title === "string" ? p.source_title : "the source"` — const, line 133
- `const extractionId = typeof p.extraction_id === "string" ? p.extraction_id : null` — const, line 134
- `const spanId = typeof p.span_id === "string" ? p.span_id : null` — const, line 135
- `const t = typeof p.t === "number" ? p.t : typeof link?.t === "number" ? link.t : undefined` — const, line 136
- `interface Card` — interface, line 141
- `const host = usePadsHost()` — const, line 163
- `const PadStackBody = forwardRef<PadStackHandle, PadStackProps &` — const, line 168
- `const paused = useWindowPaused()` — const, line 171
- `const pausedRef = useRef(paused)` — const, line 172
- `const lessons = host.lessons ?? null` — const, line 176
- `const lessonsVersion = useSyncExternalStore(lessons?.desk.subscribe ?? noSubscribe, lessons?.desk.getVersion ?? noVersion)` — const, line 177
- `const openings = lessons ? lessons.desk.openingsFor(windowId) : NO_OPENINGS` — const, line 178
- `const openingsKey = openings.join("|")` — const, line 179
- `const padIds = useMemo(()` — const, line 181
- `const showTabs = padIds.length > 1` — const, line 182
- `const lessonId = lessonOfKey(padId)` — const, line 190
- `const additions = lessonId ? lessons?.desk.additionsFor(lessonId) : null` — const, line 191
- `const pads = padIds.map((padId)` — const, line 196
- `const today = host.today()` — const, line 197
- `const pen = usePenHost()` — const, line 199
- `const hostsProblem = (state: PadState): boolean` — const, line 205
- `const sessionId = state.pad.kind === "problem" ? state.pad.workbenchSessionId : null` — const, line 206
- `const handed = sessionId && host.problems ? problemOf(sessionId) : null` — const, line 207
- `const problemInk = (state: PadState, padId: string): ProblemInk` — const, line 210
- `const lines = state.blocks.filter((block)` — const, line 211
- `const text = block.bodyMd.trim()` — const, line 214
- `const block = lines.find((each)` — const, line 219
- `const inkPads = pads.filter((state)` — const, line 228
- `const padKey = padIds.join("|")` — const, line 234
- `const scrollerRef = useRef<HTMLDivElement | null>(null)` — const, line 238
- `const rootRef = useRef<HTMLDivElement | null>(null)` — const, line 239
- `const tabEls = useRef(new Map<string, HTMLElement>())` — const, line 240
- `const paperEls = useRef(new Map<string, HTMLElement>())` — const, line 241
- `const blockEls = useRef(new Map<string, HTMLElement>())` — const, line 242
- `const editorRef = useRef<HTMLDivElement | null>(null)` — const, line 248
- `const frame = editorRef.current` — const, line 250
- `const cardTimer = useRef<ReturnType<typeof setTimeout> | null>(null)` — const, line 254
- `const menuOpening = useRef(0)` — const, line 256
- `const info = infoProp ?? infoOwn` — const, line 260
- `const setInfo = (next: boolean | ((now: boolean)` — const, line 261
- `const value = typeof next === "function" ? next(info) : next` — const, line 262
- `const hovered = useRef<` — const, line 268
- `const split = readSplit(view, padIds)` — const, line 269
- `const muted = Array.isArray(view.mutedPads) ? (view.mutedPads as string[]) : []` — const, line 271
- `const changeViewMode = (mode: "working" | "distilled")` — const, line 278
- `const geometry = useCallback((): PadGeometry[]` — const, line 288
- `const scroller = scrollerRef.current` — const, line 289
- `const base = scroller.getBoundingClientRect().top - scroller.scrollTop` — const, line 291
- `const tab = tabEls.current.get(padId)` — const, line 293
- `const paper = paperEls.current.get(padId)` — const, line 294
- `const paperTop = paper ? paper.getBoundingClientRect().top - base : 0` — const, line 296
- `const height = paper?.offsetHeight ?? 0` — const, line 297
- `const layoutTabs = useCallback(()` — const, line 302
- `const scroller = scrollerRef.current` — const, line 303
- `const geo = geometry()` — const, line 305
- `const top = scroller.scrollTop` — const, line 306
- `const h = scroller.clientHeight` — const, line 307
- `const now = activePad(geo, top, h, scroller.scrollHeight)` — const, line 308
- `const open = fractionalOpen(geo, top, h, scroller.scrollHeight)` — const, line 309
- `const tab = tabEls.current.get(padId)` — const, line 311
- `const paper = paperEls.current.get(padId)` — const, line 312
- `const m = mergeAmount(i, geo, top, h)` — const, line 313
- `const margin = tabMargin(grade, i, open)` — const, line 314
- `const merge = m.toFixed(3)` — const, line 316
- `const scroller = scrollerRef.current` — const, line 334
- `let frame = 0` — let, line 336
- `const onScroll = ()` — const, line 337
- `const observer = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(()` — const, line 345
- `const scrollToPad = useCallback((index: number)` — const, line 354
- `const scroller = scrollerRef.current` — const, line 355
- `const target = scrollTargetFor(index, geometry())` — const, line 357
- `const ownLessons = stack.filter((entry)` — const, line 364
- `const key = lessons.desk.takeReveal(windowId, padIds)` — const, line 372
- `const proposalsFor = useCallback((padId: string)` — const, line 377
- `const ask = ()` — const, line 379
- `const loadedKey = pads.map((pad)` — const, line 388
- `const write = useCallback((padId: string, ops: Parameters<typeof store.commitPad>[1]): boolean` — const, line 397
- `const refused = store.commitPad(padId, ops)` — const, line 401
- `const writeCell = useCallback(async (padId: string, blockId: string, rowId: string, colId: string, bodyMd: string, expectedBodyMd: string): Promise<CellSaveOutcome>` — const, line 415
- `const stored = (): string` — const, line 417
- `const block = store.pads[padId]?.blocks.find((each)` — const, line 418
- `const rows = ((block?.payload ??` — const, line 419
- `const versionId = host.mintId("ver")` — const, line 423
- `const refused = store.commitPad(padId, [` — const, line 424
- `const receipt = store.takeCellReceipt(versionId)` — const, line 431
- `const insertAfter = useCallback((padId: string, after: string | null, block:` — const, line 438
- `const state = store.pads[padId]` — const, line 439
- `const blockId = host.mintId("blk")` — const, line 441
- `const p = block.payload ??` — const, line 443
- `const link = block.kind === "source_piece" && typeof p.extraction_id === "string" && typeof p.span_id === "string" ? [` — const, line 444
- `const ok = write(padId, [` — const, line 447
- `const commitEdit = useCallback((next?:` — const, line 455
- `const current = next ?? editing` — const, line 456
- `const block = store.pads[current.padId]?.blocks.find((each)` — const, line 458
- `const openEditor = (padId: string, block: PadBlockDto)` — const, line 466
- `const kind = block.kind as string` — const, line 468
- `const writeWhole = useCallback(async (padId: string, blockId: string, build: (block: PadBlockDto)` — const, line 482
- `const attempt = (): PadOpRefusal | null` — const, line 483
- `const block = store.pads[padId]?.blocks.find((each)` — const, line 484
- `let refused = attempt()` — let, line 488
- `const toggleFoldBlock = useCallback((padId: string, block: PadBlockDto)` — const, line 496
- `const p = (block.payload ??` — const, line 497
- `const nextFolded = !Boolean(p.folded)` — const, line 498
- `const summary = typeof p.fold_summary === "string" && p.fold_summary.trim() ? p.fold_summary : (firstLine(block.bodyMd).slice(0, 80) || (block.kind === "cell" ? "Code cell" : "Folded note"))` — const, line 499
- `const acknowledgeUpstream = useCallback((padId: string, block: PadBlockDto, staleItems: Array<` — const, line 511
- `const p = (current.payload ??` — const, line 515
- `const acked: Record<string, string> =` — const, line 516
- `const state = store.pads[padId]` — const, line 517
- `const upstream = state?.blocks.find((b)` — const, line 519
- `const runTurnInto = useCallback((padId: string, block: PadBlockDto, targetKind: string)` — const, line 532
- `const targetPadId = editing?.padId ?? hovered.current?.padId` — const, line 550
- `const targetBlockId = editing?.blockId ?? hovered.current?.blockId` — const, line 551
- `const target = store.pads[targetPadId]?.blocks.find((b)` — const, line 553
- `const editableNeighbour = (padId: string, blockId: string, direction: -1 | 1): PadBlockDto | null` — const, line 563
- `const blocks = store.pads[padId]?.blocks ?? []` — const, line 564
- `const index = blocks.findIndex((each)` — const, line 565
- `const onEditorKey = (event: React.KeyboardEvent<HTMLTextAreaElement>, info:` — const, line 572
- `const textarea = event.currentTarget` — const, line 574
- `const block = store.pads[editing.padId]?.blocks.find((each)` — const, line 586
- `const fresh = editing.original === ""` — const, line 587
- `const block = store.pads[editing.padId]?.blocks.find((each)` — const, line 593
- `const previous = editableNeighbour(editing.padId, editing.blockId, -1)` — const, line 594
- `const neighbour = editableNeighbour(editing.padId, editing.blockId, event.key === "ArrowUp" ? -1 : 1)` — const, line 599
- `const scheduleCard = (next: Card | null)` — const, line 608
- `const cardFor = (padId: string, blockId: string, kind: Card["kind"], mark: HTMLElement)` — const, line 613
- `const scroller = rootRef.current` — const, line 614
- `const box = mark.getBoundingClientRect()` — const, line 616
- `const frame = scroller.getBoundingClientRect()` — const, line 617
- `const below = box.bottom - frame.top + 6` — const, line 618
- `const above = below + 180 > frame.height` — const, line 619
- `const shownProposal = useRef<` — const, line 627
- `const open = card ? (proposals[card.padId] ?? []).find((each)` — const, line 629
- `const was = shownProposal.current` — const, line 630
- `const labelProposal = (proposal: PadProposalDto, label: "opened" | "not_this" | "dismiss" | "ignored")` — const, line 639
- `const lastPad = padIds.length - 1` — const, line 647
- `const impl = useRef<PadStackHandle | null>(null)` — const, line 648
- `const next = paneFocus + direction` — const, line 659
- `const next = active + direction` — const, line 664
- `const padId = host.mintId("pad")` — const, line 670
- `const byHand = Boolean(pen?.on)` — const, line 672
- `const name = byHand ? "Pad · ✎ by hand" : `Pad · $` — const, line 673
- `const padId = padIds[split ? split.pads[paneFocus] ? padIds.indexOf(split.pads[paneFocus]) : active : active]` — const, line 679
- `const state = padId ? store.pads[padId] : null` — const, line 680
- `const at = hovered.current` — const, line 688
- `const index = padIds.indexOf(padId)` — const, line 695
- `const targetPadId = editing?.padId ?? hovered.current?.padId ?? padIds[active]` — const, line 699
- `const targetBlockId = editing?.blockId ?? hovered.current?.blockId` — const, line 700
- `const blocks = store.pads[targetPadId]?.blocks ?? []` — const, line 702
- `const target = targetBlockId ? blocks.find((b)` — const, line 703
- `const padId = request.lessonId ? lessons?.desk.additionsFor(request.lessonId) ?? `lesson:$` — const, line 717
- `const block = blockId ? store.pads[padId]?.blocks.find((each)` — const, line 723
- `const proxy = useMemo<PadStackHandle>(()` — const, line 729
- `const figureVersion = useSyncExternalStore(host.figures.subscribe, host.figures.getVersion)` — const, line 747
- `const element = blockEls.current.get(event.detail.blockId)` — const, line 760
- `const blockId = event.detail.blockId` — const, line 762
- `const renderBlock = (state: PadState, block: PadBlockDto): ReactNode` — const, line 769
- `const padId = state.pad.padId` — const, line 770
- `const blockKind = block.kind as string` — const, line 771
- `const payload = (block.payload ??` — const, line 772
- `const isEditing = editing?.blockId === block.blockId` — const, line 773
- `const proposal = muted.includes(padId) ? null : (proposals[padId] ?? []).find((each)` — const, line 774
- `const editable = EDITABLE_KINDS.has(block.kind) && blockKind !== "sketch" && blockKind !== "cell" && blockKind !== "compare_table" && blockKind !== "spoken" && blockKind !== "synced_ref"` — const, line 775
- `const submission = block.submissions.find((each)` — const, line 776
- `const staleItems = blockStaleUpstream(block)` — const, line 777
- `const isFoldable = (blockKind === "cell" || blockKind === "text" || blockKind === "note") && !isEditing` — const, line 778
- `const isFolded = isFoldable && Boolean(payload.folded)` — const, line 779
- `const foldSummary = typeof payload.fold_summary === "string" && payload.fold_summary.trim() ? payload.fold_summary : firstLine(block.bodyMd)` — const, line 780
- `const syncPeerCount = typeof payload.sync_peer_count === "number" ? payload.sync_peer_count : 0` — const, line 783
- `const isSynced = blockKind === "synced_ref" || syncPeerCount > 1` — const, line 784
- `let gutter: ReactNode = null` — let, line 785
- `let body: ReactNode` — let, line 786
- `const markEnter = (kind: Card["kind"])` — const, line 787
- `const markLeave = ()` — const, line 788
- `const markTap = (kind: Card["kind"])` — const, line 789
- `const markEl = event.currentTarget` — const, line 792
- `const next = cardFor(padId, block.blockId, kind, markEl)` — const, line 793
- `const mark = (kind: Card["kind"], glyph: string, className: string)` — const, line 797
- `const link = backLink(block, state.anchors)` — const, line 803
- `const ctPayload = payload as unknown as CompareTablePayload` — const, line 854
- `const to = String((block.payload as Record<string, unknown>).lifted_to_pad_id ?? "")` — const, line 894
- `const title = store.pads[to] ? padName(store.pads[to]?.pad) : "its own pad"` — const, line 895
- `const question = block.kind === "text" && block.provenance === "learner" && block.bodyMd.trim().endsWith("?")` — const, line 948
- `const emits = isLearnersWords(block) || blockKind === "spoken" || (blockKind === "compare_table" && hasCompareTableLearnerText(payload))` — const, line 949
- `const canTurnInto = !isEditing && (blockKind === "text" || blockKind === "note" || blockKind === "cell" || blockKind === "spoken")` — const, line 952
- `const newPadId = host.mintId("pad")` — const, line 1056
- `const newBlockId = host.mintId("blk")` — const, line 1057
- `const title = firstLine(block.bodyMd).slice(0, 48) || "lifted"` — const, line 1058
- `const writeUnderLesson = (lessonId: string, block: Parameters<typeof insertAfter>[2] =` — const, line 1072
- `let padId = lessons.desk.additionsFor(lessonId)` — let, line 1074
- `const summary = lessons.desk.summary(lessonId)` — const, line 1086
- `const topic = summary?.held ? null : summary?.title` — const, line 1087
- `const state = store.pads[padId]` — const, line 1091
- `const renderLesson = (key: string, index: number, minHeight: number): ReactNode` — const, line 1095
- `const lessonId = lessonOfKey(key)` — const, line 1096
- `const entry = lessons?.desk.entryFor(key) ?? null` — const, line 1097
- `const additionsId = lessonId ? lessons?.desk.additionsFor(lessonId) ?? null : null` — const, line 1098
- `const additions = additionsId ? store.pads[additionsId] ?? null : null` — const, line 1099
- `const renderPaper = (state: PadState | null, padId: string, index: number, minHeight: number): ReactNode` — const, line 1128
- `const failure = store.padFailure(padId)` — const, line 1131
- `const days: Array<` — const, line 1134
- `const day = state.pad.kind === "running" ? block.day ?? block.createdAt.slice(0, 10) : null` — const, line 1137
- `const last = days[days.length - 1]` — const, line 1138
- `const byHand = state.pad.kind === "ink"` — const, line 1142
- `const look = inkView[padId] ??` — const, line 1143
- `const newLine = ()` — const, line 1144
- `const tabLabel = (state: PadState | null, padId: string, index: number): ReactNode` — const, line 1188
- `const lessonId = lessonOfKey(padId)` — const, line 1191
- `const summary = lessonId ? lessons?.desk.summary(lessonId) ?? null : null` — const, line 1192
- `const title = padName(state?.pad)` — const, line 1211
- `const first = state ? plainLine(state.blocks.find((block)` — const, line 1212
- `const minHeight = paperMinHeight(viewport, showTabs ? padIds.length : 0)` — const, line 1233
- `const learnerWords = pads.some((state)` — const, line 1234
- `const cardBlock = card ? store.pads[card.padId]?.blocks.find((block)` — const, line 1235
- `const cardProposal = card ? (proposals[card.padId] ?? []).find((each)` — const, line 1236
- `const state = store.pads[padId] ?? null` — const, line 1270
- `const link = backLink(cardBlock, store.pads[card.padId]?.anchors ?? [])` — const, line 1298
- `const target = cardProposal.target as` — const, line 1321
- `const extractionId = target.content?.extraction_id ?? target.content?.extractionId` — const, line 1322
- `function padContext(padId: string, block: PadBlockDto, anchors: Array<` — function, line 1378
- `const p = block.payload as Record<string, unknown>` — const, line 1379
- `const own = anchors.find((anchor)` — const, line 1380
- `const anchor = own ?` — const, line 1381
- `function setRef(map: Map<string, HTMLElement>, key: string, node: HTMLElement | null)` — function, line 1386
- `const raw = view.split as` — const, line 1393
- `const pads = (raw.pads as unknown[]).filter((id): id is string` — const, line 1395
- `const ratios = Array.isArray(raw.ratios) && raw.ratios.length === pads.length ? (raw.ratios as number[]).map((r)` — const, line 1397
- `const sum = ratios.reduce((a, b)` — const, line 1403
- `const px = ratios.map((r)` — const, line 1404
- `const min = 60` — const, line 1405
- `const move = Math.max(min - px[index], Math.min(px[index + 1] - min, dy))` — const, line 1406
- `function Divider(` — function, line 1412
- `const start = useRef<number | null>(null)` — const, line 1413

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/fixtures/desks/harness|src/fixtures/desks/harness.tsx]] — import-or-re-export: `PadStackWindow`; references `PadStackWindow`
- [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] — import-or-re-export: `PadStackWindow`; references `PadStackWindow`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `PadAnchorDto`, `PadBlockDto`, `PadProposalDto`, `PadStackEntryDto`
- [[Reference/Desktop/TypeScript/render/LiveMarkdownEditor|src/render/LiveMarkdownEditor.tsx]] — import-or-re-export; imports `LiveMarkdownEditor`
- [[Reference/Desktop/TypeScript/render/MarkdownMath|src/render/MarkdownMath.tsx]] — import-or-re-export; imports `MarkdownMath`
- [[Reference/Desktop/TypeScript/screens/desks/fitMath|src/screens/desks/fitMath.tsx]] — import-or-re-export; imports `FitMath`
- [[Reference/Desktop/TypeScript/screens/desks/lesson/LessonPaper|src/screens/desks/lesson/LessonPaper.tsx]] — import-or-re-export; imports `LessonPaper`
- [[Reference/Desktop/TypeScript/screens/desks/lesson/model|src/screens/desks/lesson/model.ts]] — import-or-re-export; imports `isLessonItem`, `lessonOfKey`, `lessonTabMeta`, `lessonTabTitle`, `stackItemKeys`
- [[Reference/Desktop/TypeScript/screens/desks/lifecycle|src/screens/desks/lifecycle.tsx]] — import-or-re-export; imports `useHubListener`, `useScopeClaim`, `useWindowPaused`
- [[Reference/Desktop/TypeScript/screens/desks/notebook/PadCell|src/screens/desks/notebook/PadCell.tsx]] — import-or-re-export; imports `PadCell`
- [[Reference/Desktop/TypeScript/screens/desks/pads/CompareTableBlock|src/screens/desks/pads/CompareTableBlock.tsx]] — import-or-re-export; imports `CellSaveOutcome`, `CompareTableBlock`, `CompareTablePayload`
- [[Reference/Desktop/TypeScript/screens/desks/pads/PadOverlays|src/screens/desks/pads/PadOverlays.tsx]] — import-or-re-export; imports `ArrangeOverlay`, `MenuRequest`, `PadMenu`, `SubmitSheet`
- [[Reference/Desktop/TypeScript/screens/desks/pads/SketchCanvas|src/screens/desks/pads/SketchCanvas.tsx]] — import-or-re-export; imports `SketchCanvas`
- [[Reference/Desktop/TypeScript/screens/desks/pads/SpokenBlock|src/screens/desks/pads/SpokenBlock.tsx]] — import-or-re-export; imports `SpokenBlock`
- [[Reference/Desktop/TypeScript/screens/desks/pads/host|src/screens/desks/pads/host.ts]] — import-or-re-export; imports `PadStackHandle`, `PadsHost`, `dayHeading`, `localDay`, `usePadsHost`
- [[Reference/Desktop/TypeScript/screens/desks/pads/model|src/screens/desks/pads/model.ts]] — import-or-re-export; imports `EDITABLE_KINDS`, `PadOpRefusal`, `PadState`, `firstLine`, `isLearnersWords`, `keyAfter`, `padName`, `plainLine`
- [[Reference/Desktop/TypeScript/screens/desks/pads/stickyTabs|src/screens/desks/pads/stickyTabs.ts]] — import-or-re-export; imports `PadGeometry`, `TabGrade`, `activePad`, `fractionalOpen`, `mergeAmount`, `paperMinHeight`, `scrollTargetFor`, `tabMargin`
- [[Reference/Desktop/TypeScript/screens/desks/pen/InkLine|src/screens/desks/pen/InkLine.tsx]] — import-or-re-export; imports `InkBlock`, `InkJot`
- [[Reference/Desktop/TypeScript/screens/desks/pen/host|src/screens/desks/pen/host.ts]] — import-or-re-export; imports `usePenHost`
- [[Reference/Desktop/TypeScript/screens/desks/problem/ProblemPad|src/screens/desks/problem/ProblemPad.tsx]] — import-or-re-export; imports `ProblemInk`, `ProblemPad`
- [[Reference/Desktop/TypeScript/screens/desks/problem/problemPads|src/screens/desks/problem/problemPads.ts]] — import-or-re-export; imports `problemOf`, `problemsVersion`, `subscribeProblems`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/desks/pen/inkPad.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/pen/inkPad.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/desks/pads/PadStackWindow.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/pads/PadStackWindow.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/desks/lesson/lessonWindows.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/lesson/lessonWindows.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/desks/DeskShell.menu.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/DeskShell.menu.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/desks/pads/PadStackWindow.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/pads/PadStackWindow.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
