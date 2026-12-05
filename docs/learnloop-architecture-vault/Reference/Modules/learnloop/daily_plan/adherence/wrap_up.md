---
title: "learnloop.daily_plan.adherence.wrap_up"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/daily_plan/adherence/wrap_up.py"
source_paths:
  - "src/learnloop/daily_plan/adherence/wrap_up.py"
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
  - "learnloop.daily_plan.adherence.wrap_up module"
  - "src/learnloop/daily_plan/adherence/wrap_up.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-daily-plan-adherence"
---

# `learnloop.daily_plan.adherence.wrap_up`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.daily_plan.adherence.wrap_up` exists within [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] to own the behavior summarized by its module contract: Zero-Sigh whole-library retention wrap-up & Peak-End receipts (WB3 DA5).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/daily_plan/adherence/wrap_up.py](../../../../../../../src/learnloop/daily_plan/adherence/wrap_up.py) |
| Source lines | 165 |
| Owning package | [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `wrap_up_window(connection: sqlite3.Connection, today: date, *, session_id: str | None, now: datetime) -> tuple[str, str]` ([source](../../../../../../../src/learnloop/daily_plan/adherence/wrap_up.py), line 37) — The wrap-up's window: the session's own start and end (now while it is open), else the day.
- `build_wrap_up_summary(connection: sqlite3.Connection, today: date | datetime | str, *, session_id: str | None=None, now: datetime | str | None=None, clock: Clock | None=None, certified_since: Callable[[str, Iterable[str]], Mapping[str, Mapping[str, Any]]] | None=None) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/daily_plan/adherence/wrap_up.py), line 47) — Compute the honest whole-library stability wrap-up and Peak-End receipts (read-only).

### Explicit exports

`__all__` declares:

- `build_wrap_up_summary`

## Internal implementation anchors

- `_coerce_day(value: date | datetime | str) -> date` ([source](../../../../../../../src/learnloop/daily_plan/adherence/wrap_up.py), line 19)
- `_table_exists(connection: sqlite3.Connection, table: str) -> bool` ([source](../../../../../../../src/learnloop/daily_plan/adherence/wrap_up.py), line 27)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/adherence/__init__|learnloop.daily_plan.adherence]] — imports `build_wrap_up_summary`
- [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]] — imports `build_wrap_up_summary`; statically calls `build_wrap_up_summary`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `SystemClock`, `parse_utc`; calls `SystemClock`, `parse_utc`
- [[Reference/Modules/learnloop/daily_plan/adherence/cliffhangers|learnloop.daily_plan.adherence.cliffhangers]] — imports `latest_cliffhanger`; calls `latest_cliffhanger`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `datetime`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/adherence/__init__|learnloop.daily_plan.adherence]], [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_demonstrated_needs_certification_not_a_number.py](../../../../../../../tests/test_demonstrated_needs_certification_not_a_number.py) — direct import
  - `test_a_crossing_made_outside_the_sessions_answers_is_the_learning_objects_own_receipt`
  - `test_a_failed_answer_is_never_labelled_by_a_later_certification`
  - `test_the_wrap_up_counts_solid_by_the_schedule_and_receipts_by_certification`
- [tests/test_wb3_adherence_and_practice.py](../../../../../../../tests/test_wb3_adherence_and_practice.py) — direct import
  - `test_launch_surface_wrap_up_evergreen_and_ambient_no_debt_count`
- [tests/test_wrap_up_receipts_follow_certification_crossings.py](../../../../../../../tests/test_wrap_up_receipts_follow_certification_crossings.py) — direct import
  - `test_an_answer_takes_no_credit_from_a_certification_made_in_a_later_session`

## Modification guidance

- Make changes here when the responsibility remains wrap up within learnloop.daily_plan.adherence; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/daily_plan/adherence/wrap_up.py](../../../../../../../src/learnloop/daily_plan/adherence/wrap_up.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
