---
title: "learnloop.daily_plan.adherence.pause_days"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/daily_plan/adherence/pause_days.py"
source_paths:
  - "src/learnloop/daily_plan/adherence/pause_days.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.daily_plan.adherence"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.daily_plan.adherence.pause_days module"
  - "src/learnloop/daily_plan/adherence/pause_days.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-daily-plan-adherence"
---

# `learnloop.daily_plan.adherence.pause_days`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.daily_plan.adherence.pause_days` exists within [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] to own the behavior summarized by its module contract: Explicit Pause / Rest Days and humane streak computation (WB3 DA4).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/daily_plan/adherence/pause_days.py](../../../../../../../src/learnloop/daily_plan/adherence/pause_days.py) |
| Source lines | 259 |
| Owning package | [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `set_pause_day(connection: sqlite3.Connection, day: date | datetime | str, *, action: str='pause', reason: str='rest', note: str | None=None, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/daily_plan/adherence/pause_days.py), line 44) — Append a ``pause`` or ``cancel`` event for ``day`` onto ``adherence_pause_days``.
- `active_pause_days(connection: sqlite3.Connection, *, start_day: date | datetime | str | None=None, end_day: date | datetime | str | None=None) -> dict[str, dict[str, Any]]` ([source](../../../../../../../src/learnloop/daily_plan/adherence/pause_days.py), line 79) — Replay append-only pause events and return currently paused days keyed by ``YYYY-MM-DD``.
- `active_activity_days(connection: sqlite3.Connection) -> set[str]` ([source](../../../../../../../src/learnloop/daily_plan/adherence/pause_days.py), line 118) — Return distinct ``YYYY-MM-DD`` days with real learner activity (attempts, sessions, or pad writes).
- `compute_humane_streak(connection: sqlite3.Connection, today: date | datetime | str, *, fresh_start_gap_days: int=DEFAULT_FRESH_START_GAP_DAYS) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/daily_plan/adherence/pause_days.py), line 146) — Compute the humane daily streak, 14-day rolling rhythm, and Fresh-Start flag.

### Module constants

- `PAUSE_ACTIONS` ([src/learnloop/daily_plan/adherence/pause_days.py](../../../../../../../src/learnloop/daily_plan/adherence/pause_days.py), line 18)
- `PAUSE_REASONS` ([src/learnloop/daily_plan/adherence/pause_days.py](../../../../../../../src/learnloop/daily_plan/adherence/pause_days.py), line 19)
- `DEFAULT_FRESH_START_GAP_DAYS` ([src/learnloop/daily_plan/adherence/pause_days.py](../../../../../../../src/learnloop/daily_plan/adherence/pause_days.py), line 20)
- `RHYTHM_DAYS` ([src/learnloop/daily_plan/adherence/pause_days.py](../../../../../../../src/learnloop/daily_plan/adherence/pause_days.py), line 21)

### Explicit exports

`__all__` declares:

- `DEFAULT_FRESH_START_GAP_DAYS`
- `PAUSE_ACTIONS`
- `PAUSE_REASONS`
- `RHYTHM_DAYS`
- `active_activity_days`
- `active_pause_days`
- `compute_humane_streak`
- `set_pause_day`

## Internal implementation anchors

- `_coerce_day(value: date | datetime | str) -> date` ([source](../../../../../../../src/learnloop/daily_plan/adherence/pause_days.py), line 24)
- `_table_exists(connection: sqlite3.Connection, table: str) -> bool` ([source](../../../../../../../src/learnloop/daily_plan/adherence/pause_days.py), line 36)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/adherence/__init__|learnloop.daily_plan.adherence]] — imports `DEFAULT_FRESH_START_GAP_DAYS`, `PAUSE_ACTIONS`, `PAUSE_REASONS`, `RHYTHM_DAYS`, `active_activity_days`, `active_pause_days`, `compute_humane_streak`, `set_pause_day`
- [[Reference/Modules/learnloop/daily_plan/adherence/ignition|learnloop.daily_plan.adherence.ignition]] — imports `active_activity_days`, `compute_humane_streak`; statically calls `active_activity_days`, `compute_humane_streak`
- [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]] — imports `compute_humane_streak`, `set_pause_day`; statically calls `compute_humane_streak`, `set_pause_day`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`

### Platform and third-party dependencies

- Standard library: `__future__`, `datetime`, `sqlite3`, `typing`, `uuid`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/adherence/__init__|learnloop.daily_plan.adherence]], [[Reference/Modules/learnloop/daily_plan/adherence/ignition|learnloop.daily_plan.adherence.ignition]], [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_adherence_and_practice.py](../../../../../../../tests/test_wb3_adherence_and_practice.py) — direct import
  - `test_fresh_start_triggers_strictly_after_two_unpaused_gap_days`
  - `test_pause_days_preserve_streak_honestly_and_cancel_replays`

## Modification guidance

- Make changes here when the responsibility remains pause days within learnloop.daily_plan.adherence; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/daily_plan/adherence/pause_days.py](../../../../../../../src/learnloop/daily_plan/adherence/pause_days.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
