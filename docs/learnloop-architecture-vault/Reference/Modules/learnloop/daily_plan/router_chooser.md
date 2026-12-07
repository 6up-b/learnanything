---
title: "learnloop.daily_plan.router_chooser"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/daily_plan/router_chooser.py"
source_paths:
  - "src/learnloop/daily_plan/router_chooser.py"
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
  - "learnloop.daily_plan.router_chooser module"
  - "src/learnloop/daily_plan/router_chooser.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-daily-plan"
---

# `learnloop.daily_plan.router_chooser`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/daily_plan/_package|learnloop.daily_plan]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.daily_plan.router_chooser` exists within [[Reference/Modules/learnloop/daily_plan/_package|learnloop.daily_plan]] to own the behavior summarized by its module contract: Router R2b + R2c: the mixture chooser and the restraint gate on Today.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/daily_plan/router_chooser.py](../../../../../../src/learnloop/daily_plan/router_chooser.py) |
| Source lines | 1049 |
| Owning package | [[Reference/Modules/learnloop/daily_plan/_package|learnloop.daily_plan]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `router_settings(config: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 107) — The router settings a decision's key and record carry.
- `support_order(state: PlanState, candidates: Sequence[BlockCandidate], staged_id: str, *, k: int, stop_offered: bool, ties_only: bool) -> list[str]` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 131) — The top-k options in the deterministic order of plan §3.3 item 3.
- `favoured_option(distribution: Mapping[str, float] | None) -> str | None` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 171) — The one option a model's distribution puts the most on (None on a tie at the top).
- `class RouterChooser` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 411) — ``router_mixture_v1``: the logged model mixture over the staged frame's candidates.
  - `scope(self) -> str` (line 429; public)
  - `_now_iso(self) -> str` (line 432; internal)
  - `choose(self, state: PlanState, feasible: Sequence[BlockCandidate]) -> BlockChoice` (line 437; public)
  - `_noting(self, entry: Any, decide: Callable[[], BlockChoice], extra: Mapping[str, Mapping[str, Any]] | None=None, *, as_of: str | None=None) -> BlockChoice` (line 498; internal) — The decision proper.
  - `_freeze_objective(self, record: dict[str, Any], staged: BlockChoice, feasible: Sequence[BlockCandidate], support: Sequence[str]) -> None` (line 517; internal) — Data capture A2: the objective the arms are evaluated on, frozen from pre-draw inputs only, just before the draw (a read whose models are still out reaches neither).
  - `_start(self, key: str, state: PlanState, feasible: Sequence[BlockCandidate], support: Sequence[str], by_id: Mapping[str, BlockCandidate], ready: tuple[str, ...]) -> Prefetch` (line 527; internal)
  - `_decide(self, entry: Prefetch, state: PlanState, staged: BlockChoice, record: dict[str, Any], support: Sequence[str], by_id: Mapping[str, BlockCandidate], readiness: Mapping[str, str | None], settings: Mapping[str, Any], *, decided_by: str='mixture') -> BlockChoice` (line 556; internal)
- `class RestraintOutcome` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 667) — A follow-up's ``plan_interrupt`` decision, made outside any write.
  - `insert(self) -> bool` (line 680; public)
  - `wait(self) -> bool` (line 684; public)
- `class RestraintGate` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 689) — ``plan_interrupt``: insert a placeable mid-block follow-up now, or let it wait.
  - `scope(self) -> str` (line 702; public)
  - `refusals(self, item: Any) -> tuple[dict[str, Any], ...]` (line 705; public) — The P4 constraint engine's named refusals of one follow-up (none: placeable).
  - `declined(refusals: Sequence[Mapping[str, Any]]) -> RestraintOutcome` (line 711; public) — A refused follow-up's deterministic ``decline`` (no model is asked).
  - `_refusals(self, item: Any) -> tuple[dict[str, Any], ...]` (line 721; internal)
  - `decide(self, record: Any, current: Any, item: Any, *, wait_feasible: bool=True) -> RestraintOutcome` (line 731; public) — The decision for one follow-up the rules would place now (raises :class:`DecisionPending` on a read whose models are still out).
  - `_state(self, record: Any, current: Any, item: Any) -> tuple[PlanState, list[BlockCandidate]]` (line 821; internal)
  - `_start(self, key: str, state: PlanState, candidates: list[BlockCandidate], item: Any, ready: tuple[str, ...]) -> Prefetch` (line 846; internal)
- `class FollowupGate(RestraintGate)` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 900) — FG1 §5: whether and when, before any item exists.
  - `_support(self, *, wait_feasible: bool) -> list[str]` (line 909; internal)
  - `_followup_state(self, record: Any, current: Any, workflow: Mapping[str, Any]) -> tuple[PlanState, list[BlockCandidate]]` (line 912; internal)
  - `decide_followup(self, record: Any, current: Any, workflow: Mapping[str, Any], *, wait_feasible: bool, facts: Sequence[str]=()) -> RestraintOutcome` (line 938; public) — The draw; raises nothing: failed models give their weight to the staged rule.
  - `_start_followup(self, key: str, state: PlanState, candidates: list[BlockCandidate], workflow: Mapping[str, Any], ready: tuple[str, ...], support: Sequence[str], facts: Sequence[str]) -> Prefetch` (line 1007; internal)

### Module constants

- `LOG` ([src/learnloop/daily_plan/router_chooser.py](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 91)
- `CHOOSER_NAME` ([src/learnloop/daily_plan/router_chooser.py](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 93)
- `MODE` ([src/learnloop/daily_plan/router_chooser.py](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 94)
- `KEY_VERSION` ([src/learnloop/daily_plan/router_chooser.py](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 95)
- `INSERT_NOW` ([src/learnloop/daily_plan/router_chooser.py](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 96)
- `NO_INTERVENTION` ([src/learnloop/daily_plan/router_chooser.py](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 877)

### Explicit exports

`__all__` declares:

- `CHOOSER_NAME`
- `FollowupGate`
- `INSERT_NOW`
- `NO_INTERVENTION`
- `MODE`
- `RestraintGate`
- `RestraintOutcome`
- `RouterChooser`
- `router_settings`
- `support_order`

## Internal implementation anchors

- `_canonical(value: Any) -> str` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 99)
- `_hash(value: Any) -> str` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 103)
- `_latest_attempt(repository: Any) -> str | None` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 123)
- `_rule_sentence(candidate: BlockCandidate | None, state: PlanState) -> tuple[str, str]` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 181)
- `_option(candidate: BlockCandidate, titles: Mapping[str, str]) -> rq.BlockOption` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 190)
- `_run_components(runtime: RouterRuntime, entry: Prefetch, vault: Any, repository: Any, request: Any, parse: Mapping[str, Any], card_hash: str | None) -> None` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 206) — Ask every component of ``entry`` (the Decider on this thread, the LLM on its own).
- `_block_job(entry: Prefetch, *, runtime: RouterRuntime, vault: Any, sqlite_path: Any, session_id: str | None, plan_id: str | None) -> None` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 257)
- `_restraint_job(entry: Prefetch, *, runtime: RouterRuntime, vault: Any, sqlite_path: Any) -> None` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 290)
- `_await(runtime: RouterRuntime, entry: Prefetch, *, may_defer: bool, timeout: float) -> None` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 309)
- `_results(entry: Prefetch, readiness: Mapping[str, str | None]) -> dict[str, ComponentResult]` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 318)
- `_payloads(results: Mapping[str, ComponentResult]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 326)
- `class _Card` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 337)
- `_build_card(builder: CardBuilder | None, state: PlanState, feasible: Sequence[BlockCandidate]) -> _Card` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 346)
- `_card_fields(card: _Card) -> dict[str, Any]` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 359)
- `_packet_inputs(results: Mapping[str, ComponentResult], card: _Card, *, llm_card: Mapping[str, Any] | None=None, extra: Mapping[str, Any] | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 365) — What each model call of the decision was shown and which operations the router started for it (evidence packets EP2, ``db.stores.packets.call_inputs``), computed here: after the decision took its answers, before the block's write opens, so no hashing sits ahead of a request or i…
- `class _NoModels` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 397) — A decision no model is asked about: the prefetch's shape with no job (data capture A5).
- `_followup_job(entry: Prefetch, *, runtime: RouterRuntime, vault: Any, sqlite_path: Any) -> None` ([source](../../../../../../src/learnloop/daily_plan/router_chooser.py), line 880)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/objective_chooser|learnloop.daily_plan.objective_chooser]] — imports `FollowupGate`, `INSERT_NOW`, `NO_INTERVENTION`, `RestraintGate`, `RestraintOutcome`, `RouterChooser`, `_NoModels`, `_await`, `_build_card`, `_card_fields`, `_hash`, `_latest_attempt`, `_option`, `_packet_inputs`, `_payloads`, `_rule_sentence`, `_run_components`, `router_settings`, `support_order`; statically calls `RestraintOutcome`, `_NoModels`, `_await`, `_build_card`, `_card_fields`, `_hash`, `_latest_attempt`, `_option`, `_packet_inputs`, `_payloads`, `_rule_sentence`, `_run_components`, `router_settings`, `support_order`
- [[Reference/Modules/learnloop/daily_plan/objective_job|learnloop.daily_plan.objective_job]] — imports `_NoModels`, `_await`; statically calls `_NoModels`, `_await`
- [[Reference/Modules/learnloop/daily_plan/objective_seeds|learnloop.daily_plan.objective_seeds]] — imports `_hash`; statically calls `_hash`
- [[Reference/Modules/learnloop/daily_plan/policy|learnloop.daily_plan.policy]] — imports `RestraintGate`, `RouterChooser`; statically calls `RestraintGate`, `RouterChooser`
- [[Reference/Modules/learnloop/followup_run/router|learnloop.followup_run.router]] — imports `FollowupGate`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `probe_router_fixes_on`; calls `probe_router_fixes_on`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/daily_plan/chooser|learnloop.daily_plan.chooser]] — imports `unspent_share`; calls `unspent_share`
- [[Reference/Modules/learnloop/daily_plan/measurement|learnloop.daily_plan.measurement]] — imports `module`; calls `freeze`
- [[Reference/Modules/learnloop/daily_plan/router_retrieval|learnloop.daily_plan.router_retrieval]] — imports `module`; calls `prepare`
- [[Reference/Modules/learnloop/daily_plan/router_runtime|learnloop.daily_plan.router_runtime]] — imports `ANSWERED`, `ComponentResult`, `DECIDER`, `INVALID`, `LLM`, `NOT_READY`, `Prefetch`, `RECEIPT_OWNER`, `RouterRuntime`, `call_decider`, `call_llm`, `note_failure`, `seen`, `wall_now`; calls `ComponentResult`, `note_failure`, `seen`, `wall_now`
- [[Reference/Modules/learnloop/daily_plan/staged_frame|learnloop.daily_plan.staged_frame]] — imports `CardBuilder`, `StagedChooser`; calls `StagedChooser`
- [[Reference/Modules/learnloop/daily_plan/types|learnloop.daily_plan.types]] — imports `BlockCandidate`, `BlockChoice`, `CONTINUE_CURRENT`, `DecisionPending`, `LANES`, `PlanState`, `STOP_FOR_TODAY`, `STOP_OFFER_MINUTES`; calls `BlockCandidate`, `BlockChoice`, `DecisionPending`, `PlanState`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/db/stores/packets|learnloop.db.stores.packets]] — imports `call_inputs`, `policy_card_inputs`; calls `call_inputs`, `policy_card_inputs`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/router/mixture|learnloop.router.mixture]] — imports `module`; calls `component_distributions`, `draw`, `effective_weights`, `fallback_label`
- [[Reference/Modules/learnloop/router/plan_log|learnloop.router.plan_log]] — imports `module`
- [[Reference/Modules/learnloop/router/requests|learnloop.router.requests]] — imports `module`; calls `BlockOption`, `BoundaryRequest`, `RestraintRequest`, `SensorTopic`, `evidence_from_card`, `option_description`, `parse_decider_restraint`, `parse_llm_restraint`, `state_text`
- [[Reference/Modules/learnloop/router/why|learnloop.router.why]] — imports `module`; calls `model_why`, `rationale_guard`, `sentence`, `stop_code`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextvars`, `dataclasses`, `functools`, `hashlib`, `json`, `logging`, `threading`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/objective_chooser|learnloop.daily_plan.objective_chooser]], [[Reference/Modules/learnloop/daily_plan/objective_job|learnloop.daily_plan.objective_job]], [[Reference/Modules/learnloop/daily_plan/objective_seeds|learnloop.daily_plan.objective_seeds]], [[Reference/Modules/learnloop/daily_plan/policy|learnloop.daily_plan.policy]], [[Reference/Modules/learnloop/followup_run/router|learnloop.followup_run.router]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/followup_router_helpers.py](../../../../../../tests/followup_router_helpers.py) — direct import
- [tests/identity_pins_helpers.py](../../../../../../tests/identity_pins_helpers.py) — direct import
- [tests/test_action_kinds_complete.py](../../../../../../tests/test_action_kinds_complete.py) — direct import
  - `test_a_plan_candidates_trace_label_and_reversibility`
  - `test_stops_trace_label_and_support`
- [tests/test_carried_valuation_lifecycle.py](../../../../../../tests/test_carried_valuation_lifecycle.py) — direct import
- [tests/test_check_credit_activation.py](../../../../../../tests/test_check_credit_activation.py) — direct import
- [tests/test_data_capture_a5_not_ready_floor.py](../../../../../../tests/test_data_capture_a5_not_ready_floor.py) — direct import
  - `test_the_restraint_keeps_the_floor_on_not_ready_too`
- [tests/test_followup_router.py](../../../../../../tests/test_followup_router.py) — direct import
  - `test_data_captures_objective_is_frozen_for_every_arm`
  - `test_no_intervention_sits_in_the_mixture_with_its_floor`
  - `test_outcome_joins_follow_the_binding`
  - `test_the_binding_is_appended_and_the_row_stays_as_it_was`
  - `test_the_decision_line_says_what_the_screen_should`
  - `test_the_decision_row_is_itemless_and_names_the_workflow`
  - `test_waiting_is_out_of_the_support_when_there_is_no_room`
  - `test_with_no_binding_a_decision_has_no_action_to_follow`
- [tests/test_ih2_lessons_compete.py](../../../../../../tests/test_ih2_lessons_compete.py) — direct import
  - `test_a_lesson_win_after_a_miss_generates_nothing_and_the_offer_page_opens_from_next`
  - `test_a_probe_whose_decision_already_beat_the_lesson_is_not_contested_twice`
  - `test_a_probe_win_after_a_miss_generates_and_serves_as_before`
  - `test_a_question_not_yet_written_takes_the_probe_interface_only_with_the_lesson_in_the_support`
  - `test_no_lesson_available_the_followup_decision_is_the_predecessors`
  - `test_not_now_after_a_miss_goes_back_to_a_new_decision_and_the_block_resumes`
  - `test_off_or_below_the_tag_the_followup_decision_is_the_predecessors`
  - `test_the_followup_decision_values_the_unwritten_probe_with_the_probe_interface`
  - `test_the_journey_on_a_real_miss_lesson_then_not_now_then_the_question`
  - `test_the_need_paths_mid_block_decision_gains_the_lesson_arm`
  - `test_with_no_room_to_wait_a_lesson_makes_it_a_real_draw_and_with_none_it_stays_deterministic`
- [tests/test_ih2_offer_ceiling_and_unseen.py](../../../../../../tests/test_ih2_offer_ceiling_and_unseen.py) — direct import
  - `test_a_followups_draw_stands_only_while_no_offer_has_been_drawn_since`
  - `test_a_need_followups_draw_stands_at_the_boundary`
  - `test_an_offer_drawn_after_the_followups_decision_is_contested`
- [tests/test_ih2_one_open_offer.py](../../../../../../tests/test_ih2_one_open_offer.py) — direct import
  - `test_a_job_that_draws_the_followup_leaves_the_read_offer_alone`
  - `test_at_most_one_open_offer_across_read_and_job_interleavings`
- [tests/test_ih_numeric_seed.py](../../../../../../tests/test_ih_numeric_seed.py) — direct import
  - `test_the_need_paths_decision_with_no_lesson_seeds_from_its_identity`
  - `test_the_workflows_arm_with_no_room_to_wait_seeds_from_its_identity`
  - `test_the_workflows_decision_with_no_lesson_keeps_the_predecessors_identity`
- [tests/test_post_miss_choice.py](../../../../../../tests/test_post_miss_choice.py) — direct import
  - `test_a_yes_no_answer_is_two_arms_and_keeps_its_words_whatever_it_answered`
  - `test_an_answer_the_mix_cannot_use_fails_its_policy_and_moves_its_share`
  - `test_the_choice_reads_only_its_inputs_and_draws_only_from_its_seed`
- [tests/test_probe_router.py](../../../../../../tests/test_probe_router.py) — direct import
  - `test_at_the_tag_a_lesson_is_drawn_against_no_intervention_and_the_probe_only_by_the_coin`
  - `test_at_the_tag_a_zero_share_never_asks_and_writes_no_assignment`
  - `test_at_the_tag_an_unwritten_probe_is_not_an_option_of_either_policy`
  - `test_at_the_tag_no_room_to_wait_no_longer_forces_the_probe`
  - `test_at_the_tag_the_coin_asks_the_probe_now_with_its_exact_propensity`
  - `test_at_the_tag_the_lane_logs_the_coin_with_its_decision`
  - `test_at_the_tag_with_no_plan_the_coin_can_ask_and_the_probe_is_written`
  - `test_at_the_tag_with_no_plan_the_coin_decides_and_the_decision_is_logged`
  - `test_below_the_tag_the_plan_keeps_the_predecessors_three_arms_and_forced_probe`
  - `test_the_coin_serves_the_probe_below_the_share_and_the_mix_otherwise`
  - `test_the_served_distribution_is_exact_and_sums_to_one`
- [tests/test_probe_router_authority.py](../../../../../../tests/test_probe_router_authority.py) — direct import
  - `test_f_a_retry_on_a_plan_reuses_the_logged_draw`
  - `test_f_no_intervention_settles_and_releases_with_nothing_generated`
  - `test_f_on_a_plan_the_router_draws_once_over_its_arms_and_a_lesson_at_the_same_boundary`
  - `test_f_the_mid_block_restraint_forces_now_with_no_room_and_draws_two_arms_otherwise`
  - `test_f_with_no_room_to_wait_the_probe_is_forced_unless_a_lesson_contests_it`
- [tests/test_probe_router_decision_integrity.py](../../../../../../tests/test_probe_router_decision_integrity.py) — direct import
  - `test_r2_the_trace_names_the_probe_the_coin_asked_at_its_served_probability`
  - `test_r4_a_failed_write_never_turns_a_drawn_lesson_into_the_probe`
  - `test_r4_a_refused_assignment_rolls_the_decision_back_and_no_probe_is_asked`
  - `test_r4_with_logging_off_the_coins_probe_is_not_asked`
  - `test_r5_with_the_objective_off_the_old_gate_never_draws_the_unwritten_probe`
- [tests/test_refusal_records.py](../../../../../../tests/test_refusal_records.py) — direct import
  - `test_the_follow_up_gates_decision_names_its_rule_arms_and_components`
- [tests/test_ro0_codex_review.py](../../../../../../tests/test_ro0_codex_review.py) — direct import
- [tests/test_ro5_landing.py](../../../../../../tests/test_ro5_landing.py) — direct import
  - `test_r5_1_at_the_tag_fg1s_gate_is_the_two_policy_mix_with_its_trace`
  - `test_r5_1_no_room_to_wait_asks_now_deterministically_and_asks_no_model`
  - `test_r5_1_with_the_objective_off_fg1s_gate_is_unchanged`
  - `test_r8_each_arm_can_be_drawn_with_its_logged_probability_and_no_intervention_serves_no_probe`

## Modification guidance

- Make changes here when the responsibility remains router chooser within learnloop.daily_plan; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/daily_plan/router_chooser.py](../../../../../../src/learnloop/daily_plan/router_chooser.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
