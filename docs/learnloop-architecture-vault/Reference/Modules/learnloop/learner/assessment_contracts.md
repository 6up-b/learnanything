---
title: "learnloop.learner.assessment_contracts"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/learner/assessment_contracts.py"
source_paths:
  - "src/learnloop/learner/assessment_contracts.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.learner"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Inspect Persistent State"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.learner.assessment_contracts module"
  - "src/learnloop/learner/assessment_contracts.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-learner"
---

# `learnloop.learner.assessment_contracts`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/learner/_package|learnloop.learner]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.learner.assessment_contracts` exists within [[Reference/Modules/learnloop/learner/_package|learnloop.learner]] to own the behavior summarized by its module contract: Immutable assessment-contract snapshots (knowledge-model §5.2).

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/learner/assessment_contracts.py](../../../../../../src/learnloop/learner/assessment_contracts.py) |
| Source lines | 279 |
| Owning package | [[Reference/Modules/learnloop/learner/_package|learnloop.learner]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `compile_assessment_contract(vault: LoadedVault, item: PracticeItem, *, rubric: Rubric | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/learner/assessment_contracts.py), line 74) — Deterministic assessment-contract content for an item (§5.2).
- `contract_required_method(contract: dict[str, Any] | None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/learner/assessment_contracts.py), line 177) — The required method a stored contract froze, or None.
- `rubric_from_contract(contract: dict[str, Any]) -> Rubric` ([source](../../../../../../src/learnloop/learner/assessment_contracts.py), line 191) — Rehydrate the immutable grading rubric used at presentation time.
- `contract_hash(contract: dict[str, Any]) -> str` ([source](../../../../../../src/learnloop/learner/assessment_contracts.py), line 222) — Content-addressed hash of a compiled contract (attribution-affecting only).
- `presented_contract_id(repository, attempt_id: str) -> str | None` ([source](../../../../../../src/learnloop/learner/assessment_contracts.py), line 228)
- `snapshot_for_presentation(repository, vault: LoadedVault, item: PracticeItem, *, rubric: Rubric | None=None, clock: Clock | None=None, save_revision: bool=True) -> str` ([source](../../../../../../src/learnloop/learner/assessment_contracts.py), line 244) — Ensure an assessment-contract snapshot exists for a presented item (§5.2).

### Module constants

- `CONTRACT_SCHEMA_VERSION` ([src/learnloop/learner/assessment_contracts.py](../../../../../../src/learnloop/learner/assessment_contracts.py), line 42)

## Internal implementation anchors

- `_content_hash(value: Any) -> str` ([source](../../../../../../src/learnloop/learner/assessment_contracts.py), line 45)
- `_blueprint_recipes(lo: LearningObject | None) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/learner/assessment_contracts.py), line 50)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `compile_assessment_contract`, `contract_required_method`, `presented_contract_id`, `rubric_from_contract`, `snapshot_for_presentation`; statically calls `compile_assessment_contract`, `contract_required_method`, `presented_contract_id`, `rubric_from_contract`, `snapshot_for_presentation`
- [[Reference/Modules/learnloop/attempts/grade_resolution|learnloop.attempts.grade_resolution]] — imports `P0_ALGORITHM_VERSION`, `snapshot_for_presentation`; statically calls `snapshot_for_presentation`
- [[Reference/Modules/learnloop/attempts/input_capture|learnloop.attempts.input_capture]] — imports `snapshot_for_presentation`; statically calls `snapshot_for_presentation`
- [[Reference/Modules/learnloop/attempts/measurement_corrections|learnloop.attempts.measurement_corrections]] — imports `compile_assessment_contract`, `snapshot_for_presentation`; statically calls `compile_assessment_contract`, `snapshot_for_presentation`
- [[Reference/Modules/learnloop/attempts/reveal_verdict_job|learnloop.attempts.reveal_verdict_job]] — imports `compile_assessment_contract`; statically calls `compile_assessment_contract`
- [[Reference/Modules/learnloop/diagnosis/probe_robust|learnloop.diagnosis.probe_robust]] — imports `P0_ALGORITHM_VERSION`
- [[Reference/Modules/learnloop/diagnosis/voi_forecasting|learnloop.diagnosis.voi_forecasting]] — imports `compile_assessment_contract`; statically calls `compile_assessment_contract`
- [[Reference/Modules/learnloop/field/outcomes|learnloop.field.outcomes]] — imports `compile_assessment_contract`, `rubric_from_contract`; statically calls `compile_assessment_contract`, `rubric_from_contract`
- [[Reference/Modules/learnloop/field/probability_states|learnloop.field.probability_states]] — imports `rubric_from_contract`; statically calls `rubric_from_contract`
- [[Reference/Modules/learnloop/learner/facet_evidence_timeline|learnloop.learner.facet_evidence_timeline]] — imports `rubric_from_contract`; statically calls `rubric_from_contract`
- [[Reference/Modules/learnloop/learner/facet_state_reader|learnloop.learner.facet_state_reader]] — imports `KM_ALGORITHM_VERSION`
- [[Reference/Modules/learnloop/recognition/ledger|learnloop.recognition.ledger]] — imports `contract_required_method`; statically calls `contract_required_method`
- [[Reference/Modules/learnloop/scheduling/frame_constraints|learnloop.scheduling.frame_constraints]] — imports `compile_assessment_contract`; statically calls `compile_assessment_contract`
- [[Reference/Modules/learnloop/substrate/activities|learnloop.substrate.activities]] — imports `compile_assessment_contract`; statically calls `compile_assessment_contract`
- [[Reference/Modules/learnloop/substrate/canonical_projection|learnloop.substrate.canonical_projection]] — imports `KM_ALGORITHM_VERSION`
- [[Reference/Modules/learnloop/substrate/compat/activity_backfill|learnloop.substrate.compat.activity_backfill]] — imports `compile_assessment_contract`; statically calls `compile_assessment_contract`
- [[Reference/Modules/learnloop/substrate/p0_projection|learnloop.substrate.p0_projection]] — imports `KM_ALGORITHM_VERSION`, `P0_ALGORITHM_VERSION`
- [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]] — imports `snapshot_for_presentation`; statically calls `snapshot_for_presentation`
- [[Reference/Modules/learnloop_sidecar/handlers/serializers|learnloop_sidecar.handlers.serializers]] — imports `contract_required_method`, `rubric_from_contract`, `snapshot_for_presentation`; statically calls `contract_required_method`, `rubric_from_contract`, `snapshot_for_presentation`
- [[Reference/Modules/learnloop_sidecar/handlers/workbench|learnloop_sidecar.handlers.workbench]] — imports `snapshot_for_presentation`; statically calls `snapshot_for_presentation`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `KM_ALGORITHM_VERSION`, `P0_ALGORITHM_VERSION`, `REVEAL_LEDGER_ALGORITHM_VERSION`, `SELECTED_FORECAST_VERSIONS`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`
- [[Reference/Modules/learnloop/db/stores/source_service|learnloop.db.stores.source_service]] — imports `KEY_IDENTITY`, `KEY_IDENTITY_FIELD`
- [[Reference/Modules/learnloop/learner/capability_mapping|learnloop.learner.capability_mapping]] — imports `compile_criterion_targets`; calls `compile_criterion_targets`
- [[Reference/Modules/learnloop/vault/hashes|learnloop.vault.hashes]] — imports `item_revision`, `reference_content_hash`; calls `item_revision`, `reference_content_hash`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `LearningObject`, `LoadedVault`, `PracticeItem`, `Rubric`, `RubricCriterion`, `RubricFatalError`, `recipe_components`, `resolved_rubric`; calls `Rubric`, `RubricCriterion`, `RubricFatalError`, `recipe_components`, `resolved_rubric`

### Platform and third-party dependencies

- Standard library: `__future__`, `hashlib`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Inspect Persistent State]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/attempts/grade_resolution|learnloop.attempts.grade_resolution]], [[Reference/Modules/learnloop/attempts/input_capture|learnloop.attempts.input_capture]], [[Reference/Modules/learnloop/attempts/measurement_corrections|learnloop.attempts.measurement_corrections]], [[Reference/Modules/learnloop/attempts/reveal_verdict_job|learnloop.attempts.reveal_verdict_job]] and 15 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/ad23_contract_helpers.py](../../../../../../tests/ad23_contract_helpers.py) — direct import
- [tests/identity_pins_helpers.py](../../../../../../tests/identity_pins_helpers.py) — direct import
- [tests/joint_grading_helpers.py](../../../../../../tests/joint_grading_helpers.py) — direct import
- [tests/method_explicit_landing_helpers.py](../../../../../../tests/method_explicit_landing_helpers.py) — direct import
- [tests/required_method_round3_rereview_helpers.py](../../../../../../tests/required_method_round3_rereview_helpers.py) — direct import
- [tests/test_answered_revision_protection.py](../../../../../../tests/test_answered_revision_protection.py) — direct import
  - `test_a_presentation_after_a_grade_froze_its_contract_saves_the_revision_it_showed`
  - `test_an_answer_whose_contract_cites_an_unsaved_held_revision_is_withheld`
- [tests/test_architecture.py](../../../../../../tests/test_architecture.py) — direct import
  - `test_assessment_service_reexports_neutral_algorithm_versions`
- [tests/test_assessment_contracts.py](../../../../../../tests/test_assessment_contracts.py) — direct import
  - `test_contract_hash_changes_when_targets_change`
  - `test_identical_item_versions_reuse_one_snapshot`
  - `test_snapshot_authoritative_after_live_rubric_change`
- [tests/test_characterization_assessment_exam.py](../../../../../../tests/test_characterization_assessment_exam.py) — direct import
  - `test_contract_hash_is_single_monolithic_content_hash`
  - `test_single_hash_moves_when_any_covered_component_changes`
- [tests/test_diagnosis_input_provenance.py](../../../../../../tests/test_diagnosis_input_provenance.py) — direct import
  - `test_the_tutor_records_the_contract_a_mid_attempt_question_is_about`
- [tests/test_facet_belief_successor_derivation.py](../../../../../../tests/test_facet_belief_successor_derivation.py) — direct import
- [tests/test_field_workbench_signals.py](../../../../../../tests/test_field_workbench_signals.py) — direct import
  - `test_review_f3_an_edited_or_removed_item_keeps_the_signal_on_the_frozen_lo`
- [tests/test_probability_prep.py](../../../../../../tests/test_probability_prep.py) — direct import
- [tests/test_reader_workbench_rw2a.py](../../../../../../tests/test_reader_workbench_rw2a.py) — direct import
  - `test_f1_a_bound_import_snapshots_the_contract_of_the_item_it_bound`
  - `test_f1_a_resumed_problem_is_graded_against_the_contract_it_showed`
- [tests/test_required_method_grading.py](../../../../../../tests/test_required_method_grading.py) — direct import
  - `test_the_contract_snapshots_the_required_method_and_its_hash_moves_with_it`
- [tests/test_required_method_rereview.py](../../../../../../tests/test_required_method_rereview.py) — direct import
  - `test_f19_a_method_contract_records_the_reference_content_hash`
- [tests/test_required_method_round3.py](../../../../../../tests/test_required_method_round3.py) — direct import
  - `test_f14_the_grader_renders_the_instruction_the_frozen_contract_presented`
- [tests/test_router_card.py](../../../../../../tests/test_router_card.py) — direct import
- [tests/test_selected_forecast.py](../../../../../../tests/test_selected_forecast.py) — direct import
  - `test_a_grade_saves_no_item_revision_and_an_answer_on_its_contract_is_still_forecast`
  - `test_a_regrade_does_not_make_an_old_inline_forecast_eligible`
  - `test_grade_uses_the_revision_frozen_on_open`
- [tests/test_ux_phase4_feedback.py](../../../../../../tests/test_ux_phase4_feedback.py) — direct import
- [tests/test_voi_forecasts.py](../../../../../../tests/test_voi_forecasts.py) — direct import

## Modification guidance

- Change assessment contracts policy here when learner owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/learner/assessment_contracts.py](../../../../../../src/learnloop/learner/assessment_contracts.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
