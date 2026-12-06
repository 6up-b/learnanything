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
| Source lines | 5045 |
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

- `export const READER_MODE_OPTIONS = [` — const, line 113
- `export const ORIGINAL_CLOSED_WORDS = "the original's pages are closed while you answer · back when you answer"` — const, line 140
- `export const SIDE_PATH_COPY =` — const, line 201
- `export interface SourceFlowProps` — interface, line 223
- `export function ScopedSource(` — function, line 252

## Internal implementation anchors

- `const NO_SECTIONS: never[] = []` — const, line 112
- `const TAG_ACTIONS: Array<` — const, line 122
- `const WHOLE_BLOCK_QUOTE = "(whole block)"` — const, line 129
- `type ReaderRailTab = "guide" | "ask" | "notes"` — type, line 130
- `const HEALTH_COLOR: Record<string, "green" | "amber" | "pink" | "slate"> =` — const, line 131
- `const FIGURE_PAGE_NOT_OPENED = "That page couldn't be opened."` — const, line 138
- `type OpenOutcome = "opened" | "preparing" | "not_opened"` — type, line 142
- `interface OfferedPress` — interface, line 145
- `const OFFER_OUTCOME: Record<FigureRequestOutcome, ExplorableOutcome> =` — const, line 155
- `const BADGED_HEALTH = new Set(["suspect", "failed"])` — const, line 160
- `interface RemovedAnnotation` — interface, line 163
- `const UNDO_REMOVE_MS = 10_000` — const, line 172
- `interface SelectionHighlight` — interface, line 174
- `function newKey(): string` — function, line 180
- `function identityOf(view: Pick<ReaderRenderViewDto, "sourceId" | "revisionId" | "extractionId">): SourceIdentity` — function, line 188
- `function sectionIdentity(section:` — function, line 192
- `function RailScope(` — function, line 196
- `const lifecycle = useWindowLifecycle()` — const, line 197
- `const mainPaneOwnsCueKey = (event: KeyboardEvent): boolean` — const, line 207
- `interface IntentPane` — interface, line 211
- `const hub = useListenerHub()` — const, line 288
- `const windowPaused = useWindowPaused()` — const, line 290
- `const contractQuery = useCachedQuery(["reader_prompt_contract"], ()` — const, line 294
- `const contract: ReaderPromptContractDto | null = contractQuery.data ?? null` — const, line 298
- `const offline = false` — const, line 304
- `const libraryQuery = useCachedQuery(["get_source_library"], ()` — const, line 309
- `const sidecarDown = libraryQuery.data === undefined && libraryQuery.error !== null` — const, line 310
- `const library: SourceLibraryCard[] | null = libraryQuery.data?.sources ?? (sidecarDown ? [] : null)` — const, line 311
- `const openingRef = useRef<string | null>(null)` — const, line 317
- `const savingHighlightNote = useRef(false)` — const, line 329
- `const hostedRailTab = useRef<"guide" | "notes" | null>(windowed?.railHost?.tab ?? null)` — const, line 336
- `const askPanelOn = algoConfig().ask !== null` — const, line 347
- `const storedStyle = useStoredHelpStyle()` — const, line 348
- `const answerMode: ReaderAnswerMode = askPanelOn ? STYLE_ANSWER_MODE[storedStyle] : answerModeChosen` — const, line 349
- `const pdfViewRequestRef = useRef(0)` — const, line 371
- `const pdfCheckPanelId = useId()` — const, line 374
- `const sourceEpochRef = useRef(0)` — const, line 397
- `const railCollapsed = false` — const, line 404
- `const bodyRef = useRef<HTMLDivElement | null>(null)` — const, line 405
- `const railRef = useRef<HTMLDivElement | null>(null)` — const, line 406
- `const paneRef = useRef<PdfReaderPaneHandle | null>(null)` — const, line 407
- `const watchRef = useRef<WatchPanelHandle | null>(null)` — const, line 408
- `const askComposerRef = useRef<HTMLTextAreaElement | null>(null)` — const, line 409
- `const modeSaveVersionRef = useRef(0)` — const, line 410
- `const answerModeSaveVersionRef = useRef(0)` — const, line 411
- `const enabled = contract?.readerEnabled ?? true` — const, line 427
- `const inquiry = contract?.inquiryEnabled === true` — const, line 430
- `const muted = inquiry && mode === "skim"` — const, line 433
- `const intentContract = inquiry && !offline ? contract?.intent ?? null : null` — const, line 436
- `const activeReadingOn = inquiry && !offline && Boolean(contract?.activeReading)` — const, line 437
- `const openFigureSource = useRef<((extractionId: string, spanId: string)` — const, line 441
- `const figureOpenSource = useCallback((extractionId: string, spanId: string)` — const, line 442
- `const figuresCtl = useFigures(` — const, line 443
- `const figureOffersOn = Boolean(contract?.figures?.offers) && !offline` — const, line 449
- `const showMeOn = Boolean(contract?.figures?.showMe) && !offline` — const, line 453
- `const waitingOfferRef = useRef<OfferedPress | null>(null)` — const, line 459
- `const lapseOffered = useCallback((press: OfferedPress, outcome: ExplorableOutcome)` — const, line 464
- `const press = offeredFigure` — const, line 471
- `const open = render?.extractionId ?? null` — const, line 473
- `const readerTutor = contract?.readerTutor ?? null` — const, line 496
- `const askWorkbenchSessionRef = useRef<string | null>(null)` — const, line 498
- `const askPersonalizedOn = askPersonalized ?? readerTutor?.personalizedDefault ?? true` — const, line 503
- `const askPersonalizedRef = useRef<boolean | null>(null)` — const, line 504
- `const askComposerAnchorRef = useRef<AskAnchor | null>(null)` — const, line 509
- `const blocks: ReaderRenderBlockDto[] = useMemo( ()` — const, line 515
- `const renderBlocksBySpan = useMemo( ()` — const, line 519
- `const visit = useReaderVisit(` — const, line 525
- `const showGuideRail = useCallback(()` — const, line 531
- `const progress = useReadingProgress(` — const, line 534
- `const doseVisitId = useCallback(()` — const, line 551
- `const refreshAnnotations = useCallback(async ()` — const, line 553
- `const epoch = sourceEpochRef.current` — const, line 555
- `const result = await cachedSourceRead( render.sourceId, ["reader_source_annotations", render.sourceId, render.extractionId], ()` — const, line 559
- `const rows = (result.annotations as Array<Record<string, unknown>>) ?? []` — const, line 566
- `const version = (r.version as Record<string, unknown>) ??` — const, line 569
- `const segments = (r.segments as Array<Record<string, unknown>>) ?? []` — const, line 570
- `const anchor = (r.anchor as Record<string, unknown>) ??` — const, line 571
- `const annotation = (r.annotation as Record<string, unknown>) ??` — const, line 572
- `const placement = r.placement as ReaderAnnotationPlacementDto | undefined` — const, line 573
- `let page: number | null = null` — let, line 584
- `let bbox: number[] | null = null` — let, line 585
- `const geometry = s.geometryJson ? (JSON.parse(String(s.geometryJson)) as` — const, line 587
- `const openSourceRef = useRef<((card: SourceLibraryCard, jumpSpan?: string, options?:` — const, line 605
- `const openCardRef = useRef<SourceLibraryCard | null>(null)` — const, line 631
- `const openExtractionRef = useRef<string | null>(null)` — const, line 633
- `const reloadGuidePlan = useCallback(async ()` — const, line 635
- `const extractionId = render.extractionId` — const, line 637
- `const plan = await readGuidePlan(render.sourceId, extractionId,` — const, line 639
- `const spanOrder = useMemo( ()` — const, line 652
- `const cueSurface = watch ? "watch" : pdfView && surface === "pdf" && !offline ? "pdf" : render && !watchLoading ? "text" : "none"` — const, line 656
- `const checkMeFromCue = useCallback((request: CueCheckMeRequest, origin: CueRequestOrigin)` — const, line 659
- `const card = openCardRef.current` — const, line 660
- `const wbProps = useMemo<ReaderWorkbenchProps | undefined>(()` — const, line 670
- `const submitted = workbench?.onSubmitted` — const, line 671
- `const trail = besideTrail(returnStackRef.current)` — const, line 676
- `const wbCtl = useReaderWorkbench(` — const, line 681
- `const workOnPad = windowed?.onWorkOnPad ?? null` — const, line 690
- `const active = wbCtl.active` — const, line 692
- `const working = wbCtl.active !== null && !workOnPad` — const, line 701
- `const alsoOn = Boolean(contract?.correspondence?.alsoInBooks) && !offline` — const, line 705
- `const alsoHidden = alsoPrefs ? alsoPrefs.everywhere || Boolean(render && alsoPrefs.sources.includes(render.sourceId)) : Boolean(contract?.correspondence?.hiddenEverywhere) || Boolean(render && (contract?.correspondence?.hiddenSources ?? []).includes(render.so…` — const, line 710
- `const peekCrumbShown = alsoPeek ?? findPeek` — const, line 720
- `const pathRefreshKey = readingPathRefreshKey(` — const, line 735
- `const tryFirstRef = useRef<((spanId: string)` — const, line 749
- `const cueCtl = useReaderCues(` — const, line 750
- `const recapCtl = useReaderRecap(` — const, line 765
- `const sourceLifecycleState = useWindowLifecycle().state` — const, line 781
- `const railOnScreen = windowed ? Boolean(windowed.railHost) && !isPaused(windowed.railHost?.lifecycle.state ?? "hidden") : !isPaused(sourceLifecycleState)` — const, line 782
- `const guideOnScreen = railOnScreen && railTab === "guide"` — const, line 786
- `const recapInWindow = Boolean(windowed) && !guideOnScreen` — const, line 787
- `const recapShown = Boolean(railOnScreen && recapCtl.recap && !recapCtl.collapsed && !muted && railTab === "guide" && !(inquiry && railCollapsed) && !working) || Boolean(recapInWindow && recapCtl.recap && !recapCtl.collapsed && !muted && !working && !isPaused(…` — const, line 788
- `const drainHost = windowed?.drainHost ?? null` — const, line 796
- `const wrapUpForDrain = useRef(false)` — const, line 797
- `const recapSetStatus = useCallback(async (rootId: string, resolution: "open" | "resolved", trigger: "chip" | "undo" = "chip")` — const, line 813
- `const root = history.find((entry)` — const, line 814
- `const recapRevisited = useCallback((rootId: string)` — const, line 827
- `const root = history.find((entry)` — const, line 828
- `const recapRevisit = useCallback(async (rootId: string)` — const, line 831
- `const root = history.find((entry)` — const, line 832
- `const recapOpenInquiry = useCallback((rootId: string, spanId: string)` — const, line 838
- `const renderMark = (cue: ReaderCueDto, markSurface: "text" | "pdf" | "watch")` — const, line 841
- `const cueMarksFor = (markSurface: "pdf" | "watch")` — const, line 861
- `let cancelled = false` — let, line 870
- `const scroller = railRef.current` — const, line 903
- `const clamp = ()` — const, line 905
- `const max = Math.max(0, scroller.scrollHeight - scroller.clientHeight)` — const, line 906
- `const observer = new ResizeObserver(clamp)` — const, line 909
- `const resetSourceState = useCallback(()` — const, line 918
- `const openSource = useCallback( async ( card: SourceLibraryCard, jumpSpan?: string, // jumpReading: the reading jumpSpan was found on (a search hit, a // return)` — const, line 967
- `const handoff = options.handoff ?? null` — const, line 977
- `const view = options.view ?? await cachedSourceRead(card.sourceId, ["reader_render_view", card.sourceId], ()` — const, line 994
- `const pdfRequest = ++pdfViewRequestRef.current` — const, line 1039
- `const current = ()` — const, line 1040
- `const checkReads = useCheckReads()` — const, line 1078
- `const checkReadsSeen = useRef(checkReads)` — const, line 1079
- `const shown = render` — const, line 1083
- `let live = true` — let, line 1085
- `const pdfRequest = ++pdfViewRequestRef.current` — const, line 1094
- `const current = ()` — const, line 1095
- `const resumedRef = useRef(false)` — const, line 1115
- `const trail = initialSource.besideTrail ?? null` — const, line 1119
- `const activeBlock = useMemo(()` — const, line 1136
- `const pdfHighlights: PdfHighlight[] = useMemo(()` — const, line 1145
- `const list: PdfHighlight[] = []` — const, line 1146
- `const base =` — const, line 1149
- `const placed = highlightFromPlacement(base, a.placement)` — const, line 1151
- `const segments = a.segments.flatMap((s)` — const, line 1156
- `const annotatedSpans = useMemo( ()` — const, line 1163
- `const annotationBySpan = useMemo(()` — const, line 1168
- `const map = new Map<string, MarginAnnotation>()` — const, line 1169
- `const before = map.get(spanId)` — const, line 1173
- `const boundaryBlock = useMemo(()` — const, line 1179
- `const revealedPassages = useMemo(()` — const, line 1181
- `const revealed = new Set(revealedSections)` — const, line 1182
- `const map = new Map<string,` — const, line 1183
- `const revealedGuidanceSpans = useMemo(()` — const, line 1192
- `const protection = (pdfView && pdfView.extractionId === render?.extractionId ? pdfView.protection : null) ?? render?.protection ?? null` — const, line 1197
- `const protectedSelection = selectionProtected(protection, selection)` — const, line 1198
- `const protectionMessage = protectedSelection ? protection?.message ?? "This passage is held out of LearnLoop's models." : null` — const, line 1199
- `const askProtected = groundingProtected(protection, askGroundingSpans(inquiry ? parentExchange : null, selection, activeSpan))` — const, line 1203
- `const askProtectionMessage = askProtected ? protection?.message ?? "This passage is held out of LearnLoop's models." : null` — const, line 1204
- `const editCaptureText = useCallback((text: string)` — const, line 1209
- `const resetCaptureText = useCallback(()` — const, line 1212
- `const saveAnnotationEdit = useCallback(async ()` — const, line 1224
- `const reanchorAnnotation = useCallback(async (annotationId: string)` — const, line 1246
- `const result = await api.readerReanchor(` — const, line 1250
- `const manualAnchorToSelection = useCallback(async (annotationId: string)` — const, line 1267
- `const deleteAnnotation = useCallback(async (annotationId: string)` — const, line 1290
- `const target = annotations.find((a)` — const, line 1291
- `const reading = render ?` — const, line 1292
- `const epoch = sourceEpochRef.current` — const, line 1293
- `const undoRemove = useCallback(async ()` — const, line 1308
- `const last = removed` — const, line 1309
- `const epoch = sourceEpochRef.current` — const, line 1315
- `const result = await api.readerRestoreAnnotation(` — const, line 1317
- `const timer = window.setTimeout(()` — const, line 1330
- `const onKey = (event: KeyboardEvent)` — const, line 1336
- `const target = event.target` — const, line 1339
- `const openAnnotationNote = useCallback((annotationId: string)` — const, line 1347
- `const target = annotations.find((a)` — const, line 1348
- `const windowNotesOnRef = useRef(false)` — const, line 1358
- `const windowOpenNote = windowed?.openNote ?? null` — const, line 1360
- `const windowOpenNoteRequest = windowed?.openNoteRequest ?? 0` — const, line 1361
- `const openedNote = useRef<string | null>(null)` — const, line 1362
- `const asked = windowOpenNote ? `$` — const, line 1364
- `const nodesForRange = useCallback((range: Range): Array<` — const, line 1376
- `const container = bodyRef.current` — const, line 1377
- `const nodes: Array<` — const, line 1379
- `const seen = new Set<string>()` — const, line 1380
- `const spanId = el.dataset.spanId` — const, line 1382
- `let intersects = false` — let, line 1384
- `const sub = document.createRange()` — const, line 1391
- `const quote = sub.toString().replace(/\s+/g, " ").trim()` — const, line 1399
- `const block = renderBlocksBySpan.get(spanId)` — const, line 1404
- `const collectSelectionNodes = useCallback((): Array<` — const, line 1410
- `const sel = window.getSelection()` — const, line 1411
- `const runIntentRef = useRef<(action: ReaderIntentActionDto, text: string, how: IntentRunHow)` — const, line 1419
- `const cancelIntentRunRef = useRef<(cancel: IntentCancel)` — const, line 1420
- `const selectionSpanIds = useMemo( ()` — const, line 1421
- `const intentBox = useIntentBox(` — const, line 1425
- `const openActiveRail = useCallback(()` — const, line 1439
- `const activeCtl = useActiveReading(` — const, line 1442
- `const libraryCtl = useLibraryAsk(` — const, line 1451
- `const keptCtl = useKeptComparisons(` — const, line 1453
- `const notesCtl = useNoteMarks(` — const, line 1455
- `const windowActive = useWindowLifecycle().state === "active"` — const, line 1461
- `const pdfMarks = (): ReadonlyMap<string, ReactNode> | null` — const, line 1470
- `const cues = cueMarksFor("pdf")` — const, line 1471
- `const merged = new Map<string, ReactNode>(cues ?? [])` — const, line 1473
- `const cue = merged.get(spanId)` — const, line 1475
- `const before = merged.get(spanId)` — const, line 1480
- `const comparing = Boolean(render) && !offline && !working && (libraryCtl.open || libraryCompose !== null)` — const, line 1486
- `const comparingStacked = useComparingStacked(comparing && libraryCtl.byPoint)` — const, line 1488
- `const sbs = useSideBySide(` — const, line 1490
- `const node = bodyRef.current?.querySelector(`[data-span-id="$` — const, line 1498
- `const sectionInView = render && currentGuideSection ? `$` — const, line 1510
- `const onSectionRef = useRef(windowed?.onSection)` — const, line 1511
- `const sbsPanes = sbs.panes && !comparing` — const, line 1521
- `const sbsPanesRef = useRef(false)` — const, line 1522
- `const sbsShownRef = useRef(false)` — const, line 1527
- `const sbsRef = useRef(sbs)` — const, line 1529
- `const sbsEscBusyRef = useRef(false)` — const, line 1532
- `const sbsPaneRef = useRef<HTMLDivElement | null>(null)` — const, line 1534
- `const runSideIntentRef = useRef<(action: ReaderIntentActionDto, text: string, how: IntentRunHow)` — const, line 1539
- `const cancelSideIntentRunRef = useRef<(cancel: IntentCancel)` — const, line 1540
- `const sbsSection = sbs.section && sbs.target && sbs.section.sectionId === sbs.target.sectionId ? sbs.section : null` — const, line 1541
- `type BesideRun = |` — type, line 1556
- `const besideSeq = useRef(0)` — const, line 1565
- `const besideRunRef = useRef<(run: BesideRun)` — const, line 1568
- `const besideDroppedRef = useRef<(run: BesideRun)` — const, line 1569
- `const openBesideRef = useRef<(hit:` — const, line 1570
- `const snapshotBesideRef = useRef<(spanId: string)` — const, line 1577
- `const shown = sbsRef.current.target` — const, line 1579
- `const takeBesideBook = useCallback((book: SourceIdentity, spanId: string, run: BesideRun)` — const, line 1583
- `const id = ++besideSeq.current` — const, line 1585
- `const sideExtractionRef = useRef<string | null>(null)` — const, line 1597
- `const checkMeFromSideCue = useCallback((request: CueCheckMeRequest, origin: CueRequestOrigin)` — const, line 1598
- `const side = useSidePane(` — const, line 1603
- `const besideRanRef = useRef(0)` — const, line 1632
- `const handoff = besideHandoff` — const, line 1634
- `const card = openCardRef.current` — const, line 1649
- `const trail = besideTrail(returnStackRef.current)` — const, line 1651
- `const work = handoff.run` — const, line 1660
- `const openComposer = useCallback((anchor: AskAnchor | null)` — const, line 1674
- `const sbsRowRef = useRef<HTMLDivElement | null>(null)` — const, line 1692
- `const startSbsResize = (event: ReactPointerEvent<HTMLDivElement>)` — const, line 1693
- `const row = sbsRowRef.current` — const, line 1694
- `const rect = row.getBoundingClientRect()` — const, line 1697
- `const move = (moved: PointerEvent)` — const, line 1698
- `const offs: Array<()` — const, line 1701
- `const up = ()` — const, line 1702
- `const touchMain = ()` — const, line 1712
- `const touchedRef = useRef(windowed?.onTouched)` — const, line 1717
- `const pairKeyRef = useRef(windowed?.onPairKey)` — const, line 1719
- `const onKey = (event: KeyboardEvent)` — const, line 1727
- `const target = event.target` — const, line 1729
- `const ctl = sbsRef.current` — const, line 1731
- `const open = ctl.panes || ctl.sheet` — const, line 1732
- `const shown = sbsShownRef.current` — const, line 1733
- `const mod = event.ctrlKey || event.metaKey` — const, line 1734
- `const side = sbsPaneRef.current` — const, line 1751
- `const inSide = target instanceof Element && Boolean(target.closest("[data-side-by-side-pane]"))` — const, line 1752
- `const inMain = target instanceof Node && Boolean(bodyRef.current?.contains(target))` — const, line 1758
- `const askLibraryHere = useCallback((query: string, entry: LibraryAskEntry, spanIds: string[], box = false, anchor?: SourceIdentity)` — const, line 1767
- `const identity = anchor ?? identityOf(render)` — const, line 1774
- `const request =` — const, line 1775
- `const closeLibrary = useCallback(()` — const, line 1780
- `const onKey = (event: KeyboardEvent)` — const, line 1787
- `const onMouseUp = useCallback(()` — const, line 1797
- `const sel = window.getSelection()` — const, line 1798
- `const quote = selectionQuote(sel.getRangeAt(0), sel.toString()).replace(/\s+/g, " ").trim()` — const, line 1802
- `const nodes = collectSelectionNodes()` — const, line 1804
- `const domBoxesRef = useRef<number[][]>([])` — const, line 1833
- `const domDragRef = useRef<` — const, line 1834
- `const domPointFromClient = useCallback((clientX: number, clientY: number): [number, number] | null` — const, line 1836
- `const host = bodyRef.current` — const, line 1837
- `const rect = host.getBoundingClientRect()` — const, line 1839
- `const onBodyMouseDown = useCallback( (event: React.MouseEvent)` — const, line 1843
- `const target = event.target as Node` — const, line 1847
- `const point = domPointFromClient(event.clientX, event.clientY)` — const, line 1849
- `const domDrafting = domDraft !== null` — const, line 1861
- `const rectFrom = (drag:` — const, line 1864
- `const onMove = (event: MouseEvent)` — const, line 1870
- `const drag = domDragRef.current` — const, line 1871
- `const point = domPointFromClient(event.clientX, event.clientY)` — const, line 1873
- `const onUp = (event: MouseEvent)` — const, line 1876
- `const drag = domDragRef.current` — const, line 1877
- `const point = domPointFromClient(event.clientX, event.clientY)` — const, line 1881
- `const rect = rectFrom(drag, point)` — const, line 1883
- `const next = [...domBoxesRef.current, rect]` — const, line 1886
- `const offs = [hub.listen("window", "mousemove", onMove), hub.listen("window", "mouseup", onUp)]` — const, line 1892
- `const resolveDomBoxes = useCallback((boxes: number[][]): Array<` — const, line 1899
- `const host = bodyRef.current` — const, line 1900
- `const hostRect = host.getBoundingClientRect()` — const, line 1902
- `const clientBoxes = boxes.map((b)` — const, line 1903
- `const nodes: Array<` — const, line 1909
- `const seen = new Set<string>()` — const, line 1910
- `const spanId = el.dataset.spanId` — const, line 1912
- `const elRect = el.getBoundingClientRect()` — const, line 1914
- `const touches = clientBoxes.some( (b)` — const, line 1915
- `const words: string[] = []` — const, line 1919
- `const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT)` — const, line 1920
- `const text = node as Text` — const, line 1922
- `const wordPattern = /\S+/g` — const, line 1923
- `let match: RegExpExecArray | null` — let, line 1924
- `const range = document.createRange()` — const, line 1926
- `const rects = Array.from(range.getClientRects()).filter((r)` — const, line 1929
- `const cx = (Math.min(...rects.map((r)` — const, line 1931
- `const cy = (Math.min(...rects.map((r)` — const, line 1932
- `const quote = words.join(" ").replace(/\s+/g, " ").trim()` — const, line 1936
- `const commitDomBoxes = useCallback(()` — const, line 1945
- `const boxes = domBoxesRef.current` — const, line 1946
- `const nodes = resolveDomBoxes(boxes)` — const, line 1948
- `const quote = nodes.map((n)` — const, line 1954
- `const commitDomBoxesRef = useRef(commitDomBoxes)` — const, line 1963
- `const clearDomBoxes = ()` — const, line 1971
- `const onKeyDown = (event: KeyboardEvent)` — const, line 1977
- `const onKeyUp = (event: KeyboardEvent)` — const, line 1982
- `const onBlur = ()` — const, line 1988
- `const offs = [ hub.listen("window", "keydown", onKeyDown), hub.listen("window", "keyup", onKeyUp), hub.listen("window", "blur", onBlur), ]` — const, line 1989
- `const openDomTagMenu = useCallback( (request: TagMenuRequest)` — const, line 2008
- `const point = domPointFromClient(request.x, request.y)` — const, line 2010
- `const insideCommittedBox = point !== null && domBoxesRef.current.some( (box)` — const, line 2011
- `const decideProposal = useCallback(async (proposalId: string, decision: "accept" | "reject")` — const, line 2032
- `const retryRequest = useCallback(async (requestId: string)` — const, line 2045
- `const optimisticSegments = useCallback( (nodes: string | Array<string |` — const, line 2059
- `const list = Array.isArray(nodes) ? nodes : [nodes]` — const, line 2061
- `const spanId = typeof node === "string" ? node : node.spanId` — const, line 2063
- `const geometry = pdfView?.blocks.find((b)` — const, line 2064
- `const offsets = typeof node === "string" || typeof node.start !== "number" || typeof node.end !== "number" ?` — const, line 2065
- `const tagCapture = useCallback( async (action: string, target: TagMenuRequest)` — const, line 2077
- `const displayQuote = target.quote ?? WHOLE_BLOCK_QUOTE` — const, line 2081
- `const quotedNodes = (()` — const, line 2086
- `const multi = collectSelectionNodes()` — const, line 2089
- `const optimisticIds = quotedNodes ?? [target.spanId]` — const, line 2092
- `const nodes = quotedNodes ?? [` — const, line 2102
- `const receipt = await api.readerCapture(` — const, line 2103
- `const handler = (event: KeyboardEvent)` — const, line 2130
- `const clearSelection = useCallback(()` — const, line 2141
- `const railHostTab = windowed?.railHost?.tab ?? null` — const, line 2153
- `const windowExtraction = render?.extractionId ?? null` — const, line 2154
- `const onWindowTitle = windowed?.onTitle` — const, line 2159
- `const onWindowStatus = windowed?.onStatus` — const, line 2163
- `const windowWhere = currentGuideSection ? sectionWords(currentGuideSection.label) : null` — const, line 2164
- `const onWindowMediaReady = windowed?.onMediaReady` — const, line 2168
- `const onWindowJumpReady = windowed?.onJumpReady` — const, line 2174
- `const checkHeld = useCheckHeld()` — const, line 2184
- `const readingPathsOn = (Boolean(contract?.readingPaths) || Boolean(guidePlan?.sections.length)) && !offline` — const, line 2186
- `const onKey = (event: KeyboardEvent)` — const, line 2196
- `const onWindowInquiryReady = windowed?.onInquiryReady` — const, line 2205
- `const onWindowPenSurface = windowed?.onPenSurface` — const, line 2228
- `const penTextShown = Boolean(render) && !(pdfView && surface === "pdf")` — const, line 2229
- `const body = bodyRef.current` — const, line 2231
- `const jumpToAnnotation = useCallback( (a: MarginAnnotation)` — const, line 2247
- `const segment = a.segments.find((s)` — const, line 2249
- `const el = bodyRef.current?.querySelector(`[data-span-id="$` — const, line 2256
- `const alsoKeyRef = useRef<()` — const, line 2266
- `const onKey = (event: KeyboardEvent)` — const, line 2274
- `const target = event.target` — const, line 2277
- `const tabs: ReaderRailTab[] = ["guide", "ask", "notes"]` — const, line 2279
- `const startCompareRef = useRef<(request: CompareRequest)` — const, line 2305
- `const sideAnchor = Boolean(side.extractionId) && side.extractionId === request.extractionId` — const, line 2308
- `const request = compareWaitsForWork` — const, line 2315
- `const sideMarksChanged = side.marksChanged` — const, line 2325
- `const captureIn = useCallback(async (target: PaneCaptureTarget, what:` — const, line 2326
- `const common =` — const, line 2331
- `const receipt: ReaderPresetReceiptDto = "preset" in what ? await api.readerInvokePreset(` — const, line 2336
- `const drained = await api.readerDrainOutbox()` — const, line 2347
- `const invokePreset = useCallback( // RW1b: the intent box passes its own words as the annotation's learner // text, and names the intention and entry in the funnel event. // Reader CA6b: `target` is side by side's second pane (its book, revision, // reading a…` — const, line 2368
- `const note_ = learnerTextOverride ?? note` — const, line 2376
- `const nodes = selectionNodes(selection)` — const, line 2377
- `const editedText = selection.editedText?.trim()` — const, line 2378
- `const receipt = await api.readerInvokePreset(` — const, line 2390
- `const drained = await api.readerDrainOutbox()` — const, line 2414
- `const captureHighlight = useCallback(async (learnerTextOverride?: string, meta?: Record<string, unknown>, target?: PaneCaptureTarget): Promise<string | null>` — const, line 2437
- `const note_ = learnerTextOverride ?? note` — const, line 2441
- `const nodes = selectionNodes(selection)` — const, line 2442
- `const receipt = await api.readerCapture(` — const, line 2455
- `const currentHighlight = selection && selectionHighlight && selectionActions.includes("highlight") && selectionHighlight.spanId === selection.spanId && selectionHighlight.quote === selection.quote ? selectionHighlight : null` — const, line 2485
- `const saveHighlightNote = useCallback(async ()` — const, line 2490
- `const target = currentHighlight` — const, line 2491
- `const words = note.trim()` — const, line 2492
- `const learnerText = target.saved.trim() ? `$` — const, line 2494
- `const typed = note` — const, line 2495
- `const kept = ()` — const, line 2496
- `const annotationId = target.annotationId` — const, line 2507
- `const pauseArc = useCallback(async ()` — const, line 2524
- `const next = await api.readerArc(` — const, line 2528
- `const setArcPolicy = useCallback( async (policy: string)` — const, line 2535
- `const next = await api.readerArc(` — const, line 2540
- `const importJobRef = useRef<` — const, line 2552
- `const importExercise = useCallback(async (target?: PaneCaptureTarget): Promise<string | null>` — const, line 2555
- `const nodes = target ? target.nodes : selectionNodes(selection!)` — const, line 2557
- `const editedText = target ? undefined : selection!.editedText?.trim()` — const, line 2558
- `const receipt = await api.readerImportExercise(target ?` — const, line 2561
- `const exerciseImportBatchId = exerciseImport?.batchId ?? null` — const, line 2609
- `const exerciseImportActive = exerciseImport != null && ["queued", "running", "blocked"].includes(exerciseImport.status)` — const, line 2610
- `const timer = setInterval(async ()` — const, line 2614
- `const status = await api.readerExerciseImportStatus(` — const, line 2616
- `const job = importJobRef.current` — const, line 2617
- `const waited = Date.now() - job.startedAt` — const, line 2620
- `const saveOwnQuestion = useCallback(async ()` — const, line 2647
- `const saved = await api.readerAuthorQA(` — const, line 2655
- `const runCoach = useCallback(async ()` — const, line 2676
- `const lint = await api.readerCoachLint(` — const, line 2679
- `const changeMode = useCallback( async (next: string)` — const, line 2690
- `const previous = mode` — const, line 2692
- `const version = ++modeSaveVersionRef.current` — const, line 2695
- `const changeAnswerMode = useCallback( async (next: string)` — const, line 2706
- `const answerModeNext = next as ReaderAnswerMode` — const, line 2708
- `const previous = answerMode` — const, line 2709
- `const version = ++answerModeSaveVersionRef.current` — const, line 2712
- `const sendQuestionControl = useCallback( async (control: string)` — const, line 2728
- `const renderInquiryTop = useCallback((root: ReaderExchange)` — const, line 2743
- `const line = reconnect && reconnect.rootId === root.id && !muted ? ( <ReconnectLine placement="rail" question=` — const, line 2746
- `const check = inquiryChecks[root.id]` — const, line 2756
- `const inlineCheckSpans = useRef(new Map<string, string>())` — const, line 2786
- `const inlineReconnect = reconnect && reconnect.inline && !muted ? ( <ReconnectLine placement="inline" question=` — const, line 2787
- `const inlineCheckRoot = windowed && !windowed.railHost ? [...inlineCheckSpans.current.keys()].find((rootId)` — const, line 2800
- `const inlineCheck = inlineCheckRoot ? (()` — const, line 2803
- `const check = inquiryChecks[inlineCheckRoot]` — const, line 2804
- `const inlineInquiry = inlineReconnect && reconnect ?` — const, line 2829
- `const chooseDisposition = useCallback( async (d: ReaderDisposition)` — const, line 2831
- `const openLibraryHit = (hit: Pick<LibraryHitDto, "sourceId" | "extractionId" | "spanId">, pinned?: ReaderRenderViewDto): Promise<OpenOutcome>` — const, line 2850
- `const card = (library ?? []).find((candidate)` — const, line 2860
- `const spanId = readingSpan ?? activeSpan` — const, line 2863
- `const onOriginal = pdfView && surface === "pdf" && !offline` — const, line 2889
- `const epoch = sourceEpochRef.current` — const, line 2902
- `const sameBook = Boolean(render && sourceId === render.sourceId)` — const, line 2905
- `const card = (library ?? []).find((candidate)` — const, line 2906
- `const landed = await api.readerSavedPlace(` — const, line 2911
- `const landing = await api.readerRenderView(` — const, line 2925
- `const openFollowedFigure = (figure: CorrespondentFigureDto, hit: CorrespondentSectionDto)` — const, line 2935
- `const here = readingSpan && currentGuideSection.spanIds.includes(readingSpan) ? readingSpan : currentGuideSection.startSpanId` — const, line 2937
- `const compareFoundSection = (hit: CorrespondentSectionDto)` — const, line 2952
- `const here = readingSpan && currentGuideSection.spanIds.includes(readingSpan) ? readingSpan : currentGuideSection.startSpanId` — const, line 2954
- `const hideAlsoInBooks = (scope: "book" | "everywhere")` — const, line 2977
- `const before = alsoPrefs ??` — const, line 2979
- `const base = contract` — const, line 2986
- `const makeExplorable = (target: Pick<LibraryHitDto, "sourceId" | "extractionId" | "spanId">, origin: "library" | "tutor", offerRef: string): Promise<ExplorableOutcome>` — const, line 3003
- `let settle: (outcome: ExplorableOutcome)` — let, line 3010
- `const settled = new Promise<ExplorableOutcome>((resolve)` — const, line 3011
- `const press: OfferedPress =` — const, line 3012
- `const peekWorkbenchPassage = (spanId: string, target?: PassageTarget)` — const, line 3031
- `const exerciseSettings = libraryCtl.enabled ? contract?.libraryExercises ?? null : null` — const, line 3042
- `const exerciseCard = (sourceId: string | null)` — const, line 3043
- `const useExercise = (candidate: ExerciseCandidate)` — const, line 3047
- `const card = exerciseCard(candidate.sourceId ?? render?.sourceId ?? null)` — const, line 3048
- `const openExerciseInBook = (candidate: ExerciseCandidate)` — const, line 3057
- `const sourceId = candidate.sourceId ?? render?.sourceId ?? null` — const, line 3058
- `const exerciseProps: LibraryExercisesProps | null = exerciseSettings ?` — const, line 3061
- `const wbActive = wbCtl.active` — const, line 3098
- `const wbStacked = working && wbCtl.narrow` — const, line 3099
- `const wbBookHidden = Boolean(wbActive && !wbActive.session.sourceVisible)` — const, line 3102
- `const wbSourceShown = !wbStacked || wbCtl.sheetOpen` — const, line 3103
- `const wbOpenSessions = wbCtl.enabled ? wbCtl.sessions.filter((entry)` — const, line 3104
- `const wbResumeBySpan = new Map<string, (typeof wbOpenSessions)[number]>()` — const, line 3105
- `const first = entry.spanIds[0]` — const, line 3107
- `const wbLabel = (stem: string)` — const, line 3110
- `const title = problemTitle(stem)` — const, line 3111
- `const tryPathExercise = (exercise: ReadingPathExerciseDto)` — const, line 3116
- `const workThroughSelection = ()` — const, line 3124
- `const nodes = selectionNodes(selection)` — const, line 3126
- `const editedText = selection.editedText?.trim()` — const, line 3127
- `const foldBlocks = contract?.activeReading?.foldBlocks ?? 3` — const, line 3144
- `const localFold = (spanIds: string[]): string[]` — const, line 3145
- `const positions = spanIds.map((spanId)` — const, line 3146
- `const last = Math.max(...positions)` — const, line 3148
- `const mainPane: IntentPane =` — const, line 3157
- `const sidePane: IntentPane | null = side.extractionId ?` — const, line 3166
- `const sideMeta = (pane: IntentPane): Record<string, string>` — const, line 3176
- `const runIntentIn = (pane: IntentPane, action: ReaderIntentActionDto, text: string, how: IntentRunHow): Promise<IntentRunHandle | null> | void` — const, line 3178
- `const meta =` — const, line 3179
- `const effect = action.effect` — const, line 3180
- `const noteText = !action.model && intentContract && onlyNamesAnAction(text, [...intentContract.palette, ...intentContract.notesPalette]) ? "" : text` — const, line 3184
- `const sideSection = pane.side?.section ?? null` — const, line 3186
- `const anchor: AskAnchor =` — const, line 3192
- `const spanId = pane.spanIds[0] ?? activeSpan ?? readingSpan` — const, line 3220
- `const target = pane.side.target` — const, line 3244
- `const target = pane.side.target` — const, line 3250
- `const target = pane.side.target` — const, line 3256
- `const target = pane.side.target` — const, line 3266
- `const bound = wbCtl.active?.session.practiceItemId ? wbCtl.active.session.sessionId : null` — const, line 3311
- `const request: CompareRequest =` — const, line 3312
- `const region = pane.region` — const, line 3348
- `const words = text?.trim()` — const, line 3349
- `const sideShows = (extractionId: string, spanId: string): boolean` — const, line 3370
- `const checkBeside = (book: SourceIdentity, spanId: string, practiceItemId: string, proposalId: string | null)` — const, line 3373
- `const workThroughImported = (item:` — const, line 3378
- `const imported = exerciseImport` — const, line 3379
- `const spanIds = imported?.spanIds ?? (activeSpan ? [activeSpan] : [])` — const, line 3380
- `const settleShowMeLine = (key: string, patch: Partial<ShowMeLine>)` — const, line 3388
- `const requestShowMe = (ctl: FiguresCtl, run: Extract<BesideRun,` — const, line 3391
- `const key = run.lineKey` — const, line 3392
- `const runOnBook = (about: AskAbout, run: Extract<BesideRun,` — const, line 3404
- `const showMeFromAsk = ()` — const, line 3429
- `const goal = question.trim()` — const, line 3430
- `const about = parentExchange ? parentExchange.about ?? null : askComposerAnchor?.about ?? null` — const, line 3431
- `const home = parentExchange?.spanId ?? (about ? askComposerAnchor?.spanId : undefined) ?? selectionSpanIds[selectionSpanIds.length - 1] ?? readingSpan ?? activeSpan` — const, line 3432
- `const key = `show_me:$` — const, line 3435
- `const run =` — const, line 3438
- `const cancelIntentIn = (pane: IntentPane, cancel: IntentCancel)` — const, line 3447
- `const kind = cancel.action.effect.kind` — const, line 3448
- `const annotationId = handle.annotationId` — const, line 3455
- `const batchId = handle.importBatchId` — const, line 3472
- `const leaveWorkbench = (session: Parameters<typeof wbCtl.close>[0], abandonedNow = false, generation?: number)` — const, line 3486
- `const spanId = wbCtl.close(session,` — const, line 3488
- `const pickLibraryPractice = (item: ProposedItemDto, proposalId: string | null)` — const, line 3494
- `const card = openCardRef.current` — const, line 3495
- `const asked = libraryCtl.state?.request` — const, line 3499
- `const resumeMark = (spanId: string | null | undefined)` — const, line 3507
- `const entry = spanId ? wbResumeBySpan.get(spanId) : undefined` — const, line 3508
- `const verb = entry.status === "abandoned" ? "Reopen" : "Resume"` — const, line 3510
- `const placeRail = (rail: ReactNode): ReactNode` — const, line 3529
- `const host = windowed.railHost` — const, line 3531
- `const overDesk = (menu: ReactNode): ReactNode` — const, line 3540
- `const doseOfferNode = render ? ( <DoseOffer extractionId=` — const, line 3543
- `const wrapUpNode = recapCtl.wrapUpOpen ? ( <WrapUpPanel wrapUp=` — const, line 3562
- `const params = (action.params ??` — const, line 3574
- `const recapCardNode = recapCtl.recap ? ( <RecapCard recap=` — const, line 3583
- `const windowNotesOn = Boolean(windowed) && !(railOnScreen && railTab === "notes") && !offline` — const, line 3608
- `const annotationsBySpan = new Map<string, MarginAnnotation[]>()` — const, line 3610
- `const spanId = annotation.annotationId ? placedSpanIds(annotation)[0] : undefined` — const, line 3613
- `const windowNotesList = windowNotesSpan ? annotationsBySpan.get(windowNotesSpan) ?? [] : []` — const, line 3617
- `const windowNotesCard = windowNotesOn && windowNotesSpan && windowNotesList.length ? ( <div role="group" aria-label="your notes on this passage" data-window-notes="" style=` — const, line 3618
- `const windowNoteMark = (spanId: string | null | undefined): ReactNode` — const, line 3644
- `const windowActiveCard = windowed && activeReadingOn && (activeCtl.active || activeCtl.another) && !(railOnScreen && railTab === "notes") ? ( <div data-window-active-reading="" style=` — const, line 3663
- `const windowActiveSpans = activeCtl.another ? activeCtl.another.spanIds : activeCtl.active?.anchorSpanIds ?? []` — const, line 3668
- `const windowActiveSpan = windowActiveCard ? windowActiveSpans[windowActiveSpans.length - 1] ?? null : null` — const, line 3669
- `const windowChecksOn = Boolean(windowed) && !guideOnScreen && !windowGuideOpen && boundaryChecksAvailable && !working` — const, line 3675
- `const pdfChecksInWindow = windowChecksOn && Boolean(pdfView) && surface === "pdf" && !offline` — const, line 3676
- `const focusedPdfCheck = openQuestionSections.find((section)` — const, line 3677
- `const pdfCheck = pdfChecksInWindow ? focusedPdfCheck ?? pdfOfferSection : null` — const, line 3678
- `const pdfCheckExpanded = pdfCheck !== null && focusedPdfCheck?.id === pdfCheck.id && expandedPdfCheck === pdfCheck.id` — const, line 3679
- `const openCheckIds = new Set(openQuestionSections.map((section)` — const, line 3680
- `const windowCheckAt = new Map<string, ReaderGuideSectionDto>()` — const, line 3681
- `const windowChecks = (spanId: string | null | undefined): ReactNode` — const, line 3688
- `const section = spanId ? windowCheckAt.get(spanId) : undefined` — const, line 3689
- `const windowAuthoringCard = Boolean(windowed) && authoringOpen && authoringSpanId && !(railOnScreen && railTab === "notes") && !offline ? ( <div role="group" aria-label="your own question" data-window-authoring="" style=` — const, line 3709
- `const windowPathShown = Boolean(windowed && windowPathOpen && readingPathsOn && render && !working && !checkHeld && !isPaused(sourceLifecycleState))` — const, line 3731
- `const windowGuideShown = windowGuideOpen && !guideOnScreen && !checkHeld && !working` — const, line 3732
- `const windowTopShown = windowGuideShown || Boolean(recapInWindow && !working && ((recapCtl.wrapUpOpen && !drainHost) || (recapCtl.recap && !muted)))` — const, line 3733
- `const windowInlineNotes = [ ...(windowActiveCard && windowActiveSpan ? [` — const, line 3734
- `const windowPath = windowPathShown && render ? ( <ReadingPathCard extractionId=` — const, line 3740
- `const pages = pdfView?.pageSpans ?? pdfView?.blocks` — const, line 3755
- `const first = pages?.find((entry)` — const, line 3756
- `const last = pages?.find((entry)` — const, line 3757
- `const cue = blocks.find((block)` — const, line 3759
- `const start = cue?.match(/^t=(\d+(?:\.\d+)?)-/)?.[1]` — const, line 3760
- `const seconds = Math.floor(Number(start))` — const, line 3762
- `const windowPathHost = windowPath ? bodyRef.current?.closest(".desk-shell") : null` — const, line 3789
- `const guideHeader = (!windowed || guideOnScreen) && ((recapCtl.wrapUpOpen && !drainHost) || (recapCtl.recap && !muted)) ? ( <>` — const, line 3794
- `const guideFooter = cueCtl.cues ? ( <CueFooter density=` — const, line 3800
- `const guideRail = (visible: boolean, inWindow: boolean): ReactNode` — const, line 3810
- `const target = event.target` — const, line 4012
- `const isSection = (block.blockType ?? "") === "Section"` — const, line 4275
- `const active = activeSpan === block.spanId` — const, line 4276
- `const guidePassage = block.spanId ? revealedPassages.get(block.spanId) : undefined` — const, line 4277
- `const cueMark = block.spanId ? cueCtl.markOn(block.spanId) : null` — const, line 4278
- `const endSection = block.spanId ? guideSectionByEnd.get(block.spanId) : undefined` — const, line 4279
- `const skimStyle = flow?.skimEnabled && flow.skimFacets && flow.activeSkimFacets ? skimStyleForSpan(block.spanId, flow.skimFacets, flow.activeSkimFacets, true) : undefined` — const, line 4280
- `const spanFormulaDag = block.spanId && flow?.openFormulaDags ? flow.openFormulaDags[block.spanId] : undefined` — const, line 4283
- `const spanSymbolGloss = block.spanId && flow?.activeSymbolGloss?.spanId === block.spanId ? flow.activeSymbolGloss.entry : null` — const, line 4284
- `const spanFluidPeek = block.spanId && flow?.activeFluidPeek?.anchorSpanId === block.spanId ? flow.activeFluidPeek.peek : null` — const, line 4285
- `const spanCheckpoint = block.spanId && flow?.checkpointSection?.endSpanId === block.spanId ? flow.checkpointSection : null` — const, line 4286
- `const endQuestionAvailable = Boolean(endSection && endSection.question?.readingPhase === "after_section" && offeredCheckSections.has(endSection.id))` — const, line 4288
- `const folded = Boolean(block.spanId && activeCtl.folded.has(block.spanId))` — const, line 4292
- `const firstFolded = folded && !(i > 0 && blocks[i - 1].spanId && activeCtl.folded.has(blocks[i - 1].spanId ?? ""))` — const, line 4293
- `const offerSection = endSection && !muted && !dismissedSections.includes(endSection.id) && !completedSections.includes(endSection.id) && ((endQuestionAvailable && endSection.question !== null) || endSection.suggestedPassages.length > 0)` — const, line 4294
- `const sel = window.getSelection()` — const, line 4319
- `const quote = sel && !sel.isCollapsed ? sel.toString().replace(/\s+/g, " ").trim() : ""` — const, line 4320
- `const cue = side.cues.markOn(spanId)` — const, line 4485
- `const node = sbsPaneRef.current?.querySelector(`[data-sbs-span="$` — const, line 4513
- `const node = sbsPaneRef.current?.querySelector(`[data-sbs-span="$` — const, line 4536
- `const active = railTab === tab` — const, line 4639
- `const waiting = tab === "guide" && pendingQuickCheckCount > 0` — const, line 4643
- `const marked = tab === "ask" && askTabMarked && !active` — const, line 4644
- `const run =` — const, line 4895
- `const book = exchange?.about ?? render` — const, line 4904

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
- [[Reference/Desktop/TypeScript/screens/desks/checks/holdContext|src/screens/desks/checks/holdContext.ts]] — import-or-re-export; imports `useCheckHeld`, `useCheckReads`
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
- [[Reference/Desktop/TypeScript/screens/reader/LibraryPane|src/screens/reader/LibraryPane.tsx]] — import-or-re-export; imports `LibraryPane`, `useComparingStacked`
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
