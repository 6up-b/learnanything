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
| Source lines | 4996 |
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

- `export const READER_MODE_OPTIONS = [` — const, line 111
- `export const SIDE_PATH_COPY =` — const, line 197
- `export interface SourceFlowProps` — interface, line 219
- `export function ScopedSource(` — function, line 248

## Internal implementation anchors

- `const NO_SECTIONS: never[] = []` — const, line 110
- `const TAG_ACTIONS: Array<` — const, line 120
- `const WHOLE_BLOCK_QUOTE = "(whole block)"` — const, line 127
- `type ReaderRailTab = "guide" | "ask" | "notes"` — type, line 128
- `const HEALTH_COLOR: Record<string, "green" | "amber" | "pink" | "slate"> =` — const, line 129
- `const FIGURE_PAGE_NOT_OPENED = "That page couldn't be opened."` — const, line 136
- `type OpenOutcome = "opened" | "preparing" | "not_opened"` — type, line 138
- `interface OfferedPress` — interface, line 141
- `const OFFER_OUTCOME: Record<FigureRequestOutcome, ExplorableOutcome> =` — const, line 151
- `const BADGED_HEALTH = new Set(["suspect", "failed"])` — const, line 156
- `interface RemovedAnnotation` — interface, line 159
- `const UNDO_REMOVE_MS = 10_000` — const, line 168
- `interface SelectionHighlight` — interface, line 170
- `function newKey(): string` — function, line 176
- `function identityOf(view: Pick<ReaderRenderViewDto, "sourceId" | "revisionId" | "extractionId">): SourceIdentity` — function, line 184
- `function sectionIdentity(section:` — function, line 188
- `function RailScope(` — function, line 192
- `const lifecycle = useWindowLifecycle()` — const, line 193
- `const mainPaneOwnsCueKey = (event: KeyboardEvent): boolean` — const, line 203
- `interface IntentPane` — interface, line 207
- `const hub = useListenerHub()` — const, line 284
- `const windowPaused = useWindowPaused()` — const, line 286
- `const contractQuery = useCachedQuery(["reader_prompt_contract"], ()` — const, line 290
- `const contract: ReaderPromptContractDto | null = contractQuery.data ?? null` — const, line 294
- `const offline = false` — const, line 300
- `const libraryQuery = useCachedQuery(["get_source_library"], ()` — const, line 305
- `const sidecarDown = libraryQuery.data === undefined && libraryQuery.error !== null` — const, line 306
- `const library: SourceLibraryCard[] | null = libraryQuery.data?.sources ?? (sidecarDown ? [] : null)` — const, line 307
- `const openingRef = useRef<string | null>(null)` — const, line 313
- `const savingHighlightNote = useRef(false)` — const, line 325
- `const hostedRailTab = useRef<"guide" | "notes" | null>(windowed?.railHost?.tab ?? null)` — const, line 332
- `const askPanelOn = algoConfig().ask !== null` — const, line 343
- `const storedStyle = useStoredHelpStyle()` — const, line 344
- `const answerMode: ReaderAnswerMode = askPanelOn ? STYLE_ANSWER_MODE[storedStyle] : answerModeChosen` — const, line 345
- `const pdfViewRequestRef = useRef(0)` — const, line 367
- `const pdfCheckPanelId = useId()` — const, line 370
- `const sourceEpochRef = useRef(0)` — const, line 393
- `const railCollapsed = false` — const, line 400
- `const bodyRef = useRef<HTMLDivElement | null>(null)` — const, line 401
- `const railRef = useRef<HTMLDivElement | null>(null)` — const, line 402
- `const paneRef = useRef<PdfReaderPaneHandle | null>(null)` — const, line 403
- `const watchRef = useRef<WatchPanelHandle | null>(null)` — const, line 404
- `const askComposerRef = useRef<HTMLTextAreaElement | null>(null)` — const, line 405
- `const modeSaveVersionRef = useRef(0)` — const, line 406
- `const answerModeSaveVersionRef = useRef(0)` — const, line 407
- `const enabled = contract?.readerEnabled ?? true` — const, line 423
- `const inquiry = contract?.inquiryEnabled === true` — const, line 426
- `const muted = inquiry && mode === "skim"` — const, line 429
- `const intentContract = inquiry && !offline ? contract?.intent ?? null : null` — const, line 432
- `const activeReadingOn = inquiry && !offline && Boolean(contract?.activeReading)` — const, line 433
- `const openFigureSource = useRef<((extractionId: string, spanId: string)` — const, line 437
- `const figureOpenSource = useCallback((extractionId: string, spanId: string)` — const, line 438
- `const figuresCtl = useFigures(` — const, line 439
- `const figureOffersOn = Boolean(contract?.figures?.offers) && !offline` — const, line 445
- `const showMeOn = Boolean(contract?.figures?.showMe) && !offline` — const, line 449
- `const waitingOfferRef = useRef<OfferedPress | null>(null)` — const, line 455
- `const lapseOffered = useCallback((press: OfferedPress, outcome: ExplorableOutcome)` — const, line 460
- `const press = offeredFigure` — const, line 467
- `const open = render?.extractionId ?? null` — const, line 469
- `const readerTutor = contract?.readerTutor ?? null` — const, line 492
- `const askWorkbenchSessionRef = useRef<string | null>(null)` — const, line 494
- `const askPersonalizedOn = askPersonalized ?? readerTutor?.personalizedDefault ?? true` — const, line 499
- `const askPersonalizedRef = useRef<boolean | null>(null)` — const, line 500
- `const askComposerAnchorRef = useRef<AskAnchor | null>(null)` — const, line 505
- `const blocks: ReaderRenderBlockDto[] = useMemo( ()` — const, line 511
- `const renderBlocksBySpan = useMemo( ()` — const, line 515
- `const visit = useReaderVisit(` — const, line 521
- `const showGuideRail = useCallback(()` — const, line 527
- `const progress = useReadingProgress(` — const, line 530
- `const doseVisitId = useCallback(()` — const, line 547
- `const refreshAnnotations = useCallback(async ()` — const, line 549
- `const epoch = sourceEpochRef.current` — const, line 551
- `const result = await cachedSourceRead( render.sourceId, ["reader_source_annotations", render.sourceId, render.extractionId], ()` — const, line 555
- `const rows = (result.annotations as Array<Record<string, unknown>>) ?? []` — const, line 562
- `const version = (r.version as Record<string, unknown>) ??` — const, line 565
- `const segments = (r.segments as Array<Record<string, unknown>>) ?? []` — const, line 566
- `const anchor = (r.anchor as Record<string, unknown>) ??` — const, line 567
- `const annotation = (r.annotation as Record<string, unknown>) ??` — const, line 568
- `const placement = r.placement as ReaderAnnotationPlacementDto | undefined` — const, line 569
- `let page: number | null = null` — let, line 579
- `let bbox: number[] | null = null` — let, line 580
- `const geometry = s.geometryJson ? (JSON.parse(String(s.geometryJson)) as` — const, line 582
- `const openSourceRef = useRef<((card: SourceLibraryCard, jumpSpan?: string, options?:` — const, line 600
- `const openCardRef = useRef<SourceLibraryCard | null>(null)` — const, line 626
- `const openExtractionRef = useRef<string | null>(null)` — const, line 628
- `const reloadGuidePlan = useCallback(async ()` — const, line 630
- `const extractionId = render.extractionId` — const, line 632
- `const plan = await readGuidePlan(render.sourceId, extractionId,` — const, line 634
- `const spanOrder = useMemo( ()` — const, line 647
- `const cueSurface = watch ? "watch" : pdfView && surface === "pdf" && !offline ? "pdf" : render && !watchLoading ? "text" : "none"` — const, line 651
- `const checkMeFromCue = useCallback((request: CueCheckMeRequest, origin: CueRequestOrigin)` — const, line 654
- `const card = openCardRef.current` — const, line 655
- `const wbProps = useMemo<ReaderWorkbenchProps | undefined>(()` — const, line 665
- `const submitted = workbench?.onSubmitted` — const, line 666
- `const trail = besideTrail(returnStackRef.current)` — const, line 671
- `const wbCtl = useReaderWorkbench(` — const, line 676
- `const workOnPad = windowed?.onWorkOnPad ?? null` — const, line 685
- `const active = wbCtl.active` — const, line 687
- `const working = wbCtl.active !== null && !workOnPad` — const, line 696
- `const alsoOn = Boolean(contract?.correspondence?.alsoInBooks) && !offline` — const, line 700
- `const alsoHidden = alsoPrefs ? alsoPrefs.everywhere || Boolean(render && alsoPrefs.sources.includes(render.sourceId)) : Boolean(contract?.correspondence?.hiddenEverywhere) || Boolean(render && (contract?.correspondence?.hiddenSources ?? []).includes(render.so…` — const, line 705
- `const peekCrumbShown = alsoPeek ?? findPeek` — const, line 715
- `const pathRefreshKey = readingPathRefreshKey(` — const, line 730
- `const tryFirstRef = useRef<((spanId: string)` — const, line 744
- `const cueCtl = useReaderCues(` — const, line 745
- `const recapCtl = useReaderRecap(` — const, line 760
- `const sourceLifecycleState = useWindowLifecycle().state` — const, line 776
- `const railOnScreen = windowed ? Boolean(windowed.railHost) && !isPaused(windowed.railHost?.lifecycle.state ?? "hidden") : !isPaused(sourceLifecycleState)` — const, line 777
- `const guideOnScreen = railOnScreen && railTab === "guide"` — const, line 781
- `const recapInWindow = Boolean(windowed) && !guideOnScreen` — const, line 782
- `const recapShown = Boolean(railOnScreen && recapCtl.recap && !recapCtl.collapsed && !muted && railTab === "guide" && !(inquiry && railCollapsed) && !working) || Boolean(recapInWindow && recapCtl.recap && !recapCtl.collapsed && !muted && !working && !isPaused(…` — const, line 783
- `const drainHost = windowed?.drainHost ?? null` — const, line 791
- `const wrapUpForDrain = useRef(false)` — const, line 792
- `const recapSetStatus = useCallback(async (rootId: string, resolution: "open" | "resolved", trigger: "chip" | "undo" = "chip")` — const, line 808
- `const root = history.find((entry)` — const, line 809
- `const recapRevisited = useCallback((rootId: string)` — const, line 822
- `const root = history.find((entry)` — const, line 823
- `const recapRevisit = useCallback(async (rootId: string)` — const, line 826
- `const root = history.find((entry)` — const, line 827
- `const recapOpenInquiry = useCallback((rootId: string, spanId: string)` — const, line 833
- `const renderMark = (cue: ReaderCueDto, markSurface: "text" | "pdf" | "watch")` — const, line 836
- `const cueMarksFor = (markSurface: "pdf" | "watch")` — const, line 856
- `let cancelled = false` — let, line 865
- `const scroller = railRef.current` — const, line 898
- `const clamp = ()` — const, line 900
- `const max = Math.max(0, scroller.scrollHeight - scroller.clientHeight)` — const, line 901
- `const observer = new ResizeObserver(clamp)` — const, line 904
- `const resetSourceState = useCallback(()` — const, line 913
- `const openSource = useCallback( async ( card: SourceLibraryCard, jumpSpan?: string, // jumpReading: the reading jumpSpan was found on (a search hit, a // return)` — const, line 962
- `const handoff = options.handoff ?? null` — const, line 972
- `const view = options.view ?? await cachedSourceRead(card.sourceId, ["reader_render_view", card.sourceId], ()` — const, line 989
- `const pdfRequest = ++pdfViewRequestRef.current` — const, line 1034
- `const current = ()` — const, line 1035
- `const resumedRef = useRef(false)` — const, line 1072
- `const trail = initialSource.besideTrail ?? null` — const, line 1076
- `const activeBlock = useMemo(()` — const, line 1093
- `const pdfHighlights: PdfHighlight[] = useMemo(()` — const, line 1102
- `const list: PdfHighlight[] = []` — const, line 1103
- `const base =` — const, line 1106
- `const placed = highlightFromPlacement(base, a.placement)` — const, line 1108
- `const segments = a.segments.flatMap((s)` — const, line 1113
- `const annotatedSpans = useMemo( ()` — const, line 1120
- `const annotationBySpan = useMemo(()` — const, line 1125
- `const map = new Map<string, MarginAnnotation>()` — const, line 1126
- `const before = map.get(spanId)` — const, line 1130
- `const boundaryBlock = useMemo(()` — const, line 1136
- `const revealedPassages = useMemo(()` — const, line 1138
- `const revealed = new Set(revealedSections)` — const, line 1139
- `const map = new Map<string,` — const, line 1140
- `const revealedGuidanceSpans = useMemo(()` — const, line 1149
- `const protection = (pdfView && pdfView.extractionId === render?.extractionId ? pdfView.protection : null) ?? render?.protection ?? null` — const, line 1154
- `const protectedSelection = selectionProtected(protection, selection)` — const, line 1155
- `const protectionMessage = protectedSelection ? protection?.message ?? "This passage is held out of LearnLoop's models." : null` — const, line 1156
- `const askProtected = groundingProtected(protection, askGroundingSpans(inquiry ? parentExchange : null, selection, activeSpan))` — const, line 1160
- `const askProtectionMessage = askProtected ? protection?.message ?? "This passage is held out of LearnLoop's models." : null` — const, line 1161
- `const editCaptureText = useCallback((text: string)` — const, line 1166
- `const resetCaptureText = useCallback(()` — const, line 1169
- `const saveAnnotationEdit = useCallback(async ()` — const, line 1181
- `const reanchorAnnotation = useCallback(async (annotationId: string)` — const, line 1203
- `const result = await api.readerReanchor(` — const, line 1207
- `const manualAnchorToSelection = useCallback(async (annotationId: string)` — const, line 1224
- `const deleteAnnotation = useCallback(async (annotationId: string)` — const, line 1247
- `const target = annotations.find((a)` — const, line 1248
- `const reading = render ?` — const, line 1249
- `const epoch = sourceEpochRef.current` — const, line 1250
- `const undoRemove = useCallback(async ()` — const, line 1265
- `const last = removed` — const, line 1266
- `const epoch = sourceEpochRef.current` — const, line 1272
- `const result = await api.readerRestoreAnnotation(` — const, line 1274
- `const timer = window.setTimeout(()` — const, line 1287
- `const onKey = (event: KeyboardEvent)` — const, line 1293
- `const target = event.target` — const, line 1296
- `const openAnnotationNote = useCallback((annotationId: string)` — const, line 1304
- `const target = annotations.find((a)` — const, line 1305
- `const windowNotesOnRef = useRef(false)` — const, line 1315
- `const windowOpenNote = windowed?.openNote ?? null` — const, line 1317
- `const windowOpenNoteRequest = windowed?.openNoteRequest ?? 0` — const, line 1318
- `const openedNote = useRef<string | null>(null)` — const, line 1319
- `const asked = windowOpenNote ? `$` — const, line 1321
- `const nodesForRange = useCallback((range: Range): Array<` — const, line 1333
- `const container = bodyRef.current` — const, line 1334
- `const nodes: Array<` — const, line 1336
- `const seen = new Set<string>()` — const, line 1337
- `const spanId = el.dataset.spanId` — const, line 1339
- `let intersects = false` — let, line 1341
- `const sub = document.createRange()` — const, line 1348
- `const quote = sub.toString().replace(/\s+/g, " ").trim()` — const, line 1356
- `const block = renderBlocksBySpan.get(spanId)` — const, line 1361
- `const collectSelectionNodes = useCallback((): Array<` — const, line 1367
- `const sel = window.getSelection()` — const, line 1368
- `const runIntentRef = useRef<(action: ReaderIntentActionDto, text: string, how: IntentRunHow)` — const, line 1376
- `const cancelIntentRunRef = useRef<(cancel: IntentCancel)` — const, line 1377
- `const selectionSpanIds = useMemo( ()` — const, line 1378
- `const intentBox = useIntentBox(` — const, line 1382
- `const openActiveRail = useCallback(()` — const, line 1396
- `const activeCtl = useActiveReading(` — const, line 1399
- `const libraryCtl = useLibraryAsk(` — const, line 1408
- `const keptCtl = useKeptComparisons(` — const, line 1410
- `const notesCtl = useNoteMarks(` — const, line 1412
- `const windowActive = useWindowLifecycle().state === "active"` — const, line 1418
- `const pdfMarks = (): ReadonlyMap<string, ReactNode> | null` — const, line 1427
- `const cues = cueMarksFor("pdf")` — const, line 1428
- `const merged = new Map<string, ReactNode>(cues ?? [])` — const, line 1430
- `const cue = merged.get(spanId)` — const, line 1432
- `const before = merged.get(spanId)` — const, line 1437
- `const comparing = Boolean(render) && !offline && !working && (libraryCtl.open || libraryCompose !== null)` — const, line 1443
- `const comparingStacked = useComparingStacked(comparing && libraryCtl.byPoint)` — const, line 1445
- `const sbs = useSideBySide(` — const, line 1447
- `const node = bodyRef.current?.querySelector(`[data-span-id="$` — const, line 1455
- `const sectionInView = render && currentGuideSection ? `$` — const, line 1467
- `const onSectionRef = useRef(windowed?.onSection)` — const, line 1468
- `const sbsPanes = sbs.panes && !comparing` — const, line 1478
- `const sbsPanesRef = useRef(false)` — const, line 1479
- `const sbsShownRef = useRef(false)` — const, line 1484
- `const sbsRef = useRef(sbs)` — const, line 1486
- `const sbsEscBusyRef = useRef(false)` — const, line 1489
- `const sbsPaneRef = useRef<HTMLDivElement | null>(null)` — const, line 1491
- `const runSideIntentRef = useRef<(action: ReaderIntentActionDto, text: string, how: IntentRunHow)` — const, line 1496
- `const cancelSideIntentRunRef = useRef<(cancel: IntentCancel)` — const, line 1497
- `const sbsSection = sbs.section && sbs.target && sbs.section.sectionId === sbs.target.sectionId ? sbs.section : null` — const, line 1498
- `type BesideRun = |` — type, line 1513
- `const besideSeq = useRef(0)` — const, line 1522
- `const besideRunRef = useRef<(run: BesideRun)` — const, line 1525
- `const besideDroppedRef = useRef<(run: BesideRun)` — const, line 1526
- `const openBesideRef = useRef<(hit:` — const, line 1527
- `const snapshotBesideRef = useRef<(spanId: string)` — const, line 1534
- `const shown = sbsRef.current.target` — const, line 1536
- `const takeBesideBook = useCallback((book: SourceIdentity, spanId: string, run: BesideRun)` — const, line 1540
- `const id = ++besideSeq.current` — const, line 1542
- `const sideExtractionRef = useRef<string | null>(null)` — const, line 1554
- `const checkMeFromSideCue = useCallback((request: CueCheckMeRequest, origin: CueRequestOrigin)` — const, line 1555
- `const side = useSidePane(` — const, line 1560
- `const besideRanRef = useRef(0)` — const, line 1589
- `const handoff = besideHandoff` — const, line 1591
- `const card = openCardRef.current` — const, line 1606
- `const trail = besideTrail(returnStackRef.current)` — const, line 1608
- `const work = handoff.run` — const, line 1617
- `const openComposer = useCallback((anchor: AskAnchor | null)` — const, line 1631
- `const sbsRowRef = useRef<HTMLDivElement | null>(null)` — const, line 1649
- `const startSbsResize = (event: ReactPointerEvent<HTMLDivElement>)` — const, line 1650
- `const row = sbsRowRef.current` — const, line 1651
- `const rect = row.getBoundingClientRect()` — const, line 1654
- `const move = (moved: PointerEvent)` — const, line 1655
- `const offs: Array<()` — const, line 1658
- `const up = ()` — const, line 1659
- `const touchMain = ()` — const, line 1669
- `const touchedRef = useRef(windowed?.onTouched)` — const, line 1674
- `const pairKeyRef = useRef(windowed?.onPairKey)` — const, line 1676
- `const onKey = (event: KeyboardEvent)` — const, line 1684
- `const target = event.target` — const, line 1686
- `const ctl = sbsRef.current` — const, line 1688
- `const open = ctl.panes || ctl.sheet` — const, line 1689
- `const shown = sbsShownRef.current` — const, line 1690
- `const mod = event.ctrlKey || event.metaKey` — const, line 1691
- `const side = sbsPaneRef.current` — const, line 1708
- `const inSide = target instanceof Element && Boolean(target.closest("[data-side-by-side-pane]"))` — const, line 1709
- `const inMain = target instanceof Node && Boolean(bodyRef.current?.contains(target))` — const, line 1715
- `const askLibraryHere = useCallback((query: string, entry: LibraryAskEntry, spanIds: string[], box = false, anchor?: SourceIdentity)` — const, line 1724
- `const identity = anchor ?? identityOf(render)` — const, line 1731
- `const request =` — const, line 1732
- `const closeLibrary = useCallback(()` — const, line 1737
- `const onKey = (event: KeyboardEvent)` — const, line 1744
- `const onMouseUp = useCallback(()` — const, line 1754
- `const sel = window.getSelection()` — const, line 1755
- `const quote = selectionQuote(sel.getRangeAt(0), sel.toString()).replace(/\s+/g, " ").trim()` — const, line 1759
- `const nodes = collectSelectionNodes()` — const, line 1761
- `const domBoxesRef = useRef<number[][]>([])` — const, line 1790
- `const domDragRef = useRef<` — const, line 1791
- `const domPointFromClient = useCallback((clientX: number, clientY: number): [number, number] | null` — const, line 1793
- `const host = bodyRef.current` — const, line 1794
- `const rect = host.getBoundingClientRect()` — const, line 1796
- `const onBodyMouseDown = useCallback( (event: React.MouseEvent)` — const, line 1800
- `const target = event.target as Node` — const, line 1804
- `const point = domPointFromClient(event.clientX, event.clientY)` — const, line 1806
- `const domDrafting = domDraft !== null` — const, line 1818
- `const rectFrom = (drag:` — const, line 1821
- `const onMove = (event: MouseEvent)` — const, line 1827
- `const drag = domDragRef.current` — const, line 1828
- `const point = domPointFromClient(event.clientX, event.clientY)` — const, line 1830
- `const onUp = (event: MouseEvent)` — const, line 1833
- `const drag = domDragRef.current` — const, line 1834
- `const point = domPointFromClient(event.clientX, event.clientY)` — const, line 1838
- `const rect = rectFrom(drag, point)` — const, line 1840
- `const next = [...domBoxesRef.current, rect]` — const, line 1843
- `const offs = [hub.listen("window", "mousemove", onMove), hub.listen("window", "mouseup", onUp)]` — const, line 1849
- `const resolveDomBoxes = useCallback((boxes: number[][]): Array<` — const, line 1856
- `const host = bodyRef.current` — const, line 1857
- `const hostRect = host.getBoundingClientRect()` — const, line 1859
- `const clientBoxes = boxes.map((b)` — const, line 1860
- `const nodes: Array<` — const, line 1866
- `const seen = new Set<string>()` — const, line 1867
- `const spanId = el.dataset.spanId` — const, line 1869
- `const elRect = el.getBoundingClientRect()` — const, line 1871
- `const touches = clientBoxes.some( (b)` — const, line 1872
- `const words: string[] = []` — const, line 1876
- `const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT)` — const, line 1877
- `const text = node as Text` — const, line 1879
- `const wordPattern = /\S+/g` — const, line 1880
- `let match: RegExpExecArray | null` — let, line 1881
- `const range = document.createRange()` — const, line 1883
- `const rects = Array.from(range.getClientRects()).filter((r)` — const, line 1886
- `const cx = (Math.min(...rects.map((r)` — const, line 1888
- `const cy = (Math.min(...rects.map((r)` — const, line 1889
- `const quote = words.join(" ").replace(/\s+/g, " ").trim()` — const, line 1893
- `const commitDomBoxes = useCallback(()` — const, line 1902
- `const boxes = domBoxesRef.current` — const, line 1903
- `const nodes = resolveDomBoxes(boxes)` — const, line 1905
- `const quote = nodes.map((n)` — const, line 1911
- `const commitDomBoxesRef = useRef(commitDomBoxes)` — const, line 1920
- `const clearDomBoxes = ()` — const, line 1928
- `const onKeyDown = (event: KeyboardEvent)` — const, line 1934
- `const onKeyUp = (event: KeyboardEvent)` — const, line 1939
- `const onBlur = ()` — const, line 1945
- `const offs = [ hub.listen("window", "keydown", onKeyDown), hub.listen("window", "keyup", onKeyUp), hub.listen("window", "blur", onBlur), ]` — const, line 1946
- `const openDomTagMenu = useCallback( (request: TagMenuRequest)` — const, line 1965
- `const point = domPointFromClient(request.x, request.y)` — const, line 1967
- `const insideCommittedBox = point !== null && domBoxesRef.current.some( (box)` — const, line 1968
- `const decideProposal = useCallback(async (proposalId: string, decision: "accept" | "reject")` — const, line 1989
- `const retryRequest = useCallback(async (requestId: string)` — const, line 2002
- `const optimisticSegments = useCallback( (nodes: string | Array<string |` — const, line 2016
- `const list = Array.isArray(nodes) ? nodes : [nodes]` — const, line 2018
- `const spanId = typeof node === "string" ? node : node.spanId` — const, line 2020
- `const geometry = pdfView?.blocks.find((b)` — const, line 2021
- `const offsets = typeof node === "string" || typeof node.start !== "number" || typeof node.end !== "number" ?` — const, line 2022
- `const tagCapture = useCallback( async (action: string, target: TagMenuRequest)` — const, line 2034
- `const displayQuote = target.quote ?? WHOLE_BLOCK_QUOTE` — const, line 2038
- `const quotedNodes = (()` — const, line 2043
- `const multi = collectSelectionNodes()` — const, line 2046
- `const optimisticIds = quotedNodes ?? [target.spanId]` — const, line 2049
- `const nodes = quotedNodes ?? [` — const, line 2059
- `const receipt = await api.readerCapture(` — const, line 2060
- `const handler = (event: KeyboardEvent)` — const, line 2087
- `const clearSelection = useCallback(()` — const, line 2098
- `const railHostTab = windowed?.railHost?.tab ?? null` — const, line 2110
- `const windowExtraction = render?.extractionId ?? null` — const, line 2111
- `const onWindowTitle = windowed?.onTitle` — const, line 2116
- `const onWindowStatus = windowed?.onStatus` — const, line 2120
- `const windowWhere = currentGuideSection ? sectionWords(currentGuideSection.label) : null` — const, line 2121
- `const onWindowMediaReady = windowed?.onMediaReady` — const, line 2125
- `const onWindowJumpReady = windowed?.onJumpReady` — const, line 2131
- `const checkHeld = useCheckHeld()` — const, line 2141
- `const readingPathsOn = (Boolean(contract?.readingPaths) || Boolean(guidePlan?.sections.length)) && !offline` — const, line 2143
- `const onKey = (event: KeyboardEvent)` — const, line 2153
- `const onWindowInquiryReady = windowed?.onInquiryReady` — const, line 2162
- `const onWindowPenSurface = windowed?.onPenSurface` — const, line 2185
- `const penTextShown = Boolean(render) && !(pdfView && surface === "pdf")` — const, line 2186
- `const body = bodyRef.current` — const, line 2188
- `const jumpToAnnotation = useCallback( (a: MarginAnnotation)` — const, line 2204
- `const segment = a.segments.find((s)` — const, line 2206
- `const el = bodyRef.current?.querySelector(`[data-span-id="$` — const, line 2213
- `const alsoKeyRef = useRef<()` — const, line 2223
- `const onKey = (event: KeyboardEvent)` — const, line 2231
- `const target = event.target` — const, line 2234
- `const tabs: ReaderRailTab[] = ["guide", "ask", "notes"]` — const, line 2236
- `const startCompareRef = useRef<(request: CompareRequest)` — const, line 2262
- `const sideAnchor = Boolean(side.extractionId) && side.extractionId === request.extractionId` — const, line 2265
- `const request = compareWaitsForWork` — const, line 2272
- `const sideMarksChanged = side.marksChanged` — const, line 2282
- `const captureIn = useCallback(async (target: PaneCaptureTarget, what:` — const, line 2283
- `const common =` — const, line 2288
- `const receipt: ReaderPresetReceiptDto = "preset" in what ? await api.readerInvokePreset(` — const, line 2293
- `const drained = await api.readerDrainOutbox()` — const, line 2304
- `const invokePreset = useCallback( // RW1b: the intent box passes its own words as the annotation's learner // text, and names the intention and entry in the funnel event. // Reader CA6b: `target` is side by side's second pane (its book, revision, // reading a…` — const, line 2325
- `const note_ = learnerTextOverride ?? note` — const, line 2333
- `const nodes = selectionNodes(selection)` — const, line 2334
- `const editedText = selection.editedText?.trim()` — const, line 2335
- `const receipt = await api.readerInvokePreset(` — const, line 2347
- `const drained = await api.readerDrainOutbox()` — const, line 2371
- `const captureHighlight = useCallback(async (learnerTextOverride?: string, meta?: Record<string, unknown>, target?: PaneCaptureTarget): Promise<string | null>` — const, line 2394
- `const note_ = learnerTextOverride ?? note` — const, line 2398
- `const nodes = selectionNodes(selection)` — const, line 2399
- `const receipt = await api.readerCapture(` — const, line 2412
- `const currentHighlight = selection && selectionHighlight && selectionActions.includes("highlight") && selectionHighlight.spanId === selection.spanId && selectionHighlight.quote === selection.quote ? selectionHighlight : null` — const, line 2442
- `const saveHighlightNote = useCallback(async ()` — const, line 2447
- `const target = currentHighlight` — const, line 2448
- `const words = note.trim()` — const, line 2449
- `const learnerText = target.saved.trim() ? `$` — const, line 2451
- `const typed = note` — const, line 2452
- `const kept = ()` — const, line 2453
- `const annotationId = target.annotationId` — const, line 2464
- `const pauseArc = useCallback(async ()` — const, line 2481
- `const next = await api.readerArc(` — const, line 2485
- `const setArcPolicy = useCallback( async (policy: string)` — const, line 2492
- `const next = await api.readerArc(` — const, line 2497
- `const importJobRef = useRef<` — const, line 2509
- `const importExercise = useCallback(async (target?: PaneCaptureTarget): Promise<string | null>` — const, line 2512
- `const nodes = target ? target.nodes : selectionNodes(selection!)` — const, line 2514
- `const editedText = target ? undefined : selection!.editedText?.trim()` — const, line 2515
- `const receipt = await api.readerImportExercise(target ?` — const, line 2518
- `const exerciseImportBatchId = exerciseImport?.batchId ?? null` — const, line 2566
- `const exerciseImportActive = exerciseImport != null && ["queued", "running", "blocked"].includes(exerciseImport.status)` — const, line 2567
- `const timer = setInterval(async ()` — const, line 2571
- `const status = await api.readerExerciseImportStatus(` — const, line 2573
- `const job = importJobRef.current` — const, line 2574
- `const waited = Date.now() - job.startedAt` — const, line 2577
- `const saveOwnQuestion = useCallback(async ()` — const, line 2604
- `const saved = await api.readerAuthorQA(` — const, line 2612
- `const runCoach = useCallback(async ()` — const, line 2633
- `const lint = await api.readerCoachLint(` — const, line 2636
- `const changeMode = useCallback( async (next: string)` — const, line 2647
- `const previous = mode` — const, line 2649
- `const version = ++modeSaveVersionRef.current` — const, line 2652
- `const changeAnswerMode = useCallback( async (next: string)` — const, line 2663
- `const answerModeNext = next as ReaderAnswerMode` — const, line 2665
- `const previous = answerMode` — const, line 2666
- `const version = ++answerModeSaveVersionRef.current` — const, line 2669
- `const sendQuestionControl = useCallback( async (control: string)` — const, line 2685
- `const renderInquiryTop = useCallback((root: ReaderExchange)` — const, line 2700
- `const line = reconnect && reconnect.rootId === root.id && !muted ? ( <ReconnectLine placement="rail" question=` — const, line 2703
- `const check = inquiryChecks[root.id]` — const, line 2713
- `const inlineCheckSpans = useRef(new Map<string, string>())` — const, line 2743
- `const inlineReconnect = reconnect && reconnect.inline && !muted ? ( <ReconnectLine placement="inline" question=` — const, line 2744
- `const inlineCheckRoot = windowed && !windowed.railHost ? [...inlineCheckSpans.current.keys()].find((rootId)` — const, line 2757
- `const inlineCheck = inlineCheckRoot ? (()` — const, line 2760
- `const check = inquiryChecks[inlineCheckRoot]` — const, line 2761
- `const inlineInquiry = inlineReconnect && reconnect ?` — const, line 2786
- `const chooseDisposition = useCallback( async (d: ReaderDisposition)` — const, line 2788
- `const openLibraryHit = (hit: Pick<LibraryHitDto, "sourceId" | "extractionId" | "spanId">, pinned?: ReaderRenderViewDto): Promise<OpenOutcome>` — const, line 2807
- `const card = (library ?? []).find((candidate)` — const, line 2817
- `const spanId = readingSpan ?? activeSpan` — const, line 2820
- `const onOriginal = pdfView && surface === "pdf" && !offline` — const, line 2846
- `const epoch = sourceEpochRef.current` — const, line 2859
- `const sameBook = Boolean(render && sourceId === render.sourceId)` — const, line 2862
- `const card = (library ?? []).find((candidate)` — const, line 2863
- `const landed = await api.readerSavedPlace(` — const, line 2868
- `const landing = await api.readerRenderView(` — const, line 2882
- `const openFollowedFigure = (figure: CorrespondentFigureDto, hit: CorrespondentSectionDto)` — const, line 2892
- `const here = readingSpan && currentGuideSection.spanIds.includes(readingSpan) ? readingSpan : currentGuideSection.startSpanId` — const, line 2894
- `const compareFoundSection = (hit: CorrespondentSectionDto)` — const, line 2909
- `const here = readingSpan && currentGuideSection.spanIds.includes(readingSpan) ? readingSpan : currentGuideSection.startSpanId` — const, line 2911
- `const hideAlsoInBooks = (scope: "book" | "everywhere")` — const, line 2934
- `const before = alsoPrefs ??` — const, line 2936
- `const base = contract` — const, line 2943
- `const makeExplorable = (target: Pick<LibraryHitDto, "sourceId" | "extractionId" | "spanId">, origin: "library" | "tutor", offerRef: string): Promise<ExplorableOutcome>` — const, line 2960
- `let settle: (outcome: ExplorableOutcome)` — let, line 2967
- `const settled = new Promise<ExplorableOutcome>((resolve)` — const, line 2968
- `const press: OfferedPress =` — const, line 2969
- `const peekWorkbenchPassage = (spanId: string, target?: PassageTarget)` — const, line 2988
- `const exerciseSettings = libraryCtl.enabled ? contract?.libraryExercises ?? null : null` — const, line 2999
- `const exerciseCard = (sourceId: string | null)` — const, line 3000
- `const useExercise = (candidate: ExerciseCandidate)` — const, line 3004
- `const card = exerciseCard(candidate.sourceId ?? render?.sourceId ?? null)` — const, line 3005
- `const openExerciseInBook = (candidate: ExerciseCandidate)` — const, line 3014
- `const sourceId = candidate.sourceId ?? render?.sourceId ?? null` — const, line 3015
- `const exerciseProps: LibraryExercisesProps | null = exerciseSettings ?` — const, line 3018
- `const wbActive = wbCtl.active` — const, line 3055
- `const wbStacked = working && wbCtl.narrow` — const, line 3056
- `const wbBookHidden = Boolean(wbActive && !wbActive.session.sourceVisible)` — const, line 3059
- `const wbSourceShown = !wbStacked || wbCtl.sheetOpen` — const, line 3060
- `const wbOpenSessions = wbCtl.enabled ? wbCtl.sessions.filter((entry)` — const, line 3061
- `const wbResumeBySpan = new Map<string, (typeof wbOpenSessions)[number]>()` — const, line 3062
- `const first = entry.spanIds[0]` — const, line 3064
- `const wbLabel = (stem: string)` — const, line 3067
- `const title = problemTitle(stem)` — const, line 3068
- `const tryPathExercise = (exercise: ReadingPathExerciseDto)` — const, line 3073
- `const workThroughSelection = ()` — const, line 3081
- `const nodes = selectionNodes(selection)` — const, line 3083
- `const editedText = selection.editedText?.trim()` — const, line 3084
- `const foldBlocks = contract?.activeReading?.foldBlocks ?? 3` — const, line 3101
- `const localFold = (spanIds: string[]): string[]` — const, line 3102
- `const positions = spanIds.map((spanId)` — const, line 3103
- `const last = Math.max(...positions)` — const, line 3105
- `const mainPane: IntentPane =` — const, line 3114
- `const sidePane: IntentPane | null = side.extractionId ?` — const, line 3123
- `const sideMeta = (pane: IntentPane): Record<string, string>` — const, line 3133
- `const runIntentIn = (pane: IntentPane, action: ReaderIntentActionDto, text: string, how: IntentRunHow): Promise<IntentRunHandle | null> | void` — const, line 3135
- `const meta =` — const, line 3136
- `const effect = action.effect` — const, line 3137
- `const noteText = !action.model && intentContract && onlyNamesAnAction(text, [...intentContract.palette, ...intentContract.notesPalette]) ? "" : text` — const, line 3141
- `const sideSection = pane.side?.section ?? null` — const, line 3143
- `const anchor: AskAnchor =` — const, line 3149
- `const spanId = pane.spanIds[0] ?? activeSpan ?? readingSpan` — const, line 3177
- `const target = pane.side.target` — const, line 3201
- `const target = pane.side.target` — const, line 3207
- `const target = pane.side.target` — const, line 3213
- `const target = pane.side.target` — const, line 3223
- `const bound = wbCtl.active?.session.practiceItemId ? wbCtl.active.session.sessionId : null` — const, line 3268
- `const request: CompareRequest =` — const, line 3269
- `const region = pane.region` — const, line 3305
- `const words = text?.trim()` — const, line 3306
- `const sideShows = (extractionId: string, spanId: string): boolean` — const, line 3327
- `const checkBeside = (book: SourceIdentity, spanId: string, practiceItemId: string, proposalId: string | null)` — const, line 3330
- `const workThroughImported = (item:` — const, line 3335
- `const imported = exerciseImport` — const, line 3336
- `const spanIds = imported?.spanIds ?? (activeSpan ? [activeSpan] : [])` — const, line 3337
- `const settleShowMeLine = (key: string, patch: Partial<ShowMeLine>)` — const, line 3345
- `const requestShowMe = (ctl: FiguresCtl, run: Extract<BesideRun,` — const, line 3348
- `const key = run.lineKey` — const, line 3349
- `const runOnBook = (about: AskAbout, run: Extract<BesideRun,` — const, line 3361
- `const showMeFromAsk = ()` — const, line 3386
- `const goal = question.trim()` — const, line 3387
- `const about = parentExchange ? parentExchange.about ?? null : askComposerAnchor?.about ?? null` — const, line 3388
- `const home = parentExchange?.spanId ?? (about ? askComposerAnchor?.spanId : undefined) ?? selectionSpanIds[selectionSpanIds.length - 1] ?? readingSpan ?? activeSpan` — const, line 3389
- `const key = `show_me:$` — const, line 3392
- `const run =` — const, line 3395
- `const cancelIntentIn = (pane: IntentPane, cancel: IntentCancel)` — const, line 3404
- `const kind = cancel.action.effect.kind` — const, line 3405
- `const annotationId = handle.annotationId` — const, line 3412
- `const batchId = handle.importBatchId` — const, line 3429
- `const leaveWorkbench = (session: Parameters<typeof wbCtl.close>[0], abandonedNow = false, generation?: number)` — const, line 3443
- `const spanId = wbCtl.close(session,` — const, line 3445
- `const pickLibraryPractice = (item: ProposedItemDto, proposalId: string | null)` — const, line 3451
- `const card = openCardRef.current` — const, line 3452
- `const asked = libraryCtl.state?.request` — const, line 3456
- `const resumeMark = (spanId: string | null | undefined)` — const, line 3464
- `const entry = spanId ? wbResumeBySpan.get(spanId) : undefined` — const, line 3465
- `const verb = entry.status === "abandoned" ? "Reopen" : "Resume"` — const, line 3467
- `const placeRail = (rail: ReactNode): ReactNode` — const, line 3486
- `const host = windowed.railHost` — const, line 3488
- `const overDesk = (menu: ReactNode): ReactNode` — const, line 3497
- `const doseOfferNode = render ? ( <DoseOffer extractionId=` — const, line 3500
- `const wrapUpNode = recapCtl.wrapUpOpen ? ( <WrapUpPanel wrapUp=` — const, line 3519
- `const params = (action.params ??` — const, line 3531
- `const recapCardNode = recapCtl.recap ? ( <RecapCard recap=` — const, line 3540
- `const windowNotesOn = Boolean(windowed) && !(railOnScreen && railTab === "notes") && !offline` — const, line 3565
- `const annotationsBySpan = new Map<string, MarginAnnotation[]>()` — const, line 3567
- `const spanId = annotation.annotationId ? placedSpanIds(annotation)[0] : undefined` — const, line 3570
- `const windowNotesList = windowNotesSpan ? annotationsBySpan.get(windowNotesSpan) ?? [] : []` — const, line 3574
- `const windowNotesCard = windowNotesOn && windowNotesSpan && windowNotesList.length ? ( <div role="group" aria-label="your notes on this passage" data-window-notes="" style=` — const, line 3575
- `const windowNoteMark = (spanId: string | null | undefined): ReactNode` — const, line 3601
- `const windowActiveCard = windowed && activeReadingOn && (activeCtl.active || activeCtl.another) && !(railOnScreen && railTab === "notes") ? ( <div data-window-active-reading="" style=` — const, line 3620
- `const windowActiveSpans = activeCtl.another ? activeCtl.another.spanIds : activeCtl.active?.anchorSpanIds ?? []` — const, line 3625
- `const windowActiveSpan = windowActiveCard ? windowActiveSpans[windowActiveSpans.length - 1] ?? null : null` — const, line 3626
- `const windowChecksOn = Boolean(windowed) && !guideOnScreen && !windowGuideOpen && boundaryChecksAvailable && !working` — const, line 3632
- `const pdfChecksInWindow = windowChecksOn && Boolean(pdfView) && surface === "pdf" && !offline` — const, line 3633
- `const focusedPdfCheck = openQuestionSections.find((section)` — const, line 3634
- `const pdfCheck = pdfChecksInWindow ? focusedPdfCheck ?? pdfOfferSection : null` — const, line 3635
- `const pdfCheckExpanded = pdfCheck !== null && focusedPdfCheck?.id === pdfCheck.id && expandedPdfCheck === pdfCheck.id` — const, line 3636
- `const openCheckIds = new Set(openQuestionSections.map((section)` — const, line 3637
- `const windowCheckAt = new Map<string, ReaderGuideSectionDto>()` — const, line 3638
- `const windowChecks = (spanId: string | null | undefined): ReactNode` — const, line 3645
- `const section = spanId ? windowCheckAt.get(spanId) : undefined` — const, line 3646
- `const windowAuthoringCard = Boolean(windowed) && authoringOpen && authoringSpanId && !(railOnScreen && railTab === "notes") && !offline ? ( <div role="group" aria-label="your own question" data-window-authoring="" style=` — const, line 3666
- `const windowPathShown = Boolean(windowed && windowPathOpen && readingPathsOn && render && !working && !checkHeld && !isPaused(sourceLifecycleState))` — const, line 3688
- `const windowGuideShown = windowGuideOpen && !guideOnScreen && !checkHeld && !working` — const, line 3689
- `const windowTopShown = windowGuideShown || Boolean(recapInWindow && !working && ((recapCtl.wrapUpOpen && !drainHost) || (recapCtl.recap && !muted)))` — const, line 3690
- `const windowInlineNotes = [ ...(windowActiveCard && windowActiveSpan ? [` — const, line 3691
- `const windowPath = windowPathShown && render ? ( <ReadingPathCard extractionId=` — const, line 3697
- `const pages = pdfView?.pageSpans ?? pdfView?.blocks` — const, line 3712
- `const first = pages?.find((entry)` — const, line 3713
- `const last = pages?.find((entry)` — const, line 3714
- `const cue = blocks.find((block)` — const, line 3716
- `const start = cue?.match(/^t=(\d+(?:\.\d+)?)-/)?.[1]` — const, line 3717
- `const seconds = Math.floor(Number(start))` — const, line 3719
- `const windowPathHost = windowPath ? bodyRef.current?.closest(".desk-shell") : null` — const, line 3746
- `const guideHeader = (!windowed || guideOnScreen) && ((recapCtl.wrapUpOpen && !drainHost) || (recapCtl.recap && !muted)) ? ( <>` — const, line 3751
- `const guideFooter = cueCtl.cues ? ( <CueFooter density=` — const, line 3757
- `const guideRail = (visible: boolean, inWindow: boolean): ReactNode` — const, line 3767
- `const target = event.target` — const, line 3969
- `const isSection = (block.blockType ?? "") === "Section"` — const, line 4226
- `const active = activeSpan === block.spanId` — const, line 4227
- `const guidePassage = block.spanId ? revealedPassages.get(block.spanId) : undefined` — const, line 4228
- `const cueMark = block.spanId ? cueCtl.markOn(block.spanId) : null` — const, line 4229
- `const endSection = block.spanId ? guideSectionByEnd.get(block.spanId) : undefined` — const, line 4230
- `const skimStyle = flow?.skimEnabled && flow.skimFacets && flow.activeSkimFacets ? skimStyleForSpan(block.spanId, flow.skimFacets, flow.activeSkimFacets, true) : undefined` — const, line 4231
- `const spanFormulaDag = block.spanId && flow?.openFormulaDags ? flow.openFormulaDags[block.spanId] : undefined` — const, line 4234
- `const spanSymbolGloss = block.spanId && flow?.activeSymbolGloss?.spanId === block.spanId ? flow.activeSymbolGloss.entry : null` — const, line 4235
- `const spanFluidPeek = block.spanId && flow?.activeFluidPeek?.anchorSpanId === block.spanId ? flow.activeFluidPeek.peek : null` — const, line 4236
- `const spanCheckpoint = block.spanId && flow?.checkpointSection?.endSpanId === block.spanId ? flow.checkpointSection : null` — const, line 4237
- `const endQuestionAvailable = Boolean(endSection && endSection.question?.readingPhase === "after_section" && offeredCheckSections.has(endSection.id))` — const, line 4239
- `const folded = Boolean(block.spanId && activeCtl.folded.has(block.spanId))` — const, line 4243
- `const firstFolded = folded && !(i > 0 && blocks[i - 1].spanId && activeCtl.folded.has(blocks[i - 1].spanId ?? ""))` — const, line 4244
- `const offerSection = endSection && !muted && !dismissedSections.includes(endSection.id) && !completedSections.includes(endSection.id) && ((endQuestionAvailable && endSection.question !== null) || endSection.suggestedPassages.length > 0)` — const, line 4245
- `const sel = window.getSelection()` — const, line 4270
- `const quote = sel && !sel.isCollapsed ? sel.toString().replace(/\s+/g, " ").trim() : ""` — const, line 4271
- `const cue = side.cues.markOn(spanId)` — const, line 4436
- `const node = sbsPaneRef.current?.querySelector(`[data-sbs-span="$` — const, line 4464
- `const node = sbsPaneRef.current?.querySelector(`[data-sbs-span="$` — const, line 4487
- `const active = railTab === tab` — const, line 4590
- `const waiting = tab === "guide" && pendingQuickCheckCount > 0` — const, line 4594
- `const marked = tab === "ask" && askTabMarked && !active` — const, line 4595
- `const run =` — const, line 4846
- `const book = exchange?.about ?? render` — const, line 4855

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
- [[Reference/Desktop/TypeScript/screens/desks/checks/holdContext|src/screens/desks/checks/holdContext.ts]] — import-or-re-export; imports `useCheckHeld`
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
