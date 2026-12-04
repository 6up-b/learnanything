---
title: "Desktop module · src/screens/today/useAdherenceSurface.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.today.useAdherenceSurface"
language: "TypeScript"
area: "TypeScript/screens/today"
source_path: "apps/learnloop-tauri/src/screens/today/useAdherenceSurface.ts"
source_paths:
  - "apps/learnloop-tauri/src/screens/today/useAdherenceSurface.ts"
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

# `src/screens/today/useAdherenceSurface.ts`

Area: [[Reference/Desktop/TypeScript/screens/today/_area|TypeScript/screens/today]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `AdherenceLaunchSurface`, `PracticeDeferralResult`, `parseHumaneStreak`, `parseLaunchSurface` and related exports within the desktop's TypeScript/screens/today ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/today/useAdherenceSurface.ts](../../../../../../../apps/learnloop-tauri/src/screens/today/useAdherenceSurface.ts) |
| Source lines | 461 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/today/_area|TypeScript/screens/today]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/FeedbackScreen|src/screens/FeedbackScreen.tsx]] → [[Reference/Desktop/TypeScript/screens/today/useAdherenceSurface|src/screens/today/useAdherenceSurface.ts]]

## Public API

- `export interface AdherenceLaunchSurface` — interface, line 19
- `export interface PracticeDeferralResult` — interface, line 33
- `export function parseHumaneStreak(raw: unknown): HumaneStreakData | null` — function, line 122
- `export function parseLaunchSurface(raw: unknown): AdherenceLaunchSurface | null` — function, line 217
- `export function parseWrapUpSummary(raw: unknown): WrapUpSummaryData | null` — function, line 243
- `export function parseDeferralResult(raw: unknown): PracticeDeferralResult` — function, line 284
- `export function parseReturnBridge(raw: unknown): ReturnBridgeInfo | null` — function, line 296
- `export function parseMotivationAnchor(raw: unknown): MotivationAnchorData | null` — function, line 311
- `export function useAdherenceSurface(` — function, line 330

## Internal implementation anchors

- `type AnyRecord = Record<string, unknown>` — type, line 41
- `function asRecord(value: unknown): AnyRecord | null` — function, line 43
- `function pick<T = unknown>(obj: AnyRecord, camel: string, snake?: string): T | undefined` — function, line 47
- `function asString(value: unknown): string | null` — function, line 53
- `function asNumber(value: unknown, fallback = 0): number` — function, line 57
- `function asNullableNumber(value: unknown): number | null` — function, line 61
- `function asBool(value: unknown, fallback = false): boolean` — function, line 65
- `function parseRingMetric(raw: unknown, fallbackLabel: string): RingMetric | null` — function, line 69
- `const obj = asRecord(raw)` — const, line 70
- `function parseRings(raw: unknown): DailyRingsData | null` — function, line 81
- `const obj = asRecord(raw)` — const, line 82
- `const nested = asRecord(obj.rings)` — const, line 84
- `const showUp = parseRingMetric(pick(nested, "showUp", "show_up"), "Show Up")` — const, line 86
- `const activeRecall = parseRingMetric(pick(nested, "activeRecall", "active_recall"), "Active Recall")` — const, line 87
- `const readingSynthesis = parseRingMetric( pick(nested, "readingSynthesis", "reading_synthesis"), "Reading & Synthesis" )` — const, line 88
- `function parseRhythmDots(raw: unknown): RhythmDot[]` — function, line 100
- `const dots: RhythmDot[] = []` — const, line 102
- `const obj = asRecord(entry)` — const, line 104
- `const day = asString(obj.day)` — const, line 106
- `const status = asString(obj.status)` — const, line 107
- `const normalizedStatus: RhythmDot["status"] = status === "active" || status === "paused" || status === "missed" || status === "today_open" ? status : "missed"` — const, line 109
- `const obj = asRecord(raw)` — const, line 123
- `const today = asString(obj.today)` — const, line 125
- `function parseDirection(raw: unknown): "up" | "down" | "steady" | "insufficient_data"` — function, line 140
- `function parseTrends28d(raw: unknown): Trends28dData | null` — function, line 146
- `const obj = asRecord(raw)` — const, line 147
- `const fluency = asRecord(pick(obj, "coldCheckFluency", "cold_check_fluency"))` — const, line 149
- `const rhythm = asRecord(pick(obj, "practiceRhythm", "practice_rhythm"))` — const, line 150
- `function parseIgnitionStep(raw: unknown): IgnitionStepData | null` — function, line 170
- `const obj = asRecord(raw)` — const, line 171
- `const rawKind = asString(obj.kind)` — const, line 173
- `const kind: IgnitionStepData["kind"] = rawKind === "plan_next" || rawKind === "desk_resume" || rawKind === "quick_reflection" ? rawKind : "quick_reflection"` — const, line 174
- `function parseFreshStart(raw: unknown): FreshStartData | null` — function, line 189
- `const obj = asRecord(raw)` — const, line 190
- `function parseEvergreenRevisit(raw: unknown): EvergreenRevisitData | null` — function, line 199
- `const obj = asRecord(raw)` — const, line 200
- `const excerpt = asString(obj.excerpt)` — const, line 202
- `const rawKind = asString(obj.kind)` — const, line 204
- `const obj = asRecord(raw)` — const, line 218
- `const rings = parseRings(obj.rings)` — const, line 221
- `const streak = parseHumaneStreak(obj.streak)` — const, line 222
- `const ignitionStep = parseIgnitionStep(pick(obj, "ignitionStep", "ignition_step"))` — const, line 223
- `const rawSource = asString(pick(obj, "headlineSource", "headline_source"))` — const, line 225
- `const headlineSource: AdherenceLaunchSurface["headlineSource"] = rawSource === "cliffhanger" || rawSource === "active_desk" ? rawSource : "default"` — const, line 226
- `const obj = asRecord(raw)` — const, line 244
- `const contextLine = asString(pick(obj, "contextLine", "context_line"))` — const, line 246
- `const rawReceipts = pick<unknown[]>(obj, "peakReceipts", "peak_receipts")` — const, line 248
- `const peakReceipts: PeakReceipt[] = []` — const, line 249
- `const rec = asRecord(item)` — const, line 252
- `const attemptId = asString(pick(rec, "attemptId", "attempt_id"))` — const, line 254
- `const practiceItemId = asString(pick(rec, "practiceItemId", "practice_item_id"))` — const, line 255
- `const label = asString(rec.label)` — const, line 256
- `const receiptId = asString(pick(rec, "receiptId", "receipt_id")) ?? attemptId` — const, line 258
- `const latest = asRecord(pick(obj, "latestCliffhanger", "latest_cliffhanger"))` — const, line 270
- `const latestText = latest ? asString(latest.text) : null` — const, line 271
- `const obj = asRecord(raw) ??` — const, line 285
- `const deferCountInRun = asNumber(pick(obj, "deferCountInRun", "defer_count_in_run"), 1)` — const, line 286
- `const obj = asRecord(raw)` — const, line 297
- `const bridge = asRecord(pick(obj, "returnBridge", "return_bridge")) ?? (obj.available !== undefined ? obj : null)` — const, line 299
- `const obj = asRecord(raw)` — const, line 312
- `const anchor = asRecord(obj.anchor) ?? (obj.originSummary || obj.origin_summary ? obj : null)` — const, line 315
- `const practiceItemId = asString(pick(anchor, "practiceItemId", "practice_item_id"))` — const, line 317
- `const originSummary = asString(pick(anchor, "originSummary", "origin_summary"))` — const, line 318
- `const loadSurface = useCallback(async ()` — const, line 341
- `const raw = await api.adherenceLaunchSurface(` — const, line 344
- `const parsed = parseLaunchSurface(raw)` — const, line 345
- `let cancelled = false` — let, line 358
- `const togglePauseDay = useCallback( async (day: string, action: "pause" | "cancel", reason: PauseReason)` — const, line 372
- `const raw = await api.adherenceSetPauseDay(` — const, line 377
- `const obj = asRecord(raw)` — const, line 378
- `const nextStreak = obj ? parseHumaneStreak(obj.streak) : null` — const, line 379
- `const loadWrapUp = useCallback(async (sessionId?: string | null): Promise<WrapUpSummaryData | null>` — const, line 408
- `const raw = await api.adherenceWrapUpSummary(` — const, line 411
- `const parsed = parseWrapUpSummary(raw)` — const, line 412
- `const saveCliffhanger = useCallback( async ( text: string, opts?:` — const, line 420
- `const clearWrapUp = useCallback(()` — const, line 449

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/screens/FeedbackScreen|src/screens/FeedbackScreen.tsx]] — import-or-re-export: `parseMotivationAnchor`, `parseReturnBridge`; references `parseMotivationAnchor`, `parseReturnBridge`
- [[Reference/Desktop/TypeScript/screens/PracticeScreen|src/screens/PracticeScreen.tsx]] — import-or-re-export: `PracticeDeferralResult`, `parseDeferralResult`; references `PracticeDeferralResult`, `parseDeferralResult`
- [[Reference/Desktop/TypeScript/screens/TodayScreen|src/screens/TodayScreen.tsx]] — import-or-re-export: `useAdherenceSurface`; references `useAdherenceSurface`
- [[Reference/Desktop/TypeScript/screens/today/TodayPlace|src/screens/today/TodayPlace.tsx]] — import-or-re-export: `useAdherenceSurface`; references `useAdherenceSurface`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/screens/practice/FrictionReactionChips|src/screens/practice/FrictionReactionChips.tsx]] — import-or-re-export; imports `ReturnBridgeInfo`
- [[Reference/Desktop/TypeScript/screens/practice/MotivationAnchorToggle|src/screens/practice/MotivationAnchorToggle.tsx]] — import-or-re-export; imports `MotivationAnchorData`
- [[Reference/Desktop/TypeScript/screens/today/CalmDailyRings|src/screens/today/CalmDailyRings.tsx]] — import-or-re-export; imports `DailyRingsData`, `HumaneStreakData`, `PauseReason`, `RhythmDot`, `RingMetric`, `Trends28dData`
- [[Reference/Desktop/TypeScript/screens/today/IgnitionLaunchCard|src/screens/today/IgnitionLaunchCard.tsx]] — import-or-re-export; imports `FreshStartData`, `IgnitionStepData`
- [[Reference/Desktop/TypeScript/screens/today/ZeroSighWrapUp|src/screens/today/ZeroSighWrapUp.tsx]] — import-or-re-export; imports `EvergreenRevisitData`, `PeakReceipt`, `WrapUpSummaryData`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Start a Learning Cycle#Desktop|desktop learning cycle]] — shows the user-facing session path.
- [[Concepts/Learning System#One attempt|one-attempt model]] — owns learning semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- No repository test directly names this source path or a uniquely owned export. `npm run typecheck`, `npm test` and `npm run frontend:build` are the executable frontend gates; add a focused test when changing behavior.

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/today/useAdherenceSurface.ts](../../../../../../../apps/learnloop-tauri/src/screens/today/useAdherenceSurface.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
