---
title: "learnloop_sidecar.handlers.goals"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop_sidecar/handlers/goals.py"
source_paths:
  - "src/learnloop_sidecar/handlers/goals.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop_sidecar.handlers"
layer: "adapter"
concepts:
  - "Architecture Overview"
workflows:
  - "Goals Exams and Certification Workflow"
aliases:
  - "learnloop_sidecar.handlers.goals module"
  - "src/learnloop_sidecar/handlers/goals.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/adapter"
  - "package/learnloop-sidecar-handlers"
---

# `learnloop_sidecar.handlers.goals`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop_sidecar.handlers.goals` exists within [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] to own the behavior summarized by its module contract: Goal endpoints: list/report/series, creation (wizard), status review.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop_sidecar/handlers/goals.py](../../../../../../src/learnloop_sidecar/handlers/goals.py) |
| Source lines | 731 |
| Owning package | [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `class GoalIdInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 52)
- `class GoalSeriesInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 56)
- `class ForecastTrackRecordInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 62)
- `class OptionalGoalInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 66)
- `class CreateGoalInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 70)
- `class UpdateGoalStatusInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 88)
- `class UpdateGoalIntentInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 93)
- `class GoalFeasibilityInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 98)
- `goals_list(ctx: SidecarContext, params: EmptyParams) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 329)
- `get_goal_report(ctx: SidecarContext, params: GoalIdInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 339)
- `get_goal_report_series(ctx: SidecarContext, params: GoalSeriesInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 354)
- `goal_feasibility(ctx: SidecarContext, params: GoalFeasibilityInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 386) — Wizard live read: projected standing of a not-yet-created goal.
- `get_forecast_track_record(ctx: SidecarContext, params: ForecastTrackRecordInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 442)
- `get_overconfidence_list(ctx: SidecarContext, params: GoalIdInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 450) — F5 overconfidence list (§4.3): Ready-high / Demonstrated-false facets.
- `get_reentry_summary(ctx: SidecarContext, params: OptionalGoalInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 462) — F7 welcome-back diff (§4.4): survival-first re-entry summary for a goal.
- `get_decay_pressure(ctx: SidecarContext, params: OptionalGoalInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 492) — F7 no-goal fallback (§4.5): facets ranked by soonest target crossing.
- `create_goal(ctx: SidecarContext, params: CreateGoalInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 508)
- `class GenerateStarterPracticeInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 625)
- `generate_starter_practice(ctx: SidecarContext, params: GenerateStarterPracticeInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 631) — Author practice for named learning objects that have none yet.
- `update_goal_status(ctx: SidecarContext, params: UpdateGoalStatusInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 676)
- `update_goal_intent(ctx: SidecarContext, params: UpdateGoalIntentInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 700) — Add, replace, or clear a learner's larger purpose after creation.

### Module constants

- `_GOAL_STATUSES` ([src/learnloop_sidecar/handlers/goals.py](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 35)
- `_SERIES_CACHE_MAX` ([src/learnloop_sidecar/handlers/goals.py](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 45)
- `_SERIES_PAYLOAD_VERSION` ([src/learnloop_sidecar/handlers/goals.py](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 49)

## Internal implementation anchors

- `_find_goal(vault: LoadedVault, goal_id: str) -> Goal` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 108)
- `_nearest_active_goal(vault: LoadedVault) -> Goal | None` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 115) — The active goal with the nearest due date (ties -> higher priority).
- `_latest_exam_dto(repository: Repository, goal: Goal) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 130)
- `_facet_title(vault: LoadedVault, facet_id: str) -> str | None` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 140) — The skill's registered title, or None: the goal report's list shows a title, never the id.
- `_report_dto(vault: LoadedVault, report: GoalReport, *, include_facets: bool, repository: Repository | None=None, goal: Goal | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 148)
- `_practicable_item_count(vault: LoadedVault, goal: Goal, repository: Repository | None) -> int | None` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 256) — Active, non-exam-reserved Practice Items inside the goal's scope.
- `_goal_dto(vault: LoadedVault, goal: Goal, report: GoalReport | None, repository: Repository | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 294)
- `_slugify(title: str) -> str` ([source](../../../../../../src/learnloop_sidecar/handlers/goals.py), line 502)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]] — imports `module`
- [[Reference/Modules/learnloop_sidecar/handlers/daily_plan|learnloop_sidecar.handlers.daily_plan]] — imports `_nearest_active_goal`; statically calls `_nearest_active_goal`
- [[Reference/Modules/learnloop_sidecar/handlers/exams|learnloop_sidecar.handlers.exams]] — imports `GoalIdInput`, `_find_goal`; statically calls `_find_goal`
- [[Reference/Modules/learnloop_sidecar/handlers/queue|learnloop_sidecar.handlers.queue]] — imports `_nearest_active_goal`; statically calls `_nearest_active_goal`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `parse_utc`, `utc_now_iso`; calls `parse_utc`, `utc_now_iso`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/goals/forecast_ledger|learnloop.goals.forecast_ledger]] — imports `active_forecasts`, `forecast_track_record`; calls `active_forecasts`, `forecast_track_record`
- [[Reference/Modules/learnloop/goals/goal_intent|learnloop.goals.goal_intent]] — imports `resolve_goal_quest`; calls `resolve_goal_quest`
- [[Reference/Modules/learnloop/goals/goal_pace|learnloop.goals.goal_pace]] — imports `compute_goal_pace`; calls `compute_goal_pace`
- [[Reference/Modules/learnloop/goals/goal_projection|learnloop.goals.goal_projection]] — imports `GoalReport`, `goal_material_gaps`, `goal_report`, `resolve_goal_scope`; calls `goal_material_gaps`, `goal_report`, `resolve_goal_scope`
- [[Reference/Modules/learnloop/goals/goal_series|learnloop.goals.goal_series]] — imports `goal_report_series`; calls `goal_report_series`
- [[Reference/Modules/learnloop/goals/use_weights|learnloop.goals.use_weights]] — imports `config_defaults`, `copy_at_creation`; calls `config_defaults`, `copy_at_creation`
- [[Reference/Modules/learnloop/learner/measurement_state|learnloop.learner.measurement_state]] — imports `require_measurement_state`; calls `require_measurement_state`
- [[Reference/Modules/learnloop/learner/overconfidence|learnloop.learner.overconfidence]] — imports `overconfidence_facets`; calls `overconfidence_facets`
- [[Reference/Modules/learnloop/router_objective_switches|learnloop.router_objective_switches]] — imports `objective_on`; calls `objective_on`
- [[Reference/Modules/learnloop/scheduling/decay_pressure|learnloop.scheduling.decay_pressure]] — imports `decay_pressure`; calls `decay_pressure`
- [[Reference/Modules/learnloop/scheduling/reentry_summary|learnloop.scheduling.reentry_summary]] — imports `reentry_summary`; calls `reentry_summary`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `Goal`, `LoadedVault`; calls `Goal`
- [[Reference/Modules/learnloop/vault/paths|learnloop.vault.paths]] — imports `VaultPaths`; calls `VaultPaths`
- [[Reference/Modules/learnloop/vault/yaml_io|learnloop.vault.yaml_io]] — imports `read_yaml`, `write_yaml`; calls `read_yaml`, `write_yaml`
- [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/dto|learnloop_sidecar.dto]] — imports `EmptyParams`, `ParamsModel`, `versioned`; calls `versioned`
- [[Reference/Modules/learnloop_sidecar/errors|learnloop_sidecar.errors]] — imports `SidecarError`; calls `SidecarError`
- [[Reference/Modules/learnloop_sidecar/registry|learnloop_sidecar.registry]] — imports `method`; calls `method`

### Platform and third-party dependencies

- Standard library: `__future__`, `datetime`, `re`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Goals Exams and Certification Workflow]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]], [[Reference/Modules/learnloop_sidecar/handlers/daily_plan|learnloop_sidecar.handlers.daily_plan]], [[Reference/Modules/learnloop_sidecar/handlers/exams|learnloop_sidecar.handlers.exams]], [[Reference/Modules/learnloop_sidecar/handlers/queue|learnloop_sidecar.handlers.queue]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/ad1_attempt_columns_helpers.py](../../../../../../tests/ad1_attempt_columns_helpers.py) — imports consumer [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]]
- [tests/daily_plan_kill_switch_helpers.py](../../../../../../tests/daily_plan_kill_switch_helpers.py) — imports consumer [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]]
- [tests/device_eligibility_helpers.py](../../../../../../tests/device_eligibility_helpers.py) — imports consumer [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]]
- [tests/diagnosis_journey_helpers.py](../../../../../../tests/diagnosis_journey_helpers.py) — imports consumer [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]]
- [tests/facet_reword_paths_helpers.py](../../../../../../tests/facet_reword_paths_helpers.py) — imports consumer [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]]
- [tests/figures_help_helpers.py](../../../../../../tests/figures_help_helpers.py) — imports consumer [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]]
- [tests/followup_journey_helpers.py](../../../../../../tests/followup_journey_helpers.py) — imports consumer [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]]
- [tests/followup_rival_factor_helpers.py](../../../../../../tests/followup_rival_factor_helpers.py) — imports consumer [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]]
- [tests/graph_editor_reads_helpers.py](../../../../../../tests/graph_editor_reads_helpers.py) — imports consumer [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]]
- [tests/hint_h2a_review_helpers.py](../../../../../../tests/hint_h2a_review_helpers.py) — imports consumer [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]]
- [tests/hint_h2a_review_round2_helpers.py](../../../../../../tests/hint_h2a_review_round2_helpers.py) — imports consumer [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]]
- [tests/hint_h2b_review_helpers.py](../../../../../../tests/hint_h2b_review_helpers.py) — imports consumer [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]]

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop_sidecar/handlers/goals.py](../../../../../../src/learnloop_sidecar/handlers/goals.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
