---
title: "Desktop module · src/fixtures/learnerText.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.fixtures.learnerText"
language: "TypeScript"
area: "TypeScript/fixtures"
source_path: "apps/learnloop-tauri/src/fixtures/learnerText.ts"
source_paths:
  - "apps/learnloop-tauri/src/fixtures/learnerText.ts"
activation_kind: "vitest-support"
activation_evidence: "Outside the Vite build graph: test support imported only by vitest files, directly or through other test support; it runs under `npm test` and is never in the app bundle."
generated: true
generated_at: "2026-08-18"
tags:
  - "learnloop/docs"
  - "learnloop/reference/module"
  - "learnloop/desktop"
  - "learnloop/desktop/typescript"
  - "refactor/active"
---

# `src/fixtures/learnerText.ts`

Area: [[Reference/Desktop/TypeScript/fixtures/_area|TypeScript/fixtures]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Exposes deterministic `learnerText` fixture data for a reproducible desktop scenario.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/fixtures/learnerText.ts](../../../../../../apps/learnloop-tauri/src/fixtures/learnerText.ts) |
| Source lines | 94 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/fixtures/_area|TypeScript/fixtures]] |
| Refactor status | `ACTIVE` |
| Activation kind | `vitest-support` |

## Activation and status evidence

> [!success] ACTIVE
> Outside the Vite build graph: test support imported only by vitest files, directly or through other test support; it runs under `npm test` and is never in the app bundle.
>
> Test-import chain (from a vitest file): [[Reference/Desktop/TypeScript/fixtures/learnerText|src/fixtures/learnerText.ts]]

## Public API

- `export const SRC = join(__dirname, "..")` — const, line 13
- `export function files(path: string): string[]` — function, line 16
- `export function withoutComments(source: string): string` — function, line 23
- `export function learnerText(source: string): Array<` — function, line 64

## Internal implementation anchors

- `const full = join(SRC, path)` — const, line 17
- `let out = ""` — let, line 24
- `let i = 0` — let, line 25
- `let quote: string | null = null` — let, line 26
- `const ch = source[i]` — const, line 28
- `const end = source.indexOf("*/", i + 2)` — const, line 51
- `const body = source.slice(i, end < 0 ? source.length : end + 2)` — const, line 52
- `const code = withoutComments(source)` — const, line 65
- `const lineAt = (offset: number)` — const, line 66
- `const out: Array<` — const, line 67
- `const text = (match[1] ?? match[2] ?? match[3] ?? "").replace(/\$\` — const, line 69
- `const before = code.slice(Math.max(0, (match.index ?? 0) - 24), match.index)` — const, line 70

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

No live desktop source file directly imports this module. Do not infer dormancy: it can still be an implicit entry, worker, ambient declaration, fixture, or runtime-dispatched surface.

## Dependencies

### Desktop source modules

No local TypeScript/TSX or Rust module dependency was detected.

### Assets, platform, and third-party dependencies

- Imported packages/crates: `node:fs`, `node:path`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/desks/workbenchNouns.test.ts](../../../../../../apps/learnloop-tauri/src/screens/desks/workbenchNouns.test.ts) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/copy/denyList.workbench.test.ts](../../../../../../apps/learnloop-tauri/src/copy/denyList.workbench.test.ts) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/components/InspectorLearnerParts.plainWords.test.tsx](../../../../../../apps/learnloop-tauri/src/components/InspectorLearnerParts.plainWords.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/components/HeldNotice.test.tsx](../../../../../../apps/learnloop-tauri/src/components/HeldNotice.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change this source at its stated ownership boundary, then check every inbound consumer and outbound dependency listed above.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/fixtures/learnerText.ts](../../../../../../apps/learnloop-tauri/src/fixtures/learnerText.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
