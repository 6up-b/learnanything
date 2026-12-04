---
title: "learnloop.attempts.grading_support"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/attempts/grading_support.py"
source_paths:
  - "src/learnloop/attempts/grading_support.py"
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
  - "learnloop.attempts.grading_support module"
  - "src/learnloop/attempts/grading_support.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-attempts"
---

# `learnloop.attempts.grading_support`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.attempts.grading_support` exists within [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] to own the behavior summarized by its module contract: PF-c grading support for the learner-blind grader (Slice 2 §5.5, at S1.1).

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py) |
| Source lines | 1384 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `route_rules_text(version: str) -> str` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 218) — The prompt text of an own-route rules version (``own-route-v1``/``-v2``).
- `route_rules_suffix(version: str) -> str` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 224) — The prompt and calibration identity suffix of a rules version.
- `required_method_policy(item: PracticeItem, rubric_criterion_ids: Sequence[str] | None=None, *, required_method: Mapping[str, Any] | None | Any=ITEM_REQUIRED_METHOD) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 258) — The required method as the grader's policy shows it, or None.
- `policy_method_criteria(policy: Mapping[str, Any] | None) -> tuple[str, ...]` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 296) — The criterion ids a policy's required method grades on use of the method.
- `class RouteCheck(WireModel)` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 305)
- `class ReferencePolicyBlindGradingProposal(WireModel)` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 311) — The mvp-2.1 wire model: PF-c fields in generation order around the shared blind fields (solve-first BEFORE the analysis; the route check right after it).
  - `as_blind_proposal(self) -> BlindGradingProposal` (line 335; public)
- `class StuckReferencePolicyBlindGradingProposal(ReferencePolicyBlindGradingProposal)` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 348) — mvp-2.1 for a stuck answer (``mvp-0.13``): the reading comes LAST.
- `blind_result_model(context: BlindGradingContext) -> type[WireModel]` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 354) — The wire model one blind grading call returns for this context.
- `reference_policy(item: PracticeItem, learner_answer_md: str, *, route_rules: bool | str=False, rubric_criterion_ids: Sequence[str] | None=None, required_method: Mapping[str, Any] | None | Any=ITEM_REQUIRED_METHOD) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 366) — The PF-c policy block for one answer (item-side + this answer only).
- `class GateOutcome` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 433)
- `weightless_remainder(maxima: Mapping[str, float], unverified: set[str] | frozenset[str]) -> set[str]` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 444) — The criteria left assessed when none of them is worth points, else none.
- `apply_valid_alternative_gate(proposal: BlindGradingProposal, *, rubric: Rubric, learner_answer_md: str, policy: Mapping[str, Any] | None, declared_unverified: Sequence[str]=(), method_criterion_ids: Sequence[str]=()) -> GateOutcome` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 459) — Record unlocated failures on a verifying answer as unverified.
- `class RouteRuleOutcome` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 560)
  - `applied(self) -> bool` (line 588; public)
- `apply_route_rule(proposal: BlindGradingProposal, *, rubric: Rubric, learner_answer_md: str, final_answer_status: str | None, divergent_route: bool, unverified_before: Sequence[str]=(), declared_unverified: Sequence[str]=(), clarification_answer_md: str | None=None, method_criterion_ids: Sequence[str]=()) -> RouteRuleOutcome` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 592) — P1 on the grader's own output: no located error, no mark-down.
- `record_route_rule_judgment(connection: Any, *, attempt_id: str, grading_support: Mapping[str, Any], judge_model: str | None, prompt_version: str, input_hash: str, created_at: str) -> str | None` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 762) — Append the grade's own-route verdict to ``judgment_ledger`` (review F4).
- `revalidated_support(grading_support: Mapping[str, Any], record: Mapping[str, Any], rubric: Rubric) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 852) — ``assessed_shortfall`` recomputed over the VALIDATED grade (held-grade-evidence F1).
- `criterion_outcomes(proposal: BlindGradingProposal, rubric: Rubric) -> dict[str, str]` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 913)
- `sample_fingerprint(proposal: BlindGradingProposal, rubric: Rubric) -> str` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 924) — §4.4 split-mode fingerprint: (abstained, anchor, criterion outcomes).
- `modal_sample(proposals: Sequence[BlindGradingProposal], rubric: Rubric) -> tuple[int, dict[str, Any]]` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 937) — (index of the modal sample, the shadow sampling log).
- `family_key(vault: LoadedVault, item: PracticeItem) -> str` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 971) — The family a variant belongs to: PF-a's ``family_id`` once it exists, else the independent-surface group (one code path, augmentation §8).
- `grade_uncertainty_signal(*, score_fraction: float, grader_confidence: float, prior_fractions: Sequence[float], family: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 981) — Shadow only: never an input to the grader, never read by routing.
- `class BlindGradingRun` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 1017)
- `gated_review_reason(run: BlindGradingRun, *, attempt_id: str, item: PracticeItem, vault: LoadedVault, learner_answer_md: str, rubric: Rubric) -> str | None` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 1030) — The attempt's manual-review reason when the PF-c gate applied, else None.
- `request_blind_grading_run(client: OperationClient, context: BlindGradingContext, *, rubric: Rubric, sample_count: int=1, captured_prompt: str | None=None) -> BlindGradingRun` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 1076) — k isolated blind grading calls (k=1 by default), modal choice, PF-c gate.
- `capture_prompt(context)` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 1266)
- `grading_request(context: Any, *, sample_count: int, client: Any, revisions: Mapping[str, Any], prompt: str | None=None) -> str` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 1279) — The hash of the complete request a grading context sends (``prompt``: the rendered request when it is in hand, else rendered here exactly as the capture renders it).
- `vault_request_context(context: Any) -> Any` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 1295) — The context the vault door (``grading.request_vault_grading_proposal``) renders its request from.
- `find_paid(repository: Any, op: paid_results.Operation | None, context_for: Callable[[Mapping[str, Any]], Any], *, sample_count: int, client: Any, revisions: Mapping[str, Any]) -> paid_results.Paid | None` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 1304) — The operation's restorable result for the request the door would send now (``context_for`` renders the door's context for a row's binding).
- `restored_run(paid: paid_results.Paid) -> Any` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 1316)
- `practice_start(vault: Any, repository: Any, draft: Any, client: Any, *, plan: Callable[[str], Any], new_id: Callable[[], str], sample_count: int) -> tuple[paid_results.Paid | None, str, Any]` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 1330) — The submission's restorable grade, the attempt id it publishes under, and the blind plan for that id.
- `practice_run(vault: Any, repository: Any, draft: Any, context: Any, client: Any, *, paid, request_id: str, rubric: Any, sample_count: int, request_run: Callable[..., Any], clock: Clock | None=None)` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 1342) — ``(run, captured, kept, draft, clock)``: a restored grade with the first admission's draft and the clock it publishes under (:func:`paid_results.publication_clock`), or a newly paid one, retained before validation.
- `keep_paid(repository: Any, op: paid_results.Operation | None, *, context: Any, client: Any, revisions: Mapping[str, Any], binding: Mapping[str, Any], result: Mapping[str, Any], sample_count: int=1, prompt: str | None=None, clock: Clock | None=None, admission: Mapping[str, Any] | None=None) -> paid_results.Paid | None` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 1375) — Keep a result the door validated as it returned, awaiting publication.

### Module constants

- `REFERENCE_POLICY_PROMPT_VERSION` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 128)
- `REFERENCE_POLICY_CALIBRATION_PROMPT_VERSION` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 129)
- `GRADING_SUPPORT_VERSION` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 130)
- `UNVERIFIED_REVIEW_REASON` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 135)
- `UNASSESSED_CRITERION_LABEL` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 138)
- `REFERENCE_POLICY_RULES` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 140)
- `ROUTE_RULES_VERSION` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 169)
- `ROUTE_RULES_SUFFIX` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 170)
- `ROUTE_RULES` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 171)
- `METHOD_ROUTE_RULES_VERSION` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 194)
- `METHOD_ROUTE_RULES_SUFFIX` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 195)
- `REQUIRED_METHOD_RULES` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 196)
- `ROUTE_RULES_V2` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 210)
- `ROUTE_RULES_TEXT` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 212)
- `ROUTE_RULE_SUPPORT_KEY` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 235)
- `ROUTE_RULE_RECORD_VERSION` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 236)
- `HELD_REVIEW_REASON` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 239)
- `DIFFERS_FROM_REFERENCE` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 241)
- `MATCHES_REFERENCE` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 242)
- `ITEM_REQUIRED_METHOD` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 255)
- `_WS` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 408)
- `_UNLOCATED_NOTE` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 554)
- `_DECLARED_NOTE` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 555)
- `_WEIGHTLESS_NOTE` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 556)
- `ROUTE_RULE_JUDGMENT_TASK` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 741)
- `LEGACY_ROUTE_CHECK_JUDGMENT_TASK` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 745)
- `NOT_CHECKED_VERDICT` ([src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py), line 749)

### Explicit exports

`__all__` declares:

- `BlindGradingRun`
- `GRADING_SUPPORT_VERSION`
- `GateOutcome`
- `HELD_REVIEW_REASON`
- `ITEM_REQUIRED_METHOD`
- `LEGACY_ROUTE_CHECK_JUDGMENT_TASK`
- `METHOD_ROUTE_RULES_SUFFIX`
- `METHOD_ROUTE_RULES_VERSION`
- `NOT_CHECKED_VERDICT`
- `REFERENCE_POLICY_CALIBRATION_PROMPT_VERSION`
- `REFERENCE_POLICY_PROMPT_VERSION`
- `REFERENCE_POLICY_RULES`
- `REQUIRED_METHOD_RULES`
- `ROUTE_RULES`
- `ROUTE_RULES_TEXT`
- `ROUTE_RULES_V2`
- `ROUTE_RULES_SUFFIX`
- `ROUTE_RULES_VERSION`
- `ROUTE_RULE_JUDGMENT_TASK`
- `ROUTE_RULE_RECORD_VERSION`
- `ROUTE_RULE_SUPPORT_KEY`
- `ReferencePolicyBlindGradingProposal`
- `RouteCheck`
- `RouteRuleOutcome`
- `StuckReferencePolicyBlindGradingProposal`
- `UNASSESSED_CRITERION_LABEL`
- `UNVERIFIED_REVIEW_REASON`
- `apply_route_rule`
- `apply_valid_alternative_gate`
- `blind_result_model`
- `criterion_outcomes`
- `family_key`
- `gated_review_reason`
- `grade_uncertainty_signal`
- `modal_sample`
- `policy_method_criteria`
- `record_route_rule_judgment`
- `reference_policy`
- `request_blind_grading_run`
- `required_method_policy`
- `revalidated_support`
- `route_rules_suffix`
- `route_rules_text`
- `sample_fingerprint`
- `weightless_remainder`

## Internal implementation anchors

- `class _ItemRequiredMethod` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 245) — :func:`reference_policy`'s default source: the item's current required method.
- `_squash(text: str) -> str` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 411)
- `_attribution_criteria(attribution: BlindErrorAttribution) -> set[str]` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 415)
- `_located(attribution: BlindErrorAttribution, answer: str) -> bool` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 426)
- `_named_criteria(attribution: BlindErrorAttribution, rubric_ids: Sequence[str] | set[str]) -> set[str]` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 527) — The rubric criteria an attribution names (held-grade-evidence F1).
- `_located_in_force(attribution: BlindErrorAttribution, texts: Sequence[str]) -> bool` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 541) — A concrete error in the learner's words, still in force (P1).
- `_current_route_judgment(connection: Any, task: str, attempt_id: str) -> Any` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 752)
- `_anchor_key(proposal: BlindGradingProposal) -> str | None` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 891)
- `_abstained(proposal: BlindGradingProposal) -> bool` ([source](../../../../../../src/learnloop/attempts/grading_support.py), line 908)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `ITEM_REQUIRED_METHOD`, `METHOD_ROUTE_RULES_VERSION`, `REFERENCE_POLICY_CALIBRATION_PROMPT_VERSION`, `family_key`, `gated_review_reason`, `grade_uncertainty_signal`, `module`, `record_route_rule_judgment`, `reference_policy`, `request_blind_grading_run`, `revalidated_support`, `route_rules_suffix`; statically calls `family_key`, `gated_review_reason`, `grade_uncertainty_signal`, `practice_run`, `practice_start`, `record_route_rule_judgment`, `reference_policy`, `revalidated_support`, `route_rules_suffix`
- [[Reference/Modules/learnloop/attempts/blind_grading|learnloop.attempts.blind_grading]] — imports `REFERENCE_POLICY_PROMPT_VERSION`, `REFERENCE_POLICY_RULES`, `blind_result_model`, `route_rules_suffix`, `route_rules_text`; statically calls `blind_result_model`, `route_rules_suffix`, `route_rules_text`
- [[Reference/Modules/learnloop/attempts/regrade|learnloop.attempts.regrade]] — imports `capture_prompt`, `gated_review_reason`, `module`, `record_route_rule_judgment`, `request_blind_grading_run`, `revalidated_support`; statically calls `find_paid`, `gated_review_reason`, `keep_paid`, `record_route_rule_judgment`, `request_blind_grading_run`, `restored_run`, `revalidated_support`
- [[Reference/Modules/learnloop/diagnosis/diagnostic_augmentation|learnloop.diagnosis.diagnostic_augmentation]] — imports `capture_prompt`
- [[Reference/Modules/learnloop/diagnosis/grading_hardcases|learnloop.diagnosis.grading_hardcases]] — imports `METHOD_ROUTE_RULES_VERSION`, `apply_route_rule`, `apply_valid_alternative_gate`, `blind_result_model`, `policy_method_criteria`, `reference_policy`; statically calls `apply_route_rule`, `apply_valid_alternative_gate`, `blind_result_model`, `policy_method_criteria`, `reference_policy`
- [[Reference/Modules/learnloop/diagnosis/offline_review/runner|learnloop.diagnosis.offline_review.runner]] — imports `capture_prompt`, `module`; statically calls `find_paid`, `keep_paid`
- [[Reference/Modules/learnloop/diagnosis/split/pfc_report|learnloop.diagnosis.split.pfc_report]] — imports `REFERENCE_POLICY_PROMPT_VERSION`, `reference_policy`, `request_blind_grading_run`; statically calls `reference_policy`, `request_blind_grading_run`
- [[Reference/Modules/learnloop/teacher/checks|learnloop.teacher.checks]] — imports `module`; statically calls `find_paid`, `keep_paid`, `vault_request_context`
- [[Reference/Modules/learnloop/tui/screens/feedback|learnloop.tui.screens.feedback]] — imports `UNASSESSED_CRITERION_LABEL`
- [[Reference/Modules/learnloop_sidecar/handlers/serializers|learnloop_sidecar.handlers.serializers]] — imports `UNASSESSED_CRITERION_LABEL`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/schemas|learnloop.ai.schemas]] — imports `WireModel`
- [[Reference/Modules/learnloop/ai/transport|learnloop.ai.transport]] — imports `OperationClient`, `execute_structured_operation`; calls `execute_structured_operation`
- [[Reference/Modules/learnloop/attempts/ai_contracts|learnloop.attempts.ai_contracts]] — imports `ClarificationRequest`, `CriterionEvidence`, `DiscriminationProfileMatch`, `ErrorHuntReport`, `ExercisedFacetObservation`, `GradingProposal`, `grading_prompt`, `grading_prompt_version`; calls `grading_prompt`, `grading_prompt_version`
- [[Reference/Modules/learnloop/attempts/answer_check|learnloop.attempts.answer_check]] — imports `final_answer_check`; calls `final_answer_check`
- [[Reference/Modules/learnloop/attempts/blind_grading|learnloop.attempts.blind_grading]] — imports `BlindErrorAttribution`, `BlindGradingContext`, `BlindGradingProposal`, `BlindRepairedTrace`, `StuckBlindGradingProposal`, `blind_context_from_grading_context`, `blind_grading_prompt`, `blind_prompt_version`, `validate_blind_grading_proposal`; calls `blind_context_from_grading_context`, `blind_grading_prompt`, `blind_prompt_version`, `validate_blind_grading_proposal`
- [[Reference/Modules/learnloop/attempts/grading_admission|learnloop.attempts.grading_admission]] — imports `admit_grading_call`; calls `admit_grading_call`
- [[Reference/Modules/learnloop/attempts/input_capture|learnloop.attempts.input_capture]] — imports `grade_request`; calls `grade_request`
- [[Reference/Modules/learnloop/attempts/paid_grades|learnloop.attempts.paid_grades]] — imports `module`; calls `admission`, `captured_request`, `operation`, `revisions`, `route`, `run_values`
- [[Reference/Modules/learnloop/attempts/paid_results|learnloop.attempts.paid_results]] — imports `module`; calls `keep_validated`, `publication_clock`, `request_hash`, `restorable`, `retain`
- [[Reference/Modules/learnloop/attempts/stuck|learnloop.attempts.stuck]] — imports `StuckReading`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/judgments|learnloop.db.stores.judgments]] — imports `append_judgment`; calls `append_judgment`
- [[Reference/Modules/learnloop/outcome_contract|learnloop.outcome_contract]] — imports `GRADE_HELD_FOR_REVIEW`
- [[Reference/Modules/learnloop/substrate/canonical_projection|learnloop.substrate.canonical_projection]] — imports `UNASSESSED_INTERPRETATION`, `UNVERIFIED_CRITERION_BLOCK`, `UNVERIFIED_INTERPRETATION_KEY`, `surface_group_id`; calls `surface_group_id`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `LoadedVault`, `PracticeItem`, `Rubric`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `hashlib`, `json`, `re`, `typing`
- Third party: `pydantic`

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/attempts/blind_grading|learnloop.attempts.blind_grading]], [[Reference/Modules/learnloop/attempts/regrade|learnloop.attempts.regrade]], [[Reference/Modules/learnloop/diagnosis/diagnostic_augmentation|learnloop.diagnosis.diagnostic_augmentation]], [[Reference/Modules/learnloop/diagnosis/grading_hardcases|learnloop.diagnosis.grading_hardcases]] and 5 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/identity_pins_helpers.py](../../../../../../tests/identity_pins_helpers.py) — direct import
- [tests/joint_grading_helpers.py](../../../../../../tests/joint_grading_helpers.py) — direct import
- [tests/pfc_unassessed_readers_helpers.py](../../../../../../tests/pfc_unassessed_readers_helpers.py) — direct import
- [tests/route_rules_in_grader_helpers.py](../../../../../../tests/route_rules_in_grader_helpers.py) — direct import
- [tests/structured_ai.py](../../../../../../tests/structured_ai.py) — direct import
- [tests/test_grading_support.py](../../../../../../tests/test_grading_support.py) — direct import
  - `test_an_unverified_criterion_writes_no_negative_evidence_even_without_an_attribution`
  - `test_gate_keeps_a_located_error_and_never_fires_on_a_wrong_final_answer`
  - `test_gate_records_unlocated_failures_on_a_verifying_answer_as_unverified`
  - `test_live_blind_grade_records_grading_support_and_its_calibration_identity`
  - `test_reference_policy_is_item_side_and_deterministic`
  - `test_request_blind_grading_run_samples_and_gates`
  - `test_split_mode_fingerprint_and_asymmetric_shadow_log`
  - `test_uncertainty_signal_is_shadow_and_within_family`
- [tests/test_held_grade_evidence.py](../../../../../../tests/test_held_grade_evidence.py) — direct import
  - `test_f1_a_blank_or_unknown_criterion_id_names_no_criterion`
  - `test_f1_the_shortfall_is_recomputed_over_the_validated_grade`
  - `test_f2_a_regrade_that_validates_nothing_keeps_the_hold`
- [tests/test_pfc_unassessed_readers.py](../../../../../../tests/test_pfc_unassessed_readers.py) — direct import
  - `test_retention_exclusions_distinguish_the_review_reasons`
  - `test_the_pfc_flag_is_the_reason_only_when_it_is_the_sole_concern`
- [tests/test_pfc_unverified_unassessed.py](../../../../../../tests/test_pfc_unverified_unassessed.py) — direct import
  - `test_a_complement_route_is_graded_on_its_assessed_criteria_only`
  - `test_a_located_error_beside_an_unverified_criterion_still_counts`
  - `test_a_regrade_applies_the_same_rule`
  - `test_feedback_shows_an_unverified_criterion_as_not_assessed`
  - `test_the_stamped_block_is_read_from_text_or_mapping`
- [tests/test_reader_recap_review_r2.py](../../../../../../tests/test_reader_recap_review_r2.py) — direct import
- [tests/test_required_method_authority.py](../../../../../../tests/test_required_method_authority.py) — direct import
  - `test_an_import_keeps_the_field_exactly_when_the_one_time_judgment_says_requires`
  - `test_grading_reads_only_the_frozen_field`
  - `test_no_grading_entry_point_takes_the_prompt_to_decide`
- [tests/test_required_method_grading.py](../../../../../../tests/test_required_method_grading.py) — direct import
  - `test_pfc_gate_never_unassesses_a_method_criterion_on_a_divergent_route`
  - `test_the_prompt_carries_the_required_method_and_names_v2`
- [tests/test_route_rules_in_grader.py](../../../../../../tests/test_route_rules_in_grader.py) — direct import
  - `test_a_ruled_grade_is_calibrated_under_the_rules_identity_and_so_is_its_regrade`
  - `test_cli_dry_run_plans_one_grading_call`
  - `test_er1_the_rules_treat_a_weightless_remainder_as_nothing_assessed`
  - `test_f1_live_an_incomplete_regrade_keeps_an_existing_hold`
  - `test_f4_the_graders_route_verdict_reaches_the_judgment_ledger_and_regrades_supersede_it`
  - `test_live_an_unlocated_mark_down_on_a_divergent_route_is_unassessed`
  - `test_live_nothing_located_and_nothing_validated_is_held`
  - `test_the_prompt_carries_the_rules_and_names_them`
- [tests/test_stuck_prompt.py](../../../../../../tests/test_stuck_prompt.py) — direct import
  - `test_a_partial_stuck_answer_is_graded_blind_at_standard_mass_and_diagnosed`
  - `test_an_ordinary_answer_keeps_its_prompt_and_context_exactly`
- [tests/test_stuck_prompt_composition.py](../../../../../../tests/test_stuck_prompt_composition.py) — direct import
  - `test_a_stuck_answers_pfc_unverified_criteria_are_unassessed`
- [tests/test_teacher_te2_landing_r1.py](../../../../../../tests/test_teacher_te2_landing_r1.py) — direct import

## Modification guidance

- Change grading support policy here when attempts owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/attempts/grading_support.py](../../../../../../src/learnloop/attempts/grading_support.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
