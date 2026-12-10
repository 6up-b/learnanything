---
title: "learnloop.diagnosis.causal_attribution"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/diagnosis/causal_attribution.py"
source_paths:
  - "src/learnloop/diagnosis/causal_attribution.py"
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
  - "learnloop.diagnosis.causal_attribution module"
  - "src/learnloop/diagnosis/causal_attribution.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-diagnosis"
---

# `learnloop.diagnosis.causal_attribution`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.diagnosis.causal_attribution` exists within [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] to own the behavior summarized by its module contract: Causal-attribution records, structural repair, and learner reports.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py) |
| Source lines | 3849 |
| Owning package | [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class VerificationResult` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 224) — Typed deterministic-verifier output; no boolean authority laundering.
  - `__post_init__(self) -> None` (line 239; internal)
  - `as_dict(self) -> dict[str, Any]` (line 249; public)
- `class RepairValidationResult` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 260) — Validator-owned structural and deterministic-verification outcome.
  - `as_dict(self) -> dict[str, Any]` (line 268; public)
- `class SympyVerifierAdapter` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 282) — Small CAS adapter for equality checks.
  - `verify(self, observed_expression: str, expected_expression: str, *, assumptions: tuple[str, ...]=(), required_assumptions: tuple[str, ...]=()) -> VerificationResult` (line 289; public)
- `class TestExecutionVerifierAdapter` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 335) — Typed adapter over an already-sandboxed test-execution result.
  - `verify(self, *, returncode: int | None, tests_collected: int, parsed_form: Any=None, assumptions: tuple[str, ...]=()) -> VerificationResult` (line 338; public)
- `validate_repair_candidate(suggestion: dict[str, Any], *, expected_answer: str | dict[str, Any] | None=None, trace_contract: Any=None, execution_result: Mapping[str, Any] | None=None) -> RepairValidationResult` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 461) — Validate a repair without trusting any verdict supplied in its payload.
- `select_minimal_repair(repairs: list[dict[str, Any]], *, protected_refs: list[dict[str, Any]] | None=None, episode_id: str | None=None, repair_policy_version: str=REPAIR_POLICY_VERSION, expected_answer: str | dict[str, Any] | None=None, trace_contract: Any=None, learner_answer_md: str | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 679) — Select the least-backtracking safe repair by a lexicographic rule.
- `repair_equivalence_id(repair_class: Mapping[str, Any]) -> str` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 887) — The cross-episode "same help" id for a repair class.
- `repair_class_definition_rows(repair_classes: Sequence[Mapping[str, Any]], *, episode_id: str) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 920) — Durable-store rows for the repair classes an episode minted.
- `mint_causal_mechanism_taxonomy(repository: Repository, *, min_cluster_size: int=2, activate: bool=False, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1010) — Build an immutable mechanism-taxonomy snapshot as an explicit batch.
- `normalized_prior_weights(candidates: Sequence[Mapping[str, Any]]) -> tuple[list[float], str]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1527) — Normalize the grader's verbalized candidate weights across one set.
- `hypothesis_mechanism_projection(hypothesis: Mapping[str, Any]) -> tuple[str | None, str]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1592) — The post-hoc mechanism projection stored on a hypothesis.
- `receipt_probe_need(receipt: dict[str, Any] | None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 2096) — Read `probe_need` from a receipt of any schema version.
- `receipt_trace_consistency(receipt: dict[str, Any] | None, *, hypothesis_ids: list[str] | None=None) -> dict[str, str]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 2122) — Read the per-hypothesis trace-consistency map from any schema version.
- `open_rival_causes_factor(repository: Repository, attempt_id: str, *, clock: Clock | None=None) -> str | None` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 2251) — A miss with two or more distinct concrete causes and no factor gets one, with no repair class and whatever its error type.
- `with_open_set_arm(refs: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 2280) — A factor's refs with the ``H_OTHER`` arm a probe's hypothesis set requires, for a factor that has concrete causes.
- `materialize_causal_episode(vault: LoadedVault, repository: Repository, *, attempt_id: str, repair_suggestions: list[dict[str, Any]] | None=None, generation_agent_run_id: str | None=None, model: str | None=None, mechanism_taxonomy_version_id: str | None=None, clock: Clock | None=None, replay: bool=False) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 2369) — Materialize all causal records and return the immutable receipt.
- `append_dialogue_candidate(vault: LoadedVault, repository: Repository, *, attempt_id: str, candidate: Mapping[str, Any], question_event_id: str, remediation_episode_id: str | None=None, post_reveal: bool=False, generation_agent_run_id: str | None=None, model: str | None=None, clock: Clock | None=None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 2755) — Append a hypothesis version for a cause the DIALOGUE surfaced.
- `record_eliciting_response(vault: LoadedVault, repository: Repository, *, attempt_id: str, suggestion_index: int, response_md: str, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 2870) — Record the learner's unaided answer to an eliciting repair's question.
- `causal_episode_for_attempt(repository: Repository, attempt_id: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 2986)
- `claim_checked_feedback(vault: LoadedVault, repository: Repository, attempt_id: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 3039) — Build the typed causal overlay, failing closed on unpermitted claims.
- `record_causal_diagnosis_contest(vault: LoadedVault, repository: Repository, *, attempt_id: str, response: str, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 3287) — Record a typed contest even when the projection opened no ambiguity factor.
- `trace_consistent(vault: LoadedVault, repository: Repository, attempt_id: str, *, hypothesis_id: str | None=None) -> bool` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 3588) — DEPRECATED receipt-level veto; prefer ``_trace_consistency_states``.
- `record_unresolved_cause_self_report(vault: LoadedVault, repository: Repository, *, factor_id: str, response: str, candidate_index: int | None=None, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 3611) — Record the one-tap report; confirmation may open a provisional belief.

### Module constants

- `SELF_REPORT_REASONS` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 32)
- `_NORMALIZE_RE` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 43)
- `PERMITTED_USES` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 45)
- `SINGLE_ATTEMPT_USES` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 54)
- `REPAIR_POLICY_VERSION` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 65)
- `REPAIR_SELECTION_BASES` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 74)
- `LATENT_COST_RESOLUTION_FLOOR` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 82)
- `CAUSAL_DECISION_POLICY_VERSION` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 87)
- `OPEN_SET_CAUSE_ID` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 100)
- `REPAIR_MAPPING_BASIS_TARGET_REF` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 111)
- `REPAIR_MAPPING_BASIS_CRITERION_REF` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 112)
- `REPAIR_MAPPING_BASIS_SELECTED_REPAIR` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 117)
- `REPAIR_MAPPING_BASIS_OPEN_SET` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 118)
- `REPAIR_MAPPING_BASIS_UNRESOLVED` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 119)
- `REPAIR_MAPPING_BASES` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 121)
- `REPAIR_MAPPING_UNRESOLVED_REASONS` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 132)
- `DIAGNOSIS_RECEIPT_SCHEMA_VERSION` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 151)
- `SUPPORT_AUTHORITIES` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 157)
- `APPROVED_SUPPORT_AUTHORITIES` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 168)
- `DEFAULT_SUPPORT_AUTHORITY` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 176)
- `SUPPORT_BASIS_AUTHORITY` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 187)
- `DIAGNOSIS_SUPPORT_BASES` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 199)
- `TRACE_CONSISTENCY_STATES` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 205)
- `VERIFICATION_STATUSES` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 212)
- `MECHANISM_TAXONOMY_ALGORITHM` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 957)
- `MECHANISM_ABSTENTION_REASONS` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 963)
- `NONTRIVIAL_REPAIR_ERROR_TYPES` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 2200)
- `TRIVIAL_REPAIR_ERROR_TYPES` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 2212)
- `ELICITING_RESPONSE_REASON` ([src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 2867)

## Internal implementation anchors

- `_declared_checkpoint_ids(trace: dict[str, Any] | None) -> list[str]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 371)
- `_checkpoint_claims_verifiable(trace_contract: Any, changed_checkpoint_ids: Sequence[str]) -> bool | None` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 383) — Are the claimed checkpoint ids real steps of some authored recipe?
- `_backtracking_depth(trace_contract: Any, changed_steps: Sequence[str]) -> int | None` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 413) — How far back through an authored recipe a repair reaches.
- `_ref_key(ref: Any) -> str` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 606)
- `_trace_edit_cost(before: str, after: str) -> int` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 621)
- `_repair_class(suggestion: dict[str, Any], *, episode_id: str | None=None, repair_policy_version: str=REPAIR_POLICY_VERSION) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 631)
- `_normalized(value: str) -> str` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 883)
- `_discrimination_profile(hypothesis: Mapping[str, Any]) -> list[str]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 984) — What a probe would have to observe to bear on this hypothesis.
- `_record_abstention_notes(repository: Repository, *, attempt_id: str, repair_classes: Sequence[Mapping[str, Any]], selected_repair_class_id: str | None, clock: Clock | None=None) -> int` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1181) — Capture missing-vocabulary notes for this episode's abstentions.
- `_operation_labels(members: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1217) — Operation strings observed in a group, most frequent first.
- `_unassessed_criteria(vault: LoadedVault, evidence_rows: Iterable[Any]) -> frozenset[str]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1235) — The criteria whose current evidence row the own-route rule or the valid-alternative gate marked unassessed (``canonical_projection.unassessed_evidence_row``), at the evidence reading fixes (mvp-0.61); none below them.
- `_criterion_receipt(vault: LoadedVault, repository: Repository, attempt_id: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1255)
- `_repair_definitions(repair_suggestions: list[dict[str, Any]], protected_refs: list[dict[str, Any]], *, episode_id: str, expected_answer: str | dict[str, Any] | None=None, trace_contract: Any=None, learner_answer_md: str | None=None) -> tuple[list[dict[str, Any]], dict[str, Any]]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1352)
- `_classes_covering(repair_classes: list[dict[str, Any]], keys: set[str]) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1394)
- `_resolve_repair_mapping(repair_classes: list[dict[str, Any]], *, target_ref: dict[str, Any] | None, criterion_ids: Sequence[Any]=(), open_set: bool=False, selected_repair_class_id: str | None=None) -> tuple[str | None, str, str | None]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1406) — Map one hypothesis onto an authored repair class.
- `_candidate_key(candidate: dict[str, Any], *, target_ref: dict[str, Any] | None, status: str) -> str` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1473) — Stable identity for a candidate independent of presentation order.
- `_event_candidate_causes(event: dict[str, Any]) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1495) — The raw candidate causes an error event proposes, in authored order.
- `_raw_prior_weight(candidate: Mapping[str, Any]) -> float | None` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1516)
- `_discriminating_predictions(candidate: Mapping[str, Any]) -> list[str]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1572) — The candidate's free-text falsifiable expectations, in authored order.
- `_candidate_status(candidate: dict[str, Any]) -> str` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1619)
- `_selected_repair_class_id(selection: dict[str, Any] | None) -> str | None` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1628)
- `_repair_mapping_fields(repair_classes: list[dict[str, Any]], *, target_ref: dict[str, Any] | None, criterion_ids: Sequence[Any]=(), status: str, selected_repair_class_id: str | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1638) — The three persisted repair-mapping columns for one hypothesis spec.
- `_hypothesis_specs(vault: LoadedVault, repository: Repository, *, attempt_id: str, repair_classes: list[dict[str, Any]], selected_repair_class_id: str | None=None) -> tuple[list[dict[str, Any]], dict[str, list[dict[str, Any]]]]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1662)
- `_statement_provenance(repository: Repository, attempt_id: str, refs: Any, *, vault=None, spec=None, replay=False, clock=None) -> Any` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1912) — What a materialized hypothesis's statement was written from (diagnosis input provenance): the attempt's grading and the diagnosis whose causal view lies over its event, or, for an unresolved-cause factor's candidate, every completed live diagnosis of the attempt.
- `_anchors(hypotheses: list[dict[str, Any]], selection: dict[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 1943)
- `_repair_cover_matrix(hypotheses: list[dict[str, Any]], selection: dict[str, Any]) -> tuple[list[dict[str, Any]], bool, str | None]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 2012)
- `_probe_need(*, divergent: bool, repair_class_ids: list[str], common_repair_cover: bool, incomplete_repair_mapping: bool) -> dict[str, Any]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 2062) — State what a probe would have to resolve — never whether to run one.
- `_attempt_trace_contract(vault: LoadedVault, attempt: dict[str, Any]) -> Any` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 2156) — The authored decomposition of the item an attempt was made on.
- `_attempt_has_nontrivial_error(repository: Repository, *, attempt_id: str, concrete: Sequence[Mapping[str, Any]]) -> bool` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 2217) — True when the attempt's recorded error types include a nontrivial one.
- `_open_repair_factor(repository: Repository, *, attempt: Mapping[str, Any], concrete: Sequence[Mapping[str, Any]], clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 2291) — Open the repair-lane factor a failed attempt owes.
- `_claim_hypothesis_id(claim: dict[str, Any], *, labels: dict[str, str], by_index: list[str | None], known_ids: set[str]) -> str | None` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 3363) — Resolve an explicit hypothesis reference carried by a claim, if any.
- `_postdictive_claim_attribution(repository: Repository, attempt_id: str, hypotheses: list[dict[str, Any]]) -> tuple[dict[str, list[dict[str, Any]]], list[dict[str, Any]]]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 3390) — Attribute each deterministic claim to at most ONE hypothesis.
- `_trace_consistency_states(vault: LoadedVault, repository: Repository, attempt_id: str, hypotheses: list[dict[str, Any]] | None=None) -> tuple[dict[str, str], dict[str, Any]]` ([source](../../../../../../src/learnloop/diagnosis/causal_attribution.py), line 3483) — Per-hypothesis trace-consistency states plus their audit detail.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `materialize_causal_episode`; statically calls `materialize_causal_episode`
- [[Reference/Modules/learnloop/attempts/grading|learnloop.attempts.grading]] — imports `validate_repair_candidate`; statically calls `validate_repair_candidate`
- [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]] — imports `causal_episode_for_attempt`, `mint_causal_mechanism_taxonomy`; statically calls `causal_episode_for_attempt`, `mint_causal_mechanism_taxonomy`
- [[Reference/Modules/learnloop/diagnosis/causal_discrimination|learnloop.diagnosis.causal_discrimination]] — imports `CAUSAL_DECISION_POLICY_VERSION`, `SUPPORT_BASIS_AUTHORITY`
- [[Reference/Modules/learnloop/diagnosis/causal_health|learnloop.diagnosis.causal_health]] — imports `APPROVED_SUPPORT_AUTHORITIES`, `OPEN_SET_CAUSE_ID`
- [[Reference/Modules/learnloop/diagnosis/causal_orchestrator|learnloop.diagnosis.causal_orchestrator]] — imports `CAUSAL_DECISION_POLICY_VERSION`
- [[Reference/Modules/learnloop/diagnosis/causal_probe_coherence|learnloop.diagnosis.causal_probe_coherence]] — imports `CAUSAL_DECISION_POLICY_VERSION`, `OPEN_SET_CAUSE_ID`, `SUPPORT_BASIS_AUTHORITY`
- [[Reference/Modules/learnloop/diagnosis/causal_reads|learnloop.diagnosis.causal_reads]] — imports `_normalized`; statically calls `_normalized`
- [[Reference/Modules/learnloop/diagnosis/diagnosis_adjudication|learnloop.diagnosis.diagnosis_adjudication]] — imports `causal_episode_for_attempt`; statically calls `causal_episode_for_attempt`
- [[Reference/Modules/learnloop/diagnosis/diagnostic_augmentation|learnloop.diagnosis.diagnostic_augmentation]] — imports `SympyVerifierAdapter`, `repair_equivalence_id`; statically calls `SympyVerifierAdapter`, `repair_equivalence_id`
- [[Reference/Modules/learnloop/diagnosis/followups|learnloop.diagnosis.followups]] — imports `causal_episode_for_attempt`; statically calls `causal_episode_for_attempt`
- [[Reference/Modules/learnloop/diagnosis/misconceptions|learnloop.diagnosis.misconceptions]] — imports `materialize_causal_episode`; statically calls `materialize_causal_episode`
- [[Reference/Modules/learnloop/diagnosis/missing_vocabulary|learnloop.diagnosis.missing_vocabulary]] — imports `CAUSAL_DECISION_POLICY_VERSION`, `REPAIR_POLICY_VERSION`
- [[Reference/Modules/learnloop/diagnosis/probe_blocks|learnloop.diagnosis.probe_blocks]] — imports `claim_checked_feedback`; statically calls `claim_checked_feedback`
- [[Reference/Modules/learnloop/diagnosis/probe_offer|learnloop.diagnosis.probe_offer]] — imports `CAUSAL_DECISION_POLICY_VERSION`
- [[Reference/Modules/learnloop/diagnosis/probe_targeting|learnloop.diagnosis.probe_targeting]] — imports `OPEN_SET_CAUSE_ID`
- [[Reference/Modules/learnloop/diagnosis/recurrence/live|learnloop.diagnosis.recurrence.live]] — imports `validate_repair_candidate`; statically calls `validate_repair_candidate`
- [[Reference/Modules/learnloop/diagnosis/split/card|learnloop.diagnosis.split.card]] — imports `record_unresolved_cause_self_report`; statically calls `record_unresolved_cause_self_report`
- [[Reference/Modules/learnloop/diagnosis/split/validation|learnloop.diagnosis.split.validation]] — imports `validate_repair_candidate`; statically calls `validate_repair_candidate`
- [[Reference/Modules/learnloop/evsi_calibration/live_report|learnloop.evsi_calibration.live_report]] — imports `SUPPORT_BASIS_AUTHORITY`
- [[Reference/Modules/learnloop/followup_run/admission|learnloop.followup_run.admission]] — imports `with_open_set_arm`; statically calls `with_open_set_arm`
- [[Reference/Modules/learnloop/followup_run/lanes|learnloop.followup_run.lanes]] — imports `OPEN_SET_CAUSE_ID`, `open_rival_causes_factor`; statically calls `open_rival_causes_factor`
- [[Reference/Modules/learnloop/followup_run/marks|learnloop.followup_run.marks]] — imports `claim_checked_feedback`; statically calls `claim_checked_feedback`
- [[Reference/Modules/learnloop/substrate/canonical_projection|learnloop.substrate.canonical_projection]] — imports `OPEN_SET_CAUSE_ID`
- [[Reference/Modules/learnloop/tutor/durable_promotion|learnloop.tutor.durable_promotion]] — imports `OPEN_SET_CAUSE_ID`, `causal_episode_for_attempt`, `trace_consistent`; statically calls `causal_episode_for_attempt`, `trace_consistent`
- [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]] — imports `append_dialogue_candidate`; statically calls `append_dialogue_candidate`
- [[Reference/Modules/learnloop_sidecar/handlers/adjudication|learnloop_sidecar.handlers.adjudication]] — imports `causal_episode_for_attempt`, `claim_checked_feedback`; statically calls `causal_episode_for_attempt`, `claim_checked_feedback`
- [[Reference/Modules/learnloop_sidecar/handlers/feedback|learnloop_sidecar.handlers.feedback]] — imports `record_causal_diagnosis_contest`, `record_eliciting_response`, `record_unresolved_cause_self_report`; statically calls `record_causal_diagnosis_contest`, `record_eliciting_response`, `record_unresolved_cause_self_report`
- [[Reference/Modules/learnloop_sidecar/handlers/serializers|learnloop_sidecar.handlers.serializers]] — imports `causal_episode_for_attempt`, `claim_checked_feedback`; statically calls `causal_episode_for_attempt`, `claim_checked_feedback`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/input_capture|learnloop.ai.input_capture]] — imports `module`; calls `enabled`
- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `evidence_reading_fixes_on`; calls `evidence_reading_fixes_on`
- [[Reference/Modules/learnloop/attempts/reveal_ledger|learnloop.attempts.reveal_ledger]] — imports `capture_eliciting_response`, `production_admissibility`; calls `capture_eliciting_response`, `production_admissibility`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]] — imports `CaptureIntegrityError`; calls `CaptureIntegrityError`
- [[Reference/Modules/learnloop/db/stores/write_provenance|learnloop.db.stores.write_provenance]] — imports `attempt_statement_refs`, `closure`, `fold_topic_records`; calls `attempt_statement_refs`, `closure`, `fold_topic_records`
- [[Reference/Modules/learnloop/diagnosis/content_ids|learnloop.diagnosis.content_ids]] — imports `content_id`; calls `content_id`
- [[Reference/Modules/learnloop/diagnosis/copy_capture|learnloop.diagnosis.copy_capture]] — imports `capture_copy`; calls `capture_copy`
- [[Reference/Modules/learnloop/diagnosis/error_taxonomy_map|learnloop.diagnosis.error_taxonomy_map]] — imports `MECHANISM_PROJECTION_OPEN_SET`, `map_legacy_error_type`, `project_mechanism`; calls `map_legacy_error_type`, `project_mechanism`
- [[Reference/Modules/learnloop/diagnosis/missing_vocabulary|learnloop.diagnosis.missing_vocabulary]] — imports `record_diagnostic_abstention_notes`; calls `record_diagnostic_abstention_notes`
- [[Reference/Modules/learnloop/diagnosis/recurrence/display|learnloop.diagnosis.recurrence.display]] — imports `displayed_repair_suggestions`; calls `displayed_repair_suggestions`
- [[Reference/Modules/learnloop/followup_serve/gates|learnloop.followup_serve.gates]] — imports `RIVAL_CAUSES_FACTOR_VERSION`, `generate_and_serve_on`; calls `generate_and_serve_on`
- [[Reference/Modules/learnloop/held_grades|learnloop.held_grades]] — imports `attempt_grade_held`; calls `attempt_grade_held`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/learner/capability_mapping|learnloop.learner.capability_mapping]] — imports `CriterionOutcome`, `localize_criterion_outcomes`; calls `CriterionOutcome`, `localize_criterion_outcomes`
- [[Reference/Modules/learnloop/router_objective/picks|learnloop.router_objective.picks]] — imports `module`; calls `assign`
- [[Reference/Modules/learnloop/router_objective_switches|learnloop.router_objective_switches]] — imports `pick_open_share`; calls `pick_open_share`
- [[Reference/Modules/learnloop/substrate/canonical_projection|learnloop.substrate.canonical_projection]] — imports `surface_group_id`, `unassessed_evidence_row`; calls `surface_group_id`, `unassessed_evidence_row`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `LoadedVault`

### Platform and third-party dependencies

- Standard library: `__future__`, `dataclasses`, `difflib`, `json`, `re`, `typing`
- Third party: `sympy`

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/attempts/grading|learnloop.attempts.grading]], [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]], [[Reference/Modules/learnloop/diagnosis/causal_discrimination|learnloop.diagnosis.causal_discrimination]], [[Reference/Modules/learnloop/diagnosis/causal_health|learnloop.diagnosis.causal_health]] and 24 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/diagnosis_identity_helpers.py](../../../../../../tests/diagnosis_identity_helpers.py) — direct import
- [tests/lesson_steps_ls6b_helpers.py](../../../../../../tests/lesson_steps_ls6b_helpers.py) — direct import
- [tests/ro1_self_report_helpers.py](../../../../../../tests/ro1_self_report_helpers.py) — direct import
- [tests/test_capture_copies.py](../../../../../../tests/test_capture_copies.py) — direct import
  - `test_replay_refuses_previously_unseen_hypothesis_before_raw_writes`
- [tests/test_causal_attribution_p0.py](../../../../../../tests/test_causal_attribution_p0.py) — direct import
  - `test_learner_confirmation_resolves_factor_to_provisional_belief`
  - `test_nonconfirming_self_report_is_recorded_once_without_reprompt`
- [tests/test_causal_attribution_p1.py](../../../../../../tests/test_causal_attribution_p1.py) — direct import
  - `test_a_model_cannot_supply_its_own_execution_result`
  - `test_attempt_materializes_append_only_hypothesis_and_receipt`
  - `test_backend_validator_owns_symbolic_verification_verdict`
  - `test_candidate_reordering_does_not_change_episode_identity`
  - `test_common_repair_cover_requires_explicit_target_match`
  - `test_distinct_measurement_need_splits_a_shared_repair`
  - `test_distinct_repair_splits_one_operation_string_into_two_mechanisms`
  - `test_feedback_overlay_and_cli_are_receipt_checked`
  - `test_feedback_overlay_fails_closed_without_learner_permission`
  - `test_lexical_operation_synonyms_collapse_into_one_mechanism`
  - `test_mechanism_taxonomy_is_earned_from_recurring_operations`
  - `test_repair_class_definitions_are_durable_and_content_addressed`
  - `test_retired_taxonomy_is_never_adopted_by_a_new_receipt`
  - `test_structural_selector_rejects_incomplete_zero_cost_repair`
  - `test_structural_selector_rejects_repairs_that_damage_a_passed_target`
  - `test_test_execution_verifier_is_reachable_from_dispatch`
  - `test_unmapped_repair_class_abstains_with_a_typed_reason`
  - `test_verifier_adapters_preserve_typed_outcomes`
- [tests/test_causal_attribution_p2.py](../../../../../../tests/test_causal_attribution_p2.py) — direct import
  - `test_legacy_receipt_states_are_unknown`
- [tests/test_causal_p2_acceptance.py](../../../../../../tests/test_causal_p2_acceptance.py) — direct import
  - `test_causal_disambiguation_end_to_end_acceptance`
  - `test_self_report_keeps_the_repair_mapping_and_returns_a_live_id`
- [tests/test_causal_repair_mapping_p2.py](../../../../../../tests/test_causal_repair_mapping_p2.py) — direct import
  - `test_authored_divergent_repairs_fill_repair_class_id_end_to_end`
  - `test_open_set_cause_id_and_probe_label_are_distinct_namespaces`
  - `test_repair_declared_by_criterion_maps_to_a_facet_targeted_cause`
  - `test_self_graded_attempt_records_no_repair_authored_not_a_silent_null`
  - `test_two_repairs_on_one_target_are_ambiguous_rather_than_a_guess`
- [tests/test_causal_trace_consistency_p2.py](../../../../../../tests/test_causal_trace_consistency_p2.py) — direct import
  - `test_legacy_schema_two_receipts_are_readable`
  - `test_overlay_carries_per_hypothesis_state`
  - `test_receipt_stamps_schema_three_and_the_decision_policy`
- [tests/test_common_repair_delivery.py](../../../../../../tests/test_common_repair_delivery.py) — direct import
  - `test_diagnostic_factor_is_not_reopened_by_rematerialization`
- [tests/test_diagnosis_adjudication.py](../../../../../../tests/test_diagnosis_adjudication.py) — direct import
  - `test_contest_leads_the_queue_and_is_provenance_never_the_verdict`
  - `test_queue_reason_is_persisted_so_selection_bias_is_auditable`
- [tests/test_diagnostic_augmentation.py](../../../../../../tests/test_diagnostic_augmentation.py) — direct import
  - `test_c3_disagreement_becomes_unresolved_cause_set_and_real_support`
- [tests/test_dialogue_causal_join.py](../../../../../../tests/test_dialogue_causal_join.py) — direct import
  - `test_a_nonsense_candidate_statement_is_never_rejected`
  - `test_an_eliciting_response_after_a_reveal_is_recorded_but_not_independent`
  - `test_an_eliciting_response_after_the_factor_was_resolved_is_recorded`
  - `test_an_empty_eliciting_response_is_refused`
  - `test_answering_the_question_first_leaves_the_one_tap_card_open`
  - `test_prior_weights_normalize_and_absent_weights_fall_back_to_uniform`
  - `test_submit_eliciting_response_records_a_factor_response`
- [tests/test_durable_promotion_arms.py](../../../../../../tests/test_durable_promotion_arms.py) — direct import
  - `test_a_contest_is_not_a_confirmation`
  - `test_the_proof_must_be_about_the_confirmed_belief`
- [tests/test_evidence_reading_successor.py](../../../../../../tests/test_evidence_reading_successor.py) — direct import
- [tests/test_followup_fg1d_panel_read.py](../../../../../../tests/test_followup_fg1d_panel_read.py) — direct import
  - `test_the_bundles_causes_are_read_once`
- [tests/test_followup_live_shape.py](../../../../../../tests/test_followup_live_shape.py) — direct import
- [tests/test_followup_rival_factor.py](../../../../../../tests/test_followup_rival_factor.py) — direct import
  - `test_each_shape_opens_a_factor_serves_a_question_and_its_answer_closes_it`
- [tests/test_lesson_steps_ls6a_census.py](../../../../../../tests/test_lesson_steps_ls6a_census.py) — direct import
  - `test_answers_complete_beside_a_step_held_in_another_process_without_the_lesson_lock`
  - `test_the_eliciting_answer_reads_its_independence_and_inserts_its_report_in_one_transaction`
- [tests/test_lesson_steps_ls6b_inertness.py](../../../../../../tests/test_lesson_steps_ls6b_inertness.py) — direct import
  - `test_an_outer_rollback_takes_the_shadow_writes_with_it`
- [tests/test_minimal_repair_selection_a1.py](../../../../../../tests/test_minimal_repair_selection_a1.py) — direct import
  - `test_a_one_claim_latent_difference_is_below_the_resolution_floor`
  - `test_checkpoint_outside_every_recipe_is_a_typed_rejection`
  - `test_claiming_checkpoints_on_an_undecomposable_item_is_unverifiable`
  - `test_depth_outranks_a_one_claim_latent_difference`
  - `test_no_reliable_decomposition_still_selects_and_declares_the_regime`
  - `test_no_trace_contract_cannot_verify_and_does_not_pretend_to`
  - `test_repair_policy_version_no_longer_overclaims`
  - `test_the_persisted_repair_class_is_the_structurally_selected_one`
  - `test_trace_edit_cost_breaks_a_depth_and_checkpoint_tie`
- [tests/test_missing_vocabulary_notes.py](../../../../../../tests/test_missing_vocabulary_notes.py) — direct import
  - `test_note_capture_is_idempotent_across_rematerialization`
- [tests/test_recurrence_live.py](../../../../../../tests/test_recurrence_live.py) — direct import
  - `test_an_invalid_generated_repair_is_never_shown_as_a_different_approach`
- [tests/test_ro5_picks.py](../../../../../../tests/test_ro5_picks.py) — direct import
- [tests/test_sidecar_adjudication.py](../../../../../../tests/test_sidecar_adjudication.py) — direct import
  - `test_queue_is_stratified_contests_first_then_abstentions`

## Modification guidance

- Change causal attribution policy here when diagnosis owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/diagnosis/causal_attribution.py](../../../../../../src/learnloop/diagnosis/causal_attribution.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
