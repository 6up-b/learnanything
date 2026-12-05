---
title: "learnloop_sidecar.deferral_view"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop_sidecar/deferral_view.py"
source_paths:
  - "src/learnloop_sidecar/deferral_view.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop_sidecar"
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
  - "learnloop_sidecar.deferral_view module"
  - "src/learnloop_sidecar/deferral_view.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/adapter"
  - "package/learnloop-sidecar"
---

# `learnloop_sidecar.deferral_view`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop_sidecar.deferral_view` exists within [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] to own the behavior summarized by its module contract: What "Not right now" does for one item at this vault's tag, read by the practice serve (to offer the control), the phone's waiting room (to list the item at all) and the deferral RPC (to refuse or act): one predicate for all three, in a module none of their handlers owns.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop_sidecar/deferral_view.py](../../../../../src/learnloop_sidecar/deferral_view.py) |
| Source lines | 132 |
| Owning package | [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `frozen_self_grade(disclosure: Mapping[str, Any] | None, practice_item_id: str, submission_id: str | None=None) -> tuple[str | None, str | None]` ([source](../../../../../src/learnloop_sidecar/deferral_view.py), line 26) — The retry key and trace a plain self-grade frozen for this item would submit: the identity its own disclosure rows carry, which submit exempts (``serve_eligibility.attributable_disclosure_ids``).
- `deadline_check(vault: Any, repository: Any, practice_item_id: str, *, now: datetime, submission_id: str | None=None, learner_answer_md: str | None=None) -> str | None` ([source](../../../../../src/learnloop_sidecar/deferral_view.py), line 42) — The measurement with a deadline ``practice_item_id`` is at ``now``, read from the vault's state, or None.
- `deferral_refusal_now(vault: Any, repository: Any, practice_item_id: str, *, now: datetime | None=None, disclosure: Mapping[str, Any] | None=None, submission_id: str | None=None) -> str | None` ([source](../../../../../src/learnloop_sidecar/deferral_view.py), line 93) — Why the item cannot be put off now (a key of ``deferrals.NOT_DEFERRABLE``), or None: the server's one predicate over the vault's state.
- `deferral_view(vault: Any, repository: Any, practice_item_id: str, *, disclosure: Mapping[str, Any] | None=None) -> dict[str, Any]` ([source](../../../../../src/learnloop_sidecar/deferral_view.py), line 120) — What "Not right now" does for this item now, for a surface to offer it by: ``offered`` (the server's own refusal predicate), ``refusal`` (its key; ``deferrals.NOT_DEFERRABLE`` holds its sentence, shown as ``reason``), ``lets_go`` (the deferral passes the question: the plan skips…

### Module constants

- `COLD_FOLLOWUP` ([src/learnloop_sidecar/deferral_view.py](../../../../../src/learnloop_sidecar/deferral_view.py), line 19)
- `CHECK_ONCE` ([src/learnloop_sidecar/deferral_view.py](../../../../../src/learnloop_sidecar/deferral_view.py), line 20)
- `RANDOMIZED_CHECK` ([src/learnloop_sidecar/deferral_view.py](../../../../../src/learnloop_sidecar/deferral_view.py), line 21)
- `EXAM_ITEM` ([src/learnloop_sidecar/deferral_view.py](../../../../../src/learnloop_sidecar/deferral_view.py), line 22)
- `DELAYED_CHECK` ([src/learnloop_sidecar/deferral_view.py](../../../../../src/learnloop_sidecar/deferral_view.py), line 23)

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]] — imports `deferral_refusal_now`; statically calls `deferral_refusal_now`
- [[Reference/Modules/learnloop_sidecar/handlers/practice|learnloop_sidecar.handlers.practice]] — imports `deferral_view`; statically calls `deferral_view`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `not_right_now_on`; calls `not_right_now_on`
- [[Reference/Modules/learnloop/attempts/trace_evidence|learnloop.attempts.trace_evidence]] — imports `compose_learner_trace`; calls `compose_learner_trace`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `FrozenClock`, `SystemClock`; calls `FrozenClock`, `SystemClock`
- [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]] — imports `HELD_CHECK`, `held_item`, `held_out_items`, `held_out_selection_active`; calls `held_item`, `held_out_items`, `held_out_selection_active`
- [[Reference/Modules/learnloop/daily_plan/adherence/deferrals|learnloop.daily_plan.adherence.deferrals]] — imports `NOT_DEFERRABLE`, `deferral_refusal`; calls `deferral_refusal`
- [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]] — imports `PlanEnv`, `open_randomized_check`; calls `PlanEnv`, `open_randomized_check`
- [[Reference/Modules/learnloop/db/connection|learnloop.db.connection]] — imports `connect`; calls `connect`
- [[Reference/Modules/learnloop/followup_serve/identity|learnloop.followup_serve.identity]] — imports `is_generated_probe`; calls `is_generated_probe`
- [[Reference/Modules/learnloop/intent/checks|learnloop.intent.checks]] — imports `served_check`; calls `served_check`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `cold_check_due_now`; calls `cold_check_due_now`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `datetime`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]
- [[Import Canonical Sources]]
- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]], [[Reference/Modules/learnloop_sidecar/handlers/practice|learnloop_sidecar.handlers.practice]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_not_right_now_refuses_a_deadline_check.py](../../../../../tests/test_not_right_now_refuses_a_deadline_check.py) — direct import
  - `test_a_delayed_check_an_assessment_holds_is_a_check_and_never_put_off`
  - `test_a_frozen_self_grades_own_disclosure_is_judged_by_the_deferral_as_submit_judges_it`
  - `test_the_days_randomized_check_is_a_measurement_with_a_deadline`

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop_sidecar/deferral_view.py](../../../../../src/learnloop_sidecar/deferral_view.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
