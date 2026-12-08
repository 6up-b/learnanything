---
title: "learnloop.ai.execution"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/ai/execution.py"
source_paths:
  - "src/learnloop/ai/execution.py"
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
  - "learnloop.ai.execution module"
  - "src/learnloop/ai/execution.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-ai"
---

# `learnloop.ai.execution`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/ai/_package|learnloop.ai]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.ai.execution` exists within [[Reference/Modules/learnloop/ai/_package|learnloop.ai]] to own the behavior summarized by its module contract: Request-scoped limits and durable call observations, without storage coupling.

The authoritative system-level explanation remains in [[AI Architecture]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/ai/execution.py](../../../../../../src/learnloop/ai/execution.py) |
| Source lines | 716 |
| Owning package | [[Reference/Modules/learnloop/ai/_package|learnloop.ai]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `class PaidAnswerCapture(Protocol)` ([source](../../../../../../src/learnloop/ai/execution.py), line 48) — A paid answer's restorable envelope (lesson steps spec §8.1), written in the transaction that finishes the operation's receipt.
  - `bind(self, answer: Any) -> None` (line 56; public)
  - `commit_alone(self) -> None` (line 59; public)
- `capture_model_inputs(capture: Callable[..., None])` ([source](../../../../../../src/learnloop/ai/execution.py), line 64) — Require durable input evidence before operation and physical dispatch.
- `background_model_work()` ([source](../../../../../../src/learnloop/ai/execution.py), line 74) — The ingest host owns these calls; no learner request is waiting for them.
- `background_model_work_active() -> bool` ([source](../../../../../../src/learnloop/ai/execution.py), line 84)
- `withhold_receipt_input()` ([source](../../../../../../src/learnloop/ai/execution.py), line 95) — Calls started in this context keep no prompt text on their receipts.
- `withhold_receipt_text()` ([source](../../../../../../src/learnloop/ai/execution.py), line 114) — Calls started in this context keep neither prompt nor answer text on their receipts.
- `call_labels(**labels: str | None)` ([source](../../../../../../src/learnloop/ai/execution.py), line 132) — Label every model call started in this context on its receipt.
- `single_request()` ([source](../../../../../../src/learnloop/ai/execution.py), line 154) — Disable hidden paid retries/repairs for a caller-budgeted transport call.
- `single_request_active() -> bool` ([source](../../../../../../src/learnloop/ai/execution.py), line 170)
- `annotate_calls(**notes: Any)` ([source](../../../../../../src/learnloop/ai/execution.py), line 175) — Add ``notes`` to the ``budget_json`` of every root receipt started here.
- `requested_reasoning_effort(effort: str | None)` ([source](../../../../../../src/learnloop/ai/execution.py), line 191) — Ask every request started here for ``effort`` (None keeps the profile's).
- `reasoning_effort_request() -> str | None` ([source](../../../../../../src/learnloop/ai/execution.py), line 206)
- `truncation_retry_allowed()` ([source](../../../../../../src/learnloop/ai/execution.py), line 211) — Let the transport retry a truncated answer once at double the budget.
- `truncation_retry_permitted() -> bool` ([source](../../../../../../src/learnloop/ai/execution.py), line 228)
- `report_call_usage(values: dict[str, Any]) -> None` ([source](../../../../../../src/learnloop/ai/execution.py), line 232)
- `observe_model_output(observer: Callable[[str | None, int], Any])` ([source](../../../../../../src/learnloop/ai/execution.py), line 243) — Tell ``observer`` as a streamed model request in this context produces output: with the request's receipt id (None where no receipt is kept) and how many non-empty output pieces it has streamed so far.
- `report_model_output(pieces: int) -> None` ([source](../../../../../../src/learnloop/ai/execution.py), line 255) — The request in flight in this context has streamed ``pieces`` non-empty output pieces so far.
- `content_key(payload: Any) -> str` ([source](../../../../../../src/learnloop/ai/execution.py), line 268)
- `model_settings(client: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/ai/execution.py), line 272) — The client settings that change what a request produces.
- `class CheckpointStore(Protocol)` ([source](../../../../../../src/learnloop/ai/execution.py), line 292) — Where paid answers are kept (``model_work_checkpoints``; a ``Repository``).
  - `model_checkpoint(self, cache_key: str) -> dict[str, Any] | None` (line 295; public)
  - `save_model_checkpoint(self, cache_key: str, *, purpose: str, result: dict[str, Any], usage: dict[str, Any] | None=None) -> None` (line 298; public)
  - `discard_model_checkpoint(self, cache_key: str, *, result: Any=None) -> None` (line 303; public)
- `request_key(*, purpose: str, prompt: Any, schema: Any=None, settings: dict[str, Any] | None=None, identity_extra: dict[str, Any] | None=None) -> str` ([source](../../../../../../src/learnloop/ai/execution.py), line 307) — Checkpoint identity of one paid structured request: what it sends.
- `class ModelCheckpoint(Generic[T])` ([source](../../../../../../src/learnloop/ai/execution.py), line 332) — One paid answer's slot: load, validate, discard, save.
  - `fetch(self) -> tuple[T, Any] | None` (line 347; public) — The saved answer and the stored result it was read from (what :meth:`discard` names).
  - `load(self) -> T | None` (line 359; public)
  - `save(self, result: Any, usage: dict[str, Any] | None=None) -> Any` (line 363; public) — Save ``result`` and return the stored form :meth:`discard` names (kept only if nothing was saved under the key first: checkpoints are write-once).
  - `discard(self, stored: Any) -> None` (line 371; public) — Drop the saved answer ``stored`` (from :meth:`fetch` or :meth:`save`), and only it: dropped by key alone, a rejection could delete a fresh answer another run saved since.
  - `answer(self, call: Callable[[], T], *, usage: Callable[[T], dict[str, Any]] | None=None) -> tuple[T, bool]` (line 377; public) — The saved answer, or ``call()``'s saved before it is returned, and whether it was reused.
  - `answer_stored(self, call: Callable[[], T], *, usage: Callable[[T], dict[str, Any]] | None=None) -> tuple[T, bool, Any]` (line 388; public) — :meth:`answer`, with the stored form of the answer served (what :meth:`discard` names).
- `checkpointed(store: CheckpointStore, *, purpose: str, prompt: Any, schema: Any, settings: dict[str, Any] | None, result_model: type[T], identity_extra: dict[str, Any] | None=None, validate: Callable[[T], Any] | None=None) -> ModelCheckpoint[T]` ([source](../../../../../../src/learnloop/ai/execution.py), line 400) — The checkpoint of one paid structured call keyed on what it sends (:func:`request_key`), reading its answer back as ``result_model`` and, when given, ``validate`` (which raises on an answer that no longer holds).
- `observe_model_calls(observer: Callable[[str, dict[str, Any]], Any])` ([source](../../../../../../src/learnloop/ai/execution.py), line 420)
- `tee_model_calls(observer: Callable[[str, dict[str, Any]], Any], *, require_start: bool=False)` ([source](../../../../../../src/learnloop/ai/execution.py), line 429) — Also observe model calls with ``observer``, keeping the context's own observer.
- `class RequestGate(Protocol)` ([source](../../../../../../src/learnloop/ai/execution.py), line 457) — Admission for each physical model request made in a context.
  - `admit(self, client: Any, *, purpose: str, prompt: Any, budget: int | None) -> Any` (line 469; public)
  - `settle(self, admission: Any, usage: dict[str, Any]) -> None` (line 472; public)
- `gate_model_requests(gate: RequestGate)` ([source](../../../../../../src/learnloop/ai/execution.py), line 477) — Admit every physical model request started in this context through ``gate``.
- `active_request_gate() -> RequestGate | None` ([source](../../../../../../src/learnloop/ai/execution.py), line 487) — The request gate installed in this context, if any: a caller adding a check of its own composes with it instead of replacing it.
- `class ModelEventStore(Protocol)` ([source](../../../../../../src/learnloop/ai/execution.py), line 494)
  - `record_model_event(self, action: str, event: dict[str, Any], *, owner_kind: str, owner_id: str) -> None` (line 495; public)
- `record_model_calls(store: ModelEventStore, *, owner_kind: str, owner_id: str)` ([source](../../../../../../src/learnloop/ai/execution.py), line 499) — Observe every model call in this context into ``store`` under one owner.
- `declared_budgets(budgets: dict[str, Any])` ([source](../../../../../../src/learnloop/ai/execution.py), line 512) — Record the token budgets an operation runs under on its root receipts.
- `limits_under(output_tokens: int | None, *, ceiling: int | None=None) -> tuple[int | None, int | None]` ([source](../../../../../../src/learnloop/ai/execution.py), line 526) — The output limit and ceiling :func:`generation_limit` (``output_tokens``, ``ceiling``) would hold calls in this context to, without entering it: an inner context never loosens an outer one.
- `generation_limit(output_tokens: int | None, *, ceiling: int | None=None)` ([source](../../../../../../src/learnloop/ai/execution.py), line 541) — Hold the calls in this context to ``output_tokens``, the size an answer is asked to aim for (a route that takes no output cap states it in the prompt).
- `output_limit() -> int | None` ([source](../../../../../../src/learnloop/ai/execution.py), line 564)
- `generation_ceiling() -> int | None` ([source](../../../../../../src/learnloop/ai/execution.py), line 568) — The most a complete answer in this context may be (at least :func:`output_limit`), or None when nothing holds it.
- `observed_sdk_turn(function)` ([source](../../../../../../src/learnloop/ai/execution.py), line 575)
- `model_call(client: Any, *, purpose: str, prompt: Any=None, schema: Any=None, budget: int | None=None, wrapper: bool=False, capture_payload: Any=None)` ([source](../../../../../../src/learnloop/ai/execution.py), line 586) — One model call: a receipt for the observer and, unless ``wrapper`` (an operation around the physical requests a provider makes), admission through the context's request gate before anything is sent.

### Module constants

- `T` ([src/learnloop/ai/execution.py](../../../../../../src/learnloop/ai/execution.py), line 27)
- `CALL_LABELS` ([src/learnloop/ai/execution.py](../../../../../../src/learnloop/ai/execution.py), line 90)
- `JUDGE_LABELS` ([src/learnloop/ai/execution.py](../../../../../../src/learnloop/ai/execution.py), line 91)

## Internal implementation anchors

- `_observed_call(client: Any, *, purpose: str, prompt: Any, schema: Any, budget: int | None, collect_usage: bool=False, reservation_ref: str | None=None)` ([source](../../../../../../src/learnloop/ai/execution.py), line 630)
- `_failure_status(exc: BaseException) -> str` ([source](../../../../../../src/learnloop/ai/execution.py), line 690)
- `_record_finish(observer: Callable[[str, dict[str, Any]], Any], call_id: str, metadata: dict[str, Any], *, capture: 'PaidAnswerCapture | None'=None) -> None` ([source](../../../../../../src/learnloop/ai/execution.py), line 698) — Best-effort: the durable start is the safety guarantee, the finish is telemetry.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/adaptive_difficulty/feature_audit|learnloop.adaptive_difficulty.feature_audit]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/adaptive_difficulty/history_audit|learnloop.adaptive_difficulty.history_audit]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/adaptive_difficulty/history_forecast|learnloop.adaptive_difficulty.history_forecast]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/adaptive_difficulty/outside|learnloop.adaptive_difficulty.outside]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/adaptive_difficulty/sending|learnloop.adaptive_difficulty.sending]] — imports `active_request_gate`, `gate_model_requests`; statically calls `active_request_gate`, `gate_model_requests`
- [[Reference/Modules/learnloop/ai/input_capture|learnloop.ai.input_capture]] — imports `capture_model_inputs`; statically calls `capture_model_inputs`
- [[Reference/Modules/learnloop/ai/output_budget|learnloop.ai.output_budget]] — imports `annotate_calls`; statically calls `annotate_calls`
- [[Reference/Modules/learnloop/ai/providers/chatgpt_plan|learnloop.ai.providers.chatgpt_plan]] — imports `model_call`, `report_call_usage`, `report_model_output`, `single_request_active`; statically calls `model_call`, `report_call_usage`, `report_model_output`, `single_request_active`
- [[Reference/Modules/learnloop/ai/providers/decider|learnloop.ai.providers.decider]] — imports `model_call`, `report_call_usage`; statically calls `model_call`, `report_call_usage`
- [[Reference/Modules/learnloop/ai/providers/openai_chat|learnloop.ai.providers.openai_chat]] — imports `model_call`, `report_call_usage`, `single_request_active`, `truncation_retry_permitted`; statically calls `model_call`, `report_call_usage`, `single_request_active`, `truncation_retry_permitted`
- [[Reference/Modules/learnloop/ai/providers/openai_embedding|learnloop.ai.providers.openai_embedding]] — imports `model_call`, `report_call_usage`; statically calls `model_call`, `report_call_usage`
- [[Reference/Modules/learnloop/ai/providers/voyage_contextual|learnloop.ai.providers.voyage_contextual]] — imports `model_call`, `report_call_usage`; statically calls `model_call`, `report_call_usage`
- [[Reference/Modules/learnloop/ai/review_spend|learnloop.ai.review_spend]] — imports `generation_limit`, `observe_model_calls`, `truncation_retry_allowed`; statically calls `generation_limit`, `observe_model_calls`, `truncation_retry_allowed`
- [[Reference/Modules/learnloop/ai/spend|learnloop.ai.spend]] — imports `declared_budgets`; statically calls `declared_budgets`
- [[Reference/Modules/learnloop/ai/structured_contracts|learnloop.ai.structured_contracts]] — imports `ModelCheckpoint`, `annotate_calls`, `content_key`; statically calls `annotate_calls`, `content_key`
- [[Reference/Modules/learnloop/ai/transport|learnloop.ai.transport]] — imports `PaidAnswerCapture`, `background_model_work_active`, `generation_ceiling`, `limits_under`, `model_call`, `model_settings`, `output_limit`, `reasoning_effort_request`; statically calls `background_model_work_active`, `generation_ceiling`, `limits_under`, `model_call`, `model_settings`, `output_limit`, `reasoning_effort_request`
- [[Reference/Modules/learnloop/attempts/reveal_judgment|learnloop.attempts.reveal_judgment]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/attempts/reveal_verdict_job|learnloop.attempts.reveal_verdict_job]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/cli/ai|learnloop.cli.ai]] — imports `generation_limit`, `single_request`; statically calls `generation_limit`, `single_request`
- [[Reference/Modules/learnloop/cli/ai_compare|learnloop.cli.ai_compare]] — imports `annotate_calls`, `content_key`, `generation_limit`, `tee_model_calls`; statically calls `annotate_calls`, `content_key`, `generation_limit`, `tee_model_calls`
- [[Reference/Modules/learnloop/cli/field_classification|learnloop.cli.field_classification]] — imports `generation_limit`; statically calls `generation_limit`
- [[Reference/Modules/learnloop/cli/probability_arms|learnloop.cli.probability_arms]] — imports `call_labels`, `observe_model_calls`; statically calls `call_labels`, `observe_model_calls`
- [[Reference/Modules/learnloop/cli/receipts|learnloop.cli.receipts]] — imports `observe_model_calls`; statically calls `observe_model_calls`
- [[Reference/Modules/learnloop/content/authoring/jobs|learnloop.content.authoring.jobs]] — imports `ModelCheckpoint`, `model_settings`; statically calls `ModelCheckpoint`, `model_settings`
- [[Reference/Modules/learnloop/content/authoring/practice_generation|learnloop.content.authoring.practice_generation]] — imports `content_key`, `model_settings`; statically calls `content_key`, `model_settings`
- [[Reference/Modules/learnloop/content/authoring/source_exercise_import|learnloop.content.authoring.source_exercise_import]] — imports `content_key`, `generation_limit`, `observe_model_calls`, `record_model_calls`, `requested_reasoning_effort`, `single_request`; statically calls `content_key`, `generation_limit`, `observe_model_calls`, `record_model_calls`, `requested_reasoning_effort`, `single_request`
- [[Reference/Modules/learnloop/content/facet_identity/actions|learnloop.content.facet_identity.actions]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/content/facet_identity/judge|learnloop.content.facet_identity.judge]] — imports `ModelCheckpoint`, `call_labels`, `content_key`, `generation_limit`, `model_settings`, `observe_model_calls`, `request_key`, `requested_reasoning_effort`, `single_request`; statically calls `ModelCheckpoint`, `call_labels`, `content_key`, `generation_limit`, `model_settings`, `observe_model_calls`, `request_key`, `requested_reasoning_effort`, `single_request`
- [[Reference/Modules/learnloop/content/facet_identity/plan|learnloop.content.facet_identity.plan]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/content/facet_identity/span_support|learnloop.content.facet_identity.span_support]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/content/pipeline/add_source|learnloop.content.pipeline.add_source]] — imports `content_key`, `gate_model_requests`; statically calls `content_key`, `gate_model_requests`
- [[Reference/Modules/learnloop/content/pipeline/runner|learnloop.content.pipeline.runner]] — imports `background_model_work`, `observe_model_output`, `record_model_calls`; statically calls `background_model_work`, `observe_model_output`, `record_model_calls`
- [[Reference/Modules/learnloop/content/pipeline/source_ingestion|learnloop.content.pipeline.source_ingestion]] — imports `ModelCheckpoint`, `request_key`; statically calls `ModelCheckpoint`, `request_key`
- [[Reference/Modules/learnloop/content/proposals/method_statement_judge|learnloop.content.proposals.method_statement_judge]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/content/proposals/proposals|learnloop.content.proposals.proposals]] — imports `ModelCheckpoint`, `checkpointed`, `model_settings`; statically calls `ModelCheckpoint`, `checkpointed`, `model_settings`
- [[Reference/Modules/learnloop/content/synthesis/graph_nomination|learnloop.content.synthesis.graph_nomination]] — imports `observe_model_calls`; statically calls `observe_model_calls`
- [[Reference/Modules/learnloop/content/synthesis/jobs|learnloop.content.synthesis.jobs]] — imports `observe_model_calls`; statically calls `observe_model_calls`
- [[Reference/Modules/learnloop/content/synthesis/source_set_synthesis|learnloop.content.synthesis.source_set_synthesis]] — imports `ModelCheckpoint`, `checkpointed`, `content_key`, `declared_budgets`, `generation_limit`, `model_settings`, `request_key`; statically calls `ModelCheckpoint`, `checkpointed`, `content_key`, `declared_budgets`, `generation_limit`, `model_settings`, `request_key`
- [[Reference/Modules/learnloop/content/synthesis/source_unit_inventory|learnloop.content.synthesis.source_unit_inventory]] — imports `ModelCheckpoint`, `generation_limit`, `model_settings`, `request_key`; statically calls `ModelCheckpoint`, `generation_limit`, `model_settings`, `request_key`
- [[Reference/Modules/learnloop/content/synthesis/vault_epigraphs|learnloop.content.synthesis.vault_epigraphs]] — imports `ModelCheckpoint`, `checkpointed`, `model_settings`; statically calls `checkpointed`, `model_settings`
- [[Reference/Modules/learnloop/curriculum/subject_registry|learnloop.curriculum.subject_registry]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/daily_plan/router_runtime|learnloop.daily_plan.router_runtime]] — imports `active_request_gate`, `call_labels`, `gate_model_requests`, `generation_limit`, `observe_model_calls`, `requested_reasoning_effort`; statically calls `active_request_gate`, `call_labels`, `gate_model_requests`, `generation_limit`, `observe_model_calls`, `requested_reasoning_effort`
- [[Reference/Modules/learnloop/decider_judgments|learnloop.decider_judgments]] — imports `call_labels`, `content_key`; statically calls `call_labels`, `content_key`
- [[Reference/Modules/learnloop/diagnosis/diagnostic_gate|learnloop.diagnosis.diagnostic_gate]] — imports `ModelCheckpoint`, `checkpointed`, `model_settings`; statically calls `checkpointed`, `model_settings`
- [[Reference/Modules/learnloop/diagnosis/offline_review/runner|learnloop.diagnosis.offline_review.runner]] — imports `model_settings`; statically calls `model_settings`
- [[Reference/Modules/learnloop/diagnosis/recurrence/backlog|learnloop.diagnosis.recurrence.backlog]] — imports `record_model_calls`; statically calls `record_model_calls`
- [[Reference/Modules/learnloop/diagnosis/recurrence/benchmarks|learnloop.diagnosis.recurrence.benchmarks]] — imports `content_key`, `generation_limit`, `record_model_calls`; statically calls `content_key`, `generation_limit`, `record_model_calls`
- [[Reference/Modules/learnloop/diagnosis/recurrence/guard|learnloop.diagnosis.recurrence.guard]] — imports `content_key`, `record_model_calls`; statically calls `content_key`, `record_model_calls`
- [[Reference/Modules/learnloop/diagnosis/recurrence/judging|learnloop.diagnosis.recurrence.judging]] — imports `model_settings`; statically calls `model_settings`
- [[Reference/Modules/learnloop/diagnosis/split/card|learnloop.diagnosis.split.card]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/diagnosis/split/jobs|learnloop.diagnosis.split.jobs]] — imports `content_key`, `record_model_calls`; statically calls `content_key`, `record_model_calls`
- [[Reference/Modules/learnloop/diagnosis/split/pfc_report|learnloop.diagnosis.split.pfc_report]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/diagnosis/split/reports|learnloop.diagnosis.split.reports]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/actions|learnloop.diagnosis.text_gaps.actions]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/jobs|learnloop.diagnosis.text_gaps.jobs]] — imports `gate_model_requests`; statically calls `gate_model_requests`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/judges|learnloop.diagnosis.text_gaps.judges]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/pipeline|learnloop.diagnosis.text_gaps.pipeline]] — imports `active_request_gate`, `gate_model_requests`; statically calls `active_request_gate`, `gate_model_requests`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/tier1|learnloop.diagnosis.text_gaps.tier1]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/experiments/contextual_embeddings/anthropic_api|learnloop.experiments.contextual_embeddings.anthropic_api]] — imports `active_request_gate`, `model_call`, `report_call_usage`; statically calls `active_request_gate`, `model_call`, `report_call_usage`
- [[Reference/Modules/learnloop/experiments/contextual_embeddings/callers|learnloop.experiments.contextual_embeddings.callers]] — imports `gate_model_requests`, `generation_limit`, `requested_reasoning_effort`, `tee_model_calls`, `truncation_retry_allowed`; statically calls `gate_model_requests`, `generation_limit`, `requested_reasoning_effort`, `tee_model_calls`, `truncation_retry_allowed`
- [[Reference/Modules/learnloop/experiments/contextual_embeddings/records|learnloop.experiments.contextual_embeddings.records]] — imports `content_key`, `record_model_calls`; statically calls `content_key`, `record_model_calls`
- [[Reference/Modules/learnloop/experiments/contextual_embeddings/system_arms|learnloop.experiments.contextual_embeddings.system_arms]] — imports `gate_model_requests`; statically calls `gate_model_requests`
- [[Reference/Modules/learnloop/field/classification|learnloop.field.classification]] — imports `observe_model_calls`; statically calls `observe_model_calls`
- [[Reference/Modules/learnloop/field/probability_prep|learnloop.field.probability_prep]] — imports `call_labels`, `generation_limit`, `observe_model_calls`, `single_request`; statically calls `call_labels`, `generation_limit`, `observe_model_calls`, `single_request`
- [[Reference/Modules/learnloop/figure_admission|learnloop.figure_admission]] — imports `active_request_gate`, `content_key`; statically calls `active_request_gate`, `content_key`
- [[Reference/Modules/learnloop/figures/build|learnloop.figures.build]] — imports `content_key`, `gate_model_requests`; statically calls `content_key`, `gate_model_requests`
- [[Reference/Modules/learnloop/figures/grounding|learnloop.figures.grounding]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/figures/learner_state|learnloop.figures.learner_state]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/figures/prefetch|learnloop.figures.prefetch]] — imports `content_key`, `gate_model_requests`; statically calls `content_key`, `gate_model_requests`
- [[Reference/Modules/learnloop/figures/prefetch_ledger|learnloop.figures.prefetch_ledger]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/figures/rich|learnloop.figures.rich]] — imports `content_key`, `gate_model_requests`; statically calls `content_key`, `gate_model_requests`
- [[Reference/Modules/learnloop/followup_run/contract_job|learnloop.followup_run.contract_job]] — imports `ModelCheckpoint`, `content_key`, `model_settings`; statically calls `ModelCheckpoint`, `content_key`, `model_settings`
- [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]] — imports `single_request`, `withhold_receipt_text`; statically calls `single_request`, `withhold_receipt_text`
- [[Reference/Modules/learnloop/hints/chooser|learnloop.hints.chooser]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/hints/map_builder|learnloop.hints.map_builder]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/hints/map_seeds|learnloop.hints.map_seeds]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/hints/outcome|learnloop.hints.outcome]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/hints/service|learnloop.hints.service]] — imports `call_labels`, `content_key`; statically calls `call_labels`, `content_key`
- [[Reference/Modules/learnloop/ingest/extractors/glm_ocr|learnloop.ingest.extractors.glm_ocr]] — imports `ModelCheckpoint`, `model_call`; statically calls `ModelCheckpoint`, `model_call`
- [[Reference/Modules/learnloop/instructional/exposure|learnloop.instructional.exposure]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/instructional/practice|learnloop.instructional.practice]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/instructional/reader_digest|learnloop.instructional.reader_digest]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/instructional/reader_followups|learnloop.instructional.reader_followups]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/instructional/screen|learnloop.instructional.screen]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/instructional/tools|learnloop.instructional.tools]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/instructional/valuation|learnloop.instructional.valuation]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/matching/judge|learnloop.matching.judge]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/ops/contamination/decider|learnloop.ops.contamination.decider]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/ops/contamination/judge|learnloop.ops.contamination.judge]] — imports `content_key`, `generation_limit`, `observe_model_calls`, `single_request`; statically calls `content_key`, `generation_limit`, `observe_model_calls`, `single_request`
- [[Reference/Modules/learnloop/ops/contamination/report|learnloop.ops.contamination.report]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/ops/embedding_backfill|learnloop.ops.embedding_backfill]] — imports `content_key`, `observe_model_calls`; statically calls `content_key`, `observe_model_calls`
- [[Reference/Modules/learnloop/ops/embedding_compare|learnloop.ops.embedding_compare]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/ops/family_proposals|learnloop.ops.family_proposals]] — imports `content_key`, `generation_limit`, `observe_model_calls`, `single_request`; statically calls `content_key`, `generation_limit`, `observe_model_calls`, `single_request`
- [[Reference/Modules/learnloop/ops/pf_calls|learnloop.ops.pf_calls]] — imports `content_key`, `generation_limit`, `model_settings`, `observe_model_calls`, `requested_reasoning_effort`, `single_request`; statically calls `content_key`, `generation_limit`, `model_settings`, `observe_model_calls`, `requested_reasoning_effort`, `single_request`
- [[Reference/Modules/learnloop/ops/pf_generation|learnloop.ops.pf_generation]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/ops/pf_publish|learnloop.ops.pf_publish]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/ops/pf_reports|learnloop.ops.pf_reports]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/ops/pf_verify|learnloop.ops.pf_verify]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/practice_index/dossiers|learnloop.practice_index.dossiers]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/practice_index/evaluation|learnloop.practice_index.evaluation]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/practice_index/listwise|learnloop.practice_index.listwise]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]] — imports `content_key`, `generation_limit`, `observe_model_calls`, `requested_reasoning_effort`, `single_request`; statically calls `content_key`, `generation_limit`, `observe_model_calls`, `requested_reasoning_effort`, `single_request`
- [[Reference/Modules/learnloop/practice_index/query_vectors|learnloop.practice_index.query_vectors]] — imports `observe_model_calls`; statically calls `observe_model_calls`
- [[Reference/Modules/learnloop/practice_index/retrieval|learnloop.practice_index.retrieval]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/practice_index/usage|learnloop.practice_index.usage]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/projects/ai_runtime|learnloop.projects.ai_runtime]] — imports `declared_budgets`, `generation_limit`, `observe_model_calls`, `truncation_retry_allowed`; statically calls `declared_budgets`, `generation_limit`, `observe_model_calls`, `truncation_retry_allowed`
- [[Reference/Modules/learnloop/reader/reader_intent|learnloop.reader.reader_intent]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/reader/reader_quick_check|learnloop.reader.reader_quick_check]] — imports `content_key`, `generation_limit`, `observe_model_calls`, `requested_reasoning_effort`, `single_request`; statically calls `content_key`, `generation_limit`, `observe_model_calls`, `requested_reasoning_effort`, `single_request`
- [[Reference/Modules/learnloop/reader/reader_requests|learnloop.reader.reader_requests]] — imports `record_model_calls`; statically calls `record_model_calls`
- [[Reference/Modules/learnloop/source_retrieval/b4|learnloop.source_retrieval.b4]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/source_retrieval/compare|learnloop.source_retrieval.compare]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/source_retrieval/compare_scope|learnloop.source_retrieval.compare_scope]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/source_retrieval/deliverable_path|learnloop.source_retrieval.deliverable_path]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/source_retrieval/deliverables|learnloop.source_retrieval.deliverables]] — imports `call_labels`, `content_key`, `gate_model_requests`; statically calls `call_labels`, `content_key`, `gate_model_requests`
- [[Reference/Modules/learnloop/source_retrieval/dense|learnloop.source_retrieval.dense]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/source_retrieval/evaluation|learnloop.source_retrieval.evaluation]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/source_retrieval/fallback_space|learnloop.source_retrieval.fallback_space]] — imports `observe_model_calls`; statically calls `observe_model_calls`
- [[Reference/Modules/learnloop/source_retrieval/find_sources|learnloop.source_retrieval.find_sources]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/source_retrieval/goal_lens_choices|learnloop.source_retrieval.goal_lens_choices]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/source_retrieval/library_ask|learnloop.source_retrieval.library_ask]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/source_retrieval/note_links|learnloop.source_retrieval.note_links]] — imports `active_request_gate`, `content_key`; statically calls `active_request_gate`, `content_key`
- [[Reference/Modules/learnloop/source_retrieval/passage_cues|learnloop.source_retrieval.passage_cues]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/source_retrieval/queries|learnloop.source_retrieval.queries]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/source_retrieval/reading_paths|learnloop.source_retrieval.reading_paths]] — imports `call_labels`, `content_key`; statically calls `call_labels`, `content_key`
- [[Reference/Modules/learnloop/source_retrieval/section_coverage|learnloop.source_retrieval.section_coverage]] — imports `active_request_gate`, `call_labels`, `content_key`, `gate_model_requests`; statically calls `active_request_gate`, `call_labels`, `content_key`, `gate_model_requests`
- [[Reference/Modules/learnloop/source_retrieval/video_chapters|learnloop.source_retrieval.video_chapters]] — imports `call_labels`, `content_key`, `gate_model_requests`; statically calls `call_labels`, `content_key`, `gate_model_requests`
- [[Reference/Modules/learnloop/substrate/families|learnloop.substrate.families]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/teacher/checks|learnloop.teacher.checks]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/teacher/compaction|learnloop.teacher.compaction]] — imports `tee_model_calls`; statically calls `tee_model_calls`
- [[Reference/Modules/learnloop/teacher/paid_work|learnloop.teacher.paid_work]] — imports `annotate_calls`, `content_key`; statically calls `annotate_calls`, `content_key`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `ModelCheckpoint`, `active_request_gate`, `annotate_calls`, `content_key`, `gate_model_requests`, `generation_ceiling`, `model_settings`; statically calls `ModelCheckpoint`, `active_request_gate`, `annotate_calls`, `content_key`, `gate_model_requests`, `generation_ceiling`, `model_settings`
- [[Reference/Modules/learnloop/tui/state|learnloop.tui.state]] — imports `record_model_calls`; statically calls `record_model_calls`
- [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/why/reconstructed|learnloop.why.reconstructed]] — imports `content_key`; statically calls `content_key`
- [[Reference/Modules/learnloop/workbench/check|learnloop.workbench.check]] — imports `call_labels`, `content_key`; statically calls `call_labels`, `content_key`
- [[Reference/Modules/learnloop/workbench/compare_methods|learnloop.workbench.compare_methods]] — imports `call_labels`, `content_key`; statically calls `call_labels`, `content_key`
- [[Reference/Modules/learnloop_sidecar/background_jobs|learnloop_sidecar.background_jobs]] — imports `active_request_gate`, `gate_model_requests`; statically calls `active_request_gate`, `gate_model_requests`
- [[Reference/Modules/learnloop_sidecar/handlers/deliverables|learnloop_sidecar.handlers.deliverables]] — imports `record_model_calls`; statically calls `record_model_calls`
- [[Reference/Modules/learnloop_sidecar/handlers/hints|learnloop_sidecar.handlers.hints]] — imports `record_model_calls`; statically calls `record_model_calls`
- [[Reference/Modules/learnloop_sidecar/handlers/library_ask|learnloop_sidecar.handlers.library_ask]] — imports `record_model_calls`; statically calls `record_model_calls`
- [[Reference/Modules/learnloop_sidecar/handlers/notes|learnloop_sidecar.handlers.notes]] — imports `content_key`, `record_model_calls`; statically calls `content_key`, `record_model_calls`
- [[Reference/Modules/learnloop_sidecar/handlers/reader_cue_discovery|learnloop_sidecar.handlers.reader_cue_discovery]] — imports `record_model_calls`; statically calls `record_model_calls`
- [[Reference/Modules/learnloop_sidecar/handlers/reading_paths|learnloop_sidecar.handlers.reading_paths]] — imports `record_model_calls`; statically calls `record_model_calls`
- [[Reference/Modules/learnloop_sidecar/polled_jobs|learnloop_sidecar.polled_jobs]] — imports `active_request_gate`, `annotate_calls`, `gate_model_requests`, `observe_model_output`, `record_model_calls`; statically calls `active_request_gate`, `annotate_calls`, `gate_model_requests`, `observe_model_output`, `record_model_calls`
- [[Reference/Modules/learnloop_sidecar/server|learnloop_sidecar.server]] — imports `record_model_calls`; statically calls `record_model_calls`

### Repository tooling consumers

- [scripts/reveal_adjudication_stored.py](../../../../../../scripts/reveal_adjudication_stored.py); calls `observe_model_calls`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]] — imports `AIInterrupted`, `AIOutputTruncated`
- [[Reference/Modules/learnloop/ai/model_use|learnloop.ai.model_use]] — imports `module`; calls `admit`
- [[Reference/Modules/learnloop/db/paid_capture|learnloop.db.paid_capture]] — imports `finishing`; calls `finishing`
- [[Reference/Modules/learnloop/provenance|learnloop.provenance]] — imports `current_trace`; calls `current_trace`

### Platform and third-party dependencies

- Standard library: `__future__`, `contextlib`, `contextvars`, `dataclasses`, `datetime`, `functools`, `hashlib`, `json`, `logging`, `typing`, `uuid`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Configure AI Providers]]
- [[Process Model Output]]

Static participation evidence comes from [[Reference/Modules/learnloop/adaptive_difficulty/feature_audit|learnloop.adaptive_difficulty.feature_audit]], [[Reference/Modules/learnloop/adaptive_difficulty/history_audit|learnloop.adaptive_difficulty.history_audit]], [[Reference/Modules/learnloop/adaptive_difficulty/history_forecast|learnloop.adaptive_difficulty.history_forecast]], [[Reference/Modules/learnloop/adaptive_difficulty/outside|learnloop.adaptive_difficulty.outside]], [[Reference/Modules/learnloop/adaptive_difficulty/sending|learnloop.adaptive_difficulty.sending]] and 140 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/ad23_contract_helpers.py](../../../../../../tests/ad23_contract_helpers.py) — direct import
- [tests/ad23_fakes.py](../../../../../../tests/ad23_fakes.py) — direct import
- [tests/ad_fakes.py](../../../../../../tests/ad_fakes.py) — direct import
- [tests/approach_map_fakes.py](../../../../../../tests/approach_map_fakes.py) — direct import
- [tests/companion_rd3a_helpers.py](../../../../../../tests/companion_rd3a_helpers.py) — direct import
- [tests/contamination_report_helpers.py](../../../../../../tests/contamination_report_helpers.py) — direct import
- [tests/decider_fakes.py](../../../../../../tests/decider_fakes.py) — direct import
- [tests/deliverable_fixtures.py](../../../../../../tests/deliverable_fixtures.py) — direct import
- [tests/diagnosis_fakes.py](../../../../../../tests/diagnosis_fakes.py) — direct import
- [tests/e0_fakes.py](../../../../../../tests/e0_fakes.py) — direct import
- [tests/embedding_fakes.py](../../../../../../tests/embedding_fakes.py) — direct import
- [tests/figure_fixtures.py](../../../../../../tests/figure_fixtures.py) — direct import
- [tests/figure_offers_helpers.py](../../../../../../tests/figure_offers_helpers.py) — direct import
- [tests/figures_scope_redesign_helpers.py](../../../../../../tests/figures_scope_redesign_helpers.py) — direct import
- [tests/followups_batch5_lesson_helpers.py](../../../../../../tests/followups_batch5_lesson_helpers.py) — direct import
- [tests/generated_content_helpers.py](../../../../../../tests/generated_content_helpers.py) — direct import
- [tests/hint_fakes.py](../../../../../../tests/hint_fakes.py) — direct import
- [tests/hint_outcome_helpers.py](../../../../../../tests/hint_outcome_helpers.py) — direct import
- [tests/http_provider_double.py](../../../../../../tests/http_provider_double.py) — direct import
- [tests/identity_pins_helpers.py](../../../../../../tests/identity_pins_helpers.py) — direct import
- [tests/lesson_steps_ls4_helpers.py](../../../../../../tests/lesson_steps_ls4_helpers.py) — direct import
- [tests/library_ask_fixtures.py](../../../../../../tests/library_ask_fixtures.py) — direct import
- [tests/live_dialogue_contract_helpers.py](../../../../../../tests/live_dialogue_contract_helpers.py) — direct import
- [tests/local_embeddings_fakes.py](../../../../../../tests/local_embeddings_fakes.py) — direct import
- [tests/notes_fixtures.py](../../../../../../tests/notes_fixtures.py) — direct import
- [tests/passage_cue_fakes.py](../../../../../../tests/passage_cue_fakes.py) — direct import
- [tests/pf_fakes.py](../../../../../../tests/pf_fakes.py) — direct import
- [tests/practice_index_fakes.py](../../../../../../tests/practice_index_fakes.py) — direct import
- [tests/project_contract_helpers.py](../../../../../../tests/project_contract_helpers.py) — direct import
- [tests/query_student_fakes.py](../../../../../../tests/query_student_fakes.py) — direct import
- [tests/reader_ca3_compare_anywhere_helpers.py](../../../../../../tests/reader_ca3_compare_anywhere_helpers.py) — direct import
- [tests/reader_digest_narrative_helpers.py](../../../../../../tests/reader_digest_narrative_helpers.py) — direct import
- [tests/reader_passage_check_helpers.py](../../../../../../tests/reader_passage_check_helpers.py) — direct import
- [tests/reader_rd10_helpers.py](../../../../../../tests/reader_rd10_helpers.py) — direct import
- [tests/reader_tutor_fakes.py](../../../../../../tests/reader_tutor_fakes.py) — direct import
- [tests/reading_path_fixtures.py](../../../../../../tests/reading_path_fixtures.py) — direct import
- [tests/required_method_authority_helpers.py](../../../../../../tests/required_method_authority_helpers.py) — direct import
- [tests/reveal_verdict_fakes.py](../../../../../../tests/reveal_verdict_fakes.py) — direct import
- [tests/router_model_fakes.py](../../../../../../tests/router_model_fakes.py) — direct import
- [tests/section_coverage_fixtures.py](../../../../../../tests/section_coverage_fixtures.py) — direct import
- [tests/source_retrieval_fakes.py](../../../../../../tests/source_retrieval_fakes.py) — direct import
- [tests/source_service_fakes.py](../../../../../../tests/source_service_fakes.py) — direct import
- [tests/teacher_te1_review_fixes_helpers.py](../../../../../../tests/teacher_te1_review_fixes_helpers.py) — direct import
- [tests/test_ad1_fix_round6.py](../../../../../../tests/test_ad1_fix_round6.py) — direct import
  - `test_the_last_confirmation_runs_after_the_outer_gate_and_the_receipt`
- [tests/test_ad1_fix_round7.py](../../../../../../tests/test_ad1_fix_round7.py) — direct import
  - `test_a_refusal_at_the_deciders_start_receipt_stops_the_request`
- [tests/test_agent_run_tokens.py](../../../../../../tests/test_agent_run_tokens.py) — direct import
  - `test_usage_readers_leave_the_open_receipt_alone`
- [tests/test_ai_compare.py](../../../../../../tests/test_ai_compare.py) — direct import
  - `test_a_json_repair_carries_the_budget_of_the_request_it_repairs`
- [tests/test_ai_single_request.py](../../../../../../tests/test_ai_single_request.py) — direct import
  - `test_openai_single_request_disables_retry_and_repair_only_in_scope`
  - `test_single_request_is_nested_context_local_and_restored_after_failure`
- [tests/test_append_split_passes.py](../../../../../../tests/test_append_split_passes.py) — direct import
  - `test_completed_receipt_survives_crash_before_pass_checkpoint`
  - `test_each_pass_is_its_own_paid_request_under_the_appends_limits`
  - `test_span_round_with_no_room_keeps_the_base_answer`
- [tests/test_arcb_close_fixes.py](../../../../../../tests/test_arcb_close_fixes.py) — direct import
- [tests/test_build_wait_detail.py](../../../../../../tests/test_build_wait_detail.py) — direct import
  - `test_a_transport_that_does_not_stream_reports_no_output`
  - `test_the_request_bytes_are_the_same_with_the_recording_on`
- [tests/test_capture_tag_activation.py](../../../../../../tests/test_capture_tag_activation.py) — direct import
- [tests/test_capture_transport.py](../../../../../../tests/test_capture_transport.py) — direct import
  - `test_capture_failure_prevents_physical_send`
  - `test_physical_and_corrected_requests_freeze_before_send`
  - `test_physical_envelope_includes_instructions_outside_input`
- [tests/test_chatgpt_plan_deadline.py](../../../../../../tests/test_chatgpt_plan_deadline.py) — direct import
  - `test_background_flag_is_explicit_scoped_and_inherited_by_inventory_workers`
  - `test_endless_background_stream_hits_ceiling_without_job_retry`
  - `test_idle_cut_retries_once_and_records_failed_state`
  - `test_interrupt_during_long_background_stream_is_immediate`
  - `test_job_host_stops_long_background_stream`
  - `test_live_background_stream_completes_past_old_total`
  - `test_same_live_foreground_stream_keeps_total_deadline`
  - `test_silent_background_stream_is_cut`
- [tests/test_chatgpt_plan_deadline_socket.py](../../../../../../tests/test_chatgpt_plan_deadline_socket.py) — direct import
  - `test_background_blocked_read_wakes_on_idle_or_interrupt`
- [tests/test_chatgpt_plan_provider.py](../../../../../../tests/test_chatgpt_plan_provider.py) — direct import
  - `test_a_401_under_single_request_fails_and_the_next_call_refreshes`
  - `test_a_background_request_gets_no_fresh_ceiling_past_the_checked_calls_deadline`
  - `test_a_checked_call_sends_the_first_request_unchanged_and_one_correction`
  - `test_a_json_repair_is_sent_with_the_budget_of_the_request_it_repairs`
  - `test_incomplete_truncated_and_broken_streams`
  - `test_output_budget_rides_in_the_prompt_never_as_max_output_tokens`
  - `test_receipts_name_the_provider_model_and_answering_model`
  - `test_single_request_never_repairs_or_retries`
- [tests/test_chatgpt_plan_runaway.py](../../../../../../tests/test_chatgpt_plan_runaway.py) — direct import
  - `test_a_cut_stream_never_reaches_the_semantic_predicate`
  - `test_failed_receipt_records_delivery_without_partial_text`
  - `test_runaway_is_cut_then_transient_retry_returns_good_answer`
  - `test_single_request_preserves_transient_code_and_does_not_retry`
- [tests/test_chatgpt_plan_workspace.py](../../../../../../tests/test_chatgpt_plan_workspace.py) — direct import
  - `test_a_workspace_turn_never_runs_under_a_single_request_budget`
  - `test_inline_mode_sends_every_file_and_records_every_file`
  - `test_tool_rounds_serve_files_and_record_each_served_entry`
- [tests/test_compare_contracts.py](../../../../../../tests/test_compare_contracts.py) — direct import
  - `test_source_correction_receipt_identity_and_no_recharged_candidates`
- [tests/test_contamination_report.py](../../../../../../tests/test_contamination_report.py) — direct import
- [tests/test_decider_client.py](../../../../../../tests/test_decider_client.py) — direct import
  - `test_a_malformed_paid_answer_keeps_its_usage_on_the_receipt`
  - `test_a_rejected_request_keeps_its_status_and_redacted_error_on_the_receipt`
  - `test_a_transport_error_echoing_a_key_reaches_neither_receipt_nor_caller`
  - `test_an_unreachable_endpoint_is_recorded_as_network_without_a_status`
  - `test_openrouter_billing_metadata_preserves_answers_and_charged_cost`
  - `test_receipt_carries_body_usage_cost_model_and_labels`
- [tests/test_decider_landing.py](../../../../../../tests/test_decider_landing.py) — direct import
  - `test_inside_an_automatic_builds_request_gate_the_span_check_is_admitted_and_settled`
- [tests/test_diagnose_review_spend.py](../../../../../../tests/test_diagnose_review_spend.py) — direct import
- [tests/test_e0_review_round3.py](../../../../../../tests/test_e0_review_round3.py) — direct import
  - `test_f21_omitted_embedding_usage_keeps_the_reservation_through_the_real_wrapper`
- [tests/test_e0_review_round5.py](../../../../../../tests/test_e0_review_round5.py) — direct import
  - `test_the_key_is_in_one_header_only_and_errors_are_allowlisted`
- [tests/test_e0_review_round6.py](../../../../../../tests/test_e0_review_round6.py) — direct import
  - `test_l1_a_redirect_is_a_contract_failure_that_is_never_retried`
- [tests/test_e0_review_round8.py](../../../../../../tests/test_e0_review_round8.py) — direct import
- [tests/test_embedding_backfill.py](../../../../../../tests/test_embedding_backfill.py) — direct import
- [tests/test_embedding_compare.py](../../../../../../tests/test_embedding_compare.py) — direct import
- [tests/test_facet_identity_composition.py](../../../../../../tests/test_facet_identity_composition.py) — direct import
- [tests/test_family_proposals.py](../../../../../../tests/test_family_proposals.py) — direct import
  - `test_codex_estimate_falls_back_to_input_plus_output_tokens`
  - `test_explicit_revision_invalidates_alias_cache_but_reports_resolved_model`
- [tests/test_figure_cancel.py](../../../../../../tests/test_figure_cancel.py) — direct import
- [tests/test_figure_offers.py](../../../../../../tests/test_figure_offers.py) — direct import
- [tests/test_figure_rich_attempt_records.py](../../../../../../tests/test_figure_rich_attempt_records.py) — direct import
  - `test_attempts_record_the_model_each_receipt_resolved`
- [tests/test_figure_rich_job.py](../../../../../../tests/test_figure_rich_job.py) — direct import
  - `test_the_rich_job_continues_the_press_trace`
- [tests/test_figure_rich_rereview_fixes.py](../../../../../../tests/test_figure_rich_rereview_fixes.py) — direct import
  - `test_a_different_kind_hashes_apart_from_the_ordinary_correction`
- [tests/test_figures_prefetch_review_fixes.py](../../../../../../tests/test_figures_prefetch_review_fixes.py) — direct import
  - `test_f16_a_prebuilds_rich_request_rechecks_the_switch_after_waiting_for_foreground_work`
- [tests/test_figures_rw5b_fix_round2.py](../../../../../../tests/test_figures_rw5b_fix_round2.py) — direct import
  - `test_the_tutors_explorable_rows_hash_the_input_not_the_verdict`
- [tests/test_figures_scope_redesign.py](../../../../../../tests/test_figures_scope_redesign.py) — direct import
- [tests/test_figures_show_me.py](../../../../../../tests/test_figures_show_me.py) — direct import
  - `test_an_rw5ab_request_hashes_and_prompts_exactly_as_before`
- [tests/test_figures_show_me_codex_review.py](../../../../../../tests/test_figures_show_me_codex_review.py) — direct import
- [tests/test_first_questions_arrive.py](../../../../../../tests/test_first_questions_arrive.py) — direct import
  - `test_the_ceiling_at_its_default_leaves_every_whole_config_hash_as_it_was`
  - `test_the_plan_route_request_is_byte_identical_under_a_ceiling`
  - `test_the_plan_route_states_the_working_size_and_a_chat_route_is_capped_at_the_ceiling`
- [tests/test_followup_codex_review.py](../../../../../../tests/test_followup_codex_review.py) — direct import
  - `test_f1_an_in_flight_generation_reserves_against_the_next`
- [tests/test_generated_content_contracts.py](../../../../../../tests/test_generated_content_contracts.py) — direct import
  - `test_enclosing_physical_gate_still_refuses_cancelled_correction`
- [tests/test_glm_ocr.py](../../../../../../tests/test_glm_ocr.py) — direct import
  - `test_429_and_5xx_retry_with_their_own_admission_and_receipt`
  - `test_missing_usage_is_charged_at_the_labelled_estimate`
  - `test_q4_the_recorded_arxiv_answer_reads_cleanly`
  - `test_receipts_carry_usage_and_cost_and_never_the_key_or_file`
  - `test_spend_refusals_send_nothing_and_no_ok_sends_nothing`
  - `test_the_daily_gate_prices_glm_receipts_and_local_runs_cost_nothing`
  - `test_the_local_backend_renders_pdf_pages_for_a_real_http_server`
- [tests/test_held_grade_composition.py](../../../../../../tests/test_held_grade_composition.py) — direct import
  - `test_the_hardcase_harness_retries_a_truncated_grade_once_at_double`
- [tests/test_ingestion_checkpoints.py](../../../../../../tests/test_ingestion_checkpoints.py) — direct import
  - `test_retry_policy_records_each_failed_request_with_unknown_usage`
  - `test_truncation_or_exhausted_repair_budget_records_usage_without_repaying`
- [tests/test_interaction_signals.py](../../../../../../tests/test_interaction_signals.py) — direct import
  - `test_hidden_physical_retry_blocked_before_network`
- [tests/test_inventory_output_allowance.py](../../../../../../tests/test_inventory_output_allowance.py) — direct import
- [tests/test_judge_routes.py](../../../../../../tests/test_judge_routes.py) — direct import
  - `test_call_labels_reach_the_start_event_and_refuse_unknown_labels`
  - `test_receipts_store_labels_and_unlabelled_calls_work_below_175`
- [tests/test_knowledge_map_text_neighbors.py](../../../../../../tests/test_knowledge_map_text_neighbors.py) — direct import
  - `test_render_never_calls_a_model_or_writes`
- [tests/test_label_roles_cli.py](../../../../../../tests/test_label_roles_cli.py) — direct import
- [tests/test_lesson_steps_ls4.py](../../../../../../tests/test_lesson_steps_ls4.py) — direct import
- [tests/test_lesson_steps_ls4_faults.py](../../../../../../tests/test_lesson_steps_ls4_faults.py) — direct import
- [tests/test_model_call_receipt_owners.py](../../../../../../tests/test_model_call_receipt_owners.py) — direct import
  - `test_a_database_below_the_receipt_schema_lets_the_model_call_run_unrecorded`
- [tests/test_model_usage_report.py](../../../../../../tests/test_model_usage_report.py) — direct import
  - `test_runs_are_compared_with_the_budgets_recorded_on_their_receipts`
- [tests/test_model_work_checkpoints.py](../../../../../../tests/test_model_work_checkpoints.py) — direct import
  - `test_a_checked_call_reuses_a_saved_answer_that_holds_and_pays_nothing`
  - `test_a_checkpoint_under_its_own_key_reads_its_own_shape`
  - `test_a_failed_call_saves_nothing`
  - `test_a_fresh_answer_another_run_saved_meanwhile_survives_the_discard_of_a_stale_one`
  - `test_a_fresh_answer_is_saved_with_its_usage_before_it_is_returned`
  - `test_a_rejected_answer_is_never_saved_and_the_correction_is_kept_under_the_original_key`
  - `test_a_saved_answer_is_read_back_and_nothing_is_paid`
  - `test_a_saved_answer_that_fails_the_contract_is_discarded_by_its_exact_value_and_paid_once`
  - `test_a_saved_answer_that_no_longer_reads_is_discarded_and_paid_once`
  - `test_the_request_key_is_what_is_sent_and_nothing_left_unset`
- [tests/test_notes_as_learner_text.py](../../../../../../tests/test_notes_as_learner_text.py) — direct import
- [tests/test_openai_chat_client.py](../../../../../../tests/test_openai_chat_client.py) — direct import
  - `test_failed_receipt_finish_keeps_the_paid_response`
  - `test_observer_control_exceptions_propagate_unchanged`
- [tests/test_openai_embedding_client.py](../../../../../../tests/test_openai_embedding_client.py) — direct import
  - `test_batched_openrouter_request_mrl_order_and_receipt`
  - `test_gemini_embedding_2_embeds_page_images_through_openrouter_multimodal_input`
  - `test_invalid_paid_response_still_records_usage`
  - `test_receipt_admission_failure_prevents_request`
- [tests/test_output_budget.py](../../../../../../tests/test_output_budget.py) — direct import
  - `test_a_profile_maximum_is_never_exceeded_by_the_retry`
  - `test_a_route_effort_reaches_openrouter_as_reasoning_effort`
  - `test_a_second_truncation_fails_and_is_never_accepted`
  - `test_an_admitting_caller_lets_the_transport_retry_a_truncation_at_double`
  - `test_an_owner_set_budget_is_never_exceeded_and_its_truncation_is_logged`
  - `test_inside_a_caller_budget_the_transport_leaves_the_retry_to_the_caller`
  - `test_the_route_effort_wins_over_a_profile_that_disables_thinking`
- [tests/test_paid_result_recovery.py](../../../../../../tests/test_paid_result_recovery.py) — direct import
  - `test_a_retry_under_another_reasoning_effort_pays_once_more_and_supersedes_the_kept_grade`
- [tests/test_part_read_first_set.py](../../../../../../tests/test_part_read_first_set.py) — direct import
- [tests/test_path_contracts.py](../../../../../../tests/test_path_contracts.py) — direct import
  - `test_valid_first_and_correction_are_charged_under_original_key`
- [tests/test_pf_verify_extraction_parity.py](../../../../../../tests/test_pf_verify_extraction_parity.py) — direct import
- [tests/test_plan_first_transport.py](../../../../../../tests/test_plan_first_transport.py) — direct import
  - `test_admission_equals_wire_and_every_body_keeps_the_grammar`
- [tests/test_practice_index_paid.py](../../../../../../tests/test_practice_index_paid.py) — direct import
- [tests/test_probability_prep.py](../../../../../../tests/test_probability_prep.py) — direct import
- [tests/test_project_cli.py](../../../../../../tests/test_project_cli.py) — direct import
- [tests/test_provenance.py](../../../../../../tests/test_provenance.py) — direct import
  - `test_a_model_calls_receipt_carries_the_trace_it_started_under`
- [tests/test_reader_ink_glm_ocr.py](../../../../../../tests/test_reader_ink_glm_ocr.py) — direct import
  - `test_one_admission_and_receipt_at_ingests_price_and_a_retry_spends_nothing`
- [tests/test_reader_passage_check.py](../../../../../../tests/test_reader_passage_check.py) — direct import
  - `test_a_metered_check_is_one_admitted_physical_request_held_to_its_output_allowance`
- [tests/test_reader_rd3_fix_backend.py](../../../../../../tests/test_reader_rd3_fix_backend.py) — direct import
  - `test_a_receipt_a_nested_recorder_owns_still_names_the_job`
- [tests/test_recurrence_benchmarks.py](../../../../../../tests/test_recurrence_benchmarks.py) — direct import
  - `test_b1_ignores_cache_rows_without_a_writer`
- [tests/test_refusal_records.py](../../../../../../tests/test_refusal_records.py) — direct import
- [tests/test_retired_config_identities.py](../../../../../../tests/test_retired_config_identities.py) — direct import
  - `test_a_config_setting_the_removed_switches_keeps_every_identity`
  - `test_a_config_setting_the_retired_figure_switches_keeps_every_identity`
  - `test_a_config_setting_todays_removed_switches_keeps_every_identity`
  - `test_an_embedding_compare_report_is_named_as_before_arc_c`
  - `test_the_config_identity_reproduces_both_recorded_digests`
  - `test_the_pre_arc_c_shape_reproduces_the_recorded_default_digest`
- [tests/test_reveal_verdict_knowledge.py](../../../../../../tests/test_reveal_verdict_knowledge.py) — direct import
  - `test_other_callers_still_send_when_a_receipt_cannot_be_stored`
- [tests/test_router_r2b_serving.py](../../../../../../tests/test_router_r2b_serving.py) — direct import
  - `test_the_daily_guard_counts_todays_router_receipts`
- [tests/test_rw1a_composition.py](../../../../../../tests/test_rw1a_composition.py) — direct import
- [tests/test_rw5c_source_check.py](../../../../../../tests/test_rw5c_source_check.py) — direct import
- [tests/test_section_question_parts.py](../../../../../../tests/test_section_question_parts.py) — direct import
  - `test_section_jobs_from_before_topic_work_keep_their_keys_and_proposals_and_own_their_topics`
- [tests/test_sidecar_close_cancels_jobs.py](../../../../../../tests/test_sidecar_close_cancels_jobs.py) — direct import
  - `test_a_closed_contexts_job_has_its_next_physical_request_refused`
- [tests/test_sidecar_contract.py](../../../../../../tests/test_sidecar_contract.py) — direct import
  - `test_model_call_receipts_are_owned_by_the_normalized_submission_key`
- [tests/test_source_append.py](../../../../../../tests/test_source_append.py) — direct import
  - `test_the_append_call_runs_under_its_output_limit`
- [tests/test_source_service_spend_accounting.py](../../../../../../tests/test_source_service_spend_accounting.py) — direct import
  - `test_a_finished_request_counts_its_reported_cost_once`
  - `test_a_released_reservation_cannot_start_its_request`
  - `test_a_request_settled_without_its_cost_counts_a_lower_reported_cost`
  - `test_a_request_settled_without_its_reported_cost_counts_its_receipt`
- [tests/test_source_service_spend_envelopes.py](../../../../../../tests/test_source_service_spend_envelopes.py) — direct import
  - `test_a_settled_request_is_counted_once_not_by_its_receipt_and_its_reservation`
- [tests/test_sources_merge_composition.py](../../../../../../tests/test_sources_merge_composition.py) — direct import
  - `test_authoring_runs_at_the_policy_budget_and_retries_a_truncation_once_at_double`
- [tests/test_spend_controls.py](../../../../../../tests/test_spend_controls.py) — direct import
  - `test_declared_caps_persist_on_real_receipt_for_success_and_failure`
  - `test_dry_run_is_nonmutating_and_does_not_emit_model_receipts`
- [tests/test_structured_contracts.py](../../../../../../tests/test_structured_contracts.py) — direct import
  - `test_a_crash_before_the_checkpoint_save_recovers_the_correction_from_its_receipt_under_the_original_key`
  - `test_a_rejected_answer_finishes_its_operation_receipt_as_failed_and_the_correction_names_its_original`
  - `test_no_ambient_authorization_sends_no_recovery`
  - `test_without_a_contract_an_operation_and_its_receipt_are_as_before`
- [tests/test_stuck_prompt.py](../../../../../../tests/test_stuck_prompt.py) — direct import
- [tests/test_summary_contracts.py](../../../../../../tests/test_summary_contracts.py) — direct import
  - `test_correction_reservation_includes_the_suffix`
  - `test_daily_budget_refuses_correction_before_physical_send`
- [tests/test_synthesis_answer_reuse.py](../../../../../../tests/test_synthesis_answer_reuse.py) — direct import
  - `test_a_checkpoint_discard_keeps_an_answer_saved_after_the_one_judged`
- [tests/test_synthesis_tail_golden.py](../../../../../../tests/test_synthesis_tail_golden.py) — direct import
- [tests/test_t6_followup_composition.py](../../../../../../tests/test_t6_followup_composition.py) — direct import
  - `test_the_seed_unit_is_admitted_at_the_policy_budget`
- [tests/test_teacher_structured_contracts.py](../../../../../../tests/test_teacher_structured_contracts.py) — direct import
  - `test_all_eight_turn_variants_check_inside_receipt`
  - `test_two_failed_turns_leave_the_existing_third_slot`
- [tests/test_teacher_te5_compaction.py](../../../../../../tests/test_teacher_te5_compaction.py) — direct import
  - `test_a_correction_receipt_records_its_own_prompt_estimate`
  - `test_a_long_current_reply_after_short_nested_sends_is_forecast`
  - `test_an_accepted_topic_survives_compaction`
  - `test_compacted_correction_records_one_boundary`
- [tests/test_teacher_te6_job_handoffs.py](../../../../../../tests/test_teacher_te6_job_handoffs.py) — direct import
- [tests/test_tier1_decider.py](../../../../../../tests/test_tier1_decider.py) — direct import
  - `test_contamination_one_routes_switch_restores_its_old_checkpoints_budget_check_and_ledger`
  - `test_decider_receipt_and_spend_ignore_llm_output_budget`
- [tests/test_ux_phase1_review_fixes.py](../../../../../../tests/test_ux_phase1_review_fixes.py) — direct import
  - `test_f2_rereview_a_transport_retry_is_refused_when_the_failed_attempt_used_the_room`
  - `test_f2_rereview_append_reconciliation_calls_are_admitted_one_by_one`
  - `test_f2_rereview_every_physical_attempt_is_admitted_retries_and_repairs_included`
  - `test_request_gate_counts_another_operations_receipt_after_job_admission`
- [tests/text_gap_fakes.py](../../../../../../tests/text_gap_fakes.py) — direct import
- [tests/workbench_help_fakes.py](../../../../../../tests/workbench_help_fakes.py) — direct import

## Modification guidance

- Change provider-neutral transport/routing policy here; do not move feature prompts or feature result models into the shared AI layer.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/ai/execution.py](../../../../../../src/learnloop/ai/execution.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
