---
title: "learnloop.attempts.grade_resolution"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/attempts/grade_resolution.py"
source_paths:
  - "src/learnloop/attempts/grade_resolution.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.attempts"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Process Model Output"
  - "Inspect Persistent State"
aliases:
  - "learnloop.attempts.grade_resolution module"
  - "src/learnloop/attempts/grade_resolution.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-attempts"
---

# `learnloop.attempts.grade_resolution`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.attempts.grade_resolution` exists within [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] to own the behavior summarized by its module contract: Grade resolution pipeline + dual-write (spec_p0_measurement_correctness §4.1, §4.4).

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/attempts/grade_resolution.py](../../../../../../src/learnloop/attempts/grade_resolution.py) |
| Source lines | 1590 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class GradeResolution` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 60)
- `resolve_grade(vault: LoadedVault, repository: Repository, *, item: PracticeItem, purpose: str, grading_source: str, attempt_id: str, response_text: str | None, rubric_score: int | None, max_points: int, grader_confidence: float | None=None, has_fatal: bool=False, signature_matched: bool=False, criterion_points: Mapping[str, float] | None=None, criterion_max: Mapping[str, float] | None=None, raw_output: Mapping[str, Any] | None=None, criterion_evidence: Any=None, agent_run_id: str | None=None, role: str='primary', domain: str | None=None, declared_length_bucket: str | None=None, outcome_schema_slug: str=COARSE_RESPONSE_SLUG, observed_class_override: str | None=None, grader_model_revision: str | None=None, administration_id: str | None=None, observation_id: str | None=None, surface_id: str | None=None, feedback_condition: str | None=None, grading_prompt_version: str | None=None, grader_output_schema_version: str | None=None, clock: Clock | None=None) -> GradeResolution` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 78) — The §4.1 pipeline for one graded response.
- `class GradeReading` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 195) — What one graded response reads as before anything is written (§4.1 steps 4-7).
- `read_grade(repository: Repository, *, purpose: str, grading_source: str, attempt_id: str, response_text: str | None, rubric_score: int | None, max_points: int, grader_confidence: float | None=None, has_fatal: bool=False, signature_matched: bool=False, criterion_points: Mapping[str, float] | None=None, criterion_max: Mapping[str, float] | None=None, raw_output: Mapping[str, Any] | None=None, criterion_evidence: Any=None, agent_run_id: str | None=None, role: str='primary', domain: str | None=None, declared_length_bucket: str | None=None, outcome_schema_slug: str=COARSE_RESPONSE_SLUG, observed_class_override: str | None=None, grader_model_revision: str | None=None, grading_prompt_version: str | None=None, grader_output_schema_version: str | None=None, clock: Clock | None=None) -> GradeReading` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 218) — Classify one graded response and interpret it under the current calibration, writing nothing but what resolving the outcome schema writes.
- `grade_channel_fixes_on(config: Any) -> bool` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 497) — The grade channel fixes (mvp-0.60): replay keeps each practice answer's observation and appends only what changed.
- `record_replayed_grade(vault: LoadedVault, repository: Repository, *, observation: Mapping[str, Any], may_record_missing: bool=True, **kwargs: Any) -> None` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 540) — Replay's grade channel for an answer that already has an observation (the grade channel fixes; fail-safe like :func:`record_grade_dual_write`).
- `response_certainty_lcb(vault: LoadedVault, repository: Repository, *, item: PracticeItem, grading_source: str, rubric_score: int | None, max_points: int, grader_confidence: float | None, has_fatal: bool=False, response_text: str | None=None, domain: str | None=None, grader_model_revision: str | None=None, outcome_schema_slug: str=COARSE_RESPONSE_SLUG, grading_prompt_version: str | None=None, grader_output_schema_version: str | None=None, clock: Clock | None=None) -> float` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 671) — The certainty LCB of this response's calibrated interpretation, computed WITHOUT persisting anything (P0.3 §4.4 mastery wiring).
- `response_soft_score(vault: LoadedVault, repository: Repository, *, item: PracticeItem, grading_source: str, rubric_score: int | None, max_points: int, grader_confidence: float | None, has_fatal: bool=False, response_text: str | None=None, domain: str | None=None, grader_model_revision: str | None=None, outcome_schema_slug: str=COARSE_RESPONSE_SLUG, grading_prompt_version: str | None=None, grader_output_schema_version: str | None=None, clock: Clock | None=None) -> tuple[float, float]` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 741) — (E[s(Z)|E], Var[s(Z)|E]) of the calibrated true-score, without persisting.
- `ensure_administration_identity(vault: LoadedVault, repository: Repository, *, item: PracticeItem, purpose: str, attempt_id: str, feedback_condition: str | None=None, clock: Clock | None=None) -> tuple[str, str, str]` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 863) — Resolve (or reuse) the surface + administration and append the observation for one response (§4.1 steps 1-2).
- `record_grade_dual_write(vault: LoadedVault, repository: Repository, **kwargs: Any) -> GradeResolution | None` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 899) — Fail-safe dual-write wrapper (§7.3).
- `quarantine_observation(repository: Repository, *, observation_id: str, surface_id: str | None, reason: str, clock: Clock | None=None) -> str | None` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 976) — Immediately quarantine the observation's active interpretation (§4.4).
- `flag_observation_for_review(repository: Repository, *, observation_id: str, reason: str, detail: Mapping[str, Any] | None=None, clock: Clock | None=None) -> str | None` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 1036) — Queue the observation's active grade for review (§4.4), keeping its authority.
- `append_adjudication_evidence_revision(repository: Repository, *, attempt_id: str, resolved_fraction: float, adjudication_id: str, adjudicator_source: str, rationale: str | None, vault: 'LoadedVault | None'=None, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 1127) — Ruling A (2026-07-27): write the adjudicated DIRECTION into the ledger.
- `append_adjudication(repository: Repository, *, observation_id: str, administration_id: str, reviewed_raw_event_ids: Sequence[str], adjudicator_source: str, resolved_class: str | None=None, resolved_distribution: Mapping[str, float] | None=None, rationale: str | None=None, bounded_trust_weight: float | None=None, superseded_adjudication_id: str | None=None, vault: 'LoadedVault | None'=None, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 1391) — Append an adjudication + a NEW interpretation and repoint the head (§3.3/§4.4).

### Module constants

- `_LOGGER` ([src/learnloop/attempts/grade_resolution.py](../../../../../../src/learnloop/attempts/grade_resolution.py), line 43)
- `PROJECTION_ALGORITHM_VERSION` ([src/learnloop/attempts/grade_resolution.py](../../../../../../src/learnloop/attempts/grade_resolution.py), line 45)
- `REVIEW_CONFIDENCE_THRESHOLD` ([src/learnloop/attempts/grade_resolution.py](../../../../../../src/learnloop/attempts/grade_resolution.py), line 50)
- `INFLUENCE_CERTAINTY_FLOOR` ([src/learnloop/attempts/grade_resolution.py](../../../../../../src/learnloop/attempts/grade_resolution.py), line 53)
- `BOUNDED_TRUST_WEIGHT_DEFAULT` ([src/learnloop/attempts/grade_resolution.py](../../../../../../src/learnloop/attempts/grade_resolution.py), line 56)
- `EXAM_GRADE_PURPOSE` ([src/learnloop/attempts/grade_resolution.py](../../../../../../src/learnloop/attempts/grade_resolution.py), line 494)
- `_RAW_GRADE_COLUMNS` ([src/learnloop/attempts/grade_resolution.py](../../../../../../src/learnloop/attempts/grade_resolution.py), line 513)
- `_INTERPRETATION_COLUMNS` ([src/learnloop/attempts/grade_resolution.py](../../../../../../src/learnloop/attempts/grade_resolution.py), line 521)
- `_FLAG_COLUMNS` ([src/learnloop/attempts/grade_resolution.py](../../../../../../src/learnloop/attempts/grade_resolution.py), line 527)
- `ADJUDICATION_GRADER_TIER` ([src/learnloop/attempts/grade_resolution.py](../../../../../../src/learnloop/attempts/grade_resolution.py), line 1124)
- `KEY_BASED_ADJUDICATOR_SOURCES` ([src/learnloop/attempts/grade_resolution.py](../../../../../../src/learnloop/attempts/grade_resolution.py), line 1354)

## Internal implementation anchors

- `_append_raw_grade_event(repository: Repository, reading: GradeReading, *, administration_id: str, observation_id: str, clock: Clock | None) -> str` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 383) — Step 3: the raw grade event and its two measurement events.
- `_interpretation_values(repository: Repository, reading: GradeReading, *, raw_event_id: str, observation_id: str, administration_id: str, review_flag: bool, clock: Clock | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 418)
- `_append_interpretation(repository: Repository, reading: GradeReading, *, raw_event_id: str, observation_id: str, administration_id: str, review_flag: bool, clock: Clock | None, values: Mapping[str, Any] | None=None) -> str` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 452) — Steps 8-9: the calibrated interpretation, made the observation's head.
- `_same_columns(stored: Mapping[str, Any], values: Mapping[str, Any], columns: Sequence[str]) -> bool` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 530)
- `_replay_grade(vault: LoadedVault, repository: Repository, *, observation: Mapping[str, Any], item: PracticeItem, may_record_missing: bool=True, clock: Clock | None=None, **kwargs: Any) -> None` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 582)
- `_adjudication_wrote_the_grade(repository: Repository, attempt_id: str, adjudication_id: str) -> bool` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 639) — Whether the attempt's current grading epoch is the revision this adjudication wrote (``append_adjudication_evidence_revision``).
- `_another_adjudication_wrote_the_grade(repository: Repository, attempt_id: str | None, adjudication_id: str) -> bool` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 650) — Whether the attempt's current grade is an earlier adjudication's revision.
- `_persist_fallback_model(repository: Repository, resolved_model: gc.ResolvedModel, schema_id: str, schema_version: int, *, clock: Clock | None=None) -> str` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 823) — The uniform fallback has no persisted model row; the interpretation FK still needs one.
- `_record_dual_write_degradation(repository: Repository, kwargs: Mapping[str, Any], exc: Exception) -> None` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 942)
- `_leading_class(posterior: Mapping[str, float]) -> str | None` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 1105) — The unique argmax of a class posterior; ``None`` on empty or tied.
- `_append_adjudication_evidence_revision(repository: Repository, *, attempt_id: str, resolved_fraction: float, adjudication_id: str, adjudicator_source: str, rationale: str | None, vault: 'LoadedVault | None', clock: Clock | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 1172) — :func:`append_adjudication_evidence_revision` inside its transaction.
- `_bind_key_adjudication(repository: Repository, vault: 'LoadedVault | None', attempt: Mapping[str, Any], *, adjudicator_source: str, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 1357) — C3 (canonical sources §7.3a, "Replacement grades"): a verdict against the key binds like a regrade.
- `_stored_certainty(posterior: Mapping[str, float]) -> float` ([source](../../../../../../src/learnloop/attempts/grade_resolution.py), line 1377) — The certainty of ``posterior`` as an adjudicated row stores it (its canonical JSON read back), so a reader recomputing it from the row gets the same float.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `grade_channel_fixes_on`, `record_grade_dual_write`, `record_replayed_grade`, `response_soft_score`; statically calls `grade_channel_fixes_on`, `record_grade_dual_write`, `record_replayed_grade`, `response_soft_score`
- [[Reference/Modules/learnloop/attempts/replay_reading|learnloop.attempts.replay_reading]] — imports `EXAM_GRADE_PURPOSE`
- [[Reference/Modules/learnloop/cli/grading|learnloop.cli.grading]] — imports `append_adjudication`, `grade_channel_fixes_on`; statically calls `append_adjudication`, `grade_channel_fixes_on`
- [[Reference/Modules/learnloop/curriculum/golden_path_assessment|learnloop.curriculum.golden_path_assessment]] — imports `PROJECTION_ALGORITHM_VERSION`, `resolve_grade`; statically calls `resolve_grade`
- [[Reference/Modules/learnloop/diagnosis/probe_evidence|learnloop.diagnosis.probe_evidence]] — imports `record_grade_dual_write`; statically calls `record_grade_dual_write`
- [[Reference/Modules/learnloop/goals/exam_session|learnloop.goals.exam_session]] — imports `EXAM_GRADE_PURPOSE`, `record_grade_dual_write`; statically calls `record_grade_dual_write`
- [[Reference/Modules/learnloop_sidecar/handlers/feedback|learnloop_sidecar.handlers.feedback]] — imports `flag_observation_for_review`; statically calls `flag_observation_for_review`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `GRADE_CHANNEL_FIX_VERSIONS`
- [[Reference/Modules/learnloop/attempts/effective_observation|learnloop.attempts.effective_observation]] — imports `module`; calls `shared_certainty_lcb`
- [[Reference/Modules/learnloop/attempts/grade_classifier|learnloop.attempts.grade_classifier]] — imports `CRITERION_CLASSIFIER_VERSION`, `RESPONSE_CLASSIFIER_VERSION`, `bucket_confidence`, `classify_criteria`, `classify_response`, `length_bucket_for_text`, `schema_shape_from_row`; calls `bucket_confidence`, `classify_criteria`, `classify_response`, `length_bucket_for_text`, `schema_shape_from_row`
- [[Reference/Modules/learnloop/attempts/grader_calibration|learnloop.attempts.grader_calibration]] — imports `module`; calls `certainty`, `credible_interval`, `grader_identity_hash`, `posterior_over_true_class`, `resolve_calibration_model`
- [[Reference/Modules/learnloop/attempts/outcome_schemas|learnloop.attempts.outcome_schemas]] — imports `COARSE_RESPONSE_SLUG`, `ensure_builtin_schemas`, `resolve_schema_id`; calls `ensure_builtin_schemas`, `resolve_schema_id`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/db/stores/source_service|learnloop.db.stores.source_service]] — imports `bind_replacement_grade`; calls `bind_replacement_grade`
- [[Reference/Modules/learnloop/grading_epochs|learnloop.grading_epochs]] — imports `current_epoch`, `epoch_contract_version_id`, `next_grading_revision`; calls `current_epoch`, `epoch_contract_version_id`, `next_grading_revision`
- [[Reference/Modules/learnloop/held_grades|learnloop.held_grades]] — imports `attempt_grade_held`; calls `attempt_grade_held`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/learner/assessment_contracts|learnloop.learner.assessment_contracts]] — imports `P0_ALGORITHM_VERSION`, `snapshot_for_presentation`; calls `snapshot_for_presentation`
- [[Reference/Modules/learnloop/outcome_contract|learnloop.outcome_contract]] — imports `GRADE_CONTRACT_UNRECORDED`
- [[Reference/Modules/learnloop/params/fitted_params|learnloop.params.fitted_params]] — imports `resolve_grader_channel_prior`; calls `resolve_grader_channel_prior`
- [[Reference/Modules/learnloop/substrate/activities|learnloop.substrate.activities]] — imports `append_observation`, `canonical_json`, `open_administration`, `resolve_legacy_item`; calls `append_observation`, `canonical_json`, `open_administration`, `resolve_legacy_item`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `LoadedVault`, `PracticeItem`

### Platform and third-party dependencies

- Standard library: `__future__`, `dataclasses`, `json`, `logging`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/attempts/replay_reading|learnloop.attempts.replay_reading]], [[Reference/Modules/learnloop/cli/grading|learnloop.cli.grading]], [[Reference/Modules/learnloop/curriculum/golden_path_assessment|learnloop.curriculum.golden_path_assessment]], [[Reference/Modules/learnloop/diagnosis/probe_evidence|learnloop.diagnosis.probe_evidence]] and 2 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/certain_grade_helpers.py](../../../../../../tests/certain_grade_helpers.py) — direct import
- [tests/diagnosis_journey_helpers.py](../../../../../../tests/diagnosis_journey_helpers.py) — direct import
- [tests/grade_application_golden_helpers.py](../../../../../../tests/grade_application_golden_helpers.py) — direct import
- [tests/test_effective_observation.py](../../../../../../tests/test_effective_observation.py) — direct import
  - `test_adjudicated_grade_has_higher_certainty_than_heuristic`
  - `test_quarantined_interpretation_contributes_zero`
  - `test_shared_certainty_lcb_agrees_across_mastery_and_certification`
- [tests/test_evidence_reading_successor.py](../../../../../../tests/test_evidence_reading_successor.py) — direct import
  - `test_k5_8_a_quarantined_answer_kept_its_review_live_and_keeps_it_on_replay`
- [tests/test_grade_resolution_pipeline.py](../../../../../../tests/test_grade_resolution_pipeline.py) — direct import
  - `test_adjudication_clamps_out_of_range_trust`
  - `test_adjudication_distribution_respects_bounded_trust_and_authority`
  - `test_backfill_converts_probe_presentations_idempotently`
  - `test_dual_write_failure_never_breaks_legacy_path`
  - `test_dual_write_mint_failure_is_logged_not_silent`
  - `test_quarantine_appends_new_head_without_mutating_prior`
  - `test_same_grader_agreement_does_not_narrow_but_adjudication_does`
  - `test_signature_error_reachable_when_signature_matched_threaded`
- [tests/test_grading_cli.py](../../../../../../tests/test_grading_cli.py) — direct import
  - `test_reviews_lists_quarantined_then_adjudicate_clears_and_receipt`
- [tests/test_held_grade_evidence.py](../../../../../../tests/test_held_grade_evidence.py) — direct import
  - `test_f5_an_adjudication_releases_the_follow_up_suppression`
  - `test_owner_confirms_current_class`
  - `test_review_f1_the_ledger_reads_the_evidence_as_the_attempt_step_does`
  - `test_review_f2_a_scored_cold_probe_regraded_into_a_hold_abstains`
- [tests/test_lesson_weight_facts.py](../../../../../../tests/test_lesson_weight_facts.py) — direct import
  - `test_the_window_query_counts_what_the_freeze_will_not_reconstruct`
- [tests/test_modelling_findings_evidence.py](../../../../../../tests/test_modelling_findings_evidence.py) — direct import
  - `test_17_an_adjudicated_lower_bound_never_exceeds_its_posteriors_certainty`
  - `test_17_the_invariant_moves_no_certification_mass`
  - `test_c6_an_adjudications_certainty_discount_is_its_posteriors_certainty`
- [tests/test_p0_projection_cutover.py](../../../../../../tests/test_p0_projection_cutover.py) — direct import
  - `test_adjudicating_up_raises_credit_and_unchanged_direction_keeps_the_grade`
  - `test_adjudication_reverses_projection_and_preserves_history`
  - `test_mvp08_mastery_reliability_sources_certainty_lcb`
  - `test_ruling_a_superseded_rows_inert_nonsuperseded_rows_authoritative`
- [tests/test_probe_held_release.py](../../../../../../tests/test_probe_held_release.py) — direct import
- [tests/test_projection_timeline_agreement.py](../../../../../../tests/test_projection_timeline_agreement.py) — direct import
- [tests/test_rebuild_history_appends.py](../../../../../../tests/test_rebuild_history_appends.py) — direct import
  - `test_a_contest_flag_survives_rebuilds`
  - `test_a_projection_version_change_reinterprets_once`
- [tests/test_rebuild_writes_no_grade_record.py](../../../../../../tests/test_rebuild_writes_no_grade_record.py) — direct import
  - `test_a_repair_whose_grading_run_is_gone_keeps_the_answer_visible`
  - `test_a_repaired_blind_grade_is_the_one_the_live_write_makes`
  - `test_a_sitting_answer_whose_own_grade_record_failed_stays_visible`
- [tests/test_reference_gate_imports.py](../../../../../../tests/test_reference_gate_imports.py) — direct import
  - `test_a_key_based_adjudication_is_bound_like_a_regrade`
- [tests/test_regrade_contract_successor.py](../../../../../../tests/test_regrade_contract_successor.py) — direct import
  - `test_an_adjudication_allocates_its_revision_inside_its_own_transaction`
  - `test_an_adjudication_of_a_regrade_revises_its_epoch_under_its_contract`
  - `test_an_adjudication_releases_an_unrecorded_hold_under_the_contract_it_cites`
  - `test_rebuild_converges_after_an_adjudication_as_it_did_before`
- [tests/test_replay_writes_no_ledger.py](../../../../../../tests/test_replay_writes_no_ledger.py) — direct import
  - `test_the_broad_graded_history_at_the_head_adds_no_ledger_row`
- [tests/test_route_rules_in_grader.py](../../../../../../tests/test_route_rules_in_grader.py) — direct import
  - `test_live_an_adjudication_releases_a_hold_on_replay`
- [tests/test_teach_back.py](../../../../../../tests/test_teach_back.py) — direct import
- [tests/test_teacher_te1_review_fixes.py](../../../../../../tests/test_teacher_te1_review_fixes.py) — direct import
  - `test_f2_a_held_cold_grade_resolves_nothing_until_released`
- [tests/test_teacher_te5_grade_curves.py](../../../../../../tests/test_teacher_te5_grade_curves.py) — direct import
  - `test_an_unapplied_adjudication_before_the_upgrade_is_not_given_the_applied_epochs_curve`
  - `test_pool_only_endpoint_uses_its_snapshot_and_reports_an_unapplied_replacement`
- [tests/test_unresolved_cause_gate.py](../../../../../../tests/test_unresolved_cause_gate.py) — direct import
- [tests/test_ux_phase4_feedback.py](../../../../../../tests/test_ux_phase4_feedback.py) — direct import
  - `test_f3_an_unresolved_contest_is_queued_for_review_and_adjudication_clears_it`

## Modification guidance

- Change grade resolution policy here when attempts owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/attempts/grade_resolution.py](../../../../../../src/learnloop/attempts/grade_resolution.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
