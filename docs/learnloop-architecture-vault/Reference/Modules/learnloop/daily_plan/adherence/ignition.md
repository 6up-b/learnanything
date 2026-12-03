---
title: "learnloop.daily_plan.adherence.ignition"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/daily_plan/adherence/ignition.py"
source_paths:
  - "src/learnloop/daily_plan/adherence/ignition.py"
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
  - "learnloop.daily_plan.adherence.ignition module"
  - "src/learnloop/daily_plan/adherence/ignition.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-daily-plan-adherence"
---

# `learnloop.daily_plan.adherence.ignition`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.daily_plan.adherence.ignition` exists within [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] to own the behavior summarized by its module contract: Zero-decision System-1 launch surface & 60–90s Ignition Step (WB3 DA1, DA5).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/daily_plan/adherence/ignition.py](../../../../../../../src/learnloop/daily_plan/adherence/ignition.py) |
| Source lines | 278 |
| Owning package | [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `build_launch_surface(connection: sqlite3.Connection, config: Any, today: date | datetime | str, *, planned_recall_target: int=3) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/daily_plan/adherence/ignition.py), line 217) — Assemble the zero-decision System-1 launch card for Desktop Today and Mobile.

### Module constants

- `EVERGREEN_MIN_AGE_DAYS` ([src/learnloop/daily_plan/adherence/ignition.py](../../../../../../../src/learnloop/daily_plan/adherence/ignition.py), line 25)
- `EVERGREEN_CADENCE_ACTIVE_DAYS` ([src/learnloop/daily_plan/adherence/ignition.py](../../../../../../../src/learnloop/daily_plan/adherence/ignition.py), line 26)
- `EVERGREEN_ESTIMATED_SECONDS` ([src/learnloop/daily_plan/adherence/ignition.py](../../../../../../../src/learnloop/daily_plan/adherence/ignition.py), line 27)

### Explicit exports

`__all__` declares:

- `EVERGREEN_CADENCE_ACTIVE_DAYS`
- `EVERGREEN_ESTIMATED_SECONDS`
- `EVERGREEN_MIN_AGE_DAYS`
- `build_launch_surface`

## Internal implementation anchors

- `_coerce_day(value: date | datetime | str) -> date` ([source](../../../../../../../src/learnloop/daily_plan/adherence/ignition.py), line 30)
- `_table_exists(connection: sqlite3.Connection, table: str) -> bool` ([source](../../../../../../../src/learnloop/daily_plan/adherence/ignition.py), line 38)
- `_latest_active_desk(connection: sqlite3.Connection) -> dict[str, Any] | None` ([source](../../../../../../../src/learnloop/daily_plan/adherence/ignition.py), line 48)
- `_has_active_practice(connection: sqlite3.Connection) -> bool` ([source](../../../../../../../src/learnloop/daily_plan/adherence/ignition.py), line 66)
- `_select_ignition_step(connection: sqlite3.Connection) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/daily_plan/adherence/ignition.py), line 72) — The one 60–90s first step: the plan's own next question when there is practice, else the last desk.
- `_select_evergreen_revisit(connection: sqlite3.Connection, today_date: date) -> dict[str, Any] | None` ([source](../../../../../../../src/learnloop/daily_plan/adherence/ignition.py), line 123) — Return at most 1 periodic 90s Evergreen revisit per 3 active days for blocks >= 14 days old.
- `_event_anchor_from_config(config: Any) -> str | None` ([source](../../../../../../../src/learnloop/daily_plan/adherence/ignition.py), line 204)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/adherence/__init__|learnloop.daily_plan.adherence]] — imports `EVERGREEN_CADENCE_ACTIVE_DAYS`, `EVERGREEN_ESTIMATED_SECONDS`, `EVERGREEN_MIN_AGE_DAYS`, `build_launch_surface`
- [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]] — imports `build_launch_surface`; statically calls `build_launch_surface`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `wb3_on`; calls `wb3_on`
- [[Reference/Modules/learnloop/daily_plan/adherence/cliffhangers|learnloop.daily_plan.adherence.cliffhangers]] — imports `latest_cliffhanger`; calls `latest_cliffhanger`
- [[Reference/Modules/learnloop/daily_plan/adherence/pause_days|learnloop.daily_plan.adherence.pause_days]] — imports `active_activity_days`, `compute_humane_streak`; calls `active_activity_days`, `compute_humane_streak`
- [[Reference/Modules/learnloop/daily_plan/adherence/rings|learnloop.daily_plan.adherence.rings]] — imports `compute_28d_trends`, `compute_daily_rings`; calls `compute_28d_trends`, `compute_daily_rings`

### Platform and third-party dependencies

- Standard library: `__future__`, `datetime`, `json`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/adherence/__init__|learnloop.daily_plan.adherence]], [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_ignition_step_is_the_plans_own_next_step.py](../../../../../../../tests/test_ignition_step_is_the_plans_own_next_step.py) — direct import
  - `test_a_plan_step_still_carries_the_desk_to_fall_back_on`
  - `test_the_ignition_step_names_no_item_and_shows_no_stem`
  - `test_with_nothing_to_practise_the_ignition_step_resumes_the_desk`
- [tests/test_wb3_adherence_and_practice.py](../../../../../../../tests/test_wb3_adherence_and_practice.py) — direct import
  - `test_launch_surface_wrap_up_evergreen_and_ambient_no_debt_count`

## Modification guidance

- Make changes here when the responsibility remains ignition within learnloop.daily_plan.adherence; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/daily_plan/adherence/ignition.py](../../../../../../../src/learnloop/daily_plan/adherence/ignition.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
