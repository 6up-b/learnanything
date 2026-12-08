---
title: "learnloop.daily_plan.adherence.rings"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/daily_plan/adherence/rings.py"
source_paths:
  - "src/learnloop/daily_plan/adherence/rings.py"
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
  - "learnloop.daily_plan.adherence.rings module"
  - "src/learnloop/daily_plan/adherence/rings.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-daily-plan-adherence"
---

# `learnloop.daily_plan.adherence.rings`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.daily_plan.adherence.rings` exists within [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] to own the behavior summarized by its module contract: Apple-style 3-arc Calm Daily Rings and 28-day capability trend arrows (WB3 DA4).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/daily_plan/adherence/rings.py](../../../../../../../src/learnloop/daily_plan/adherence/rings.py) |
| Source lines | 345 |
| Owning package | [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `reading_seconds_on(connection: sqlite3.Connection, day_str: str) -> int` ([source](../../../../../../../src/learnloop/daily_plan/adherence/rings.py), line 55) — Active seconds of the Reader visits that closed on ``day_str``: each ``reader_view_closed`` event carries its visit's ``active_seconds`` (the Reader's visit clock, ``screens/reader/visitClock.ts``), the same number the router's activity clock reads.
- `synthesis_counts(connection: sqlite3.Connection, day_str: str, *, reading_seconds: int | None=None) -> dict[str, int]` ([source](../../../../../../../src/learnloop/daily_plan/adherence/rings.py), line 76) — What the learner made or read on ``day_str``, per kind in ``SYNTHESIS_SOURCES``.
- `compute_daily_rings(connection: sqlite3.Connection, today: date | datetime | str, *, planned_recall_target: int=DEFAULT_RECALL_TARGET) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/daily_plan/adherence/rings.py), line 135) — Compute the 3-arc Calm Daily Rings for ``today`` (display-only, zero evidence writes).
- `compute_28d_trends(connection: sqlite3.Connection, today: date | datetime | str) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/daily_plan/adherence/rings.py), line 211) — Compute 28-day rolling capability trend arrows strictly from Tier-1 attempt history.

### Module constants

- `DEFAULT_RECALL_TARGET` ([src/learnloop/daily_plan/adherence/rings.py](../../../../../../../src/learnloop/daily_plan/adherence/rings.py), line 19)
- `TREND_DELTA_THRESHOLD` ([src/learnloop/daily_plan/adherence/rings.py](../../../../../../../src/learnloop/daily_plan/adherence/rings.py), line 20)
- `READING_MINUTES_TO_CLOSE` ([src/learnloop/daily_plan/adherence/rings.py](../../../../../../../src/learnloop/daily_plan/adherence/rings.py), line 23)
- `SYNTHESIS_SOURCES` ([src/learnloop/daily_plan/adherence/rings.py](../../../../../../../src/learnloop/daily_plan/adherence/rings.py), line 25)

### Explicit exports

`__all__` declares:

- `DEFAULT_RECALL_TARGET`
- `READING_MINUTES_TO_CLOSE`
- `SYNTHESIS_SOURCES`
- `TREND_DELTA_THRESHOLD`
- `compute_28d_trends`
- `compute_daily_rings`
- `reading_seconds_on`
- `synthesis_counts`

## Internal implementation anchors

- `_coerce_day(value: date | datetime | str) -> date` ([source](../../../../../../../src/learnloop/daily_plan/adherence/rings.py), line 28)
- `_table_exists(connection: sqlite3.Connection, table: str) -> bool` ([source](../../../../../../../src/learnloop/daily_plan/adherence/rings.py), line 36)
- `_count(connection: sqlite3.Connection, table: str, sql: str, day_str: str) -> int` ([source](../../../../../../../src/learnloop/daily_plan/adherence/rings.py), line 46) — ``sql``'s one count for ``day_str``, or 0 when ``table`` is absent (an older vault).
- `_arrow(direction: str) -> str` ([source](../../../../../../../src/learnloop/daily_plan/adherence/rings.py), line 207)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/adherence/__init__|learnloop.daily_plan.adherence]] — imports `DEFAULT_RECALL_TARGET`, `TREND_DELTA_THRESHOLD`, `compute_28d_trends`, `compute_daily_rings`
- [[Reference/Modules/learnloop/daily_plan/adherence/ignition|learnloop.daily_plan.adherence.ignition]] — imports `compute_28d_trends`, `compute_daily_rings`; statically calls `compute_28d_trends`, `compute_daily_rings`

## Dependencies

### LearnLoop dependencies

No internal Python dependency was found by static analysis.

### Platform and third-party dependencies

- Standard library: `__future__`, `datetime`, `json`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/adherence/__init__|learnloop.daily_plan.adherence]], [[Reference/Modules/learnloop/daily_plan/adherence/ignition|learnloop.daily_plan.adherence.ignition]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_daily_rings_reading_synthesis.py](../../../../../../../tests/test_daily_rings_reading_synthesis.py) — direct import
  - `test_a_section_pass_still_closes_it_and_sources_keep_their_order`
  - `test_a_vault_without_any_of_the_tables_still_answers`
  - `test_an_erase_is_not_ink_written`
  - `test_nothing_today_leaves_the_ring_open_with_no_sources`
- [tests/test_wb3_adherence_and_practice.py](../../../../../../../tests/test_wb3_adherence_and_practice.py) — direct import
  - `test_three_arc_rings_and_28d_tier1_trends`

## Modification guidance

- Make changes here when the responsibility remains rings within learnloop.daily_plan.adherence; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/daily_plan/adherence/rings.py](../../../../../../../src/learnloop/daily_plan/adherence/rings.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
