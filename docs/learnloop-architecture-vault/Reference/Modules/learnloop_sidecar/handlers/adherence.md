---
title: "learnloop_sidecar.handlers.adherence"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop_sidecar/handlers/adherence.py"
source_paths:
  - "src/learnloop_sidecar/handlers/adherence.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop_sidecar.handlers"
layer: "adapter"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
  - "Import Canonical Sources"
  - "Process Model Output"
  - "Inspect Persistent State"
aliases:
  - "learnloop_sidecar.handlers.adherence module"
  - "src/learnloop_sidecar/handlers/adherence.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/adapter"
  - "package/learnloop-sidecar-handlers"
---

# `learnloop_sidecar.handlers.adherence`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop_sidecar.handlers.adherence` exists within [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] to own the behavior summarized by its module contract: Daily Adherence, Habit Architecture & Practice Craft RPCs (WB3 DA1–DA8).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop_sidecar/handlers/adherence.py](../../../../../../src/learnloop_sidecar/handlers/adherence.py) |
| Source lines | 363 |
| Owning package | [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `class LaunchSurfaceInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 80)
- `class SetPauseDayInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 85)
- `class SetCliffhangerInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 92)
- `class AmbientThreadInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 99)
- `class WrapUpSummaryInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 104)
- `class DeferNotNowInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 109)
- `class RecordReactionInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 118)
- `class MotivationAnchorInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 123)
- `class OverlayLearnerStepInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 131)
- `adherence_launch_surface(ctx: SidecarContext, params: LaunchSurfaceInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 141)
- `adherence_set_pause_day(ctx: SidecarContext, params: SetPauseDayInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 159)
- `adherence_set_cliffhanger(ctx: SidecarContext, params: SetCliffhangerInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 177)
- `adherence_ambient_thread(ctx: SidecarContext, params: AmbientThreadInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 194)
- `adherence_wrap_up_summary(ctx: SidecarContext, params: WrapUpSummaryInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 203)
- `deferral_view(vault: Any, repository: Any, practice_item_id: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 214) — What "Not right now" does for this item now, for the practice screen to offer it by: ``offered`` (the server's own refusal predicate), ``lets_go`` (the deferral passes the question: the plan skips it and serving holds it, from the tag; below it the screen keeps Skip beside it),…
- `practice_defer_not_now(ctx: SidecarContext, params: DeferNotNowInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 249)
- `practice_record_reaction(ctx: SidecarContext, params: RecordReactionInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 288)
- `practice_motivation_anchor(ctx: SidecarContext, params: MotivationAnchorInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 299)
- `figure_overlay_learner_step(ctx: SidecarContext, params: OverlayLearnerStepInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 314)

### Module constants

- `ADHERENCE_RPCS` ([src/learnloop_sidecar/handlers/adherence.py](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 51)
- `ADHERENCE_PHONE_RPCS` ([src/learnloop_sidecar/handlers/adherence.py](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 63)

### Explicit exports

`__all__` declares:

- `ADHERENCE_PHONE_RPCS`
- `ADHERENCE_RPCS`
- `AmbientThreadInput`
- `DeferNotNowInput`
- `LaunchSurfaceInput`
- `MotivationAnchorInput`
- `OverlayLearnerStepInput`
- `RecordReactionInput`
- `SetCliffhangerInput`
- `SetPauseDayInput`
- `WrapUpSummaryInput`

## Internal implementation anchors

- `_today_iso(explicit: str | None) -> str` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 74)
- `_settle_deferred_checkpoint(repository: Any, session_id: str, practice_item_id: str, submission_id: str | None) -> bool` ([source](../../../../../../src/learnloop_sidecar/handlers/adherence.py), line 233)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]] — imports `module`
- [[Reference/Modules/learnloop_sidecar/handlers/practice|learnloop_sidecar.handlers.practice]] — imports `deferral_view`; statically calls `deferral_view`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `not_right_now_on`; calls `not_right_now_on`
- [[Reference/Modules/learnloop/attempts/reactions|learnloop.attempts.reactions]] — imports `record_attempt_reaction`; calls `record_attempt_reaction`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `SystemClock`, `utc_now_iso`; calls `SystemClock`, `utc_now_iso`
- [[Reference/Modules/learnloop/companion/hunch|learnloop.companion.hunch]] — imports `get_motivation_anchor`; calls `get_motivation_anchor`
- [[Reference/Modules/learnloop/daily_plan/adherence/ambient|learnloop.daily_plan.adherence.ambient]] — imports `build_ambient_thread`; calls `build_ambient_thread`
- [[Reference/Modules/learnloop/daily_plan/adherence/cliffhangers|learnloop.daily_plan.adherence.cliffhangers]] — imports `MAX_CLIFFHANGER_CHARS`, `record_cliffhanger`; calls `record_cliffhanger`
- [[Reference/Modules/learnloop/daily_plan/adherence/deferrals|learnloop.daily_plan.adherence.deferrals]] — imports `NOT_DEFERRABLE`, `active_deferred_item_ids`, `checks_outlasted`, `defer_item`, `deferral_refusal`, `next_backoff_until`; calls `active_deferred_item_ids`, `checks_outlasted`, `defer_item`, `deferral_refusal`, `next_backoff_until`
- [[Reference/Modules/learnloop/daily_plan/adherence/ignition|learnloop.daily_plan.adherence.ignition]] — imports `build_launch_surface`; calls `build_launch_surface`
- [[Reference/Modules/learnloop/daily_plan/adherence/pause_days|learnloop.daily_plan.adherence.pause_days]] — imports `compute_humane_streak`, `set_pause_day`; calls `compute_humane_streak`, `set_pause_day`
- [[Reference/Modules/learnloop/daily_plan/adherence/waiting_room|learnloop.daily_plan.adherence.waiting_room]] — imports `waiting_room_entries`; calls `waiting_room_entries`
- [[Reference/Modules/learnloop/daily_plan/adherence/wrap_up|learnloop.daily_plan.adherence.wrap_up]] — imports `build_wrap_up_summary`; calls `build_wrap_up_summary`
- [[Reference/Modules/learnloop/db/connection|learnloop.db.connection]] — imports `connect`; calls `connect`
- [[Reference/Modules/learnloop/diagnosis/remediation|learnloop.diagnosis.remediation]] — imports `withdraw_cold_measurement`; calls `withdraw_cold_measurement`
- [[Reference/Modules/learnloop/figures/overlay_step|learnloop.figures.overlay_step]] — imports `OverlayStepError`, `build_learner_step_overlay`; calls `build_learner_step_overlay`
- [[Reference/Modules/learnloop/followup_serve/identity|learnloop.followup_serve.identity]] — imports `is_generated_probe`; calls `is_generated_probe`
- [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/dto|learnloop_sidecar.dto]] — imports `ParamsModel`, `versioned`; calls `versioned`
- [[Reference/Modules/learnloop_sidecar/errors|learnloop_sidecar.errors]] — imports `SidecarError`; calls `SidecarError`
- [[Reference/Modules/learnloop_sidecar/handlers/daily_plan|learnloop_sidecar.handlers.daily_plan]] — imports `plan_env_for_write`, `skip_deferred_in_plan`, `todays_planned_items`; calls `plan_env_for_write`, `skip_deferred_in_plan`, `todays_planned_items`
- [[Reference/Modules/learnloop_sidecar/handlers/knowledge_map_v3|learnloop_sidecar.handlers.knowledge_map_v3]] — imports `certified_since`; calls `certified_since`
- [[Reference/Modules/learnloop_sidecar/handlers/sessions|learnloop_sidecar.handlers.sessions]] — imports `clear_checkpoint`, `require_owned_session`; calls `clear_checkpoint`, `require_owned_session`
- [[Reference/Modules/learnloop_sidecar/registry|learnloop_sidecar.registry]] — imports `method`; calls `method`

### Platform and third-party dependencies

- Standard library: `__future__`, `contextlib`, `typing`
- Third party: `pydantic`

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]
- [[Import Canonical Sources]]
- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]], [[Reference/Modules/learnloop_sidecar/handlers/practice|learnloop_sidecar.handlers.practice]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_adherence_and_practice.py](../../../../../../tests/test_wb3_adherence_and_practice.py) — direct import
  - `test_adherence_sidecar_rpcs_registered_and_callable`

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop_sidecar/handlers/adherence.py](../../../../../../src/learnloop_sidecar/handlers/adherence.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
