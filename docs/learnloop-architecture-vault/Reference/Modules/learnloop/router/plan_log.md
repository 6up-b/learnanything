---
title: "learnloop.router.plan_log"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/router/plan_log.py"
source_paths:
  - "src/learnloop/router/plan_log.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.router"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.router.plan_log module"
  - "src/learnloop/router/plan_log.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-router"
---

# `learnloop.router.plan_log`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/router/_package|learnloop.router]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.router.plan_log` exists within [[Reference/Modules/learnloop/router/_package|learnloop.router]] to own the behavior summarized by its module contract: Daily-plan block decisions as ``plan_block`` router decisions.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py) |
| Source lines | 1051 |
| Owning package | [[Reference/Modules/learnloop/router/_package|learnloop.router]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `build_plan_block_decision(decision: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/router/plan_log.py), line 128) — The ``router_decisions`` row for one plan block decision (pure).
- `log_plan_block_decision(connection: Any, decision: Any) -> str | None` ([source](../../../../../../src/learnloop/router/plan_log.py), line 492) — The daily plan's decision logger: write the ``plan_block`` row, return its id.
- `drawn_lesson_on(connection: Any, block_id: Any, key: str) -> str | None` ([source](../../../../../../src/learnloop/router/plan_log.py), line 549) — The latest decision on this block and follow-up that drew a lesson, or None.
- `held_a_lesson(connection: Any, decision_id: str | None) -> bool` ([source](../../../../../../src/learnloop/router/plan_log.py), line 562) — This decision's support held a lesson offer, so the lesson has already had its chance against what it drew.
- `build_plan_interrupt_decision(decision: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/router/plan_log.py), line 574) — The ``router_decisions`` row of one ``plan_interrupt`` decision (pure).
- `log_plan_interrupt_decision(connection: Any, decision: Mapping[str, Any]) -> str | None` ([source](../../../../../../src/learnloop/router/plan_log.py), line 689) — Write one ``plan_interrupt`` row on the caller's transaction; returns its id.
- `build_followup_decision(decision: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/router/plan_log.py), line 718) — A generated follow-up's ``plan_interrupt`` row: it names the workflow, since no item exists yet.
- `existing_followup_decision(connection: Any, *, block_id: Any, workflow_id: str, redraw_of: Any=None) -> Mapping[str, Any] | None` ([source](../../../../../../src/learnloop/router/plan_log.py), line 832) — The decision this workflow already logged on this block, or None: its immutable receipt.
- `log_followup_decision(connection: Any, decision: Mapping[str, Any]) -> str | None` ([source](../../../../../../src/learnloop/router/plan_log.py), line 845) — Write one generated follow-up's row on the caller's transaction, its card and payloads beside it.
- `learner_probe_receipt_key(factor_id: str) -> str` ([source](../../../../../../src/learnloop/router/plan_log.py), line 871) — One decision per factor: a remounted panel, a second status read and the repair entry all read it back.
- `build_learner_probe_decision(decision: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/router/plan_log.py), line 877) — The learner lane's ``plan_interrupt`` row (pure): the factor's probe offered or not, each option's logged probability its served one (``served_pi``), and the facts and valuation it was drawn on in ``detail``.
- `learner_probe_decision(connection: Any, factor_id: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/router/plan_log.py), line 941) — The learner lane's decision on this factor's probe, or None: ``id``, ``chosen_ref``, ``propensity``, ``chosen_practice_item_id`` and the ``detail`` it was drawn on.
- `automatic_probe_decision(connection: Any, factor_id: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/router/plan_log.py), line 957) — The automatic lane's (generate and serve) committed decision on this factor's probe, or None: ``id``, ``chosen_ref``, ``propensity``.
- `probe_continuation_receipt_key(episode_id: str, observations: int, redraw: int=0) -> str` ([source](../../../../../../src/learnloop/router/plan_log.py), line 979) — One decision per next observation: the episode, how many observations it holds, and how many earlier decisions at that count were answered by a pin that ended unanswered (each such end opens a new boundary).
- `probe_continuation_decisions(connection: Any, episode_id: str, observations: int) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/router/plan_log.py), line 986) — The continuation decisions at this boundary, oldest first: ``id``, ``chosen_ref``, ``propensity``, ``receipt_key``.
- `log_probe_continuation_decision(connection: Any, decision: Mapping[str, Any]) -> str | None` ([source](../../../../../../src/learnloop/router/plan_log.py), line 998) — Write a continuation decision on the caller's transaction (the learner lane's row shape, with its own receipt key, surface and stop option).
- `log_learner_probe_decision(connection: Any, decision: Mapping[str, Any]) -> str | None` ([source](../../../../../../src/learnloop/router/plan_log.py), line 1011) — Write the learner lane's row on the caller's transaction.

### Module constants

- `DECISION_KIND` ([src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py), line 69)
- `SURFACE` ([src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py), line 70)
- `MODE` ([src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py), line 71)
- `CONTINUE_REF` ([src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py), line 72)
- `STOP_REF` ([src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py), line 73)
- `PICK_PREFIX` ([src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py), line 75)
- `FALLBACK_POLICY` ([src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py), line 77)
- `_DETERMINISTIC_TOLERANCE` ([src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py), line 79)
- `MODEL_PAYLOAD_KINDS` ([src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py), line 392)
- `INTERRUPT_KIND` ([src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py), line 517)
- `INSERT_REF` ([src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py), line 518)
- `DECLINE_REF` ([src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py), line 519)
- `OFFER_PREFIX` ([src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py), line 522)
- `NO_INTERVENTION_REF` ([src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py), line 715)
- `LEARNER_PROBE_SURFACE` ([src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py), line 865)
- `PROBE_REF` ([src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py), line 867)
- `NO_PROBE_REF` ([src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py), line 868)
- `PROBE_CONTINUATION_SURFACE` ([src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py), line 974)
- `CONTINUATION_STOP_REF` ([src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py), line 976)

### Explicit exports

`__all__` declares:

- `DECISION_KIND`
- `DECLINE_REF`
- `INSERT_REF`
- `INTERRUPT_KIND`
- `LEARNER_PROBE_SURFACE`
- `NO_PROBE_REF`
- `PROBE_REF`
- `CONTINUATION_STOP_REF`
- `PROBE_CONTINUATION_SURFACE`
- `automatic_probe_decision`
- `build_learner_probe_decision`
- `log_probe_continuation_decision`
- `probe_continuation_decisions`
- `probe_continuation_receipt_key`
- `learner_probe_decision`
- `learner_probe_receipt_key`
- `log_learner_probe_decision`
- `MODEL_PAYLOAD_KINDS`
- `NO_INTERVENTION_REF`
- `build_followup_decision`
- `build_plan_block_decision`
- `log_followup_decision`
- `build_plan_interrupt_decision`
- `drawn_lesson_on`
- `existing_followup_decision`
- `held_a_lesson`
- `log_plan_block_decision`
- `log_plan_interrupt_decision`

## Internal implementation anchors

- `_dumps(value: Any) -> str` ([source](../../../../../../src/learnloop/router/plan_log.py), line 82)
- `_hash(value: Any) -> str` ([source](../../../../../../src/learnloop/router/plan_log.py), line 86)
- `_logging_enabled(config: Any) -> bool` ([source](../../../../../../src/learnloop/router/plan_log.py), line 90)
- `_ledger_present(connection: Any) -> bool` ([source](../../../../../../src/learnloop/router/plan_log.py), line 99)
- `_surface(device: Mapping[str, Any] | None) -> str` ([source](../../../../../../src/learnloop/router/plan_log.py), line 108) — A decision taken under a phone origin records its plan surface (``phone_plan``); every other decision, the desktop's, keeps :data:`SURFACE`.
- `_device_inputs(device: Mapping[str, Any] | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/router/plan_log.py), line 115) — The device rules a phone decision served under (``device_policy``), in its inputs as the phone's queue offers name them.
- `_probability(value: Any) -> float | None` ([source](../../../../../../src/learnloop/router/plan_log.py), line 122)
- `_model_columns(record: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/router/plan_log.py), line 369) — The mixture's model columns (weights, distributions, sensor answers, models, similar decisions, latency, cost; NULL while no model chooses, columns since migration 181) from a router record.
- `_store_payloads(connection: Any, record: Mapping[str, Any], row: Mapping[str, Any]) -> None` ([source](../../../../../../src/learnloop/router/plan_log.py), line 395) — Both models' requests and raw answers, beside the decision (own savepoints).
- `_store_context_vector(connection: Any, record: Mapping[str, Any], row: Mapping[str, Any]) -> None` ([source](../../../../../../src/learnloop/router/plan_log.py), line 419) — The decision's ``decision/context`` vector (computed at prefetch, written after the decision, in its own savepoint; a cache replay never reads).
- `_store_card(connection: Any, decision: Any, row: Mapping[str, Any]) -> None` ([source](../../../../../../src/learnloop/router/plan_log.py), line 451) — The learner-state card the chooser built, beside its decision.
- `_offer_arm(mixture: Mapping[str, Any], candidate_propensity: Any, record: Mapping[str, Any]) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/router/plan_log.py), line 525) — The offer's row among the decision's candidates, when its support holds one (otherwise none, and the candidates are the follow-up's arms alone).
- `_offer_detail(decision: Mapping[str, Any], record: Mapping[str, Any], chosen_ref: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/router/plan_log.py), line 536) — What an offer among the arms adds to a ``plan_interrupt`` row: the offer's record (or why there was none), and on a drawn offer its card and its own block (what the acceptance model and the card read back).
- `_followup_receipt_key(block_id: Any, workflow_id: Any, redraw_of: Any=None) -> str` ([source](../../../../../../src/learnloop/router/plan_log.py), line 826) — ``redraw_of``: the lesson's decision this follow-up lost to; a later decision is a new receipt.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]] — imports `CONTINUE_REF`, `INSERT_REF`, `drawn_lesson_on`, `held_a_lesson`, `log_plan_block_decision`, `log_plan_interrupt_decision`; statically calls `drawn_lesson_on`, `held_a_lesson`, `log_plan_interrupt_decision`
- [[Reference/Modules/learnloop/daily_plan/learner_action|learnloop.daily_plan.learner_action]] — imports `module`; statically calls `_dumps`, `_hash`, `_surface`
- [[Reference/Modules/learnloop/daily_plan/learner_probe|learnloop.daily_plan.learner_probe]] — imports `NO_PROBE_REF`, `PROBE_REF`, `automatic_probe_decision`, `learner_probe_decision`, `log_learner_probe_decision`; statically calls `automatic_probe_decision`, `learner_probe_decision`, `log_learner_probe_decision`
- [[Reference/Modules/learnloop/daily_plan/measurement|learnloop.daily_plan.measurement]] — imports `LEARNER_PROBE_SURFACE`, `PROBE_CONTINUATION_SURFACE`
- [[Reference/Modules/learnloop/daily_plan/probe_continuation|learnloop.daily_plan.probe_continuation]] — imports `CONTINUATION_STOP_REF`, `PROBE_REF`, `log_probe_continuation_decision`, `probe_continuation_decisions`, `probe_continuation_receipt_key`; statically calls `log_probe_continuation_decision`, `probe_continuation_decisions`, `probe_continuation_receipt_key`
- [[Reference/Modules/learnloop/daily_plan/router_chooser|learnloop.daily_plan.router_chooser]] — imports `module`
- [[Reference/Modules/learnloop/diagnosis/causal_orchestrator|learnloop.diagnosis.causal_orchestrator]] — imports `INSERT_REF`, `PROBE_REF`, `automatic_probe_decision`, `learner_probe_decision`; statically calls `automatic_probe_decision`, `learner_probe_decision`
- [[Reference/Modules/learnloop/diagnosis/probe_offer|learnloop.diagnosis.probe_offer]] — imports `PROBE_REF`, `automatic_probe_decision`, `learner_probe_decision`; statically calls `automatic_probe_decision`, `learner_probe_decision`
- [[Reference/Modules/learnloop/followup_run/router|learnloop.followup_run.router]] — imports `existing_followup_decision`, `learner_probe_decision`, `log_followup_decision`; statically calls `existing_followup_decision`, `learner_probe_decision`, `log_followup_decision`
- [[Reference/Modules/learnloop/router/outcomes|learnloop.router.outcomes]] — imports `LEARNER_PROBE_SURFACE`, `PROBE_CONTINUATION_SURFACE`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `parse_utc`, `utc_now_iso`; calls `parse_utc`, `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/embedding_vectors|learnloop.db.stores.embedding_vectors]] — imports `put_vector`; calls `put_vector`
- [[Reference/Modules/learnloop/db/stores/followup_serve|learnloop.db.stores.followup_serve]] — imports `module`; calls `present`
- [[Reference/Modules/learnloop/db/stores/router|learnloop.db.stores.router]] — imports `ROUTER_LOG_VERSION`, `append_router_decision`, `append_router_payload`, `prune_router_payloads`; calls `append_router_decision`, `append_router_payload`, `prune_router_payloads`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/plan_refs|learnloop.plan_refs]] — imports `LESSON_OFFER_PREFIX`, `STOP_FOR_TODAY`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `datetime`, `hashlib`, `json`, `logging`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]], [[Reference/Modules/learnloop/daily_plan/learner_action|learnloop.daily_plan.learner_action]], [[Reference/Modules/learnloop/daily_plan/learner_probe|learnloop.daily_plan.learner_probe]], [[Reference/Modules/learnloop/daily_plan/measurement|learnloop.daily_plan.measurement]], [[Reference/Modules/learnloop/daily_plan/probe_continuation|learnloop.daily_plan.probe_continuation]] and 5 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/probe_router_lanes_helpers.py](../../../../../../tests/probe_router_lanes_helpers.py) — direct import
- [tests/test_daily_plan_owner_decisions.py](../../../../../../tests/test_daily_plan_owner_decisions.py) — direct import
  - `test_router_r1_logs_plan_block_decisions_through_the_boundary_hook`
- [tests/test_data_capture_a5_not_ready_floor.py](../../../../../../tests/test_data_capture_a5_not_ready_floor.py) — direct import
  - `test_the_restraint_keeps_the_floor_on_not_ready_too`
- [tests/test_plan_refs.py](../../../../../../tests/test_plan_refs.py) — direct import
  - `test_the_strings_keep_their_bytes_and_every_layer_reads_the_leafs`
- [tests/test_probe_router_continuation.py](../../../../../../tests/test_probe_router_continuation.py) — direct import
  - `test_a_flat_instrument_the_router_asks_is_admitted_and_served_first_whatever_its_eig`
  - `test_a_replacement_check_keeps_the_decisions_instrument_exclusions`
  - `test_a_router_stop_completes_the_episode_with_its_own_reason`
  - `test_the_router_decides_the_next_observation_once_with_its_exact_served_distribution`
- [tests/test_probe_router_decision_integrity.py](../../../../../../tests/test_probe_router_decision_integrity.py) — direct import
  - `test_r11_a_probe_the_automatic_lane_asked_is_the_factors_one_probe`
  - `test_r11_the_learner_lane_reads_the_automatic_lanes_decision_and_flips_no_coin`
  - `test_r12_the_status_and_its_decision_are_the_shown_factors_never_the_oldest`
  - `test_r17_both_arms_freeze_one_outcome_target_the_factors_learning_object`
  - `test_r20_a_tiny_share_is_still_an_exact_propensity`
  - `test_r4_a_failed_write_never_turns_a_drawn_lesson_into_the_probe`
- [tests/test_probe_router_episode_owner.py](../../../../../../tests/test_probe_router_episode_owner.py) — direct import
  - `test_an_automatic_decision_committed_while_the_learner_lane_values_is_the_factors_one_decision`
- [tests/test_probe_router_fixes_mvp077.py](../../../../../../tests/test_probe_router_fixes_mvp077.py) — direct import
  - `test_r34_a_learned_draw_with_a_tiny_floor_logs_the_exact_share_through_the_persisted_row`
- [tests/test_probe_router_learner_lane.py](../../../../../../tests/test_probe_router_learner_lane.py) — direct import
  - `test_a_learned_probe_is_an_option_of_the_mix_and_no_coin_is_flipped`
  - `test_a_status_read_decides_once_and_a_reread_draws_nothing_and_writes_no_receipt`
  - `test_a_zero_share_never_offers_an_unlearned_probe_and_writes_no_assignment`
  - `test_an_unlearned_probe_is_offered_only_by_the_coin_with_its_exact_propensity`
- [tests/test_probe_router_replay.py](../../../../../../tests/test_probe_router_replay.py) — direct import
  - `test_a_predecessor_decisions_pin_answered_after_activation_rebuilds_to_the_live_rows`

## Modification guidance

- Make changes here when the responsibility remains plan log within learnloop.router; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/router/plan_log.py](../../../../../../src/learnloop/router/plan_log.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
