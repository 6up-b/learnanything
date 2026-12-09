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
| Source lines | 5135 |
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

- `export const READER_MODE_OPTIONS = [` — const, line 120
- `export const CHECK_REFRESH_FAILED_WORDS = "couldn't read this book again after your check"` — const, line 146
- `export const SIDE_PATH_COPY =` — const, line 208
- `export interface SourceFlowProps` — interface, line 230
- `export function ScopedSource(` — function, line 262

## Internal implementation anchors

- `function sameBlocks(a: ReaderRenderViewDto, b: ReaderRenderViewDto): boolean` — function, line 115
- `const NO_SECTIONS: never[] = []` — const, line 119
- `const TAG_ACTIONS: Array<` — const, line 129
- `const WHOLE_BLOCK_QUOTE = "(whole block)"` — const, line 136
- `type ReaderRailTab = "guide" | "ask" | "notes"` — type, line 137
- `const HEALTH_COLOR: Record<string, "green" | "amber" | "pink" | "slate"> =` — const, line 138
- `const FIGURE_PAGE_NOT_OPENED = "That page couldn't be opened."` — const, line 147
- `type OpenOutcome = "opened" | "preparing" | "not_opened"` — type, line 149
- `interface OfferedPress` — interface, line 152
- `const OFFER_OUTCOME: Record<FigureRequestOutcome, ExplorableOutcome> =` — const, line 162
- `const BADGED_HEALTH = new Set(["suspect", "failed"])` — const, line 167
- `interface RemovedAnnotation` — interface, line 170
- `const UNDO_REMOVE_MS = 10_000` — const, line 179
- `interface SelectionHighlight` — interface, line 181
- `function newKey(): string` — function, line 187
- `function identityOf(view: Pick<ReaderRenderViewDto, "sourceId" | "revisionId" | "extractionId">): SourceIdentity` — function, line 195
- `function sectionIdentity(section:` — function, line 199
- `function RailScope(` — function, line 203
- `const lifecycle = useWindowLifecycle()` — const, line 204
- `const mainPaneOwnsCueKey = (event: KeyboardEvent): boolean` — const, line 214
- `interface IntentPane` — interface, line 218
- `const BOOK_CARD_READ_FAILED = "Couldn't check on this book's questions just now. Trying again."` — const, line 260
- `const hub = useListenerHub()` — const, line 298
- `const windowPaused = useWindowPaused()` — const, line 300
- `const contractQuery = useCachedQuery(["reader_prompt_contract"], ()` — const, line 304
- `const contract: ReaderPromptContractDto | null = contractQuery.data ?? null` — const, line 308
- `const offline = false` — const, line 314
- `const libraryQuery = useCachedQuery(["get_source_library"], ()` — const, line 319
- `const sidecarDown = libraryQuery.data === undefined && libraryQuery.error !== null` — const, line 320
- `const library: SourceLibraryCard[] | null = libraryQuery.data?.sources ?? (sidecarDown ? [] : null)` — const, line 321
- `const bookCard = render && windowed ? library?.find((card)` — const, line 328
- `const bookQuestions = useMemo(()` — const, line 329
- `const bookCardWatch = useBookCardWatch(Boolean(render && windowed) && !offline && !windowPaused, bookQuestions?.waiting === true)` — const, line 330
- `const openingRef = useRef<string | null>(null)` — const, line 336
- `const savingHighlightNote = useRef(false)` — const, line 348
- `const hostedRailTab = useRef<"guide" | "notes" | null>(windowed?.railHost?.tab ?? null)` — const, line 355
- `const askPanelOn = algoConfig().ask !== null` — const, line 366
- `const storedStyle = useStoredHelpStyle()` — const, line 367
- `const answerMode: ReaderAnswerMode = askPanelOn ? STYLE_ANSWER_MODE[storedStyle] : answerModeChosen` — const, line 368
- `const pdfViewRequestRef = useRef(0)` — const, line 390
- `const pdfCheckPanelId = useId()` — const, line 393
- `const sourceEpochRef = useRef(0)` — const, line 416
- `const railCollapsed = false` — const, line 423
- `const bodyRef = useRef<HTMLDivElement | null>(null)` — const, line 424
- `const railRef = useRef<HTMLDivElement | null>(null)` — const, line 425
- `const paneRef = useRef<PdfReaderPaneHandle | null>(null)` — const, line 426
- `const watchRef = useRef<WatchPanelHandle | null>(null)` — const, line 427
- `const askComposerRef = useRef<HTMLTextAreaElement | null>(null)` — const, line 428
- `const modeSaveVersionRef = useRef(0)` — const, line 429
- `const answerModeSaveVersionRef = useRef(0)` — const, line 430
- `const enabled = contract?.readerEnabled ?? true` — const, line 446
- `const inquiry = contract?.inquiryEnabled === true` — const, line 449
- `const muted = inquiry && mode === "skim"` — const, line 452
- `const intentContract = inquiry && !offline ? contract?.intent ?? null : null` — const, line 455
- `const activeReadingOn = inquiry && !offline && Boolean(contract?.activeReading)` — const, line 456
- `const openFigureSource = useRef<((extractionId: string, spanId: string)` — const, line 460
- `const figureOpenSource = useCallback((extractionId: string, spanId: string)` — const, line 461
- `const figuresCtl = useFigures(` — const, line 462
- `const figureOffersOn = Boolean(contract?.figures?.offers) && !offline` — const, line 468
- `const showMeOn = Boolean(contract?.figures?.showMe) && !offline` — const, line 472
- `const waitingOfferRef = useRef<OfferedPress | null>(null)` — const, line 478
- `const lapseOffered = useCallback((press: OfferedPress, outcome: ExplorableOutcome)` — const, line 483
- `const press = offeredFigure` — const, line 490
- `const open = render?.extractionId ?? null` — const, line 492
- `const readerTutor = contract?.readerTutor ?? null` — const, line 515
- `const askWorkbenchSessionRef = useRef<string | null>(null)` — const, line 517
- `const askPersonalizedOn = askPersonalized ?? readerTutor?.personalizedDefault ?? true` — const, line 522
- `const askPersonalizedRef = useRef<boolean | null>(null)` — const, line 523
- `const askComposerAnchorRef = useRef<AskAnchor | null>(null)` — const, line 528
- `const blocks: ReaderRenderBlockDto[] = useMemo( ()` — const, line 534
- `const renderBlocksBySpan = useMemo( ()` — const, line 538
- `const visit = useReaderVisit(` — const, line 544
- `const showGuideRail = useCallback(()` — const, line 550
- `const progress = useReadingProgress(` — const, line 553
- `const doseVisitId = useCallback(()` — const, line 570
- `const annotationSourceId = render?.sourceId ?? null` — const, line 575
- `const annotationExtractionId = render?.extractionId ?? null` — const, line 576
- `const refreshAnnotations = useCallback(async ()` — const, line 577
- `const render =` — const, line 579
- `const epoch = sourceEpochRef.current` — const, line 580
- `const result = await cachedSourceRead( render.sourceId, ["reader_source_annotations", render.sourceId, render.extractionId], ()` — const, line 584
- `const rows = (result.annotations as Array<Record<string, unknown>>) ?? []` — const, line 591
- `const version = (r.version as Record<string, unknown>) ??` — const, line 594
- `const segments = (r.segments as Array<Record<string, unknown>>) ?? []` — const, line 595
- `const anchor = (r.anchor as Record<string, unknown>) ??` — const, line 596
- `const annotation = (r.annotation as Record<string, unknown>) ??` — const, line 597
- `const placement = r.placement as ReaderAnnotationPlacementDto | undefined` — const, line 598
- `let page: number | null = null` — let, line 608
- `let bbox: number[] | null = null` — let, line 609
- `const geometry = s.geometryJson ? (JSON.parse(String(s.geometryJson)) as` — const, line 611
- `const openSourceRef = useRef<((card: SourceLibraryCard, jumpSpan?: string, options?:` — const, line 631
- `const openCardRef = useRef<SourceLibraryCard | null>(null)` — const, line 657
- `const openExtractionRef = useRef<string | null>(null)` — const, line 659
- `const reloadGuidePlan = useCallback(async ()` — const, line 661
- `const extractionId = render.extractionId` — const, line 663
- `const plan = await readGuidePlan(render.sourceId, extractionId,` — const, line 665
- `const spanOrder = useMemo( ()` — const, line 678
- `const cueSurface = watch ? "watch" : pdfView && surface === "pdf" && !offline ? "pdf" : render && !watchLoading ? "text" : "none"` — const, line 682
- `const checkMeFromCue = useCallback((request: CueCheckMeRequest, origin: CueRequestOrigin)` — const, line 685
- `const card = openCardRef.current` — const, line 686
- `const wbProps = useMemo<ReaderWorkbenchProps | undefined>(()` — const, line 696
- `const submitted = workbench?.onSubmitted` — const, line 697
- `const trail = besideTrail(returnStackRef.current)` — const, line 702
- `const wbCtl = useReaderWorkbench(` — const, line 707
- `const workOnPad = windowed?.onWorkOnPad ?? null` — const, line 716
- `const active = wbCtl.active` — const, line 718
- `const working = wbCtl.active !== null && !workOnPad` — const, line 727
- `const alsoOn = Boolean(contract?.correspondence?.alsoInBooks) && !offline` — const, line 731
- `const alsoHidden = alsoPrefs ? alsoPrefs.everywhere || Boolean(render && alsoPrefs.sources.includes(render.sourceId)) : Boolean(contract?.correspondence?.hiddenEverywhere) || Boolean(render && (contract?.correspondence?.hiddenSources ?? []).includes(render.so…` — const, line 736
- `const peekCrumbShown = alsoPeek ?? findPeek` — const, line 746
- `const pathRefreshKey = readingPathRefreshKey(` — const, line 761
- `const tryFirstRef = useRef<((spanId: string)` — const, line 775
- `const cueCtl = useReaderCues(` — const, line 776
- `const recapCtl = useReaderRecap(` — const, line 791
- `const sourceLifecycleState = useWindowLifecycle().state` — const, line 807
- `const railOnScreen = windowed ? Boolean(windowed.railHost) && !isPaused(windowed.railHost?.lifecycle.state ?? "hidden") : !isPaused(sourceLifecycleState)` — const, line 808
- `const guideOnScreen = railOnScreen && railTab === "guide"` — const, line 812
- `const recapInWindow = Boolean(windowed) && !guideOnScreen` — const, line 813
- `const recapShown = Boolean(railOnScreen && recapCtl.recap && !recapCtl.collapsed && !muted && railTab === "guide" && !(inquiry && railCollapsed) && !working) || Boolean(recapInWindow && recapCtl.recap && !recapCtl.collapsed && !muted && !working && !isPaused(…` — const, line 814
- `const drainHost = windowed?.drainHost ?? null` — const, line 822
- `const wrapUpForDrain = useRef(false)` — const, line 823
- `const recapSetStatus = useCallback(async (rootId: string, resolution: "open" | "resolved", trigger: "chip" | "undo" = "chip")` — const, line 839
- `const root = history.find((entry)` — const, line 840
- `const recapRevisited = useCallback((rootId: string)` — const, line 853
- `const root = history.find((entry)` — const, line 854
- `const recapRevisit = useCallback(async (rootId: string)` — const, line 857
- `const root = history.find((entry)` — const, line 858
- `const recapOpenInquiry = useCallback((rootId: string, spanId: string)` — const, line 864
- `const renderMark = (cue: ReaderCueDto, markSurface: "text" | "pdf" | "watch")` — const, line 867
- `const cueMarksFor = (markSurface: "pdf" | "watch")` — const, line 887
- `let cancelled = false` — let, line 896
- `const scroller = railRef.current` — const, line 929
- `const clamp = ()` — const, line 931
- `const max = Math.max(0, scroller.scrollHeight - scroller.clientHeight)` — const, line 932
- `const observer = new ResizeObserver(clamp)` — const, line 935
- `const resetSourceState = useCallback(()` — const, line 944
- `const openSource = useCallback( async ( card: SourceLibraryCard, jumpSpan?: string, // jumpReading: the reading jumpSpan was found on (a search hit, a // return)` — const, line 995
- `const handoff = options.handoff ?? null` — const, line 1005
- `const view = options.view ?? await cachedSourceRead(card.sourceId, ["reader_render_view", card.sourceId], ()` — const, line 1022
- `const pdfRequest = ++pdfViewRequestRef.current` — const, line 1067
- `const current = ()` — const, line 1068
- `const checkReads = useCheckBookReads()` — const, line 1107
- `const checkReadsSeen = useRef(checkReads)` — const, line 1108
- `const checkRefreshRun = useRef(0)` — const, line 1111
- `const refreshVeiledReads = useCallback(()` — const, line 1112
- `const shown = render` — const, line 1113
- `const run = ++checkRefreshRun.current` — const, line 1115
- `const live = ()` — const, line 1116
- `const reads: Array<Promise<unknown>> = [ cachedSourceRead(shown.sourceId, ["reader_render_view", shown.extractionId], ()` — const, line 1117
- `const original = pdfView` — const, line 1125
- `const resumedRef = useRef(false)` — const, line 1152
- `const trail = initialSource.besideTrail ?? null` — const, line 1156
- `const activeBlock = useMemo(()` — const, line 1173
- `const pdfHighlights: PdfHighlight[] = useMemo(()` — const, line 1182
- `const list: PdfHighlight[] = []` — const, line 1183
- `const base =` — const, line 1186
- `const placed = highlightFromPlacement(base, a.placement)` — const, line 1188
- `const segments = a.segments.flatMap((s)` — const, line 1193
- `const annotatedSpans = useMemo( ()` — const, line 1200
- `const annotationBySpan = useMemo(()` — const, line 1205
- `const map = new Map<string, MarginAnnotation>()` — const, line 1206
- `const before = map.get(spanId)` — const, line 1210
- `const boundaryBlock = useMemo(()` — const, line 1216
- `const revealedPassages = useMemo(()` — const, line 1218
- `const revealed = new Set(revealedSections)` — const, line 1219
- `const map = new Map<string,` — const, line 1220
- `const revealedGuidanceSpans = useMemo(()` — const, line 1229
- `const protection = (pdfView && pdfView.extractionId === render?.extractionId ? pdfView.protection : null) ?? render?.protection ?? null` — const, line 1234
- `const protectedSelection = selectionProtected(protection, selection)` — const, line 1235
- `const protectionMessage = protectedSelection ? protection?.message ?? "This passage is held out of LearnLoop's models." : null` — const, line 1236
- `const askProtected = groundingProtected(protection, askGroundingSpans(inquiry ? parentExchange : null, selection, activeSpan))` — const, line 1240
- `const askProtectionMessage = askProtected ? protection?.message ?? "This passage is held out of LearnLoop's models." : null` — const, line 1241
- `const editCaptureText = useCallback((text: string)` — const, line 1246
- `const resetCaptureText = useCallback(()` — const, line 1249
- `const saveAnnotationEdit = useCallback(async ()` — const, line 1261
- `const reanchorAnnotation = useCallback(async (annotationId: string)` — const, line 1283
- `const result = await api.readerReanchor(` — const, line 1287
- `const manualAnchorToSelection = useCallback(async (annotationId: string)` — const, line 1304
- `const deleteAnnotation = useCallback(async (annotationId: string)` — const, line 1327
- `const target = annotations.find((a)` — const, line 1328
- `const reading = render ?` — const, line 1329
- `const epoch = sourceEpochRef.current` — const, line 1330
- `const undoRemove = useCallback(async ()` — const, line 1345
- `const last = removed` — const, line 1346
- `const epoch = sourceEpochRef.current` — const, line 1352
- `const result = await api.readerRestoreAnnotation(` — const, line 1354
- `const timer = window.setTimeout(()` — const, line 1367
- `const onKey = (event: KeyboardEvent)` — const, line 1373
- `const target = event.target` — const, line 1376
- `const openAnnotationNote = useCallback((annotationId: string)` — const, line 1384
- `const target = annotations.find((a)` — const, line 1385
- `const windowNotesOnRef = useRef(false)` — const, line 1395
- `const openNewNote = useCallback((annotationId: string | null, spanId: string | null)` — const, line 1399
- `const windowOpenNote = windowed?.openNote ?? null` — const, line 1407
- `const windowOpenNoteRequest = windowed?.openNoteRequest ?? 0` — const, line 1408
- `const openedNote = useRef<string | null>(null)` — const, line 1409
- `const asked = windowOpenNote ? `$` — const, line 1411
- `const renderBlocksBySpanRef = useRef(renderBlocksBySpan)` — const, line 1425
- `const nodesForRange = useCallback((range: Range): Array<` — const, line 1427
- `const container = bodyRef.current` — const, line 1428
- `const nodes: Array<` — const, line 1430
- `const seen = new Set<string>()` — const, line 1431
- `const spanId = el.dataset.spanId` — const, line 1433
- `let intersects = false` — let, line 1435
- `const sub = document.createRange()` — const, line 1442
- `const quote = sub.toString().replace(/\s+/g, " ").trim()` — const, line 1450
- `const block = renderBlocksBySpanRef.current.get(spanId)` — const, line 1455
- `const collectSelectionNodes = useCallback((): Array<` — const, line 1461
- `const sel = window.getSelection()` — const, line 1462
- `const runIntentRef = useRef<(action: ReaderIntentActionDto, text: string, how: IntentRunHow)` — const, line 1470
- `const cancelIntentRunRef = useRef<(cancel: IntentCancel)` — const, line 1471
- `const selectionSpanIds = useMemo( ()` — const, line 1472
- `const intentBox = useIntentBox(` — const, line 1476
- `const openActiveRail = useCallback(()` — const, line 1490
- `const activeCtl = useActiveReading(` — const, line 1493
- `const libraryCtl = useLibraryAsk(` — const, line 1502
- `const keptCtl = useKeptComparisons(` — const, line 1504
- `const notesCtl = useNoteMarks(` — const, line 1506
- `const windowActive = useWindowLifecycle().state === "active"` — const, line 1512
- `const pdfMarks = (): ReadonlyMap<string, ReactNode> | null` — const, line 1521
- `const cues = cueMarksFor("pdf")` — const, line 1522
- `const merged = new Map<string, ReactNode>(cues ?? [])` — const, line 1524
- `const cue = merged.get(spanId)` — const, line 1526
- `const before = merged.get(spanId)` — const, line 1531
- `const comparing = Boolean(render) && !offline && !working && (libraryCtl.open || libraryCompose !== null)` — const, line 1537
- `const sbsRowRef = useRef<HTMLDivElement | null>(null)` — const, line 1540
- `const comparingRowWidth = useRowWidth(sbsRowRef, comparing)` — const, line 1541
- `const comparingStacked = useComparingStacked(comparing, comparingRowWidth, libraryCtl.byPoint)` — const, line 1542
- `const sbs = useSideBySide(` — const, line 1544
- `const node = bodyRef.current?.querySelector(`[data-span-id="$` — const, line 1552
- `const sectionInView = render && currentGuideSection ? `$` — const, line 1564
- `const onSectionRef = useRef(windowed?.onSection)` — const, line 1565
- `const sbsPanes = sbs.panes && !comparing` — const, line 1575
- `const sbsPanesRef = useRef(false)` — const, line 1576
- `const sbsShownRef = useRef(false)` — const, line 1581
- `const sbsRef = useRef(sbs)` — const, line 1583
- `const sbsEscBusyRef = useRef(false)` — const, line 1586
- `const sbsPaneRef = useRef<HTMLDivElement | null>(null)` — const, line 1588
- `const runSideIntentRef = useRef<(action: ReaderIntentActionDto, text: string, how: IntentRunHow)` — const, line 1593
- `const cancelSideIntentRunRef = useRef<(cancel: IntentCancel)` — const, line 1594
- `const sbsSection = sbs.section && sbs.target && sbs.section.sectionId === sbs.target.sectionId ? sbs.section : null` — const, line 1595
- `type BesideRun = |` — type, line 1610
- `const besideSeq = useRef(0)` — const, line 1619
- `const besideRunRef = useRef<(run: BesideRun)` — const, line 1622
- `const besideDroppedRef = useRef<(run: BesideRun)` — const, line 1623
- `const openBesideRef = useRef<(hit:` — const, line 1624
- `const snapshotBesideRef = useRef<(spanId: string)` — const, line 1631
- `const shown = sbsRef.current.target` — const, line 1633
- `const takeBesideBook = useCallback((book: SourceIdentity, spanId: string, run: BesideRun)` — const, line 1637
- `const id = ++besideSeq.current` — const, line 1639
- `const sideExtractionRef = useRef<string | null>(null)` — const, line 1651
- `const checkMeFromSideCue = useCallback((request: CueCheckMeRequest, origin: CueRequestOrigin)` — const, line 1652
- `const side = useSidePane(` — const, line 1657
- `const besideRanRef = useRef(0)` — const, line 1686
- `const handoff = besideHandoff` — const, line 1688
- `const card = openCardRef.current` — const, line 1703
- `const trail = besideTrail(returnStackRef.current)` — const, line 1705
- `const work = handoff.run` — const, line 1714
- `const openComposer = useCallback((anchor: AskAnchor | null)` — const, line 1728
- `const startSbsResize = (event: ReactPointerEvent<HTMLDivElement>)` — const, line 1746
- `const row = sbsRowRef.current` — const, line 1747
- `const rect = row.getBoundingClientRect()` — const, line 1750
- `const move = (moved: PointerEvent)` — const, line 1751
- `const offs: Array<()` — const, line 1754
- `const up = ()` — const, line 1755
- `const touchMain = ()` — const, line 1765
- `const touchedRef = useRef(windowed?.onTouched)` — const, line 1770
- `const pairKeyRef = useRef(windowed?.onPairKey)` — const, line 1772
- `const onKey = (event: KeyboardEvent)` — const, line 1780
- `const target = event.target` — const, line 1782
- `const ctl = sbsRef.current` — const, line 1784
- `const open = ctl.panes || ctl.sheet` — const, line 1785
- `const shown = sbsShownRef.current` — const, line 1786
- `const mod = event.ctrlKey || event.metaKey` — const, line 1787
- `const side = sbsPaneRef.current` — const, line 1804
- `const inSide = target instanceof Element && Boolean(target.closest("[data-side-by-side-pane]"))` — const, line 1805
- `const inMain = target instanceof Node && Boolean(bodyRef.current?.contains(target))` — const, line 1811
- `const askLibraryHere = useCallback((query: string, entry: LibraryAskEntry, spanIds: string[], box = false, anchor?: SourceIdentity)` — const, line 1820
- `const identity = anchor ?? identityOf(render)` — const, line 1827
- `const request =` — const, line 1828
- `const closeLibrary = useCallback(()` — const, line 1833
- `const onKey = (event: KeyboardEvent)` — const, line 1840
- `const onMouseUp = useCallback(()` — const, line 1850
- `const sel = window.getSelection()` — const, line 1851
- `const quote = selectionQuote(sel.getRangeAt(0), sel.toString()).replace(/\s+/g, " ").trim()` — const, line 1855
- `const nodes = collectSelectionNodes()` — const, line 1857
- `const domBoxesRef = useRef<number[][]>([])` — const, line 1886
- `const domDragRef = useRef<` — const, line 1887
- `const domPointFromClient = useCallback((clientX: number, clientY: number): [number, number] | null` — const, line 1889
- `const host = bodyRef.current` — const, line 1890
- `const rect = host.getBoundingClientRect()` — const, line 1892
- `const onBodyMouseDown = useCallback( (event: React.MouseEvent)` — const, line 1896
- `const target = event.target as Node` — const, line 1900
- `const point = domPointFromClient(event.clientX, event.clientY)` — const, line 1902
- `const domDrafting = domDraft !== null` — const, line 1914
- `const rectFrom = (drag:` — const, line 1917
- `const onMove = (event: MouseEvent)` — const, line 1923
- `const drag = domDragRef.current` — const, line 1924
- `const point = domPointFromClient(event.clientX, event.clientY)` — const, line 1926
- `const onUp = (event: MouseEvent)` — const, line 1929
- `const drag = domDragRef.current` — const, line 1930
- `const point = domPointFromClient(event.clientX, event.clientY)` — const, line 1934
- `const rect = rectFrom(drag, point)` — const, line 1936
- `const next = [...domBoxesRef.current, rect]` — const, line 1939
- `const offs = [hub.listen("window", "mousemove", onMove), hub.listen("window", "mouseup", onUp)]` — const, line 1945
- `const resolveDomBoxes = useCallback((boxes: number[][]): Array<` — const, line 1952
- `const host = bodyRef.current` — const, line 1953
- `const hostRect = host.getBoundingClientRect()` — const, line 1955
- `const clientBoxes = boxes.map((b)` — const, line 1956
- `const nodes: Array<` — const, line 1962
- `const seen = new Set<string>()` — const, line 1963
- `const spanId = el.dataset.spanId` — const, line 1965
- `const elRect = el.getBoundingClientRect()` — const, line 1967
- `const touches = clientBoxes.some( (b)` — const, line 1968
- `const words: string[] = []` — const, line 1972
- `const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT)` — const, line 1973
- `const text = node as Text` — const, line 1975
- `const wordPattern = /\S+/g` — const, line 1976
- `let match: RegExpExecArray | null` — let, line 1977
- `const range = document.createRange()` — const, line 1979
- `const rects = Array.from(range.getClientRects()).filter((r)` — const, line 1982
- `const cx = (Math.min(...rects.map((r)` — const, line 1984
- `const cy = (Math.min(...rects.map((r)` — const, line 1985
- `const quote = words.join(" ").replace(/\s+/g, " ").trim()` — const, line 1989
- `const commitDomBoxes = useCallback(()` — const, line 1998
- `const boxes = domBoxesRef.current` — const, line 1999
- `const nodes = resolveDomBoxes(boxes)` — const, line 2001
- `const quote = nodes.map((n)` — const, line 2007
- `const commitDomBoxesRef = useRef(commitDomBoxes)` — const, line 2016
- `const clearDomBoxes = ()` — const, line 2024
- `const onKeyDown = (event: KeyboardEvent)` — const, line 2030
- `const onKeyUp = (event: KeyboardEvent)` — const, line 2035
- `const onBlur = ()` — const, line 2041
- `const offs = [ hub.listen("window", "keydown", onKeyDown), hub.listen("window", "keyup", onKeyUp), hub.listen("window", "blur", onBlur), ]` — const, line 2042
- `const openDomTagMenu = useCallback( (request: TagMenuRequest)` — const, line 2061
- `const point = domPointFromClient(request.x, request.y)` — const, line 2063
- `const insideCommittedBox = point !== null && domBoxesRef.current.some( (box)` — const, line 2064
- `const decideProposal = useCallback(async (proposalId: string, decision: "accept" | "reject")` — const, line 2085
- `const retryRequest = useCallback(async (requestId: string)` — const, line 2098
- `const optimisticSegments = useCallback( (nodes: string | Array<string |` — const, line 2112
- `const list = Array.isArray(nodes) ? nodes : [nodes]` — const, line 2114
- `const spanId = typeof node === "string" ? node : node.spanId` — const, line 2116
- `const geometry = pdfView?.blocks.find((b)` — const, line 2117
- `const offsets = typeof node === "string" || typeof node.start !== "number" || typeof node.end !== "number" ?` — const, line 2118
- `const tagCapture = useCallback( async (action: string, target: TagMenuRequest)` — const, line 2130
- `const displayQuote = target.quote ?? WHOLE_BLOCK_QUOTE` — const, line 2134
- `const quotedNodes = (()` — const, line 2139
- `const multi = collectSelectionNodes()` — const, line 2142
- `const optimisticIds = quotedNodes ?? [target.spanId]` — const, line 2145
- `const nodes = quotedNodes ?? [` — const, line 2155
- `const receipt = await api.readerCapture(` — const, line 2156
- `const handler = (event: KeyboardEvent)` — const, line 2183
- `const clearSelection = useCallback(()` — const, line 2194
- `const railHostTab = windowed?.railHost?.tab ?? null` — const, line 2206
- `const windowExtraction = render?.extractionId ?? null` — const, line 2207
- `const onWindowTitle = windowed?.onTitle` — const, line 2212
- `const onWindowStatus = windowed?.onStatus` — const, line 2216
- `const windowWhere = currentGuideSection ? sectionWords(currentGuideSection.label) : null` — const, line 2217
- `const onWindowMediaReady = windowed?.onMediaReady` — const, line 2221
- `const onWindowJumpReady = windowed?.onJumpReady` — const, line 2227
- `const checkHeld = useCheckHeld()` — const, line 2237
- `const readingPathsOn = (Boolean(contract?.readingPaths) || Boolean(guidePlan?.sections.length)) && !offline` — const, line 2239
- `const onKey = (event: KeyboardEvent)` — const, line 2249
- `const onWindowInquiryReady = windowed?.onInquiryReady` — const, line 2258
- `const onWindowPenSurface = windowed?.onPenSurface` — const, line 2281
- `const penTextShown = Boolean(render) && !(pdfView && surface === "pdf")` — const, line 2282
- `const penSourceId = render?.sourceId ?? null` — const, line 2286
- `const penRevisionId = render?.revisionId ?? null` — const, line 2287
- `const penExtractionId = render?.extractionId ?? null` — const, line 2288
- `const penRenderViewId = render?.renderViewId ?? null` — const, line 2289
- `const body = bodyRef.current` — const, line 2291
- `const jumpToAnnotation = useCallback( (a: MarginAnnotation)` — const, line 2307
- `const segment = a.segments.find((s)` — const, line 2309
- `const el = bodyRef.current?.querySelector(`[data-span-id="$` — const, line 2316
- `const alsoKeyRef = useRef<()` — const, line 2326
- `const onKey = (event: KeyboardEvent)` — const, line 2334
- `const target = event.target` — const, line 2337
- `const tabs: ReaderRailTab[] = ["guide", "ask", "notes"]` — const, line 2339
- `const startCompareRef = useRef<(request: CompareRequest)` — const, line 2365
- `const sideAnchor = Boolean(side.extractionId) && side.extractionId === request.extractionId` — const, line 2368
- `const request = compareWaitsForWork` — const, line 2375
- `const sideMarksChanged = side.marksChanged` — const, line 2385
- `const captureIn = useCallback(async (target: PaneCaptureTarget, what:` — const, line 2386
- `const common =` — const, line 2391
- `const receipt: ReaderPresetReceiptDto = "preset" in what ? await api.readerInvokePreset(` — const, line 2396
- `const drained = await api.readerDrainOutbox()` — const, line 2407
- `const invokePreset = useCallback( // RW1b: the intent box passes its own words as the annotation's learner // text, and names the intention and entry in the funnel event. // Reader CA6b: `target` is side by side's second pane (its book, revision, // reading a…` — const, line 2428
- `const note_ = learnerTextOverride ?? note` — const, line 2436
- `const nodes = selectionNodes(selection)` — const, line 2437
- `const editedText = selection.editedText?.trim()` — const, line 2438
- `const receipt = await api.readerInvokePreset(` — const, line 2450
- `const drained = await api.readerDrainOutbox()` — const, line 2474
- `const captureHighlight = useCallback(async (learnerTextOverride?: string, meta?: Record<string, unknown>, target?: PaneCaptureTarget): Promise<string | null>` — const, line 2497
- `const note_ = learnerTextOverride ?? note` — const, line 2501
- `const nodes = selectionNodes(selection)` — const, line 2502
- `const receipt = await api.readerCapture(` — const, line 2515
- `const currentHighlight = selection && selectionHighlight && selectionActions.includes("highlight") && selectionHighlight.spanId === selection.spanId && selectionHighlight.quote === selection.quote ? selectionHighlight : null` — const, line 2545
- `const saveHighlightNote = useCallback(async ()` — const, line 2550
- `const target = currentHighlight` — const, line 2551
- `const words = note.trim()` — const, line 2552
- `const learnerText = target.saved.trim() ? `$` — const, line 2554
- `const typed = note` — const, line 2555
- `const kept = ()` — const, line 2556
- `const annotationId = target.annotationId` — const, line 2567
- `const pauseArc = useCallback(async ()` — const, line 2584
- `const next = await api.readerArc(` — const, line 2588
- `const setArcPolicy = useCallback( async (policy: string)` — const, line 2595
- `const next = await api.readerArc(` — const, line 2600
- `const importJobRef = useRef<` — const, line 2612
- `const importExercise = useCallback(async (target?: PaneCaptureTarget): Promise<string | null>` — const, line 2615
- `const nodes = target ? target.nodes : selectionNodes(selection!)` — const, line 2617
- `const editedText = target ? undefined : selection!.editedText?.trim()` — const, line 2618
- `const receipt = await api.readerImportExercise(target ?` — const, line 2621
- `const exerciseImportBatchId = exerciseImport?.batchId ?? null` — const, line 2669
- `const exerciseImportActive = exerciseImport != null && ["queued", "running", "blocked"].includes(exerciseImport.status)` — const, line 2670
- `const timer = setInterval(async ()` — const, line 2674
- `const status = await api.readerExerciseImportStatus(` — const, line 2676
- `const job = importJobRef.current` — const, line 2677
- `const waited = Date.now() - job.startedAt` — const, line 2680
- `const saveOwnQuestion = useCallback(async ()` — const, line 2707
- `const saved = await api.readerAuthorQA(` — const, line 2715
- `const runCoach = useCallback(async ()` — const, line 2736
- `const lint = await api.readerCoachLint(` — const, line 2739
- `const changeMode = useCallback( async (next: string)` — const, line 2750
- `const previous = mode` — const, line 2752
- `const version = ++modeSaveVersionRef.current` — const, line 2755
- `const changeAnswerMode = useCallback( async (next: string)` — const, line 2766
- `const answerModeNext = next as ReaderAnswerMode` — const, line 2768
- `const previous = answerMode` — const, line 2769
- `const version = ++answerModeSaveVersionRef.current` — const, line 2772
- `const sendQuestionControl = useCallback( async (control: string)` — const, line 2788
- `const renderInquiryTop = useCallback((root: ReaderExchange)` — const, line 2803
- `const line = reconnect && reconnect.rootId === root.id && !muted ? ( <ReconnectLine placement="rail" question=` — const, line 2806
- `const check = inquiryChecks[root.id]` — const, line 2816
- `const inlineCheckSpans = useRef(new Map<string, string>())` — const, line 2846
- `const inlineReconnect = reconnect && reconnect.inline && !muted ? ( <ReconnectLine placement="inline" question=` — const, line 2847
- `const inlineCheckRoot = windowed && !windowed.railHost ? [...inlineCheckSpans.current.keys()].find((rootId)` — const, line 2860
- `const inlineCheck = inlineCheckRoot ? (()` — const, line 2863
- `const check = inquiryChecks[inlineCheckRoot]` — const, line 2864
- `const inlineInquiry = inlineReconnect && reconnect ?` — const, line 2889
- `const chooseDisposition = useCallback( async (d: ReaderDisposition)` — const, line 2891
- `const openLibraryHit = (hit: Pick<LibraryHitDto, "sourceId" | "extractionId" | "spanId">, pinned?: ReaderRenderViewDto): Promise<OpenOutcome>` — const, line 2910
- `const card = (library ?? []).find((candidate)` — const, line 2920
- `const spanId = readingSpan ?? activeSpan` — const, line 2923
- `const onOriginal = pdfView && surface === "pdf" && !offline` — const, line 2949
- `const epoch = sourceEpochRef.current` — const, line 2962
- `const sameBook = Boolean(render && sourceId === render.sourceId)` — const, line 2965
- `const card = (library ?? []).find((candidate)` — const, line 2966
- `const landed = await api.readerSavedPlace(` — const, line 2971
- `const landing = await api.readerRenderView(` — const, line 2985
- `const openFollowedFigure = (figure: CorrespondentFigureDto, hit: CorrespondentSectionDto)` — const, line 2995
- `const here = readingSpan && currentGuideSection.spanIds.includes(readingSpan) ? readingSpan : currentGuideSection.startSpanId` — const, line 2997
- `const compareFoundSection = (hit: CorrespondentSectionDto)` — const, line 3012
- `const here = readingSpan && currentGuideSection.spanIds.includes(readingSpan) ? readingSpan : currentGuideSection.startSpanId` — const, line 3014
- `const hideAlsoInBooks = (scope: "book" | "everywhere")` — const, line 3037
- `const before = alsoPrefs ??` — const, line 3039
- `const base = contract` — const, line 3046
- `const makeExplorable = (target: Pick<LibraryHitDto, "sourceId" | "extractionId" | "spanId">, origin: "library" | "tutor", offerRef: string): Promise<ExplorableOutcome>` — const, line 3063
- `let settle: (outcome: ExplorableOutcome)` — let, line 3070
- `const settled = new Promise<ExplorableOutcome>((resolve)` — const, line 3071
- `const press: OfferedPress =` — const, line 3072
- `const peekWorkbenchPassage = (spanId: string, target?: PassageTarget)` — const, line 3091
- `const exerciseSettings = libraryCtl.enabled ? contract?.libraryExercises ?? null : null` — const, line 3102
- `const exerciseCard = (sourceId: string | null)` — const, line 3103
- `const useExercise = (candidate: ExerciseCandidate)` — const, line 3107
- `const card = exerciseCard(candidate.sourceId ?? render?.sourceId ?? null)` — const, line 3108
- `const openExerciseInBook = (candidate: ExerciseCandidate)` — const, line 3117
- `const sourceId = candidate.sourceId ?? render?.sourceId ?? null` — const, line 3118
- `const exerciseProps: LibraryExercisesProps | null = exerciseSettings ?` — const, line 3121
- `const wbActive = wbCtl.active` — const, line 3158
- `const wbStacked = working && wbCtl.narrow` — const, line 3159
- `const wbBookHidden = Boolean(wbActive && !wbActive.session.sourceVisible)` — const, line 3162
- `const wbSourceShown = !wbStacked || wbCtl.sheetOpen` — const, line 3163
- `const wbOpenSessions = wbCtl.enabled ? wbCtl.sessions.filter((entry)` — const, line 3164
- `const wbResumeBySpan = new Map<string, (typeof wbOpenSessions)[number]>()` — const, line 3165
- `const first = entry.spanIds[0]` — const, line 3167
- `const wbLabel = (stem: string)` — const, line 3170
- `const title = problemTitle(stem)` — const, line 3171
- `const tryPathExercise = (exercise: ReadingPathExerciseDto)` — const, line 3176
- `const workThroughSelection = ()` — const, line 3184
- `const nodes = selectionNodes(selection)` — const, line 3186
- `const editedText = selection.editedText?.trim()` — const, line 3187
- `const foldBlocks = contract?.activeReading?.foldBlocks ?? 3` — const, line 3204
- `const localFold = (spanIds: string[]): string[]` — const, line 3205
- `const positions = spanIds.map((spanId)` — const, line 3206
- `const last = Math.max(...positions)` — const, line 3208
- `const mainPane: IntentPane =` — const, line 3217
- `const sidePane: IntentPane | null = side.extractionId ?` — const, line 3226
- `const sideMeta = (pane: IntentPane): Record<string, string>` — const, line 3236
- `const runIntentIn = (pane: IntentPane, action: ReaderIntentActionDto, text: string, how: IntentRunHow): Promise<IntentRunHandle | null> | void` — const, line 3238
- `const meta =` — const, line 3239
- `const effect = action.effect` — const, line 3240
- `const noteText = !action.model && intentContract && onlyNamesAnAction(text, [...intentContract.palette, ...intentContract.notesPalette]) ? "" : text` — const, line 3244
- `const sideSection = pane.side?.section ?? null` — const, line 3246
- `const anchor: AskAnchor =` — const, line 3252
- `const spanId = pane.spanIds[0] ?? activeSpan ?? readingSpan` — const, line 3280
- `const target = pane.side.target` — const, line 3304
- `const writeNote = effect.note === true && !noteText.trim()` — const, line 3311
- `const target = pane.side.target` — const, line 3319
- `const noteSpan = selection ? selectionNodes(selection)[0]?.spanId ?? selection.spanId : null` — const, line 3323
- `const target = pane.side.target` — const, line 3331
- `const target = pane.side.target` — const, line 3341
- `const bound = wbCtl.active?.session.practiceItemId ? wbCtl.active.session.sessionId : null` — const, line 3386
- `const request: CompareRequest =` — const, line 3387
- `const region = pane.region` — const, line 3423
- `const words = text?.trim()` — const, line 3424
- `const sideShows = (extractionId: string, spanId: string): boolean` — const, line 3445
- `const checkBeside = (book: SourceIdentity, spanId: string, practiceItemId: string, proposalId: string | null)` — const, line 3448
- `const workThroughImported = (item:` — const, line 3453
- `const imported = exerciseImport` — const, line 3454
- `const spanIds = imported?.spanIds ?? (activeSpan ? [activeSpan] : [])` — const, line 3455
- `const settleShowMeLine = (key: string, patch: Partial<ShowMeLine>)` — const, line 3463
- `const requestShowMe = (ctl: FiguresCtl, run: Extract<BesideRun,` — const, line 3466
- `const key = run.lineKey` — const, line 3467
- `const runOnBook = (about: AskAbout, run: Extract<BesideRun,` — const, line 3479
- `const showMeFromAsk = ()` — const, line 3504
- `const goal = question.trim()` — const, line 3505
- `const about = parentExchange ? parentExchange.about ?? null : askComposerAnchor?.about ?? null` — const, line 3506
- `const home = parentExchange?.spanId ?? (about ? askComposerAnchor?.spanId : undefined) ?? selectionSpanIds[selectionSpanIds.length - 1] ?? readingSpan ?? activeSpan` — const, line 3507
- `const key = `show_me:$` — const, line 3510
- `const run =` — const, line 3513
- `const cancelIntentIn = (pane: IntentPane, cancel: IntentCancel)` — const, line 3522
- `const kind = cancel.action.effect.kind` — const, line 3523
- `const annotationId = handle.annotationId` — const, line 3530
- `const batchId = handle.importBatchId` — const, line 3547
- `const leaveWorkbench = (session: Parameters<typeof wbCtl.close>[0], abandonedNow = false, generation?: number)` — const, line 3561
- `const spanId = wbCtl.close(session,` — const, line 3563
- `const pickLibraryPractice = (item: ProposedItemDto, proposalId: string | null)` — const, line 3569
- `const card = openCardRef.current` — const, line 3570
- `const asked = libraryCtl.state?.request` — const, line 3574
- `const resumeMark = (spanId: string | null | undefined)` — const, line 3582
- `const entry = spanId ? wbResumeBySpan.get(spanId) : undefined` — const, line 3583
- `const verb = entry.status === "abandoned" ? "Reopen" : "Resume"` — const, line 3585
- `const placeRail = (rail: ReactNode): ReactNode` — const, line 3604
- `const host = windowed.railHost` — const, line 3606
- `const overDesk = (menu: ReactNode): ReactNode` — const, line 3615
- `const doseOfferNode = render ? ( <DoseOffer extractionId=` — const, line 3618
- `const wrapUpNode = recapCtl.wrapUpOpen ? ( <WrapUpPanel wrapUp=` — const, line 3637
- `const params = (action.params ??` — const, line 3649
- `const recapCardNode = recapCtl.recap ? ( <RecapCard recap=` — const, line 3658
- `const windowNotesOn = Boolean(windowed) && !(railOnScreen && railTab === "notes") && !offline` — const, line 3683
- `const annotationsBySpan = new Map<string, MarginAnnotation[]>()` — const, line 3685
- `const spanId = annotation.annotationId ? placedSpanIds(annotation)[0] : undefined` — const, line 3688
- `const windowNotesList = windowNotesSpan ? annotationsBySpan.get(windowNotesSpan) ?? [] : []` — const, line 3692
- `const windowNotesCard = windowNotesOn && windowNotesSpan && windowNotesList.length ? ( <div role="group" aria-label="your notes on this passage" data-window-notes="" style=` — const, line 3693
- `const windowNoteMark = (spanId: string | null | undefined): ReactNode` — const, line 3719
- `const windowActiveCard = windowed && activeReadingOn && (activeCtl.active || activeCtl.another) && !(railOnScreen && railTab === "notes") ? ( <div data-window-active-reading="" style=` — const, line 3738
- `const windowActiveSpans = activeCtl.another ? activeCtl.another.spanIds : activeCtl.active?.anchorSpanIds ?? []` — const, line 3743
- `const windowActiveSpan = windowActiveCard ? windowActiveSpans[windowActiveSpans.length - 1] ?? null : null` — const, line 3744
- `const windowChecksOn = Boolean(windowed) && !guideOnScreen && !windowGuideOpen && boundaryChecksAvailable && !working` — const, line 3750
- `const pdfChecksInWindow = windowChecksOn && Boolean(pdfView) && surface === "pdf" && !offline` — const, line 3751
- `const focusedPdfCheck = openQuestionSections.find((section)` — const, line 3752
- `const pdfCheck = pdfChecksInWindow ? focusedPdfCheck ?? pdfOfferSection : null` — const, line 3753
- `const pdfCheckExpanded = pdfCheck !== null && focusedPdfCheck?.id === pdfCheck.id && expandedPdfCheck === pdfCheck.id` — const, line 3754
- `const openCheckIds = new Set(openQuestionSections.map((section)` — const, line 3755
- `const windowCheckAt = new Map<string, ReaderGuideSectionDto>()` — const, line 3756
- `const windowChecks = (spanId: string | null | undefined): ReactNode` — const, line 3763
- `const section = spanId ? windowCheckAt.get(spanId) : undefined` — const, line 3764
- `const windowAuthoringCard = Boolean(windowed) && authoringOpen && authoringSpanId && !(railOnScreen && railTab === "notes") && !offline ? ( <div role="group" aria-label="your own question" data-window-authoring="" style=` — const, line 3784
- `const windowPathShown = Boolean(windowed && windowPathOpen && readingPathsOn && render && !working && !checkHeld && !isPaused(sourceLifecycleState))` — const, line 3806
- `const windowGuideShown = windowGuideOpen && !guideOnScreen && !checkHeld && !working` — const, line 3807
- `const windowTopShown = windowGuideShown || Boolean(recapInWindow && !working && ((recapCtl.wrapUpOpen && !drainHost) || (recapCtl.recap && !muted)))` — const, line 3808
- `const windowInlineNotes = [ ...(windowActiveCard && windowActiveSpan ? [` — const, line 3809
- `const windowPath = windowPathShown && render ? ( <ReadingPathCard extractionId=` — const, line 3815
- `const pages = pdfView?.pageSpans ?? pdfView?.blocks` — const, line 3830
- `const first = pages?.find((entry)` — const, line 3831
- `const last = pages?.find((entry)` — const, line 3832
- `const cue = blocks.find((block)` — const, line 3834
- `const start = cue?.match(/^t=(\d+(?:\.\d+)?)-/)?.[1]` — const, line 3835
- `const seconds = Math.floor(Number(start))` — const, line 3837
- `const windowPathHost = windowPath ? bodyRef.current?.closest(".desk-shell") : null` — const, line 3864
- `const guideHeader = (!windowed || guideOnScreen) && ((recapCtl.wrapUpOpen && !drainHost) || (recapCtl.recap && !muted)) ? ( <>` — const, line 3869
- `const guideFooter = cueCtl.cues ? ( <CueFooter density=` — const, line 3875
- `const guideRail = (visible: boolean, inWindow: boolean): ReactNode` — const, line 3885
- `const target = event.target` — const, line 4102
- `const isSection = (block.blockType ?? "") === "Section"` — const, line 4364
- `const active = activeSpan === block.spanId` — const, line 4365
- `const guidePassage = block.spanId ? revealedPassages.get(block.spanId) : undefined` — const, line 4366
- `const cueMark = block.spanId ? cueCtl.markOn(block.spanId) : null` — const, line 4367
- `const endSection = block.spanId ? guideSectionByEnd.get(block.spanId) : undefined` — const, line 4368
- `const skimStyle = flow?.skimEnabled && flow.skimFacets && flow.activeSkimFacets ? skimStyleForSpan(block.spanId, flow.skimFacets, flow.activeSkimFacets, true) : undefined` — const, line 4369
- `const spanFormulaDag = block.spanId && flow?.openFormulaDags ? flow.openFormulaDags[block.spanId] : undefined` — const, line 4372
- `const spanSymbolGloss = block.spanId && flow?.activeSymbolGloss?.spanId === block.spanId ? flow.activeSymbolGloss.entry : null` — const, line 4373
- `const spanFluidPeek = block.spanId && flow?.activeFluidPeek?.anchorSpanId === block.spanId ? flow.activeFluidPeek.peek : null` — const, line 4374
- `const spanCheckpoint = block.spanId && flow?.checkpointSection?.endSpanId === block.spanId ? flow.checkpointSection : null` — const, line 4375
- `const endQuestionAvailable = Boolean(endSection && endSection.question?.readingPhase === "after_section" && offeredCheckSections.has(endSection.id))` — const, line 4377
- `const folded = Boolean(block.spanId && activeCtl.folded.has(block.spanId))` — const, line 4381
- `const firstFolded = folded && !(i > 0 && blocks[i - 1].spanId && activeCtl.folded.has(blocks[i - 1].spanId ?? ""))` — const, line 4382
- `const offerSection = endSection && !muted && !dismissedSections.includes(endSection.id) && !completedSections.includes(endSection.id) && ((endQuestionAvailable && endSection.question !== null) || endSection.suggestedPassages.length > 0)` — const, line 4383
- `const sel = window.getSelection()` — const, line 4408
- `const quote = sel && !sel.isCollapsed ? sel.toString().replace(/\s+/g, " ").trim() : ""` — const, line 4409
- `const cue = side.cues.markOn(spanId)` — const, line 4574
- `const node = sbsPaneRef.current?.querySelector(`[data-sbs-span="$` — const, line 4602
- `const node = sbsPaneRef.current?.querySelector(`[data-sbs-span="$` — const, line 4625
- `const active = railTab === tab` — const, line 4729
- `const waiting = tab === "guide" && pendingQuickCheckCount > 0` — const, line 4733
- `const marked = tab === "ask" && askTabMarked && !active` — const, line 4734
- `const run =` — const, line 4985
- `const book = exchange?.about ?? render` — const, line 4994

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
- [[Reference/Desktop/TypeScript/app/todayCause|src/app/todayCause.ts]] — import-or-re-export; imports `bookQuestionsLine`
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
- [[Reference/Desktop/TypeScript/screens/reader/bookCardWatch|src/screens/reader/bookCardWatch.ts]] — import-or-re-export; imports `useBookCardWatch`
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
