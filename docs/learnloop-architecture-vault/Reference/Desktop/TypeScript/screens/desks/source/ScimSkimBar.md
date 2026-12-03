---
title: "Desktop module · src/screens/desks/source/ScimSkimBar.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.desks.source.ScimSkimBar"
language: "TypeScript"
area: "TypeScript/screens/desks/source"
source_path: "apps/learnloop-tauri/src/screens/desks/source/ScimSkimBar.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/desks/source/ScimSkimBar.tsx"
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

# `src/screens/desks/source/ScimSkimBar.tsx`

Area: [[Reference/Desktop/TypeScript/screens/desks/source/_area|TypeScript/screens/desks/source]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `ScimSkimBar` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/desks/source/ScimSkimBar.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/source/ScimSkimBar.tsx) |
| Source lines | 139 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/desks/source/_area|TypeScript/screens/desks/source]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]] → [[Reference/Desktop/TypeScript/screens/desks/source/ScimSkimBar|src/screens/desks/source/ScimSkimBar.tsx]]

## Public API

- `export type SkimFacetKind = | "definition" | "core_claim" | "assumption" | "limit_or_counterexample"` — type, line 7
- `export interface SkimFacetTag` — interface, line 13
- `export const SKIM_FACET_META: Record< SkimFacetKind,` — const, line 21
- `export const ALL_SKIM_FACETS: SkimFacetKind[] = [ "definition", "core_claim", "assumption", "limit_or_counterexample", ]` — const, line 31
- `export function skimStyleForSpan( spanId: string | null | undefined, facets: SkimFacetTag[], activeFacets: ReadonlySet<SkimFacetKind>, skimEnabled: boolean, ): CSSProperties | undefined` — function, line 39
- `export function ScimSkimBar(` — function, line 59

## Internal implementation anchors

- `const match = facets.find((tag)` — const, line 46
- `const meta = SKIM_FACET_META[match.facet]` — const, line 50
- `const meta = SKIM_FACET_META[facet]` — const, line 93
- `const active = activeFacets.has(facet)` — const, line 94
- `const count = counts?.[facet]` — const, line 95

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/source/ScopedSource|src/screens/desks/source/ScopedSource.tsx]] — import-or-re-export: `ScimSkimBar`, `SkimFacetKind`, `SkimFacetTag`, `skimStyleForSpan`; references `ScimSkimBar`, `SkimFacetKind`, `SkimFacetTag`, `skimStyleForSpan`
- [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]] — import-or-re-export: `ALL_SKIM_FACETS`, `SkimFacetKind`, `SkimFacetTag`; references `ALL_SKIM_FACETS`, `SkimFacetKind`, `SkimFacetTag`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/components/term|src/components/term.tsx]] — import-or-re-export; imports `COLOR`, `FONT_MONO`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Import Canonical Sources|Import Canonical Sources]] — owns import sequencing.
- [[Architecture/Content Pipeline#Durable checkpoint ladder|content checkpoint ladder]] — owns pipeline persistence semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/desks/wb3Words.test.ts](../../../../../../../../apps/learnloop-tauri/src/screens/desks/wb3Words.test.ts) — vitest test: imports and executes this module under jsdom (`npm test`).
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

1. Modify [apps/learnloop-tauri/src/screens/desks/source/ScimSkimBar.tsx](../../../../../../../../apps/learnloop-tauri/src/screens/desks/source/ScimSkimBar.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
