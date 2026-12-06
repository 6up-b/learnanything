---
title: "Desktop module · src/screens/desks/checks/hold.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.desks.checks.hold"
language: "TypeScript"
area: "TypeScript/screens/desks/checks"
source_path: "apps/learnloop-tauri/src/screens/desks/checks/hold.ts"
source_paths:
  - "apps/learnloop-tauri/src/screens/desks/checks/hold.ts"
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

# `src/screens/desks/checks/hold.ts`

Area: [[Reference/Desktop/TypeScript/screens/desks/checks/_area|TypeScript/screens/desks/checks]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `SAFE_ATTR`, `PASSAGE_TEXT_ATTR`, `REGION_ATTR`, `QUIET_ATTR` and related exports within the desktop's TypeScript/screens/desks/checks ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/desks/checks/hold.ts](../../../../../../../../apps/learnloop-tauri/src/screens/desks/checks/hold.ts) |
| Source lines | 340 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/desks/checks/_area|TypeScript/screens/desks/checks]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/checks/hold|src/screens/desks/checks/hold.ts]]

## Public API

- `export const SAFE_ATTR = "data-check-safe"` — const, line 23
- `export const PASSAGE_TEXT_ATTR = "data-passage-text"` — const, line 24
- `export const REGION_ATTR = "data-check-region"` — const, line 26
- `export const QUIET_ATTR = "data-check-region-quiet"` — const, line 28
- `export const CONTENT_ATTR = "data-check-content"` — const, line 30
- `export const DESK_REGION = "the desk"` — const, line 41
- `export interface HoldWindow` — interface, line 43
- `export interface HoldInput` — interface, line 48
- `export interface HeldNamed` — interface, line 60
- `export interface HeldRegion` — interface, line 66
- `export interface HoldResult` — interface, line 76
- `export function printOf(element: Element): string` — function, line 93
- `export class Holder` — class, line 116

## Internal implementation anchors

- `const LABELS = ["title", "aria-label", "aria-description", "aria-roledescription", "aria-valuetext", "placeholder", "alt"] as const` — const, line 33
- `const HELD = "ck-held"` — const, line 35
- `const NAMED = "ck-veiled"` — const, line 36
- `const NAMED_LOOK = "veiled"` — const, line 37
- `const UNVEIL_MS = 700` — const, line 38
- `interface Stash` — interface, line 85
- `const parts: string[] = []` — const, line 94
- `const own = element.getAttribute(CONTENT_ATTR)` — const, line 95
- `function regionHere(element: Element, outer: string): string` — function, line 103
- `const named = element.getAttribute(REGION_ATTR)` — const, line 104
- `const windowId = element.getAttribute("data-desk-window")` — const, line 106
- `function passageOf(element: Element): Element | null` — function, line 111
- `const namedOf = new Map<Element, CheckVeilRefDto>()` — const, line 121
- `const changed: string[] = []` — const, line 125
- `const printed: HoldResult["printed"] = []` — const, line 126
- `const allowed = new Set<Element>()` — const, line 129
- `const elements = veilTargets(root, ref)` — const, line 133
- `const now = elements.map(printOf).join("#")` — const, line 134
- `const key = refKey(ref)` — const, line 135
- `const openRegions = new Map<string, Element>()` — const, line 145
- `const host = region.startsWith("window:") ? firstByAttr(root, "data-desk-window", region.slice(7)) : firstByAttr(root, REGION_ATTR, region) ?? (region === DESK_REGION ? root : null)` — const, line 147
- `const now = host ? printOf(host) : ""` — const, line 149
- `const containers = new Set<Element>()` — const, line 154
- `const markUp = (from: Element, into: Set<Element>)` — const, line 155
- `const namedAbove = new Set<Element>()` — const, line 162
- `const holdNow = new Map<Element,` — const, line 165
- `const containerNow = new Set<Element>()` — const, line 166
- `const walk = (element: Element, named: CheckVeilRefDto | null, outer: string)` — const, line 167
- `const region = regionHere(element, outer)` — const, line 169
- `const own = namedOf.get(element) ?? named` — const, line 170
- `const next = holdNow.get(element)` — const, line 195
- `const labels = this.containers.get(element) ?? new Map<string, string | null>()` — const, line 207
- `const named: HeldNamed[] = []` — const, line 214
- `const regions = new Map<string, HeldRegion>()` — const, line 215
- `const entry = regions.get(at.region) ??` — const, line 221
- `const host = entry.windowId ? firstByAttr(root, "data-desk-window", entry.windowId) : firstByAttr(root, REGION_ATTR, entry.region) ?? (entry.region === DESK_REGION ? root : null)` — const, line 230
- `const passage = passageOf(text)` — const, line 249
- `const host = text.closest("[data-desk-window]")` — const, line 250
- `const windowId = host.getAttribute("data-desk-window") ?? ""` — const, line 252
- `const window = input.windows.get(windowId)` — const, line 253
- `const spanId = passage.getAttribute("data-span-id") ?? passage.getAttribute("data-transcript-span") ?? ""` — const, line 255
- `const passage = element.matches("[data-span-id], [data-transcript-span]") ? element : null` — const, line 262
- `const host = passage.closest("[data-desk-window]")` — const, line 264
- `const windowId = host?.getAttribute("data-desk-window") ?? ""` — const, line 265
- `const window = input.windows.get(windowId)` — const, line 266
- `const spanId = passage.getAttribute("data-span-id") ?? passage.getAttribute("data-transcript-span") ?? ""` — const, line 267
- `let stash = this.held.get(element)` — let, line 272
- `const look = named ? [NAMED, NAMED_LOOK] : [HELD]` — const, line 282
- `const wasNamed = element.classList.contains(NAMED)` — const, line 293
- `const active = root.ownerDocument.activeElement` — const, line 311
- `const answer = root.querySelector<HTMLElement>("[data-check-card] textarea")` — const, line 315
- `function stripLabels(element: Element, stash: Map<string, string | null>): void` — function, line 323
- `const value = element.getAttribute(name)` — const, line 325
- `function restoreLabels(element: Element, stash: Map<string, string | null>): void` — function, line 335

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] — import-or-re-export: `SAFE_ATTR`; references `SAFE_ATTR`
- [[Reference/Desktop/TypeScript/screens/desks/checks/CheckCard|src/screens/desks/checks/CheckCard.tsx]] — import-or-re-export: `SAFE_ATTR`; references `SAFE_ATTR`
- [[Reference/Desktop/TypeScript/screens/desks/checks/VeilLayer|src/screens/desks/checks/VeilLayer.tsx]] — import-or-re-export: `HeldRegion`, `HoldResult`, `HoldWindow`, `Holder`, `SAFE_ATTR`, `printOf`; references `HeldRegion`, `HoldResult`, `HoldWindow`, `Holder`, `SAFE_ATTR`, `printOf`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `CheckVeilRefDto`
- [[Reference/Desktop/TypeScript/screens/desks/checks/model|src/screens/desks/checks/model.ts]] — import-or-re-export; imports `VEIL_LABEL`, `firstByAttr`, `passagesCanShow`, `refKey`, `veilTargets`

### Assets, platform, and third-party dependencies

No explicit asset, standard-library, package, or crate dependency was detected.

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/desks/checks/checks.test.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/checks/checks.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/desks/checks/hold.ts](../../../../../../../../apps/learnloop-tauri/src/screens/desks/checks/hold.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
