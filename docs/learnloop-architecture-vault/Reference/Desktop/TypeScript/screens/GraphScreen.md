---
title: "Desktop module · src/screens/GraphScreen.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.GraphScreen"
language: "TypeScript"
area: "TypeScript/screens"
source_path: "apps/learnloop-tauri/src/screens/GraphScreen.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/GraphScreen.tsx"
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

# `src/screens/GraphScreen.tsx`

Area: [[Reference/Desktop/TypeScript/screens/_area|TypeScript/screens]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `GraphScreen` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/GraphScreen.tsx](../../../../../../apps/learnloop-tauri/src/screens/GraphScreen.tsx) |
| Source lines | 1193 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/_area|TypeScript/screens]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/GraphScreen|src/screens/GraphScreen.tsx]]

## Public API

- `export function GraphScreen(` — function, line 166

## Internal implementation anchors

- `type PendingEdit } from "../components/graphedit/pending"` — type, line 26
- `const NODE_W = 200` — const, line 35
- `const NODE_H = 36` — const, line 36
- `const COL_GAP = 80` — const, line 37
- `const ROW_GAP = 24` — const, line 38
- `const PAD = 24` — const, line 39
- `type Relation = "prerequisite" | "confusable_with" | "related" | "part_of"` — type, line 41
- `const RELATION_STYLE: Record<Relation,` — const, line 43
- `function relationStyle(relation: string)` — function, line 50
- `function conceptPillColor(type: string): PillColor` — function, line 54
- `function conceptKindWords(type: string, details: boolean): string` — function, line 60
- `function masteryColor(mastery: number): string` — function, line 65
- `type Position =` — type, line 69
- `function layoutConcepts(concepts: ConceptGraphNode[], edges: ConceptGraphEdge[]):` — function, line 73
- `const depth: Record<string, number> =` — const, line 78
- `const prereq = edges.filter((edge)` — const, line 82
- `let changed = false` — let, line 84
- `const byColumn = new Map<number, ConceptGraphNode[]>()` — const, line 94
- `const col = depth[concept.id] ?? 0` — const, line 96
- `const bucket = byColumn.get(col) ?? []` — const, line 97
- `const positions: Record<string, Position> =` — const, line 102
- `const placed = Object.values(positions)` — const, line 119
- `const minX = Math.min(...placed.map((p)` — const, line 123
- `const minY = Math.min(...placed.map((p)` — const, line 124
- `let maxX = 0` — let, line 125
- `let maxY = 0` — let, line 126
- `const x = positions[id].x - minX + PAD` — const, line 128
- `const y = positions[id].y - minY + PAD` — const, line 129
- `function edgePath(source: Position, target: Position): string` — function, line 140
- `const sy = source.y + NODE_H / 2` — const, line 141
- `const ty = target.y + NODE_H / 2` — const, line 142
- `const sx = source.x` — const, line 144
- `const tx = target.x + NODE_W` — const, line 145
- `const mid = (sx + tx) / 2` — const, line 146
- `const sx = source.x + NODE_W` — const, line 149
- `const tx = target.x` — const, line 150
- `const mid = (sx + tx) / 2` — const, line 151
- `function edgeMidpoint(source: Position, target: Position): Position` — function, line 157
- `type GraphView = "map" | "knowledge"` — type, line 164
- `const graphQuery = useCachedQuery(["get_concept_graph"], ()` — const, line 182
- `const snapshot: ConceptGraphSnapshot | null = graphQuery.data ?? null` — const, line 186
- `const cancelGesture = ()` — const, line 218
- `const stageEdit = (edit: PendingEdit)` — const, line 226
- `const filtered = prev.filter((p)` — const, line 230
- `const removePending = (pid: string)` — const, line 235
- `const clearPending = ()` — const, line 236
- `let cancelled = false` — let, line 246
- `const active = snap.goals.find((g)` — const, line 252
- `const order = useMemo(()` — const, line 279
- `const layout = useMemo( ()` — const, line 280
- `const resolved = useMemo(()` — const, line 287
- `const syllabusOrder = useMemo(()` — const, line 288
- `const conceptTitle = useMemo(()` — const, line 293
- `const map = new Map((snapshot?.concepts ?? []).map((c)` — const, line 294
- `const fileEdits = ()` — const, line 301
- `const batch = [...pending]` — const, line 306
- `const invalid = result.items.filter((item)` — const, line 310
- `const map = new Map<string, string[]>()` — const, line 312
- `const pid = batch[index]?.pid` — const, line 314
- `const runGeometryPreview = ()` — const, line 331
- `const handleReorderDrop = (movedId: string, fromIndex: number, toIndex: number)` — const, line 343
- `const confirmReorder = ()` — const, line 356
- `const goalScope = useMemo(()` — const, line 368
- `const scopeConcepts = new Set(goal.facetScope.concepts)` — const, line 370
- `const atRiskLos = new Set( (goalReport?.report.atRisk ?? []).filter((f)` — const, line 371
- `const status = new Map<string, "atRisk" | "onTrack">()` — const, line 374
- `let atRiskCount = 0` — let, line 375
- `const risky = concept.learningObjects.some((lo)` — const, line 377
- `const inScope = scopeConcepts.has(concept.id) || risky` — const, line 378
- `const onKey = (event: KeyboardEvent)` — const, line 388
- `const tag = (event.target as HTMLElement | null)?.tagName?.toLowerCase()` — const, line 390
- `const index = selected ? order.indexOf(selected) : -1` — const, line 394
- `const next = event.shiftKey ? (index - 1 + order.length) % order.length : (index + 1) % order.length` — const, line 395
- `const onEsc = (event: KeyboardEvent)` — const, line 405
- `const viewToggle = ( <div style=` — const, line 417
- `const conceptById = new Map(snapshot.concepts.map((concept)` — const, line 517
- `const selectedConcept = selected ? conceptById.get(selected) ?? null : null` — const, line 518
- `const fill = id === "arrow-red" ? COLOR.red : id === "arrow-cyan" ? COLOR.cyan : id === "arrow-green" ? COLOR.green : COLOR.amber` — const, line 632
- `const source = layout.positions[edge.source]` — const, line 642
- `const target = layout.positions[edge.target]` — const, line 643
- `const style = relationStyle(edge.relationType)` — const, line 645
- `const incidentHover = hovered != null && (edge.source === hovered || edge.target === hovered)` — const, line 646
- `const incidentSelected = selected != null && (edge.source === selected || edge.target === selected)` — const, line 647
- `const incident = incidentHover || incidentSelected` — const, line 648
- `const isRetired = resolved.deletedById.has(edge.id)` — const, line 651
- `const isUpdated = resolved.updatedById.has(edge.id)` — const, line 652
- `const touched = isRetired || isUpdated` — const, line 653
- `const source = layout.positions[edge.source]` — const, line 675
- `const target = layout.positions[edge.target]` — const, line 676
- `const mid = edgeMidpoint(source, target)` — const, line 678
- `const source = layout.positions[up.source]` — const, line 699
- `const target = layout.positions[up.target]` — const, line 700
- `const style = relationStyle(up.relationType)` — const, line 702
- `const source = layout.positions[create.source]` — const, line 720
- `const target = layout.positions[create.target]` — const, line 721
- `const style = relationStyle(create.relationType)` — const, line 723
- `const source = layout.positions[edge.source]` — const, line 743
- `const target = layout.positions[edge.target]` — const, line 744
- `const mid = edgeMidpoint(source, target)` — const, line 756
- `const pos = layout.positions[concept.id]` — const, line 767
- `const isMisc = concept.type === "misconception"` — const, line 769
- `const isSelected = selected === concept.id` — const, line 770
- `const isHovered = hovered === concept.id` — const, line 771
- `const hoverAccent = isMisc ? "rgba(224,126,126,0.6)" : "rgba(255, 161, 67, 0.6)"` — const, line 772
- `const gstat = goalScope?.status.get(concept.id) ?? null` — const, line 775
- `const dimmed = goalScope != null && gstat == null` — const, line 776
- `const isArmed = armedSource === concept.id` — const, line 777
- `const goalRing = gstat === "atRisk" ? `0 0 0 2px $` — const, line 778
- `const armedRing = isArmed ? `0 0 0 2px $` — const, line 782
- `const boxShadow = [isSelected ? `0 0 0 1px $` — const, line 787
- `const onNodeClick = ()` — const, line 789
- `const edge = edgePopover.edge` — const, line 876
- `const edge = edgePopover.edge` — const, line 889
- `const edge = edgePopover.edge` — const, line 902
- `function Legend(` — function, line 987
- `const style = RELATION_STYLE[relation]` — const, line 1004
- `const DETAIL_WIDTH_KEY = "ll.graph.detailWidth"` — const, line 1024
- `const DETAIL_WIDTH_MIN = 240` — const, line 1025
- `const DETAIL_WIDTH_MAX = 720` — const, line 1026
- `function ConceptDetail(` — function, line 1028
- `const saved = Number(window.localStorage.getItem(DETAIL_WIDTH_KEY))` — const, line 1043
- `const dragStart = useRef<` — const, line 1046
- `const onHandlePointerDown = useCallback( (event: ReactPointerEvent<HTMLDivElement>)` — const, line 1048
- `const onHandlePointerMove = useCallback((event: ReactPointerEvent<HTMLDivElement>)` — const, line 1056
- `const start = dragStart.current` — const, line 1057
- `const next = Math.min(DETAIL_WIDTH_MAX, Math.max(DETAIL_WIDTH_MIN, start.width + (start.x - event.clientX)))` — const, line 1059
- `const onHandlePointerUp = useCallback((event: ReactPointerEvent<HTMLDivElement>)` — const, line 1062
- `const resizeHandle = ( <div onPointerDown=` — const, line 1072
- `const incoming = edges.filter((edge)` — const, line 1097
- `const outgoing = edges.filter((edge)` — const, line 1098

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] — dynamic import: dynamic import; no named call claim

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `CommandError`, `ConceptGraphEdge`, `ConceptGraphNode`, `ConceptGraphSnapshot`, `GoalDto`, `GoalReportSnapshot`, `KnowledgeMapPreviewDto`
- [[Reference/Desktop/TypeScript/api/queryTags|src/api/queryTags.ts]] — import-or-re-export; imports `TAG`
- [[Reference/Desktop/TypeScript/api/useCachedQuery|src/api/useCachedQuery.ts]] — import-or-re-export; imports `useCachedQuery`
- [[Reference/Desktop/TypeScript/app/algoConfig|src/app/algoConfig.ts]] — import-or-re-export; imports `masteryTone`
- [[Reference/Desktop/TypeScript/app/keymap|src/app/keymap.ts]] — import-or-re-export; imports `screenLeavesKey`
- [[Reference/Desktop/TypeScript/components/ProgressWords|src/components/ProgressWords.tsx]] — import-or-re-export; imports `ProgressWords`
- [[Reference/Desktop/TypeScript/components/graphedit/EditPopovers|src/components/graphedit/EditPopovers.tsx]] — import-or-re-export; imports `EdgePopover`, `RelationPicker`
- [[Reference/Desktop/TypeScript/components/graphedit/GeometryPreview|src/components/graphedit/GeometryPreview.tsx]] — import-or-re-export; imports `GeometryPreview`
- [[Reference/Desktop/TypeScript/components/graphedit/PendingStrip|src/components/graphedit/PendingStrip.tsx]] — import-or-re-export; imports `PendingStrip`
- [[Reference/Desktop/TypeScript/components/graphedit/SyllabusColumn|src/components/graphedit/SyllabusColumn.tsx]] — import-or-re-export; imports `ReorderPrompt`, `SyllabusColumn`
- [[Reference/Desktop/TypeScript/components/graphedit/pending|src/components/graphedit/pending.ts]] — import-or-re-export; imports `PendingEdit`, `compileEdits`, `effectivePrereqEdges`, `inferReorderEdits`, `newPid`, `previewInput`, `resolvePending`, `topoOrder`
- [[Reference/Desktop/TypeScript/components/term|src/components/term.tsx]] — import-or-re-export; imports `BlockBar`, `COLOR`, `Dim`, `FONT_MONO`, `Faint`, `KeyBar`, `Meta`, `Pill`, `PillColor`, `SectionHeader`
- [[Reference/Desktop/TypeScript/components/ui|src/components/ui.tsx]] — import-or-re-export; imports `EntityLink`
- [[Reference/Desktop/TypeScript/screens/KnowledgeMapScreen|src/screens/KnowledgeMapScreen.tsx]] — import-or-re-export; imports `KnowledgeMapView`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Build a Study Map|Build a Study Map]] — owns the map-building journey.
- [[Concepts/Canonical Knowledge Model#Core entities|canonical knowledge entities]] — owns graph meaning.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/ProgressPlace.plainWords.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/ProgressPlace.plainWords.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [tests/test_sidecar_knowledge_model.py](../../../../../../tests/test_sidecar_knowledge_model.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_graph_editor_reads.py](../../../../../../tests/test_graph_editor_reads.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_graph_edit_proposals.py](../../../../../../tests/test_graph_edit_proposals.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_build_study_map_routing.py](../../../../../../tests/test_build_study_map_routing.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/GraphScreen.tsx](../../../../../../apps/learnloop-tauri/src/screens/GraphScreen.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
