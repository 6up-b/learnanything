---
title: "Desktop module · src/screens/desks/source/ScopedSource.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.desks.source.ScopedSource"
language: "TypeScript"
area: "TypeScript/screens/desks/source"
source_path: "apps/learnloop-tauri/src/screens/desks/source/ScopedSource.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/desks/source/ScopedSource.tsx"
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

# `src/screens/desks/source/ScopedSource.tsx`

Area: [[Reference/Desktop/TypeScript/screens/desks/source/_area|TypeScript/screens/desks/source]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `ScopedSource` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/desks/source/ScopedSource.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/source/ScopedSource.tsx) |
| Source lines | 5085 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/desks/source/_area|TypeScript/screens/desks/source]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]] → [[Reference/Desktop/TypeScript/screens/desks/source/ScopedSource|src/screens/desks/source/ScopedSource.tsx]]

## Public API

- `export const READER_MODE_OPTIONS = [` — const, line 118
- `export const CHECK_REFRESH_FAILED_WORDS = "couldn't read this book again after your check"` — const, line 144
- `export const SIDE_PATH_COPY =` — const, line 206
- `export interface SourceFlowProps` — interface, line 228
- `export function ScopedSource(` — function, line 257

## Internal implementation anchors

- `function sameBlocks(a: ReaderRenderViewDto, b: ReaderRenderViewDto): boolean` — function, line 113
- `const NO_SECTIONS: never[] = []` — const, line 117
- `const TAG_ACTIONS: Array<` — const, line 127
- `const WHOLE_BLOCK_QUOTE = "(whole block)"` — const, line 134
- `type ReaderRailTab = "guide" | "ask" | "notes"` — type, line 135
- `const HEALTH_COLOR: Record<string, "green" | "amber" | "pink" | "slate"> =` — const, line 136
- `const FIGURE_PAGE_NOT_OPENED = "That page couldn't be opened."` — const, line 145
- `type OpenOutcome = "opened" | "preparing" | "not_opened"` — type, line 147
- `interface OfferedPress` — interface, line 150
- `const OFFER_OUTCOME: Record<FigureRequestOutcome, ExplorableOutcome> =` — const, line 160
- `const BADGED_HEALTH = new Set(["suspect", "failed"])` — const, line 165
- `interface RemovedAnnotation` — interface, line 168
- `const UNDO_REMOVE_MS = 10_000` — const, line 177
- `interface SelectionHighlight` — interface, line 179
- `function newKey(): string` — function, line 185
- `function identityOf(view: Pick<ReaderRenderViewDto, "sourceId" | "revisionId" | "extractionId">): SourceIdentity` — function, line 193
- `function sectionIdentity(section:` — function, line 197
- `function RailScope(` — function, line 201
- `const lifecycle = useWindowLifecycle()` — const, line 202
- `const mainPaneOwnsCueKey = (event: KeyboardEvent): boolean` — const, line 212
- `interface IntentPane` — interface, line 216
- `const hub = useListenerHub()` — const, line 293
- `const windowPaused = useWindowPaused()` — const, line 295
- `const contractQuery = useCachedQuery(["reader_prompt_contract"], ()` — const, line 299
- `const contract: ReaderPromptContractDto | null = contractQuery.data ?? null` — const, line 303
- `const offline = false` — const, line 309
- `const libraryQuery = useCachedQuery(["get_source_library"], ()` — const, line 314
- `const sidecarDown = libraryQuery.data === undefined && libraryQuery.error !== null` — const, line 315
- `const library: SourceLibraryCard[] | null = libraryQuery.data?.sources ?? (sidecarDown ? [] : null)` — const, line 316
- `const openingRef = useRef<string | null>(null)` — const, line 322
- `const savingHighlightNote = useRef(false)` — const, line 334
- `const hostedRailTab = useRef<"guide" | "notes" | null>(windowed?.railHost?.tab ?? null)` — const, line 341
- `const askPanelOn = algoConfig().ask !== null` — const, line 352
- `const storedStyle = useStoredHelpStyle()` — const, line 353
- `const answerMode: ReaderAnswerMode = askPanelOn ? STYLE_ANSWER_MODE[storedStyle] : answerModeChosen` — const, line 354
- `const pdfViewRequestRef = useRef(0)` — const, line 376
- `const pdfCheckPanelId = useId()` — const, line 379
- `const sourceEpochRef = useRef(0)` — const, line 402
- `const railCollapsed = false` — const, line 409
- `const bodyRef = useRef<HTMLDivElement | null>(null)` — const, line 410
- `const railRef = useRef<HTMLDivElement | null>(null)` — const, line 411
- `const paneRef = useRef<PdfReaderPaneHandle | null>(null)` — const, line 412
- `const watchRef = useRef<WatchPanelHandle | null>(null)` — const, line 413
- `const askComposerRef = useRef<HTMLTextAreaElement | null>(null)` — const, line 414
- `const modeSaveVersionRef = useRef(0)` — const, line 415
- `const answerModeSaveVersionRef = useRef(0)` — const, line 416
- `const enabled = contract?.readerEnabled ?? true` — const, line 432
- `const inquiry = contract?.inquiryEnabled === true` — const, line 435
- `const muted = inquiry && mode === "skim"` — const, line 438
- `const intentContract = inquiry && !offline ? contract?.intent ?? null : null` — const, line 441
- `const activeReadingOn = inquiry && !offline && Boolean(contract?.activeReading)` — const, line 442
- `const openFigureSource = useRef<((extractionId: string, spanId: string)` — const, line 446
- `const figureOpenSource = useCallback((extractionId: string, spanId: string)` — const, line 447
- `const figuresCtl = useFigures(` — const, line 448
- `const figureOffersOn = Boolean(contract?.figures?.offers) && !offline` — const, line 454
- `const showMeOn = Boolean(contract?.figures?.showMe) && !offline` — const, line 458
- `const waitingOfferRef = useRef<OfferedPress | null>(null)` — const, line 464
- `const lapseOffered = useCallback((press: OfferedPress, outcome: ExplorableOutcome)` — const, line 469
- `const press = offeredFigure` — const, line 476
- `const open = render?.extractionId ?? null` — const, line 478
- `const readerTutor = contract?.readerTutor ?? null` — const, line 501
- `const askWorkbenchSessionRef = useRef<string | null>(null)` — const, line 503
- `const askPersonalizedOn = askPersonalized ?? readerTutor?.personalizedDefault ?? true` — const, line 508
- `const askPersonalizedRef = useRef<boolean | null>(null)` — const, line 509
- `const askComposerAnchorRef = useRef<AskAnchor | null>(null)` — const, line 514
- `const blocks: ReaderRenderBlockDto[] = useMemo( ()` — const, line 520
- `const renderBlocksBySpan = useMemo( ()` — const, line 524
- `const visit = useReaderVisit(` — const, line 530
- `const showGuideRail = useCallback(()` — const, line 536
- `const progress = useReadingProgress(` — const, line 539
- `const doseVisitId = useCallback(()` — const, line 556
- `const annotationSourceId = render?.sourceId ?? null` — const, line 561
- `const annotationExtractionId = render?.extractionId ?? null` — const, line 562
- `const refreshAnnotations = useCallback(async ()` — const, line 563
- `const render =` — const, line 565
- `const epoch = sourceEpochRef.current` — const, line 566
- `const result = await cachedSourceRead( render.sourceId, ["reader_source_annotations", render.sourceId, render.extractionId], ()` — const, line 570
- `const rows = (result.annotations as Array<Record<string, unknown>>) ?? []` — const, line 577
- `const version = (r.version as Record<string, unknown>) ??` — const, line 580
- `const segments = (r.segments as Array<Record<string, unknown>>) ?? []` — const, line 581
- `const anchor = (r.anchor as Record<string, unknown>) ??` — const, line 582
- `const annotation = (r.annotation as Record<string, unknown>) ??` — const, line 583
- `const placement = r.placement as ReaderAnnotationPlacementDto | undefined` — const, line 584
- `let page: number | null = null` — let, line 594
- `let bbox: number[] | null = null` — let, line 595
- `const geometry = s.geometryJson ? (JSON.parse(String(s.geometryJson)) as` — const, line 597
- `const openSourceRef = useRef<((card: SourceLibraryCard, jumpSpan?: string, options?:` — const, line 617
- `const openCardRef = useRef<SourceLibraryCard | null>(null)` — const, line 643
- `const openExtractionRef = useRef<string | null>(null)` — const, line 645
- `const reloadGuidePlan = useCallback(async ()` — const, line 647
- `const extractionId = render.extractionId` — const, line 649
- `const plan = await readGuidePlan(render.sourceId, extractionId,` — const, line 651
- `const spanOrder = useMemo( ()` — const, line 664
- `const cueSurface = watch ? "watch" : pdfView && surface === "pdf" && !offline ? "pdf" : render && !watchLoading ? "text" : "none"` — const, line 668
- `const checkMeFromCue = useCallback((request: CueCheckMeRequest, origin: CueRequestOrigin)` — const, line 671
- `const card = openCardRef.current` — const, line 672
- `const wbProps = useMemo<ReaderWorkbenchProps | undefined>(()` — const, line 682
- `const submitted = workbench?.onSubmitted` — const, line 683
- `const trail = besideTrail(returnStackRef.current)` — const, line 688
- `const wbCtl = useReaderWorkbench(` — const, line 693
- `const workOnPad = windowed?.onWorkOnPad ?? null` — const, line 702
- `const active = wbCtl.active` — const, line 704
- `const working = wbCtl.active !== null && !workOnPad` — const, line 713
- `const alsoOn = Boolean(contract?.correspondence?.alsoInBooks) && !offline` — const, line 717
- `const alsoHidden = alsoPrefs ? alsoPrefs.everywhere || Boolean(render && alsoPrefs.sources.includes(render.sourceId)) : Boolean(contract?.correspondence?.hiddenEverywhere) || Boolean(render && (contract?.correspondence?.hiddenSources ?? []).includes(render.so…` — const, line 722
- `const peekCrumbShown = alsoPeek ?? findPeek` — const, line 732
- `const pathRefreshKey = readingPathRefreshKey(` — const, line 747
- `const tryFirstRef = useRef<((spanId: string)` — const, line 761
- `const cueCtl = useReaderCues(` — const, line 762
- `const recapCtl = useReaderRecap(` — const, line 777
- `const sourceLifecycleState = useWindowLifecycle().state` — const, line 793
- `const railOnScreen = windowed ? Boolean(windowed.railHost) && !isPaused(windowed.railHost?.lifecycle.state ?? "hidden") : !isPaused(sourceLifecycleState)` — const, line 794
- `const guideOnScreen = railOnScreen && railTab === "guide"` — const, line 798
- `const recapInWindow = Boolean(windowed) && !guideOnScreen` — const, line 799
- `const recapShown = Boolean(railOnScreen && recapCtl.recap && !recapCtl.collapsed && !muted && railTab === "guide" && !(inquiry && railCollapsed) && !working) || Boolean(recapInWindow && recapCtl.recap && !recapCtl.collapsed && !muted && !working && !isPaused(…` — const, line 800
- `const drainHost = windowed?.drainHost ?? null` — const, line 808
- `const wrapUpForDrain = useRef(false)` — const, line 809
- `const recapSetStatus = useCallback(async (rootId: string, resolution: "open" | "resolved", trigger: "chip" | "undo" = "chip")` — const, line 825
- `const root = history.find((entry)` — const, line 826
- `const recapRevisited = useCallback((rootId: string)` — const, line 839
- `const root = history.find((entry)` — const, line 840
- `const recapRevisit = useCallback(async (rootId: string)` — const, line 843
- `const root = history.find((entry)` — const, line 844
- `const recapOpenInquiry = useCallback((rootId: string, spanId: string)` — const, line 850
- `const renderMark = (cue: ReaderCueDto, markSurface: "text" | "pdf" | "watch")` — const, line 853
- `const cueMarksFor = (markSurface: "pdf" | "watch")` — const, line 873
- `let cancelled = false` — let, line 882
- `const scroller = railRef.current` — const, line 915
- `const clamp = ()` — const, line 917
- `const max = Math.max(0, scroller.scrollHeight - scroller.clientHeight)` — const, line 918
- `const observer = new ResizeObserver(clamp)` — const, line 921
- `const resetSourceState = useCallback(()` — const, line 930
- `const openSource = useCallback( async ( card: SourceLibraryCard, jumpSpan?: string, // jumpReading: the reading jumpSpan was found on (a search hit, a // return)` — const, line 981
- `const handoff = options.handoff ?? null` — const, line 991
- `const view = options.view ?? await cachedSourceRead(card.sourceId, ["reader_render_view", card.sourceId], ()` — const, line 1008
- `const pdfRequest = ++pdfViewRequestRef.current` — const, line 1053
- `const current = ()` — const, line 1054
- `const checkReads = useCheckBookReads()` — const, line 1093
- `const checkReadsSeen = useRef(checkReads)` — const, line 1094
- `const checkRefreshRun = useRef(0)` — const, line 1097
- `const refreshVeiledReads = useCallback(()` — const, line 1098
- `const shown = render` — const, line 1099
- `const run = ++checkRefreshRun.current` — const, line 1101
- `const live = ()` — const, line 1102
- `const reads: Array<Promise<unknown>> = [ cachedSourceRead(shown.sourceId, ["reader_render_view", shown.extractionId], ()` — const, line 1103
- `const original = pdfView` — const, line 1111
- `const resumedRef = useRef(false)` — const, line 1138
- `const trail = initialSource.besideTrail ?? null` — const, line 1142
- `const activeBlock = useMemo(()` — const, line 1159
- `const pdfHighlights: PdfHighlight[] = useMemo(()` — const, line 1168
- `const list: PdfHighlight[] = []` — const, line 1169
- `const base =` — const, line 1172
- `const placed = highlightFromPlacement(base, a.placement)` — const, line 1174
- `const segments = a.segments.flatMap((s)` — const, line 1179
- `const annotatedSpans = useMemo( ()` — const, line 1186
- `const annotationBySpan = useMemo(()` — const, line 1191
- `const map = new Map<string, MarginAnnotation>()` — const, line 1192
- `const before = map.get(spanId)` — const, line 1196
- `const boundaryBlock = useMemo(()` — const, line 1202
- `const revealedPassages = useMemo(()` — const, line 1204
- `const revealed = new Set(revealedSections)` — const, line 1205
- `const map = new Map<string,` — const, line 1206
- `const revealedGuidanceSpans = useMemo(()` — const, line 1215
- `const protection = (pdfView && pdfView.extractionId === render?.extractionId ? pdfView.protection : null) ?? render?.protection ?? null` — const, line 1220
- `const protectedSelection = selectionProtected(protection, selection)` — const, line 1221
- `const protectionMessage = protectedSelection ? protection?.message ?? "This passage is held out of LearnLoop's models." : null` — const, line 1222
- `const askProtected = groundingProtected(protection, askGroundingSpans(inquiry ? parentExchange : null, selection, activeSpan))` — const, line 1226
- `const askProtectionMessage = askProtected ? protection?.message ?? "This passage is held out of LearnLoop's models." : null` — const, line 1227
- `const editCaptureText = useCallback((text: string)` — const, line 1232
- `const resetCaptureText = useCallback(()` — const, line 1235
- `const saveAnnotationEdit = useCallback(async ()` — const, line 1247
- `const reanchorAnnotation = useCallback(async (annotationId: string)` — const, line 1269
- `const result = await api.readerReanchor(` — const, line 1273
- `const manualAnchorToSelection = useCallback(async (annotationId: string)` — const, line 1290
- `const deleteAnnotation = useCallback(async (annotationId: string)` — const, line 1313
- `const target = annotations.find((a)` — const, line 1314
- `const reading = render ?` — const, line 1315
- `const epoch = sourceEpochRef.current` — const, line 1316
- `const undoRemove = useCallback(async ()` — const, line 1331
- `const last = removed` — const, line 1332
- `const epoch = sourceEpochRef.current` — const, line 1338
- `const result = await api.readerRestoreAnnotation(` — const, line 1340
- `const timer = window.setTimeout(()` — const, line 1353
- `const onKey = (event: KeyboardEvent)` — const, line 1359
- `const target = event.target` — const, line 1362
- `const openAnnotationNote = useCallback((annotationId: string)` — const, line 1370
- `const target = annotations.find((a)` — const, line 1371
- `const windowNotesOnRef = useRef(false)` — const, line 1381
- `const windowOpenNote = windowed?.openNote ?? null` — const, line 1383
- `const windowOpenNoteRequest = windowed?.openNoteRequest ?? 0` — const, line 1384
- `const openedNote = useRef<string | null>(null)` — const, line 1385
- `const asked = windowOpenNote ? `$` — const, line 1387
- `const renderBlocksBySpanRef = useRef(renderBlocksBySpan)` — const, line 1401
- `const nodesForRange = useCallback((range: Range): Array<` — const, line 1403
- `const container = bodyRef.current` — const, line 1404
- `const nodes: Array<` — const, line 1406
- `const seen = new Set<string>()` — const, line 1407
- `const spanId = el.dataset.spanId` — const, line 1409
- `let intersects = false` — let, line 1411
- `const sub = document.createRange()` — const, line 1418
- `const quote = sub.toString().replace(/\s+/g, " ").trim()` — const, line 1426
- `const block = renderBlocksBySpanRef.current.get(spanId)` — const, line 1431
- `const collectSelectionNodes = useCallback((): Array<` — const, line 1437
- `const sel = window.getSelection()` — const, line 1438
- `const runIntentRef = useRef<(action: ReaderIntentActionDto, text: string, how: IntentRunHow)` — const, line 1446
- `const cancelIntentRunRef = useRef<(cancel: IntentCancel)` — const, line 1447
- `const selectionSpanIds = useMemo( ()` — const, line 1448
- `const intentBox = useIntentBox(` — const, line 1452
- `const openActiveRail = useCallback(()` — const, line 1466
- `const activeCtl = useActiveReading(` — const, line 1469
- `const libraryCtl = useLibraryAsk(` — const, line 1478
- `const keptCtl = useKeptComparisons(` — const, line 1480
- `const notesCtl = useNoteMarks(` — const, line 1482
- `const windowActive = useWindowLifecycle().state === "active"` — const, line 1488
- `const pdfMarks = (): ReadonlyMap<string, ReactNode> | null` — const, line 1497
- `const cues = cueMarksFor("pdf")` — const, line 1498
- `const merged = new Map<string, ReactNode>(cues ?? [])` — const, line 1500
- `const cue = merged.get(spanId)` — const, line 1502
- `const before = merged.get(spanId)` — const, line 1507
- `const comparing = Boolean(render) && !offline && !working && (libraryCtl.open || libraryCompose !== null)` — const, line 1513
- `const sbsRowRef = useRef<HTMLDivElement | null>(null)` — const, line 1516
- `const comparingRowWidth = useRowWidth(sbsRowRef, comparing)` — const, line 1517
- `const comparingStacked = useComparingStacked(comparing, comparingRowWidth, libraryCtl.byPoint)` — const, line 1518
- `const sbs = useSideBySide(` — const, line 1520
- `const node = bodyRef.current?.querySelector(`[data-span-id="$` — const, line 1528
- `const sectionInView = render && currentGuideSection ? `$` — const, line 1540
- `const onSectionRef = useRef(windowed?.onSection)` — const, line 1541
- `const sbsPanes = sbs.panes && !comparing` — const, line 1551
- `const sbsPanesRef = useRef(false)` — const, line 1552
- `const sbsShownRef = useRef(false)` — const, line 1557
- `const sbsRef = useRef(sbs)` — const, line 1559
- `const sbsEscBusyRef = useRef(false)` — const, line 1562
- `const sbsPaneRef = useRef<HTMLDivElement | null>(null)` — const, line 1564
- `const runSideIntentRef = useRef<(action: ReaderIntentActionDto, text: string, how: IntentRunHow)` — const, line 1569
- `const cancelSideIntentRunRef = useRef<(cancel: IntentCancel)` — const, line 1570
- `const sbsSection = sbs.section && sbs.target && sbs.section.sectionId === sbs.target.sectionId ? sbs.section : null` — const, line 1571
- `type BesideRun = |` — type, line 1586
- `const besideSeq = useRef(0)` — const, line 1595
- `const besideRunRef = useRef<(run: BesideRun)` — const, line 1598
- `const besideDroppedRef = useRef<(run: BesideRun)` — const, line 1599
- `const openBesideRef = useRef<(hit:` — const, line 1600
- `const snapshotBesideRef = useRef<(spanId: string)` — const, line 1607
- `const shown = sbsRef.current.target` — const, line 1609
- `const takeBesideBook = useCallback((book: SourceIdentity, spanId: string, run: BesideRun)` — const, line 1613
- `const id = ++besideSeq.current` — const, line 1615
- `const sideExtractionRef = useRef<string | null>(null)` — const, line 1627
- `const checkMeFromSideCue = useCallback((request: CueCheckMeRequest, origin: CueRequestOrigin)` — const, line 1628
- `const side = useSidePane(` — const, line 1633
- `const besideRanRef = useRef(0)` — const, line 1662
- `const handoff = besideHandoff` — const, line 1664
- `const card = openCardRef.current` — const, line 1679
- `const trail = besideTrail(returnStackRef.current)` — const, line 1681
- `const work = handoff.run` — const, line 1690
- `const openComposer = useCallback((anchor: AskAnchor | null)` — const, line 1704
- `const startSbsResize = (event: ReactPointerEvent<HTMLDivElement>)` — const, line 1722
- `const row = sbsRowRef.current` — const, line 1723
- `const rect = row.getBoundingClientRect()` — const, line 1726
- `const move = (moved: PointerEvent)` — const, line 1727
- `const offs: Array<()` — const, line 1730
- `const up = ()` — const, line 1731
- `const touchMain = ()` — const, line 1741
- `const touchedRef = useRef(windowed?.onTouched)` — const, line 1746
- `const pairKeyRef = useRef(windowed?.onPairKey)` — const, line 1748
- `const onKey = (event: KeyboardEvent)` — const, line 1756
- `const target = event.target` — const, line 1758
- `const ctl = sbsRef.current` — const, line 1760
- `const open = ctl.panes || ctl.sheet` — const, line 1761
- `const shown = sbsShownRef.current` — const, line 1762
- `const mod = event.ctrlKey || event.metaKey` — const, line 1763
- `const side = sbsPaneRef.current` — const, line 1780
- `const inSide = target instanceof Element && Boolean(target.closest("[data-side-by-side-pane]"))` — const, line 1781
- `const inMain = target instanceof Node && Boolean(bodyRef.current?.contains(target))` — const, line 1787
- `const askLibraryHere = useCallback((query: string, entry: LibraryAskEntry, spanIds: string[], box = false, anchor?: SourceIdentity)` — const, line 1796
- `const identity = anchor ?? identityOf(render)` — const, line 1803
- `const request =` — const, line 1804
- `const closeLibrary = useCallback(()` — const, line 1809
- `const onKey = (event: KeyboardEvent)` — const, line 1816
- `const onMouseUp = useCallback(()` — const, line 1826
- `const sel = window.getSelection()` — const, line 1827
- `const quote = selectionQuote(sel.getRangeAt(0), sel.toString()).replace(/\s+/g, " ").trim()` — const, line 1831
- `const nodes = collectSelectionNodes()` — const, line 1833
- `const domBoxesRef = useRef<number[][]>([])` — const, line 1862
- `const domDragRef = useRef<` — const, line 1863
- `const domPointFromClient = useCallback((clientX: number, clientY: number): [number, number] | null` — const, line 1865
- `const host = bodyRef.current` — const, line 1866
- `const rect = host.getBoundingClientRect()` — const, line 1868
- `const onBodyMouseDown = useCallback( (event: React.MouseEvent)` — const, line 1872
- `const target = event.target as Node` — const, line 1876
- `const point = domPointFromClient(event.clientX, event.clientY)` — const, line 1878
- `const domDrafting = domDraft !== null` — const, line 1890
- `const rectFrom = (drag:` — const, line 1893
- `const onMove = (event: MouseEvent)` — const, line 1899
- `const drag = domDragRef.current` — const, line 1900
- `const point = domPointFromClient(event.clientX, event.clientY)` — const, line 1902
- `const onUp = (event: MouseEvent)` — const, line 1905
- `const drag = domDragRef.current` — const, line 1906
- `const point = domPointFromClient(event.clientX, event.clientY)` — const, line 1910
- `const rect = rectFrom(drag, point)` — const, line 1912
- `const next = [...domBoxesRef.current, rect]` — const, line 1915
- `const offs = [hub.listen("window", "mousemove", onMove), hub.listen("window", "mouseup", onUp)]` — const, line 1921
- `const resolveDomBoxes = useCallback((boxes: number[][]): Array<` — const, line 1928
- `const host = bodyRef.current` — const, line 1929
- `const hostRect = host.getBoundingClientRect()` — const, line 1931
- `const clientBoxes = boxes.map((b)` — const, line 1932
- `const nodes: Array<` — const, line 1938
- `const seen = new Set<string>()` — const, line 1939
- `const spanId = el.dataset.spanId` — const, line 1941
- `const elRect = el.getBoundingClientRect()` — const, line 1943
- `const touches = clientBoxes.some( (b)` — const, line 1944
- `const words: string[] = []` — const, line 1948
- `const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT)` — const, line 1949
- `const text = node as Text` — const, line 1951
- `const wordPattern = /\S+/g` — const, line 1952
- `let match: RegExpExecArray | null` — let, line 1953
- `const range = document.createRange()` — const, line 1955
- `const rects = Array.from(range.getClientRects()).filter((r)` — const, line 1958
- `const cx = (Math.min(...rects.map((r)` — const, line 1960
- `const cy = (Math.min(...rects.map((r)` — const, line 1961
- `const quote = words.join(" ").replace(/\s+/g, " ").trim()` — const, line 1965
- `const commitDomBoxes = useCallback(()` — const, line 1974
- `const boxes = domBoxesRef.current` — const, line 1975
- `const nodes = resolveDomBoxes(boxes)` — const, line 1977
- `const quote = nodes.map((n)` — const, line 1983
- `const commitDomBoxesRef = useRef(commitDomBoxes)` — const, line 1992
- `const clearDomBoxes = ()` — const, line 2000
- `const onKeyDown = (event: KeyboardEvent)` — const, line 2006
- `const onKeyUp = (event: KeyboardEvent)` — const, line 2011
- `const onBlur = ()` — const, line 2017
- `const offs = [ hub.listen("window", "keydown", onKeyDown), hub.listen("window", "keyup", onKeyUp), hub.listen("window", "blur", onBlur), ]` — const, line 2018
- `const openDomTagMenu = useCallback( (request: TagMenuRequest)` — const, line 2037
- `const point = domPointFromClient(request.x, request.y)` — const, line 2039
- `const insideCommittedBox = point !== null && domBoxesRef.current.some( (box)` — const, line 2040
- `const decideProposal = useCallback(async (proposalId: string, decision: "accept" | "reject")` — const, line 2061
- `const retryRequest = useCallback(async (requestId: string)` — const, line 2074
- `const optimisticSegments = useCallback( (nodes: string | Array<string |` — const, line 2088
- `const list = Array.isArray(nodes) ? nodes : [nodes]` — const, line 2090
- `const spanId = typeof node === "string" ? node : node.spanId` — const, line 2092
- `const geometry = pdfView?.blocks.find((b)` — const, line 2093
- `const offsets = typeof node === "string" || typeof node.start !== "number" || typeof node.end !== "number" ?` — const, line 2094
- `const tagCapture = useCallback( async (action: string, target: TagMenuRequest)` — const, line 2106
- `const displayQuote = target.quote ?? WHOLE_BLOCK_QUOTE` — const, line 2110
- `const quotedNodes = (()` — const, line 2115
- `const multi = collectSelectionNodes()` — const, line 2118
- `const optimisticIds = quotedNodes ?? [target.spanId]` — const, line 2121
- `const nodes = quotedNodes ?? [` — const, line 2131
- `const receipt = await api.readerCapture(` — const, line 2132
- `const handler = (event: KeyboardEvent)` — const, line 2159
- `const clearSelection = useCallback(()` — const, line 2170
- `const railHostTab = windowed?.railHost?.tab ?? null` — const, line 2182
- `const windowExtraction = render?.extractionId ?? null` — const, line 2183
- `const onWindowTitle = windowed?.onTitle` — const, line 2188
- `const onWindowStatus = windowed?.onStatus` — const, line 2192
- `const windowWhere = currentGuideSection ? sectionWords(currentGuideSection.label) : null` — const, line 2193
- `const onWindowMediaReady = windowed?.onMediaReady` — const, line 2197
- `const onWindowJumpReady = windowed?.onJumpReady` — const, line 2203
- `const checkHeld = useCheckHeld()` — const, line 2213
- `const readingPathsOn = (Boolean(contract?.readingPaths) || Boolean(guidePlan?.sections.length)) && !offline` — const, line 2215
- `const onKey = (event: KeyboardEvent)` — const, line 2225
- `const onWindowInquiryReady = windowed?.onInquiryReady` — const, line 2234
- `const onWindowPenSurface = windowed?.onPenSurface` — const, line 2257
- `const penTextShown = Boolean(render) && !(pdfView && surface === "pdf")` — const, line 2258
- `const penSourceId = render?.sourceId ?? null` — const, line 2262
- `const penRevisionId = render?.revisionId ?? null` — const, line 2263
- `const penExtractionId = render?.extractionId ?? null` — const, line 2264
- `const penRenderViewId = render?.renderViewId ?? null` — const, line 2265
- `const body = bodyRef.current` — const, line 2267
- `const jumpToAnnotation = useCallback( (a: MarginAnnotation)` — const, line 2283
- `const segment = a.segments.find((s)` — const, line 2285
- `const el = bodyRef.current?.querySelector(`[data-span-id="$` — const, line 2292
- `const alsoKeyRef = useRef<()` — const, line 2302
- `const onKey = (event: KeyboardEvent)` — const, line 2310
- `const target = event.target` — const, line 2313
- `const tabs: ReaderRailTab[] = ["guide", "ask", "notes"]` — const, line 2315
- `const startCompareRef = useRef<(request: CompareRequest)` — const, line 2341
- `const sideAnchor = Boolean(side.extractionId) && side.extractionId === request.extractionId` — const, line 2344
- `const request = compareWaitsForWork` — const, line 2351
- `const sideMarksChanged = side.marksChanged` — const, line 2361
- `const captureIn = useCallback(async (target: PaneCaptureTarget, what:` — const, line 2362
- `const common =` — const, line 2367
- `const receipt: ReaderPresetReceiptDto = "preset" in what ? await api.readerInvokePreset(` — const, line 2372
- `const drained = await api.readerDrainOutbox()` — const, line 2383
- `const invokePreset = useCallback( // RW1b: the intent box passes its own words as the annotation's learner // text, and names the intention and entry in the funnel event. // Reader CA6b: `target` is side by side's second pane (its book, revision, // reading a…` — const, line 2404
- `const note_ = learnerTextOverride ?? note` — const, line 2412
- `const nodes = selectionNodes(selection)` — const, line 2413
- `const editedText = selection.editedText?.trim()` — const, line 2414
- `const receipt = await api.readerInvokePreset(` — const, line 2426
- `const drained = await api.readerDrainOutbox()` — const, line 2450
- `const captureHighlight = useCallback(async (learnerTextOverride?: string, meta?: Record<string, unknown>, target?: PaneCaptureTarget): Promise<string | null>` — const, line 2473
- `const note_ = learnerTextOverride ?? note` — const, line 2477
- `const nodes = selectionNodes(selection)` — const, line 2478
- `const receipt = await api.readerCapture(` — const, line 2491
- `const currentHighlight = selection && selectionHighlight && selectionActions.includes("highlight") && selectionHighlight.spanId === selection.spanId && selectionHighlight.quote === selection.quote ? selectionHighlight : null` — const, line 2521
- `const saveHighlightNote = useCallback(async ()` — const, line 2526
- `const target = currentHighlight` — const, line 2527
- `const words = note.trim()` — const, line 2528
- `const learnerText = target.saved.trim() ? `$` — const, line 2530
- `const typed = note` — const, line 2531
- `const kept = ()` — const, line 2532
- `const annotationId = target.annotationId` — const, line 2543
- `const pauseArc = useCallback(async ()` — const, line 2560
- `const next = await api.readerArc(` — const, line 2564
- `const setArcPolicy = useCallback( async (policy: string)` — const, line 2571
- `const next = await api.readerArc(` — const, line 2576
- `const importJobRef = useRef<` — const, line 2588
- `const importExercise = useCallback(async (target?: PaneCaptureTarget): Promise<string | null>` — const, line 2591
- `const nodes = target ? target.nodes : selectionNodes(selection!)` — const, line 2593
- `const editedText = target ? undefined : selection!.editedText?.trim()` — const, line 2594
- `const receipt = await api.readerImportExercise(target ?` — const, line 2597
- `const exerciseImportBatchId = exerciseImport?.batchId ?? null` — const, line 2645
- `const exerciseImportActive = exerciseImport != null && ["queued", "running", "blocked"].includes(exerciseImport.status)` — const, line 2646
- `const timer = setInterval(async ()` — const, line 2650
- `const status = await api.readerExerciseImportStatus(` — const, line 2652
- `const job = importJobRef.current` — const, line 2653
- `const waited = Date.now() - job.startedAt` — const, line 2656
- `const saveOwnQuestion = useCallback(async ()` — const, line 2683
- `const saved = await api.readerAuthorQA(` — const, line 2691
- `const runCoach = useCallback(async ()` — const, line 2712
- `const lint = await api.readerCoachLint(` — const, line 2715
- `const changeMode = useCallback( async (next: string)` — const, line 2726
- `const previous = mode` — const, line 2728
- `const version = ++modeSaveVersionRef.current` — const, line 2731
- `const changeAnswerMode = useCallback( async (next: string)` — const, line 2742
- `const answerModeNext = next as ReaderAnswerMode` — const, line 2744
- `const previous = answerMode` — const, line 2745
- `const version = ++answerModeSaveVersionRef.current` — const, line 2748
- `const sendQuestionControl = useCallback( async (control: string)` — const, line 2764
- `const renderInquiryTop = useCallback((root: ReaderExchange)` — const, line 2779
- `const line = reconnect && reconnect.rootId === root.id && !muted ? ( <ReconnectLine placement="rail" question=` — const, line 2782
- `const check = inquiryChecks[root.id]` — const, line 2792
- `const inlineCheckSpans = useRef(new Map<string, string>())` — const, line 2822
- `const inlineReconnect = reconnect && reconnect.inline && !muted ? ( <ReconnectLine placement="inline" question=` — const, line 2823
- `const inlineCheckRoot = windowed && !windowed.railHost ? [...inlineCheckSpans.current.keys()].find((rootId)` — const, line 2836
- `const inlineCheck = inlineCheckRoot ? (()` — const, line 2839
- `const check = inquiryChecks[inlineCheckRoot]` — const, line 2840
- `const inlineInquiry = inlineReconnect && reconnect ?` — const, line 2865
- `const chooseDisposition = useCallback( async (d: ReaderDisposition)` — const, line 2867
- `const openLibraryHit = (hit: Pick<LibraryHitDto, "sourceId" | "extractionId" | "spanId">, pinned?: ReaderRenderViewDto): Promise<OpenOutcome>` — const, line 2886
- `const card = (library ?? []).find((candidate)` — const, line 2896
- `const spanId = readingSpan ?? activeSpan` — const, line 2899
- `const onOriginal = pdfView && surface === "pdf" && !offline` — const, line 2925
- `const epoch = sourceEpochRef.current` — const, line 2938
- `const sameBook = Boolean(render && sourceId === render.sourceId)` — const, line 2941
- `const card = (library ?? []).find((candidate)` — const, line 2942
- `const landed = await api.readerSavedPlace(` — const, line 2947
- `const landing = await api.readerRenderView(` — const, line 2961
- `const openFollowedFigure = (figure: CorrespondentFigureDto, hit: CorrespondentSectionDto)` — const, line 2971
- `const here = readingSpan && currentGuideSection.spanIds.includes(readingSpan) ? readingSpan : currentGuideSection.startSpanId` — const, line 2973
- `const compareFoundSection = (hit: CorrespondentSectionDto)` — const, line 2988
- `const here = readingSpan && currentGuideSection.spanIds.includes(readingSpan) ? readingSpan : currentGuideSection.startSpanId` — const, line 2990
- `const hideAlsoInBooks = (scope: "book" | "everywhere")` — const, line 3013
- `const before = alsoPrefs ??` — const, line 3015
- `const base = contract` — const, line 3022
- `const makeExplorable = (target: Pick<LibraryHitDto, "sourceId" | "extractionId" | "spanId">, origin: "library" | "tutor", offerRef: string): Promise<ExplorableOutcome>` — const, line 3039
- `let settle: (outcome: ExplorableOutcome)` — let, line 3046
- `const settled = new Promise<ExplorableOutcome>((resolve)` — const, line 3047
- `const press: OfferedPress =` — const, line 3048
- `const peekWorkbenchPassage = (spanId: string, target?: PassageTarget)` — const, line 3067
- `const exerciseSettings = libraryCtl.enabled ? contract?.libraryExercises ?? null : null` — const, line 3078
- `const exerciseCard = (sourceId: string | null)` — const, line 3079
- `const useExercise = (candidate: ExerciseCandidate)` — const, line 3083
- `const card = exerciseCard(candidate.sourceId ?? render?.sourceId ?? null)` — const, line 3084
- `const openExerciseInBook = (candidate: ExerciseCandidate)` — const, line 3093
- `const sourceId = candidate.sourceId ?? render?.sourceId ?? null` — const, line 3094
- `const exerciseProps: LibraryExercisesProps | null = exerciseSettings ?` — const, line 3097
- `const wbActive = wbCtl.active` — const, line 3134
- `const wbStacked = working && wbCtl.narrow` — const, line 3135
- `const wbBookHidden = Boolean(wbActive && !wbActive.session.sourceVisible)` — const, line 3138
- `const wbSourceShown = !wbStacked || wbCtl.sheetOpen` — const, line 3139
- `const wbOpenSessions = wbCtl.enabled ? wbCtl.sessions.filter((entry)` — const, line 3140
- `const wbResumeBySpan = new Map<string, (typeof wbOpenSessions)[number]>()` — const, line 3141
- `const first = entry.spanIds[0]` — const, line 3143
- `const wbLabel = (stem: string)` — const, line 3146
- `const title = problemTitle(stem)` — const, line 3147
- `const tryPathExercise = (exercise: ReadingPathExerciseDto)` — const, line 3152
- `const workThroughSelection = ()` — const, line 3160
- `const nodes = selectionNodes(selection)` — const, line 3162
- `const editedText = selection.editedText?.trim()` — const, line 3163
- `const foldBlocks = contract?.activeReading?.foldBlocks ?? 3` — const, line 3180
- `const localFold = (spanIds: string[]): string[]` — const, line 3181
- `const positions = spanIds.map((spanId)` — const, line 3182
- `const last = Math.max(...positions)` — const, line 3184
- `const mainPane: IntentPane =` — const, line 3193
- `const sidePane: IntentPane | null = side.extractionId ?` — const, line 3202
- `const sideMeta = (pane: IntentPane): Record<string, string>` — const, line 3212
- `const runIntentIn = (pane: IntentPane, action: ReaderIntentActionDto, text: string, how: IntentRunHow): Promise<IntentRunHandle | null> | void` — const, line 3214
- `const meta =` — const, line 3215
- `const effect = action.effect` — const, line 3216
- `const noteText = !action.model && intentContract && onlyNamesAnAction(text, [...intentContract.palette, ...intentContract.notesPalette]) ? "" : text` — const, line 3220
- `const sideSection = pane.side?.section ?? null` — const, line 3222
- `const anchor: AskAnchor =` — const, line 3228
- `const spanId = pane.spanIds[0] ?? activeSpan ?? readingSpan` — const, line 3256
- `const target = pane.side.target` — const, line 3280
- `const target = pane.side.target` — const, line 3286
- `const target = pane.side.target` — const, line 3292
- `const target = pane.side.target` — const, line 3302
- `const bound = wbCtl.active?.session.practiceItemId ? wbCtl.active.session.sessionId : null` — const, line 3347
- `const request: CompareRequest =` — const, line 3348
- `const region = pane.region` — const, line 3384
- `const words = text?.trim()` — const, line 3385
- `const sideShows = (extractionId: string, spanId: string): boolean` — const, line 3406
- `const checkBeside = (book: SourceIdentity, spanId: string, practiceItemId: string, proposalId: string | null)` — const, line 3409
- `const workThroughImported = (item:` — const, line 3414
- `const imported = exerciseImport` — const, line 3415
- `const spanIds = imported?.spanIds ?? (activeSpan ? [activeSpan] : [])` — const, line 3416
- `const settleShowMeLine = (key: string, patch: Partial<ShowMeLine>)` — const, line 3424
- `const requestShowMe = (ctl: FiguresCtl, run: Extract<BesideRun,` — const, line 3427
- `const key = run.lineKey` — const, line 3428
- `const runOnBook = (about: AskAbout, run: Extract<BesideRun,` — const, line 3440
- `const showMeFromAsk = ()` — const, line 3465
- `const goal = question.trim()` — const, line 3466
- `const about = parentExchange ? parentExchange.about ?? null : askComposerAnchor?.about ?? null` — const, line 3467
- `const home = parentExchange?.spanId ?? (about ? askComposerAnchor?.spanId : undefined) ?? selectionSpanIds[selectionSpanIds.length - 1] ?? readingSpan ?? activeSpan` — const, line 3468
- `const key = `show_me:$` — const, line 3471
- `const run =` — const, line 3474
- `const cancelIntentIn = (pane: IntentPane, cancel: IntentCancel)` — const, line 3483
- `const kind = cancel.action.effect.kind` — const, line 3484
- `const annotationId = handle.annotationId` — const, line 3491
- `const batchId = handle.importBatchId` — const, line 3508
- `const leaveWorkbench = (session: Parameters<typeof wbCtl.close>[0], abandonedNow = false, generation?: number)` — const, line 3522
- `const spanId = wbCtl.close(session,` — const, line 3524
- `const pickLibraryPractice = (item: ProposedItemDto, proposalId: string | null)` — const, line 3530
- `const card = openCardRef.current` — const, line 3531
- `const asked = libraryCtl.state?.request` — const, line 3535
- `const resumeMark = (spanId: string | null | undefined)` — const, line 3543
- `const entry = spanId ? wbResumeBySpan.get(spanId) : undefined` — const, line 3544
- `const verb = entry.status === "abandoned" ? "Reopen" : "Resume"` — const, line 3546
- `const placeRail = (rail: ReactNode): ReactNode` — const, line 3565
- `const host = windowed.railHost` — const, line 3567
- `const overDesk = (menu: ReactNode): ReactNode` — const, line 3576
- `const doseOfferNode = render ? ( <DoseOffer extractionId=` — const, line 3579
- `const wrapUpNode = recapCtl.wrapUpOpen ? ( <WrapUpPanel wrapUp=` — const, line 3598
- `const params = (action.params ??` — const, line 3610
- `const recapCardNode = recapCtl.recap ? ( <RecapCard recap=` — const, line 3619
- `const windowNotesOn = Boolean(windowed) && !(railOnScreen && railTab === "notes") && !offline` — const, line 3644
- `const annotationsBySpan = new Map<string, MarginAnnotation[]>()` — const, line 3646
- `const spanId = annotation.annotationId ? placedSpanIds(annotation)[0] : undefined` — const, line 3649
- `const windowNotesList = windowNotesSpan ? annotationsBySpan.get(windowNotesSpan) ?? [] : []` — const, line 3653
- `const windowNotesCard = windowNotesOn && windowNotesSpan && windowNotesList.length ? ( <div role="group" aria-label="your notes on this passage" data-window-notes="" style=` — const, line 3654
- `const windowNoteMark = (spanId: string | null | undefined): ReactNode` — const, line 3680
- `const windowActiveCard = windowed && activeReadingOn && (activeCtl.active || activeCtl.another) && !(railOnScreen && railTab === "notes") ? ( <div data-window-active-reading="" style=` — const, line 3699
- `const windowActiveSpans = activeCtl.another ? activeCtl.another.spanIds : activeCtl.active?.anchorSpanIds ?? []` — const, line 3704
- `const windowActiveSpan = windowActiveCard ? windowActiveSpans[windowActiveSpans.length - 1] ?? null : null` — const, line 3705
- `const windowChecksOn = Boolean(windowed) && !guideOnScreen && !windowGuideOpen && boundaryChecksAvailable && !working` — const, line 3711
- `const pdfChecksInWindow = windowChecksOn && Boolean(pdfView) && surface === "pdf" && !offline` — const, line 3712
- `const focusedPdfCheck = openQuestionSections.find((section)` — const, line 3713
- `const pdfCheck = pdfChecksInWindow ? focusedPdfCheck ?? pdfOfferSection : null` — const, line 3714
- `const pdfCheckExpanded = pdfCheck !== null && focusedPdfCheck?.id === pdfCheck.id && expandedPdfCheck === pdfCheck.id` — const, line 3715
- `const openCheckIds = new Set(openQuestionSections.map((section)` — const, line 3716
- `const windowCheckAt = new Map<string, ReaderGuideSectionDto>()` — const, line 3717
- `const windowChecks = (spanId: string | null | undefined): ReactNode` — const, line 3724
- `const section = spanId ? windowCheckAt.get(spanId) : undefined` — const, line 3725
- `const windowAuthoringCard = Boolean(windowed) && authoringOpen && authoringSpanId && !(railOnScreen && railTab === "notes") && !offline ? ( <div role="group" aria-label="your own question" data-window-authoring="" style=` — const, line 3745
- `const windowPathShown = Boolean(windowed && windowPathOpen && readingPathsOn && render && !working && !checkHeld && !isPaused(sourceLifecycleState))` — const, line 3767
- `const windowGuideShown = windowGuideOpen && !guideOnScreen && !checkHeld && !working` — const, line 3768
- `const windowTopShown = windowGuideShown || Boolean(recapInWindow && !working && ((recapCtl.wrapUpOpen && !drainHost) || (recapCtl.recap && !muted)))` — const, line 3769
- `const windowInlineNotes = [ ...(windowActiveCard && windowActiveSpan ? [` — const, line 3770
- `const windowPath = windowPathShown && render ? ( <ReadingPathCard extractionId=` — const, line 3776
- `const pages = pdfView?.pageSpans ?? pdfView?.blocks` — const, line 3791
- `const first = pages?.find((entry)` — const, line 3792
- `const last = pages?.find((entry)` — const, line 3793
- `const cue = blocks.find((block)` — const, line 3795
- `const start = cue?.match(/^t=(\d+(?:\.\d+)?)-/)?.[1]` — const, line 3796
- `const seconds = Math.floor(Number(start))` — const, line 3798
- `const windowPathHost = windowPath ? bodyRef.current?.closest(".desk-shell") : null` — const, line 3825
- `const guideHeader = (!windowed || guideOnScreen) && ((recapCtl.wrapUpOpen && !drainHost) || (recapCtl.recap && !muted)) ? ( <>` — const, line 3830
- `const guideFooter = cueCtl.cues ? ( <CueFooter density=` — const, line 3836
- `const guideRail = (visible: boolean, inWindow: boolean): ReactNode` — const, line 3846
- `const target = event.target` — const, line 4052
- `const isSection = (block.blockType ?? "") === "Section"` — const, line 4314
- `const active = activeSpan === block.spanId` — const, line 4315
- `const guidePassage = block.spanId ? revealedPassages.get(block.spanId) : undefined` — const, line 4316
- `const cueMark = block.spanId ? cueCtl.markOn(block.spanId) : null` — const, line 4317
- `const endSection = block.spanId ? guideSectionByEnd.get(block.spanId) : undefined` — const, line 4318
- `const skimStyle = flow?.skimEnabled && flow.skimFacets && flow.activeSkimFacets ? skimStyleForSpan(block.spanId, flow.skimFacets, flow.activeSkimFacets, true) : undefined` — const, line 4319
- `const spanFormulaDag = block.spanId && flow?.openFormulaDags ? flow.openFormulaDags[block.spanId] : undefined` — const, line 4322
- `const spanSymbolGloss = block.spanId && flow?.activeSymbolGloss?.spanId === block.spanId ? flow.activeSymbolGloss.entry : null` — const, line 4323
- `const spanFluidPeek = block.spanId && flow?.activeFluidPeek?.anchorSpanId === block.spanId ? flow.activeFluidPeek.peek : null` — const, line 4324
- `const spanCheckpoint = block.spanId && flow?.checkpointSection?.endSpanId === block.spanId ? flow.checkpointSection : null` — const, line 4325
- `const endQuestionAvailable = Boolean(endSection && endSection.question?.readingPhase === "after_section" && offeredCheckSections.has(endSection.id))` — const, line 4327
- `const folded = Boolean(block.spanId && activeCtl.folded.has(block.spanId))` — const, line 4331
- `const firstFolded = folded && !(i > 0 && blocks[i - 1].spanId && activeCtl.folded.has(blocks[i - 1].spanId ?? ""))` — const, line 4332
- `const offerSection = endSection && !muted && !dismissedSections.includes(endSection.id) && !completedSections.includes(endSection.id) && ((endQuestionAvailable && endSection.question !== null) || endSection.suggestedPassages.length > 0)` — const, line 4333
- `const sel = window.getSelection()` — const, line 4358
- `const quote = sel && !sel.isCollapsed ? sel.toString().replace(/\s+/g, " ").trim() : ""` — const, line 4359
- `const cue = side.cues.markOn(spanId)` — const, line 4524
- `const node = sbsPaneRef.current?.querySelector(`[data-sbs-span="$` — const, line 4552
- `const node = sbsPaneRef.current?.querySelector(`[data-sbs-span="$` — const, line 4575
- `const active = railTab === tab` — const, line 4679
- `const waiting = tab === "guide" && pendingQuickCheckCount > 0` — const, line 4683
- `const marked = tab === "ask" && askTabMarked && !active` — const, line 4684
- `const run =` — const, line 4935
- `const book = exchange?.about ?? render` — const, line 4944

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]] — import-or-re-export: `SourceFlowProps`; references `SourceFlowProps`
- [[Reference/Desktop/TypeScript/screens/desks/windows/SourceWindow|src/screens/desks/windows/SourceWindow.tsx]] — import-or-re-export: `ScopedSource`, `SourceFlowProps`; references `ScopedSource`, `SourceFlowProps`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `CorrespondentFigureDto`, `CorrespondentSectionDto`, `FigurePassageDto`, `FigureViewDto`, `LibraryAskEntry`, `LibraryHitDto`, `PassageTarget`, `ProposedItemDto`, `ReaderAnnotationPlacementDto`, `ReaderAnswerMode`, `ReaderArcDto`, `ReaderCoachLintDto`, `ReaderCueDto`, `ReaderDisposition`, `ReaderGuidePlanDto`, `ReaderGuideSectionDto`, `ReaderImportExerciseInput`, `ReaderIntentActionDto`, `ReaderPdfViewDto`, `ReaderPresetReceiptDto`, `ReaderPromptContractDto`, `ReaderRenderBlockDto`, `ReaderRenderViewDto`, `ReaderWatchPlanDto`, `ReadingPathExerciseDto`, `SourceIdentity`, `SourceLibraryCard`
- [[Reference/Desktop/TypeScript/api/queryCache|src/api/queryCache.ts]] — import-or-re-export; imports `setQueryData`
- [[Reference/Desktop/TypeScript/api/queryTags|src/api/queryTags.ts]] — import-or-re-export; imports `TAG`
- [[Reference/Desktop/TypeScript/api/useCachedQuery|src/api/useCachedQuery.ts]] — import-or-re-export; imports `useCachedQuery`
- [[Reference/Desktop/TypeScript/app/algoConfig|src/app/algoConfig.ts]] — import-or-re-export; imports `algoConfig`
- [[Reference/Desktop/TypeScript/app/keymap|src/app/keymap.ts]] — import-or-re-export; imports `screenLeavesKey`
- [[Reference/Desktop/TypeScript/components/PdfReaderPane|src/components/PdfReaderPane.tsx]] — import-or-re-export; imports `PdfReaderPane`, `PdfReaderPaneHandle`, `TagMenuRequest`
- [[Reference/Desktop/TypeScript/components/RectUnionOverlay|src/components/RectUnionOverlay.tsx]] — import-or-re-export; imports `RectUnionOverlay`
- [[Reference/Desktop/TypeScript/components/askPanel|src/components/askPanel.tsx]] — import-or-re-export; imports `STYLE_ANSWER_MODE`, `StoredHelpStyle`, `useStoredHelpStyle`
- [[Reference/Desktop/TypeScript/components/pdfSelection/highlights|src/components/pdfSelection/highlights.ts]] — import-or-re-export; imports `PdfHighlight`, `highlightFromPlacement`, `kindLabel`
- [[Reference/Desktop/TypeScript/components/pdfSelection/model|src/components/pdfSelection/model.ts]] — import-or-re-export; imports `exactNode`
- [[Reference/Desktop/TypeScript/components/scrollWithin|src/components/scrollWithin.ts]] — import-or-re-export; imports `scrollIntoViewWithin`
- [[Reference/Desktop/TypeScript/components/sourceTail|src/components/sourceTail.ts]] — import-or-re-export; imports `youtubeVideoId`
- [[Reference/Desktop/TypeScript/components/term|src/components/term.tsx]] — import-or-re-export; imports `COLOR`, `Card`, `FONT_MONO`, `Faint`, `Pill`, `TermSelect`
- [[Reference/Desktop/TypeScript/errors|src/errors.ts]] — import-or-re-export; imports `SPAN_MISMATCH_COPY`, `errorMessage`
- [[Reference/Desktop/TypeScript/render/MarkdownMath|src/render/MarkdownMath.tsx]] — import-or-re-export; imports `MarkdownMath`
- [[Reference/Desktop/TypeScript/render/mathMacros|src/render/mathMacros.tsx]] — import-or-re-export; imports `MathMacrosProvider`
- [[Reference/Desktop/TypeScript/render/mathSnippet|src/render/mathSnippet.ts]] — import-or-re-export; imports `selectionQuote`
- [[Reference/Desktop/TypeScript/render/readerBlockPolicy|src/render/readerBlockPolicy.ts]] — import-or-re-export; imports `readerDisplaysBlock`
- [[Reference/Desktop/TypeScript/screens/desks/checks/holdContext|src/screens/desks/checks/holdContext.ts]] — import-or-re-export; imports `useCheckBookReads`, `useCheckHeld`
- [[Reference/Desktop/TypeScript/screens/desks/fitMath|src/screens/desks/fitMath.tsx]] — import-or-re-export; imports `FitPassageMath`
- [[Reference/Desktop/TypeScript/screens/desks/lifecycle|src/screens/desks/lifecycle.tsx]] — import-or-re-export; imports `WindowScope`, `isPaused`, `useListenerHub`, `useScopeClaim`, `useWindowLifecycle`, `useWindowPaused`
- [[Reference/Desktop/TypeScript/screens/desks/source/CheckpointSynthesis|src/screens/desks/source/CheckpointSynthesis.tsx]] — import-or-re-export; imports `CheckpointSynthesis`
- [[Reference/Desktop/TypeScript/screens/desks/source/FluidPeekCard|src/screens/desks/source/FluidPeekCard.tsx]] — import-or-re-export; imports `FluidPeekCard`, `FluidPeekData`
- [[Reference/Desktop/TypeScript/screens/desks/source/FormulaDagCard|src/screens/desks/source/FormulaDagCard.tsx]] — import-or-re-export; imports `FormulaDagCard`, `FormulaDagNodeSpec`, `FormulaDagPayload`
- [[Reference/Desktop/TypeScript/screens/desks/source/PaperWeaverBridge|src/screens/desks/source/PaperWeaverBridge.tsx]] — import-or-re-export; imports `BridgeConceptRef`, `PaperWeaverBridge`, `PaperWeaverBridgeData`
- [[Reference/Desktop/TypeScript/screens/desks/source/PinStrip|src/screens/desks/source/PinStrip.tsx]] — import-or-re-export; imports `PinStrip`, `PinnedExcerpt`
- [[Reference/Desktop/TypeScript/screens/desks/source/ScimSkimBar|src/screens/desks/source/ScimSkimBar.tsx]] — import-or-re-export; imports `ScimSkimBar`, `SkimFacetKind`, `SkimFacetTag`, `skimStyleForSpan`
- [[Reference/Desktop/TypeScript/screens/desks/source/SymbolGlossPopover|src/screens/desks/source/SymbolGlossPopover.tsx]] — import-or-re-export; imports `SymbolGlossEntry`, `SymbolGlossPopover`
- [[Reference/Desktop/TypeScript/screens/desks/source/types|src/screens/desks/source/types.ts]] — import-or-re-export; imports `ReaderCheckMeRequest`, `ReaderExerciseRequest`, `ReaderOpenSource`, `ReaderWindowing`
- [[Reference/Desktop/TypeScript/screens/reader/ActiveReadingCard|src/screens/reader/ActiveReadingCard.tsx]] — import-or-re-export; imports `ActiveReadingCard`, `NextStepFoldLine`
- [[Reference/Desktop/TypeScript/screens/reader/AlsoInBooks|src/screens/reader/AlsoInBooks.tsx]] — import-or-re-export; imports `ALSO_COPY`, `AlsoInBooks`, `AlsoPeekCrumb`
- [[Reference/Desktop/TypeScript/screens/reader/AskRail|src/screens/reader/AskRail.tsx]] — import-or-re-export; imports `AskRail`
- [[Reference/Desktop/TypeScript/screens/reader/DeliverableSliceCard|src/screens/reader/DeliverableSliceCard.tsx]] — import-or-re-export; imports `GuidePathSlot`
- [[Reference/Desktop/TypeScript/screens/reader/DetourStrip|src/screens/reader/DetourStrip.tsx]] — import-or-re-export; imports `DetourStrip`
- [[Reference/Desktop/TypeScript/screens/reader/DoseOffer|src/screens/reader/DoseOffer.tsx]] — import-or-re-export; imports `DoseOffer`
- [[Reference/Desktop/TypeScript/screens/reader/FindSection|src/screens/reader/FindSection.tsx]] — import-or-re-export; imports `FindSection`
- [[Reference/Desktop/TypeScript/screens/reader/GuideRail|src/screens/reader/GuideRail.tsx]] — import-or-re-export; imports `GuideRail`, `QuickChecks`, `SectionBoundaryOffer`
- [[Reference/Desktop/TypeScript/screens/reader/InquiryQuickCheck|src/screens/reader/InquiryQuickCheck.tsx]] — import-or-re-export; imports `InquiryQuickCheck`
- [[Reference/Desktop/TypeScript/screens/reader/IntentBox|src/screens/reader/IntentBox.tsx]] — import-or-re-export; imports `IntentBox`
- [[Reference/Desktop/TypeScript/screens/reader/KeptMark|src/screens/reader/KeptMark.tsx]] — import-or-re-export; imports `KeptMark`
- [[Reference/Desktop/TypeScript/screens/reader/LibraryAnswer|src/screens/reader/LibraryAnswer.tsx]] — import-or-re-export; imports `ExplorableOutcome`, `LibraryExercisesProps`
- [[Reference/Desktop/TypeScript/screens/reader/LibraryPane|src/screens/reader/LibraryPane.tsx]] — import-or-re-export; imports `LibraryPane`, `useComparingStacked`, `useRowWidth`
- [[Reference/Desktop/TypeScript/screens/reader/MarginMark|src/screens/reader/MarginMark.tsx]] — import-or-re-export; imports `CueFooter`, `CueReceipts`, `MarginMark`
- [[Reference/Desktop/TypeScript/screens/reader/NotesRail|src/screens/reader/NotesRail.tsx]] — import-or-re-export; imports `AnnotationCard`, `AuthoringCard`, `ExerciseImportState`, `NotesRail`
- [[Reference/Desktop/TypeScript/screens/reader/PreparingView|src/screens/reader/PreparingView.tsx]] — import-or-re-export; imports `PreparingView`
- [[Reference/Desktop/TypeScript/screens/reader/ReaderAskBranches|src/screens/reader/ReaderAskBranches.tsx]] — import-or-re-export; imports `AskAbout`, `ReaderExchange`
- [[Reference/Desktop/TypeScript/screens/reader/ReaderNotes|src/screens/reader/ReaderNotes.tsx]] — import-or-re-export; imports `NOTES_COPY`, `NoteLinkPicker`, `NoteMarkButton`, `useNoteMarks`
- [[Reference/Desktop/TypeScript/screens/reader/ReaderWorkingPosture|src/screens/reader/ReaderWorkingPosture.tsx]] — import-or-re-export; imports `ReaderWorkingPosture`
- [[Reference/Desktop/TypeScript/screens/reader/ReadingPathCard|src/screens/reader/ReadingPathCard.tsx]] — import-or-re-export; imports `ReadingPathCard`
- [[Reference/Desktop/TypeScript/screens/reader/RecapCard|src/screens/reader/RecapCard.tsx]] — import-or-re-export; imports `RecapCard`
- [[Reference/Desktop/TypeScript/screens/reader/ReconnectLine|src/screens/reader/ReconnectLine.tsx]] — import-or-re-export; imports `ReconnectLine`
- [[Reference/Desktop/TypeScript/screens/reader/ScopeFromPassage|src/screens/reader/ScopeFromPassage.tsx]] — import-or-re-export; imports `ScopeFromPassage`
- [[Reference/Desktop/TypeScript/screens/reader/SideBySidePane|src/screens/reader/SideBySidePane.tsx]] — import-or-re-export; imports `SideBySidePane`
- [[Reference/Desktop/TypeScript/screens/reader/TutorOffers|src/screens/reader/TutorOffers.tsx]] — import-or-re-export; imports `createTutorOfferStore`
- [[Reference/Desktop/TypeScript/screens/reader/WrapUpPanel|src/screens/reader/WrapUpPanel.tsx]] — import-or-re-export; imports `WrapUpPanel`
- [[Reference/Desktop/TypeScript/screens/reader/YouTubeWatchPanel|src/screens/reader/YouTubeWatchPanel.tsx]] — import-or-re-export; imports `WatchPanelHandle`, `YouTubeWatchPanel`
- [[Reference/Desktop/TypeScript/screens/reader/activity|src/screens/reader/activity.ts]] — import-or-re-export; imports `activitySince`, `learnerActivitySnapshot`, `logReaderAction`, `logReaderActivity`, `newActivityId`
- [[Reference/Desktop/TypeScript/screens/reader/authoredQuestion|src/screens/reader/authoredQuestion.ts]] — import-or-re-export; imports `AuthoredQuestionStatus`
- [[Reference/Desktop/TypeScript/screens/reader/bareAlt|src/screens/reader/bareAlt.ts]] — import-or-re-export; imports `useBareAltClear`
- [[Reference/Desktop/TypeScript/screens/reader/compareKeepContext|src/screens/reader/compareKeepContext.ts]] — import-or-re-export; imports `CompareKeepContext`
- [[Reference/Desktop/TypeScript/screens/reader/cues|src/screens/reader/cues.ts]] — import-or-re-export; imports `CUE_COPY`, `PdfPageLayout`
- [[Reference/Desktop/TypeScript/screens/reader/exerciseCandidates (ts)|src/screens/reader/exerciseCandidates.ts]] — import-or-re-export; imports `ExerciseCandidate`, `exerciseOpenRequest`
- [[Reference/Desktop/TypeScript/screens/reader/figures/FigureInline|src/screens/reader/figures/FigureInline.tsx]] — import-or-re-export; imports `FiguresUnder`
- [[Reference/Desktop/TypeScript/screens/reader/figures/showMe|src/screens/reader/figures/showMe.ts]] — import-or-re-export; imports `ShowMeLine`
- [[Reference/Desktop/TypeScript/screens/reader/figures/useFigures|src/screens/reader/figures/useFigures.ts]] — import-or-re-export; imports `FigureRequestOutcome`, `FiguresCtl`, `useFigures`
- [[Reference/Desktop/TypeScript/screens/reader/guidePlan|src/screens/reader/guidePlan.ts]] — import-or-re-export; imports `readGuidePlan`
- [[Reference/Desktop/TypeScript/screens/reader/intentPalette|src/screens/reader/intentPalette.ts]] — import-or-re-export; imports `onlyNamesAnAction`
- [[Reference/Desktop/TypeScript/screens/reader/notesContext|src/screens/reader/notesContext.ts]] — import-or-re-export; imports `NotesContext`
- [[Reference/Desktop/TypeScript/screens/reader/readerCache|src/screens/reader/readerCache.ts]] — import-or-re-export; imports `cachedSourceRead`
- [[Reference/Desktop/TypeScript/screens/reader/readerShared|src/screens/reader/readerShared.ts]] — import-or-re-export; imports `AnnotationSegment`, `MarginAnnotation`, `ReaderSelection`, `askGroundingSpans`, `clip`, `groundingProtected`, `passageKeys`, `placedSpanIds`, `sectionWords`, `selectionNodes`, `selectionProtected`
- [[Reference/Desktop/TypeScript/screens/reader/readingPath|src/screens/reader/readingPath.ts]] — import-or-re-export; imports `readingPathRefreshKey`
- [[Reference/Desktop/TypeScript/screens/reader/readingPosition|src/screens/reader/readingPosition.ts]] — import-or-re-export; imports `ReadingPosition`
- [[Reference/Desktop/TypeScript/screens/reader/recapCopy|src/screens/reader/recapCopy.ts]] — import-or-re-export; imports `RECAP_COPY`
- [[Reference/Desktop/TypeScript/screens/reader/returnStack|src/screens/reader/returnStack.ts]] — import-or-re-export; imports `besideTrail`, `stackGoTo`
- [[Reference/Desktop/TypeScript/screens/reader/sideBySide|src/screens/reader/sideBySide.ts]] — import-or-re-export; imports `clampSplit`, `crumbLabel`, `readSplit`, `sideBySideTarget`, `writeSplit`
- [[Reference/Desktop/TypeScript/screens/reader/useActiveReading|src/screens/reader/useActiveReading.ts]] — import-or-re-export; imports `useActiveReading`
- [[Reference/Desktop/TypeScript/screens/reader/useIntentBox|src/screens/reader/useIntentBox.ts]] — import-or-re-export; imports `IntentCancel`, `IntentRunHandle`, `IntentRunHow`, `useIntentBox`
- [[Reference/Desktop/TypeScript/screens/reader/useKeptComparisons|src/screens/reader/useKeptComparisons.ts]] — import-or-re-export; imports `useKeptComparisons`
- [[Reference/Desktop/TypeScript/screens/reader/useLibraryAsk|src/screens/reader/useLibraryAsk.ts]] — import-or-re-export; imports `CompareRequest`, `SCOPE_COPY`, `useLibraryAsk`
- [[Reference/Desktop/TypeScript/screens/reader/useReaderCues|src/screens/reader/useReaderCues.ts]] — import-or-re-export; imports `CueCheckMeRequest`, `CueRequestOrigin`, `useReaderCues`
- [[Reference/Desktop/TypeScript/screens/reader/useReaderInquiry|src/screens/reader/useReaderInquiry.ts]] — import-or-re-export; imports `AskAnchor`, `useReaderInquiry`
- [[Reference/Desktop/TypeScript/screens/reader/useReaderRecap|src/screens/reader/useReaderRecap.ts]] — import-or-re-export; imports `useReaderRecap`
- [[Reference/Desktop/TypeScript/screens/reader/useReaderRequests|src/screens/reader/useReaderRequests.ts]] — import-or-re-export; imports `useReaderRequests`
- [[Reference/Desktop/TypeScript/screens/reader/useReaderVisit|src/screens/reader/useReaderVisit.ts]] — import-or-re-export; imports `useReaderVisit`
- [[Reference/Desktop/TypeScript/screens/reader/useReaderWorkbench|src/screens/reader/useReaderWorkbench.ts]] — import-or-re-export; imports `ReaderWorkbenchProps`, `useReaderWorkbench`
- [[Reference/Desktop/TypeScript/screens/reader/useReadingProgress|src/screens/reader/useReadingProgress.ts]] — import-or-re-export; imports `useReadingProgress`
- [[Reference/Desktop/TypeScript/screens/reader/useSideBySide|src/screens/reader/useSideBySide.ts]] — import-or-re-export; imports `SIDE_BY_SIDE_COPY`, `SIDE_BY_SIDE_SCROLL_KEYS`, `useSideBySide`
- [[Reference/Desktop/TypeScript/screens/reader/useSidePane|src/screens/reader/useSidePane.ts]] — import-or-re-export; imports `PaneCaptureTarget`, `SidePane`, `inSidePane`, `useSidePane`
- [[Reference/Desktop/TypeScript/screens/workbench/stepModel|src/screens/workbench/stepModel.ts]] — import-or-re-export; imports `WORKBENCH_COPY`, `problemTitle`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `@tauri-apps/api/core`, `react`, `react-dom`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Import Canonical Sources|Import Canonical Sources]] — owns import sequencing.
- [[Architecture/Content Pipeline#Durable checkpoint ladder|content checkpoint ladder]] — owns pipeline persistence semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/workbench/switchOff.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/workbench/switchOff.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/tutorSwitchOff.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/reader/tutorSwitchOff.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/tutorReader.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/reader/tutorReader.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/tutorExercises.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/reader/tutorExercises.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/tutorBoundAsk.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/reader/tutorBoundAsk.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/sideBySideReader.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/reader/sideBySideReader.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/sideBySideIntent.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/reader/sideBySideIntent.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/sideBySideCorrespondence.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/reader/sideBySideCorrespondence.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [tests/test_sidecar_ingest_m3.py](../../../../../../../../tests/test_sidecar_ingest_m3.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_source_ingestion.py](../../../../../../../../tests/test_source_ingestion.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_ingest_runner.py](../../../../../../../../tests/test_ingest_runner.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_init.py](../../../../../../../../tests/test_init.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/desks/source/ScopedSource.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/source/ScopedSource.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
