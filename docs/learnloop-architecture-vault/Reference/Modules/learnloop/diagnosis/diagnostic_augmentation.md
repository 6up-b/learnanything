---
title: "learnloop.diagnosis.diagnostic_augmentation"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/diagnosis/diagnostic_augmentation.py"
source_paths:
  - "src/learnloop/diagnosis/diagnostic_augmentation.py"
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
  - "learnloop.diagnosis.diagnostic_augmentation module"
  - "src/learnloop/diagnosis/diagnostic_augmentation.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-diagnosis"
---

# `learnloop.diagnosis.diagnostic_augmentation`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.diagnosis.diagnostic_augmentation` exists within [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] to own the behavior summarized by its module contract: Planted diagnostic evaluation and diagnosis augmentation.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/diagnosis/diagnostic_augmentation.py](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py) |
| Source lines | 1142 |
| Owning package | [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `normalize_semantic_key(value: Any) -> str` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 150)
- `model_family(provider: str | None, model: str | None) -> str` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 154) — Conservative model-family identity for cross-model separation.
- `class PlantedDiagnosticCase` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 187)
  - `__post_init__(self) -> None` (line 202; internal)
- `class DiagnosisSample` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 218)
- `class DiagnosisConsensus` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 228) — One live diagnosis, plus whatever agreement (if any) was measured.
  - `disagreed(self) -> bool` (line 247; public)
  - `receipt_agreement_support(self) -> float` (line 251; public) — The receipt column's non-null float (migration 144 is NOT NULL).
  - `as_dict(self) -> dict[str, Any]` (line 261; public)
- `class DiagnosticEvalReport` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 284)
  - `as_dict(self) -> dict[str, Any]` (line 295; public)
- `diagnostic_verifier_observations(learner_answer_md: str, expected_answer: str) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 310) — Verifier instrument over the submitted answer.
- `run_diagnosis_samples(client: Any, context: GradingContext, *, sample_count: int=DEFAULT_DIAGNOSIS_SAMPLES, captured_prompt: str | None=None) -> DiagnosisConsensus` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 434) — k independent diagnosis calls, modal answer, and a disagreement cause set.
- `cases_from_discrimination_profiles(vault: LoadedVault) -> list[PlantedDiagnosticCase]` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 544) — Turn discrimination profiles into authored ground truth, without a model labeler.
- `planted_cases_from_manifest(payload: Any) -> list[PlantedDiagnosticCase]` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 586) — Parse the explicit JSON boundary used by the commissioning CLI.
- `run_planted_diagnostic_evaluation(vault: LoadedVault, repository: Repository, *, generator_client: Any, diagnostician_client: Any, cases: Sequence[PlantedDiagnosticCase] | None=None, sample_count: int=EVAL_DIAGNOSIS_SAMPLES, personas_pre_generated: bool=False, clock: Clock | None=None) -> DiagnosticEvalReport` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 830) — Live-path evaluation of planted cases with cross-model separation, blind to the planted cause.
- `commission_planted_diagnostic_evaluation(vault: LoadedVault, repository: Repository, *, generator_client: Any, diagnostician_client: Any, cases: Sequence[PlantedDiagnosticCase] | None=None, real_traces: Sequence[str] | None=None, sample_count: int=EVAL_DIAGNOSIS_SAMPLES, separation_threshold: float=0.7, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 1014) — Generate once, check realism on those exact traces, then score them.
- `diagnostic_augmentation_report(repository: Repository) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 1105) — Read-only Stage-7 report, grouped by the version pins persisted at source.

### Module constants

- `DIAGNOSTIC_EVAL_HARNESS_VERSION` ([src/learnloop/diagnosis/diagnostic_augmentation.py](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 54)
- `PHASE_C_VERSION` ([src/learnloop/diagnosis/diagnostic_augmentation.py](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 55)
- `DEFAULT_DIAGNOSIS_SAMPLES` ([src/learnloop/diagnosis/diagnostic_augmentation.py](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 59)
- `EVAL_DIAGNOSIS_SAMPLES` ([src/learnloop/diagnosis/diagnostic_augmentation.py](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 63)
- `SINGLE_SAMPLE_BASIS` ([src/learnloop/diagnosis/diagnostic_augmentation.py](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 69)
- `SAMPLE_AGREEMENT_BASIS` ([src/learnloop/diagnosis/diagnostic_augmentation.py](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 70)
- `CAUSE_SCOPES` ([src/learnloop/diagnosis/diagnostic_augmentation.py](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 75)
- `LEARNER_DERIVED_CAUSE_SCOPE` ([src/learnloop/diagnosis/diagnostic_augmentation.py](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 104)
- `UNATTRIBUTED_CAUSE_SCOPE` ([src/learnloop/diagnosis/diagnostic_augmentation.py](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 111)
- `REGRESSION_SHAPES` ([src/learnloop/diagnosis/diagnostic_augmentation.py](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 113)
- `PLANTED_CASE_SOURCES` ([src/learnloop/diagnosis/diagnostic_augmentation.py](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 129)
- `PHASE_C_HYPOTHESES` ([src/learnloop/diagnosis/diagnostic_augmentation.py](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 133)
- `PHASE_C_REVERT_CRITERIA` ([src/learnloop/diagnosis/diagnostic_augmentation.py](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 140)
- `_NORMALIZE_RE` ([src/learnloop/diagnosis/diagnostic_augmentation.py](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 147)

## Internal implementation anchors

- `_primary_attribution(proposal: GradingProposal) -> Any | None` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 334)
- `_disagreement_cause_scope(attribution: Any | None) -> str` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 346) — Scope for one disagreement arm (see ``LEARNER_DERIVED_CAUSE_SCOPE``).
- `_repair_equivalence(proposal: GradingProposal) -> str | None` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 363)
- `_proposal_keys(proposal: GradingProposal) -> tuple[str, str | None, str | None]` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 373)
- `_sample(proposal: GradingProposal, index: int) -> DiagnosisSample` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 392)
- `_disagreement_cause(sample: DiagnosisSample, votes: int) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 412) — One disagreement arm, carrying its own scope and target.
- `_system_abstained(proposal: GradingProposal) -> bool` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 535)
- `_generated_trace(generator_client: Any, case: PlantedDiagnosticCase, item: PracticeItem) -> str` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 678) — Use the generator model when available; never ask it to label the cause.
- `_case_result(case: PlantedDiagnosticCase, proposal: GradingProposal, consensus: DiagnosisConsensus) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 711)
- `_rate(rows: Sequence[Mapping[str, Any]], key: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 774)
- `_eval_metrics(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py), line 784)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `PHASE_C_HYPOTHESES`, `PHASE_C_REVERT_CRITERIA`, `diagnostic_verifier_observations`; statically calls `diagnostic_verifier_observations`
- [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]] — imports `commission_planted_diagnostic_evaluation`, `diagnostic_augmentation_report`, `model_family`, `planted_cases_from_manifest`; statically calls `commission_planted_diagnostic_evaluation`, `diagnostic_augmentation_report`, `model_family`, `planted_cases_from_manifest`
- [[Reference/Modules/learnloop/content/authoring/persona_gate|learnloop.content.authoring.persona_gate]] — imports `model_family`; statically calls `model_family`
- [[Reference/Modules/learnloop/diagnosis/grading_hardcases|learnloop.diagnosis.grading_hardcases]] — imports `diagnostic_verifier_observations`; statically calls `diagnostic_verifier_observations`
- [[Reference/Modules/learnloop/diagnosis/offline_review/runner|learnloop.diagnosis.offline_review.runner]] — imports `diagnostic_verifier_observations`; statically calls `diagnostic_verifier_observations`
- [[Reference/Modules/learnloop/diagnosis/split/pfc_report|learnloop.diagnosis.split.pfc_report]] — imports `diagnostic_verifier_observations`; statically calls `diagnostic_verifier_observations`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/schemas|learnloop.ai.schemas]] — imports `CandidateCause`; calls `CandidateCause`
- [[Reference/Modules/learnloop/ai/transport|learnloop.ai.transport]] — imports `STRUCTURED_COMPLETION`
- [[Reference/Modules/learnloop/attempts/ai_contracts|learnloop.attempts.ai_contracts]] — imports `GRADING_PROMPT_VERSION`, `GradingContext`, `GradingProposal`
- [[Reference/Modules/learnloop/attempts/grading|learnloop.attempts.grading]] — imports `build_grading_context`, `request_grading_proposal`, `resolved_rubric`; calls `build_grading_context`, `request_grading_proposal`, `resolved_rubric`
- [[Reference/Modules/learnloop/attempts/grading_support|learnloop.attempts.grading_support]] — imports `capture_prompt`
- [[Reference/Modules/learnloop/attempts/input_capture|learnloop.attempts.input_capture]] — imports `grade_request`; calls `grade_request`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`
- [[Reference/Modules/learnloop/content/authoring/persona_realism|learnloop.content.authoring.persona_realism]] — imports `latest_realism_license`, `match_persona_realism`, `trace_corpus_hash`; calls `latest_realism_license`, `match_persona_realism`, `trace_corpus_hash`
- [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]] — imports `held_items`; calls `held_items`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/diagnosis/causal_attribution|learnloop.diagnosis.causal_attribution]] — imports `SympyVerifierAdapter`, `repair_equivalence_id`; calls `SympyVerifierAdapter`, `repair_equivalence_id`
- [[Reference/Modules/learnloop/diagnosis/diagnosis_adjudication|learnloop.diagnosis.diagnosis_adjudication]] — imports `anchor_key`; calls `anchor_key`
- [[Reference/Modules/learnloop/diagnosis/diagnostic_gate|learnloop.diagnosis.diagnostic_gate]] — imports `request_diagnostic_trials`; calls `request_diagnostic_trials`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `LoadedVault`, `PracticeItem`
- [[Reference/Modules/learnloop/vault/required_method|learnloop.vault.required_method]] — imports `presented_prompt`; calls `presented_prompt`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `hashlib`, `json`, `re`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]], [[Reference/Modules/learnloop/content/authoring/persona_gate|learnloop.content.authoring.persona_gate]], [[Reference/Modules/learnloop/diagnosis/grading_hardcases|learnloop.diagnosis.grading_hardcases]], [[Reference/Modules/learnloop/diagnosis/offline_review/runner|learnloop.diagnosis.offline_review.runner]] and 1 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/joint_grading_helpers.py](../../../../../../tests/joint_grading_helpers.py) — direct import
- [tests/test_diagnostic_augmentation.py](../../../../../../tests/test_diagnostic_augmentation.py) — direct import
  - `test_b2_license_cannot_be_reused_for_a_different_b1_corpus`
  - `test_c3_arm_from_a_sample_with_no_attribution_stays_unknown`
  - `test_c3_default_is_one_call_and_claims_no_agreement`
  - `test_c3_disagreement_becomes_unresolved_cause_set_and_real_support`
  - `test_c3_explicit_non_learner_scope_is_preserved_on_disagreement_arms`
  - `test_c3_unscoped_disagreement_arm_defaults_to_learner_state`
  - `test_commissioning_rejects_same_family_before_persona_generation`
  - `test_licensed_b1_runs_blind_and_never_writes_a_learner_attempt`
  - `test_model_family_cannot_be_hidden_behind_a_provider_alias`
  - `test_planted_case_manifest_is_strict_and_carries_history`
  - `test_same_model_family_invalidates_b1_without_running_diagnostician`
- [tests/test_offline_grading_capture.py](../../../../../../tests/test_offline_grading_capture.py) — direct import
  - `test_planted_joint_evaluation_retains_actual_request_capture`
- [tests/test_persona_gate.py](../../../../../../tests/test_persona_gate.py) — direct import
  - `test_b2_license_from_another_generator_family_stays_advisory`
  - `test_b2_license_promotes_plain_practice_advisory_failure_to_hard`

## Modification guidance

- Change diagnostic augmentation policy here when diagnosis owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/diagnosis/diagnostic_augmentation.py](../../../../../../src/learnloop/diagnosis/diagnostic_augmentation.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
