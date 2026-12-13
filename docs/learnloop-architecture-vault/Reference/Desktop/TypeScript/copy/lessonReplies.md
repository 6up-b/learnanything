---
title: "Desktop module · src/copy/lessonReplies.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.copy.lessonReplies"
language: "TypeScript"
area: "TypeScript/copy"
source_path: "apps/learnloop-tauri/src/copy/lessonReplies.ts"
source_paths:
  - "apps/learnloop-tauri/src/copy/lessonReplies.ts"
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

# `src/copy/lessonReplies.ts`

Area: [[Reference/Desktop/TypeScript/copy/_area|TypeScript/copy]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `NEW_REPLY_LEAD`, `NEW_REPLY_TAIL`, `lessonNewReplyLine`, `READ_IT_ON_YOUR_DESKTOP` and related exports within the desktop's TypeScript/copy ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/copy/lessonReplies.ts](../../../../../../apps/learnloop-tauri/src/copy/lessonReplies.ts) |
| Source lines | 57 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/copy/_area|TypeScript/copy]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/FeedbackScreen|src/screens/FeedbackScreen.tsx]] → [[Reference/Desktop/TypeScript/copy/lessonReplies|src/copy/lessonReplies.ts]]

## Public API

- `export const NEW_REPLY_LEAD = "Your lesson on"` — const, line 12
- `export const NEW_REPLY_TAIL = "has a new reply"` — const, line 13
- `export function lessonNewReplyLine(title: string): string` — function, line 16
- `export const READ_IT_ON_YOUR_DESKTOP = "· read it on your desktop."` — const, line 22
- `export function lessonNewReplyOnDesktopLine(title: string): string` — function, line 25
- `export const READ_IT = "Read it"` — const, line 30
- `export const LESSON_REPLY_PRACTICE_LINE = "A new lesson reply covers this, so this answer will count as practice."` — const, line 34
- `export const PRACTICE_CONSEQUENCE_ONLY = "Practice: this one isn't your check on your own. Your check comes back later."` — const, line 39
- `export const WITHDRAWN_CONSEQUENCE_ONLY = "Practice: this question no longer counts as a check."` — const, line 43
- `export const LESSON_REPLY_FEEDBACK_LINE = "A new lesson reply covered this answer, so it counts as practice."` — const, line 46
- `export const LESSON_REPLY_SENTENCES: readonly string[] = [ lessonNewReplyLine("Dot product"), lessonNewReplyOnDesktopLine("Dot product"), READ_IT, LESSON_REPLY_PRACTICE_LINE, PRACTICE_CONSEQUENCE_ONLY, WITHDRAWN_CONSEQUENCE_ONLY, LESSON_REPLY_FEEDBACK_LINE ]` — const, line 49

## Internal implementation anchors

No non-exported declaration anchor was detected by the static extractor.

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/app/helpReveals|src/app/helpReveals.ts]] — import-or-re-export: `LESSON_REPLY_FEEDBACK_LINE`; references `LESSON_REPLY_FEEDBACK_LINE`
- [[Reference/Desktop/TypeScript/app/lessonReplyView|src/app/lessonReplyView.ts]] — import-or-re-export: `PRACTICE_CONSEQUENCE_ONLY`; references `PRACTICE_CONSEQUENCE_ONLY`
- [[Reference/Desktop/TypeScript/screens/FeedbackScreen|src/screens/FeedbackScreen.tsx]] — import-or-re-export: `LESSON_REPLY_FEEDBACK_LINE`; references `LESSON_REPLY_FEEDBACK_LINE`
- [[Reference/Desktop/TypeScript/screens/PracticeScreen|src/screens/PracticeScreen.tsx]] — import-or-re-export: `LESSON_REPLY_PRACTICE_LINE`; references `LESSON_REPLY_PRACTICE_LINE`
- [[Reference/Desktop/TypeScript/screens/today/ContinueLessonCard|src/screens/today/ContinueLessonCard.tsx]] — import-or-re-export: `NEW_REPLY_LEAD`, `NEW_REPLY_TAIL`, `READ_IT`; references `NEW_REPLY_LEAD`, `NEW_REPLY_TAIL`, `READ_IT`
- [[Reference/Desktop/TypeScript/screens/today/TodayPlace|src/screens/today/TodayPlace.tsx]] — import-or-re-export: `READ_IT`, `lessonNewReplyLine`; references `READ_IT`, `lessonNewReplyLine`

## Dependencies

### Desktop source modules

No local TypeScript/TSX or Rust module dependency was detected.

### Assets, platform, and third-party dependencies

No explicit asset, standard-library, package, or crate dependency was detected.

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/today/ContinueLessonCard.newReply.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/today/ContinueLessonCard.newReply.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/PracticeScreen.lessonReply.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/PracticeScreen.lessonReply.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/copy/denyList.test.tsx](../../../../../../apps/learnloop-tauri/src/copy/denyList.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/app/helpReveals.lessonReply.test.ts](../../../../../../apps/learnloop-tauri/src/app/helpReveals.lessonReply.test.ts) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change this source at its stated ownership boundary, then check every inbound consumer and outbound dependency listed above.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/copy/lessonReplies.ts](../../../../../../apps/learnloop-tauri/src/copy/lessonReplies.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
