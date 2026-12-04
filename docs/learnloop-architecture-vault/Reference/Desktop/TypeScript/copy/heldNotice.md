---
title: "Desktop module · src/copy/heldNotice.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.copy.heldNotice"
language: "TypeScript"
area: "TypeScript/copy"
source_path: "apps/learnloop-tauri/src/copy/heldNotice.ts"
source_paths:
  - "apps/learnloop-tauri/src/copy/heldNotice.ts"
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

# `src/copy/heldNotice.ts`

Area: [[Reference/Desktop/TypeScript/copy/_area|TypeScript/copy]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `AssessmentHoldKind`, `AssessmentHoldDto`, `HELD_NOTICE`, `HELD_GRADING_UNAVAILABLE` and related exports within the desktop's TypeScript/copy ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/copy/heldNotice.ts](../../../../../../apps/learnloop-tauri/src/copy/heldNotice.ts) |
| Source lines | 28 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/copy/_area|TypeScript/copy]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] → [[Reference/Desktop/TypeScript/copy/heldNotice|src/copy/heldNotice.ts]]

## Public API

- `export type AssessmentHoldKind = "check" | "exam"` — type, line 8
- `export interface AssessmentHoldDto` — interface, line 11
- `export const HELD_NOTICE: Readonly<Record<AssessmentHoldKind, string>> =` — const, line 16
- `export const HELD_GRADING_UNAVAILABLE = "Grading isn't available right now. Your answer is kept: send it again in a little while."` — const, line 23
- `export function heldNoticeLine(hold: AssessmentHoldDto | null | undefined): string | null` — function, line 26

## Internal implementation anchors

No non-exported declaration anchor was detected by the static extractor.

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export: `AssessmentHoldDto`; references `AssessmentHoldDto`
- [[Reference/Desktop/TypeScript/components/HeldNotice|src/components/HeldNotice.tsx]] — import-or-re-export: `AssessmentHoldKind`, `HELD_NOTICE`; references `AssessmentHoldKind`, `HELD_NOTICE`
- [[Reference/Desktop/TypeScript/screens/PracticeScreen|src/screens/PracticeScreen.tsx]] — import-or-re-export: `HELD_GRADING_UNAVAILABLE`; references `HELD_GRADING_UNAVAILABLE`

## Dependencies

### Desktop source modules

No local TypeScript/TSX or Rust module dependency was detected.

### Assets, platform, and third-party dependencies

No explicit asset, standard-library, package, or crate dependency was detected.

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/PracticeScreen.heldNotice.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/PracticeScreen.heldNotice.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/ExamScreen.heldNotice.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/ExamScreen.heldNotice.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/components/HeldNotice.test.tsx](../../../../../../apps/learnloop-tauri/src/components/HeldNotice.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [tests/test_assessment_hold_readers.py](../../../../../../tests/test_assessment_hold_readers.py) — cross-boundary name contract: references uniquely owned exported name `HELD_GRADING_UNAVAILABLE`; it does **not** directly execute this source module.

## Modification guidance

- Change this source at its stated ownership boundary, then check every inbound consumer and outbound dependency listed above.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/copy/heldNotice.ts](../../../../../../apps/learnloop-tauri/src/copy/heldNotice.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
