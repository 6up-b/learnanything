---
title: "learnloop.daily_plan.adherence.ambient"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/daily_plan/adherence/ambient.py"
source_paths:
  - "src/learnloop/daily_plan/adherence/ambient.py"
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
  - "learnloop.daily_plan.adherence.ambient module"
  - "src/learnloop/daily_plan/adherence/ambient.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-daily-plan-adherence"
---

# `learnloop.daily_plan.adherence.ambient`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.daily_plan.adherence.ambient` exists within [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] to own the behavior summarized by its module contract: Anti-habituation single-thread ambient peripheral status (WB3 DA3).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/daily_plan/adherence/ambient.py](../../../../../../../src/learnloop/daily_plan/adherence/ambient.py) |
| Source lines | 100 |
| Owning package | [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `build_ambient_thread(connection: sqlite3.Connection, today: date | datetime | str | None=None, *, rotation_index: int | None=None, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/daily_plan/adherence/ambient.py), line 46) — Return one calm, rotating single-thread status item — never a debt/due count.

### Explicit exports

`__all__` declares:

- `build_ambient_thread`

## Internal implementation anchors

- `_table_exists(connection: sqlite3.Connection, table: str) -> bool` ([source](../../../../../../../src/learnloop/daily_plan/adherence/ambient.py), line 18)
- `_active_desk_thread(connection: sqlite3.Connection) -> dict[str, Any] | None` ([source](../../../../../../../src/learnloop/daily_plan/adherence/ambient.py), line 28)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]] — imports `build_ambient_thread`; statically calls `build_ambient_thread`
- [[Reference/Modules/learnloop/daily_plan/adherence/__init__|learnloop.daily_plan.adherence]] — imports `build_ambient_thread`
- [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]] — imports `build_ambient_thread`; statically calls `build_ambient_thread`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `SystemClock`; calls `SystemClock`
- [[Reference/Modules/learnloop/daily_plan/adherence/cliffhangers|learnloop.daily_plan.adherence.cliffhangers]] — imports `latest_cliffhanger`; calls `latest_cliffhanger`

### Platform and third-party dependencies

- Standard library: `__future__`, `datetime`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]], [[Reference/Modules/learnloop/daily_plan/adherence/__init__|learnloop.daily_plan.adherence]], [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_adherence_and_practice.py](../../../../../../../tests/test_wb3_adherence_and_practice.py) — direct import
  - `test_launch_surface_wrap_up_evergreen_and_ambient_no_debt_count`

## Modification guidance

- Make changes here when the responsibility remains ambient within learnloop.daily_plan.adherence; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/daily_plan/adherence/ambient.py](../../../../../../../src/learnloop/daily_plan/adherence/ambient.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
