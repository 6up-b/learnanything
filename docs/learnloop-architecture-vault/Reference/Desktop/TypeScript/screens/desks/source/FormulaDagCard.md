---
title: "Desktop module · src/screens/desks/source/FormulaDagCard.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.desks.source.FormulaDagCard"
language: "TypeScript"
area: "TypeScript/screens/desks/source"
source_path: "apps/learnloop-tauri/src/screens/desks/source/FormulaDagCard.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/desks/source/FormulaDagCard.tsx"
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

# `src/screens/desks/source/FormulaDagCard.tsx`

Area: [[Reference/Desktop/TypeScript/screens/desks/source/_area|TypeScript/screens/desks/source]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `FormulaDagCard` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/desks/source/FormulaDagCard.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/source/FormulaDagCard.tsx) |
| Source lines | 508 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/desks/source/_area|TypeScript/screens/desks/source]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]] → [[Reference/Desktop/TypeScript/screens/desks/source/FormulaDagCard|src/screens/desks/source/FormulaDagCard.tsx]]

## Public API

- `export interface FormulaDagNodeSpec` — interface, line 12
- `export interface FormulaDagEdge` — interface, line 31
- `export interface FormulaDagPayload` — interface, line 37
- `export function FormulaDagCard(` — function, line 118

## Internal implementation anchors

- `const READINESS_DOT: Record<ReadinessStatus,` — const, line 51
- `const NODE_WIDTH = 220` — const, line 58
- `const NODE_HEIGHT = 76` — const, line 59
- `const H_GAP = 28` — const, line 60
- `const V_GAP = 42` — const, line 61
- `const PAD_X = 16` — const, line 62
- `const PAD_Y = 14` — const, line 63
- `function renderableTex( tex: string, formulas: Record<string, FormulaDagNodeSpec>, parameters?: FormulaDagPayload["parameters"], liveValues?: Record<string, number | string>, ): string` — function, line 66
- `let out = tex.replace(/\\use\` — let, line 73
- `const key = rawName.trim()` — const, line 74
- `const prod = formulas[key]` — const, line 75
- `const param = parameters?.[name]` — const, line 85
- `function collectReachable( start: string, edges: FormulaDagEdge[], direction: "upstream" | "downstream", ): Set<string>` — function, line 92
- `const adj = new Map<string, string[]>()` — const, line 97
- `const list = adj.get(a) ?? []` — const, line 100
- `const visited = new Set<string>()` — const, line 104
- `const stack = [start]` — const, line 105
- `const cur = stack.pop()!` — const, line 107
- `const rootVeiled = Boolean(dag.rootVeiled ?? dag.root_veiled)` — const, line 137
- `const activeId = hoveredId ?? selectedId` — const, line 138
- `const layout = useMemo(()` — const, line 149
- `const layers = dag.layers.length > 0 ? dag.layers : [Object.keys(dag.formulas)]` — const, line 150
- `const maxCols = Math.max(1, ...layers.map((row)` — const, line 151
- `const totalWidth = PAD_X * 2 + maxCols * NODE_WIDTH + Math.max(0, maxCols - 1) * H_GAP` — const, line 152
- `const totalHeight = PAD_Y * 2 + layers.length * NODE_HEIGHT + Math.max(0, layers.length - 1) * V_GAP` — const, line 153
- `const coords = new Map<string,` — const, line 155
- `const rowWidth = rowNames.length * NODE_WIDTH + Math.max(0, rowNames.length - 1) * H_GAP` — const, line 157
- `const startX = (totalWidth - rowWidth) / 2` — const, line 158
- `const y = PAD_Y + rowIndex * (NODE_HEIGHT + V_GAP)` — const, line 159
- `const handleHover = (name: string | null)` — const, line 168
- `const node = dag.formulas[name]` — const, line 174
- `const handleSelect = (name: string)` — const, line 184
- `const node = dag.formulas[name]` — const, line 186
- `const src = layout.coords.get(edge.from)` — const, line 271
- `const dst = layout.coords.get(edge.to)` — const, line 272
- `const x1 = src.x + NODE_WIDTH / 2` — const, line 274
- `const y1 = src.y + NODE_HEIGHT` — const, line 275
- `const x2 = dst.x + NODE_WIDTH / 2` — const, line 276
- `const y2 = dst.y` — const, line 277
- `const midY = (y1 + y2) / 2` — const, line 278
- `const prod = dag.formulas[edge.from]` — const, line 279
- `const isHighlighted = !activeId || (activeId === edge.to && upstream.has(edge.from)) || (activeId === edge.from && downstream.has(edge.to)) || (upstream.has(edge.to) && upstream.has(edge.from)) || (downstream.has(edge.from) && downstream.has(edge.to))` — const, line 280
- `const stroke = activeId && (edge.to === activeId || upstream.has(edge.to)) ? COLOR.amber : activeId && (edge.from === activeId || downstream.has(edge.from)) ? COLOR.cyan : prod?.color?.dark ?? COLOR.borderStrong` — const, line 286
- `const node = dag.formulas[name]` — const, line 308
- `const pos = layout.coords.get(name)` — const, line 309
- `const isVeiled = rootVeiled || Boolean(node.veiled)` — const, line 311
- `const isFocused = activeId === name` — const, line 312
- `const isUpstream = upstream.has(name)` — const, line 313
- `const isDownstream = downstream.has(name)` — const, line 314
- `const dimmed = Boolean(activeId && !isFocused && !isUpstream && !isDownstream)` — const, line 315
- `const status: ReadinessStatus = isVeiled ? "veiled" : (node.readiness ?? "unread")` — const, line 316
- `const readiness = READINESS_DOT[status]` — const, line 317
- `const accent = isUpstream ? COLOR.amber : isDownstream ? COLOR.cyan : node.color?.dark ?? COLOR.borderStrong` — const, line 318
- `const noteKeys = node.notesUsed ?? node.notes_used ?? []` — const, line 323
- `const liveVal = !isVeiled && liveValues ? liveValues[name] : undefined` — const, line 324
- `const displayTex = isVeiled ? "" : renderableTex(node.tex, dag.formulas, dag.parameters, liveValues)` — const, line 325
- `const noteText = dag.notes?.[nKey]` — const, line 407

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/source/ScopedSource|src/screens/desks/source/ScopedSource.tsx]] — import-or-re-export: `FormulaDagCard`, `FormulaDagNodeSpec`, `FormulaDagPayload`; references `FormulaDagCard`, `FormulaDagNodeSpec`, `FormulaDagPayload`
- [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]] — import-or-re-export: `FormulaDagNodeSpec`, `FormulaDagPayload`; references `FormulaDagNodeSpec`, `FormulaDagPayload`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/components/term|src/components/term.tsx]] — import-or-re-export; imports `COLOR`, `FONT_MONO`
- [[Reference/Desktop/TypeScript/render/MarkdownMath|src/render/MarkdownMath.tsx]] — import-or-re-export; imports `MarkdownMath`
- [[Reference/Desktop/TypeScript/screens/desks/deskEventBus|src/screens/desks/deskEventBus.ts]] — import-or-re-export; imports `deskEventBus`
- [[Reference/Desktop/TypeScript/screens/desks/source/SymbolGlossPopover|src/screens/desks/source/SymbolGlossPopover.tsx]] — import-or-re-export; imports `ReadinessStatus`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Import Canonical Sources|Import Canonical Sources]] — owns import sequencing.
- [[Architecture/Content Pipeline#Durable checkpoint ladder|content checkpoint ladder]] — owns pipeline persistence semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/desks/source/FormulaDagCard.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/source/FormulaDagCard.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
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

1. Modify [apps/learnloop-tauri/src/screens/desks/source/FormulaDagCard.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/source/FormulaDagCard.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
