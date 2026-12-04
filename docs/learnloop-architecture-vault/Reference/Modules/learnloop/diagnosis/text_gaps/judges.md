---
title: "learnloop.diagnosis.text_gaps.judges"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/diagnosis/text_gaps/judges.py"
source_paths:
  - "src/learnloop/diagnosis/text_gaps/judges.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.diagnosis.text_gaps"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Process Model Output"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.diagnosis.text_gaps.judges module"
  - "src/learnloop/diagnosis/text_gaps/judges.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-diagnosis-text-gaps"
---

# `learnloop.diagnosis.text_gaps.judges`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/diagnosis/text_gaps/_package|learnloop.diagnosis.text_gaps]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.diagnosis.text_gaps.judges` exists within [[Reference/Modules/learnloop/diagnosis/text_gaps/_package|learnloop.diagnosis.text_gaps]] to own the behavior summarized by its module contract: Paid calls of the learner-text gap pipeline, each admitted before it is sent.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/diagnosis/text_gaps/judges.py](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py) |
| Source lines | 587 |
| Owning package | [[Reference/Modules/learnloop/diagnosis/text_gaps/_package|learnloop.diagnosis.text_gaps]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `caps_for(vault: LoadedVault) -> SpendCaps` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 90)
- `class TextBudget` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 99) — Route registration and admission over one :class:`ReviewSpend`.
  - `__init__(self, spend: ReviewSpend, *, owner_kind: str=MODEL_CALL_OWNER_KIND) -> None` (line 107; internal)
  - `for_command(cls, spend: ReviewSpend) -> 'TextBudget'` (line 112; public) — A command's budget shared by every text it reads (``learnloop gaps run``).
  - `for_text(cls, vault: LoadedVault, *, price_per_million: float | None=None, cancelled: Callable[[], bool] | None=None) -> 'TextBudget'` (line 118; public)
  - `register_llm(self, route: str, client: Any) -> None` (line 126; public)
  - `register_decider(self, client: Any) -> None` (line 130; public)
  - `register_embedding(self, client: Any) -> None` (line 141; public)
  - `request(self, route: str, purpose: str, *, input_tokens: int, output_tokens: int | None=None, retry: bool=False) -> Iterator[Any]` (line 149; public)
  - `receipts(self, repository: Repository, owner_id: str) -> Iterator[None]` (line 157; public)
- `class LLMPairExecutor` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 169) — One isolated structured call per pair on ``learner_gap_judge`` (judge ``llm``).
  - `__init__(self, budget: TextBudget, client: Any) -> None` (line 174; internal)
  - `__call__(self, prompt: str, result_model: type[SameOrDifferent], purpose: str) -> tuple[SameOrDifferent, str]` (line 181; internal)
- `decider_rationale(question_set: str, probabilities: Mapping[str, float]) -> str` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 193)
- `class DeciderPairExecutor` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 198) — The Decider on the same rendered pair (judge ``decider``).
  - `__init__(self, budget: TextBudget, client: Any) -> None` (line 203; internal)
  - `__call__(self, prompt: str, result_model: type[SameOrDifferent], purpose: str) -> tuple[SameOrDifferent, str]` (line 212; internal)
- `kind_state(text: LearnerText) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 226) — What the Decider reads for the kind: the learner's text and what it was about.
- `kind_input_hash(text: LearnerText) -> str` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 249)
- `log_reading(repository: Repository, text: LearnerText, reading: GapReading) -> str | None` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 267) — The context model's reading as a ``learner_gap_kind`` verdict (idempotent).
- `class DeciderKind` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 289)
  - `as_dict(self) -> dict[str, Any]` (line 297; public)
- `decider_kind(repository: Repository, budget: TextBudget, client: Any, text: LearnerText) -> DeciderKind` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 302) — The Decider's typed kind, appended to ``judgment_ledger`` (judge ``decider``).
- `reader_version(text: LearnerText) -> str` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 343) — The reader's prompt version for this text (RW1b's formative answers have their own task).
- `reader_prompt(text: LearnerText) -> str` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 353)
- `read_text(budget: TextBudget, client: Any, text: LearnerText) -> GapReading` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 364) — One isolated call naming the gap in a stuck answer; ``failed`` on refusal or error.
- `needed_context(vault: LoadedVault, item: Any, prerequisite_lo: Any) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 393)
- `needed_prompt(context: Mapping[str, Any]) -> str` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 403)
- `ask_needed(repository: Repository, budget: TextBudget, *, context: Mapping[str, Any], learning_object_id: str, practice_item_id: str, judge_client: Any | None, decider_client: Any | None) -> dict[str, dict[str, Any]]` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 409) — Both judges' "needed?" verdicts, each appended to the ledger.
- `draft_prompt(context: Mapping[str, Any]) -> str` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 481)
- `draft_prerequisite(budget: TextBudget, client: Any, context: Mapping[str, Any], *, captured_prompt: str | None=None) -> PrerequisiteDraft` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 487) — Draft inside the text's budget; failed drafts never reach creation.
- `prerequisite_draft_contract(*, owes_edge: bool) -> tuple[Predicate, ...]` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 529)
- `query_vector(repository: Repository, budget: TextBudget, embedder: Any, subject: Subject, *, field_name: str) -> np.ndarray | None` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 541) — The named gap's ``retrieval-query`` vector, stored once (a retry reuses it).

### Module constants

- `MODEL_CALL_OWNER_KIND` ([src/learnloop/diagnosis/text_gaps/judges.py](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 85)
- `PREREQUISITE_DRAFT_CONTRACT` ([src/learnloop/diagnosis/text_gaps/judges.py](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 521)

### Explicit exports

`__all__` declares:

- `DeciderKind`
- `DeciderPairExecutor`
- `LLMPairExecutor`
- `MODEL_CALL_OWNER_KIND`
- `TextBudget`
- `ask_needed`
- `caps_for`
- `decider_kind`
- `decider_rationale`
- `draft_prerequisite`
- `kind_state`
- `log_reading`
- `needed_context`
- `query_vector`
- `read_text`
- `reader_prompt`

## Internal implementation anchors

- `_probabilities(answer: Any) -> dict[str, float]` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 189)
- `_already_logged(connection: Any, *, task: str, left: tuple[str, str], judge: str, judge_model: str, prompt_version: str, input_hash: str, right: tuple[str, str] | None=None) -> str | None` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py), line 253)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/cli/gaps|learnloop.cli.gaps]] — imports `TextBudget`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/capture|learnloop.diagnosis.text_gaps.capture]] — imports `draft_prompt`, `reader_prompt`, `reader_version`; statically calls `draft_prompt`, `reader_prompt`, `reader_version`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/jobs|learnloop.diagnosis.text_gaps.jobs]] — imports `TextBudget`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/pipeline|learnloop.diagnosis.text_gaps.pipeline]] — imports `DeciderKind`, `DeciderPairExecutor`, `LLMPairExecutor`, `TextBudget`, `ask_needed`, `decider_kind`, `draft_prerequisite`, `log_reading`, `needed_context`, `query_vector`, `read_text`; statically calls `DeciderKind`, `ask_needed`, `decider_kind`, `draft_prerequisite`, `log_reading`, `needed_context`, `query_vector`, `read_text`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/tier1|learnloop.diagnosis.text_gaps.tier1]] — imports `DeciderKind`, `DeciderPairExecutor`, `LLMPairExecutor`, `TextBudget`, `ask_needed`, `decider_rationale`, `kind_input_hash`, `kind_state`, `log_reading`, `needed_prompt`, `read_text`; statically calls `DeciderKind`, `LLMPairExecutor`, `ask_needed`, `decider_rationale`, `kind_input_hash`, `kind_state`, `log_reading`, `needed_prompt`, `read_text`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/decisions|learnloop.ai.decisions]] — imports `ChoiceQuestion`; calls `ChoiceQuestion`
- [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]] — imports `AIInvalidOutput`; calls `AIInvalidOutput`
- [[Reference/Modules/learnloop/ai/execution|learnloop.ai.execution]] — imports `content_key`; calls `content_key`
- [[Reference/Modules/learnloop/ai/spend|learnloop.ai.spend]] — imports `SpendCaps`, `SpendLimitExceeded`; calls `SpendCaps`
- [[Reference/Modules/learnloop/ai/structured_contracts|learnloop.ai.structured_contracts]] — imports `LastAnswer`, `Predicate`, `RecoveryAllowance`, `checked_structured_call`, `last_answer_or`; calls `Predicate`, `RecoveryAllowance`, `checked_structured_call`, `last_answer_or`
- [[Reference/Modules/learnloop/ai/transport|learnloop.ai.transport]] — imports `execute_structured_operation`, `render_structured_prompt`; calls `execute_structured_operation`, `render_structured_prompt`
- [[Reference/Modules/learnloop/db/connection|learnloop.db.connection]] — imports `connect`; calls `connect`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/db/stores/embedding_vectors|learnloop.db.stores.embedding_vectors]] — imports `get_vector`, `put_vector`; calls `get_vector`, `put_vector`
- [[Reference/Modules/learnloop/db/stores/judgments|learnloop.db.stores.judgments]] — imports `append_judgment`; calls `append_judgment`
- [[Reference/Modules/learnloop/db/stores/learner_gaps|learnloop.db.stores.learner_gaps]] — imports `COMMAND_RECEIPT_OWNER`, `PIPELINE_RECEIPT_OWNER`
- [[Reference/Modules/learnloop/diagnosis/offline_review/spend|learnloop.diagnosis.offline_review.spend]] — imports `ReviewSpend`, `RouteInfo`; calls `ReviewSpend`, `RouteInfo`
- [[Reference/Modules/learnloop/diagnosis/recurrence/judging|learnloop.diagnosis.recurrence.judging]] — imports `estimate_tokens`, `producer_label`, `receipt_sink`; calls `estimate_tokens`, `producer_label`, `receipt_sink`
- [[Reference/Modules/learnloop/diagnosis/split/jobs|learnloop.diagnosis.split.jobs]] — imports `register_retrieval_route`; calls `register_retrieval_route`
- [[Reference/Modules/learnloop/diagnosis/split/retrieval|learnloop.diagnosis.split.retrieval]] — imports `QUERY_PREFIX`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/capture|learnloop.diagnosis.text_gaps.capture]] — imports `dispatch_requests`, `reader_request`; calls `dispatch_requests`, `reader_request`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/contract|learnloop.diagnosis.text_gaps.contract]] — imports `DECIDER_KIND_QUESTION_SET`, `DECIDER_NEEDED_QUESTION_SET`, `DECIDER_PAIR_QUESTION_SET`, `DECIDER_ROUTE`, `DRAFT_PROMPT_VERSION`, `DRAFT_PURPOSE`, `DRAFT_ROUTE`, `DRAFT_TASK`, `EMBEDDING_ROUTE`, `GapReading`, `JUDGE_ROUTE`, `KIND_QUESTION`, `KIND_TASK`, `LearnerText`, `NEEDED_PROMPT_VERSION`, `NEEDED_PURPOSE`, `NEEDED_QUESTION`, `NEEDED_TASK`, `NEEDED_TASK_TEXT`, `NeededVerdict`, `PAIR_OPTIONS`, `PAIR_QUESTION_INSTRUCTIONS`, `PrerequisiteDraft`, `READER_FORMATIVE_PROMPT_VERSION`, `READER_FORMATIVE_TASK`, `READER_NOTE_PROMPT_VERSION`, `READER_NOTE_TASK`, `READER_PROMPT_VERSION`, `READER_PURPOSE`, `READER_ROUTE`, `READER_TASK`; calls `GapReading`
- [[Reference/Modules/learnloop/matching/judge|learnloop.matching.judge]] — imports `SameOrDifferent`; calls `SameOrDifferent`
- [[Reference/Modules/learnloop/matching/kinds|learnloop.matching.kinds]] — imports `Subject`
- [[Reference/Modules/learnloop/tutor/ai_contracts|learnloop.tutor.ai_contracts]] — imports `LearnerGap`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `LoadedVault`
- [[Reference/Modules/learnloop/vault/required_method|learnloop.vault.required_method]] — imports `presented_prompt`; calls `presented_prompt`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `dataclasses`, `json`, `time`, `typing`
- Third party: `numpy`

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/cli/gaps|learnloop.cli.gaps]], [[Reference/Modules/learnloop/diagnosis/text_gaps/capture|learnloop.diagnosis.text_gaps.capture]], [[Reference/Modules/learnloop/diagnosis/text_gaps/jobs|learnloop.diagnosis.text_gaps.jobs]], [[Reference/Modules/learnloop/diagnosis/text_gaps/pipeline|learnloop.diagnosis.text_gaps.pipeline]], [[Reference/Modules/learnloop/diagnosis/text_gaps/tier1|learnloop.diagnosis.text_gaps.tier1]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/diagnosis_identity_helpers.py](../../../../../../../tests/diagnosis_identity_helpers.py) — direct import
- [tests/test_capture_tag_activation.py](../../../../../../../tests/test_capture_tag_activation.py) — direct import
  - `test_a_renamed_topic_s_original_title_quoted_in_the_learner_s_words_certifies_nothing`
- [tests/test_gap_reader_capture.py](../../../../../../../tests/test_gap_reader_capture.py) — direct import
  - `test_checkpointed_reading_reuses_capture_after_title_changes`
- [tests/test_generated_content_contracts.py](../../../../../../../tests/test_generated_content_contracts.py) — direct import
  - `test_a_twice_blank_prerequisite_ends_where_it_ended_before_the_contract`
  - `test_blank_prerequisite_is_corrected_before_creation`
  - `test_cancellation_before_reask_sends_nothing_more`
  - `test_prerequisite_retry_cap_refuses_second_request`
  - `test_prerequisite_without_asking_objective_does_not_owe_edge_prose`
  - `test_provider_schema_repairs_keep_their_own_rule_and_original_budget`
- [tests/test_learner_text_gaps_rereview.py](../../../../../../../tests/test_learner_text_gaps_rereview.py) — direct import
  - `test_rr_f3_a_failed_pair_backs_off_one_text_and_the_run_goes_on`
  - `test_rr_f5_a_commands_calls_do_not_count_toward_the_live_daily_cap`
  - `test_rr_f5_gaps_run_reads_on_a_command_budget`
- [tests/test_learner_text_gaps_review.py](../../../../../../../tests/test_learner_text_gaps_review.py) — direct import
  - `test_f12_the_seed_unit_is_admitted_on_a_metered_tutor_route`
  - `test_f2_a_refused_draft_is_deferred_not_logged_unmatched`
  - `test_f2_a_spend_stop_leaves_both_texts_queued_and_stops_the_run`
- [tests/test_legacy_capture_certification.py](../../../../../../../tests/test_legacy_capture_certification.py) — direct import
- [tests/test_notes_as_learner_text.py](../../../../../../../tests/test_notes_as_learner_text.py) — direct import
  - `test_c2b_a_note_and_an_ordinary_gap_share_the_gap_readers_route`
- [tests/test_reader_rd4_emission.py](../../../../../../../tests/test_reader_rd4_emission.py) — direct import
  - `test_the_pipeline_reads_it_as_the_learners_own_words_and_writes_a_pad_text_gap`
- [tests/test_required_method_round3_review.py](../../../../../../../tests/test_required_method_round3_review.py) — direct import
  - `test_f4_model_readers_and_review_exports_render_the_instruction`
- [tests/test_t6_followup_composition.py](../../../../../../../tests/test_t6_followup_composition.py) — direct import
  - `test_text_gap_routes_follow_the_vaults_output_budget_policy`
  - `test_the_seed_unit_is_admitted_at_the_policy_budget`
- [tests/test_tier1_decider.py](../../../../../../../tests/test_tier1_decider.py) — direct import
  - `test_text_gap_kind_is_reused_never_paid_for_twice`

## Modification guidance

- Change judges policy here when diagnosis owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/diagnosis/text_gaps/judges.py](../../../../../../../src/learnloop/diagnosis/text_gaps/judges.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
