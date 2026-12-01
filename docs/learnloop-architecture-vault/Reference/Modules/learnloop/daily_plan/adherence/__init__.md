---
title: "learnloop.daily_plan.adherence"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/daily_plan/adherence/__init__.py"
source_paths:
  - "src/learnloop/daily_plan/adherence/__init__.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.daily_plan.adherence"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
aliases:
  - "learnloop.daily_plan.adherence module"
  - "src/learnloop/daily_plan/adherence/__init__.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-daily-plan-adherence"
---

# `learnloop.daily_plan.adherence`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.daily_plan.adherence` exists within [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] to own the behavior summarized by its module contract: Daily Adherence, Habit Architecture & Practice Craft (WB3 DA1–DA5).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/daily_plan/adherence/__init__.py](../../../../../../../src/learnloop/daily_plan/adherence/__init__.py) |
| Source lines | 79 |
| Owning package | [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

No public top-level function or class definition is declared in this file.

### Explicit exports

`__all__` declares:

- `BACKOFF_SCHEDULE_DAYS`
- `DEFAULT_FRESH_START_GAP_DAYS`
- `DEFAULT_RECALL_TARGET`
- `EVERGREEN_CADENCE_ACTIVE_DAYS`
- `EVERGREEN_ESTIMATED_SECONDS`
- `EVERGREEN_MIN_AGE_DAYS`
- `MAX_CLIFFHANGER_CHARS`
- `PAUSE_ACTIONS`
- `PAUSE_REASONS`
- `RHYTHM_DAYS`
- `SHARP_CORRECTNESS_THRESHOLD`
- `SOLID_RETRIEVABILITY_THRESHOLD`
- `TREND_DELTA_THRESHOLD`
- `TRIAGE_STATES`
- `TRIAGE_THRESHOLD`
- `active_activity_days`
- `active_deferred_item_ids`
- `active_pause_days`
- `backoff_days_for_count`
- `build_ambient_thread`
- `build_launch_surface`
- `build_wrap_up_summary`
- `compute_28d_trends`
- `compute_daily_rings`
- `compute_humane_streak`
- `defer_item`
- `latest_cliffhanger`
- `latest_deferral`
- `recent_cliffhangers`
- `record_cliffhanger`
- `set_pause_day`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

No live LearnLoop module directly imports this module in the static graph.

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/daily_plan/adherence/ambient|learnloop.daily_plan.adherence.ambient]] — imports `build_ambient_thread`
- [[Reference/Modules/learnloop/daily_plan/adherence/cliffhangers|learnloop.daily_plan.adherence.cliffhangers]] — imports `MAX_CLIFFHANGER_CHARS`, `latest_cliffhanger`, `recent_cliffhangers`, `record_cliffhanger`
- [[Reference/Modules/learnloop/daily_plan/adherence/deferrals|learnloop.daily_plan.adherence.deferrals]] — imports `BACKOFF_SCHEDULE_DAYS`, `TRIAGE_STATES`, `TRIAGE_THRESHOLD`, `active_deferred_item_ids`, `backoff_days_for_count`, `defer_item`, `latest_deferral`
- [[Reference/Modules/learnloop/daily_plan/adherence/ignition|learnloop.daily_plan.adherence.ignition]] — imports `EVERGREEN_CADENCE_ACTIVE_DAYS`, `EVERGREEN_ESTIMATED_SECONDS`, `EVERGREEN_MIN_AGE_DAYS`, `build_launch_surface`
- [[Reference/Modules/learnloop/daily_plan/adherence/pause_days|learnloop.daily_plan.adherence.pause_days]] — imports `DEFAULT_FRESH_START_GAP_DAYS`, `PAUSE_ACTIONS`, `PAUSE_REASONS`, `RHYTHM_DAYS`, `active_activity_days`, `active_pause_days`, `compute_humane_streak`, `set_pause_day`
- [[Reference/Modules/learnloop/daily_plan/adherence/rings|learnloop.daily_plan.adherence.rings]] — imports `DEFAULT_RECALL_TARGET`, `TREND_DELTA_THRESHOLD`, `compute_28d_trends`, `compute_daily_rings`
- [[Reference/Modules/learnloop/daily_plan/adherence/wrap_up|learnloop.daily_plan.adherence.wrap_up]] — imports `SHARP_CORRECTNESS_THRESHOLD`, `SOLID_RETRIEVABILITY_THRESHOLD`, `build_wrap_up_summary`

### Platform and third-party dependencies

- Standard library: none imported directly
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]

No live LearnLoop module imports it directly; its current reach is tests, repository tooling, dynamic registration, or explicit manual invocation where documented above.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No direct or one-hop consumer test was found by static import analysis.

> [!caution] Test gap signal
> Treat this as a navigation signal, not proof that behavior is untested: dynamic and higher-level coverage is outside this static map. Add focused coverage when changing isolated behavior here.

## Modification guidance

- Change this file when intentionally adding or removing a package-level re-export; keep implementation logic in the owning module.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/daily_plan/adherence/__init__.py](../../../../../../../src/learnloop/daily_plan/adherence/__init__.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
