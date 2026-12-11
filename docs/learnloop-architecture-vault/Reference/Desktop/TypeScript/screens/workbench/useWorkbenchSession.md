---
title: "Desktop module · src/screens/workbench/useWorkbenchSession.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.workbench.useWorkbenchSession"
language: "TypeScript"
area: "TypeScript/screens/workbench"
source_path: "apps/learnloop-tauri/src/screens/workbench/useWorkbenchSession.ts"
source_paths:
  - "apps/learnloop-tauri/src/screens/workbench/useWorkbenchSession.ts"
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

# `src/screens/workbench/useWorkbenchSession.ts`

Area: [[Reference/Desktop/TypeScript/screens/workbench/_area|TypeScript/screens/workbench]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `EDIT_DEBOUNCE_MS`, `leaveHeldNote`, `leftUnsavedNote`, `notSavedError` and related exports within the desktop's TypeScript/screens/workbench ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/workbench/useWorkbenchSession.ts](../../../../../../../apps/learnloop-tauri/src/screens/workbench/useWorkbenchSession.ts) |
| Source lines | 697 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/workbench/_area|TypeScript/screens/workbench]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/PracticeScreen|src/screens/PracticeScreen.tsx]] → [[Reference/Desktop/TypeScript/screens/workbench/Workbench|src/screens/workbench/Workbench.tsx]] → [[Reference/Desktop/TypeScript/screens/workbench/useWorkbenchSession|src/screens/workbench/useWorkbenchSession.ts]]

## Public API

- `export const EDIT_DEBOUNCE_MS = 600` — const, line 57
- `export function leaveHeldNote(reason: string | null): string` — function, line 78
- `export function leftUnsavedNote(reason: string | null): string` — function, line 83
- `export function notSavedError(reason: string | null, action: string):` — function, line 90
- `export interface WorkbenchSessionControls` — interface, line 99
- `export function useWorkbenchSession( initial: WorkbenchSessionDto, options:` — function, line 145

## Internal implementation anchors

- `type LocalStep, type SaveStatus, } from "./stepModel"` — type, line 52
- `type SaveStatus, } from "./stepModel"` — type, line 53
- `const RETRY_DELAYS_MS = [1000, 2000, 4000, 8000]` — const, line 58
- `const RETRIES_AFTER_CLOSE = 5` — const, line 60
- `const PERMANENT = new Set(["validation_error", "not_found", "not_open", "already_submitted", "workbench_disabled", "no_book"])` — const, line 62
- `const BOOK_KEY = "\u0000book"` — const, line 64
- `type StepOpKind = "add" | "edit" | "delete" | "restore"` — type, line 66
- `type StepOp =` — type, line 67
- `type BookOp =` — type, line 68
- `type Op = StepOp | BookOp` — type, line 69
- `function newKey(): string` — function, line 71
- `const readOnly = options.readOnly ?? false` — const, line 149
- `const local = fromServer(initial.steps.filter((step)` — const, line 153
- `const sessionRef = useRef(session)` — const, line 162
- `const stepsRef = useRef(steps)` — const, line 163
- `const queue = useRef<Op[]>([])` — const, line 164
- `const running = useRef(false)` — const, line 165
- `const retryTimer = useRef<ReturnType<typeof setTimeout> | null>(null)` — const, line 166
- `const failures = useRef(0)` — const, line 167
- `const closed = useRef(false)` — const, line 168
- `const lifeSeq = useRef(0)` — const, line 173
- `const live = useRef<number | null>(null)` — const, line 174
- `const liveNow = ()` — const, line 176
- `const stillLive = (sentIn: number | null)` — const, line 178
- `const frozenRef = useRef(false)` — const, line 179
- `const leavingRef = useRef(false)` — const, line 181
- `const paused = ()` — const, line 183
- `const rejected = useRef(new Map<string, string>())` — const, line 185
- `const editTimers = useRef(new Map<string, ReturnType<typeof setTimeout>>())` — const, line 186
- `const waiters = useRef<Array<(ok: boolean)` — const, line 187
- `const onSessionRef = useRef(options.onSession)` — const, line 188
- `const onErrorRef = useRef(options.onError)` — const, line 190
- `const commitSteps = useCallback((next: LocalStep[])` — const, line 193
- `const commitSession = useCallback((next: WorkbenchSessionDto, notify = true)` — const, line 197
- `const firstRejection = useCallback(()` — const, line 204
- `const settleWaiters = useCallback((ok: boolean)` — const, line 206
- `const pending = waiters.current` — const, line 207
- `const settleIdle = useCallback(()` — const, line 213
- `const reason = firstRejection()` — const, line 214
- `const stepInput = useCallback((op: StepOp): WorkbenchSaveStepInput | null` — const, line 221
- `const list = stepsRef.current` — const, line 222
- `const index = list.findIndex((step)` — const, line 223
- `const step = list[index]` — const, line 224
- `const sessionId = sessionRef.current.sessionId` — const, line 226
- `const before = list.slice(0, index).reverse().find((candidate)` — const, line 228
- `const hasUnsentWrite = useCallback((key: string)` — const, line 236
- `const nextOp = useCallback((): Op | undefined` — const, line 242
- `const stepRefused = [...rejected.current.keys()].some((key)` — const, line 243
- `const firstBook = queue.current.find((queued)` — const, line 244
- `const holdBook = stepRefused && firstBook !== undefined && !firstBook.payload && !firstBook.visible` — const, line 245
- `const dequeue = useCallback((op: Op)` — const, line 248
- `const pump = useCallback(async ()` — const, line 252
- `const op = nextOp()` — const, line 254
- `const input = stepInput(op)` — const, line 266
- `const result = await api.workbenchSetBook(op.payload!)` — const, line 278
- `const result = await api.workbenchSaveStep(op.payload!)` — const, line 289
- `const listed = op.kind === "add" ? stepsRef.current.find((step)` — const, line 295
- `const line = listed ? [...boundRef.current].find(([, key])` — const, line 296
- `const body = stepsRef.current.find((step)` — const, line 298
- `const local = stepsRef.current.find((step)` — const, line 307
- `const code = getCommandError(error)?.code ?? ""` — const, line 317
- `const delay = RETRY_DELAYS_MS[Math.min(failures.current, RETRY_DELAYS_MS.length - 1)]` — const, line 330
- `const enqueue = useCallback((op: Op)` — const, line 339
- `const queueEdit = useCallback((key: string)` — const, line 346
- `const step = stepsRef.current.find((candidate)` — const, line 347
- `const addQueued = queue.current.some((queued)` — const, line 349
- `const flushEdits = useCallback(()` — const, line 354
- `const setBody = useCallback((key: string, body: string)` — const, line 362
- `const timers = editTimers.current` — const, line 366
- `const existing = timers.get(key)` — const, line 367
- `const addStep = useCallback((afterKey: string | null, kind: WorkbenchStepKind = "step")` — const, line 375
- `const key = newKey()` — const, line 376
- `let list = stepsRef.current` — let, line 378
- `const unwritten = (step: LocalStep)` — const, line 381
- `const boundRef = useRef<ReadonlyMap<string, string>>(new Map())` — const, line 395
- `const bindLine = useCallback((lineId: string, body: string)` — const, line 397
- `const key = boundRef.current.get(lineId)` — const, line 399
- `const step = stepsRef.current.find((candidate)` — const, line 401
- `const added = newKey()` — const, line 405
- `let list = stepsRef.current` — let, line 407
- `const unwritten = (step: LocalStep)` — const, line 408
- `const deleteStep = useCallback((key: string)` — const, line 419
- `const step = stepsRef.current.find((candidate)` — const, line 421
- `const timer = editTimers.current.get(key)` — const, line 423
- `const saved = step.serverId !== null || queue.current.some((queued)` — const, line 428
- `const undoDelete = useCallback((key: string)` — const, line 441
- `const drained = useCallback(()` — const, line 447
- `const persist = useCallback(async (action: string)` — const, line 455
- `const setBook = useCallback(async (visible: boolean)` — const, line 460
- `const leaveHeld = useRef(false)` — const, line 479
- `const departure = useRef<Promise<` — const, line 480
- `const leave = useCallback(()` — const, line 481
- `const startPause = ()` — const, line 484
- `const endPause = ()` — const, line 488
- `const check = async (): Promise<` — const, line 494
- `const reason = firstRejection()` — const, line 497
- `const run = async ()` — const, line 505
- `const first = await check()` — const, line 515
- `const last = first.note === null ? await check() : first` — const, line 526
- `const pending = run().finally(()` — const, line 534
- `const abandon = useCallback(async ()` — const, line 541
- `const sentIn = liveNow()` — const, line 545
- `const result = await api.workbenchAbandon(` — const, line 546
- `const reopen = useCallback(async ()` — const, line 556
- `const sentIn = liveNow()` — const, line 558
- `const result = await api.workbenchReopen(` — const, line 559
- `const retryImport = useCallback(async ()` — const, line 566
- `const sentIn = liveNow()` — const, line 568
- `const result = await api.workbenchRetryImport(` — const, line 569
- `const bind = useCallback(async (practiceItemId: string)` — const, line 576
- `const sentIn = liveNow()` — const, line 578
- `const result = await api.workbenchBind(` — const, line 579
- `const submit = useCallback(async (input: Omit<WorkbenchSubmitInput, "sessionId">)` — const, line 586
- `const sentIn = liveNow()` — const, line 588
- `const result = await api.workbenchSubmit(` — const, line 589
- `const flushForTransition = useCallback(async ()` — const, line 597
- `const flushForClose = useCallback(async ()` — const, line 617
- `const reportError = useCallback((message: string)` — const, line 621
- `const waiting = !readOnly && session.status !== "submitted" && session.importStatus === "pending" && !session.parts` — const, line 625
- `const windowPaused = useWindowPaused()` — const, line 627
- `const timer = setInterval(()` — const, line 630
- `const sentIn = liveNow()` — const, line 631
- `const next = result.session` — const, line 638
- `const current = sessionRef.current` — const, line 639
- `const applyRecord = useCallback((next: WorkbenchRecordDto)` — const, line 676
- `const applyServer = useCallback((next: WorkbenchSessionDto)` — const, line 678
- `const current = sessionRef.current` — const, line 679

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/workbench/Workbench|src/screens/workbench/Workbench.tsx]] — import-or-re-export: `useWorkbenchSession`; references `useWorkbenchSession`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `WorkbenchRecordDto`, `WorkbenchSaveStepInput`, `WorkbenchSessionDto`, `WorkbenchStepKind`, `WorkbenchSubmitDto`, `WorkbenchSubmitInput`
- [[Reference/Desktop/TypeScript/app/dailyPlan|src/app/dailyPlan.ts]] — import-or-re-export; imports `rereadPlanAfterWorkbenchClosed`
- [[Reference/Desktop/TypeScript/app/useCloseWithFlush|src/app/useCloseWithFlush.ts]] — import-or-re-export; imports `useCloseWithFlush`
- [[Reference/Desktop/TypeScript/app/vaultTransition|src/app/vaultTransition.ts]] — import-or-re-export; imports `registerVaultDraft`
- [[Reference/Desktop/TypeScript/errors|src/errors.ts]] — import-or-re-export; imports `errorMessage`, `getCommandError`
- [[Reference/Desktop/TypeScript/screens/desks/lifecycle|src/screens/desks/lifecycle.tsx]] — import-or-re-export; imports `useWindowPaused`
- [[Reference/Desktop/TypeScript/screens/reader/ModelActionState|src/screens/reader/ModelActionState.tsx]] — import-or-re-export; imports `phaseForError`
- [[Reference/Desktop/TypeScript/screens/workbench/stepModel|src/screens/workbench/stepModel.ts]] — import-or-re-export; imports `LocalStep`, `SaveStatus`, `deleteLocal`, `fromServer`, `insertAfter`, `restoreLocal`, `updateLocal`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/workbench/handwritten.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/workbench/handwritten.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/workbench/Workbench.test.tsx](../../../../../../../apps/learnloop-tauri/src/screens/workbench/Workbench.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/workbench/useWorkbenchSession.ts](../../../../../../../apps/learnloop-tauri/src/screens/workbench/useWorkbenchSession.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
