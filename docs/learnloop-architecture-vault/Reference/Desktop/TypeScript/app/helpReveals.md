---
title: "Desktop module · src/app/helpReveals.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.app.helpReveals"
language: "TypeScript"
area: "TypeScript/app"
source_path: "apps/learnloop-tauri/src/app/helpReveals.ts"
source_paths:
  - "apps/learnloop-tauri/src/app/helpReveals.ts"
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

# `src/app/helpReveals.ts`

Area: [[Reference/Desktop/TypeScript/app/_area|TypeScript/app]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `HelpLine`, `HelpRevealView`, `HELP_MARK`, `FOUND_AFTER` and related exports within the desktop's TypeScript/app ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/app/helpReveals.ts](../../../../../../apps/learnloop-tauri/src/app/helpReveals.ts) |
| Source lines | 189 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/app/_area|TypeScript/app]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/feedback/FeedbackSurface|src/screens/feedback/FeedbackSurface.tsx]] → [[Reference/Desktop/TypeScript/app/helpReveals|src/app/helpReveals.ts]]

## Public API

- `export interface HelpLine` — interface, line 23
- `export interface HelpRevealView` — interface, line 35
- `export const HELP_MARK = "◌"` — const, line 45
- `export const FOUND_AFTER = "found after you submitted"` — const, line 47
- `export const FOUND_AFTER_LINE = `Anything marked “$` — const, line 49
- `export const WHOLE_REPLY_LABEL = "the whole reply"` — const, line 51
- `export const COUNTED_BY_WORDS_LINE = "Counted as practice with help: the tutor had already shown part of this answer."` — const, line 53
- `export const COUNTED_BY_CHECK_LINE = "Counted as practice with help: the tutor had already shown you the answer."` — const, line 55
- `export const PRACTICE_WITH_HELP_LINE = `$` — const, line 57
- `export const NOT_CHECKED_REASON: Record<Exclude<HelpRevealStatus, "ok" | "pending">, string> =` — const, line 60
- `export function shownAt(iso: string, now: Date = new Date()): string` — function, line 74
- `export function withoutHelp<T extends Pick<FeedbackBundle, "helpReveals" | "revealPrimedBy">>(f: T, held: boolean): T` — function, line 113
- `export function hasQuotes(view: HelpRevealView): boolean` — function, line 118
- `export function helpRevealView( f: Pick<FeedbackBundle, "helpReveals">, shownCriterionIds: readonly string[], now: Date = new Date() ): HelpRevealView` — function, line 123
- `export function helpCountLines( f: Pick<FeedbackBundle, "autoPrimed" | "primed" | "revealPrimedBy" | "helpReveals" | "lessonReplyPrimed"> ): string[]` — function, line 174

## Internal implementation anchors

- `const NOT_CHECKED_FALLBACK = "no answer came"` — const, line 70
- `const READ_BY_WORDS = "so that reply was read by the words it shares with the full answer"` — const, line 71
- `const date = new Date(iso)` — const, line 75
- `const time = date.toLocaleTimeString(undefined,` — const, line 77
- `function late(reply: HelpRevealDto, text: string): string` — function, line 83
- `function wholeReply(reply: HelpRevealDto, start: number | null | undefined, end: number | null | undefined): boolean` — function, line 87
- `type Place = "here" | "elsewhere" | "earlier"` — type, line 93
- `function criterionLine(partial: boolean, whole: boolean, at: string, place: Place): string` — function, line 96
- `const some = partial ? "some help" : "help"` — const, line 97
- `const help = place === "earlier" ? `$` — const, line 98
- `const what = place === "here" ? partial ? "part of this step" : "this step" : place === "earlier" ? partial ? "part of a step" : "a step" : partial ? "part of a step of the answer" : "a step of the answer"` — const, line 101
- `const onScreen = new Set(shownCriterionIds)` — const, line 128
- `const view: HelpRevealView =` — const, line 129
- `const at = shownAt(reply.displayedAt, now)` — const, line 131
- `const line = (text: string, quote: string | null = null, whole = false): HelpLine` — const, line 132
- `const reason = NOT_CHECKED_REASON[reply.status as keyof typeof NOT_CHECKED_REASON] ?? NOT_CHECKED_FALLBACK` — const, line 140
- `const covered = reply.criteria.filter((row)` — const, line 144
- `const graded = new Set(reply.matchingCriteria ?? [])` — const, line 147
- `const quote = row.quote?.trim() ? row.quote : null` — const, line 149
- `const whole = wholeReply(reply, row.start, row.end)` — const, line 150
- `const place: Place = reply.matchingCriteria && !graded.has(row.criterionId) ? "earlier" : graded.has(row.criterionId) && onScreen.has(row.criterionId) ? "here" : "elsewhere"` — const, line 151
- `const text = late(reply, criterionLine(row.revealed === "partial", whole, at, place))` — const, line 154
- `const lines: string[] = []` — const, line 177

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/feedback/FeedbackSurface|src/screens/feedback/FeedbackSurface.tsx]] — import-or-re-export: `hasQuotes`, `helpCountLines`, `helpRevealView`, `withoutHelp`; references `hasQuotes`, `helpCountLines`, `helpRevealView`, `withoutHelp`
- [[Reference/Desktop/TypeScript/screens/feedback/HelpReveals|src/screens/feedback/HelpReveals.tsx]] — import-or-re-export: `HelpLine`, `WHOLE_REPLY_LABEL`; references `HelpLine`, `WHOLE_REPLY_LABEL`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `FeedbackBundle`, `HelpRevealDto`, `HelpRevealStatus`
- [[Reference/Desktop/TypeScript/copy/lessonReplies|src/copy/lessonReplies.ts]] — import-or-re-export; imports `LESSON_REPLY_FEEDBACK_LINE`

### Assets, platform, and third-party dependencies

No explicit asset, standard-library, package, or crate dependency was detected.

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/FeedbackScreen.helpReveals.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/FeedbackScreen.helpReveals.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/app/helpReveals.test.ts](../../../../../../apps/learnloop-tauri/src/app/helpReveals.test.ts) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/app/helpReveals.lessonReply.test.ts](../../../../../../apps/learnloop-tauri/src/app/helpReveals.lessonReply.test.ts) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change this source at its stated ownership boundary, then check every inbound consumer and outbound dependency listed above.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/app/helpReveals.ts](../../../../../../apps/learnloop-tauri/src/app/helpReveals.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
