---
title: "Desktop module · src/screens/reader/useReaderRequests.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.reader.useReaderRequests"
language: "TypeScript"
area: "TypeScript/screens/reader"
source_path: "apps/learnloop-tauri/src/screens/reader/useReaderRequests.ts"
source_paths:
  - "apps/learnloop-tauri/src/screens/reader/useReaderRequests.ts"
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

# `src/screens/reader/useReaderRequests.ts`

Area: [[Reference/Desktop/TypeScript/screens/reader/_area|TypeScript/screens/reader]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `BackgroundRequest`, `SynthesizedObject`, `useReaderRequests`, `parseRequestResult` and related exports within the desktop's TypeScript/screens/reader ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/reader/useReaderRequests.ts](../../../../../../../apps/learnloop-tauri/src/screens/reader/useReaderRequests.ts) |
| Source lines | 224 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/reader/_area|TypeScript/screens/reader]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/DeskShell|src/screens/desks/DeskShell.tsx]] → [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|src/screens/desks/useWb3Desk.ts]] → [[Reference/Desktop/TypeScript/screens/desks/source/ScopedSource|src/screens/desks/source/ScopedSource.tsx]] → [[Reference/Desktop/TypeScript/screens/reader/useReaderRequests|src/screens/reader/useReaderRequests.ts]]

## Public API

- `export interface BackgroundRequest` — interface, line 7
- `export interface SynthesizedObject` — interface, line 16
- `export function useReaderRequests(sourceId: string | null, enabled: boolean)` — function, line 69
- `export function parseRequestResult( resultJson: string | null | undefined ):` — function, line 195
- `export function parseRequestError(errorJson: string | null | undefined): string | null` — function, line 212

## Internal implementation anchors

- `const ACTIVE_REQUEST_STATUSES = new Set(["queued", "running", "pending"])` — const, line 27
- `function hasActiveRequest(requests: BackgroundRequest[]): boolean` — function, line 29
- `function flattenSourceObjects(heads: Array<Record<string, unknown>>): Map<string, SynthesizedObject>` — function, line 33
- `const flattened = new Map<string, SynthesizedObject>()` — const, line 34
- `const object = (head.object as Record<string, unknown>) ??` — const, line 36
- `const version = (head.version as Record<string, unknown>) ??` — const, line 37
- `const citations = (head.citations as Array<Record<string, unknown>>) ?? []` — const, line 38
- `let contentMd = ""` — let, line 39
- `const content = JSON.parse(String(version.contentJson ?? "")) as` — const, line 41
- `const objectId = String(object.id ?? "")` — const, line 46
- `const whenLive = useWhenLive()` — const, line 70
- `const activeSourceId = enabled ? sourceId : null` — const, line 71
- `const activeScope = useMemo(()` — const, line 72
- `const activeScopeRef = useRef<typeof activeScope | null>(activeScope)` — const, line 75
- `const observedRequests = useRef(new Map<string, string>())` — const, line 87
- `const loadArtifacts = useCallback(async function loadArtifacts(targetScope:` — const, line 89
- `const targetSourceId = targetScope.sourceId` — const, line 90
- `const generation = readGeneration()` — const, line 92
- `const proposals = (inbox.proposals as Array<Record<string, unknown>>) ?? []` — const, line 101
- `const refresh = useCallback(async ()` — const, line 109
- `const targetScope = activeScope` — const, line 111
- `const failures: string[] = []` — const, line 117
- `const polling = useMemo(()` — const, line 139
- `const targetScope = activeScope` — const, line 142
- `const targetSourceId = activeSourceId` — const, line 143
- `let cancelled = false` — let, line 144
- `let timer: number | undefined` — let, line 145
- `const poll = async ()` — const, line 147
- `let pollAgain = true` — let, line 148
- `const snapshot = await api.readerSourceRequests(targetSourceId)` — const, line 150
- `const next = (snapshot.requests as BackgroundRequest[]) ?? []` — const, line 152
- `const signatures = new Map(next.map((request)` — const, line 154
- `const newlyTerminal = next.some((request)` — const, line 157
- `const next = ()` — const, line 183
- `const parsed = JSON.parse(resultJson ?? "") as` — const, line 200
- `const objectRow = (parsed.proposals ?? []).find((proposal)` — const, line 201
- `const mappingRow = (parsed.proposals ?? []).find((proposal)` — const, line 202
- `const parsed = JSON.parse(errorJson ?? "") as` — const, line 214
- `const message = typeof parsed.message === "string" ? parsed.message.trim() : ""` — const, line 215

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/desks/source/ScopedSource|src/screens/desks/source/ScopedSource.tsx]] — import-or-re-export: `useReaderRequests`; references `useReaderRequests`
- [[Reference/Desktop/TypeScript/screens/reader/NotesRail|src/screens/reader/NotesRail.tsx]] — import-or-re-export: `BackgroundRequest`, `SynthesizedObject`, `parseRequestError`, `parseRequestResult`; references `BackgroundRequest`, `SynthesizedObject`, `parseRequestError`, `parseRequestResult`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/readGeneration|src/api/readGeneration.ts]] — import-or-re-export; imports `readGeneration`
- [[Reference/Desktop/TypeScript/errors|src/errors.ts]] — import-or-re-export; imports `errorMessage`
- [[Reference/Desktop/TypeScript/screens/desks/lifecycle|src/screens/desks/lifecycle.tsx]] — import-or-re-export; imports `useWhenLive`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Reader to Practice Workflow|Reader to Practice Workflow]] — owns the end-to-end reader sequence.
- [[Concepts/Reader Tutor and Teach-Back#Reader|Reader model]] — owns reader semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/reader/useReaderRequests.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/useReaderRequests.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/NotesRail.checks.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/reader/NotesRail.checks.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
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

1. Modify [apps/learnloop-tauri/src/screens/reader/useReaderRequests.ts](../../../../../../../apps/learnloop-tauri/src/screens/reader/useReaderRequests.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
