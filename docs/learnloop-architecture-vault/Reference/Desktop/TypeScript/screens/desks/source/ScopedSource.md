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
| Source lines | 5123 |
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

- `export const READER_MODE_OPTIONS = [` — const, line 119
- `export const CHECK_REFRESH_FAILED_WORDS = "couldn't read this book again after your check"` — const, line 145
- `export const SIDE_PATH_COPY =` — const, line 207
- `export interface SourceFlowProps` — interface, line 229
- `export function ScopedSource(` — function, line 258

## Internal implementation anchors

- `function sameBlocks(a: ReaderRenderViewDto, b: ReaderRenderViewDto): boolean` — function, line 114
- `const NO_SECTIONS: never[] = []` — const, line 118
- `const TAG_ACTIONS: Array<` — const, line 128
- `const WHOLE_BLOCK_QUOTE = "(whole block)"` — const, line 135
- `type ReaderRailTab = "guide" | "ask" | "notes"` — type, line 136
- `const HEALTH_COLOR: Record<string, "green" | "amber" | "pink" | "slate"> =` — const, line 137
- `const FIGURE_PAGE_NOT_OPENED = "That page couldn't be opened."` — const, line 146
- `type OpenOutcome = "opened" | "preparing" | "not_opened"` — type, line 148
- `interface OfferedPress` — interface, line 151
- `const OFFER_OUTCOME: Record<FigureRequestOutcome, ExplorableOutcome> =` — const, line 161
- `const BADGED_HEALTH = new Set(["suspect", "failed"])` — const, line 166
- `interface RemovedAnnotation` — interface, line 169
- `const UNDO_REMOVE_MS = 10_000` — const, line 178
- `interface SelectionHighlight` — interface, line 180
- `function newKey(): string` — function, line 186
- `function identityOf(view: Pick<ReaderRenderViewDto, "sourceId" | "revisionId" | "extractionId">): SourceIdentity` — function, line 194
- `function sectionIdentity(section:` — function, line 198
- `function RailScope(` — function, line 202
- `const lifecycle = useWindowLifecycle()` — const, line 203
- `const mainPaneOwnsCueKey = (event: KeyboardEvent): boolean` — const, line 213
- `interface IntentPane` — interface, line 217
- `const hub = useListenerHub()` — const, line 294
- `const windowPaused = useWindowPaused()` — const, line 296
- `const contractQuery = useCachedQuery(["reader_prompt_contract"], ()` — const, line 300
- `const contract: ReaderPromptContractDto | null = contractQuery.data ?? null` — const, line 304
- `const offline = false` — const, line 310
- `const libraryQuery = useCachedQuery(["get_source_library"], ()` — const, line 315
- `const sidecarDown = libraryQuery.data === undefined && libraryQuery.error !== null` — const, line 316
- `const library: SourceLibraryCard[] | null = libraryQuery.data?.sources ?? (sidecarDown ? [] : null)` — const, line 317
- `const bookCard = render ? library?.find((card)` — const, line 321
- `const bookQuestions = useMemo(()` — const, line 322
- `const bookQuestionsWaiting = bookQuestions?.waiting === true` — const, line 323
- `const refetchLibrary = libraryQuery.refetch` — const, line 324
- `const timer = window.setInterval(()` — const, line 327
- `const openingRef = useRef<string | null>(null)` — const, line 335
- `const savingHighlightNote = useRef(false)` — const, line 347
- `const hostedRailTab = useRef<"guide" | "notes" | null>(windowed?.railHost?.tab ?? null)` — const, line 354
- `const askPanelOn = algoConfig().ask !== null` — const, line 365
- `const storedStyle = useStoredHelpStyle()` — const, line 366
- `const answerMode: ReaderAnswerMode = askPanelOn ? STYLE_ANSWER_MODE[storedStyle] : answerModeChosen` — const, line 367
- `const pdfViewRequestRef = useRef(0)` — const, line 389
- `const pdfCheckPanelId = useId()` — const, line 392
- `const sourceEpochRef = useRef(0)` — const, line 415
- `const railCollapsed = false` — const, line 422
- `const bodyRef = useRef<HTMLDivElement | null>(null)` — const, line 423
- `const railRef = useRef<HTMLDivElement | null>(null)` — const, line 424
- `const paneRef = useRef<PdfReaderPaneHandle | null>(null)` — const, line 425
- `const watchRef = useRef<WatchPanelHandle | null>(null)` — const, line 426
- `const askComposerRef = useRef<HTMLTextAreaElement | null>(null)` — const, line 427
- `const modeSaveVersionRef = useRef(0)` — const, line 428
- `const answerModeSaveVersionRef = useRef(0)` — const, line 429
- `const enabled = contract?.readerEnabled ?? true` — const, line 445
- `const inquiry = contract?.inquiryEnabled === true` — const, line 448
- `const muted = inquiry && mode === "skim"` — const, line 451
- `const intentContract = inquiry && !offline ? contract?.intent ?? null : null` — const, line 454
- `const activeReadingOn = inquiry && !offline && Boolean(contract?.activeReading)` — const, line 455
- `const openFigureSource = useRef<((extractionId: string, spanId: string)` — const, line 459
- `const figureOpenSource = useCallback((extractionId: string, spanId: string)` — const, line 460
- `const figuresCtl = useFigures(` — const, line 461
- `const figureOffersOn = Boolean(contract?.figures?.offers) && !offline` — const, line 467
- `const showMeOn = Boolean(contract?.figures?.showMe) && !offline` — const, line 471
- `const waitingOfferRef = useRef<OfferedPress | null>(null)` — const, line 477
- `const lapseOffered = useCallback((press: OfferedPress, outcome: ExplorableOutcome)` — const, line 482
- `const press = offeredFigure` — const, line 489
- `const open = render?.extractionId ?? null` — const, line 491
- `const readerTutor = contract?.readerTutor ?? null` — const, line 514
- `const askWorkbenchSessionRef = useRef<string | null>(null)` — const, line 516
- `const askPersonalizedOn = askPersonalized ?? readerTutor?.personalizedDefault ?? true` — const, line 521
- `const askPersonalizedRef = useRef<boolean | null>(null)` — const, line 522
- `const askComposerAnchorRef = useRef<AskAnchor | null>(null)` — const, line 527
- `const blocks: ReaderRenderBlockDto[] = useMemo( ()` — const, line 533
- `const renderBlocksBySpan = useMemo( ()` — const, line 537
- `const visit = useReaderVisit(` — const, line 543
- `const showGuideRail = useCallback(()` — const, line 549
- `const progress = useReadingProgress(` — const, line 552
- `const doseVisitId = useCallback(()` — const, line 569
- `const annotationSourceId = render?.sourceId ?? null` — const, line 574
- `const annotationExtractionId = render?.extractionId ?? null` — const, line 575
- `const refreshAnnotations = useCallback(async ()` — const, line 576
- `const render =` — const, line 578
- `const epoch = sourceEpochRef.current` — const, line 579
- `const result = await cachedSourceRead( render.sourceId, ["reader_source_annotations", render.sourceId, render.extractionId], ()` — const, line 583
- `const rows = (result.annotations as Array<Record<string, unknown>>) ?? []` — const, line 590
- `const version = (r.version as Record<string, unknown>) ??` — const, line 593
- `const segments = (r.segments as Array<Record<string, unknown>>) ?? []` — const, line 594
- `const anchor = (r.anchor as Record<string, unknown>) ??` — const, line 595
- `const annotation = (r.annotation as Record<string, unknown>) ??` — const, line 596
- `const placement = r.placement as ReaderAnnotationPlacementDto | undefined` — const, line 597
- `let page: number | null = null` — let, line 607
- `let bbox: number[] | null = null` — let, line 608
- `const geometry = s.geometryJson ? (JSON.parse(String(s.geometryJson)) as` — const, line 610
- `const openSourceRef = useRef<((card: SourceLibraryCard, jumpSpan?: string, options?:` — const, line 630
- `const openCardRef = useRef<SourceLibraryCard | null>(null)` — const, line 656
- `const openExtractionRef = useRef<string | null>(null)` — const, line 658
- `const reloadGuidePlan = useCallback(async ()` — const, line 660
- `const extractionId = render.extractionId` — const, line 662
- `const plan = await readGuidePlan(render.sourceId, extractionId,` — const, line 664
- `const spanOrder = useMemo( ()` — const, line 677
- `const cueSurface = watch ? "watch" : pdfView && surface === "pdf" && !offline ? "pdf" : render && !watchLoading ? "text" : "none"` — const, line 681
- `const checkMeFromCue = useCallback((request: CueCheckMeRequest, origin: CueRequestOrigin)` — const, line 684
- `const card = openCardRef.current` — const, line 685
- `const wbProps = useMemo<ReaderWorkbenchProps | undefined>(()` — const, line 695
- `const submitted = workbench?.onSubmitted` — const, line 696
- `const trail = besideTrail(returnStackRef.current)` — const, line 701
- `const wbCtl = useReaderWorkbench(` — const, line 706
- `const workOnPad = windowed?.onWorkOnPad ?? null` — const, line 715
- `const active = wbCtl.active` — const, line 717
- `const working = wbCtl.active !== null && !workOnPad` — const, line 726
- `const alsoOn = Boolean(contract?.correspondence?.alsoInBooks) && !offline` — const, line 730
- `const alsoHidden = alsoPrefs ? alsoPrefs.everywhere || Boolean(render && alsoPrefs.sources.includes(render.sourceId)) : Boolean(contract?.correspondence?.hiddenEverywhere) || Boolean(render && (contract?.correspondence?.hiddenSources ?? []).includes(render.so…` — const, line 735
- `const peekCrumbShown = alsoPeek ?? findPeek` — const, line 745
- `const pathRefreshKey = readingPathRefreshKey(` — const, line 760
- `const tryFirstRef = useRef<((spanId: string)` — const, line 774
- `const cueCtl = useReaderCues(` — const, line 775
- `const recapCtl = useReaderRecap(` — const, line 790
- `const sourceLifecycleState = useWindowLifecycle().state` — const, line 806
- `const railOnScreen = windowed ? Boolean(windowed.railHost) && !isPaused(windowed.railHost?.lifecycle.state ?? "hidden") : !isPaused(sourceLifecycleState)` — const, line 807
- `const guideOnScreen = railOnScreen && railTab === "guide"` — const, line 811
- `const recapInWindow = Boolean(windowed) && !guideOnScreen` — const, line 812
- `const recapShown = Boolean(railOnScreen && recapCtl.recap && !recapCtl.collapsed && !muted && railTab === "guide" && !(inquiry && railCollapsed) && !working) || Boolean(recapInWindow && recapCtl.recap && !recapCtl.collapsed && !muted && !working && !isPaused(…` — const, line 813
- `const drainHost = windowed?.drainHost ?? null` — const, line 821
- `const wrapUpForDrain = useRef(false)` — const, line 822
- `const recapSetStatus = useCallback(async (rootId: string, resolution: "open" | "resolved", trigger: "chip" | "undo" = "chip")` — const, line 838
- `const root = history.find((entry)` — const, line 839
- `const recapRevisited = useCallback((rootId: string)` — const, line 852
- `const root = history.find((entry)` — const, line 853
- `const recapRevisit = useCallback(async (rootId: string)` — const, line 856
- `const root = history.find((entry)` — const, line 857
- `const recapOpenInquiry = useCallback((rootId: string, spanId: string)` — const, line 863
- `const renderMark = (cue: ReaderCueDto, markSurface: "text" | "pdf" | "watch")` — const, line 866
- `const cueMarksFor = (markSurface: "pdf" | "watch")` — const, line 886
- `let cancelled = false` — let, line 895
- `const scroller = railRef.current` — const, line 928
- `const clamp = ()` — const, line 930
- `const max = Math.max(0, scroller.scrollHeight - scroller.clientHeight)` — const, line 931
- `const observer = new ResizeObserver(clamp)` — const, line 934
- `const resetSourceState = useCallback(()` — const, line 943
- `const openSource = useCallback( async ( card: SourceLibraryCard, jumpSpan?: string, // jumpReading: the reading jumpSpan was found on (a search hit, a // return)` — const, line 994
- `const handoff = options.handoff ?? null` — const, line 1004
- `const view = options.view ?? await cachedSourceRead(card.sourceId, ["reader_render_view", card.sourceId], ()` — const, line 1021
- `const pdfRequest = ++pdfViewRequestRef.current` — const, line 1066
- `const current = ()` — const, line 1067
- `const checkReads = useCheckBookReads()` — const, line 1106
- `const checkReadsSeen = useRef(checkReads)` — const, line 1107
- `const checkRefreshRun = useRef(0)` — const, line 1110
- `const refreshVeiledReads = useCallback(()` — const, line 1111
- `const shown = render` — const, line 1112
- `const run = ++checkRefreshRun.current` — const, line 1114
- `const live = ()` — const, line 1115
- `const reads: Array<Promise<unknown>> = [ cachedSourceRead(shown.sourceId, ["reader_render_view", shown.extractionId], ()` — const, line 1116
- `const original = pdfView` — const, line 1124
- `const resumedRef = useRef(false)` — const, line 1151
- `const trail = initialSource.besideTrail ?? null` — const, line 1155
- `const activeBlock = useMemo(()` — const, line 1172
- `const pdfHighlights: PdfHighlight[] = useMemo(()` — const, line 1181
- `const list: PdfHighlight[] = []` — const, line 1182
- `const base =` — const, line 1185
- `const placed = highlightFromPlacement(base, a.placement)` — const, line 1187
- `const segments = a.segments.flatMap((s)` — const, line 1192
- `const annotatedSpans = useMemo( ()` — const, line 1199
- `const annotationBySpan = useMemo(()` — const, line 1204
- `const map = new Map<string, MarginAnnotation>()` — const, line 1205
- `const before = map.get(spanId)` — const, line 1209
- `const boundaryBlock = useMemo(()` — const, line 1215
- `const revealedPassages = useMemo(()` — const, line 1217
- `const revealed = new Set(revealedSections)` — const, line 1218
- `const map = new Map<string,` — const, line 1219
- `const revealedGuidanceSpans = useMemo(()` — const, line 1228
- `const protection = (pdfView && pdfView.extractionId === render?.extractionId ? pdfView.protection : null) ?? render?.protection ?? null` — const, line 1233
- `const protectedSelection = selectionProtected(protection, selection)` — const, line 1234
- `const protectionMessage = protectedSelection ? protection?.message ?? "This passage is held out of LearnLoop's models." : null` — const, line 1235
- `const askProtected = groundingProtected(protection, askGroundingSpans(inquiry ? parentExchange : null, selection, activeSpan))` — const, line 1239
- `const askProtectionMessage = askProtected ? protection?.message ?? "This passage is held out of LearnLoop's models." : null` — const, line 1240
- `const editCaptureText = useCallback((text: string)` — const, line 1245
- `const resetCaptureText = useCallback(()` — const, line 1248
- `const saveAnnotationEdit = useCallback(async ()` — const, line 1260
- `const reanchorAnnotation = useCallback(async (annotationId: string)` — const, line 1282
- `const result = await api.readerReanchor(` — const, line 1286
- `const manualAnchorToSelection = useCallback(async (annotationId: string)` — const, line 1303
- `const deleteAnnotation = useCallback(async (annotationId: string)` — const, line 1326
- `const target = annotations.find((a)` — const, line 1327
- `const reading = render ?` — const, line 1328
- `const epoch = sourceEpochRef.current` — const, line 1329
- `const undoRemove = useCallback(async ()` — const, line 1344
- `const last = removed` — const, line 1345
- `const epoch = sourceEpochRef.current` — const, line 1351
- `const result = await api.readerRestoreAnnotation(` — const, line 1353
- `const timer = window.setTimeout(()` — const, line 1366
- `const onKey = (event: KeyboardEvent)` — const, line 1372
- `const target = event.target` — const, line 1375
- `const openAnnotationNote = useCallback((annotationId: string)` — const, line 1383
- `const target = annotations.find((a)` — const, line 1384
- `const windowNotesOnRef = useRef(false)` — const, line 1394
- `const openNewNote = useCallback((annotationId: string | null, spanId: string | null)` — const, line 1398
- `const windowOpenNote = windowed?.openNote ?? null` — const, line 1406
- `const windowOpenNoteRequest = windowed?.openNoteRequest ?? 0` — const, line 1407
- `const openedNote = useRef<string | null>(null)` — const, line 1408
- `const asked = windowOpenNote ? `$` — const, line 1410
- `const renderBlocksBySpanRef = useRef(renderBlocksBySpan)` — const, line 1424
- `const nodesForRange = useCallback((range: Range): Array<` — const, line 1426
- `const container = bodyRef.current` — const, line 1427
- `const nodes: Array<` — const, line 1429
- `const seen = new Set<string>()` — const, line 1430
- `const spanId = el.dataset.spanId` — const, line 1432
- `let intersects = false` — let, line 1434
- `const sub = document.createRange()` — const, line 1441
- `const quote = sub.toString().replace(/\s+/g, " ").trim()` — const, line 1449
- `const block = renderBlocksBySpanRef.current.get(spanId)` — const, line 1454
- `const collectSelectionNodes = useCallback((): Array<` — const, line 1460
- `const sel = window.getSelection()` — const, line 1461
- `const runIntentRef = useRef<(action: ReaderIntentActionDto, text: string, how: IntentRunHow)` — const, line 1469
- `const cancelIntentRunRef = useRef<(cancel: IntentCancel)` — const, line 1470
- `const selectionSpanIds = useMemo( ()` — const, line 1471
- `const intentBox = useIntentBox(` — const, line 1475
- `const openActiveRail = useCallback(()` — const, line 1489
- `const activeCtl = useActiveReading(` — const, line 1492
- `const libraryCtl = useLibraryAsk(` — const, line 1501
- `const keptCtl = useKeptComparisons(` — const, line 1503
- `const notesCtl = useNoteMarks(` — const, line 1505
- `const windowActive = useWindowLifecycle().state === "active"` — const, line 1511
- `const pdfMarks = (): ReadonlyMap<string, ReactNode> | null` — const, line 1520
- `const cues = cueMarksFor("pdf")` — const, line 1521
- `const merged = new Map<string, ReactNode>(cues ?? [])` — const, line 1523
- `const cue = merged.get(spanId)` — const, line 1525
- `const before = merged.get(spanId)` — const, line 1530
- `const comparing = Boolean(render) && !offline && !working && (libraryCtl.open || libraryCompose !== null)` — const, line 1536
- `const sbsRowRef = useRef<HTMLDivElement | null>(null)` — const, line 1539
- `const comparingRowWidth = useRowWidth(sbsRowRef, comparing)` — const, line 1540
- `const comparingStacked = useComparingStacked(comparing, comparingRowWidth, libraryCtl.byPoint)` — const, line 1541
- `const sbs = useSideBySide(` — const, line 1543
- `const node = bodyRef.current?.querySelector(`[data-span-id="$` — const, line 1551
- `const sectionInView = render && currentGuideSection ? `$` — const, line 1563
- `const onSectionRef = useRef(windowed?.onSection)` — const, line 1564
- `const sbsPanes = sbs.panes && !comparing` — const, line 1574
- `const sbsPanesRef = useRef(false)` — const, line 1575
- `const sbsShownRef = useRef(false)` — const, line 1580
- `const sbsRef = useRef(sbs)` — const, line 1582
- `const sbsEscBusyRef = useRef(false)` — const, line 1585
- `const sbsPaneRef = useRef<HTMLDivElement | null>(null)` — const, line 1587
- `const runSideIntentRef = useRef<(action: ReaderIntentActionDto, text: string, how: IntentRunHow)` — const, line 1592
- `const cancelSideIntentRunRef = useRef<(cancel: IntentCancel)` — const, line 1593
- `const sbsSection = sbs.section && sbs.target && sbs.section.sectionId === sbs.target.sectionId ? sbs.section : null` — const, line 1594
- `type BesideRun = |` — type, line 1609
- `const besideSeq = useRef(0)` — const, line 1618
- `const besideRunRef = useRef<(run: BesideRun)` — const, line 1621
- `const besideDroppedRef = useRef<(run: BesideRun)` — const, line 1622
- `const openBesideRef = useRef<(hit:` — const, line 1623
- `const snapshotBesideRef = useRef<(spanId: string)` — const, line 1630
- `const shown = sbsRef.current.target` — const, line 1632
- `const takeBesideBook = useCallback((book: SourceIdentity, spanId: string, run: BesideRun)` — const, line 1636
- `const id = ++besideSeq.current` — const, line 1638
- `const sideExtractionRef = useRef<string | null>(null)` — const, line 1650
- `const checkMeFromSideCue = useCallback((request: CueCheckMeRequest, origin: CueRequestOrigin)` — const, line 1651
- `const side = useSidePane(` — const, line 1656
- `const besideRanRef = useRef(0)` — const, line 1685
- `const handoff = besideHandoff` — const, line 1687
- `const card = openCardRef.current` — const, line 1702
- `const trail = besideTrail(returnStackRef.current)` — const, line 1704
- `const work = handoff.run` — const, line 1713
- `const openComposer = useCallback((anchor: AskAnchor | null)` — const, line 1727
- `const startSbsResize = (event: ReactPointerEvent<HTMLDivElement>)` — const, line 1745
- `const row = sbsRowRef.current` — const, line 1746
- `const rect = row.getBoundingClientRect()` — const, line 1749
- `const move = (moved: PointerEvent)` — const, line 1750
- `const offs: Array<()` — const, line 1753
- `const up = ()` — const, line 1754
- `const touchMain = ()` — const, line 1764
- `const touchedRef = useRef(windowed?.onTouched)` — const, line 1769
- `const pairKeyRef = useRef(windowed?.onPairKey)` — const, line 1771
- `const onKey = (event: KeyboardEvent)` — const, line 1779
- `const target = event.target` — const, line 1781
- `const ctl = sbsRef.current` — const, line 1783
- `const open = ctl.panes || ctl.sheet` — const, line 1784
- `const shown = sbsShownRef.current` — const, line 1785
- `const mod = event.ctrlKey || event.metaKey` — const, line 1786
- `const side = sbsPaneRef.current` — const, line 1803
- `const inSide = target instanceof Element && Boolean(target.closest("[data-side-by-side-pane]"))` — const, line 1804
- `const inMain = target instanceof Node && Boolean(bodyRef.current?.contains(target))` — const, line 1810
- `const askLibraryHere = useCallback((query: string, entry: LibraryAskEntry, spanIds: string[], box = false, anchor?: SourceIdentity)` — const, line 1819
- `const identity = anchor ?? identityOf(render)` — const, line 1826
- `const request =` — const, line 1827
- `const closeLibrary = useCallback(()` — const, line 1832
- `const onKey = (event: KeyboardEvent)` — const, line 1839
- `const onMouseUp = useCallback(()` — const, line 1849
- `const sel = window.getSelection()` — const, line 1850
- `const quote = selectionQuote(sel.getRangeAt(0), sel.toString()).replace(/\s+/g, " ").trim()` — const, line 1854
- `const nodes = collectSelectionNodes()` — const, line 1856
- `const domBoxesRef = useRef<number[][]>([])` — const, line 1885
- `const domDragRef = useRef<` — const, line 1886
- `const domPointFromClient = useCallback((clientX: number, clientY: number): [number, number] | null` — const, line 1888
- `const host = bodyRef.current` — const, line 1889
- `const rect = host.getBoundingClientRect()` — const, line 1891
- `const onBodyMouseDown = useCallback( (event: React.MouseEvent)` — const, line 1895
- `const target = event.target as Node` — const, line 1899
- `const point = domPointFromClient(event.clientX, event.clientY)` — const, line 1901
- `const domDrafting = domDraft !== null` — const, line 1913
- `const rectFrom = (drag:` — const, line 1916
- `const onMove = (event: MouseEvent)` — const, line 1922
- `const drag = domDragRef.current` — const, line 1923
- `const point = domPointFromClient(event.clientX, event.clientY)` — const, line 1925
- `const onUp = (event: MouseEvent)` — const, line 1928
- `const drag = domDragRef.current` — const, line 1929
- `const point = domPointFromClient(event.clientX, event.clientY)` — const, line 1933
- `const rect = rectFrom(drag, point)` — const, line 1935
- `const next = [...domBoxesRef.current, rect]` — const, line 1938
- `const offs = [hub.listen("window", "mousemove", onMove), hub.listen("window", "mouseup", onUp)]` — const, line 1944
- `const resolveDomBoxes = useCallback((boxes: number[][]): Array<` — const, line 1951
- `const host = bodyRef.current` — const, line 1952
- `const hostRect = host.getBoundingClientRect()` — const, line 1954
- `const clientBoxes = boxes.map((b)` — const, line 1955
- `const nodes: Array<` — const, line 1961
- `const seen = new Set<string>()` — const, line 1962
- `const spanId = el.dataset.spanId` — const, line 1964
- `const elRect = el.getBoundingClientRect()` — const, line 1966
- `const touches = clientBoxes.some( (b)` — const, line 1967
- `const words: string[] = []` — const, line 1971
- `const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT)` — const, line 1972
- `const text = node as Text` — const, line 1974
- `const wordPattern = /\S+/g` — const, line 1975
- `let match: RegExpExecArray | null` — let, line 1976
- `const range = document.createRange()` — const, line 1978
- `const rects = Array.from(range.getClientRects()).filter((r)` — const, line 1981
- `const cx = (Math.min(...rects.map((r)` — const, line 1983
- `const cy = (Math.min(...rects.map((r)` — const, line 1984
- `const quote = words.join(" ").replace(/\s+/g, " ").trim()` — const, line 1988
- `const commitDomBoxes = useCallback(()` — const, line 1997
- `const boxes = domBoxesRef.current` — const, line 1998
- `const nodes = resolveDomBoxes(boxes)` — const, line 2000
- `const quote = nodes.map((n)` — const, line 2006
- `const commitDomBoxesRef = useRef(commitDomBoxes)` — const, line 2015
- `const clearDomBoxes = ()` — const, line 2023
- `const onKeyDown = (event: KeyboardEvent)` — const, line 2029
- `const onKeyUp = (event: KeyboardEvent)` — const, line 2034
- `const onBlur = ()` — const, line 2040
- `const offs = [ hub.listen("window", "keydown", onKeyDown), hub.listen("window", "keyup", onKeyUp), hub.listen("window", "blur", onBlur), ]` — const, line 2041
- `const openDomTagMenu = useCallback( (request: TagMenuRequest)` — const, line 2060
- `const point = domPointFromClient(request.x, request.y)` — const, line 2062
- `const insideCommittedBox = point !== null && domBoxesRef.current.some( (box)` — const, line 2063
- `const decideProposal = useCallback(async (proposalId: string, decision: "accept" | "reject")` — const, line 2084
- `const retryRequest = useCallback(async (requestId: string)` — const, line 2097
- `const optimisticSegments = useCallback( (nodes: string | Array<string |` — const, line 2111
- `const list = Array.isArray(nodes) ? nodes : [nodes]` — const, line 2113
- `const spanId = typeof node === "string" ? node : node.spanId` — const, line 2115
- `const geometry = pdfView?.blocks.find((b)` — const, line 2116
- `const offsets = typeof node === "string" || typeof node.start !== "number" || typeof node.end !== "number" ?` — const, line 2117
- `const tagCapture = useCallback( async (action: string, target: TagMenuRequest)` — const, line 2129
- `const displayQuote = target.quote ?? WHOLE_BLOCK_QUOTE` — const, line 2133
- `const quotedNodes = (()` — const, line 2138
- `const multi = collectSelectionNodes()` — const, line 2141
- `const optimisticIds = quotedNodes ?? [target.spanId]` — const, line 2144
- `const nodes = quotedNodes ?? [` — const, line 2154
- `const receipt = await api.readerCapture(` — const, line 2155
- `const handler = (event: KeyboardEvent)` — const, line 2182
- `const clearSelection = useCallback(()` — const, line 2193
- `const railHostTab = windowed?.railHost?.tab ?? null` — const, line 2205
- `const windowExtraction = render?.extractionId ?? null` — const, line 2206
- `const onWindowTitle = windowed?.onTitle` — const, line 2211
- `const onWindowStatus = windowed?.onStatus` — const, line 2215
- `const windowWhere = currentGuideSection ? sectionWords(currentGuideSection.label) : null` — const, line 2216
- `const onWindowMediaReady = windowed?.onMediaReady` — const, line 2220
- `const onWindowJumpReady = windowed?.onJumpReady` — const, line 2226
- `const checkHeld = useCheckHeld()` — const, line 2236
- `const readingPathsOn = (Boolean(contract?.readingPaths) || Boolean(guidePlan?.sections.length)) && !offline` — const, line 2238
- `const onKey = (event: KeyboardEvent)` — const, line 2248
- `const onWindowInquiryReady = windowed?.onInquiryReady` — const, line 2257
- `const onWindowPenSurface = windowed?.onPenSurface` — const, line 2280
- `const penTextShown = Boolean(render) && !(pdfView && surface === "pdf")` — const, line 2281
- `const penSourceId = render?.sourceId ?? null` — const, line 2285
- `const penRevisionId = render?.revisionId ?? null` — const, line 2286
- `const penExtractionId = render?.extractionId ?? null` — const, line 2287
- `const penRenderViewId = render?.renderViewId ?? null` — const, line 2288
- `const body = bodyRef.current` — const, line 2290
- `const jumpToAnnotation = useCallback( (a: MarginAnnotation)` — const, line 2306
- `const segment = a.segments.find((s)` — const, line 2308
- `const el = bodyRef.current?.querySelector(`[data-span-id="$` — const, line 2315
- `const alsoKeyRef = useRef<()` — const, line 2325
- `const onKey = (event: KeyboardEvent)` — const, line 2333
- `const target = event.target` — const, line 2336
- `const tabs: ReaderRailTab[] = ["guide", "ask", "notes"]` — const, line 2338
- `const startCompareRef = useRef<(request: CompareRequest)` — const, line 2364
- `const sideAnchor = Boolean(side.extractionId) && side.extractionId === request.extractionId` — const, line 2367
- `const request = compareWaitsForWork` — const, line 2374
- `const sideMarksChanged = side.marksChanged` — const, line 2384
- `const captureIn = useCallback(async (target: PaneCaptureTarget, what:` — const, line 2385
- `const common =` — const, line 2390
- `const receipt: ReaderPresetReceiptDto = "preset" in what ? await api.readerInvokePreset(` — const, line 2395
- `const drained = await api.readerDrainOutbox()` — const, line 2406
- `const invokePreset = useCallback( // RW1b: the intent box passes its own words as the annotation's learner // text, and names the intention and entry in the funnel event. // Reader CA6b: `target` is side by side's second pane (its book, revision, // reading a…` — const, line 2427
- `const note_ = learnerTextOverride ?? note` — const, line 2435
- `const nodes = selectionNodes(selection)` — const, line 2436
- `const editedText = selection.editedText?.trim()` — const, line 2437
- `const receipt = await api.readerInvokePreset(` — const, line 2449
- `const drained = await api.readerDrainOutbox()` — const, line 2473
- `const captureHighlight = useCallback(async (learnerTextOverride?: string, meta?: Record<string, unknown>, target?: PaneCaptureTarget): Promise<string | null>` — const, line 2496
- `const note_ = learnerTextOverride ?? note` — const, line 2500
- `const nodes = selectionNodes(selection)` — const, line 2501
- `const receipt = await api.readerCapture(` — const, line 2514
- `const currentHighlight = selection && selectionHighlight && selectionActions.includes("highlight") && selectionHighlight.spanId === selection.spanId && selectionHighlight.quote === selection.quote ? selectionHighlight : null` — const, line 2544
- `const saveHighlightNote = useCallback(async ()` — const, line 2549
- `const target = currentHighlight` — const, line 2550
- `const words = note.trim()` — const, line 2551
- `const learnerText = target.saved.trim() ? `$` — const, line 2553
- `const typed = note` — const, line 2554
- `const kept = ()` — const, line 2555
- `const annotationId = target.annotationId` — const, line 2566
- `const pauseArc = useCallback(async ()` — const, line 2583
- `const next = await api.readerArc(` — const, line 2587
- `const setArcPolicy = useCallback( async (policy: string)` — const, line 2594
- `const next = await api.readerArc(` — const, line 2599
- `const importJobRef = useRef<` — const, line 2611
- `const importExercise = useCallback(async (target?: PaneCaptureTarget): Promise<string | null>` — const, line 2614
- `const nodes = target ? target.nodes : selectionNodes(selection!)` — const, line 2616
- `const editedText = target ? undefined : selection!.editedText?.trim()` — const, line 2617
- `const receipt = await api.readerImportExercise(target ?` — const, line 2620
- `const exerciseImportBatchId = exerciseImport?.batchId ?? null` — const, line 2668
- `const exerciseImportActive = exerciseImport != null && ["queued", "running", "blocked"].includes(exerciseImport.status)` — const, line 2669
- `const timer = setInterval(async ()` — const, line 2673
- `const status = await api.readerExerciseImportStatus(` — const, line 2675
- `const job = importJobRef.current` — const, line 2676
- `const waited = Date.now() - job.startedAt` — const, line 2679
- `const saveOwnQuestion = useCallback(async ()` — const, line 2706
- `const saved = await api.readerAuthorQA(` — const, line 2714
- `const runCoach = useCallback(async ()` — const, line 2735
- `const lint = await api.readerCoachLint(` — const, line 2738
- `const changeMode = useCallback( async (next: string)` — const, line 2749
- `const previous = mode` — const, line 2751
- `const version = ++modeSaveVersionRef.current` — const, line 2754
- `const changeAnswerMode = useCallback( async (next: string)` — const, line 2765
- `const answerModeNext = next as ReaderAnswerMode` — const, line 2767
- `const previous = answerMode` — const, line 2768
- `const version = ++answerModeSaveVersionRef.current` — const, line 2771
- `const sendQuestionControl = useCallback( async (control: string)` — const, line 2787
- `const renderInquiryTop = useCallback((root: ReaderExchange)` — const, line 2802
- `const line = reconnect && reconnect.rootId === root.id && !muted ? ( <ReconnectLine placement="rail" question=` — const, line 2805
- `const check = inquiryChecks[root.id]` — const, line 2815
- `const inlineCheckSpans = useRef(new Map<string, string>())` — const, line 2845
- `const inlineReconnect = reconnect && reconnect.inline && !muted ? ( <ReconnectLine placement="inline" question=` — const, line 2846
- `const inlineCheckRoot = windowed && !windowed.railHost ? [...inlineCheckSpans.current.keys()].find((rootId)` — const, line 2859
- `const inlineCheck = inlineCheckRoot ? (()` — const, line 2862
- `const check = inquiryChecks[inlineCheckRoot]` — const, line 2863
- `const inlineInquiry = inlineReconnect && reconnect ?` — const, line 2888
- `const chooseDisposition = useCallback( async (d: ReaderDisposition)` — const, line 2890
- `const openLibraryHit = (hit: Pick<LibraryHitDto, "sourceId" | "extractionId" | "spanId">, pinned?: ReaderRenderViewDto): Promise<OpenOutcome>` — const, line 2909
- `const card = (library ?? []).find((candidate)` — const, line 2919
- `const spanId = readingSpan ?? activeSpan` — const, line 2922
- `const onOriginal = pdfView && surface === "pdf" && !offline` — const, line 2948
- `const epoch = sourceEpochRef.current` — const, line 2961
- `const sameBook = Boolean(render && sourceId === render.sourceId)` — const, line 2964
- `const card = (library ?? []).find((candidate)` — const, line 2965
- `const landed = await api.readerSavedPlace(` — const, line 2970
- `const landing = await api.readerRenderView(` — const, line 2984
- `const openFollowedFigure = (figure: CorrespondentFigureDto, hit: CorrespondentSectionDto)` — const, line 2994
- `const here = readingSpan && currentGuideSection.spanIds.includes(readingSpan) ? readingSpan : currentGuideSection.startSpanId` — const, line 2996
- `const compareFoundSection = (hit: CorrespondentSectionDto)` — const, line 3011
- `const here = readingSpan && currentGuideSection.spanIds.includes(readingSpan) ? readingSpan : currentGuideSection.startSpanId` — const, line 3013
- `const hideAlsoInBooks = (scope: "book" | "everywhere")` — const, line 3036
- `const before = alsoPrefs ??` — const, line 3038
- `const base = contract` — const, line 3045
- `const makeExplorable = (target: Pick<LibraryHitDto, "sourceId" | "extractionId" | "spanId">, origin: "library" | "tutor", offerRef: string): Promise<ExplorableOutcome>` — const, line 3062
- `let settle: (outcome: ExplorableOutcome)` — let, line 3069
- `const settled = new Promise<ExplorableOutcome>((resolve)` — const, line 3070
- `const press: OfferedPress =` — const, line 3071
- `const peekWorkbenchPassage = (spanId: string, target?: PassageTarget)` — const, line 3090
- `const exerciseSettings = libraryCtl.enabled ? contract?.libraryExercises ?? null : null` — const, line 3101
- `const exerciseCard = (sourceId: string | null)` — const, line 3102
- `const useExercise = (candidate: ExerciseCandidate)` — const, line 3106
- `const card = exerciseCard(candidate.sourceId ?? render?.sourceId ?? null)` — const, line 3107
- `const openExerciseInBook = (candidate: ExerciseCandidate)` — const, line 3116
- `const sourceId = candidate.sourceId ?? render?.sourceId ?? null` — const, line 3117
- `const exerciseProps: LibraryExercisesProps | null = exerciseSettings ?` — const, line 3120
- `const wbActive = wbCtl.active` — const, line 3157
- `const wbStacked = working && wbCtl.narrow` — const, line 3158
- `const wbBookHidden = Boolean(wbActive && !wbActive.session.sourceVisible)` — const, line 3161
- `const wbSourceShown = !wbStacked || wbCtl.sheetOpen` — const, line 3162
- `const wbOpenSessions = wbCtl.enabled ? wbCtl.sessions.filter((entry)` — const, line 3163
- `const wbResumeBySpan = new Map<string, (typeof wbOpenSessions)[number]>()` — const, line 3164
- `const first = entry.spanIds[0]` — const, line 3166
- `const wbLabel = (stem: string)` — const, line 3169
- `const title = problemTitle(stem)` — const, line 3170
- `const tryPathExercise = (exercise: ReadingPathExerciseDto)` — const, line 3175
- `const workThroughSelection = ()` — const, line 3183
- `const nodes = selectionNodes(selection)` — const, line 3185
- `const editedText = selection.editedText?.trim()` — const, line 3186
- `const foldBlocks = contract?.activeReading?.foldBlocks ?? 3` — const, line 3203
- `const localFold = (spanIds: string[]): string[]` — const, line 3204
- `const positions = spanIds.map((spanId)` — const, line 3205
- `const last = Math.max(...positions)` — const, line 3207
- `const mainPane: IntentPane =` — const, line 3216
- `const sidePane: IntentPane | null = side.extractionId ?` — const, line 3225
- `const sideMeta = (pane: IntentPane): Record<string, string>` — const, line 3235
- `const runIntentIn = (pane: IntentPane, action: ReaderIntentActionDto, text: string, how: IntentRunHow): Promise<IntentRunHandle | null> | void` — const, line 3237
- `const meta =` — const, line 3238
- `const effect = action.effect` — const, line 3239
- `const noteText = !action.model && intentContract && onlyNamesAnAction(text, [...intentContract.palette, ...intentContract.notesPalette]) ? "" : text` — const, line 3243
- `const sideSection = pane.side?.section ?? null` — const, line 3245
- `const anchor: AskAnchor =` — const, line 3251
- `const spanId = pane.spanIds[0] ?? activeSpan ?? readingSpan` — const, line 3279
- `const target = pane.side.target` — const, line 3303
- `const target = pane.side.target` — const, line 3309
- `const writeNote = effect.note === true && !noteText.trim()` — const, line 3314
- `const noteSpan = selection ? selectionNodes(selection)[0]?.spanId ?? selection.spanId : null` — const, line 3315
- `const target = pane.side.target` — const, line 3323
- `const target = pane.side.target` — const, line 3333
- `const bound = wbCtl.active?.session.practiceItemId ? wbCtl.active.session.sessionId : null` — const, line 3378
- `const request: CompareRequest =` — const, line 3379
- `const region = pane.region` — const, line 3415
- `const words = text?.trim()` — const, line 3416
- `const sideShows = (extractionId: string, spanId: string): boolean` — const, line 3437
- `const checkBeside = (book: SourceIdentity, spanId: string, practiceItemId: string, proposalId: string | null)` — const, line 3440
- `const workThroughImported = (item:` — const, line 3445
- `const imported = exerciseImport` — const, line 3446
- `const spanIds = imported?.spanIds ?? (activeSpan ? [activeSpan] : [])` — const, line 3447
- `const settleShowMeLine = (key: string, patch: Partial<ShowMeLine>)` — const, line 3455
- `const requestShowMe = (ctl: FiguresCtl, run: Extract<BesideRun,` — const, line 3458
- `const key = run.lineKey` — const, line 3459
- `const runOnBook = (about: AskAbout, run: Extract<BesideRun,` — const, line 3471
- `const showMeFromAsk = ()` — const, line 3496
- `const goal = question.trim()` — const, line 3497
- `const about = parentExchange ? parentExchange.about ?? null : askComposerAnchor?.about ?? null` — const, line 3498
- `const home = parentExchange?.spanId ?? (about ? askComposerAnchor?.spanId : undefined) ?? selectionSpanIds[selectionSpanIds.length - 1] ?? readingSpan ?? activeSpan` — const, line 3499
- `const key = `show_me:$` — const, line 3502
- `const run =` — const, line 3505
- `const cancelIntentIn = (pane: IntentPane, cancel: IntentCancel)` — const, line 3514
- `const kind = cancel.action.effect.kind` — const, line 3515
- `const annotationId = handle.annotationId` — const, line 3522
- `const batchId = handle.importBatchId` — const, line 3539
- `const leaveWorkbench = (session: Parameters<typeof wbCtl.close>[0], abandonedNow = false, generation?: number)` — const, line 3553
- `const spanId = wbCtl.close(session,` — const, line 3555
- `const pickLibraryPractice = (item: ProposedItemDto, proposalId: string | null)` — const, line 3561
- `const card = openCardRef.current` — const, line 3562
- `const asked = libraryCtl.state?.request` — const, line 3566
- `const resumeMark = (spanId: string | null | undefined)` — const, line 3574
- `const entry = spanId ? wbResumeBySpan.get(spanId) : undefined` — const, line 3575
- `const verb = entry.status === "abandoned" ? "Reopen" : "Resume"` — const, line 3577
- `const placeRail = (rail: ReactNode): ReactNode` — const, line 3596
- `const host = windowed.railHost` — const, line 3598
- `const overDesk = (menu: ReactNode): ReactNode` — const, line 3607
- `const doseOfferNode = render ? ( <DoseOffer extractionId=` — const, line 3610
- `const wrapUpNode = recapCtl.wrapUpOpen ? ( <WrapUpPanel wrapUp=` — const, line 3629
- `const params = (action.params ??` — const, line 3641
- `const recapCardNode = recapCtl.recap ? ( <RecapCard recap=` — const, line 3650
- `const windowNotesOn = Boolean(windowed) && !(railOnScreen && railTab === "notes") && !offline` — const, line 3675
- `const annotationsBySpan = new Map<string, MarginAnnotation[]>()` — const, line 3677
- `const spanId = annotation.annotationId ? placedSpanIds(annotation)[0] : undefined` — const, line 3680
- `const windowNotesList = windowNotesSpan ? annotationsBySpan.get(windowNotesSpan) ?? [] : []` — const, line 3684
- `const windowNotesCard = windowNotesOn && windowNotesSpan && windowNotesList.length ? ( <div role="group" aria-label="your notes on this passage" data-window-notes="" style=` — const, line 3685
- `const windowNoteMark = (spanId: string | null | undefined): ReactNode` — const, line 3711
- `const windowActiveCard = windowed && activeReadingOn && (activeCtl.active || activeCtl.another) && !(railOnScreen && railTab === "notes") ? ( <div data-window-active-reading="" style=` — const, line 3730
- `const windowActiveSpans = activeCtl.another ? activeCtl.another.spanIds : activeCtl.active?.anchorSpanIds ?? []` — const, line 3735
- `const windowActiveSpan = windowActiveCard ? windowActiveSpans[windowActiveSpans.length - 1] ?? null : null` — const, line 3736
- `const windowChecksOn = Boolean(windowed) && !guideOnScreen && !windowGuideOpen && boundaryChecksAvailable && !working` — const, line 3742
- `const pdfChecksInWindow = windowChecksOn && Boolean(pdfView) && surface === "pdf" && !offline` — const, line 3743
- `const focusedPdfCheck = openQuestionSections.find((section)` — const, line 3744
- `const pdfCheck = pdfChecksInWindow ? focusedPdfCheck ?? pdfOfferSection : null` — const, line 3745
- `const pdfCheckExpanded = pdfCheck !== null && focusedPdfCheck?.id === pdfCheck.id && expandedPdfCheck === pdfCheck.id` — const, line 3746
- `const openCheckIds = new Set(openQuestionSections.map((section)` — const, line 3747
- `const windowCheckAt = new Map<string, ReaderGuideSectionDto>()` — const, line 3748
- `const windowChecks = (spanId: string | null | undefined): ReactNode` — const, line 3755
- `const section = spanId ? windowCheckAt.get(spanId) : undefined` — const, line 3756
- `const windowAuthoringCard = Boolean(windowed) && authoringOpen && authoringSpanId && !(railOnScreen && railTab === "notes") && !offline ? ( <div role="group" aria-label="your own question" data-window-authoring="" style=` — const, line 3776
- `const windowPathShown = Boolean(windowed && windowPathOpen && readingPathsOn && render && !working && !checkHeld && !isPaused(sourceLifecycleState))` — const, line 3798
- `const windowGuideShown = windowGuideOpen && !guideOnScreen && !checkHeld && !working` — const, line 3799
- `const windowTopShown = windowGuideShown || Boolean(recapInWindow && !working && ((recapCtl.wrapUpOpen && !drainHost) || (recapCtl.recap && !muted)))` — const, line 3800
- `const windowInlineNotes = [ ...(windowActiveCard && windowActiveSpan ? [` — const, line 3801
- `const windowPath = windowPathShown && render ? ( <ReadingPathCard extractionId=` — const, line 3807
- `const pages = pdfView?.pageSpans ?? pdfView?.blocks` — const, line 3822
- `const first = pages?.find((entry)` — const, line 3823
- `const last = pages?.find((entry)` — const, line 3824
- `const cue = blocks.find((block)` — const, line 3826
- `const start = cue?.match(/^t=(\d+(?:\.\d+)?)-/)?.[1]` — const, line 3827
- `const seconds = Math.floor(Number(start))` — const, line 3829
- `const windowPathHost = windowPath ? bodyRef.current?.closest(".desk-shell") : null` — const, line 3856
- `const guideHeader = (!windowed || guideOnScreen) && ((recapCtl.wrapUpOpen && !drainHost) || (recapCtl.recap && !muted)) ? ( <>` — const, line 3861
- `const guideFooter = cueCtl.cues ? ( <CueFooter density=` — const, line 3867
- `const guideRail = (visible: boolean, inWindow: boolean): ReactNode` — const, line 3877
- `const target = event.target` — const, line 4090
- `const isSection = (block.blockType ?? "") === "Section"` — const, line 4352
- `const active = activeSpan === block.spanId` — const, line 4353
- `const guidePassage = block.spanId ? revealedPassages.get(block.spanId) : undefined` — const, line 4354
- `const cueMark = block.spanId ? cueCtl.markOn(block.spanId) : null` — const, line 4355
- `const endSection = block.spanId ? guideSectionByEnd.get(block.spanId) : undefined` — const, line 4356
- `const skimStyle = flow?.skimEnabled && flow.skimFacets && flow.activeSkimFacets ? skimStyleForSpan(block.spanId, flow.skimFacets, flow.activeSkimFacets, true) : undefined` — const, line 4357
- `const spanFormulaDag = block.spanId && flow?.openFormulaDags ? flow.openFormulaDags[block.spanId] : undefined` — const, line 4360
- `const spanSymbolGloss = block.spanId && flow?.activeSymbolGloss?.spanId === block.spanId ? flow.activeSymbolGloss.entry : null` — const, line 4361
- `const spanFluidPeek = block.spanId && flow?.activeFluidPeek?.anchorSpanId === block.spanId ? flow.activeFluidPeek.peek : null` — const, line 4362
- `const spanCheckpoint = block.spanId && flow?.checkpointSection?.endSpanId === block.spanId ? flow.checkpointSection : null` — const, line 4363
- `const endQuestionAvailable = Boolean(endSection && endSection.question?.readingPhase === "after_section" && offeredCheckSections.has(endSection.id))` — const, line 4365
- `const folded = Boolean(block.spanId && activeCtl.folded.has(block.spanId))` — const, line 4369
- `const firstFolded = folded && !(i > 0 && blocks[i - 1].spanId && activeCtl.folded.has(blocks[i - 1].spanId ?? ""))` — const, line 4370
- `const offerSection = endSection && !muted && !dismissedSections.includes(endSection.id) && !completedSections.includes(endSection.id) && ((endQuestionAvailable && endSection.question !== null) || endSection.suggestedPassages.length > 0)` — const, line 4371
- `const sel = window.getSelection()` — const, line 4396
- `const quote = sel && !sel.isCollapsed ? sel.toString().replace(/\s+/g, " ").trim() : ""` — const, line 4397
- `const cue = side.cues.markOn(spanId)` — const, line 4562
- `const node = sbsPaneRef.current?.querySelector(`[data-sbs-span="$` — const, line 4590
- `const node = sbsPaneRef.current?.querySelector(`[data-sbs-span="$` — const, line 4613
- `const active = railTab === tab` — const, line 4717
- `const waiting = tab === "guide" && pendingQuickCheckCount > 0` — const, line 4721
- `const marked = tab === "ask" && askTabMarked && !active` — const, line 4722
- `const run =` — const, line 4973
- `const book = exchange?.about ?? render` — const, line 4982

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
- [[Reference/Desktop/TypeScript/screens/reader/PreparingView|src/screens/reader/PreparingView.tsx]] — import-or-re-export; imports `PreparingView`, `READINESS_POLL_MS`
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
