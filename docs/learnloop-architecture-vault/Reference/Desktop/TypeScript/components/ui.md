---
title: "Desktop module · src/components/ui.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.components.ui"
language: "TypeScript"
area: "TypeScript/components"
source_path: "apps/learnloop-tauri/src/components/ui.tsx"
source_paths:
  - "apps/learnloop-tauri/src/components/ui.tsx"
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

# `src/components/ui.tsx`

Area: [[Reference/Desktop/TypeScript/components/_area|TypeScript/components]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides the reusable `ui` interaction surface used by one or more desktop workflows.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/components/ui.tsx](../../../../../../apps/learnloop-tauri/src/components/ui.tsx) |
| Source lines | 422 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/components/_area|TypeScript/components]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/components/ui|src/components/ui.tsx]]

## Public API

- `export const navTabs = [` — const, line 10
- `export type TopTab = (typeof navTabs)[number]["id"] | "errors" | "settings" | "underhood" | "lessons"` — type, line 26
- `export function Titlebar()` — function, line 36
- `export type NavBadgeCounts = Partial<Record<TopTab, number>>` — type, line 230
- `export function TerminalFrame(` — function, line 232
- `export function SectionHeader(` — function, line 322
- `export function Pill(` — function, line 326
- `export function Card(` — function, line 330
- `export function EntityLink(` — function, line 346
- `export function EmptyPlaceholder(` — function, line 391
- `export function KeyBar(` — function, line 399

## Internal implementation anchors

- `function getAppWindow(): ReturnType<typeof getCurrentWindow> | null` — function, line 28
- `const appWindow = useMemo(getAppWindow, [])` — const, line 37
- `let unlisten: (()` — let, line 42
- `const sync = ()` — const, line 43
- `function VaultPath(` — function, line 77
- `const wrapRef = useRef<HTMLSpanElement | null>(null)` — const, line 79
- `const chipRef = useRef<HTMLSpanElement | null>(null)` — const, line 80
- `const recents = useMemo(()` — const, line 84
- `const list = listRecentVaults()` — const, line 86
- `const labelFor = useMemo(()` — const, line 92
- `const counts = new Map<string, number>()` — const, line 93
- `const name = vaultName(p)` — const, line 95
- `const onDocMouseDown = (event: MouseEvent)` — const, line 104
- `const switchTo = (path: string)` — const, line 111
- `const addNew = async ()` — const, line 116
- `const selected = await openDialog(` — const, line 118
- `function SettingsChip(` — function, line 190
- `const NAV_BADGE_STYLE: CSSProperties =` — const, line 220
- `const count = badges?.[tab.id] ?? 0` — const, line 280
- `const SPINNER_FRAMES = "⣾⣽⣻⢿⡿⣟⣯⣷"` — const, line 380
- `function Spinner()` — function, line 382
- `const id = setInterval(()` — const, line 385

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] — import-or-re-export: `EmptyPlaceholder`, `NavBadgeCounts`, `TerminalFrame`, `TopTab`; references `EmptyPlaceholder`, `NavBadgeCounts`, `TerminalFrame`, `TopTab`
- [[Reference/Desktop/TypeScript/app/keymap|src/app/keymap.ts]] — import-or-re-export: `TopTab`, `navTabs`; references `TopTab`, `navTabs`
- [[Reference/Desktop/TypeScript/app/shell|src/app/shell.ts]] — import-or-re-export: `TopTab`; references `TopTab`
- [[Reference/Desktop/TypeScript/components/CommandPalette|src/components/CommandPalette.tsx]] — import-or-re-export: `Pill`, `TopTab`, `navTabs`; references `Pill`, `TopTab`, `navTabs`
- [[Reference/Desktop/TypeScript/components/DiagnosisCard|src/components/DiagnosisCard.tsx]] — import-or-re-export: `Pill`; references `Pill`
- [[Reference/Desktop/TypeScript/components/DialogueProbe|src/components/DialogueProbe.tsx]] — import-or-re-export: `Card`, `Pill`, `SectionHeader`; references `Card`, `Pill`, `SectionHeader`
- [[Reference/Desktop/TypeScript/components/FacetInspector|src/components/FacetInspector.tsx]] — import-or-re-export: `EntityLink`; references `EntityLink`
- [[Reference/Desktop/TypeScript/components/NewVaultWizard|src/components/NewVaultWizard.tsx]] — import-or-re-export: `TopTab`; references `TopTab`
- [[Reference/Desktop/TypeScript/components/ProbeBlockResult|src/components/ProbeBlockResult.tsx]] — import-or-re-export: `Pill`; references `Pill`
- [[Reference/Desktop/TypeScript/components/RepairAffordances|src/components/RepairAffordances.tsx]] — import-or-re-export: `Pill`; references `Pill`
- [[Reference/Desktop/TypeScript/screens/CalibrationScreen|src/screens/CalibrationScreen.tsx]] — import-or-re-export: `Card`, `Pill`, `SectionHeader`; references `Card`, `Pill`, `SectionHeader`
- [[Reference/Desktop/TypeScript/screens/DiagnosticReviewScreen|src/screens/DiagnosticReviewScreen.tsx]] — import-or-re-export: `Card`, `SectionHeader`; references `Card`, `SectionHeader`
- [[Reference/Desktop/TypeScript/screens/ExamScreen|src/screens/ExamScreen.tsx]] — import-or-re-export: `Card`, `SectionHeader`; references `Card`, `SectionHeader`
- [[Reference/Desktop/TypeScript/screens/FeedbackScreen|src/screens/FeedbackScreen.tsx]] — import-or-re-export: `EntityLink`, `KeyBar`, `Pill`; references `EntityLink`, `KeyBar`, `Pill`
- [[Reference/Desktop/TypeScript/screens/GraphScreen|src/screens/GraphScreen.tsx]] — import-or-re-export: `EntityLink`; references `EntityLink`
- [[Reference/Desktop/TypeScript/screens/KnowledgeMapScreen|src/screens/KnowledgeMapScreen.tsx]] — import-or-re-export: `EntityLink`; references `EntityLink`
- [[Reference/Desktop/TypeScript/screens/PracticeScreen|src/screens/PracticeScreen.tsx]] — import-or-re-export: `Card`, `EntityLink`, `KeyBar`, `Pill`, `SectionHeader`; references `Card`, `EntityLink`, `KeyBar`, `Pill`, `SectionHeader`
- [[Reference/Desktop/TypeScript/screens/ProposalsScreen|src/screens/ProposalsScreen.tsx]] — import-or-re-export: `EntityLink`; references `EntityLink`
- [[Reference/Desktop/TypeScript/screens/SettingsScreen|src/screens/SettingsScreen.tsx]] — import-or-re-export: `SectionHeader`; references `SectionHeader`
- [[Reference/Desktop/TypeScript/screens/StartScreen|src/screens/StartScreen.tsx]] — import-or-re-export: `EmptyPlaceholder`, `KeyBar`, `SectionHeader`; references `EmptyPlaceholder`, `KeyBar`, `SectionHeader`
- [[Reference/Desktop/TypeScript/screens/TodayScreen|src/screens/TodayScreen.tsx]] — import-or-re-export: `EmptyPlaceholder`, `EntityLink`; references `EmptyPlaceholder`, `EntityLink`
- [[Reference/Desktop/TypeScript/screens/practice/HelpStyleSettings|src/screens/practice/HelpStyleSettings.tsx]] — import-or-re-export: `SectionHeader`; references `SectionHeader`
- [[Reference/Desktop/TypeScript/screens/reader/ReaderCueSettings|src/screens/reader/ReaderCueSettings.tsx]] — import-or-re-export: `SectionHeader`; references `SectionHeader`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/app/keyScope|src/app/keyScope.ts]] — import-or-re-export; imports `keyScope`
- [[Reference/Desktop/TypeScript/app/recentVaults|src/app/recentVaults.ts]] — import-or-re-export; imports `listRecentVaults`, `samePath`, `vaultName`, `vaultNameWithParent`
- [[Reference/Desktop/TypeScript/components/ShellNav|src/components/ShellNav.tsx]] — import-or-re-export; imports `SimpleNav`, `SimpleNavProps`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `@tauri-apps/api/window`, `@tauri-apps/plugin-dialog`, `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/reader/intentBoxInShell.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/reader/intentBoxInShell.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/components/ShellNav.test.tsx](../../../../../../apps/learnloop-tauri/src/components/ShellNav.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/components/ui.tsx](../../../../../../apps/learnloop-tauri/src/components/ui.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
