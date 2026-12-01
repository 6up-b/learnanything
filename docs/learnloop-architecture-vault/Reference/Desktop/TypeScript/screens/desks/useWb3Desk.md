---
title: "Desktop module · src/screens/desks/useWb3Desk.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.desks.useWb3Desk"
language: "TypeScript"
area: "TypeScript/screens/desks"
source_path: "apps/learnloop-tauri/src/screens/desks/useWb3Desk.ts"
source_paths:
  - "apps/learnloop-tauri/src/screens/desks/useWb3Desk.ts"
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

# `src/screens/desks/useWb3Desk.ts`

Area: [[Reference/Desktop/TypeScript/screens/desks/_area|TypeScript/screens/desks]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `Wb3DeskApi`, `ActiveSourceSnapshot`, `UseWb3DeskOptions`, `useWb3Desk` within the desktop's TypeScript/screens/desks ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/desks/useWb3Desk.ts](../../../../../../../apps/learnloop-tauri/src/screens/desks/useWb3Desk.ts) |
| Source lines | 1251 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/desks/_area|TypeScript/screens/desks]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]]

## Public API

- `export interface Wb3DeskApi` — interface, line 36
- `export interface ActiveSourceSnapshot` — interface, line 79
- `export interface UseWb3DeskOptions` — interface, line 90
- `export function useWb3Desk(` — function, line 286

## Internal implementation anchors

- `type MechanicWhisper, type WhisperId, type WhisperStorage, } from "./whispers"` — type, line 30
- `type WhisperId, type WhisperStorage, } from "./whispers"` — type, line 31
- `type WhisperStorage, } from "./whispers"` — type, line 32
- `function liveWb3Api(): Wb3DeskApi` — function, line 55
- `const target = api as unknown as Partial<Wb3DeskApi> | undefined` — const, line 57
- `interface SectionFlowCache` — interface, line 118
- `const EMPTY_FLOW_CACHE: SectionFlowCache =` — const, line 127
- `function normalizeDepNode(raw: Record<string, unknown>): PathDependencyNode` — function, line 136
- `const primaryRaw = (raw.primarySection ?? raw.primary_section ?? null) as Record<string, unknown> | null` — const, line 137
- `function normalizeDependencyTrace(raw: Record<string, unknown>): PathDependencyTrace` — function, line 155
- `const upRaw = (raw.upstreamBlockers ?? raw.upstream_blockers ?? []) as Array<Record<string, unknown>>` — const, line 156
- `const downRaw = (raw.downstreamUnlocks ?? raw.downstream_unlocks ?? []) as Array<Record<string, unknown>>` — const, line 157
- `const satRaw = (raw.upstreamSatisfied ?? raw.upstream_satisfied ?? []) as unknown[]` — const, line 158
- `function normalizePassState(raw: Record<string, unknown>): PathSectionPassInfo` — function, line 166
- `const currentRaw = Number(raw.currentPass ?? raw.current_pass ?? 1)` — const, line 167
- `const currentPass: 1 | 2 = currentRaw === 2 ? 2 : 1` — const, line 168
- `function normalizeSymbolEntry(raw: Record<string, unknown>): SymbolGlossEntry` — function, line 191
- `function normalizeSkimFacetTag(raw: Record<string, unknown>): SkimFacetTag | null` — function, line 210
- `const facet = String(raw.facet ?? raw.kind ?? "")` — const, line 211
- `const spanId = String(raw.spanId ?? raw.span_id ?? "")` — const, line 220
- `function normalizeBridge(raw: Record<string, unknown>): PaperWeaverBridgeData | null` — function, line 231
- `const bridgeMd = String(raw.bridgeMd ?? raw.bridge_md ?? "").trim()` — const, line 232
- `const rawConcepts = (raw.citedConcepts ?? raw.cited_concepts ?? []) as Array<Record<string, unknown>>` — const, line 234
- `const citedConcepts: BridgeConceptRef[] = Array.isArray(rawConcepts) ? rawConcepts.map((c)` — const, line 235
- `function normalizeFluidPeek(raw: Record<string, unknown>, fallbackExtractionId: string): FluidPeekData` — function, line 254
- `const provRaw = (raw.provenance ?? null) as Record<string, unknown> | null` — const, line 255
- `const statusRaw = String(provRaw?.status ?? (raw.veiled ? "veiled" : "unread"))` — const, line 256
- `const status = statusRaw === "demonstrated" || statusRaw === "in_progress" || statusRaw === "unread" || statusRaw === "veiled" ? statusRaw : "unread"` — const, line 257
- `function isNotationAskQuestion(question: string): boolean` — function, line 282
- `const client = useMemo<Wb3DeskApi>(()` — const, line 303
- `const goalIdRef = useRef<string | null>(goalId)` — const, line 304
- `const getGoalIdRef = useRef(getGoalId)` — const, line 306
- `const resolveGoalId = useCallback(()` — const, line 308
- `const posture: DeskPosture = deskId ? (posturesByDesk[deskId] ?? "syllabus") : "syllabus"` — const, line 312
- `const setPosture = useCallback( (next: DeskPosture)` — const, line 314
- `const activeGoalId = resolveGoalId()` — const, line 322
- `const pathModeRef = useRef<PathViewMode>(pathMode)` — const, line 333
- `const togglePathMode = useCallback(()` — const, line 336
- `const next: PathViewMode = prev === "rail" ? "full" : "rail"` — const, line 338
- `const handlePathExpandAction = useCallback( (pathCurrentlyOpen: boolean): boolean` — const, line 344
- `const opened = ensurePathOpen?.() ?? false` — const, line 347
- `const requestDependencyTrace = useCallback( (targetLoId: string, _direction: TraceDirection)` — const, line 360
- `const activeGoalId = resolveGoalId()` — const, line 362
- `const normalized = normalizeDependencyTrace(res)` — const, line 368
- `const loadPassState = useCallback( (extractionId: string, sectionId: string)` — const, line 377
- `const key = `$` — const, line 380
- `const completePass1 = useCallback( (extractionId: string, sectionId: string)` — const, line 392
- `const key = `$` — const, line 398
- `const openPass2 = useCallback( (extractionId: string, sectionId: string)` — const, line 411
- `const info = passInfo[`$` — const, line 413
- `const pushDetourSpine = useCallback((spine: StackedSpineItem)` — const, line 423
- `const filtered = prev.filter((item)` — const, line 425
- `const selectDetourSpine = useCallback( (windowId: string)` — const, line 430
- `let targetAnchor: string | null | undefined = null` — let, line 432
- `const idx = prev.findIndex((item)` — const, line 434
- `const pruneSpines = useCallback((validWindowIds: ReadonlySet<string>)` — const, line 444
- `const next = prev.filter((item)` — const, line 446
- `const stageClip = useCallback( (clip: Omit<StagedClip, "clipId">)` — const, line 454
- `const cleanedQuote = clip.quote.trim()` — const, line 456
- `const dup = prev.some( (c)` — const, line 462
- `const next = [...prev,` — const, line 466
- `const removeClip = useCallback((clipId: string)` — const, line 475
- `const clearClips = useCallback(()` — const, line 479
- `const dropClipsAsCompareTable = useCallback( async (clips: StagedClip[])` — const, line 483
- `const target = await ensureRunningPad()` — const, line 486
- `const sourceCols = new Map<string,` — const, line 491
- `const columns = [ ...sourceCols.values(),` — const, line 503
- `const rows = clips.map((clip, index)` — const, line 507
- `const col = sourceCols.get(clip.extractionId)!` — const, line 508
- `const blockId = mintId("blk")` — const, line 548
- `const ok = commitPadOps(target.padId, [` — const, line 549
- `const dropClipsAsQuotes = useCallback( async (clips: StagedClip[])` — const, line 570
- `const target = await ensureRunningPad()` — const, line 573
- `const ops: PadOpDto[] = []` — const, line 578
- `const blockId = mintId("blk")` — const, line 580
- `const toggleSandbox = useCallback(()` — const, line 616
- `const closeSandbox = useCallback(()` — const, line 617
- `const evalSandbox = useCallback( async (code: string): Promise<SandboxEvalResult>` — const, line 619
- `const raw = await client.notebookSandboxEval(` — const, line 629
- `const keepSandboxInPad = useCallback( async (code: string, summary: string)` — const, line 643
- `const target = await ensureRunningPad()` — const, line 645
- `const blockId = mintId("blk")` — const, line 650
- `const ok = commitPadOps(target.padId, [` — const, line 651
- `const dropSalienceMark = useCallback( (active: ActiveSourceSnapshot | null): boolean` — const, line 677
- `const toggleSpokenExplainBack = useCallback( (active: ActiveSourceSnapshot | null): boolean` — const, line 703
- `const target = await ensureRunningPad()` — const, line 712
- `const anchor = active?.spanId ?` — const, line 717
- `const whisperDetector = useMemo( ()` — const, line 758
- `const whisperTimer = useRef<unknown>(null)` — const, line 763
- `const showWhisper = useCallback( (whisper: MechanicWhisper | null)` — const, line 765
- `const dismissWhisper = useCallback(()` — const, line 783
- `const markWhisperAdopted = useCallback( (id: WhisperId)` — const, line 794
- `const recordSlotSwitch = useCallback( (fromWindowId: string, toWindowId: string)` — const, line 802
- `const recordScrollBack = useCallback( (targetKey: string, viewportsMoved: number)` — const, line 809
- `const recordCompanionAsk = useCallback( (question: string)` — const, line 816
- `const hunchEnabled = deskId ? (hunchEnabledByDesk[deskId] ?? true) : true` — const, line 828
- `const setHunchEnabled = useCallback( (next: boolean)` — const, line 829
- `const offHighlight = deskEventBus.on("elastic:highlight", (payload)` — const, line 838
- `const offClear = deskEventBus.on("elastic:clear", ()` — const, line 841
- `const offSymbol = deskEventBus.on("flow:symbolLookup", ()` — const, line 844
- `const offPin = deskEventBus.on("flow:pinChange", (payload)` — const, line 847
- `const getCompanionContext = useCallback((extractionId?: string):` — const, line 860
- `const pinnedSpanIds = deskEventBus.getActivePins(extractionId)` — const, line 861
- `const recentSymbolLookups = deskEventBus .getRecentSymbolLookups() .map((entry)` — const, line 862
- `const skimEnabledRef = useRef<Record<string, boolean>>(skimEnabledByExtraction)` — const, line 873
- `const pinExcerpt = useCallback((extractionId: string, excerpt: PinnedExcerpt)` — const, line 881
- `const list = prev[extractionId] ?? []` — const, line 883
- `const deduped = list.filter((p)` — const, line 884
- `const next = [...deduped, excerpt].slice(-MAX_PINNED_EXCERPTS)` — const, line 885
- `const unpinExcerpt = useCallback((extractionId: string, spanId: string)` — const, line 891
- `const next = (prev[extractionId] ?? []).filter((p)` — const, line 893
- `const loadSectionFlow = useCallback( async (extractionId: string, sectionId: string)` — const, line 899
- `const updates: Partial<SectionFlowCache> =` — const, line 902
- `let symRes = await client.sourceFlowGetSymbols(` — let, line 906
- `const job = await client.sourceFlowEnsureSymbols(` — const, line 908
- `const rawSymbols = (symRes.symbols ?? []) as Array<Record<string, unknown>>` — const, line 914
- `const rawDags = (symRes.dags ?? symRes.formula_dags ?? []) as Array<Record<string, unknown>>` — const, line 916
- `const dagsBySpan: Record<string, FormulaDagPayload> =` — const, line 917
- `const spanKey = String(d.rootSpanId ?? d.root_span_id ?? d.spanId ?? d.span_id ?? "")` — const, line 920
- `const bridgeRes = await client.sourceFlowSectionBridge(` — const, line 933
- `const badgeRes = await client.sourceFlowCiteseeBadges(` — const, line 944
- `const toggleSkimMode = useCallback( (extractionId: string | null, sectionId?: string | null): boolean` — const, line 963
- `const nextOn = !skimEnabledRef.current[extractionId]` — const, line 969
- `const sec = sectionId || extractionId` — const, line 973
- `const rawTags = (res.facets ?? res.tags ?? []) as Array<Record<string, unknown>>` — const, line 978
- `const tags = Array.isArray(rawTags) ? rawTags.map(normalizeSkimFacetTag).filter((t): t is SkimFacetTag` — const, line 979
- `const counts: Partial<Record<SkimFacetKind, number>> =` — const, line 982
- `const toggleSkimFacet = useCallback((facet: SkimFacetKind)` — const, line 1000
- `const next = new Set(prev)` — const, line 1002
- `const openFluidPeek = useCallback( async ( extractionId: string, anchorSpanId: string, target:` — const, line 1009
- `const raw = await client.sourceFlowFluidPeek(` — const, line 1017
- `const peek = normalizeFluidPeek(raw, extractionId)` — const, line 1024
- `const openSymbolGloss = useCallback((extractionId: string, spanId: string, entry: SymbolGlossEntry)` — const, line 1036
- `const openFormulaDag = useCallback((extractionId: string, spanId: string, dag: FormulaDagPayload)` — const, line 1043
- `const saveCheckpointSynthesis = useCallback( async (extractionId: string, payload:` — const, line 1050
- `const cleaned = payload.text.trim()` — const, line 1052
- `const target = await ensureRunningPad()` — const, line 1054
- `const ok = commitPadOps(target.padId, [` — const, line 1059
- `const flowPropsFor = useCallback( (extractionId: string): SourceFlowProps` — const, line 1084
- `const cached = flowCache[extractionId] ?? EMPTY_FLOW_CACHE` — const, line 1086
- `const pins = pinsByExtraction[extractionId] ?? []` — const, line 1087
- `const skimEnabled = Boolean(skimEnabledByExtraction[extractionId])` — const, line 1088
- `const activeSymbolGloss = activeGlossByExtraction[extractionId] ?? null` — const, line 1089
- `const openFormulaDags = openDagsByExtraction[extractionId]` — const, line 1090
- `const activeFluidPeek = activePeekByExtraction[extractionId] ?? null` — const, line 1091
- `const checkpointSection = checkpointByExtraction[extractionId] ?? null` — const, line 1092
- `const dag = cached.dagsBySpan[entry.definingSpanId]` — const, line 1114
- `const targetSpan = node.definingSpanId ?? node.defining_span_id ?? null` — const, line 1122
- `const current = prev[extractionId]` — const, line 1135

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] — import-or-re-export: `ActiveSourceSnapshot`, `Wb3DeskApi`, `useWb3Desk`; references `ActiveSourceSnapshot`, `Wb3DeskApi`, `useWb3Desk`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `PadOpDto`
- [[Reference/Desktop/TypeScript/screens/desks/StackedSpines|src/screens/desks/StackedSpines.tsx]] — import-or-re-export; imports `StackedSpineItem`
- [[Reference/Desktop/TypeScript/screens/desks/deskEventBus|src/screens/desks/deskEventBus.ts]] — import-or-re-export; imports `ElasticHighlightPayload`, `deskEventBus`
- [[Reference/Desktop/TypeScript/screens/desks/goal/GoalBand|src/screens/desks/goal/GoalBand.tsx]] — import-or-re-export; imports `DeskPosture`
- [[Reference/Desktop/TypeScript/screens/desks/goal/PathView|src/screens/desks/goal/PathView.tsx]] — import-or-re-export; imports `PathDependencyNode`, `PathDependencyTrace`, `PathSectionPassInfo`, `PathViewMode`, `TraceDirection`
- [[Reference/Desktop/TypeScript/screens/desks/keys/router|src/screens/desks/keys/router.ts]] — import-or-re-export; imports `Timers`
- [[Reference/Desktop/TypeScript/screens/desks/pads/ClipAccumulatorRail|src/screens/desks/pads/ClipAccumulatorRail.tsx]] — import-or-re-export; imports `StagedClip`
- [[Reference/Desktop/TypeScript/screens/desks/pads/EphemeralSandboxPopover|src/screens/desks/pads/EphemeralSandboxPopover.tsx]] — import-or-re-export; imports `SandboxEvalResult`
- [[Reference/Desktop/TypeScript/screens/desks/pads/host|src/screens/desks/pads/host.ts]] — import-or-re-export; imports `localDay`
- [[Reference/Desktop/TypeScript/screens/desks/source/FluidPeekCard|src/screens/desks/source/FluidPeekCard.tsx]] — import-or-re-export; imports `FluidPeekData`
- [[Reference/Desktop/TypeScript/screens/desks/source/FormulaDagCard|src/screens/desks/source/FormulaDagCard.tsx]] — import-or-re-export; imports `FormulaDagNodeSpec`, `FormulaDagPayload`
- [[Reference/Desktop/TypeScript/screens/desks/source/PaperWeaverBridge|src/screens/desks/source/PaperWeaverBridge.tsx]] — import-or-re-export; imports `BridgeConceptRef`, `PaperWeaverBridgeData`
- [[Reference/Desktop/TypeScript/screens/desks/source/PinStrip|src/screens/desks/source/PinStrip.tsx]] — import-or-re-export; imports `MAX_PINNED_EXCERPTS`, `PinnedExcerpt`
- [[Reference/Desktop/TypeScript/screens/desks/source/ScimSkimBar|src/screens/desks/source/ScimSkimBar.tsx]] — import-or-re-export; imports `ALL_SKIM_FACETS`, `SkimFacetKind`, `SkimFacetTag`
- [[Reference/Desktop/TypeScript/screens/desks/source/ScopedSource|src/screens/desks/source/ScopedSource.tsx]] — import-or-re-export; imports `SourceFlowProps`
- [[Reference/Desktop/TypeScript/screens/desks/source/SymbolGlossPopover|src/screens/desks/source/SymbolGlossPopover.tsx]] — import-or-re-export; imports `SymbolGlossEntry`
- [[Reference/Desktop/TypeScript/screens/desks/whispers|src/screens/desks/whispers.ts]] — import-or-re-export; imports `MechanicWhisper`, `WhisperDetector`, `WhisperId`, `WhisperStorage`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/desks/useWb3Desk.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/desks/useWb3Desk.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/desks/useWb3Desk.ts](../../../../../../../apps/learnloop-tauri/src/screens/desks/useWb3Desk.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
