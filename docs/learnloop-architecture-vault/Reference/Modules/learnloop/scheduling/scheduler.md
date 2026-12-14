---
title: "learnloop.scheduling.scheduler"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/scheduling/scheduler.py"
source_paths:
  - "src/learnloop/scheduling/scheduler.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.scheduling"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Start a Learning Cycle"
  - "Continue a Learning Cycle"
aliases:
  - "learnloop.scheduling.scheduler module"
  - "src/learnloop/scheduling/scheduler.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-scheduling"
---

# `learnloop.scheduling.scheduler`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

This module keeps scheduler behavior inside its owning package, [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]]. Its public surface centers on `SchedulerSession`, `ScheduledItem`, `ExplorationOutcome`, `OfferTrace`, `serve_due_queue`, `read_due_queue`, `RankInputs`, `RankedQueue` and 16 more public symbols.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/scheduling/scheduler.py](../../../../../../src/learnloop/scheduling/scheduler.py) |
| Source lines | 4440 |
| Owning package | [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class SchedulerSession` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 79)
- `class ScheduledItem` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 102)
- `class ExplorationOutcome` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 132) — One outcome of the seeded epsilon tie-break and the offer it composes to.
- `class OfferTrace` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 147) — What one queue build decided, for router decision logging.
- `serve_due_queue(vault: LoadedVault, repository: Repository, *, clock: Clock | None=None, session: SchedulerSession | None=None, limit: int | None=None, offer_trace: OfferTrace | None=None, device_filter: DeviceFilter | None=None) -> list[ScheduledItem]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 194) — Today's routine queue, built to serve: the build's writes go with it.
- `read_due_queue(vault: LoadedVault, repository: Repository, *, clock: Clock | None=None, session: SchedulerSession | None=None, limit: int | None=None, offer_trace: OfferTrace | None=None, device_filter: DeviceFilter | None=None) -> list[ScheduledItem]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 221) — The queue :func:`serve_due_queue` would serve now, for a caller that only looks at it (a chart, a shadow comparison, the simulator, the plan's prefetch on a read-only attach).
- `class RankInputs` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 618) — What the ranking reads besides the admission's reads (:class:`AdmissionReads`), all read by the shell.
- `class RankedQueue` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 649) — The ranking's result: the queue to serve (``limit`` applied), what it was cut from (``considered_queue``) and ranked as (``greedy_queue``), and everything the persist step and the offer trace record of it.
- `admit_due(vault: LoadedVault, reads: AdmissionReads, *, now: datetime, session: SchedulerSession, voi_probe_active: bool, carry_hypothesis_channels: bool, short_session: bool, voi_probe_decisions: dict[str, Any]) -> '_BuildAdmission'` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 679) — Stage one: the build's admission over its gathered reads, which reads nothing.
- `rank_due(vault: LoadedVault, admission: '_BuildAdmission', inputs: RankInputs) -> RankedQueue` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 706) — Stage two: every item through the admission, ranked, drawn from and composed, from values alone.
- `cold_check_decision(vault: LoadedVault, repository: Repository, practice_item_id: str, *, clock: Clock | None=None, now_iso: str | None=None, learning_object_id: str | None=None, draft: ServingDraft | None=None)` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2054) — The one eligibility decision for serving the item's cold check now (``serve_eligibility.decide(..., COLD_CHECK)``): serve it, serve the item as ordinary practice (re-timing the due cold task), or defer it until a time-bounded hold lifts.
- `apply_eligibility_writes(vault: LoadedVault, repository: Repository, decision: Any, *, clock: Clock | None=None) -> None` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2080) — Act on a cold-check decision's writes (the one eligibility decision's imperative shell): its re-times (monotone pushes of a time-bounded hold) and its withdrawals (a check the item can no longer take cold ends now, with its typed disposition: ``remediation.withdraw_cold_measurem…
- `cold_check_hold_until(vault: LoadedVault, repository: Repository, practice_item_id: str, *, clock: Clock | None=None, persist: bool=True, draft: ServingDraft | None=None) -> str | None` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2257) — When a cold check's hold lifts (ledger format), or None when it is not held: the one eligibility decision's ``defer_until`` (``serve_eligibility``).
- `cold_check_holds_until(vault: LoadedVault, repository: Repository, item_ids: Sequence[str], *, clock: Clock | None=None, persist: bool=True, session_id: str | None=None) -> dict[str, str]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2289) — :func:`cold_check_hold_until` for each item held, keyed by item: the session's draft read once for them all.
- `cold_check_serve_hold(vault: LoadedVault, repository: Repository, practice_item_id: str, *, clock: Clock | None=None, persist: bool=True, draft: ServingDraft | None=None) -> str | None` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2306) — Revalidate a cold check at the moment it would be served (one eligibility decision): the reason it cannot be served AS the cold check now and must wait (the decision's reason code), or None when it is served, as the cold check or as practice with its check withdrawn (:func:`cold…
- `cold_check_serve_decision(vault: LoadedVault, repository: Repository, practice_item_id: str, *, clock: Clock | None=None, persist: bool=True, draft: ServingDraft | None=None)` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2329) — :func:`cold_check_decision` at a serve, with its writes applied (persisted when ``persist``: :func:`apply_eligibility_writes`) and its record logged.
- `deferred_cold_followups(vault: LoadedVault, repository: Repository, *, clock: Clock | None=None, session_id: str | None=None) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2353) — Live cold tasks currently held back because their answer was shown.
- `followup_head_item(vault: LoadedVault, item: PracticeItem, *, priority: float) -> ScheduledItem | None` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2524) — A generated probe at the queue's head; its workflow's door still decides the serve.
- `explain_practice_item(vault: LoadedVault, repository: Repository, practice_item_id: str) -> ScheduledItem | None` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2982)
- `exclusion_now(vault: LoadedVault, repository: Repository, practice_item_id: str) -> str | None` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2990) — The rule that keeps ``practice_item_id`` off a slate built now, or None.
- `dominant_scheduler_reason(components: dict[str, float], config: LearnLoopConfig) -> str` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3044) — Stable learner-facing reason from the same weighted ranking terms.
- `class AdmissionReads` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3263) — Everything one queue build's admission (:class:`_BuildAdmission`) reads, read before it decides.
- `check_admission(vault: LoadedVault, repository: Repository, *, now: datetime, intent_view: Any, reasons: bool=False) -> Any` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 4176) — The build's admission for an intent view built outside the queue (the plan's pool, the practice view, settling): the same predicate over the same reads, with no session and nothing written, each read on first use.
- `pool_admission(vault: LoadedVault, repository: Repository, *, now: datetime, item_states: Any=None) -> Any` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 4189) — THE plan pool's per-item predicate asked of one item outside a queue build: ``refusal(item_id) -> reason | None``.

### Module constants

- `_CHECK_EXCLUDED_MODES` ([src/learnloop/scheduling/scheduler.py](../../../../../../src/learnloop/scheduling/scheduler.py), line 1734)
- `SELECTION_POLICY` ([src/learnloop/scheduling/scheduler.py](../../../../../../src/learnloop/scheduling/scheduler.py), line 1896)
- `UNAVAILABLE_PROPENSITY_KIND` ([src/learnloop/scheduling/scheduler.py](../../../../../../src/learnloop/scheduling/scheduler.py), line 1901)
- `SELECTION_FEATURE_SCHEMA` ([src/learnloop/scheduling/scheduler.py](../../../../../../src/learnloop/scheduling/scheduler.py), line 1907)
- `FOLLOWUP_REASONS` ([src/learnloop/scheduling/scheduler.py](../../../../../../src/learnloop/scheduling/scheduler.py), line 2024)
- `_INTERVENTION_FOLLOWUP_KINDS` ([src/learnloop/scheduling/scheduler.py](../../../../../../src/learnloop/scheduling/scheduler.py), line 2032)
- `REPAIR_JOURNEY_TASK_KINDS` ([src/learnloop/scheduling/scheduler.py](../../../../../../src/learnloop/scheduling/scheduler.py), line 2051)
- `ANSWER_SHOWN_PRACTICE` ([src/learnloop/scheduling/scheduler.py](../../../../../../src/learnloop/scheduling/scheduler.py), line 2249)
- `COLD_CHECK_HOLD_UNKNOWN_RELEASE` ([src/learnloop/scheduling/scheduler.py](../../../../../../src/learnloop/scheduling/scheduler.py), line 2254)
- `_COLD_DEFERRAL_REASON` ([src/learnloop/scheduling/scheduler.py](../../../../../../src/learnloop/scheduling/scheduler.py), line 2428)
- `_COLD_PRACTICE_REASON` ([src/learnloop/scheduling/scheduler.py](../../../../../../src/learnloop/scheduling/scheduler.py), line 2431)
- `_TEACH_BACK_PRIORITY_FLOOR` ([src/learnloop/scheduling/scheduler.py](../../../../../../src/learnloop/scheduling/scheduler.py), line 2667)
- `_REQUESTED_PRIORITY_FLOOR` ([src/learnloop/scheduling/scheduler.py](../../../../../../src/learnloop/scheduling/scheduler.py), line 2671)

## Internal implementation anchors

- `_due_queue(vault: LoadedVault, repository: Repository, *, clock: Clock | None, session: SchedulerSession | None, limit: int | None, offer_trace: OfferTrace | None, device_filter: DeviceFilter | None, serving: bool) -> list[ScheduledItem]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 243) — The shell around the two pure stages: reads, :func:`admit_due`, the check split, :func:`rank_due`, persist.
- `_slate_decision(config: LearnLoopConfig, reads: Any, inputs: RankInputs, ranked: RankedQueue) -> Any` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 900) — The slate's record of what :func:`rank_due` decided: the head, the rule that put it first, the candidates below it and everything kept off (``slate_record.slate_decision``; None when it cannot be built).
- `_score_candidates(vault: LoadedVault, admission: '_BuildAdmission', inputs: RankInputs, requested_id_set: set[str], withheld: Any, device_deferred: set[str]) -> tuple[list[ScheduledItem], list[ScheduledItem], dict[str, str], dict[str, float]]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 916) — The candidate loop: each item's admission reason, then the admitted items' ranking components, selection reward and floors.
- `_persist_due_queue(vault: LoadedVault, repository: Repository, *, clock: Clock | None, session: SchedulerSession, limit: int | None, ranked: RankedQueue, cold_deferrals: list[dict[str, Any]], readiness_factor: float | None, short_session: bool, open_episodes: Mapping[str, Any], probe_block_reason: str | None, episode_posterior_cache: dict[str, Any], episode_eligible_cache: dict[str, Any], voi_probe_decisions: dict[str, Any], mastery_states: Mapping[str, MasteryState], facet_states_by_lo: Mapping[str, Any], quality_states: Mapping[str, PracticeItemQualityState]) -> tuple[list[ScheduledItem], str, dict[str, str]]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 1076) — The one persist call a serving build with a session makes: the offer (:func:`_persist_offer`), then the slate's decision record the ranking returned (ADR-017: one record per slate row, written after everything the build decided).
- `_persist_offer(vault: LoadedVault, repository: Repository, *, clock: Clock | None, session: SchedulerSession, limit: int | None, queue: list[ScheduledItem], considered_queue: list[ScheduledItem], greedy_queue: list[ScheduledItem], probe_reserved_exclusions: list[ScheduledItem], cold_deferrals: list[dict[str, Any]], readiness_factor: float | None, short_session: bool, shadow_intent: Any, open_episodes: Mapping[str, Any], active_session_presentation: Any, invalidated_presentation_id: str | None, contrast_decisions: list[Any], probe_block_reason: str | None, episode_posterior_cache: dict[str, Any], episode_eligible_cache: dict[str, Any], propensity_by_id: dict[str, float], voi_probe_decisions: dict[str, Any], teach_back_voi_decisions: list[dict[str, Any]], compose: Any, mastery_states: Mapping[str, MasteryState], facet_states_by_lo: Mapping[str, Any], quality_states: Mapping[str, PracticeItemQualityState], probe_item_ids: dict[str, str], probe_entropy_before: dict[str, float]) -> tuple[list[ScheduledItem], str, dict[str, str]]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 1119) — Every write a serving build with a session makes after its composition.
- `_head_probe_presentation(vault: LoadedVault, repository: Repository, *, clock: Clock | None, session: SchedulerSession, queue: list[ScheduledItem], considered_queue: list[ScheduledItem], greedy_queue: list[ScheduledItem], open_episodes: Mapping[str, Any], active_session_presentation: Any, probe_block_reason: str | None, episode_posterior_cache: dict[str, Any], episode_eligible_cache: dict[str, Any], propensity_by_id: dict[str, float], voi_probe_decisions: dict[str, Any], compose: Any) -> tuple[dict[str, Any] | None, tuple[str, int] | None]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 1297) — The presentation the slate commits when the served head is an in-progress episode's probe (and the forecast context to log beside it), or ``(None, None)``.
- `_exploration_support(queue: list[ScheduledItem], session: SchedulerSession, config: LearnLoopConfig) -> tuple[float, list[ScheduledItem]] | None` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 1440) — The seeded epsilon tie-break's design: ``(rate, near-tie alternatives)``.
- `_explore_to_front(queue: list[ScheduledItem], selected: ScheduledItem, rate: float) -> list[ScheduledItem]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 1471) — The order an exploration draw that chose ``selected`` produces.
- `_pin_presentation(queue: list[ScheduledItem], practice_item_id: str | None) -> list[ScheduledItem]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 1494) — The committed presentation pin, without its invalidation side effect.
- `_exploration_draws(queue: list[ScheduledItem], session: SchedulerSession, now: datetime, alternatives: list[ScheduledItem]) -> tuple[float, float]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 1507) — The seeded roll and choice fractions ``_apply_seeded_exploration`` uses.
- `_held_for_device(vault: LoadedVault, device_refusals: Mapping[str, Any], practice_item_id: str, withheld: Any, deferred: set[str]) -> bool` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 1519) — The by-id ways into a build: a follow-up task, a committed presentation.
- `_fill_offer_trace(trace: OfferTrace, *, config: LearnLoopConfig, session: SchedulerSession, now: datetime, limit: int | None, greedy_queue: list[ScheduledItem], considered: list[ScheduledItem], compose, base_propensity: dict[str, float], pinned_item_id: str | None, probe_block_reason: str | None, cold_deferrals: list[dict[str, Any]], slate_id: str | None, candidate_ids: dict[str, str], placement_active: bool, session_context: dict[str, Any] | None=None) -> None` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 1540) — Record the build's decision inputs and its exploration's whole support.
- `_support_outcomes(greedy_queue: list[ScheduledItem], support: tuple[float, list[ScheduledItem]], compose, pinned_item_id: str | None) -> list[ExplorationOutcome]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 1642) — Every outcome of the seeded draw, each recomposed through ``compose`` (the live build's own composition, without audit writes) and the committed presentation pin: the greedy order (when ``1 - rate > 0``) first, then one outcome per near-tie alternative.
- `_composed_head_probability(practice_item_id: str, *, greedy_queue: list[ScheduledItem], considered: list[ScheduledItem], session: SchedulerSession, config: LearnLoopConfig, compose, pinned_item_id: str | None) -> float` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 1677) — ``P(practice_item_id heads the composed queue)`` over the seeded draw's whole support: each outcome recomposed exactly as the live build composes (the offer-trace machinery), so a teach-back value dropped, a requested floor or a follow-up insertion is accounted for.
- `class _PlacementServing` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 1709) — What placement changes about one queue build.
- `_placement_serving(vault: LoadedVault, repository: Repository, *, clock: Clock | None, persist: bool, item_states: Mapping[str, PracticeItemState], excluded_item_ids: set[str]) -> _PlacementServing | None` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 1737) — Placement state for one build, or None when placement is off.
- `_order_new_material(vault: LoadedVault, queue: list[ScheduledItem], placement: _PlacementServing, taught_first_signals: tuple[set[str], set[str]]) -> list[ScheduledItem]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 1846) — Reorder new-material items among the slots they already hold.
- `_selection_decision_features(vault: LoadedVault, item: PracticeItem, *, mastery_states: Mapping[str, MasteryState], facet_states_by_lo: Mapping[str, list[Any]], errors_by_lo: Mapping[str, list[ActiveErrorEvent]], quality_states: Mapping[str, PracticeItemQualityState], ability_by_lo: dict[str, dict[str, object]]) -> dict[str, object] | None` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 1910) — Compact, immutable features for one considered candidate.
- `_practice_item_snapshot(item: PracticeItem) -> tuple[str, str]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 1969) — Canonical JSON of the whole item and the SHA-256 of exactly that text.
- `_selection_ability_features(vault: LoadedVault, learning_object_id: str, *, mastery: MasteryState | None, facet_states: list[Any], active_errors: list[ActiveErrorEvent]) -> dict[str, object]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 1987) — The selector's ability vector plus the mastery summary behind it.
- `_defer_revealed_cold_followups(vault: LoadedVault, repository: Repository, pending_followups: list[dict[str, str]], *, clock: Clock | None=None, persist: bool=True, draft: ServingDraft | None=None) -> tuple[list[dict[str, str]], list[dict[str, Any]]]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2103) — The queue's cold lane: hold back, or withdraw, due cold tasks that cannot be served as cold checks now.
- `_merge_cold_deferral_explanations(vault: LoadedVault, explanations: list[dict[str, Any]], deferrals: list[dict[str, Any]], readiness_factor: float | None) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2434) — Mark every deferred cold task in the slate, exactly once per item.
- `_deferral_components(deferral: Mapping[str, Any]) -> dict[str, float]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2488)
- `_deferral_reasons(deferral: Mapping[str, Any]) -> list[str]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2495)
- `_bare_scheduled(vault: LoadedVault, practice_item: Any, readiness_factor: float | None) -> ScheduledItem | None` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2501) — A queue row for an item the ranked queue did not hold (a follow-up's item).
- `_insert_pending_followups(vault: LoadedVault, queue: list[ScheduledItem], pending_followups: list[dict[str, str]], readiness_factor: float | None, *, item_states: dict[str, PracticeItemState] | None=None, generated_probes: frozenset[str]=frozenset()) -> list[ScheduledItem]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2535)
- `_apply_contrast_pair_order(vault: LoadedVault, queue: list[ScheduledItem], session: SchedulerSession) -> tuple[list[ScheduledItem], list[Any]]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2674) — Randomize which member of a contrast pair is served first.
- `_record_contrast_pair_servings(repository: Repository, decisions: list[Any], session: SchedulerSession, *, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2752) — The serving build's audit of the pairs' drawn order.
- `_rotate_same_day_frontier_repeats(queue: list[ScheduledItem], item_states: dict[str, PracticeItemState], now: datetime) -> list[ScheduledItem]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2774) — Within goal-frontier queue slots, serve items not yet attempted today first.
- `_enforce_teach_back_session_cap(queue: list[ScheduledItem], cap: int, *, admitted: frozenset[str] | None=None, keep: frozenset[str]=frozenset()) -> list[ScheduledItem]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2811) — Keep at most ``cap`` teach_back items per built queue (config ``teach_back.session_cap``), preserving order for everything else.
- `_teach_back_value_admission(vault: LoadedVault, context: 'voi.VoiContext', greedy_queue: list[ScheduledItem], config: LearnLoopConfig) -> tuple[frozenset[str] | None, list[dict[str, Any]]]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2844) — mvp-0.21 (c): value every teach-back, greedily and conditionally.
- `_load_episode_context(vault: LoadedVault, repository: Repository, episode, cache: dict[str, tuple[HypothesisSet, dict[str, float], float] | None]) -> tuple[HypothesisSet, dict[str, float], float] | None` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2901)
- `_load_episode_eligible(vault: LoadedVault, repository: Repository, episode, context: tuple[HypothesisSet, dict[str, float], float], cache: dict[str, dict[str, EligibleInstrument]]) -> dict[str, EligibleInstrument]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2924) — The episode's eligible instruments (with their predictive components), computed once per episode per queue build and keyed by item id.
- `_record_probe_elicitation(repository: Repository, queue: list[ScheduledItem], probe_item_ids: dict[str, str], session: SchedulerSession, *, entropy_before: dict[str, float] | None=None, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 2948)
- `_practice_information(item, learning_object, mastery, config: LearnLoopConfig) -> float` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3011) — Display-only measurement value of one ordinary attempt (never selection).
- `_priority(components: dict[str, float], config: LearnLoopConfig) -> float` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3035)
- `_selection_propensities(queue: list[ScheduledItem], session: SchedulerSession, config: LearnLoopConfig) -> dict[str, float]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3062) — ``P(item is served as the top candidate | slate)`` under seeded exploration.
- `_apply_seeded_exploration(queue: list[ScheduledItem], session: SchedulerSession, config: LearnLoopConfig, now: datetime) -> list[ScheduledItem]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3101)
- `_stable_fraction(label: str, session_id: str, now: datetime, candidate_ids: list[str]) -> float` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3119)
- `_intent_for_item(item: PracticeItem, *, in_probe: bool, components: dict[str, float]) -> SchedulerIntent` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3125)
- `_readiness_factor(session: SchedulerSession, config: LearnLoopConfig) -> float | None` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3149)
- `_session_context(session: SchedulerSession, *, short_session: bool, readiness_factor: float | None, shadow_intent: dict[str, object] | None=None) -> dict[str, object]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3169)
- `_scheduler_config_snapshot(config: LearnLoopConfig) -> dict[str, object]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3189)
- `_forgetting_risk(state: PracticeItemState | None, now: datetime, weights: tuple[float, ...]=FSRS6_DEFAULT_WEIGHTS, *, effective_due: datetime | None=None) -> float` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3206) — ``effective_due`` replaces ``due_at`` as the due gate when given; the retrievability is the item's own either way.
- `_intent_serving(vault: LoadedVault, repository: Repository, now: datetime)` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3228) — The per-build intent view (``learnloop.scheduling.intent.serving``), or None.
- `class _ReadFailed` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3237) — A read the gather made ahead of the admission's decisions that raised.
- `_attempted_read(read: Any, *args: Any) -> Any` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3249)
- `_gathered(value: Any) -> Any` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3256)
- `_probing_episodes(open_episodes: Mapping[str, Any], probe_block_reason: str | None) -> list[Any]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3317) — The episodes whose items the admission may value as probes (``_BuildAdmission.in_probe`` with a locked set).
- `_prospective_familiarity(vault: LoadedVault, item: PracticeItem, recent: list[dict[str, Any]]) -> Any` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3329) — ``probe_score``'s familiarity for a probe candidate, from the coverage a probe answer would have.
- `_recent_attempts_marked(vault: LoadedVault, repository: Repository, learning_object_id: str) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3355) — The rows ``familiarity_discount`` reads for an item of ``learning_object_id``.
- `class _NoRepository` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3369) — The repository of the probe site's value context once the gather has loaded it: any read fails loudly instead of reaching the database from a decision the admission computes from gathered values.
- `_load_voi_reads(voi_context: Any, eligible: Mapping[str, Any], posterior: Mapping[str, float]) -> None` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3377) — Make every repository read ``voi.probe_episode_decision`` makes for this episode, through ``voi_context``'s own caches: the latencies (``item_minutes``), and for the posterior's labels with mass the triage routes (``label_actions``) and the routes' intervention durations and mea…
- `_episode_probe_reads(vault: LoadedVault, repository: Repository, episodes: list[Any], *, session_id: str | None, voi_context: Any, voi_probe_active: bool) -> dict[str, Any]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3393) — Each episode's context, instruments and instruments' familiarity, and what its value decision reads: every read the admission's probe score could make for it.
- `_reachable_items(vault: LoadedVault, *, item_states: Mapping[str, PracticeItemState], exclusions: Any, intent_gate: Any, item_ids: Any=None) -> list[PracticeItem]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3464) — The items that pass the routine gate (``routine_withhold_reason``) and ``intent_gate`` (intent's whole gate, ``IntentServing.withhold_reason``, or None), among ``item_ids`` (None: every item).
- `_reachable_episodes(vault: LoadedVault, episodes: list[Any], items: list[PracticeItem]) -> list[Any]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3489) — The probing episodes with one of ``items`` on their LO: an episode none of them is on is never consulted.
- `_check_split_candidates(intent_view: Any) -> list[str]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3502) — The candidates the check split asks the build's admission about: every due, unanswered check's.
- `_decision_context(voi_context: Any) -> Any` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3513) — A copy of the build's value context after the gather loaded it, reading no repository.
- `_gather_admission_reads(vault: LoadedVault, repository: Repository, *, session: SchedulerSession, exclusions: Any, item_states: Mapping[str, PracticeItemState], placement_serving: Any, open_episodes: Mapping[str, Any], probe_block_reason: str | None, mastery_states: Mapping[str, MasteryState], frontier: Any, errors_by_lo: Mapping[str, list[ActiveErrorEvent]], fsrs_weights: Any, recent_attempts_by_lo: Mapping[str, list[dict[str, Any]]], voi_context: Any, voi_probe_active: bool, device_filter: DeviceFilter | None, intent_view: Any, episodes: list[Any]) -> AdmissionReads` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3521) — The build's admission reads: its own, already made, and the ones the admission would otherwise make on first use.
- `_after_check_split(reads: AdmissionReads, vault: LoadedVault, repository: Repository, *, session: SchedulerSession, voi_context: Any, voi_probe_active: bool, intent_view: Any, reachable: list[PracticeItem]) -> AdmissionReads` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3583) — The admission's reads once the check split is done: ``intent_view`` (the view after the split, or None), the episodes of ``reachable`` (the items past the routine gate and intent's whole gate) that the split did not read, and the teach-back site's latencies when a reachable teac…
- `class _LazyAdmissionReads` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3640) — :class:`AdmissionReads` for an admission asked outside a queue build (:func:`check_admission`, :func:`pool_admission`): each field is read on first use, so a view that never meets a gate never pays for its reads.
- `class _ProbeScore` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3801) — An item's ranking components before its selection reward, with its probe's when it is a candidate of an in-progress probe episode.
- `class _BuildAdmission` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 3819) — One build's gates after the routine one (``serving_exclusions.BuildGates``) over the reads behind them (``reads``: :class:`AdmissionReads`, gathered before the build decides), each item's score computed once per build.
- `_outside_build_admission(vault: LoadedVault, repository: Repository, *, now: datetime, intent_view: Any, item_states: Any=None) -> '_BuildAdmission'` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 4240)
- `_goal_frontier(vault: LoadedVault, item: PracticeItem, entry) -> float` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 4259) — Fraction of the item's evidence facets on its LO's goal frontier, scaled by goal priority.
- `_apply_goal_quota(queue: list[ScheduledItem], floor: float) -> list[ScheduledItem]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 4277) — Reorder-only greedy quota guaranteeing a floor share of goal-frontier items.
- `_apply_requested_floor(queue: list[ScheduledItem], requested_item_ids: list[str], cap: int) -> list[ScheduledItem]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 4318) — Prefix-floor reorder guaranteeing requested items a front slot.
- `_recent_error(errors: list[ActiveErrorEvent], now: datetime) -> float` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 4352)
- `_errors_by_learning_object(errors: list[ActiveErrorEvent]) -> dict[str, list[ActiveErrorEvent]]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 4363) — Active LEARNER errors per LO.
- `_plain_english(item: PracticeItem, components: dict[str, float]) -> list[str]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 4384)
- `_explanation_payload(item: ScheduledItem, *, selected: bool=True, selection_propensity: float | None=None) -> dict[str, object]` ([source](../../../../../../src/learnloop/scheduling/scheduler.py), line 4416)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]] — imports `apply_eligibility_writes`, `cold_check_serve_decision`; statically calls `apply_eligibility_writes`, `cold_check_serve_decision`
- [[Reference/Modules/learnloop/cli/runtime|learnloop.cli.runtime]] — imports `SchedulerSession`, `explain_practice_item`, `serve_due_queue`
- [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]] — imports `OfferTrace`, `SELECTION_POLICY`, `SchedulerSession`, `cold_check_holds_until`, `cold_check_serve_decision`, `cold_check_serve_hold`, `serve_due_queue`; statically calls `OfferTrace`, `SchedulerSession`, `cold_check_holds_until`, `cold_check_serve_decision`, `cold_check_serve_hold`, `serve_due_queue`
- [[Reference/Modules/learnloop/daily_plan/slot_facts|learnloop.daily_plan.slot_facts]] — imports `pool_admission`; statically calls `pool_admission`
- [[Reference/Modules/learnloop/scheduling/evaluation|learnloop.scheduling.evaluation]] — imports `UNAVAILABLE_PROPENSITY_KIND`
- [[Reference/Modules/learnloop/scheduling/intent/serving|learnloop.scheduling.intent.serving]] — imports `check_admission`; statically calls `check_admission`
- [[Reference/Modules/learnloop/scheduling/staged_policy|learnloop.scheduling.staged_policy]] — imports `read_due_queue`; statically calls `read_due_queue`
- [[Reference/Modules/learnloop/sim/runner|learnloop.sim.runner]] — imports `SchedulerSession`, `read_due_queue`; statically calls `SchedulerSession`, `read_due_queue`
- [[Reference/Modules/learnloop/tui/screens/feedback|learnloop.tui.screens.feedback]] — imports `ScheduledItem`
- [[Reference/Modules/learnloop/tui/screens/practice|learnloop.tui.screens.practice]] — imports `ScheduledItem`, `cold_check_serve_hold`; statically calls `cold_check_serve_hold`
- [[Reference/Modules/learnloop/tui/screens/start|learnloop.tui.screens.start]] — imports `SchedulerSession`; statically calls `SchedulerSession`
- [[Reference/Modules/learnloop/tui/screens/today|learnloop.tui.screens.today]] — imports `ScheduledItem`
- [[Reference/Modules/learnloop/tui/state|learnloop.tui.state]] — imports `ScheduledItem`, `SchedulerSession`, `serve_due_queue`; statically calls `SchedulerSession`, `serve_due_queue`
- [[Reference/Modules/learnloop/why/reader|learnloop.why.reader]] — imports `exclusion_now`, `explain_practice_item`; statically calls `exclusion_now`, `explain_practice_item`
- [[Reference/Modules/learnloop_sidecar/handlers/daily_plan|learnloop_sidecar.handlers.daily_plan]] — imports `read_due_queue`, `serve_due_queue`
- [[Reference/Modules/learnloop_sidecar/handlers/facets|learnloop_sidecar.handlers.facets]] — imports `read_due_queue`; statically calls `read_due_queue`
- [[Reference/Modules/learnloop_sidecar/handlers/knowledge_map|learnloop_sidecar.handlers.knowledge_map]] — imports `read_due_queue`; statically calls `read_due_queue`
- [[Reference/Modules/learnloop_sidecar/handlers/practice|learnloop_sidecar.handlers.practice]] — imports `SchedulerSession`, `serve_due_queue`; statically calls `SchedulerSession`, `serve_due_queue`
- [[Reference/Modules/learnloop_sidecar/handlers/queue|learnloop_sidecar.handlers.queue]] — imports `OfferTrace`, `SELECTION_POLICY`, `ScheduledItem`, `SchedulerSession`, `cold_check_serve_decision`, `deferred_cold_followups`, `explain_practice_item`, `followup_head_item`, `serve_due_queue`; statically calls `OfferTrace`, `SchedulerSession`, `cold_check_serve_decision`, `deferred_cold_followups`, `explain_practice_item`, `followup_head_item`, `serve_due_queue`
- [[Reference/Modules/learnloop_sidecar/handlers/serializers|learnloop_sidecar.handlers.serializers]] — imports `FOLLOWUP_REASONS`, `ScheduledItem`, `dominant_scheduler_reason`, `explain_practice_item`; statically calls `dominant_scheduler_reason`, `explain_practice_item`

### Repository tooling consumers

- [scripts/benchmark_sqlite_concurrency.py](../../../../../../scripts/benchmark_sqlite_concurrency.py); calls `serve_due_queue`
- [scripts/voi_cap_report.py](../../../../../../scripts/voi_cap_report.py); calls `OfferTrace`, `SchedulerSession`, `read_due_queue`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `probe_router_fixes_on`; calls `probe_router_fixes_on`
- [[Reference/Modules/learnloop/attempt_types|learnloop.attempt_types]] — imports `DEFAULT_ATTEMPT_TYPE`
- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `COLD_FOLLOWUP_TASK_KINDS`
- [[Reference/Modules/learnloop/attempts/evidence|learnloop.attempts.evidence]] — imports `attempt_evidence_mass`; calls `attempt_evidence_mass`
- [[Reference/Modules/learnloop/attempts/reveal_ledger|learnloop.attempts.reveal_ledger]] — imports `module`; calls `serving_draft`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `FrozenClock`, `SystemClock`, `parse_utc`, `utc_now_iso`; calls `FrozenClock`, `SystemClock`, `parse_utc`, `utc_now_iso`
- [[Reference/Modules/learnloop/config/__init__|learnloop.config]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `MasteryState`, `PracticeItemState`, `Repository`
- [[Reference/Modules/learnloop/db/scopes|learnloop.db.scopes]] — imports `pinned_repository_call`
- [[Reference/Modules/learnloop/db/stores/learner_model|learnloop.db.stores.learner_model]] — imports `ActiveErrorEvent`
- [[Reference/Modules/learnloop/db/stores/practice_state|learnloop.db.stores.practice_state]] — imports `PracticeItemQualityState`
- [[Reference/Modules/learnloop/diagnosis/calibration_sessions|learnloop.diagnosis.calibration_sessions]] — imports `calibration_cap_lifted`, `routine_planner_shadow`; calls `calibration_cap_lifted`, `routine_planner_shadow`
- [[Reference/Modules/learnloop/diagnosis/contrast_pairs|learnloop.diagnosis.contrast_pairs]] — imports `SEED_PER_PAIR`, `apply_serving_decisions`, `plan_contrast_pair_serving`, `record_contrast_pair_servings`; calls `apply_serving_decisions`, `plan_contrast_pair_serving`, `record_contrast_pair_servings`
- [[Reference/Modules/learnloop/diagnosis/diagnostic_surface_supply|learnloop.diagnosis.diagnostic_surface_supply]] — imports `reconcile_diagnostic_surface_needs`, `reconcile_empty_probe_pools`; calls `reconcile_diagnostic_surface_needs`, `reconcile_empty_probe_pools`
- [[Reference/Modules/learnloop/diagnosis/error_taxonomy_map|learnloop.diagnosis.error_taxonomy_map]] — imports `ASSESSMENT_SIDE_ERROR_TYPES`, `map_legacy_error_type`; calls `map_legacy_error_type`
- [[Reference/Modules/learnloop/diagnosis/probe_completion|learnloop.diagnosis.probe_completion]] — imports `robust_gate_counterfactual`; calls `robust_gate_counterfactual`
- [[Reference/Modules/learnloop/diagnosis/probe_episodes|learnloop.diagnosis.probe_episodes]] — imports `EligibleInstrument`, `EpisodePosterior`, `administered_surface_exclusions`, `eligible_instruments`, `episode_hypothesis_set`, `episode_posterior`, `qualifying_observation_count`, `router_pin_first`, `router_pinned_item`, `router_selected_episode`, `session_qualifying_total`; calls `administered_surface_exclusions`, `eligible_instruments`, `episode_hypothesis_set`, `episode_posterior`, `router_pin_first`, `router_pinned_item`, `router_selected_episode`
- [[Reference/Modules/learnloop/diagnosis/probe_presentations|learnloop.diagnosis.probe_presentations]] — imports `EpisodeOwned`, `RoutineDisplayCovered`, `presentation_commit_payload`, `probe_serving_block_reason`, `record_presentation_forecast`; calls `presentation_commit_payload`, `probe_serving_block_reason`, `record_presentation_forecast`
- [[Reference/Modules/learnloop/diagnosis/probes|learnloop.diagnosis.probes]] — imports `HypothesisSet`
- [[Reference/Modules/learnloop/diagnosis/remediation|learnloop.diagnosis.remediation]] — imports `COLD_RETRIEVAL_DELAY`, `withdraw_cold_measurement`; calls `withdraw_cold_measurement`
- [[Reference/Modules/learnloop/diagnosis/voi_stopping|learnloop.diagnosis.voi_stopping]] — imports `module`; calls `InformationEntry`, `VoiContext`, `candidate_forecasts`, `greedy_information_admission`, `hypothesis_channel_body`, `probe_episode_decision`, `record_offer_value_forecasts`, `voi_stopping_active`, `with_robust_gate_counterfactual`
- [[Reference/Modules/learnloop/followup_serve/identity|learnloop.followup_serve.identity]] — imports `generated_probe_ids`; calls `generated_probe_ids`
- [[Reference/Modules/learnloop/goals/goal_contracts|learnloop.goals.goal_contracts]] — imports `resolve_head`; calls `resolve_head`
- [[Reference/Modules/learnloop/goals/goal_projection|learnloop.goals.goal_projection]] — imports `build_goal_frontier`; calls `build_goal_frontier`
- [[Reference/Modules/learnloop/held_grades|learnloop.held_grades]] — imports `held_attempt_ids`, `mark_held_attempts`; calls `held_attempt_ids`, `mark_held_attempts`
- [[Reference/Modules/learnloop/learner/facet_state_reader|learnloop.learner.facet_state_reader]] — imports `facet_states_by_lo`; calls `facet_states_by_lo`
- [[Reference/Modules/learnloop/learner/mastery|learnloop.learner.mastery]] — imports `item_irt_params`; calls `item_irt_params`
- [[Reference/Modules/learnloop/learner/recall_coverage|learnloop.learner.recall_coverage]] — imports `familiarity_discount_from_attempts`, `resolve_coverage`; calls `familiarity_discount_from_attempts`, `resolve_coverage`
- [[Reference/Modules/learnloop/numeric|learnloop.numeric]] — imports `clamp`; calls `clamp`
- [[Reference/Modules/learnloop/outcome_contract|learnloop.outcome_contract]] — imports `HELD_ROW_KEY`
- [[Reference/Modules/learnloop/params/fitted_params|learnloop.params.fitted_params]] — imports `resolve_fsrs_weights`; calls `resolve_fsrs_weights`
- [[Reference/Modules/learnloop/placement/decisions|learnloop.placement.decisions]] — imports `reconcile_fast_track`; calls `reconcile_fast_track`
- [[Reference/Modules/learnloop/placement/predictor|learnloop.placement.predictor]] — imports `active_predictor`; calls `active_predictor`
- [[Reference/Modules/learnloop/placement/signals|learnloop.placement.signals]] — imports `taught_first_by_predecessor`; calls `taught_first_by_predecessor`
- [[Reference/Modules/learnloop/placement/state|learnloop.placement.state]] — imports `choose_check_items`, `load_placement_state`, `order_new_material`, `placement_active`, `servable_open_episodes`, `unevidenced_return_active`; calls `choose_check_items`, `load_placement_state`, `order_new_material`, `placement_active`, `servable_open_episodes`, `unevidenced_return_active`
- [[Reference/Modules/learnloop/scheduling/device_eligibility|learnloop.scheduling.device_eligibility]] — imports `DeviceFilter`
- [[Reference/Modules/learnloop/scheduling/fsrs|learnloop.scheduling.fsrs]] — imports `FSRS6_DEFAULT_WEIGHTS`, `retrievability`; calls `retrievability`
- [[Reference/Modules/learnloop/scheduling/intent/serving|learnloop.scheduling.intent.serving]] — imports `intent_serving`; calls `intent_serving`
- [[Reference/Modules/learnloop/scheduling/intent_planner|learnloop.scheduling.intent_planner]] — imports `shadow_intent_plan`; calls `shadow_intent_plan`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]] — imports `publish_due`; calls `publish_due`
- [[Reference/Modules/learnloop/scheduling/selection_rewards|learnloop.scheduling.selection_rewards]] — imports `SchedulerIntent`, `ability_vector`, `item_demand_vector`, `score_selection_reward`; calls `ability_vector`, `item_demand_vector`, `score_selection_reward`
- [[Reference/Modules/learnloop/scheduling/serving_exclusions|learnloop.scheduling.serving_exclusions]] — imports `DEVICE_INELIGIBLE`, `PROBE_RESERVED_GATES`, `admission_reason`, `module`, `out_of_timing_serving_exclusions`, `reachable_withhold_reason`, `routine_serving_exclusions`; calls `admission_reason`, `hold_deferred_followups`, `out_of_timing_serving_exclusions`, `reachable_withhold_reason`, `routine_serving_exclusions`
- [[Reference/Modules/learnloop/scheduling/slate_record|learnloop.scheduling.slate_record]] — imports `TEACH_BACK_SESSION_CAP`, `TEACH_BACK_VALUE`, `merged_exclusions`, `module`, `record_slate`; calls `merged_exclusions`, `record_slate`, `slate_decision`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `ServingDraft`, `module`; calls `decide`, `gather`, `log_decision`, `read_answer_shown`, `retime`, `reveals_holding`
- [[Reference/Modules/learnloop/substrate/canonical_projection|learnloop.substrate.canonical_projection]] — imports `surface_group_id`; calls `surface_group_id`
- [[Reference/Modules/learnloop/substrate/instrument_serving|learnloop.substrate.instrument_serving]] — imports `unservable_reason`; calls `unservable_reason`
- [[Reference/Modules/learnloop/vault/lifecycle|learnloop.vault.lifecycle]] — imports `practice_item_servable`; calls `practice_item_servable`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `LoadedVault`, `PracticeItem`

### Platform and third-party dependencies

- Standard library: `__future__`, `copy`, `dataclasses`, `datetime`, `functools`, `hashlib`, `json`, `logging`, `math`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Start a Learning Cycle]]
- [[Continue a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]], [[Reference/Modules/learnloop/cli/runtime|learnloop.cli.runtime]], [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]], [[Reference/Modules/learnloop/daily_plan/slot_facts|learnloop.daily_plan.slot_facts]], [[Reference/Modules/learnloop/scheduling/evaluation|learnloop.scheduling.evaluation]] and 15 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/assumed_known_helpers.py](../../../../../../tests/assumed_known_helpers.py) — direct import
- [tests/daily_loop_reader_authored_practice_helpers.py](../../../../../../tests/daily_loop_reader_authored_practice_helpers.py) — direct import
- [tests/daily_plan_fakes.py](../../../../../../tests/daily_plan_fakes.py) — direct import
- [tests/due_queue_helpers.py](../../../../../../tests/due_queue_helpers.py) — direct import
- [tests/intent_fakes.py](../../../../../../tests/intent_fakes.py) — direct import
- [tests/intent_fix_round4_helpers.py](../../../../../../tests/intent_fix_round4_helpers.py) — direct import
- [tests/learner_pick_proposal_helpers.py](../../../../../../tests/learner_pick_proposal_helpers.py) — direct import
- [tests/plan_determinism_helpers.py](../../../../../../tests/plan_determinism_helpers.py) — direct import
- [tests/remediation_cold_retry_helpers.py](../../../../../../tests/remediation_cold_retry_helpers.py) — direct import
- [tests/teacher_te6_helpers.py](../../../../../../tests/teacher_te6_helpers.py) — direct import
- [tests/test_ad1_migration.py](../../../../../../tests/test_ad1_migration.py) — direct import
  - `test_a_served_revision_hashes_as_the_scheduler_snapshots_it`
- [tests/test_ad23_inversion.py](../../../../../../tests/test_ad23_inversion.py) — direct import
- [tests/test_assessment_hold_readers.py](../../../../../../tests/test_assessment_hold_readers.py) — direct import
  - `test_tui_keeps_a_held_draft_and_retries_automatic_grading_without_showing_the_key`
- [tests/test_attempts.py](../../../../../../tests/test_attempts.py) — direct import
  - `test_attempt_links_to_scheduler_slate_and_later_retention_label`
- [tests/test_certification_serving_reservation.py](../../../../../../tests/test_certification_serving_reservation.py) — direct import
  - `test_an_open_reservation_releases_when_the_task_expires`
  - `test_dead_by_date_matches_the_no_reservation_rows`
  - `test_dead_by_date_reads_agree_across_lazy_housekeeping`
  - `test_no_reservation_keeps_the_existing_certified_vault_queue_byte_identical`
  - `test_read_queue_withholds_the_reserved_question_and_names_why`
  - `test_reservation_uses_the_callers_pinned_date`
  - `test_the_reserved_question_is_administered_by_its_check_on_its_day`
- [tests/test_check_end_records.py](../../../../../../tests/test_check_end_records.py) — direct import
  - `test_a_certification_withdrawal_for_an_answer_shown_records_its_rows_as_its_causes`
  - `test_a_refused_certification_record_leaves_the_task_expired`
  - `test_mixed_certification_tasks_keep_another_tasks_rows_as_context_only`
  - `test_the_stage_records_read_only_sql_counts_ends_and_unknowns_as_written`
- [tests/test_cli_generate_practice.py](../../../../../../tests/test_cli_generate_practice.py) — direct import
  - `test_accepting_diagnostic_proposal_queues_today_followup`
- [tests/test_cold_start_revision.py](../../../../../../tests/test_cold_start_revision.py) — direct import
  - `test_scheduler_excludes_assessment_side_errors`
- [tests/test_collection_dataset.py](../../../../../../tests/test_collection_dataset.py) — direct import
  - `test_adjudication_accepts_evidence_keyed_by_a_non_id_primary_key`
  - `test_exact_offer_survives_refresh_recovery_and_dataset_export`
  - `test_final_offer_refuses_filtered_and_cross_session_candidates`
  - `test_scored_item_text_is_snapshotted_once_per_revision_and_exported`
  - `test_selection_decision_features_reference_the_item_and_stay_compact`
  - `test_writers_stamp_the_current_collection_version`
- [tests/test_compare_methods.py](../../../../../../tests/test_compare_methods.py) — direct import
  - `test_the_reveal_makes_the_cold_lane_treat_the_family_as_revealed_and_primes_the_next_attempt`
- [tests/test_contrast_pairs.py](../../../../../../tests/test_contrast_pairs.py) — direct import
  - `test_the_scheduler_records_a_serving_for_a_real_session`
- [tests/test_controller_ownership.py](../../../../../../tests/test_controller_ownership.py) — direct import
  - `test_legacy_scheduler_excludes_staged_owned_items`
  - `test_rollback_is_all_or_nothing_on_mid_failure`
  - `test_rollback_returns_to_legacy_and_restores_queue`
- [tests/test_controller_snapshot.py](../../../../../../tests/test_controller_snapshot.py) — direct import
- [tests/test_daily_loop_lo_lifecycle_serving.py](../../../../../../tests/test_daily_loop_lo_lifecycle_serving.py) — direct import
  - `test_follow_up_lanes_do_not_resurrect_items_of_an_inactive_lo`
- [tests/test_daily_plan_composition.py](../../../../../../tests/test_daily_plan_composition.py) — direct import
  - `test_a_check_miss_awaiting_its_diagnosis_stays_assumed_and_is_not_rechecked`
- [tests/test_daily_plan_review_regressions.py](../../../../../../tests/test_daily_plan_review_regressions.py) — direct import
- [tests/test_data_capture_codex_review.py](../../../../../../tests/test_data_capture_codex_review.py) — direct import
  - `test_f3_every_evaluated_probe_keeps_its_forecast_in_the_receipt_only`
- [tests/test_device_eligibility.py](../../../../../../tests/test_device_eligibility.py) — direct import
  - `test_a_check_once_asks_the_same_gate`
- [tests/test_diagnostic_probe_freshness.py](../../../../../../tests/test_diagnostic_probe_freshness.py) — direct import
  - `test_diagnostic_probe_is_servable_when_injected_by_id_via_followup_task`
  - `test_probe_selection_hard_excludes_an_already_seen_surface_group`
- [tests/test_diagnostic_probe_single_use.py](../../../../../../tests/test_diagnostic_probe_single_use.py) — direct import
- [tests/test_due_queue_golden.py](../../../../../../tests/test_due_queue_golden.py) — direct import
  - `test_a_phone_build`
  - `test_a_phone_read_where_no_item_reaches_the_episode`
  - `test_a_read_build_under_recall_targets`
  - `test_a_read_build_with_a_limit`
  - `test_a_read_build_with_no_session`
  - `test_a_read_build_with_no_session_that_withholds_for_each_gate`
  - `test_a_read_build_with_the_same_session`
  - `test_a_read_where_an_item_of_the_probes_lo_waits_for_its_check`
  - `test_a_serving_build_that_values_the_episodes_probes`
  - `test_a_serving_build_that_withholds_for_each_gate`
  - `test_a_serving_build_under_recall_targets_and_a_check_on_the_probes_lo`
  - `test_a_serving_build_with_a_limit_and_a_generated_follow_up`
  - `test_a_serving_build_with_a_session`
  - `test_a_serving_build_with_nothing_to_serve`
  - `test_the_admission_goldens_reach_their_paths`
  - `test_the_probe_value_decision_reads_nothing_where_it_is_computed`
  - `test_the_vault_reaches_every_stage`
- [tests/test_due_queue_read_builds.py](../../../../../../tests/test_due_queue_read_builds.py) — direct import
  - `test_a_read_build_with_a_session_leaves_the_committed_presentation`
  - `test_a_read_build_with_a_session_records_no_contrast_pair_serving`
  - `test_the_serving_build_still_invalidates_a_presentation_with_no_place`
  - `test_the_staged_comparator_records_no_serving`
- [tests/test_due_queue_stages.py](../../../../../../tests/test_due_queue_stages.py) — direct import
  - `test_the_ranking_reads_nothing`
- [tests/test_e2e_codex_mock.py](../../../../../../tests/test_e2e_codex_mock.py) — direct import
  - `test_codex_mocked_end_to_end`
- [tests/test_evaluation.py](../../../../../../tests/test_evaluation.py) — direct import
  - `test_propensity_report_marks_composed_offers_unavailable_not_degenerate`
  - `test_report_on_real_session_flow`
- [tests/test_evsi_router_composition.py](../../../../../../tests/test_evsi_router_composition.py) — direct import
  - `test_a_probe_the_eig_chose_records_no_draw`
  - `test_an_explored_probes_forecast_says_the_scheduler_drew_it`
- [tests/test_evsi_staged_binding.py](../../../../../../tests/test_evsi_staged_binding.py) — direct import
- [tests/test_exam_pool.py](../../../../../../tests/test_exam_pool.py) — direct import
  - `test_scheduler_skips_reserved_items`
- [tests/test_exam_protection_review.py](../../../../../../tests/test_exam_protection_review.py) — direct import
- [tests/test_followup_codex_review.py](../../../../../../tests/test_followup_codex_review.py) — direct import
  - `test_f3_a_crash_after_the_file_leaves_an_identified_parked_item`
- [tests/test_followup_diagnostic_selection.py](../../../../../../tests/test_followup_diagnostic_selection.py) — direct import
  - `test_repair_journey_task_with_administered_diagnostic_still_serves`
  - `test_stale_generic_task_with_administered_diagnostic_is_refused`
- [tests/test_followup_single_use.py](../../../../../../tests/test_followup_single_use.py) — direct import
  - `test_reserved_until_served_then_closed_for_every_selector`
- [tests/test_followups.py](../../../../../../tests/test_followups.py) — direct import
  - `test_manual_override_forces_followup_when_gate_silent`
  - `test_negative_surprise_followup_stops_forcing_after_followup_attempt`
  - `test_negative_surprise_inserts_followup_when_item_exists`
- [tests/test_forced_withdrawal_records.py](../../../../../../tests/test_forced_withdrawal_records.py) — direct import
  - `test_a_cold_check_served_as_practice_or_displaced_leaves_a_record`
- [tests/test_frozen_intent_view.py](../../../../../../tests/test_frozen_intent_view.py) — direct import
  - `test_a_frozen_view_not_asked_for_anchors_raises_rather_than_reads`
  - `test_the_frozen_view_answers_as_the_live_one_without_reading`
  - `test_the_teach_back_site_values_from_a_context_that_reads_nothing`
- [tests/test_goal_frontier.py](../../../../../../tests/test_goal_frontier.py) — direct import
  - `test_cold_start_lo_on_frontier_is_schedulable`
  - `test_goal_quota_guarantees_floor_share_at_top_of_queue`
  - `test_known_gap_and_uncertain_facets_are_both_on_frontier`
  - `test_no_active_goals_means_no_goal_frontier`
  - `test_unexamined_facet_on_goal_frontier_scales_by_goal_priority`
- [tests/test_instrument_servability_journeys.py](../../../../../../tests/test_instrument_servability_journeys.py) — direct import
  - `test_a_delayed_followup_can_serve_an_instrument`
- [tests/test_intent_exclusion.py](../../../../../../tests/test_intent_exclusion.py) — direct import
- [tests/test_intent_fix_round4.py](../../../../../../tests/test_intent_fix_round4.py) — direct import
  - `test_f14_the_teach_back_count_cap_never_drops_a_check`
- [tests/test_intent_fix_round7.py](../../../../../../tests/test_intent_fix_round7.py) — direct import
  - `test_f22_an_admission_error_is_a_named_refusal_not_an_exception`
- [tests/test_intent_orchestrator_rulings.py](../../../../../../tests/test_intent_orchestrator_rulings.py) — direct import
  - `test_r1_check_selection_asks_the_builds_admission_predicate`
  - `test_r1_every_gate_of_the_build_is_the_admission_predicates`
  - `test_r1_the_predicate_names_the_freshness_reserve_for_a_check_candidate`
- [tests/test_intent_planner.py](../../../../../../tests/test_intent_planner.py) — direct import
- [tests/test_intent_recall_targets.py](../../../../../../tests/test_intent_recall_targets.py) — direct import
  - `test_identity_at_090_uncommitted_items_are_served_exactly_as_with_no_commitment`
- [tests/test_item_authoring.py](../../../../../../tests/test_item_authoring.py) — direct import
  - `test_retire_item_stops_all_serving`
- [tests/test_k1_remediation_cold_reservation.py](../../../../../../tests/test_k1_remediation_cold_reservation.py) — direct import
  - `test_a_cold_retry_that_expires_unanswered_releases_its_reservation`
  - `test_a_reserved_cold_item_is_named_and_counted_by_the_slate_and_why`
  - `test_below_mvp_0_64_the_routine_due_queue_withholds_a_cold_item_only_while_its_check_is_pending`
- [tests/test_km5_sim_gates.py](../../../../../../tests/test_km5_sim_gates.py) — direct import
  - `test_shadow_intent_logs_practice_integration_at_the_right_moment`
- [tests/test_large_practice_flow.py](../../../../../../tests/test_large_practice_flow.py) — direct import
  - `test_many_open_text_practice_items_schedule_and_record_attempt`
- [tests/test_learner_text_gaps_flow.py](../../../../../../tests/test_learner_text_gaps_flow.py) — direct import
- [tests/test_learner_text_gaps_review.py](../../../../../../tests/test_learner_text_gaps_review.py) — direct import
  - `test_f13_the_pipeline_switched_off_queues_exactly_as_the_predecessor_version`
- [tests/test_lesson_reply_report.py](../../../../../../tests/test_lesson_reply_report.py) — direct import
  - `test_a_certification_withdrawal_with_a_record_is_classified_and_its_stated_exclusion_is_said`
  - `test_a_cold_retry_withdrawn_on_unopened_replies_before_any_attempt_is_counted_once_and_one_attempted_first_is_not`
- [tests/test_migrations.py](../../../../../../tests/test_migrations.py) — direct import
  - `test_head_163_database_upgrades_to_snapshots_and_fk_free_adjudications`
- [tests/test_next_practice.py](../../../../../../tests/test_next_practice.py) — direct import
  - `test_a_writable_read_of_the_due_queue_would_have_changed_it`
- [tests/test_placement_diagnosis_decides.py](../../../../../../tests/test_placement_diagnosis_decides.py) — direct import
  - `test_a_diagnosis_that_never_lands_stops_holding_the_check`
  - `test_a_miss_the_diagnosis_does_not_call_a_gap_keeps_the_topic_in_maintenance`
  - `test_the_decision_waits_while_the_diagnosis_is_pending`
  - `test_the_kill_switch_ignores_diagnosis_decided_outcomes`
- [tests/test_placement_fixture_copies.py](../../../../../../tests/test_placement_fixture_copies.py) — direct import
  - `test_no_lo_answered_without_a_due_time_leaves_the_queue_at_the_latest_tag`
  - `test_placement_ignores_unanswered_opening_episodes_on_fixture_copies`
  - `test_the_hole_stays_at_the_old_tag_and_with_the_switch_off`
- [tests/test_placement_opening_probes.py](../../../../../../tests/test_placement_opening_probes.py) — direct import
  - `test_an_answered_opening_episode_is_not_ignored`
  - `test_an_in_progress_opening_episode_serves_no_probe_and_is_not_parked`
  - `test_the_overconfidence_list_adopts_an_ignored_episode`
  - `test_unanswered_opening_episodes_are_ignored_and_their_los_start_as_learning`
- [tests/test_placement_unevidenced_return.py](../../../../../../tests/test_placement_unevidenced_return.py) — direct import
  - `test_a_primed_first_answer_on_an_only_item_is_lost_below_the_tag_and_starts_as_learning_at_it`
  - `test_a_spent_diagnostic_probe_stays_spent`
- [tests/test_plan_determinism.py](../../../../../../tests/test_plan_determinism.py) — direct import
  - `test_a_greedy_scheduler_session_never_draws_and_logs_the_greedy_design`
  - `test_the_per_session_draw_keeps_its_own_path`
  - `test_the_plans_scheduler_session_is_greedy_only_where_the_router_composes_today`
- [tests/test_plan_determinism_landing.py](../../../../../../tests/test_plan_determinism_landing.py) — direct import
  - `test_the_plans_scheduler_session_at_mvp024`
- [tests/test_practice_index_admission.py](../../../../../../tests/test_practice_index_admission.py) — direct import
  - `test_everything_the_scheduler_would_serve_is_admitted`
  - `test_shared_rules_exclude_exactly_what_the_scheduler_drops`
- [tests/test_practice_information.py](../../../../../../tests/test_practice_information.py) — direct import
  - `test_boundary_item_maximizes_information`
  - `test_claim_seeded_theta_shifts_information`
  - `test_practice_information_never_reaches_priority`
- [tests/test_probe_episodes.py](../../../../../../tests/test_probe_episodes.py) — direct import
  - `test_pending_items_episode_keeps_lo_schedulable_with_belief_updates`
  - `test_scheduler_slate_atomically_commits_its_selected_probe_presentation`
- [tests/test_probe_pool_empty.py](../../../../../../tests/test_probe_pool_empty.py) — direct import
  - `test_scheduler_build_raises_the_notice_without_a_provider`
- [tests/test_probe_remint.py](../../../../../../tests/test_probe_remint.py) — direct import
- [tests/test_probe_router_authority.py](../../../../../../tests/test_probe_router_authority.py) — direct import
  - `test_h_the_scheduler_withholds_a_probe_whose_value_does_not_pay`
- [tests/test_probe_router_continuation.py](../../../../../../tests/test_probe_router_continuation.py) — direct import
  - `test_a_flat_instrument_the_router_asks_is_admitted_and_served_first_whatever_its_eig`
- [tests/test_probe_router_worth_gates.py](../../../../../../tests/test_probe_router_worth_gates.py) — direct import
  - `test_a_router_selected_probe_is_served_answered_and_ended_with_every_legacy_worth_gate_raising`
- [tests/test_probe_surface_mint.py](../../../../../../tests/test_probe_surface_mint.py) — direct import
  - `test_minted_surface_serves_through_the_probe_branch_and_is_single_use`
- [tests/test_provenance.py](../../../../../../tests/test_provenance.py) — direct import
  - `test_a_rebuild_never_calls_the_record_and_keeps_its_rows`
- [tests/test_remediation_cold_retry.py](../../../../../../tests/test_remediation_cold_retry.py) — direct import
  - `test_only_the_cold_lane_is_deferred_by_a_reveal`
- [tests/test_reveal_read_identity.py](../../../../../../tests/test_reveal_read_identity.py) — direct import
- [tests/test_router_offer_log.py](../../../../../../tests/test_router_offer_log.py) — direct import
  - `test_a_committed_presentation_is_logged_as_the_continue_choice`
  - `test_a_draw_composition_always_undoes_is_logged_as_deterministic`
  - `test_a_recomposition_that_disagrees_with_the_served_head_is_refused`
  - `test_candidate_propensities_are_one_distribution_with_continue_counted_once`
  - `test_every_counterfactual_outcome_reproduces_the_build_that_draw_would_make`
  - `test_the_snapshot_hash_covers_the_decision_inputs_not_the_build_time`
- [tests/test_router_probe_ties.py](../../../../../../tests/test_router_probe_ties.py) — direct import
  - `test_a_greedy_probe_presentation_carries_no_exploration_mark`
  - `test_an_explored_probe_presentation_is_marked_as_drawn_not_as_the_eig_choice`
  - `test_successor_admits_probe_near_ties_both_ways`
  - `test_teach_back_items_are_probe_near_ties`
  - `test_the_draw_can_displace_a_probe`
- [tests/test_scheduler.py](../../../../../../tests/test_scheduler.py) — direct import
  - `test_a_clean_cold_task_is_served_as_the_cold_lane`
  - `test_a_revealed_cold_task_is_withheld_and_says_so_in_the_slate`
  - `test_a_side_effect_free_build_withholds_without_rescheduling`
  - `test_frontier_items_attempted_today_rotate_behind_fresh_ones`
  - `test_inserted_followup_records_its_lane`
  - `test_ordinary_due_pick_carries_no_followup_kind`
  - `test_rotation_leaves_non_frontier_slots_untouched`
  - `test_rotation_no_op_when_all_frontier_items_attempted_today`
  - `test_scheduler_bulk_loads_item_quality_once`
  - `test_scheduler_candidate_logs_are_retained_per_configured_limit`
  - `test_scheduler_orders_eligible_items_by_selection_reward_before_id`
  - `test_scheduler_persists_bounded_reward_debug_and_rejected_candidates`
  - `test_scheduler_preserves_draw_diagnostics_without_claiming_final_propensity`
  - `test_scheduler_scores_due_goal_item`
  - `test_scheduler_selects_item_on_weak_canonical_facet_boundary`
  - `test_selection_propensities_epsilon_split_over_near_ties`
  - `test_selection_propensities_greedy_when_disabled_or_singleton`
  - `test_selection_propensities_window_excludes_far_candidates`
  - `test_unrecognised_followup_action_reports_the_lane_it_lands_on`
- [tests/test_scheduler_golden.py](../../../../../../tests/test_scheduler_golden.py) — direct import
  - `test_scheduler_forgetting_risk_zero_before_due_date`
  - `test_scheduler_goal_frontier_follows_explicit_scope_only`
  - `test_scheduler_recent_error_decays_by_exp_days_over_seven`
  - `test_scheduler_ties_by_lowest_practice_item_id_and_filters_inactive`
- [tests/test_scheduler_probe_eig.py](../../../../../../tests/test_scheduler_probe_eig.py) — direct import
  - `test_probe_eig_included_only_for_in_progress_probe`
  - `test_probe_eig_persisted_in_scheduler_explanation`
  - `test_probe_eig_uses_prospective_familiarity_discount`
  - `test_readiness_factor_is_persisted_without_changing_priority`
  - `test_scheduler_explanations_persist_only_for_named_sessions`
  - `test_short_session_keeps_probe_eig_when_probe_is_only_reason`
  - `test_short_session_suppresses_probe_eig`
- [tests/test_scheduler_requested_floor.py](../../../../../../tests/test_scheduler_requested_floor.py) — direct import
  - `test_cap_limits_number_pulled`
  - `test_cap_two_pulls_both_in_requested_order`
  - `test_ineligible_requested_item_is_never_forced_in`
  - `test_noop_when_cap_zero_or_nothing_requested`
  - `test_requested_floor_honored_before_limit_slice`
  - `test_requested_item_pulled_to_front`
  - `test_requested_item_surfaces_and_respects_gates`
  - `test_stateless_requested_item_survives_eligibility`
- [tests/test_section_question_parts.py](../../../../../../tests/test_section_question_parts.py) — direct import
  - `test_first_of_eight_topics_is_served_while_the_second_is_being_written`
- [tests/test_serve_eligibility.py](../../../../../../tests/test_serve_eligibility.py) — direct import
  - `test_the_queue_serves_a_cold_retry_submit_would_prime_as_practice_and_ends_it_honestly`
  - `test_the_real_serve_paths_agree_with_submit`
- [tests/test_serve_eligibility_review.py](../../../../../../tests/test_serve_eligibility_review.py) — direct import
  - `test_f2_a_certification_probe_whose_answer_was_shown_expires_unmeasured`
  - `test_f2_a_non_persisting_read_withdraws_nothing`
  - `test_f3_a_cold_check_is_never_served_on_an_item_practised_since_it_was_set`
  - `test_f3_a_cold_check_served_unpractised_is_still_served`
  - `test_f3_a_delayed_open_and_submit_after_a_withdrawing_build_are_plain_practice`
- [tests/test_serving_draft_exemption.py](../../../../../../tests/test_serving_draft_exemption.py) — direct import
  - `test_a_serving_batch_reads_the_sessions_draft_once_however_many_items`
  - `test_an_unreadable_checkpoint_exempts_nothing_and_the_ledger_is_read_as_usual`
  - `test_the_serves_reading_of_its_own_draft_is_never_replayed`
- [tests/test_sidecar_queue_serialization.py](../../../../../../tests/test_sidecar_queue_serialization.py) — direct import
  - `test_queue_serialization_bulk_loads_state_once`
- [tests/test_sidecar_serializer_snapshot.py](../../../../../../tests/test_sidecar_serializer_snapshot.py) — direct import
  - `test_queue_practice_and_reader_wire_snapshots`
- [tests/test_slate_record.py](../../../../../../tests/test_slate_record.py) — direct import
  - `test_a_persisting_build_writes_one_slate_record_with_its_exclusions`
  - `test_a_placement_check_records_why_its_lo_items_were_not_candidates`
  - `test_a_record_that_cannot_be_written_changes_nothing_served`
  - `test_reads_write_no_slate_record`
  - `test_why_names_the_rule_that_kept_an_item_off_the_slate`
- [tests/test_sqlite_wal_lifecycle.py](../../../../../../tests/test_sqlite_wal_lifecycle.py) — direct import
  - `test_wal_stays_bounded_across_twenty_queue_builds_on_a_fixture_copy`
- [tests/test_staged_policy.py](../../../../../../tests/test_staged_policy.py) — direct import
- [tests/test_staged_policy_evsi.py](../../../../../../tests/test_staged_policy_evsi.py) — direct import
- [tests/test_staged_policy_short_session.py](../../../../../../tests/test_staged_policy_short_session.py) — direct import
- [tests/test_state_sync.py](../../../../../../tests/test_state_sync.py) — direct import
  - `test_state_sync_enters_probe_for_new_active_goal_learning_object`
  - `test_state_sync_enters_probe_for_new_active_learning_object_without_goal`
  - `test_state_sync_enters_probe_when_practice_item_arrives_after_learning_object`
- [tests/test_teach_back.py](../../../../../../tests/test_teach_back.py) — direct import
  - `test_scheduler_caps_teach_back_items_per_queue`
  - `test_teach_back_stays_weakly_schedulable_on_solid_knowledge`
- [tests/test_teacher_te6_delayed_check_walk.py](../../../../../../tests/test_teacher_te6_delayed_check_walk.py) — direct import
  - `test_the_plan_previews_a_published_checks_question_and_never_its_key_rubric_or_hints`
- [tests/test_teacher_te6_delayed_doors.py](../../../../../../tests/test_teacher_te6_delayed_doors.py) — direct import
  - `test_before_its_date_it_is_sealed_and_no_build_publishes_it`
  - `test_on_its_date_only_its_own_check_opens_it_and_the_first_serve_burns_it`
- [tests/test_tui_today.py](../../../../../../tests/test_tui_today.py) — direct import
  - `test_today_queue_matches_scheduler_and_opens_practice`
- [tests/test_untaken_repair_episode.py](../../../../../../tests/test_untaken_repair_episode.py) — direct import
  - `test_at_the_tag_the_routine_queue_withholds_the_cold_item_while_the_episode_is_open`
- [tests/test_ux_phase4_feedback.py](../../../../../../tests/test_ux_phase4_feedback.py) — direct import
  - `test_f1j_no_serve_path_serves_a_cold_check_submit_would_prime`
  - `test_f1k_a_future_task_never_masks_a_due_one`
  - `test_f1l_a_hold_that_lifts_today_waits_instead_of_finishing_the_plan`
  - `test_f1l_the_scheduler_never_commits_or_serves_a_covered_probe`
- [tests/test_voi_forecasts.py](../../../../../../tests/test_voi_forecasts.py) — direct import
- [tests/test_voi_merge_composition.py](../../../../../../tests/test_voi_merge_composition.py) — direct import
  - `test_a_dropped_teach_back_is_not_administered`
  - `test_an_explored_probe_value_forecast_carries_router_r1s_marker`
  - `test_teach_back_offers_log_one_forecast_per_teach_back_per_offer`
  - `test_the_report_scores_a_kept_teach_back_through_its_offers_candidate`
  - `test_the_robust_gates_counterfactual_is_never_logged_as_a_gate_decision`
- [tests/test_voi_stopping.py](../../../../../../tests/test_voi_stopping.py) — direct import
  - `test_a_second_teach_back_that_tells_the_same_thing_is_not_admitted`
  - `test_a_served_probe_records_its_probability_over_the_composed_queue`
  - `test_a_sole_teach_back_is_valued_and_receipted`
  - `test_a_teach_back_whose_value_does_not_pay_is_dropped_the_first_included`
  - `test_an_explored_probe_carries_its_own_forecast`
  - `test_at_the_successor_value_keeps_asking_past_the_former_cap`
  - `test_at_the_successor_value_stops_an_episode_whose_next_observation_does_not_pay`
  - `test_teach_backs_stay_while_their_conditional_value_pays`
  - `test_the_decision_features_receipt_reads_the_overlay_and_says_so`
  - `test_the_kill_switch_serves_mvp020s_probe_queue_exactly`
- [tests/test_voi_v2.py](../../../../../../tests/test_voi_v2.py) — direct import
  - `test_a_value_continue_past_the_gate_carries_its_verdict_on_the_committed_receipt`
  - `test_at_their_restore_values_the_switches_reproduce_the_branchs_decisions_exactly`
  - `test_each_switch_alone_moves_only_its_own_decisions`
  - `test_in_the_real_probe_vault_the_gate_no_longer_ends_a_paying_episode`
  - `test_rank_feasible_values_the_episode_at_the_configured_quantile`
  - `test_robust_batch_evsi_is_the_robust_quantile_of_the_joint_evsi_per_member`
  - `test_the_lookahead_acts_at_probe_episodes_only`
  - `test_the_lookahead_does_not_run_when_a_single_check_pays_or_rank_abstains`
  - `test_the_value_gate_reads_the_configured_robust_quantile`
- [tests/voi_restore_scenarios.py](../../../../../../tests/voi_restore_scenarios.py) — direct import
- [tests/voi_stopping_helpers.py](../../../../../../tests/voi_stopping_helpers.py) — direct import
- [tests/why_cases_helpers.py](../../../../../../tests/why_cases_helpers.py) — direct import

## Modification guidance

- Change scheduler policy here when scheduling owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/scheduling/scheduler.py](../../../../../../src/learnloop/scheduling/scheduler.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
