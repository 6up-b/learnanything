---
title: "Desktop module · src/components/CommandPalette.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.components.CommandPalette"
language: "TypeScript"
area: "TypeScript/components"
source_path: "apps/learnloop-tauri/src/components/CommandPalette.tsx"
source_paths:
  - "apps/learnloop-tauri/src/components/CommandPalette.tsx"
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

# `src/components/CommandPalette.tsx`

Area: [[Reference/Desktop/TypeScript/components/_area|TypeScript/components]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides the reusable `CommandPalette` interaction surface used by one or more desktop workflows.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/components/CommandPalette.tsx](../../../../../../apps/learnloop-tauri/src/components/CommandPalette.tsx) |
| Source lines | 1407 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/components/_area|TypeScript/components]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/components/CommandPalette|src/components/CommandPalette.tsx]]

## Public API

- `export interface PaletteCommand` — interface, line 30
- `export function matchPlainCommands(commands: PaletteCommand[], query: string): PaletteCommand[]` — function, line 43
- `export function CommandPalette(props: Parameters<typeof SimpleCommandPalette>[0])` — function, line 1123

## Internal implementation anchors

- `const words = query.toLowerCase().split(/\s+/).filter(Boolean)` — const, line 44
- `const haystack = [command.label, command.hint ?? "", ...(command.keywords ?? [])].join(" ").toLowerCase()` — const, line 47
- `const SHELL_PREFIX = /^\s*>\s*/` — const, line 54
- `const HISTORY_KEY = "learnloop.commandHistory"` — const, line 56
- `type OutputRow = |` — type, line 59
- `type ArgKind = "practice_item" | "concept" | "goal" | "any" | "subject" | "tab" | "url" | "path"` — type, line 77
- `interface ArgSpec` — interface, line 78
- `interface GrammarSpec` — interface, line 82
- `const GRAMMAR: Record<string, GrammarSpec> =` — const, line 88
- `const CLI_DELEGATED_COMMANDS = new Set([ "propose", "proposals", "accept", "reject", "edit-proposal-item", "ingest", "add-subject", "add-note", "generate-practice", "kill-codex", "populate-goal", "generate-diagnostics", "observation-templates", "register-obse…` — const, line 126
- `interface CmdCtx` — interface, line 148
- `type Flags = Record<string, string | true>` — type, line 160
- `async function runCommand(name: string, args: string[], flags: Flags, ctx: CmdCtx, argv: string[]): Promise<OutputRow[]>` — function, line 162
- `const tab = findTab(args[0])` — const, line 180
- `async function runCli(argv: string[]): Promise<OutputRow[]>` — function, line 245
- `const result = await api.runCliCommand(argv)` — const, line 246
- `function cliResultRows(result: CliCommandResult): OutputRow[]` — function, line 250
- `const rows: OutputRow[] = []` — const, line 251
- `function splitOutput(value: string): string[]` — function, line 267
- `async function runReview(_args: string[], flags: Flags, ctx: CmdCtx): Promise<OutputRow[]>` — function, line 271
- `const energy = typeof flags["--energy"] === "string" ? (flags["--energy"] as string) : null` — const, line 272
- `let minutes: number | null = null` — let, line 276
- `const parsed = Number(flags["--minutes"])` — const, line 278
- `const queue = await api.getTodayQueue(` — const, line 282
- `const rows: OutputRow[] = [` — const, line 290
- `async function runCalibrate(args: string[], flags: Flags, ctx: CmdCtx): Promise<OutputRow[]>` — function, line 311
- `let minutes: number | null = null` — let, line 315
- `const parsed = Number(flags["--minutes"])` — const, line 317
- `const progress = await api.startCalibrationSession(` — const, line 321
- `async function runWhy(args: string[]): Promise<OutputRow[]>` — function, line 336
- `const explanation = await api.explainPracticeItem(args[0])` — const, line 338
- `const c = explanation.components` — const, line 339
- `const rows: OutputRow[] = [` — const, line 340
- `const followupContribution = (c.interventionFollowup ?? 0) + (c.negativeSurpriseFollowup ?? 0)` — const, line 348
- `async function runShow(args: string[], ctx: CmdCtx, argv: string[]): Promise<OutputRow[]>` — function, line 363
- `const entity = await api.inspectEntity(args[0])` — const, line 365
- `async function runDoctor(): Promise<OutputRow[]>` — function, line 374
- `const health = await api.getRuntimeHealth()` — const, line 375
- `const checks: Array<` — const, line 376
- `const rows: OutputRow[] = [` — const, line 389
- `interface Completion` — interface, line 401
- `function tokenize(line: string, cursor: number)` — function, line 408
- `const left = line.slice(0, cursor)` — const, line 409
- `const leftTokens = left.split(/\s+/)` — const, line 410
- `const all = line.trim() === "" ? [] : line.trim().split(/\s+/)` — const, line 411
- `interface Candidates` — interface, line 420
- `function candidatesFor(kind: ArgKind | undefined, c: Candidates): string[]` — function, line 428
- `function computeCompletions(line: string, cursor: number, cands: Candidates): Completion[]` — function, line 447
- `const tok = tokenize(line, cursor)` — const, line 448
- `const prefix = tok.endsWithSpace ? "" : tok.activePrefix` — const, line 449
- `const spec = GRAMMAR[tok.all[0]]` — const, line 458
- `const positional: string[] = []` — const, line 469
- `let pendingFlag: string | null = null` — let, line 470
- `const token = tok.all[i]` — const, line 472
- `const before = tok.all.slice(0, tok.activeIndex)` — const, line 485
- `const lastBefore = before[before.length - 1]` — const, line 486
- `const posIndex = tok.endsWithSpace ? positional.length : positional.length - 1` — const, line 494
- `const argSpec = spec.args[posIndex] ?? spec.args[spec.args.length - 1]` — const, line 495
- `const pool = candidatesFor(argSpec.kind, cands)` — const, line 498
- `const exact = pool.filter((id)` — const, line 499
- `const sub = pool.filter((id)` — const, line 500
- `function parse(line: string):` — function, line 509
- `const tokenized = shellTokenize(line)` — const, line 510
- `let tokens = tokenized.tokens` — let, line 512
- `const name = tokens[0].startsWith("-") ? "__cli__" : tokens[0]` — const, line 518
- `const positional: string[] = []` — const, line 519
- `const flags: Flags =` — const, line 520
- `const token = tokens[i]` — const, line 522
- `const next = tokens[i + 1]` — const, line 524
- `function shellTokenize(line: string):` — function, line 538
- `const tokens: string[] = []` — const, line 539
- `let current = ""` — let, line 540
- `let quote: "'" | '"' | null = null` — let, line 541
- `let escaping = false` — let, line 542
- `let tokenStarted = false` — let, line 543
- `function findTab(value: string | undefined): TopTab | null` — function, line 589
- `const lowered = value.toLowerCase()` — const, line 591
- `function KindBadge(` — function, line 596
- `const map: Record<string,` — const, line 597
- `const m = map[kind] ??` — const, line 607
- `function modeTone(mode: string): string` — function, line 612
- `function OutputRowView(` — function, line 619
- `const mark = row.status === "ok" ? "✓" : row.status === "warn" ? "⚠" : "✗"` — const, line 670
- `function SimpleCommandPalette(` — function, line 702
- `const inputRef = useRef<HTMLInputElement>(null)` — const, line 746
- `const scrollRef = useRef<HTMLDivElement>(null)` — const, line 747
- `const subjectsKey = useMemo(()` — const, line 749
- `const cands = useMemo<Candidates>( ()` — const, line 750
- `const simple = shell === "simple"` — const, line 754
- `const shellMatch = simple ? SHELL_PREFIX.exec(line) : null` — const, line 757
- `const cliMode = !simple || shellMatch !== null` — const, line 758
- `const offset = shellMatch ? shellMatch[0].length : 0` — const, line 759
- `const cliLine = offset ? line.slice(offset) : line` — const, line 760
- `const cliCursor = Math.max(0, cursor - offset)` — const, line 761
- `const completions = useMemo( ()` — const, line 762
- `const plainMatches = useMemo( ()` — const, line 766
- `const helpCommands = useMemo(()` — const, line 771
- `let cancelled = false` — let, line 796
- `function applyCompletion(index: number)` — function, line 825
- `const sel = completions[index]` — const, line 826
- `const tok = tokenize(cliLine, cliCursor)` — const, line 828
- `const tokStart = cliCursor - tok.activePrefix.length` — const, line 829
- `const prefix = line.slice(0, offset)` — const, line 830
- `const before = cliLine.slice(0, tokStart)` — const, line 831
- `const after = cliLine.slice(cliCursor)` — const, line 832
- `const trail = after.startsWith(" ") ? "" : " "` — const, line 833
- `const newLine = `$` — const, line 834
- `const newCursor = (prefix + before + sel.completion + trail).length` — const, line 835
- `function runPlain(index: number)` — function, line 844
- `const command = plainMatches[index]` — const, line 845
- `async function execute()` — function, line 854
- `const raw = cliLine.trim()` — const, line 859
- `const parsed = parse(raw)` — const, line 861
- `const nextHistory = [raw, ...history.filter((entry)` — const, line 862
- `const ctx: CmdCtx =` — const, line 882
- `const out = await runCommand(parsed.name as string, parsed.positional, parsed.flags, ctx, parsed.argv)` — const, line 893
- `const message = (error as Error).message ?? String(error)` — const, line 896
- `function onInputKey(event: React.KeyboardEvent<HTMLInputElement>)` — function, line 904
- `const next = Math.max(-1, histIdx - 1)` — const, line 945
- `const value = next === -1 ? (simple ? "> " : "") : `$` — const, line 947
- `const next = Math.min(history.length - 1, histIdx + 1)` — const, line 956
- `const value = `$` — const, line 958
- `const scrollback = ( <div className="cli-scrollback" ref=` — const, line 973
- `const completionList = completions.length > 0 ? ( <div className="cli-completions">` — const, line 987
- `const input = ( <input ref=` — const, line 1008
- `const matchCount = completions.length > 0 ? ( <span className="cli-faint cli-match-count">` — const, line 1025
- `const query = line.trim()` — const, line 1034
- `function ClassicCommandPalette(` — function, line 1130
- `const inputRef = useRef<HTMLInputElement>(null)` — const, line 1168
- `const scrollRef = useRef<HTMLDivElement>(null)` — const, line 1169
- `const subjectsKey = useMemo(()` — const, line 1171
- `const cands = useMemo<Candidates>( ()` — const, line 1172
- `const completions = useMemo(()` — const, line 1176
- `const helpCommands = useMemo(()` — const, line 1178
- `let cancelled = false` — let, line 1190
- `function applyCompletion(index: number)` — function, line 1219
- `const sel = completions[index]` — const, line 1220
- `const tok = tokenize(line, cursor)` — const, line 1222
- `const tokStart = cursor - tok.activePrefix.length` — const, line 1223
- `const before = line.slice(0, tokStart)` — const, line 1224
- `const after = line.slice(cursor)` — const, line 1225
- `const trail = after.startsWith(" ") ? "" : " "` — const, line 1226
- `const newLine = `$` — const, line 1227
- `const newCursor = (before + sel.completion + trail).length` — const, line 1228
- `async function execute()` — function, line 1237
- `const raw = line.trim()` — const, line 1238
- `const parsed = parse(raw)` — const, line 1240
- `const nextHistory = [raw, ...history.filter((entry)` — const, line 1241
- `const ctx: CmdCtx =` — const, line 1259
- `const out = await runCommand(parsed.name as string, parsed.positional, parsed.flags, ctx, parsed.argv)` — const, line 1270
- `const message = (error as Error).message ?? String(error)` — const, line 1273
- `function onInputKey(event: React.KeyboardEvent<HTMLInputElement>)` — function, line 1281
- `const next = Math.max(-1, histIdx - 1)` — const, line 1300
- `const value = next === -1 ? "" : history[next] ?? ""` — const, line 1302
- `const next = Math.min(history.length - 1, histIdx + 1)` — const, line 1311
- `const value = history[next] ?? ""` — const, line 1313
- `function readHistory(): string[]` — function, line 1400
- `const parsed = JSON.parse(localStorage.getItem(HISTORY_KEY) ?? "[]")` — const, line 1402

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] — import-or-re-export: `CommandPalette`, `PaletteCommand`; references `CommandPalette`, `PaletteCommand`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `CliCommandResult`, `SessionSnapshot`
- [[Reference/Desktop/TypeScript/app/shell|src/app/shell.ts]] — import-or-re-export; imports `ShellMode`
- [[Reference/Desktop/TypeScript/components/ui|src/components/ui.tsx]] — import-or-re-export; imports `Pill`, `TopTab`, `navTabs`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/components/CommandPalette.shell.test.tsx](../../../../../../apps/learnloop-tauri/src/components/CommandPalette.shell.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/components/CommandPalette.tsx](../../../../../../apps/learnloop-tauri/src/components/CommandPalette.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
