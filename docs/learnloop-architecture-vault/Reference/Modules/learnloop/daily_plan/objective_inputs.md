---
title: "learnloop.daily_plan.objective_inputs"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/daily_plan/objective_inputs.py"
source_paths:
  - "src/learnloop/daily_plan/objective_inputs.py"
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
  - "learnloop.daily_plan.objective_inputs module"
  - "src/learnloop/daily_plan/objective_inputs.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-daily-plan"
---

# `learnloop.daily_plan.objective_inputs`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/daily_plan/_package|learnloop.daily_plan]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.daily_plan.objective_inputs` exists within [[Reference/Modules/learnloop/daily_plan/_package|learnloop.daily_plan]] to own the behavior summarized by its module contract: Router objective RO4 (spec §8.1, §8.4-§8.6): the frozen belief one block decision values its candidates on.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/daily_plan/objective_inputs.py](../../../../../../src/learnloop/daily_plan/objective_inputs.py) |
| Source lines | 897 |
| Owning package | [[Reference/Modules/learnloop/daily_plan/_package|learnloop.daily_plan]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `plan_minutes(repository: Any, plan_id: str | None) -> tuple[float, str]` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 80) — ``m̄`` and where it came from (the plan's remembered minutes: the learner's choice, carried, or a default).
- `decision_reads() -> Iterator[None]` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 330) — Router speed, item 2: inside, every :func:`build` of one decision (the prefetch job's card build for the LLM policy's reference row, then the numeric policy's) on the same vault, database and ``now`` shares one read of the combiner's fit **while no write has been committed to th…
- `population(vault: Any, repository: Any, now_iso: str) -> dict[str, float]` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 454) — §8.7's population at ``now_iso`` with each LO's undated density: the active goals' scopes and the retention commitments (LOs with FSRS memory), never the candidates (RO5's checks draw over it, the traces' uses freeze it).
- `check_eligible_items(vault: Any, repository: Any, los: Sequence[str], exclude: Any=(), *, now: datetime) -> dict[str, list[str]]` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 485) — RO5 §9 item 2's eligibility rule, per LO in id order: unseen (never attempted), unrevealed (no reveal row at all), unassisted so far (no help row), not exam-reserved, held out or protected, nor in any routine serving exclusion, and servable (the delayed checks' candidate rule).
- `check_sensors(vault: Any, repository: Any, lo: str, now_iso: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 515) — RO5: a topic's sensors at a randomized check's administration (§9 item 7: the combiner is fitted on these against the check's outcome): AD's predictive on the logit scale and the FSRS retrievability of the LO's practised items (the decisions' own reads).
- `action_for(vault: Any, repository: Any, candidate: BlockCandidate, *, practiced: set[str], spread: float) -> OT.Action` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 612) — §8.1's interface for one candidate block.
- `build(vault: Any, repository: Any, *, state: PlanState, support: Sequence[str], candidates: Mapping[str, BlockCandidate], now_iso: str, kappa0: float=0.0, kappa_how: str='unset', sequences: Mapping[str, Sequence[BlockCandidate]] | None=None) -> tuple[OT.Inputs, list[OT.Action], dict[str, Any]]` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 695) — The decision's frozen inputs, its actions in support order, and the sources the trace records.

### Module constants

- `LOG` ([src/learnloop/daily_plan/objective_inputs.py](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 47)
- `TOPIC_LIMIT` ([src/learnloop/daily_plan/objective_inputs.py](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 50)
- `RETURN_GAP_LIMIT` ([src/learnloop/daily_plan/objective_inputs.py](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 52)
- `DURATION_LIMIT` ([src/learnloop/daily_plan/objective_inputs.py](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 53)
- `_PROBE_MODES` ([src/learnloop/daily_plan/objective_inputs.py](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 54)
- `FOLLOWUP_PROBE_NOTE` ([src/learnloop/daily_plan/objective_inputs.py](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 56)
- `OFFER_DECLINED_STEPS` ([src/learnloop/daily_plan/objective_inputs.py](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 58)
- `_DECISION_READS` ([src/learnloop/daily_plan/objective_inputs.py](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 326)
- `MISS_CAUSE_SOURCE` ([src/learnloop/daily_plan/objective_inputs.py](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 667)

### Explicit exports

`__all__` declares:

- `DURATION_LIMIT`
- `RETURN_GAP_LIMIT`
- `TOPIC_LIMIT`
- `action_for`
- `build`
- `plan_minutes`

## Internal implementation anchors

- `_lessons_on(config: Any) -> bool` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 61) — Teacher TE3b (spec_teacher_v1 rev 5 §15.1a): at its tag with its switch on, lessons' active minutes count on the objective's clock (``price.activity_spans``) and LOs with a pending lesson delayed check join §8.7's population; off, or below the tag, mvp-0.52 exactly.
- `_logit(p: float) -> float` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 71)
- `_days(later: datetime, earlier: datetime) -> float` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 76)
- `_goal_uses(vault: Any, repository: Any, now: datetime) -> tuple[dict[str, float], list[OT.DatedUse], dict[str, Any], list[str]]` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 92)
- `_practiced(connection: Any, vault: Any) -> tuple[dict[str, list[dict[str, Any]]], list[str]]` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 121)
- `_mastery(connection: Any, los: Sequence[str]) -> dict[str, tuple[float, float]]` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 138)
- `_ad(vault: Any, repository: Any, los: Sequence[str], *, learning_moments: bool=False, eta_moments: bool=False) -> dict[str, Any]` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 147)
- `_return_gaps(connection: Any, gap_minutes: float) -> list[float]` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 165)
- `_stop_accept(connection: Any, prior: tuple[float, float]) -> tuple[tuple[float, float], dict[str, int]]` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 177) — §4 row 7: an offered stop the learner took (an end, ``offered_stop_accepted``) or overrode (a ``stop_response``); Beta(a + taken, b + overridden).
- `_learning(ad: Mapping[str, Any], fitted: bool, gamma_prior: Any, reading_priors: Any, dose_scales: Any) -> OT.Learning` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 195) — AD's learning parameters for the rollouts: RO4's prior means and variances, or (RO5 §9 item 7, at the tag with ``fitted_models``) the subject view's fitted posterior moments of ``γ`` and the reading curve, each parameter falling back to its prior where AD has none.
- `_lesson_curve(read: Any) -> ADL.LessonCurve | None` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 216) — Teacher TE3a (spec_teacher_v1 rev 5 §14.2): the lesson interface's effect, AD's ``landed`` curve as ``decision_state_fields`` read it through AD's read-only entry (present only at TE3a's tag with its switch on; absent: RO4's placeholder).
- `_ad_link(vault: Any) -> ADL.AdLink | None` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 240) — The follow-up batch's landing ruling R9: AD's own predicted success (its lapse, its residual spread and its Gauss-Hermite rule, read from AD's model) at the batch's tag with ``[router_objective] ad_predictive_link``; None (mvp-0.49's ``σ``) below it or off.
- `_combiner_prior(vault: Any, **fields: Any) -> M.Combiner` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 256) — The combiner's labelled prior: the follow-up batch's landing ruling R6 makes it monotone in ability at its tag (``memory.FORM_MONOTONE``, the fit in the same form); below it, RO4's linear one.
- `class _DecisionReads` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 267) — One decision's held reads (:func:`decision_reads`) and, per database, a read-only watcher connection whose ``PRAGMA data_version`` moves whenever another connection commits (Codex review F2; the pattern of ``reading_choice.fingerprint``).
- `_file_identity(database: str) -> tuple[int, int] | None` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 316)
- `_combiner(repository: Any, now_iso: str, vault: Any=None) -> M.Combiner` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 355) — RO5 §9 item 7: the memory model's Bayesian logistic combination fitted on resolved randomized checks (each check's sensors frozen at its administration against §6.2's label); with none resolved, the labelled prior.
- `_combiner_read(repository: Any, now_iso: str, vault: Any=None) -> M.Combiner` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 380) — :func:`_combiner`'s read.
- `_combiner_with_traces(vault: Any, repository: Any, now_iso: str, check_rows: list[tuple[float, Any, int]], check_attempts: set[str]) -> M.Combiner` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 410) — The follow-up batch's item 2 (RO4's item 6): the checks' rows plus the traces' frozen sensors joined to resolved cold outcomes (``router_objective.combiner_data``: RO2's resolver, per protocol, as of ``now_iso`` through the availability predicate), refitted with the labelled pri…
- `_pending_lesson_check_los(connection: Any, vault: Any, now_iso: str) -> list[str]` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 470) — Teacher TE3b (spec_teacher_v1 rev 5 §15.1a, owner decision 5): at its tag with its switch on, the LOs with a pending lesson delayed check as of the decision are retention commitments of §8.7's population (at their undated density, after the goals' scopes and the practised LOs: a…
- `_return_model(connection: Any, config: Any) -> tuple[tuple[float, float] | None, dict[str, Any] | None]` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 547) — RO5 §9 item 1: stop's return model, from the sessions a stop coin was drawn in.
- `_duration_spread(connection: Any) -> tuple[float, int]` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 571) — The pooled spread of the learner's own durations on the log scale (none observed: 0, the mean only).
- `_reading_los(vault: Any, repository: Any, candidate: BlockCandidate) -> tuple[str, ...]` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 582)
- `_reading_los_outside_ad(vault: Any, repository: Any, reading: Any) -> tuple[str, ...]` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 602) — AD off: no AD operation, no reading curve; the plan's own mapping (the raw-loading wrapper, as every caller outside AD).
- `_miss_cause(connection: Any, config: Any, learning_object_ids: Sequence[str], now_iso: str, vault: Any=None, repository: Any=None) -> dict[str, dict[str, Any]] | None` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 670) — SG1: the candidate topics' miss-cause sensor (:func:`learnloop.router_objective.miss_cause.sensor`), or None off or below the tag (nothing is read).
- `_step(action: OT.Action) -> OT.Action` ([source](../../../../../../src/learnloop/daily_plan/objective_inputs.py), line 688) — A block as one step of a sequence: a probe step is its observation alone (what follows it in the sequence, then the tail, is what uses the information), never a nested repair bundle.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]] — imports `_PROBE_MODES`, `module`; statically calls `check_eligible_items`, `check_sensors`, `population`
- [[Reference/Modules/learnloop/daily_plan/learner_probe|learnloop.daily_plan.learner_probe]] — imports `module`; statically calls `build`
- [[Reference/Modules/learnloop/daily_plan/objective_chooser|learnloop.daily_plan.objective_chooser]] — imports `module`; statically calls `_lessons_on`, `build`

### Repository tooling consumers

- [scripts/check_credit_report.py](../../../../../../scripts/check_credit_report.py); calls `build`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/adaptive_difficulty/history_resolve|learnloop.adaptive_difficulty.history_resolve]] — imports `resolve_curves`; calls `resolve_curves`
- [[Reference/Modules/learnloop/adaptive_difficulty/model|learnloop.adaptive_difficulty.model]] — imports `module`
- [[Reference/Modules/learnloop/adaptive_difficulty/priors|learnloop.adaptive_difficulty.priors]] — imports `COLD_START_VARIANCE`, `DOSE_SCALES`, `GAMMA_PRIOR`, `READING_PRIORS`, `module`
- [[Reference/Modules/learnloop/adaptive_difficulty/readiness|learnloop.adaptive_difficulty.readiness]] — imports `decision_state_fields`; calls `decision_state_fields`
- [[Reference/Modules/learnloop/adaptive_difficulty/reading|learnloop.adaptive_difficulty.reading]] — imports `section_learning_objects`; calls `section_learning_objects`
- [[Reference/Modules/learnloop/adaptive_difficulty/reading_cache|learnloop.adaptive_difficulty.reading_cache]] — imports `job_scope`; calls `job_scope`
- [[Reference/Modules/learnloop/adaptive_difficulty/switches|learnloop.adaptive_difficulty.switches]] — imports `ad_enabled`; calls `ad_enabled`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `parse_utc`; calls `parse_utc`
- [[Reference/Modules/learnloop/daily_plan/lesson_offer|learnloop.daily_plan.lesson_offer]] — imports `action_inputs`; calls `action_inputs`
- [[Reference/Modules/learnloop/daily_plan/types|learnloop.daily_plan.types]] — imports `BlockCandidate`, `FOLLOWUP_CONTEST_NOTE`, `PlanState`, `STOP_FOR_TODAY`
- [[Reference/Modules/learnloop/db/attempt_availability|learnloop.db.attempt_availability]] — imports `known_at`; calls `known_at`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; calls `pending_delayed_checks`
- [[Reference/Modules/learnloop/db/stores/reveal_verdicts|learnloop.db.stores.reveal_verdicts]] — imports `connection_knowledge`; calls `connection_knowledge`
- [[Reference/Modules/learnloop/delayed_checks|learnloop.delayed_checks]] — imports `module`; calls `candidates`
- [[Reference/Modules/learnloop/diagnosis/probe_episodes|learnloop.diagnosis.probe_episodes]] — imports `effective_posterior_reader`; calls `effective_posterior_reader`
- [[Reference/Modules/learnloop/goals/goal_projection|learnloop.goals.goal_projection]] — imports `resolve_goal_scope`; calls `resolve_goal_scope`
- [[Reference/Modules/learnloop/goals/use_weights|learnloop.goals.use_weights]] — imports `for_goal`; calls `for_goal`
- [[Reference/Modules/learnloop/learner_protection|learnloop.learner_protection]] — imports `withheld_items`; calls `withheld_items`
- [[Reference/Modules/learnloop/params/fitted_params|learnloop.params.fitted_params]] — imports `resolve_fsrs_weights`; calls `resolve_fsrs_weights`
- [[Reference/Modules/learnloop/router_objective/ad_link|learnloop.router_objective.ad_link]] — imports `module`; calls `AdLink`, `LessonCurve`
- [[Reference/Modules/learnloop/router_objective/checks|learnloop.router_objective.checks]] — imports `module`; calls `resolve`
- [[Reference/Modules/learnloop/router_objective/combiner_data|learnloop.router_objective.combiner_data]] — imports `module`; calls `groups`, `rows`
- [[Reference/Modules/learnloop/router_objective/memory|learnloop.router_objective.memory]] — imports `module`; calls `Combiner`, `fit_combiner`, `monotone_prior`
- [[Reference/Modules/learnloop/router_objective/miss_cause|learnloop.router_objective.miss_cause]] — imports `module`; calls `sensor`, `value_inputs`
- [[Reference/Modules/learnloop/router_objective/price|learnloop.router_objective.price]] — imports `module`; calls `session_active_minutes`
- [[Reference/Modules/learnloop/router_objective/stop_coin|learnloop.router_objective.stop_coin]] — imports `module`; calls `fit_return_slope`, `return_rows`
- [[Reference/Modules/learnloop/router_objective/types|learnloop.router_objective.types]] — imports `module`; calls `Action`, `CauseSplit`, `DatedUse`, `Inputs`, `Learning`, `Price`, `Topic`, `is_offer_subtype`
- [[Reference/Modules/learnloop/router_objective_switches|learnloop.router_objective_switches]] — imports `fitted_models_on`, `followup_on`, `lesson_offers_on`, `miss_cause_in_value_on`, `miss_cause_sensor_on`, `monotone_combiner_on`, `stop_coin_rate`; calls `fitted_models_on`, `followup_on`, `lesson_offers_on`, `miss_cause_in_value_on`, `miss_cause_sensor_on`, `monotone_combiner_on`, `stop_coin_rate`
- [[Reference/Modules/learnloop/scheduling/fsrs|learnloop.scheduling.fsrs]] — imports `retrievability_array`; calls `retrievability_array`
- [[Reference/Modules/learnloop/scheduling/serving_exclusions|learnloop.scheduling.serving_exclusions]] — imports `routine_serving_exclusions`; calls `routine_serving_exclusions`
- [[Reference/Modules/learnloop/section_map|learnloop.section_map]] — imports `learning_objects_for_section`; calls `learning_objects_for_section`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `items_shown`; calls `items_shown`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `contextvars`, `dataclasses`, `datetime`, `logging`, `math`, `os`, `pathlib`, `sqlite3`, `statistics`, `threading`, `typing`
- Third party: `numpy`

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]], [[Reference/Modules/learnloop/daily_plan/learner_probe|learnloop.daily_plan.learner_probe]], [[Reference/Modules/learnloop/daily_plan/objective_chooser|learnloop.daily_plan.objective_chooser]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_action_kinds_complete.py](../../../../../../tests/test_action_kinds_complete.py) — direct import
  - `test_a_plan_candidate_reaches_its_kind_through_production_dispatch`
- [tests/test_check_credit_activation.py](../../../../../../tests/test_check_credit_activation.py) — direct import
  - `test_both_tags_the_offer_record_and_its_action`
- [tests/test_check_credit_characterization.py](../../../../../../tests/test_check_credit_characterization.py) — direct import
  - `test_below_the_tag_an_offer_is_built_with_a_check_whether_or_not_a_question_exists`
  - `test_both_tags_an_offer_with_no_eligible_question`
- [tests/test_ih2_lessons_compete.py](../../../../../../tests/test_ih2_lessons_compete.py) — direct import
  - `test_a_probe_mode_item_in_a_contest_is_valued_by_the_probe_bundle`
  - `test_a_question_not_yet_written_takes_the_probe_interface_only_with_the_lesson_in_the_support`
- [tests/test_modelling_findings_router.py](../../../../../../tests/test_modelling_findings_router.py) — direct import
  - `test_11_the_stop_acceptance_beta_counts_what_the_kappa_likelihood_counts`
- [tests/test_objective_trace.py](../../../../../../tests/test_objective_trace.py) — direct import
  - `test_the_names_it_repeats_are_the_plans`
- [tests/test_post_miss_choice.py](../../../../../../tests/test_post_miss_choice.py) — direct import
- [tests/test_reveal_read_identity.py](../../../../../../tests/test_reveal_read_identity.py) — direct import
- [tests/test_ro2_ad_raw_document_reads.py](../../../../../../tests/test_ro2_ad_raw_document_reads.py) — direct import
  - `test_ro4s_reading_action_maps_its_section_through_the_chokepoint`
- [tests/test_ro4_codex_review.py](../../../../../../tests/test_ro4_codex_review.py) — direct import
  - `test_f8_a_reading_candidate_starts_from_ads_dose_position`
- [tests/test_ro5_calibration.py](../../../../../../tests/test_ro5_calibration.py) — direct import
  - `test_the_combiner_is_fitted_on_resolved_checks_and_is_its_prior_with_none`
  - `test_the_rollouts_read_ads_fitted_learning_posterior_at_the_tag_and_priors_otherwise`
- [tests/test_ro5_checks.py](../../../../../../tests/test_ro5_checks.py) — direct import
  - `test_a_topic_with_no_eligible_item_has_r_zero_and_raises_a_generation_need`
  - `test_no_protected_or_exam_reserved_item_is_ever_eligible`
  - `test_off_draws_nothing_and_a_day_with_no_session_counts_toward_the_completion_gap`
- [tests/test_rofu_learning.py](../../../../../../tests/test_rofu_learning.py) — direct import
  - `test_below_the_tag_the_combiner_reads_no_trace`
  - `test_the_combiner_is_fitted_on_trace_outcomes_at_the_tag_and_the_trace_names_it`
- [tests/test_rofu_weeks.py](../../../../../../tests/test_rofu_weeks.py) — direct import
  - `test_two_weeks_after_the_batch`
- [tests/test_rospeed2_connections.py](../../../../../../tests/test_rospeed2_connections.py) — direct import
  - `test_every_build_card_and_fit_of_the_jobs_is_the_same_with_the_pool`
  - `test_switched_off_the_job_opens_a_connection_at_every_connect`
- [tests/test_rospeed2_section_map.py](../../../../../../tests/test_rospeed2_section_map.py) — direct import
- [tests/test_rospeed_join.py](../../../../../../tests/test_rospeed_join.py) — direct import
  - `test_a_regrade_or_hold_between_the_jobs_card_and_numeric_builds_reaches_the_numeric_policy`
  - `test_a_regrade_or_hold_inside_one_decisions_scope_is_read`
  - `test_one_decisions_builds_read_the_fit_once_and_the_next_decision_afresh`
  - `test_the_prefetch_job_reads_the_fit_again_only_after_a_commit`
- [tests/test_rospeed_watcher.py](../../../../../../tests/test_rospeed_watcher.py) — direct import
  - `test_a_rollback_header_database_is_watched_without_blocking_a_writer`
  - `test_a_writer_closing_before_the_watcher_leaves_only_its_own_frames`
  - `test_a_writer_commits_while_the_watcher_is_open_and_the_watcher_never_writes`
- [tests/test_te3a_lesson_opportunity.py](../../../../../../tests/test_te3a_lesson_opportunity.py) — direct import
  - `test_the_objective_reads_the_curve_through_ads_entry_only_at_the_tag_with_the_switch_on`
- [tests/test_te3b_clock.py](../../../../../../tests/test_te3b_clock.py) — direct import
  - `test_the_gate_reads_lessons_on_the_clock_with_lessons_on`
- [tests/test_te3b_offers.py](../../../../../../tests/test_te3b_offers.py) — direct import
  - `test_g3_mu_recomputes_with_an_offer_in_the_support_on_every_path`
- [tests/test_te3b_population.py](../../../../../../tests/test_te3b_population.py) — direct import
  - `test_the_population_holds_los_with_a_pending_lesson_check`
  - `test_with_lessons_off_the_same_database_is_valued_without_lessons`

## Modification guidance

- Make changes here when the responsibility remains objective inputs within learnloop.daily_plan; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/daily_plan/objective_inputs.py](../../../../../../src/learnloop/daily_plan/objective_inputs.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
