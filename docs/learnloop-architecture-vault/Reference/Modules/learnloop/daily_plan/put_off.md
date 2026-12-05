---
title: "learnloop.daily_plan.put_off"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/daily_plan/put_off.py"
source_paths:
  - "src/learnloop/daily_plan/put_off.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.daily_plan"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.daily_plan.put_off module"
  - "src/learnloop/daily_plan/put_off.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-daily-plan"
---

# `learnloop.daily_plan.put_off`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/daily_plan/_package|learnloop.daily_plan]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.daily_plan.put_off` exists within [[Reference/Modules/learnloop/daily_plan/_package|learnloop.daily_plan]] to own the behavior summarized by its module contract: "Not right now" in a stored plan: which of its open items the learner put off (from ``NOT_RIGHT_NOW_ALGORITHM_VERSION``), read where the plan is reconciled, so a plan built or served before the deferral, or a deferral that named no session (the phone's), never serves the questio…

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/daily_plan/put_off.py](../../../../../../src/learnloop/daily_plan/put_off.py) |
| Source lines | 49 |
| Owning package | [[Reference/Modules/learnloop/daily_plan/_package|learnloop.daily_plan]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `deferrals(env: Any) -> dict[str, str]` ([source](../../../../../../src/learnloop/daily_plan/put_off.py), line 19) — The items put off with "Not right now" and still in their backoff, with when (none below the tag), less any that is a cold check due now: that one is a measurement taken cold now, which the deferral would refuse, so the plan keeps it.
- `reason(item: Any, deferred: Mapping[str, str]) -> str | None` ([source](../../../../../../src/learnloop/daily_plan/put_off.py), line 39) — :data:`PUT_OFF` for a planned item the learner put off, else None.

### Module constants

- `PUT_OFF` ([src/learnloop/daily_plan/put_off.py](../../../../../../src/learnloop/daily_plan/put_off.py), line 16)

### Explicit exports

`__all__` declares:

- `PUT_OFF`
- `deferrals`
- `reason`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]] — imports `module`; statically calls `deferrals`, `reason`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `not_right_now_on`; calls `not_right_now_on`
- [[Reference/Modules/learnloop/daily_plan/records|learnloop.daily_plan.records]] — imports `ORIGIN_LEARNER_PICK`
- [[Reference/Modules/learnloop/scheduling/serving_exclusions|learnloop.scheduling.serving_exclusions]] — imports `learner_deferrals`; calls `learner_deferrals`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `cold_check_due_now`; calls `cold_check_due_now`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/ad1_codex_rereview_fixes_helpers.py](../../../../../../tests/ad1_codex_rereview_fixes_helpers.py) — imports consumer [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]]
- [tests/ad23_contract_helpers.py](../../../../../../tests/ad23_contract_helpers.py) — imports consumer [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]]
- [tests/ad3_subject_view_helpers.py](../../../../../../tests/ad3_subject_view_helpers.py) — imports consumer [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]]
- [tests/ad_guard_helpers.py](../../../../../../tests/ad_guard_helpers.py) — imports consumer [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]]
- [tests/curriculum_c1_fix_round2_helpers.py](../../../../../../tests/curriculum_c1_fix_round2_helpers.py) — imports consumer [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]]
- [tests/curriculum_c1_fix_round3_helpers.py](../../../../../../tests/curriculum_c1_fix_round3_helpers.py) — imports consumer [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]]
- [tests/curriculum_c1_plan_follows_path_helpers.py](../../../../../../tests/curriculum_c1_plan_follows_path_helpers.py) — imports consumer [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]]
- [tests/daily_plan_build_helpers.py](../../../../../../tests/daily_plan_build_helpers.py) — imports consumer [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]]
- [tests/daily_plan_fakes.py](../../../../../../tests/daily_plan_fakes.py) — imports consumer [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]]
- [tests/data_capture_a2_measurement_helpers.py](../../../../../../tests/data_capture_a2_measurement_helpers.py) — imports consumer [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]]
- [tests/epp_repeat_helpers.py](../../../../../../tests/epp_repeat_helpers.py) — imports consumer [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]]
- [tests/epp_snapshot_helpers.py](../../../../../../tests/epp_snapshot_helpers.py) — imports consumer [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]]

## Modification guidance

- Make changes here when the responsibility remains put off within learnloop.daily_plan; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/daily_plan/put_off.py](../../../../../../src/learnloop/daily_plan/put_off.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
