---
title: "learnloop.attempts.grading"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/attempts/grading.py"
source_paths:
  - "src/learnloop/attempts/grading.py"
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
  - "learnloop.attempts.grading module"
  - "src/learnloop/attempts/grading.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-attempts"
---

# `learnloop.attempts.grading`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

This module keeps grading behavior inside its owning package, [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]]. Its public surface centers on `GradingEchoMismatch`, `request_grading_proposal`, `request_vault_grading_proposal`, `vault_request_context`, `vault_grading_run_identity`, `vault_grading_calibration_identity`, `QuoteAnchorResolution`, `resolve_quote_anchor` and 12 more public symbols.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/attempts/grading.py](../../../../../../src/learnloop/attempts/grading.py) |
| Source lines | 1938 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class GradingEchoMismatch(GradingValidationError)` ([source](../../../../../../src/learnloop/attempts/grading.py), line 50) — The grader's answer names an attempt or a question other than the one it was asked to grade.
- `request_grading_proposal(client: OperationClient, context: GradingContext, *, captured_prompt: str | None=None) -> GradingProposal` ([source](../../../../../../src/learnloop/attempts/grading.py), line 70) — Run the feature-owned grading operation on a structured provider.
- `request_vault_grading_proposal(vault: LoadedVault, client: OperationClient, context: GradingContext, *, captured_prompt: str | None=None, capture: Any=None) -> GradingProposal` ([source](../../../../../../src/learnloop/attempts/grading.py), line 102) — The grading call of every grader outside the practice door (Slice 1 §4.1).
- `vault_request_context(context: GradingContext) -> Any` ([source](../../../../../../src/learnloop/attempts/grading.py), line 140) — The blind context :func:`request_vault_grading_proposal` renders its request from (a paid result's request hash renders the same one).
- `vault_grading_run_identity(context: GradingContext) -> dict[str, str]` ([source](../../../../../../src/learnloop/attempts/grading.py), line 149) — The agent-run identity of :func:`request_vault_grading_proposal`'s call.
- `vault_grading_calibration_identity() -> tuple[str, str]` ([source](../../../../../../src/learnloop/attempts/grading.py), line 166) — The §4.3 calibration identity of :func:`request_vault_grading_proposal`'s grade.
- `class QuoteAnchorResolution` ([source](../../../../../../src/learnloop/attempts/grading.py), line 184)
- `resolve_quote_anchor(learner_answer: str, quote: str, *, hint_start: int | None=None, hint_end: int | None=None) -> QuoteAnchorResolution` ([source](../../../../../../src/learnloop/attempts/grading.py), line 236) — Locate ``quote`` in ``learner_answer`` and derive offsets server-side.
- `confidence_to_grader_confidence(confidence: int) -> float` ([source](../../../../../../src/learnloop/attempts/grading.py), line 295)
- `deterministic_recognition_grade(item, rubric, learner_answer_md: str, *, attempt_id: str) -> GradingProposal | None` ([source](../../../../../../src/learnloop/attempts/grading.py), line 313) — Exact option-letter grading for recognition/multiple-choice items.
- `class ValidatedCriterionEvidence` ([source](../../../../../../src/learnloop/attempts/grading.py), line 373)
- `class ValidatedErrorAttribution` ([source](../../../../../../src/learnloop/attempts/grading.py), line 382)
- `class ValidatedExercisedFacet` ([source](../../../../../../src/learnloop/attempts/grading.py), line 419) — One accepted A6 trace observation (Meas §3.A6).
- `class ValidatedCodexGrade` ([source](../../../../../../src/learnloop/attempts/grading.py), line 436)
- `enforce_passed_target_firewall(item: PracticeItem, rubric: Rubric, *, criterion_points: Mapping[str, float], error_attributions: Iterable[Any], repair_suggestions: Iterable[Mapping[str, Any]]=(), vault: LoadedVault | None=None, canonical_facet_id: Callable[[str], str] | None=None) -> tuple[list[Any], list[dict[str, Any]], list[dict[str, Any]]]` ([source](../../../../../../src/learnloop/attempts/grading.py), line 531) — Strip negative/repair targets protected by raw criterion outcomes.
- `build_grading_context(vault: LoadedVault, item: PracticeItem, *, attempt_id: str, learner_answer_md: str, rubric: Rubric | None=None, assessment_contract: dict[str, Any] | None=None) -> GradingContext` ([source](../../../../../../src/learnloop/attempts/grading.py), line 699)
- `evidence_coverage(item: PracticeItem, criterion_points: dict[str, float], *, rubric: Rubric | None=None, attempt_type: str='independent_attempt', hints_used: int=0, learner_answer_md: str='__engaged_answer__', evidence: EvidenceConfig | None=None) -> float` ([source](../../../../../../src/learnloop/attempts/grading.py), line 792) — Compatibility wrapper for score-independent coverage resolution.
- `grading_context_hash(context: GradingContext) -> str` ([source](../../../../../../src/learnloop/attempts/grading.py), line 820)
- `validate_codex_grading_proposal(proposal: GradingProposal, *, attempt_id: str, item: PracticeItem, vault: LoadedVault, learner_answer_md: str | None=None, rubric: Rubric | None=None, ordinary_practice: bool=False) -> ValidatedCodexGrade` ([source](../../../../../../src/learnloop/attempts/grading.py), line 847)
- `causal_attribution_audit_report(repository: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/grading.py), line 1778) — CLI-facing fill/abstention/firewall telemetry grouped by prompt+model.

### Module constants

- `ANCHOR_BASES` ([src/learnloop/attempts/grading.py](../../../../../../src/learnloop/attempts/grading.py), line 61)
- `MECHANISM_ERROR_TYPE_DEFAULTS` ([src/learnloop/attempts/grading.py](../../../../../../src/learnloop/attempts/grading.py), line 292)
- `_OPTION_LETTER` ([src/learnloop/attempts/grading.py](../../../../../../src/learnloop/attempts/grading.py), line 302)
- `_OPTION_LINE` ([src/learnloop/attempts/grading.py](../../../../../../src/learnloop/attempts/grading.py), line 303)
- `FIREWALL_CLEAN_PASS_FRACTION` ([src/learnloop/attempts/grading.py](../../../../../../src/learnloop/attempts/grading.py), line 465)
- `FIREWALL_FRACTION_EPSILON` ([src/learnloop/attempts/grading.py](../../../../../../src/learnloop/attempts/grading.py), line 466)
- `MAX_EXERCISED_FACETS_PER_ATTEMPT` ([src/learnloop/attempts/grading.py](../../../../../../src/learnloop/attempts/grading.py), line 1592)
- `PROVISIONAL_PENDING_CLARIFICATION` ([src/learnloop/attempts/grading.py](../../../../../../src/learnloop/attempts/grading.py), line 1665)
- `CLARIFICATION_CONFIDENCE_CEILING` ([src/learnloop/attempts/grading.py](../../../../../../src/learnloop/attempts/grading.py), line 1671)
- `_RECALL_FAILURE_PATTERN` ([src/learnloop/attempts/grading.py](../../../../../../src/learnloop/attempts/grading.py), line 1931)

## Internal implementation anchors

- `_collapse_whitespace_with_map(text: str) -> tuple[str, list[int]]` ([source](../../../../../../src/learnloop/attempts/grading.py), line 190) — Collapse whitespace runs to single spaces, keeping original indices.
- `_pick_occurrence(starts: list[int], hint_start: int | None) -> tuple[int, str]` ([source](../../../../../../src/learnloop/attempts/grading.py), line 216)
- `_all_occurrences(haystack: str, needle: str) -> list[int]` ([source](../../../../../../src/learnloop/attempts/grading.py), line 227)
- `_option_letter(text: str | None) -> str | None` ([source](../../../../../../src/learnloop/attempts/grading.py), line 306)
- `_criterion_outcome_state(rubric: Rubric, criterion_points: Mapping[str, float]) -> tuple[set[str], set[str]]` ([source](../../../../../../src/learnloop/attempts/grading.py), line 469) — Raw, dependency-localized criterion outcomes used by the P0 firewall.
- `_direct_criteria_by_facet(item: PracticeItem, rubric: Rubric, *, canonical_facet_id: Callable[[str], str] | None=None) -> dict[str, set[str]]` ([source](../../../../../../src/learnloop/attempts/grading.py), line 495) — Criterion links eligible to protect a facet at the write barrier.
- `_grading_facet_registry(vault: LoadedVault, item: PracticeItem) -> list[dict[str, str]]` ([source](../../../../../../src/learnloop/attempts/grading.py), line 763) — Facets A6 may report as exercised, with the claim each one names.
- `_validated_exercised_facets(vault: LoadedVault, item: PracticeItem, rubric: Rubric, proposal: Any) -> list[ValidatedExercisedFacet]` ([source](../../../../../../src/learnloop/attempts/grading.py), line 1595) — Accept A6 trace observations that name a registered facet with a citation.
- `_validated_clarification(proposal: Any, validated_evidence: list[ValidatedCriterionEvidence], validated_errors: list[ValidatedErrorAttribution], rubric: Rubric | None=None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/attempts/grading.py), line 1674) — Accept a clarification request only against a grade that is already unsure.
- `_resolved_error_severity(vault: LoadedVault, error_type: str, severity: float | None) -> float` ([source](../../../../../../src/learnloop/attempts/grading.py), line 1763)
- `_canonical_learner_confidence(value: str | None) -> str | None` ([source](../../../../../../src/learnloop/attempts/grading.py), line 1772)
- `_grading_error_taxonomy(vault: LoadedVault) -> dict[str, object]` ([source](../../../../../../src/learnloop/attempts/grading.py), line 1861)
- `_normalized_recall_error_type(vault: LoadedVault, error_type: str, *, evidence: str, learner_answer_md: str | None, is_misconception: bool) -> str` ([source](../../../../../../src/learnloop/attempts/grading.py), line 1898)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempt_trace|learnloop.attempts.attempt_trace]] — imports `resolved_rubric`; statically calls `resolved_rubric`
- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `GradingEchoMismatch`, `GradingValidationError`, `ValidatedCodexGrade`, `build_grading_context`, `confidence_to_grader_confidence`, `deterministic_recognition_grade`, `enforce_passed_target_firewall`, `resolved_rubric`, `validate_codex_grading_proposal`, `vault_grading_calibration_identity`; statically calls `build_grading_context`, `confidence_to_grader_confidence`, `deterministic_recognition_grade`, `enforce_passed_target_firewall`, `resolved_rubric`, `validate_codex_grading_proposal`, `vault_grading_calibration_identity`
- [[Reference/Modules/learnloop/attempts/blind_grading|learnloop.attempts.blind_grading]] — imports `GradingValidationError`, `ValidatedCodexGrade`, `build_grading_context`, `resolved_rubric`, `validate_codex_grading_proposal`; statically calls `GradingValidationError`, `build_grading_context`, `resolved_rubric`, `validate_codex_grading_proposal`
- [[Reference/Modules/learnloop/attempts/regrade|learnloop.attempts.regrade]] — imports `GradingValidationError`, `ValidatedCodexGrade`, `build_grading_context`, `request_vault_grading_proposal`, `resolved_rubric`, `validate_codex_grading_proposal`, `vault_grading_calibration_identity`, `vault_grading_run_identity`; statically calls `GradingValidationError`, `build_grading_context`, `request_vault_grading_proposal`, `resolved_rubric`, `validate_codex_grading_proposal`, `vault_grading_calibration_identity`, `vault_grading_run_identity`
- [[Reference/Modules/learnloop/cli/ai_compare|learnloop.cli.ai_compare]] — imports `GradingValidationError`, `resolved_rubric`; statically calls `resolved_rubric`
- [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]] — imports `causal_attribution_audit_report`; statically calls `causal_attribution_audit_report`
- [[Reference/Modules/learnloop/cli/exam|learnloop.cli.exam]] — imports `GradingValidationError`, `build_grading_context`, `request_vault_grading_proposal`, `validate_codex_grading_proposal`, `vault_grading_calibration_identity`; statically calls `build_grading_context`, `request_vault_grading_proposal`, `validate_codex_grading_proposal`, `vault_grading_calibration_identity`
- [[Reference/Modules/learnloop/content/authoring/rung_variants|learnloop.content.authoring.rung_variants]] — imports `resolved_rubric`; statically calls `resolved_rubric`
- [[Reference/Modules/learnloop/diagnosis/diagnostic_augmentation|learnloop.diagnosis.diagnostic_augmentation]] — imports `build_grading_context`, `request_grading_proposal`, `resolved_rubric`; statically calls `build_grading_context`, `request_grading_proposal`, `resolved_rubric`
- [[Reference/Modules/learnloop/diagnosis/error_taxonomy|learnloop.diagnosis.error_taxonomy]] — imports `MECHANISM_ERROR_TYPE_DEFAULTS`, `ValidatedErrorAttribution`
- [[Reference/Modules/learnloop/diagnosis/grading_hardcases|learnloop.diagnosis.grading_hardcases]] — imports `build_grading_context`; statically calls `build_grading_context`
- [[Reference/Modules/learnloop/diagnosis/offline_review/planted|learnloop.diagnosis.offline_review.planted]] — imports `resolve_quote_anchor`, `resolved_rubric`; statically calls `resolve_quote_anchor`, `resolved_rubric`
- [[Reference/Modules/learnloop/diagnosis/offline_review/probes|learnloop.diagnosis.offline_review.probes]] — imports `resolved_rubric`; statically calls `resolved_rubric`
- [[Reference/Modules/learnloop/diagnosis/offline_review/report|learnloop.diagnosis.offline_review.report]] — imports `resolve_quote_anchor`, `resolved_rubric`; statically calls `resolve_quote_anchor`, `resolved_rubric`
- [[Reference/Modules/learnloop/diagnosis/offline_review/runner|learnloop.diagnosis.offline_review.runner]] — imports `GradingValidationError`, `build_grading_context`, `grading_context_hash`, `request_grading_proposal`, `resolved_rubric`, `validate_codex_grading_proposal`; statically calls `build_grading_context`, `grading_context_hash`, `request_grading_proposal`, `resolved_rubric`, `validate_codex_grading_proposal`
- [[Reference/Modules/learnloop/diagnosis/probe_audit|learnloop.diagnosis.probe_audit]] — imports `build_grading_context`, `request_vault_grading_proposal`, `validate_codex_grading_proposal`; statically calls `build_grading_context`, `request_vault_grading_proposal`, `validate_codex_grading_proposal`
- [[Reference/Modules/learnloop/diagnosis/repair_splice|learnloop.diagnosis.repair_splice]] — imports `resolve_quote_anchor`; statically calls `resolve_quote_anchor`
- [[Reference/Modules/learnloop/diagnosis/split/context|learnloop.diagnosis.split.context]] — imports `resolved_rubric`; statically calls `resolved_rubric`
- [[Reference/Modules/learnloop/diagnosis/split/history|learnloop.diagnosis.split.history]] — imports `resolved_rubric`; statically calls `resolved_rubric`
- [[Reference/Modules/learnloop/diagnosis/split/jobs|learnloop.diagnosis.split.jobs]] — imports `resolved_rubric`; statically calls `resolved_rubric`
- [[Reference/Modules/learnloop/diagnosis/split/live|learnloop.diagnosis.split.live]] — imports `resolved_rubric`; statically calls `resolved_rubric`
- [[Reference/Modules/learnloop/diagnosis/split/pfc_report|learnloop.diagnosis.split.pfc_report]] — imports `GradingValidationError`, `resolved_rubric`; statically calls `resolved_rubric`
- [[Reference/Modules/learnloop/diagnosis/split/validation|learnloop.diagnosis.split.validation]] — imports `enforce_passed_target_firewall`, `resolve_quote_anchor`; statically calls `enforce_passed_target_firewall`, `resolve_quote_anchor`
- [[Reference/Modules/learnloop/diagnosis/taxonomy_regrade|learnloop.diagnosis.taxonomy_regrade]] — imports `build_grading_context`, `request_vault_grading_proposal`, `validate_codex_grading_proposal`; statically calls `build_grading_context`, `request_vault_grading_proposal`, `validate_codex_grading_proposal`
- [[Reference/Modules/learnloop/goals/exam_seeding|learnloop.goals.exam_seeding]] — imports `resolved_rubric`; statically calls `resolved_rubric`
- [[Reference/Modules/learnloop/sim/diagnostic_validation|learnloop.sim.diagnostic_validation]] — imports `resolved_rubric`; statically calls `resolved_rubric`
- [[Reference/Modules/learnloop/sim/runner|learnloop.sim.runner]] — imports `resolved_rubric`; statically calls `resolved_rubric`
- [[Reference/Modules/learnloop/teacher/checks|learnloop.teacher.checks]] — imports `GradingValidationError`, `build_grading_context`, `request_vault_grading_proposal`, `validate_codex_grading_proposal`, `vault_grading_calibration_identity`, `vault_grading_run_identity`, `vault_request_context`; statically calls `build_grading_context`, `request_vault_grading_proposal`, `validate_codex_grading_proposal`, `vault_grading_calibration_identity`, `vault_grading_run_identity`, `vault_request_context`
- [[Reference/Modules/learnloop/teacher/delayed|learnloop.teacher.delayed]] — imports `resolved_rubric`; statically calls `resolved_rubric`
- [[Reference/Modules/learnloop/teacher/probes|learnloop.teacher.probes]] — imports `vault_grading_calibration_identity`; statically calls `vault_grading_calibration_identity`
- [[Reference/Modules/learnloop/tutor/teach_back|learnloop.tutor.teach_back]] — imports `GradingProposal`, `GradingValidationError`, `build_grading_context`, `request_vault_grading_proposal`, `resolved_rubric`, `validate_codex_grading_proposal`, `vault_grading_calibration_identity`, `vault_grading_run_identity`, `vault_request_context`; statically calls `build_grading_context`, `request_vault_grading_proposal`, `resolved_rubric`, `validate_codex_grading_proposal`, `vault_grading_calibration_identity`, `vault_grading_run_identity`
- [[Reference/Modules/learnloop_sidecar/handlers/exams|learnloop_sidecar.handlers.exams]] — imports `GradingValidationError`, `build_grading_context`, `request_vault_grading_proposal`, `validate_codex_grading_proposal`, `vault_grading_calibration_identity`; statically calls `build_grading_context`, `request_vault_grading_proposal`, `validate_codex_grading_proposal`, `vault_grading_calibration_identity`
- [[Reference/Modules/learnloop_sidecar/handlers/serializers|learnloop_sidecar.handlers.serializers]] — imports `resolved_rubric`; statically calls `resolved_rubric`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/transport|learnloop.ai.transport]] — imports `OperationClient`, `STRUCTURED_COMPLETION`, `execute_structured_operation`; calls `execute_structured_operation`
- [[Reference/Modules/learnloop/attempts/ai_contracts|learnloop.attempts.ai_contracts]] — imports `CriterionEvidence`, `GradingContext`, `GradingProposal`, `StuckGradingProposal`, `grading_prompt`; calls `CriterionEvidence`, `GradingContext`, `GradingProposal`, `grading_prompt`
- [[Reference/Modules/learnloop/attempts/blind_grading|learnloop.attempts.blind_grading]] — imports `BLIND_CALIBRATION_PROMPT_VERSION`, `BLIND_GRADER_OUTPUT_SCHEMA_VERSION`, `blind_context_from_grading_context`, `blind_grading_context_hash`, `blind_prompt_version`, `request_blind_grading_proposal`, `to_grading_proposal`; calls `blind_context_from_grading_context`, `blind_grading_context_hash`, `blind_prompt_version`, `request_blind_grading_proposal`, `to_grading_proposal`
- [[Reference/Modules/learnloop/attempts/grading_admission|learnloop.attempts.grading_admission]] — imports `admit_grading_call`; calls `admit_grading_call`
- [[Reference/Modules/learnloop/config/__init__|learnloop.config]] — imports `EvidenceConfig`
- [[Reference/Modules/learnloop/diagnosis/causal_attribution|learnloop.diagnosis.causal_attribution]] — imports `validate_repair_candidate`; calls `validate_repair_candidate`
- [[Reference/Modules/learnloop/diagnosis/discrimination_profiles|learnloop.diagnosis.discrimination_profiles]] — imports `ProfileMatchOutcome`, `item_profiles`, `profile_prior_payload`, `validate_profile_match`; calls `item_profiles`, `profile_prior_payload`, `validate_profile_match`
- [[Reference/Modules/learnloop/diagnosis/error_hunt|learnloop.diagnosis.error_hunt]] — imports `suppress_facet_failures_on_clean_solution`, `validate_error_hunt_report`; calls `suppress_facet_failures_on_clean_solution`, `validate_error_hunt_report`
- [[Reference/Modules/learnloop/diagnosis/error_taxonomy_map|learnloop.diagnosis.error_taxonomy_map]] — imports `MECHANISM_SEVERITY_DEFAULT`, `MECHANISM_TAXONOMY_CARD_JSON`, `map_legacy_error_type`; calls `map_legacy_error_type`
- [[Reference/Modules/learnloop/diagnosis/repair_splice|learnloop.diagnosis.repair_splice]] — imports `is_end_append`, `preserved_prefix_from_refs`, `splice_repaired_answer`; calls `is_end_append`, `preserved_prefix_from_refs`, `splice_repaired_answer`
- [[Reference/Modules/learnloop/learner/capability_mapping|learnloop.learner.capability_mapping]] — imports `CriterionOutcome`, `localize_criterion_outcomes`; calls `CriterionOutcome`, `localize_criterion_outcomes`
- [[Reference/Modules/learnloop/learner/recall_coverage|learnloop.learner.recall_coverage]] — imports `criterion_facet_weights_for_item`, `resolve_coverage`; calls `criterion_facet_weights_for_item`, `resolve_coverage`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `GradingValidationError`, `LoadedVault`, `PracticeItem`, `Rubric`, `learning_object_facet_union`, `resolved_rubric`; calls `GradingValidationError`, `learning_object_facet_union`, `resolved_rubric`
- [[Reference/Modules/learnloop/vault/required_method|learnloop.vault.required_method]] — imports `presented_prompt`; calls `presented_prompt`

### Platform and third-party dependencies

- Standard library: `__future__`, `dataclasses`, `hashlib`, `json`, `re`, `typing`, `unicodedata`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempt_trace|learnloop.attempts.attempt_trace]], [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/attempts/blind_grading|learnloop.attempts.blind_grading]], [[Reference/Modules/learnloop/attempts/regrade|learnloop.attempts.regrade]], [[Reference/Modules/learnloop/cli/ai_compare|learnloop.cli.ai_compare]] and 28 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/grade_application_golden_helpers.py](../../../../../../tests/grade_application_golden_helpers.py) — direct import
- [tests/held_grade_evidence_helpers.py](../../../../../../tests/held_grade_evidence_helpers.py) — direct import
- [tests/joint_grading_helpers.py](../../../../../../tests/joint_grading_helpers.py) — direct import
- [tests/lesson_weight_fit_helpers.py](../../../../../../tests/lesson_weight_fit_helpers.py) — direct import
- [tests/regrade_contract_replay_helpers.py](../../../../../../tests/regrade_contract_replay_helpers.py) — direct import
- [tests/required_method_rereview_helpers.py](../../../../../../tests/required_method_rereview_helpers.py) — direct import
- [tests/teacher_te6_helpers.py](../../../../../../tests/teacher_te6_helpers.py) — direct import
- [tests/test_agent_run_tokens.py](../../../../../../tests/test_agent_run_tokens.py) — direct import
  - `test_chat_client_accumulates_usage_across_calls_and_resets_on_consume`
  - `test_chat_client_counts_tokens_of_a_call_whose_body_is_unusable`
  - `test_chat_client_survives_a_response_with_no_usage`
- [tests/test_anchor_resolution.py](../../../../../../tests/test_anchor_resolution.py) — direct import
  - `test_absent_quote_degrades_to_unanchored`
  - `test_bases_are_the_closed_vocabulary`
  - `test_empty_inputs_are_unanchored`
  - `test_latex_escaped_content_matches_exactly`
  - `test_multiple_occurrences_pick_nearest_to_hint`
  - `test_multiple_occurrences_without_hint_take_first`
  - `test_nfc_mismatch_resolves_when_answer_is_nfc_normal`
  - `test_resolver_is_deterministic`
  - `test_unique_exact_match_uses_exact_offsets`
  - `test_whitespace_run_mismatch_resolves_normalized`
- [tests/test_approach_map_boundaries.py](../../../../../../tests/test_approach_map_boundaries.py) — direct import
  - `test_grading_prompts_never_carry_or_read_a_stored_map`
- [tests/test_assessment_hold_readers.py](../../../../../../tests/test_assessment_hold_readers.py) — direct import
- [tests/test_blind_grading_contract.py](../../../../../../tests/test_blind_grading_contract.py) — direct import
  - `test_a_joint_context_with_history_gives_a_blind_context_and_prompt_without_it`
  - `test_reporting_only_a_zero_weight_criterion_cannot_award_the_omitted_points`
  - `test_validator_rejects_unknown_criterion_and_duplicate_trace_ids`
- [tests/test_calibration_import_rebuild.py](../../../../../../tests/test_calibration_import_rebuild.py) — direct import
- [tests/test_causal_attribution_p0.py](../../../../../../tests/test_causal_attribution_p0.py) — direct import
  - `test_missing_step_divergence_must_reference_authored_checkpoint`
  - `test_partial_credit_is_positive_projection_evidence_but_not_firewall_protection`
  - `test_passed_facet_and_repair_targets_are_blocked`
  - `test_passed_typed_target_is_blocked_and_resolution_reopens`
- [tests/test_chatgpt_plan_workspace.py](../../../../../../tests/test_chatgpt_plan_workspace.py) — direct import
- [tests/test_codex_grading_validation.py](../../../../../../tests/test_codex_grading_validation.py) — direct import
  - `test_codex_error_attribution_does_not_expand_target_criterion_to_facet`
  - `test_codex_error_attribution_passes_through_misconception_fields`
  - `test_codex_error_attribution_preserves_target_evidence_families`
  - `test_codex_error_attribution_unknown_target_family_routes_to_manual_review`
  - `test_codex_error_severity_defaults_from_taxonomy`
  - `test_codex_grade_rejects_mismatched_attempt_and_item`
  - `test_codex_grade_rejects_unknown_or_excess_criterion_and_derives_fatal_cap`
  - `test_codex_misconception_without_statement_does_not_hard_fail`
  - `test_codex_score_and_max_are_derived_from_criterion_points`
  - `test_explicit_recall_wording_normalizes_to_recall_failure`
  - `test_low_codex_grader_confidence_routes_to_manual_review`
  - `test_recall_normalization_does_not_scan_unrelated_answer_text`
  - `test_repair_suggestion_target_families_are_canonicalized`
  - `test_unanchored_known_facet_requests_review_instead_of_failing_grade`
  - `test_unknown_codex_error_type_routes_to_manual_review`
  - `test_unknown_repair_suggestion_target_family_routes_to_manual_review`
  - `test_unknown_target_criterion_routes_to_manual_review`
  - `test_valid_codex_grade_validates`
- [tests/test_cold_start_revision.py](../../../../../../tests/test_cold_start_revision.py) — direct import
  - `test_correct_selection_full_credit`
  - `test_free_text_defers_to_model_grader`
  - `test_non_recognition_mode_defers`
  - `test_prompt_without_options_defers`
  - `test_wrong_selection_zero`
- [tests/test_conjunctive_instruments.py](../../../../../../tests/test_conjunctive_instruments.py) — direct import
  - `test_more_than_the_per_attempt_cap_is_truncated`
- [tests/test_diagnosis_contract.py](../../../../../../tests/test_diagnosis_contract.py) — direct import
- [tests/test_diagnosis_history_modes.py](../../../../../../tests/test_diagnosis_history_modes.py) — direct import
  - `test_every_mode_keeps_s3_and_validates_evidence_ids`
  - `test_snapshot_is_unavailable_without_the_capability`
  - `test_snapshot_workspace_is_deleted_on_success_and_on_failure`
- [tests/test_diagnosis_pipeline.py](../../../../../../tests/test_diagnosis_pipeline.py) — direct import
  - `test_non_practice_graders_use_the_blind_contract_in_an_isolated_turn`
- [tests/test_discrimination_profiles.py](../../../../../../tests/test_discrimination_profiles.py) — direct import
  - `test_an_item_with_no_profiles_offers_the_grader_nothing`
  - `test_no_profile_applies_is_recorded_and_reaches_the_audit_report`
  - `test_the_grading_prior_withholds_the_criteria_the_author_expects_to_fail`
  - `test_the_telemetry_survives_a_derived_state_rebuild`
- [tests/test_evidence_cutoff_readers.py](../../../../../../tests/test_evidence_cutoff_readers.py) — direct import
  - `test_a_hold_and_its_release_are_read_now`
- [tests/test_followup_fg1c_codex_review.py](../../../../../../tests/test_followup_fg1c_codex_review.py) — direct import
- [tests/test_grading_context.py](../../../../../../tests/test_grading_context.py) — direct import
  - `test_grading_context_is_deterministic_and_hashable`
  - `test_grading_context_uses_default_rubric_when_inline_rubric_is_omitted`
  - `test_legacy_evidence_coverage_wrapper_is_score_independent`
- [tests/test_grading_echo.py](../../../../../../tests/test_grading_echo.py) — direct import
  - `test_the_learner_sees_a_plain_retryable_refusal_with_no_ids`
- [tests/test_grading_support.py](../../../../../../tests/test_grading_support.py) — direct import
- [tests/test_km4_taxonomy.py](../../../../../../tests/test_km4_taxonomy.py) — direct import
  - `test_grader_taxonomy_emits_mechanism_vocabulary`
- [tests/test_learner_blindness_relax.py](../../../../../../tests/test_learner_blindness_relax.py) — direct import
  - `test_the_blind_graders_context_is_byte_identical_in_every_arm_and_switch_setting`
- [tests/test_lesson_outcome_assessed.py](../../../../../../tests/test_lesson_outcome_assessed.py) — direct import
- [tests/test_openai_chat_client.py](../../../../../../tests/test_openai_chat_client.py) — direct import
  - `test_chat_does_not_retry_non_retryable_errors`
  - `test_chat_gives_up_when_retry_after_outlasts_the_deadline`
  - `test_chat_honours_retry_after`
  - `test_chat_jitter_spreads_retry_delays_below_the_ceiling`
  - `test_chat_retries_connection_failures_and_timeouts`
  - `test_chat_retries_rate_limited_requests_with_jittered_backoff`
  - `test_chat_retries_share_one_deadline`
  - `test_chat_retry_count_stays_bounded`
  - `test_failed_receipt_finish_keeps_the_paid_response`
  - `test_json_object_route_carries_the_output_schema_in_the_system_turn`
  - `test_json_schema_response_format_sends_strict_per_request_schema`
  - `test_json_schema_route_does_not_duplicate_the_schema_in_the_prompt`
  - `test_observer_control_exceptions_propagate_unchanged`
  - `test_openai_chat_client_repairs_invalid_json_once`
  - `test_openai_chat_client_sends_deepseek_json_request`
- [tests/test_openrouter_client.py](../../../../../../tests/test_openrouter_client.py) — direct import
  - `test_openrouter_attribution_headers_configurable`
  - `test_openrouter_defaults_base_url_key_env_and_title_header`
  - `test_openrouter_profile_base_url_overrides_default`
  - `test_openrouter_reasoning_effort_maps_to_unified_body`
  - `test_openrouter_thinking_disabled_sends_no_reasoning`
- [tests/test_pfc_unassessed_readers.py](../../../../../../tests/test_pfc_unassessed_readers.py) — direct import
  - `test_a_cold_retry_with_nothing_assessed_neither_confirms_nor_fails_the_repair`
  - `test_a_later_diagnosis_cannot_cite_an_unassessed_shortfall_as_a_recurrence`
  - `test_an_ordinary_item_gives_the_unverified_criterion_s_facet_nothing`
- [tests/test_pfc_unverified_unassessed.py](../../../../../../tests/test_pfc_unverified_unassessed.py) — direct import
  - `test_a_located_error_beside_an_unverified_criterion_still_counts`
  - `test_feedback_shows_an_unverified_criterion_as_not_assessed`
- [tests/test_reader_recap_review_r2.py](../../../../../../tests/test_reader_recap_review_r2.py) — direct import
- [tests/test_reader_workbench_rw2a.py](../../../../../../tests/test_reader_workbench_rw2a.py) — direct import
- [tests/test_rebuild_writes_no_grade_record.py](../../../../../../tests/test_rebuild_writes_no_grade_record.py) — direct import
- [tests/test_repair_splice.py](../../../../../../tests/test_repair_splice.py) — direct import
- [tests/test_required_method_grading.py](../../../../../../tests/test_required_method_grading.py) — direct import
  - `test_the_grader_reads_the_frozen_field_never_the_answered_statement`
- [tests/test_required_method_round3.py](../../../../../../tests/test_required_method_round3.py) — direct import
  - `test_f14_a_generated_update_quoting_the_sentence_is_stored_verbatim_and_the_block_rendered`
  - `test_f14_the_grader_renders_the_instruction_the_frozen_contract_presented`
- [tests/test_ro1_projection.py](../../../../../../tests/test_ro1_projection.py) — direct import
- [tests/test_rospeed_join.py](../../../../../../tests/test_rospeed_join.py) — direct import
- [tests/test_route_rules_in_grader.py](../../../../../../tests/test_route_rules_in_grader.py) — direct import
  - `test_f1_live_an_incomplete_regrade_keeps_an_existing_hold`
- [tests/test_sim_teach_back.py](../../../../../../tests/test_sim_teach_back.py) — direct import
  - `test_a_provider_that_cannot_isolate_is_still_refused_the_blind_grader`
- [tests/test_structured_transport_parity.py](../../../../../../tests/test_structured_transport_parity.py) — direct import
- [tests/test_stuck_prompt.py](../../../../../../tests/test_stuck_prompt.py) — direct import
  - `test_an_ordinary_grading_context_carries_no_stuck_field`
- [tests/test_teach_back.py](../../../../../../tests/test_teach_back.py) — direct import
  - `test_repaired_answer_is_composed_from_verbatim_prefix_and_regenerated_work`
  - `test_repaired_answer_without_regenerated_work_still_requires_exact_prefix`
- [tests/test_teacher_te2_review_fixes.py](../../../../../../tests/test_teacher_te2_review_fixes.py) — direct import
- [tests/test_teacher_te6_coldness.py](../../../../../../tests/test_teacher_te6_coldness.py) — direct import
  - `test_an_exposure_between_opening_and_submitting_makes_the_answer_primed_and_the_check_exposed`
- [tests/test_teacher_te6_content_access.py](../../../../../../tests/test_teacher_te6_content_access.py) — direct import
- [tests/test_teacher_te6_delayed_doors.py](../../../../../../tests/test_teacher_te6_delayed_doors.py) — direct import
  - `test_after_its_answer_it_is_closed_everywhere_and_stays_closed_after_sync_and_rebuild`
- [tests/test_teacher_te6_delayed_evidence.py](../../../../../../tests/test_teacher_te6_delayed_evidence.py) — direct import
- [tests/test_teacher_te6_retry_and_exposure.py](../../../../../../tests/test_teacher_te6_retry_and_exposure.py) — direct import
- [tests/test_ux_phase2_error_type_proposals.py](../../../../../../tests/test_ux_phase2_error_type_proposals.py) — direct import
- [tests/test_wrap_up_receipts_follow_certification_crossings.py](../../../../../../tests/test_wrap_up_receipts_follow_certification_crossings.py) — direct import

## Modification guidance

- Change grading policy here when attempts owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/attempts/grading.py](../../../../../../src/learnloop/attempts/grading.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
