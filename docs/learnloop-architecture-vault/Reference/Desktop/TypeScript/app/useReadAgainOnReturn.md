---
title: "Desktop module · src/app/useReadAgainOnReturn.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.app.useReadAgainOnReturn"
language: "TypeScript"
area: "TypeScript/app"
source_path: "apps/learnloop-tauri/src/app/useReadAgainOnReturn.ts"
source_paths:
  - "apps/learnloop-tauri/src/app/useReadAgainOnReturn.ts"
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

# `src/app/useReadAgainOnReturn.ts`

Area: [[Reference/Desktop/TypeScript/app/_area|TypeScript/app]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `useReadAgainOnReturn` within the desktop's TypeScript/app ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/app/useReadAgainOnReturn.ts](../../../../../../apps/learnloop-tauri/src/app/useReadAgainOnReturn.ts) |
| Source lines | 154 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/app/_area|TypeScript/app]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/PracticeScreen|src/screens/PracticeScreen.tsx]] → [[Reference/Desktop/TypeScript/app/useReadAgainOnReturn|src/app/useReadAgainOnReturn.ts]]

## Public API

- `export function useReadAgainOnReturn<T>( /** The read, or null when this screen has nothing to read (the label cannot belong on it). */ read: (()` — function, line 24

## Internal implementation anchors

- `const readRef = useRef(read)` — const, line 37
- `const applyRef = useRef(apply)` — const, line 39
- `const openRef = useRef(options.lessonOpen)` — const, line 41
- `const onMountRef = useRef(options.onMount)` — const, line 43
- `const era = useRef(0)` — const, line 46
- `const phase = useRef<"idle" | "waiting" | "reading">("idle")` — const, line 47
- `const again = useRef(false)` — const, line 48
- `const invalidate = useCallback(()` — const, line 50
- `const refresh = useCallback(()` — const, line 56
- `const mine = era.current` — const, line 66
- `const delivering = lessonActivityInFlight()` — const, line 72
- `const fetch = readRef.current` — const, line 75
- `let value: T | undefined` — let, line 82
- `let ok = false` — let, line 83
- `const wasOpen = useRef<boolean | null>(null)` — const, line 110
- `const before = wasOpen.current` — const, line 112
- `const lastGeneration = useRef(generation)` — const, line 124
- `const reads = read !== null` — const, line 133
- `const back = ()` — const, line 142

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/PracticeScreen|src/screens/PracticeScreen.tsx]] — import-or-re-export: `useReadAgainOnReturn`; references `useReadAgainOnReturn`
- [[Reference/Desktop/TypeScript/screens/today/ContinueLessonCard|src/screens/today/ContinueLessonCard.tsx]] — import-or-re-export: `useReadAgainOnReturn`; references `useReadAgainOnReturn`
- [[Reference/Desktop/TypeScript/screens/today/TodayPlace|src/screens/today/TodayPlace.tsx]] — import-or-re-export: `useReadAgainOnReturn`; references `useReadAgainOnReturn`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/screens/lessonActivity|src/screens/lessonActivity.ts]] — import-or-re-export; imports `lessonActivityInFlight`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/app/useReadAgainOnReturn.test.tsx](../../../../../../apps/learnloop-tauri/src/app/useReadAgainOnReturn.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change this source at its stated ownership boundary, then check every inbound consumer and outbound dependency listed above.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/app/useReadAgainOnReturn.ts](../../../../../../apps/learnloop-tauri/src/app/useReadAgainOnReturn.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
