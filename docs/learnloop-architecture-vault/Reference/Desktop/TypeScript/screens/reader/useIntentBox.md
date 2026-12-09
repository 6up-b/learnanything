---
title: "Desktop module · src/screens/reader/useIntentBox.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.reader.useIntentBox"
language: "TypeScript"
area: "TypeScript/screens/reader"
source_path: "apps/learnloop-tauri/src/screens/reader/useIntentBox.ts"
source_paths:
  - "apps/learnloop-tauri/src/screens/reader/useIntentBox.ts"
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

# `src/screens/reader/useIntentBox.ts`

Area: [[Reference/Desktop/TypeScript/screens/reader/_area|TypeScript/screens/reader]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `SHOW_AFTER_MS`, `IntentRunHow`, `IntentRunHandle`, `IntentCancel` and related exports within the desktop's TypeScript/screens/reader ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/reader/useIntentBox.ts](../../../../../../../apps/learnloop-tauri/src/screens/reader/useIntentBox.ts) |
| Source lines | 553 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/reader/_area|TypeScript/screens/reader]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]] → [[Reference/Desktop/TypeScript/screens/desks/source/ScopedSource|src/screens/desks/source/ScopedSource.tsx]] → [[Reference/Desktop/TypeScript/screens/reader/useIntentBox|src/screens/reader/useIntentBox.ts]]

## Public API

- `export const SHOW_AFTER_MS = 150` — const, line 30
- `export type IntentRunHow =` — type, line 39
- `export interface IntentRunHandle` — interface, line 42
- `export interface IntentCancel` — interface, line 48
- `export interface IntentBoxPosition` — interface, line 54
- `export const FALLBACK_ASK: ReaderIntentActionDto =` — const, line 65
- `export interface UseIntentBoxArgs` — interface, line 76
- `export function useIntentBox(args: UseIntentBoxArgs)` — function, line 97
- `export type IntentBoxController = ReturnType<typeof useIntentBox>` — type, line 553

## Internal implementation anchors

- `const POLL_WAIT_MS = 250` — const, line 32
- `const BOX_WIDTH = 360` — const, line 33
- `const BOX_HEIGHT = 86` — const, line 34
- `const GAP = 6` — const, line 36
- `const EDGE = 8` — const, line 37
- `interface Speculation` — interface, line 69
- `function isEditable(target: EventTarget | null): boolean` — function, line 93
- `const enabled = contract !== null && extractionId !== null` — const, line 99
- `const inputRef = useRef<HTMLInputElement | null>(null)` — const, line 108
- `const boxRef = useRef<HTMLDivElement | null>(null)` — const, line 109
- `const showTimer = useRef<number | null>(null)` — const, line 110
- `const specTimer = useRef<number | null>(null)` — const, line 111
- `const speculation = useRef<Speculation | null>(null)` — const, line 112
- `const lastRun = useRef<Promise<IntentRunHandle | null>>(Promise.resolve(null))` — const, line 113
- `const focusPalette = useRef(false)` — const, line 114
- `const epoch = useRef(0)` — const, line 115
- `const latest = useRef(` — const, line 116
- `const groups = contract ? visiblePalette(contract,` — const, line 119
- `const actionsRef = useRef<ReaderIntentActionDto[]>([])` — const, line 120
- `const clearTimers = useCallback(()` — const, line 123
- `const discard = useCallback((spec: Speculation | null)` — const, line 133
- `const discardSpeculation = useCallback(()` — const, line 139
- `const spec = speculation.current` — const, line 140
- `const reset = useCallback(()` — const, line 145
- `const close = useCallback(()` — const, line 157
- `const place = useCallback(()` — const, line 166
- `const host = hostRef.current` — const, line 167
- `const hostRect = host.getBoundingClientRect()` — const, line 169
- `let rect: DOMRect | null = null` — let, line 170
- `const sel = window.getSelection()` — const, line 171
- `const range = sel.getRangeAt(0)` — const, line 173
- `const last = latest.current.spanIds[latest.current.spanIds.length - 1]` — const, line 177
- `const element = last // Reader CA6b: the second pane marks its passages data-sbs-span. ? Array.from(host.querySelectorAll<HTMLElement>("[data-span-id], [data-sbs-span]")).find((node)` — const, line 178
- `const above = rect.bottom + BOX_HEIGHT + EDGE > hostRect.bottom && rect.top - BOX_HEIGHT - EDGE > hostRect.top` — const, line 185
- `const top = (above ? rect.top - BOX_HEIGHT - GAP : rect.bottom + GAP) - hostRect.top + host.scrollTop` — const, line 186
- `const maxLeft = Math.max(EDGE, host.clientWidth - BOX_WIDTH - EDGE)` — const, line 187
- `const left = Math.min(Math.max(EDGE, rect.left - hostRect.left + host.scrollLeft), maxLeft)` — const, line 188
- `const selection =` — const, line 189
- `const show = useCallback(()` — const, line 193
- `const noteSelection = useCallback(()` — const, line 200
- `const noteSelectionCleared = useCallback(()` — const, line 212
- `const settle = useCallback(async (first: ReaderIntentRoutingDto): Promise<ReaderIntentRoutingDto | null>` — const, line 218
- `const deadline = Date.now() + ((contract?.timeoutSeconds ?? 4) + 1) * 1000` — const, line 219
- `let current = first` — let, line 220
- `const speculate = useCallback((words: string)` — const, line 227
- `const where = latest.current` — const, line 228
- `const first = api .readerRouteIntent(` — const, line 230
- `const started = first.then((answer)` — const, line 235
- `const result = first.then((answer)` — const, line 236
- `const setText = useCallback((value: string)` — const, line 240
- `const words = value.trim()` — const, line 244
- `const actionFor = useCallback((routing: ReaderIntentRoutingDto | null):` — const, line 255
- `const offered = actionsRef.current.find((action)` — const, line 257
- `const submit = useCallback(async ()` — const, line 261
- `const words = text.trim()` — const, line 262
- `const ask = actionsRef.current.find((action)` — const, line 266
- `const mine = ++epoch.current` — const, line 274
- `let routing: ReaderIntentRoutingDto | null = null` — let, line 277
- `const spec = speculation.current` — const, line 279
- `const where = latest.current` — const, line 288
- `const first = await api.readerRouteIntent(` — const, line 289
- `const ran = substituted ? null : routing` — const, line 310
- `const openPalette = useCallback(()` — const, line 316
- `const change = useCallback(()` — const, line 330
- `const pick = useCallback((action: ReaderIntentActionDto)` — const, line 339
- `const words = text.trim()` — const, line 343
- `const hub = useListenerHub()` — const, line 354
- `const onKey = (event: KeyboardEvent)` — const, line 360
- `const input = inputRef.current` — const, line 362
- `const inBox = input !== null && event.target === input` — const, line 363
- `const onPaletteButton = event.target instanceof HTMLButtonElement && (boxRef.current?.contains(event.target) ?? false)` — const, line 366
- `const buttons = Array.from(boxRef.current?.querySelectorAll<HTMLButtonElement>("[data-intent-action]") ?? [])` — const, line 368
- `const at = onPaletteButton ? buttons.indexOf(event.target as HTMLButtonElement) : -1` — const, line 372
- `const forward = event.key === "ArrowDown" || event.key === "ArrowRight"` — const, line 373
- `let next = (at + (forward ? 1 : -1) + buttons.length) % buttons.length` — let, line 374
- `const groupOf = (button: HTMLButtonElement)` — const, line 377
- `const here = groupOf(buttons[at])` — const, line 378
- `const firsts = buttons.filter((button, index)` — const, line 379
- `const mine = firsts.findIndex((button)` — const, line 380
- `const target = event.target` — const, line 391
- `const onReading = !(target instanceof Element) || target === document.body || (hostRef.current?.contains(target) ?? false)` — const, line 392
- `const neededRef = useRef<` — const, line 458
- `const host = hostRef.current` — const, line 461
- `const box = boxRef.current` — const, line 462
- `const viewTop = host.scrollTop + EDGE` — const, line 464
- `const viewBottom = host.scrollTop + host.clientHeight - EDGE` — const, line 465
- `const room = viewBottom - viewTop` — const, line 466
- `const held = position.maxHeight ?? null` — const, line 468
- `const rows = box.querySelector<HTMLElement>(".ll-intent-menu-rows")` — const, line 471
- `const sel = position.selection` — const, line 476
- `const selInView = sel !== null && sel !== undefined && sel.bottom + GAP >= viewTop && sel.top - GAP <= viewBottom` — const, line 477
- `let top: number` — let, line 478
- `let above = false` — let, line 479
- `let maxHeight: number | null = null` — let, line 480
- `const spaceBelow = viewBottom - (sel.bottom + GAP)` — const, line 482
- `const spaceAbove = sel.top - GAP - viewTop` — const, line 483
- `const boxShown = open && position !== null` — const, line 512
- `const box = boxRef.current` — const, line 514
- `const onWheel = (event: WheelEvent)` — const, line 516
- `const rows = event.target instanceof Element ? event.target.closest<HTMLElement>(".ll-intent-menu-rows") : null` — const, line 517
- `const down = event.deltaY > 0` — const, line 519
- `const canMove = down ? rows.scrollTop + rows.clientHeight < rows.scrollHeight - 1 : rows.scrollTop > 0` — const, line 520
- `const onDown = (event: MouseEvent)` — const, line 532

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/source/ScopedSource|src/screens/desks/source/ScopedSource.tsx]] — import-or-re-export: `IntentCancel`, `IntentRunHandle`, `IntentRunHow`, `useIntentBox`; references `IntentCancel`, `IntentRunHandle`, `IntentRunHow`, `useIntentBox`
- [[Reference/Desktop/TypeScript/screens/reader/IntentBox|src/screens/reader/IntentBox.tsx]] — import-or-re-export: `IntentBoxController`; references `IntentBoxController`
- [[Reference/Desktop/TypeScript/screens/reader/SideBySidePane|src/screens/reader/SideBySidePane.tsx]] — import-or-re-export: `IntentBoxController`; references `IntentBoxController`
- [[Reference/Desktop/TypeScript/screens/reader/useSidePane|src/screens/reader/useSidePane.ts]] — import-or-re-export: `IntentCancel`, `IntentRunHandle`, `IntentRunHow`, `useIntentBox`; references `IntentCancel`, `IntentRunHandle`, `IntentRunHow`, `useIntentBox`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `ReaderIntentActionDto`, `ReaderIntentContractDto`, `ReaderIntentRoutingDto`
- [[Reference/Desktop/TypeScript/app/keymap|src/app/keymap.ts]] — import-or-re-export; imports `screenLeavesKey`
- [[Reference/Desktop/TypeScript/screens/desks/lifecycle|src/screens/desks/lifecycle.tsx]] — import-or-re-export; imports `useListenerHub`, `useScopeClaim`
- [[Reference/Desktop/TypeScript/screens/reader/ModelActionState|src/screens/reader/ModelActionState.tsx]] — import-or-re-export; imports `ModelActionPhase`, `phaseForError`
- [[Reference/Desktop/TypeScript/screens/reader/intentPalette|src/screens/reader/intentPalette.ts]] — import-or-re-export; imports `paletteActions`, `visiblePalette`
- [[Reference/Desktop/TypeScript/screens/reader/readerShared|src/screens/reader/readerShared.ts]] — import-or-re-export; imports `passageKeys`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Reader to Practice Workflow|Reader to Practice Workflow]] — owns the end-to-end reader sequence.
- [[Concepts/Reader Tutor and Teach-Back#Reader|Reader model]] — owns reader semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/reader/scopeClaims.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/scopeClaims.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [tests/test_sidecar_reader.py](../../../../../../../tests/test_sidecar_reader.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_sidecar_reader_pdf_view.py](../../../../../../../tests/test_sidecar_reader_pdf_view.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_reader_render_views.py](../../../../../../../tests/test_reader_render_views.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_reader_requests.py](../../../../../../../tests/test_reader_requests.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/reader/useIntentBox.ts](../../../../../../../apps/learnloop-tauri/src/screens/reader/useIntentBox.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
