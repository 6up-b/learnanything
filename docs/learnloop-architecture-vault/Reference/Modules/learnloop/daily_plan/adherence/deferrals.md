---
title: "learnloop.daily_plan.adherence.deferrals"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/daily_plan/adherence/deferrals.py"
source_paths:
  - "src/learnloop/daily_plan/adherence/deferrals.py"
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
  - "learnloop.daily_plan.adherence.deferrals module"
  - "src/learnloop/daily_plan/adherence/deferrals.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-daily-plan-adherence"
---

# `learnloop.daily_plan.adherence.deferrals`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.daily_plan.adherence.deferrals` exists within [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] to own the behavior summarized by its module contract: Guilt-free "Not right now" exponential-backoff deferral valve (WB3 DA5).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/daily_plan/adherence/deferrals.py](../../../../../../../src/learnloop/daily_plan/adherence/deferrals.py) |
| Source lines | 202 |
| Owning package | [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `backoff_days_for_count(defer_count_in_run: int) -> int` ([source](../../../../../../../src/learnloop/daily_plan/adherence/deferrals.py), line 81) — Return exponential backoff duration in days: 1d -> 3d -> 7d.
- `defer_item(connection: sqlite3.Connection, practice_item_id: str, *, session_id: str | None=None, triage_resolution: str | None=None, now: datetime | str | None=None, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/daily_plan/adherence/deferrals.py), line 88) — Record a guilt-free "not right now" deferral with exponential backoff and zero FSRS mutation.
- `latest_deferral(connection: sqlite3.Connection, practice_item_id: str) -> dict[str, Any] | None` ([source](../../../../../../../src/learnloop/daily_plan/adherence/deferrals.py), line 141) — Return the latest deferral row for ``practice_item_id``, if any.
- `active_deferred_item_ids(connection: sqlite3.Connection, *, now: datetime | str | None=None, clock: Clock | None=None) -> set[str]` ([source](../../../../../../../src/learnloop/daily_plan/adherence/deferrals.py), line 165) — Return practice item IDs currently inside their guilt-free backoff window.

### Module constants

- `BACKOFF_SCHEDULE_DAYS` ([src/learnloop/daily_plan/adherence/deferrals.py](../../../../../../../src/learnloop/daily_plan/adherence/deferrals.py), line 19)
- `TRIAGE_THRESHOLD` ([src/learnloop/daily_plan/adherence/deferrals.py](../../../../../../../src/learnloop/daily_plan/adherence/deferrals.py), line 20)
- `TRIAGE_STATES` ([src/learnloop/daily_plan/adherence/deferrals.py](../../../../../../../src/learnloop/daily_plan/adherence/deferrals.py), line 21)
- `_RESOLVED_TRIAGE_STATES` ([src/learnloop/daily_plan/adherence/deferrals.py](../../../../../../../src/learnloop/daily_plan/adherence/deferrals.py), line 22)

### Explicit exports

`__all__` declares:

- `BACKOFF_SCHEDULE_DAYS`
- `TRIAGE_STATES`
- `TRIAGE_THRESHOLD`
- `active_deferred_item_ids`
- `backoff_days_for_count`
- `defer_item`
- `latest_deferral`

## Internal implementation anchors

- `_table_exists(connection: sqlite3.Connection, table: str) -> bool` ([source](../../../../../../../src/learnloop/daily_plan/adherence/deferrals.py), line 25)
- `_now_dt(now: datetime | str | None, clock: Clock | None) -> datetime` ([source](../../../../../../../src/learnloop/daily_plan/adherence/deferrals.py), line 35)
- `_last_attempt_timestamp(connection: sqlite3.Connection, practice_item_id: str) -> str | None` ([source](../../../../../../../src/learnloop/daily_plan/adherence/deferrals.py), line 45)
- `_prior_deferrals_in_run(connection: sqlite3.Connection, practice_item_id: str) -> int` ([source](../../../../../../../src/learnloop/daily_plan/adherence/deferrals.py), line 56)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/adherence/__init__|learnloop.daily_plan.adherence]] — imports `BACKOFF_SCHEDULE_DAYS`, `TRIAGE_STATES`, `TRIAGE_THRESHOLD`, `active_deferred_item_ids`, `backoff_days_for_count`, `defer_item`, `latest_deferral`
- [[Reference/Modules/learnloop/daily_plan/adherence/ignition|learnloop.daily_plan.adherence.ignition]] — imports `active_deferred_item_ids`; statically calls `active_deferred_item_ids`
- [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]] — imports `defer_item`; statically calls `defer_item`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `SystemClock`, `parse_utc`, `utc_now_iso`; calls `SystemClock`, `parse_utc`, `utc_now_iso`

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
  - `test_launch_surface_wrap_up_evergreen_and_ambient_no_debt_count`
  - `test_not_right_now_backoff_1_3_7_triage_and_zero_fsrs_mutation`

## Modification guidance

- Make changes here when the responsibility remains deferrals within learnloop.daily_plan.adherence; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/daily_plan/adherence/deferrals.py](../../../../../../../src/learnloop/daily_plan/adherence/deferrals.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
