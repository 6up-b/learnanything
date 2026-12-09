---
title: "learnloop.ai.review_spend"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/ai/review_spend.py"
source_paths:
  - "src/learnloop/ai/review_spend.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.ai"
layer: "infrastructure"
concepts:
  - "AI Architecture"
  - "Architecture Overview"
workflows:
  - "Configure AI Providers"
  - "Process Model Output"
aliases:
  - "learnloop.ai.review_spend module"
  - "src/learnloop/ai/review_spend.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-ai"
---

# `learnloop.ai.review_spend`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/ai/_package|learnloop.ai]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.ai.review_spend` exists within [[Reference/Modules/learnloop/ai/_package|learnloop.ai]] to own the behavior summarized by its module contract: Shared per-route spend admission and usage accounting.

The authoritative system-level explanation remains in [[AI Architecture]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/ai/review_spend.py](../../../../../../src/learnloop/ai/review_spend.py) |
| Source lines | 452 |
| Owning package | [[Reference/Modules/learnloop/ai/_package|learnloop.ai]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `is_subscription_client(client: Any) -> bool` ([source](../../../../../../src/learnloop/ai/review_spend.py), line 58)
- `admitted_output_limit(route: str, profile_max_tokens: Any, config: Any | None=None) -> int` ([source](../../../../../../src/learnloop/ai/review_spend.py), line 62) — The route's output budget under the shared policy (0 for an embedding).
- `class RouteInfo` ([source](../../../../../../src/learnloop/ai/review_spend.py), line 84)
  - `as_dict(self) -> dict[str, Any]` (line 95; public)
- `class CallUsage` ([source](../../../../../../src/learnloop/ai/review_spend.py), line 109)
  - `add(self, event: dict[str, Any]) -> None` (line 117; public)
- `class UsageCollector` ([source](../../../../../../src/learnloop/ai/review_spend.py), line 141) — Observes model calls: admits physical requests, forwards receipts, meters.
  - `__call__(self, action: str, event: dict[str, Any]) -> None` (line 153; internal)
  - `unit(self, *, admit: Callable[[dict[str, Any]], None] | None=None) -> Iterator[_Unit]` (line 185; public)
  - `observing(self) -> Iterator['UsageCollector']` (line 195; public)
- `class AdmittedCall` ([source](../../../../../../src/learnloop/ai/review_spend.py), line 201)
- `class ReviewSpend` ([source](../../../../../../src/learnloop/ai/review_spend.py), line 212) — One budget for the whole run; per-route billing decides what counts.
  - `__init__(self, caps: SpendCaps, *, cancelled: Callable[[], bool] | None=None, price_per_million: float | None=None, config: Any | None=None) -> None` (line 215; internal)
  - `_output_limit(self, route: str, profile_max_tokens: Any) -> int` (line 234; internal)
  - `register(self, route: str, client: Any, *, model_id: str | None=None) -> RouteInfo` (line 237; public)
  - `register_profile(self, route: str, *, provider: str | None, model: str | None, subscription: bool, max_tokens: int | None=None) -> RouteInfo` (line 255; public) — Classify a route from configuration alone (a dry run builds no client).
  - `generation_allowance(self, route: str, *, output_tokens: int | None=None) -> int | None` (line 277; public) — The output limit :meth:`request` holds a call on ``route`` to (metered routes only), or None.
  - `output_limit(self, route: str) -> int` (line 284; public)
  - `_usd(self, info: RouteInfo, tokens: int) -> float | None` (line 288; internal)
  - `estimate(self, route: str, *, calls: int, input_tokens: int, output_tokens: int, candidates: int=0, pairs: int=0) -> SpendEstimate` (line 293; public)
  - `check(self, estimate: SpendEstimate) -> SpendEstimate` (line 306; public)
  - `request(self, route: str, purpose: str, *, input_tokens: int, output_tokens: int | None=None, retry: bool=False, retry_truncation: bool=True, candidates: int=0, pairs: int=0) -> Iterator[AdmittedCall]` (line 310; public) — Admit one unit of paid work on ``route``, then meter what it used.
  - `_accumulate(self, route: str, info: RouteInfo, usage: CallUsage, input_estimate: int, output_estimate: int) -> None` (line 398; internal)
  - `call_cost(self, route: str, usage: CallUsage, input_estimate: int, output_estimate: int) -> float | None` (line 411; public)
  - `summary(self) -> dict[str, Any]` (line 417; public)

### Module constants

- `SUBSCRIPTION_CLIENT_TYPES` ([src/learnloop/ai/review_spend.py](../../../../../../src/learnloop/ai/review_spend.py), line 36)
- `ESTIMATED_ONLY` ([src/learnloop/ai/review_spend.py](../../../../../../src/learnloop/ai/review_spend.py), line 37)
- `REPORTED` ([src/learnloop/ai/review_spend.py](../../../../../../src/learnloop/ai/review_spend.py), line 38)
- `KNOWN_PRICES_PER_MILLION` ([src/learnloop/ai/review_spend.py](../../../../../../src/learnloop/ai/review_spend.py), line 40)
- `NO_OUTPUT_ROUTES` ([src/learnloop/ai/review_spend.py](../../../../../../src/learnloop/ai/review_spend.py), line 42)
- `OUTPUT_ALLOWANCE` ([src/learnloop/ai/review_spend.py](../../../../../../src/learnloop/ai/review_spend.py), line 49)

### Explicit exports

`__all__` declares:

- `ESTIMATED_ONLY`
- `KNOWN_PRICES_PER_MILLION`
- `OUTPUT_ALLOWANCE`
- `AdmittedCall`
- `CallUsage`
- `ReviewSpend`
- `RouteInfo`
- `UsageCollector`
- `admitted_output_limit`
- `is_subscription_client`

## Internal implementation anchors

- `class _Unit` ([source](../../../../../../src/learnloop/ai/review_spend.py), line 128) — One admitted unit of work and the physical requests seen inside it.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/reveal_judgment|learnloop.attempts.reveal_judgment]] — imports `ReviewSpend`; statically calls `ReviewSpend`
- [[Reference/Modules/learnloop/decider_judgments|learnloop.decider_judgments]] — imports `ReviewSpend`, `RouteInfo`; statically calls `ReviewSpend`, `RouteInfo`
- [[Reference/Modules/learnloop/diagnosis/offline_review/runner|learnloop.diagnosis.offline_review.runner]] — imports `RouteInfo`; statically calls `RouteInfo`
- [[Reference/Modules/learnloop/diagnosis/offline_review/spend|learnloop.diagnosis.offline_review.spend]] — imports `module`
- [[Reference/Modules/learnloop/field/decider|learnloop.field.decider]] — imports `ReviewSpend`; statically calls `ReviewSpend`
- [[Reference/Modules/learnloop/ops/contamination/decider|learnloop.ops.contamination.decider]] — imports `ReviewSpend`; statically calls `ReviewSpend`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/execution|learnloop.ai.execution]] — imports `generation_limit`, `observe_model_calls`, `truncation_retry_allowed`; calls `generation_limit`, `observe_model_calls`, `truncation_retry_allowed`
- [[Reference/Modules/learnloop/ai/spend|learnloop.ai.spend]] — imports `SpendBudget`, `SpendCancelled`, `SpendCaps`, `SpendCharge`, `SpendEstimate`; calls `SpendBudget`, `SpendCancelled`, `SpendEstimate`
- [[Reference/Modules/learnloop/config/schema|learnloop.config.schema]] — imports `DEFAULT_OUTPUT_TOKENS`

### Platform and third-party dependencies

- Standard library: `__future__`, `contextlib`, `dataclasses`, `time`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Configure AI Providers]]
- [[Process Model Output]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/reveal_judgment|learnloop.attempts.reveal_judgment]], [[Reference/Modules/learnloop/decider_judgments|learnloop.decider_judgments]], [[Reference/Modules/learnloop/diagnosis/offline_review/runner|learnloop.diagnosis.offline_review.runner]], [[Reference/Modules/learnloop/diagnosis/offline_review/spend|learnloop.diagnosis.offline_review.spend]], [[Reference/Modules/learnloop/field/decider|learnloop.field.decider]] and 1 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/offline_draft_contract_helpers.py](../../../../../../tests/offline_draft_contract_helpers.py) — direct import
- [tests/test_decider_landing.py](../../../../../../tests/test_decider_landing.py) — direct import
  - `test_nothing_in_tier1_reads_the_deleted_route_check`
  - `test_the_decider_requests_no_output_budget_and_a_fallback_route_keeps_the_shared_policy`
- [tests/test_generated_content_contracts.py](../../../../../../tests/test_generated_content_contracts.py) — direct import
  - `test_a_twice_blank_prerequisite_ends_where_it_ended_before_the_contract`
  - `test_blank_prerequisite_is_corrected_before_creation`
  - `test_cancellation_before_reask_sends_nothing_more`
  - `test_prerequisite_retry_cap_refuses_second_request`
  - `test_prerequisite_without_asking_objective_does_not_owe_edge_prose`
  - `test_provider_schema_repairs_keep_their_own_rule_and_original_budget`
- [tests/test_offline_grading_capture.py](../../../../../../tests/test_offline_grading_capture.py) — direct import
  - `test_completed_offline_diagnosis_is_validated_and_repair_is_durable`
  - `test_offline_grade_checkpoint_carries_capture_without_changing_predecessor`
  - `test_offline_repair_audit_survives_failed_reread`
  - `test_unbound_offline_checkpoint_is_reread_and_repair_recorded`
- [tests/test_paid_result_recovery.py](../../../../../../tests/test_paid_result_recovery.py) — direct import
  - `test_an_offline_review_grade_whose_row_was_not_written_is_restored_not_paid_again`
- [tests/test_tier1_decider.py](../../../../../../tests/test_tier1_decider.py) — direct import
  - `test_decider_receipt_and_spend_ignore_llm_output_budget`
  - `test_link_judgments`
  - `test_links_the_decider_answered_are_never_paid_for_again_when_the_fallback_failed`
  - `test_route_decision_fallback_and_switch`

## Modification guidance

- Change provider-neutral transport/routing policy here; do not move feature prompts or feature result models into the shared AI layer.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/ai/review_spend.py](../../../../../../src/learnloop/ai/review_spend.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
