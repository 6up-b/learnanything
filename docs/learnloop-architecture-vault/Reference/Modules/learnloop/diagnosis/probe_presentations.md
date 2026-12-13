---
title: "learnloop.diagnosis.probe_presentations"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/diagnosis/probe_presentations.py"
source_paths:
  - "src/learnloop/diagnosis/probe_presentations.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.diagnosis"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Process Model Output"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.diagnosis.probe_presentations module"
  - "src/learnloop/diagnosis/probe_presentations.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-diagnosis"
---

# `learnloop.diagnosis.probe_presentations`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.diagnosis.probe_presentations` exists within [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] to own the behavior summarized by its module contract: Committed diagnostic presentations and the gates that admit them.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/diagnosis/probe_presentations.py](../../../../../../src/learnloop/diagnosis/probe_presentations.py) |
| Source lines | 724 |
| Owning package | [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `shadow_selection_rankings(candidates: list[EligibleInstrument], *, top_k: int=3) -> dict[str, list[str]]` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 38) — Alternative selection-policy rankings for shadow logging.
- `class RoutineDisplayCovered(Exception)` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 74) — A probe or placement presentation refused: the item's answer was shown, so it cannot test the learner (the one eligibility decision, ``serve_eligibility.decide(..., PROBE)``).
  - `__init__(self, practice_item_id: str, *, decision: object | None=None) -> None` (line 82; internal)
- `probe_eligibility(repository: Repository, practice_item_id: str, *, clock: Clock | None=None)` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 93) — The one eligibility decision for a probe or placement presentation of the item now (``serve_eligibility``, request ``PROBE``), read as at ``mvp-0.27``; the guards below ask it.
- `routine_display_covers_item(repository: Repository, practice_item_id: str, *, clock: Clock | None=None) -> bool` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 106) — Was the item's answer shown, so that no probe may test it now?
- `refuse_routine_display_covered(repository: Repository, practice_item_id: str, *, clock: Clock | None=None) -> None` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 119) — Raise :class:`RoutineDisplayCovered` when a probe of the item cannot test the learner now (the one eligibility decision refuses it): the one guard every presentation commit (and serve) passes through.
- `class EpisodeOwned(Exception)` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 141) — A presentation refused at commit: its episode belongs to a decision that did not supply it (a standing pin of another decision, or a router-owned episode between blocks, whose next observation only the router decides).
  - `__init__(self, episode_id: str, reason: str) -> None` (line 145; internal)
- `ownership_refusal(vault: LoadedVault, repository: Repository, episode: ProbeEpisodeRecord, extra_selection_components: Mapping[str, Any] | None) -> str | None` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 151) — Why this commit may not supply the episode's next presentation, or None.
- `commit_presentation(vault: LoadedVault, repository: Repository, episode: ProbeEpisodeRecord, eligible: EligibleInstrument, *, scheduler_candidate_id: str | None=None, extra_selection_components: Mapping[str, Any] | None=None, candidates: list[EligibleInstrument] | None=None, supersede_active: bool=True, clock: Clock | None=None) -> ProbePresentationRecord` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 176) — Durably commit the selection before the item is returned to the client.
- `record_presentation_forecast(vault: LoadedVault, repository: Repository, presentation: ProbePresentationRecord, *, learning_object_id: str | None=None, candidate_count: int | None=None, clock: Clock | None=None) -> None` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 232) — EVSI calibration: log the forecast this probe selection ran on.
- `presentation_commit_payload(vault: LoadedVault, repository: Repository, episode: ProbeEpisodeRecord, eligible: EligibleInstrument, *, scheduler_candidate_id: str | None=None, extra_selection_components: Mapping[str, Any] | None=None, candidates: list[EligibleInstrument] | None=None, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 284) — Build the frozen presentation row before its owning transaction.
- `class LearnerRefusedPin(Exception)` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 415) — The probe router's learner lane: the learner said "Not now", "Teach me now" or no more diagnostics after accepting the quick check, so its pin was retired before it was ever shown.
  - `__init__(self, presentation_id: str, preference: str) -> None` (line 419; internal)
- `learner_refused_pin(repository: Repository, presentation: ProbePresentationRecord) -> str | None` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 425) — The refusal that retires a learner-lane router pin before its first display, or None: the learner's current preference on the pin's factor, read with the scope the status reads it (the factor, its learning object, the pin's session), when it refuses.
- `class ProtectedInstrument(Exception)` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 452) — A committed presentation's item became exam material the session serve refuses (reserved for a goal's held-out exam, or made from held-out material) after it was committed: ended unshown, never served.
  - `__init__(self, presentation_id: str, practice_item_id: str, reason: str) -> None` (line 456; internal)
- `serve_presentation(repository: Repository, presentation_id: str, *, vault: LoadedVault, clock: Clock | None=None) -> None` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 463) — Mark a committed presentation served: the administration itself, and the only path to ``served``.
- `probe_serving_block_reason(vault: LoadedVault, repository: Repository, *, session_id: str | None=None, cap_lifted: bool=False) -> str | None` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 502) — The probe orchestration gate shared by every serving surface.
- `probe_value_block_reason(vault: LoadedVault, repository: Repository, episode: 'ProbeEpisodeRecord', practice_item_id: str, *, session_id: str | None=None, cap_lifted: bool=False) -> tuple[str | None, dict[str, Any] | None]` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 539) — mvp-0.21 (voi_stopping, site ``probe_episode``): may this item be the episode's next observation?
- `commit_item_presentation(vault: LoadedVault, repository: Repository, episode: 'ProbeEpisodeRecord', item, hypothesis_set, *, extra_selection_components: Mapping[str, Any] | None=None, clock: Clock | None=None)` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 595) — Commit and serve a presentation for one specific item.
- `class PresentationValidation` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 642)
- `validate_presentation_for_submission(repository: Repository, presentation_id: str, *, practice_item_id: str, attempt_id: str | None=None, clock: Clock | None=None) -> PresentationValidation` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 649) — Submission validation: active, same episode/item/segment, unexpired, unconsumed.
- `committed_presentation_for_open(repository: Repository, episode: Any, session_id: str | None) -> Any` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 694) — The durable presentation this open of the item should consume.

### Module constants

- `PROBE_ITEM_ANSWER_SHOWN` ([src/learnloop/diagnosis/probe_presentations.py](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 90)
- `EPISODE_RESERVED` ([src/learnloop/diagnosis/probe_presentations.py](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 138)
- `LEARNER_REFUSED_PROBE` ([src/learnloop/diagnosis/probe_presentations.py](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 412)
- `OTHER_SESSION` ([src/learnloop/diagnosis/probe_presentations.py](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 691)

## Internal implementation anchors

- `_robust_channel_pin(repository: Repository, episode: ProbeEpisodeRecord, eligible: EligibleInstrument, belief: Mapping[str, float]) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/diagnosis/probe_presentations.py), line 376) — The mvp-0.8 decision-time channel pin + robust product for the chosen candidate.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `validate_presentation_for_submission`; statically calls `validate_presentation_for_submission`
- [[Reference/Modules/learnloop/daily_plan/probe_continuation|learnloop.daily_plan.probe_continuation]] — imports `commit_presentation`; statically calls `commit_presentation`
- [[Reference/Modules/learnloop/diagnosis/probe_dialogue|learnloop.diagnosis.probe_dialogue]] — imports `EpisodeOwned`, `ProtectedInstrument`, `RoutineDisplayCovered`, `commit_presentation`, `serve_presentation`; statically calls `commit_presentation`, `serve_presentation`
- [[Reference/Modules/learnloop/diagnosis/probe_evidence|learnloop.diagnosis.probe_evidence]] — imports `validate_presentation_for_submission`; statically calls `validate_presentation_for_submission`
- [[Reference/Modules/learnloop/diagnosis/probe_offer|learnloop.diagnosis.probe_offer]] — imports `EpisodeOwned`, `RoutineDisplayCovered`, `commit_presentation`, `routine_display_covers_item`; statically calls `commit_presentation`, `routine_display_covers_item`
- [[Reference/Modules/learnloop/scheduling/scheduler|learnloop.scheduling.scheduler]] — imports `EpisodeOwned`, `RoutineDisplayCovered`, `presentation_commit_payload`, `probe_serving_block_reason`, `record_presentation_forecast`; statically calls `presentation_commit_payload`, `probe_serving_block_reason`, `record_presentation_forecast`
- [[Reference/Modules/learnloop/sim/diagnostic_validation|learnloop.sim.diagnostic_validation]] — imports `RoutineDisplayCovered`, `commit_presentation`, `serve_presentation`; statically calls `commit_presentation`, `serve_presentation`
- [[Reference/Modules/learnloop/tui/screens/practice|learnloop.tui.screens.practice]] — imports `LearnerRefusedPin`, `ProtectedInstrument`, `RoutineDisplayCovered`, `commit_item_presentation`, `probe_serving_block_reason`, `probe_value_block_reason`, `serve_presentation`; statically calls `commit_item_presentation`, `probe_serving_block_reason`, `probe_value_block_reason`, `serve_presentation`
- [[Reference/Modules/learnloop_sidecar/handlers/practice|learnloop_sidecar.handlers.practice]] — imports `LEARNER_REFUSED_PROBE`, `LearnerRefusedPin`, `OTHER_SESSION`, `PROBE_ITEM_ANSWER_SHOWN`, `ProtectedInstrument`, `RoutineDisplayCovered`, `commit_item_presentation`, `committed_presentation_for_open`, `probe_serving_block_reason`, `probe_value_block_reason`, `routine_display_covers_item`, `serve_presentation`, `validate_presentation_for_submission`; statically calls `commit_item_presentation`, `committed_presentation_for_open`, `probe_serving_block_reason`, `probe_value_block_reason`, `routine_display_covers_item`, `serve_presentation`, `validate_presentation_for_submission`
- [[Reference/Modules/learnloop_sidecar/lesson_reply_line|learnloop_sidecar.lesson_reply_line]] — imports `OTHER_SESSION`, `committed_presentation_for_open`, `probe_eligibility`; statically calls `committed_presentation_for_open`, `probe_eligibility`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `parse_utc`, `utc_now_iso`; calls `parse_utc`, `utc_now_iso`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `ProbePresentationRecord`, `Repository`
- [[Reference/Modules/learnloop/db/stores/probes|learnloop.db.stores.probes]] — imports `ProbeEpisodeRecord`
- [[Reference/Modules/learnloop/diagnosis/probe_completion|learnloop.diagnosis.probe_completion]] — imports `robust_gate_counterfactual`; calls `robust_gate_counterfactual`
- [[Reference/Modules/learnloop/diagnosis/probe_episodes|learnloop.diagnosis.probe_episodes]] — imports `EligibleInstrument`, `PROBE_ITEM_PROTECTED`, `_entropy`, `effective_qualifying_total`, `eligible_instruments`, `episode_hypothesis_set`, `episode_posterior`, `item_refusals`, `qualifying_observation_count`, `router_selected_episode`, `session_qualifying_total`; calls `_entropy`, `effective_qualifying_total`, `eligible_instruments`, `episode_hypothesis_set`, `episode_posterior`, `item_refusals`, `qualifying_observation_count`, `router_selected_episode`, `session_qualifying_total`
- [[Reference/Modules/learnloop/diagnosis/probe_facts|learnloop.diagnosis.probe_facts]] — imports `REFUSING_PREFERENCES`
- [[Reference/Modules/learnloop/diagnosis/probe_families|learnloop.diagnosis.probe_families]] — imports `SELECTION_POLICY_VERSION`, `instrument_expected_information_gain`; calls `instrument_expected_information_gain`
- [[Reference/Modules/learnloop/diagnosis/probe_hard_stops|learnloop.diagnosis.probe_hard_stops]] — imports `learner_preference`, `standing_owned_pin`; calls `learner_preference`, `standing_owned_pin`
- [[Reference/Modules/learnloop/diagnosis/probe_robust|learnloop.diagnosis.probe_robust]] — imports `instrument_ensemble`, `load_pinned_channel`; calls `instrument_ensemble`, `load_pinned_channel`
- [[Reference/Modules/learnloop/diagnosis/robust_composition|learnloop.diagnosis.robust_composition]] — imports `robust_eig_per_second`; calls `robust_eig_per_second`
- [[Reference/Modules/learnloop/diagnosis/voi_forecasting|learnloop.diagnosis.voi_forecasting]] — imports `record_probe_presentation_forecast`, `record_value_decision_forecast`; calls `record_probe_presentation_forecast`, `record_value_decision_forecast`
- [[Reference/Modules/learnloop/diagnosis/voi_stopping|learnloop.diagnosis.voi_stopping]] — imports `SITE_PROBE_EPISODE`, `module`, `voi_stopping_active`; calls `VoiContext`, `probe_episode_decision`, `voi_stopping_active`, `with_robust_gate_counterfactual`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `module`; calls `decide`, `gather`, `log_decision`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `LoadedVault`

### Platform and third-party dependencies

- Standard library: `__future__`, `dataclasses`, `datetime`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/daily_plan/probe_continuation|learnloop.daily_plan.probe_continuation]], [[Reference/Modules/learnloop/diagnosis/probe_dialogue|learnloop.diagnosis.probe_dialogue]], [[Reference/Modules/learnloop/diagnosis/probe_evidence|learnloop.diagnosis.probe_evidence]], [[Reference/Modules/learnloop/diagnosis/probe_offer|learnloop.diagnosis.probe_offer]] and 5 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/diagnosis_journey_helpers.py](../../../../../../tests/diagnosis_journey_helpers.py) — direct import
- [tests/p2_acceptance_helpers.py](../../../../../../tests/p2_acceptance_helpers.py) — direct import
- [tests/probe_block_end_helpers.py](../../../../../../tests/probe_block_end_helpers.py) — direct import
- [tests/probe_episodes_helpers.py](../../../../../../tests/probe_episodes_helpers.py) — direct import
- [tests/probe_robust_cutover_helpers.py](../../../../../../tests/probe_robust_cutover_helpers.py) — direct import
- [tests/test_causal_repair_sidecar_rpcs.py](../../../../../../tests/test_causal_repair_sidecar_rpcs.py) — direct import
  - `test_an_open_episode_with_observations_refuses_the_offer_with_a_typed_reason`
- [tests/test_characterization_probe_regrade.py](../../../../../../tests/test_characterization_probe_regrade.py) — direct import
- [tests/test_characterization_probe_replay.py](../../../../../../tests/test_characterization_probe_replay.py) — direct import
- [tests/test_evidence_reading_successor.py](../../../../../../tests/test_evidence_reading_successor.py) — direct import
  - `test_r3_the_serving_counts_leave_out_an_exposed_answer`
- [tests/test_p2_leakage_suite.py](../../../../../../tests/test_p2_leakage_suite.py) — direct import
- [tests/test_probe_audit.py](../../../../../../tests/test_probe_audit.py) — direct import
- [tests/test_probe_block_end_for_answer.py](../../../../../../tests/test_probe_block_end_for_answer.py) — direct import
  - `test_a_dialogue_in_the_block_refuses_though_no_instrument_is_left`
  - `test_an_undecided_router_question_refuses_and_the_lookup_writes_nothing`
- [tests/test_probe_episodes.py](../../../../../../tests/test_probe_episodes.py) — direct import
  - `test_item_excluded_from_live_slate_cannot_be_committed_as_a_probe`
  - `test_presentation_activity_disqualification_precedes_live_projection`
  - `test_presentation_snapshot_matches_compiled_instrument`
- [tests/test_probe_longform_families.py](../../../../../../tests/test_probe_longform_families.py) — direct import
  - `test_longform_observation_records_trace_and_bounded_mass`
- [tests/test_probe_orchestration_remainder.py](../../../../../../tests/test_probe_orchestration_remainder.py) — direct import
  - `test_answer_confidence_is_logged_on_attempt_and_observation`
  - `test_onboarding_ceiling_deactivates_probes_until_practice_starts`
  - `test_planner_shadow_report_summarizes_logged_components`
  - `test_session_cap_blocks_further_probe_serving`
- [tests/test_probe_policy.py](../../../../../../tests/test_probe_policy.py) — direct import
  - `test_family_redundancy_penalty_after_observation_below_mvp_077`
  - `test_sequential_selection_conditions_on_observed_posterior`
- [tests/test_probe_predictive_eig.py](../../../../../../tests/test_probe_predictive_eig.py) — direct import
  - `test_predictive_objective_is_default_and_persisted`
- [tests/test_probe_router_authority.py](../../../../../../tests/test_probe_router_authority.py) — direct import
  - `test_i_the_serving_door_refuses_a_new_presentation_by_value_and_records_why`
- [tests/test_probe_router_episode_owner.py](../../../../../../tests/test_probe_router_episode_owner.py) — direct import
  - `test_a_dialogue_turn_never_supersedes_the_accepted_pin`
  - `test_between_blocks_only_the_router_supplies_a_router_owned_episodes_next_question`
- [tests/test_probe_router_fixes_mvp077.py](../../../../../../tests/test_probe_router_fixes_mvp077.py) — direct import
  - `test_r33_an_observed_family_is_ranked_on_its_information_not_a_hand_set_multiplier`
- [tests/test_serve_eligibility.py](../../../../../../tests/test_serve_eligibility.py) — direct import
  - `test_no_probe_is_committed_for_an_item_submit_would_prime`
- [tests/test_serve_eligibility_review.py](../../../../../../tests/test_serve_eligibility_review.py) — direct import
  - `test_f4_a_probe_of_an_item_submit_would_prime_is_refused`
- [tests/test_teacher_te2_landing_r1.py](../../../../../../tests/test_teacher_te2_landing_r1.py) — direct import
  - `test_fg1s_presentation_path_stamps_the_submissions_identity_and_its_regrade_the_replacements`
- [tests/test_ux_phase4_feedback.py](../../../../../../tests/test_ux_phase4_feedback.py) — direct import
  - `test_f1k_no_probe_is_committed_for_an_item_inside_routine_display_coverage`
  - `test_f1l_a_presentation_committed_before_a_display_is_not_served_inside_its_coverage`
  - `test_f1l_a_refused_causal_offer_leaves_the_episode_and_its_presentation_unchanged`
- [tests/test_voi_merge_composition.py](../../../../../../tests/test_voi_merge_composition.py) — direct import
  - `test_a_committed_probe_logs_its_value_decision_once_beside_the_selection_forecast`
- [tests/test_voi_stopping.py](../../../../../../tests/test_voi_stopping.py) — direct import
  - `test_at_the_successor_value_keeps_asking_past_the_former_cap`
  - `test_at_the_successor_value_stops_an_episode_whose_next_observation_does_not_pay`
  - `test_value_carries_one_episode_past_its_former_maximum`
  - `test_with_the_switches_off_the_spent_session_cap_blocks_probes`
- [tests/voi_stopping_helpers.py](../../../../../../tests/voi_stopping_helpers.py) — direct import

## Modification guidance

- Change probe presentations policy here when diagnosis owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/diagnosis/probe_presentations.py](../../../../../../src/learnloop/diagnosis/probe_presentations.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
