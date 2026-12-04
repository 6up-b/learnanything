---
title: "learnloop.content.proposals.proposals"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/content/proposals/proposals.py"
source_paths:
  - "src/learnloop/content/proposals/proposals.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.content.proposals"
layer: "domain"
concepts:
  - "Learning System"
  - "AI Architecture"
workflows:
  - "Import Canonical Sources"
  - "Build a Study Map"
aliases:
  - "learnloop.content.proposals.proposals module"
  - "src/learnloop/content/proposals/proposals.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-content-proposals"
---

# `learnloop.content.proposals.proposals`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/content/proposals/_package|learnloop.content.proposals]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

This module keeps proposals behavior inside its owning package, [[Reference/Modules/learnloop/content/proposals/_package|learnloop.content.proposals]]. Its public surface centers on `request_authoring_proposal`, `AuthoringRequestRefused`, `context_sources`, `dispatch_authoring_request`, `list_proposals`, `build_authoring_context`, `authoring_context_stats`, `authoring_context_hash` and 21 more public symbols.

The authoritative system-level explanation remains in [[Learning System]], [[AI Architecture]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/content/proposals/proposals.py](../../../../../../../src/learnloop/content/proposals/proposals.py) |
| Source lines | 2730 |
| Owning package | [[Reference/Modules/learnloop/content/proposals/_package|learnloop.content.proposals]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `request_authoring_proposal(client: AIProviderClient, context: AuthoringContext) -> AuthoringProposal` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 64) — Run the feature-owned authoring operation on a structured provider.
- `class AuthoringRequestRefused(ValueError)` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 81) — A guarded authoring request was refused before it was sent (adaptive difficulty's A8 revalidation): a refusal, never an ordinary provider or repair failure.
- `context_sources(context: AuthoringContext) -> list[dict[str, str | None]]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 93) — The source identities an authoring context quotes (fix rounds 11-12, F34/F40): each source ref's extraction and spans (``{"kind": "span", ...}``; the whole extraction when it names no span) and each note it includes (``{"kind": "note", "note_id": ...}``: a canonical note is a so…
- `dispatch_authoring_request(client: AIProviderClient, context: AuthoringContext, *, request_guard: Callable[..., None] | None=None, commissioned: bool=False, checkpoints: Repository | None=None, checkpoint_attempt: str | None=None, screen_response: Callable[[AuthoringProposal], AuthoringProposal] | None=None) -> AuthoringProposal` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 133) — The one place an authoring request is sent (fix round 10, R5): the first request and every repair.
- `list_proposals(root: Path) -> list[dict]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 164)
- `build_authoring_context(vault: LoadedVault, *, subjects: list[str] | None=None, note_ids: list[str] | None=None, source_refs: list[dict] | None=None, instructions: str | None=None, focus_concepts: list[str] | None=None, focus_facets: list[str] | None=None, note_filter: Callable[[str], bool] | None=None, held: Collection[str]=frozenset()) -> AuthoringContext` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 178) — Assemble a deterministic authoring context from selected vault sources.
- `authoring_context_stats(context: AuthoringContext) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 318)
- `authoring_context_hash(context: AuthoringContext) -> str` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 358)
- `class DiagnosticTarget` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 377) — Relational review context for a diagnostic-authoring proposal (spec §5.3).
- `diagnostic_target_from_need(need: dict[str, Any]) -> DiagnosticTarget` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 396) — Build a :class:`DiagnosticTarget` from an intervention need row (spec §5.3).
- `diagnostic_review_errors(item: AuthoringProposalItem, context: DiagnosticTarget | None) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 425) — Hard §5.3 validation errors for a diagnostic-authoring item.
- `diagnostic_review_warnings(item: AuthoringProposalItem, context: DiagnosticTarget | None) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 455) — Soft §5.3 warnings: footprint exceeds implicated set / hits demonstrated facets.
- `evaluate_review_policy(item: AuthoringProposalItem, vault: LoadedVault, *, source_refs: list[SourceRef] | None=None, context: DiagnosticTarget | None=None) -> str` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 472) — Resolve an item's effective review route under the auto-apply-low-risk policy.
- `generate_authoring_proposal(root: Path, codex_client: AIProviderClient, *, subjects: list[str] | None=None, note_ids: list[str] | None=None, source_refs: list[dict[str, Any]] | None=None, instructions: str | None=None, focus_concepts: list[str] | None=None, focus_facets: list[str] | None=None, model: str | None=None, codex_revision: str | None=None, merge_context_source_refs: bool=False, row_transform: Callable[[list[dict[str, Any]]], None] | None=None, prompt_version: str | None=None, clock: Clock | None=None, vault_view: Callable[[LoadedVault, Any], LoadedVault] | None=None, request_guard: Callable[..., None] | None=None, part_requests: list[dict[str, Any]] | None=None, checkpoint_scope: str | None=None, progress: Callable[[int, int], None] | None=None, part_status: Callable[[list[dict[str, Any]]], None] | None=None, part_scopes: list[str] | None=None, applied_patch_ids: Sequence[str]=(), note_filter: Callable[[str], bool] | None=None) -> str` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 532) — Run authoring generation through a AIProviderClient and persist the result.
- `reproduces_held_question(vault: LoadedVault, repository: Repository) -> Callable[[AuthoringProposalItem], bool]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 684) — Whether a generated practice item reproduces a question still held from the learner (an exam item, a delayed check published or sealed, other exam material): ``practice_leakage.held_question_screen``.
- `without_held_questions(proposal: AuthoringProposal, reproduces: Callable[[AuthoringProposalItem], bool]) -> AuthoringProposal` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 708) — ``proposal`` without the practice items that reproduce a held question, saying how many were left out.
- `held_question_batch_text(proposal: AuthoringProposal, reproduces: Callable[[AuthoringProposalItem], bool]) -> AuthoringProposal` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 729) — Mask batch prose before a paid answer is checkpointed; the item filter still counts the removed rows.
- `build_diagnostic_authoring_context(vault: LoadedVault, repository: Repository, need: dict[str, Any]) -> AuthoringContext` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 905) — Package ⟨belief, learner answer, grader evidence, source item⟩ for authoring (spec §5.1).
- `generate_diagnostic_proposal(root: Path, client: AIProviderClient, *, need_id: str, model: str | None=None, clock: Clock | None=None) -> str` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1056) — Author a discriminating diagnostic from a pending misconception need (spec §5/§6).
- `persist_authoring_proposal(root: Path, proposal: AuthoringProposal, *, provider: str='import', model: str | None=None, clock: Clock | None=None) -> str` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1210)
- `reject_items(root: Path, patch_id: str, item_ids: list[str] | None=None) -> int` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1281)
- `edit_proposal_item(root: Path, patch_id: str, item_id: str, edited_payload: dict[str, Any], *, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1443)
- `refresh_proposal_item_validation(root: Path, patch_id: str, item_id: str, *, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1485)
- `delete_proposal_item(root: Path, patch_id: str, item_id: str) -> bool` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1527) — Permanently remove a single proposal item from the inbox.
- `accept_items(root: Path, patch_id: str, item_ids: list[str] | None=None, *, clock: Clock | None=None) -> PatchApplyResult` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1551)
- `queue_accepted_diagnostic_followups(repository: Repository, *, patch_id: str | None=None) -> int` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1592) — Backfill queued follow-up actions for accepted diagnostic proposals.
- `reset_items(root: Path, patch_id: str, item_ids: list[str] | None=None, *, clock: Clock | None=None) -> int` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1669) — Undo a decision: send rejected-but-never-applied items back to ``pending``.
- `proposal_item_row(item: AuthoringProposalItem, now: str, *, vault: LoadedVault, proposal: AuthoringProposal, provider: str) -> dict` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1688)
- `auto_apply_rows(root: Path, patch_id: str, rows: list[dict[str, Any]]) -> None` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1881)

### Module constants

- `REFUSED_MESSAGE` ([src/learnloop/content/proposals/proposals.py](../../../../../../../src/learnloop/content/proposals/proposals.py), line 88)
- `UNSCREENED_MESSAGE` ([src/learnloop/content/proposals/proposals.py](../../../../../../../src/learnloop/content/proposals/proposals.py), line 90)
- `HELD_QUESTION_LEFT_OUT` ([src/learnloop/content/proposals/proposals.py](../../../../../../../src/learnloop/content/proposals/proposals.py), line 680)
- `_TEACH_BACK_PRACTICE_MODE` ([src/learnloop/content/proposals/proposals.py](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2178)
- `_RUBRIC_CRITERION_TIERS` ([src/learnloop/content/proposals/proposals.py](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2179)
- `_CRITERION_TARGET_ROLES` ([src/learnloop/content/proposals/proposals.py](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2183)

## Internal implementation anchors

- `_check_request(request_guard: Callable[..., None], context: AuthoringContext) -> None` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 115)
- `_authoring_checkpoint(repository: Repository, client: AIProviderClient, context: AuthoringContext) -> ModelCheckpoint[AuthoringProposal]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 123)
- `_excerpt(text: str, limit: int=280) -> str` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 173)
- `_vault_evidence_facet_unions(vault: LoadedVault) -> dict[str, list[str]]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 289) — Per-LO union of canonical evidence facet ids across blueprints and items.
- `_vault_surface_family_unions(vault: LoadedVault) -> dict[str, list[str]]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 310)
- `_diagnostic_payload_fatal_misconception_ids(payload: dict[str, Any]) -> set[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 414)
- `_has_id_collision(item: AuthoringProposalItem, vault: LoadedVault) -> bool` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 516)
- `_content_free_batch(proposal: AuthoringProposal, note: str) -> AuthoringProposal` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 720)
- `_prepare_authoring_part(root, codex_client, repository, context, proposal, agent_run_id, provider, now, merge_context_source_refs, row_transform, *, request_guard=None, checkpoints=None, applied_rows=None)` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 737)
- `_authoring_part_receipt(repository, key)` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 785)
- `_apply_authoring_parts(root, client, repository, contexts, parts, receipt_keys, agent_run_id, provider, now, merge_refs, judge, progress, part_status, clock, request_guard, applied_patch_ids=())` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 799)
- `_diagnostic_proposal_item_row(item: AuthoringProposalItem, now: str, *, vault: LoadedVault, proposal: AuthoringProposal, provider: str, context: DiagnosticTarget) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 974) — Persisted row for a diagnostic-authoring item: base validation + §5.3 checks.
- `_gate_target_record(payload: dict[str, Any], target: DiagnosticTarget, records_by_id: dict[str, MisconceptionRecord]) -> MisconceptionRecord | None` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1013) — The registry belief a generated item is gated against (its keyed fatal, else first).
- `_reopen_need_after_gate_failure(repository: Repository, *, need_id: str, patch_id: str, item_id: str | None, results: list[GateResult], need: dict[str, Any]) -> None` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1030) — Reopen the need with the sim estimates attached (spec §6 reopen).
- `_proposal_with_context_source_refs(proposal: AuthoringProposal, context_source_refs: list[dict[str, Any]]) -> AuthoringProposal` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1188)
- `_agent_provider_fields(client: AIProviderClient, *, model: str | None, provider_revision: str | None) -> dict[str, str | None]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1261)
- `_diagnostic_reopen_candidates(repository: Repository, patch_id: str, item_ids: list[str] | None) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1295)
- `_is_diagnostic_probe_item(item: dict[str, Any]) -> bool` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1310)
- `_normalize_diagnostic_probe_mode(vault: LoadedVault, repository: Repository, patch_id: str, diagnostic_items: list[dict[str, Any]], *, clock: Clock | None=None) -> None` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1327) — Stamp ``practice_mode: diagnostic_probe`` on accepted diagnostic items.
- `_reopen_diagnostic_needs_for_rejected_items(repository: Repository, patch_id: str, candidate_items: list[dict[str, Any]]) -> None` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1378)
- `_need_ids_for_diagnostic_item(item: dict[str, Any], queued_by_id: dict[str, dict[str, Any]], patch_id: str) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1419)
- `_queue_accepted_diagnostic_followups_for_patch(repository: Repository, patch_id: str, diagnostic_items: list[dict[str, Any]]) -> int` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1622)
- `_accepted_practice_item_id(item: dict[str, Any]) -> str | None` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1643)
- `_append_intervention_queued_action(repository: Repository, attempt_id: str, practice_item_id: str) -> bool` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1651)
- `_hold_required_method_to_rule(payload: dict[str, Any], item: AuthoringProposalItem, vault: LoadedVault) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1732) — Method-explicit items (owner rule 2026-10-13) on a generated practice item.
- `_repair_invalid_proposal_items(codex_client: AIProviderClient, context: AuthoringContext, proposal: AuthoringProposal, rows: list[dict[str, Any]], *, vault: LoadedVault, provider: str, now: str, request_guard: Callable[..., None] | None=None, checkpoints: Repository | None=None, reproduces: Callable[[AuthoringProposalItem], bool] | None=None) -> tuple[AuthoringProposal, list[dict[str, Any]]]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1789) — One-shot self-repair for items that failed deterministic validation.
- `_source_refs_for_item(source_refs: list[SourceRef], source_ref_ids: list[str]) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1888)
- `_provenance_for_refs(source_refs: list[dict[str, Any]], provider: str) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1897)
- `_backfill_practice_item_facet_weights(item: AuthoringProposalItem, vault: LoadedVault) -> None` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1906) — Derive only facet-weight links that are logically unambiguous.
- `_has_direct_grounding(source_refs: list[SourceRef], source_ref_ids: list[str]) -> bool` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1951)
- `_validation_errors(item: AuthoringProposalItem, vault: LoadedVault, source_refs: list[SourceRef], *, proposal: AuthoringProposal | None=None) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 1957)
- `_source_statement_edit_errors(vault: LoadedVault, payload: dict[str, Any], entity_id: Any) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2005) — An update that would rewrite a statement whose required method was decided on its wording (review F15; ``rewrites_decided_statement``).
- `_validation_warnings(item: AuthoringProposalItem, vault: LoadedVault, *, proposal: AuthoringProposal | None=None) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2015)
- `_instrument_gate_errors(payload: dict[str, Any], vault: LoadedVault, repository: Repository | None=None) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2032) — Report-only instrument-gate verdicts for the edit/refresh door.
- `_edited_payload_validation_errors(item: dict[str, Any], edited_payload: dict[str, Any], vault: LoadedVault, *, batch_source_refs: list[dict[str, Any]] | None=None, repository: Repository | None=None) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2061)
- `_payload_source_ref_validation_errors(payload: dict[str, Any], vault: LoadedVault, batch_source_refs: list[dict[str, Any]] | None) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2101)
- `_payload_source_ref_dicts(payload: dict[str, Any]) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2124)
- `_dedupe_preserve_order(values: list[str]) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2134)
- `_required_create_payload_errors(item_type: str, payload: dict[str, Any], vault: LoadedVault, proposal: AuthoringProposal | None) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2145)
- `_missing(value: Any) -> bool` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2186)
- `_attempt_type_validation_errors(payload: dict[str, Any]) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2190)
- `_practice_item_metadata_errors(payload: dict[str, Any], vault: LoadedVault, proposal: AuthoringProposal | None, *, generated: bool) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2197)
- `_teach_back_rubric_errors(payload: dict[str, Any], evidence_facets: list[str], criterion_facet_weights: dict[str, dict[str, float]]) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2272) — Structural checks for teach_back rubrics beyond the generic rubric rules.
- `_criterion_target_errors(criterion: dict[str, Any], *, criterion_ids: set[str], single_criterion: bool) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2310) — Structural checks on A1's authored criterion targets (Meas §3.A1).
- `_practice_item_rubric_errors(payload: dict[str, Any]) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2367)
- `_practice_item_metadata_warnings(payload: dict[str, Any], vault: LoadedVault, proposal: AuthoringProposal | None, *, generated: bool) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2429)
- `_generated_practice_reward_metadata_errors(payload: dict[str, Any], evidence_facets: list[str], vault: LoadedVault, proposal: AuthoringProposal | None) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2480)
- `_rubric_criterion_ids(payload: dict[str, Any], vault: LoadedVault, proposal: AuthoringProposal | None) -> set[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2515)
- `_rubric_fatal_error_ids(payload: dict[str, Any], vault: LoadedVault, proposal: AuthoringProposal | None) -> set[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2534)
- `_string_list(value: Any) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2553)
- `_float_map(value: Any) -> dict[str, float]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2559)
- `_nested_float_map(value: Any) -> dict[str, dict[str, float]]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2571)
- `_generated_practice_audit_error(item: AuthoringProposalItem) -> str | None` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2580)
- `_looks_source_linked_generated(item: AuthoringProposalItem) -> bool` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2595)
- `_available_concept_ids(vault: LoadedVault, proposal: AuthoringProposal | None) -> set[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2616)
- `_available_learning_object_ids(vault: LoadedVault, proposal: AuthoringProposal | None) -> set[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2632)
- `_concept_edge_validation_errors(payload: dict[str, Any], vault: LoadedVault, proposal: AuthoringProposal | None) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2644)
- `_default_edge_id(payload: dict[str, Any]) -> str | None` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2672)
- `_unresolved_source_ref_ids(vault: LoadedVault, source_refs: list[SourceRef], source_ref_ids: list[str]) -> list[str]` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2683)
- `_source_ref_resolves(vault: LoadedVault, source: SourceRef) -> bool` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2697)
- `_path_matches(source_path: str | None, note_path: str | None) -> bool` ([source](../../../../../../../src/learnloop/content/proposals/proposals.py), line 2729)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/cli/runtime|learnloop.cli.runtime]] — imports `accept_items`, `authoring_context_stats`, `build_authoring_context`, `edit_proposal_item`, `generate_authoring_proposal`, `list_proposals`, `persist_authoring_proposal`, `reject_items`
- [[Reference/Modules/learnloop/content/authoring/jobs|learnloop.content.authoring.jobs]] — imports `accept_items`; statically calls `accept_items`
- [[Reference/Modules/learnloop/content/authoring/practice_generation|learnloop.content.authoring.practice_generation]] — imports `generate_authoring_proposal`; statically calls `generate_authoring_proposal`
- [[Reference/Modules/learnloop/content/authoring/rung_variants|learnloop.content.authoring.rung_variants]] — imports `accept_items`, `generate_authoring_proposal`; statically calls `accept_items`, `generate_authoring_proposal`
- [[Reference/Modules/learnloop/content/pipeline/add_source|learnloop.content.pipeline.add_source]] — imports `reject_items`; statically calls `reject_items`
- [[Reference/Modules/learnloop/content/pipeline/source_ingestion|learnloop.content.pipeline.source_ingestion]] — imports `auto_apply_rows`, `proposal_item_row`, `reproduces_held_question`, `without_held_questions`; statically calls `auto_apply_rows`, `proposal_item_row`, `reproduces_held_question`, `without_held_questions`
- [[Reference/Modules/learnloop/curriculum/graph_edit_proposals|learnloop.curriculum.graph_edit_proposals]] — imports `auto_apply_rows`, `proposal_item_row`; statically calls `auto_apply_rows`, `proposal_item_row`
- [[Reference/Modules/learnloop/followup_run/jobs|learnloop.followup_run.jobs]] — imports `accept_items`; statically calls `accept_items`
- [[Reference/Modules/learnloop/tutor/promotions|learnloop.tutor.promotions]] — imports `generate_authoring_proposal`; statically calls `generate_authoring_proposal`
- [[Reference/Modules/learnloop_sidecar/handlers/feedback|learnloop_sidecar.handlers.feedback]] — imports `accept_items`; statically calls `accept_items`
- [[Reference/Modules/learnloop_sidecar/handlers/proposals|learnloop_sidecar.handlers.proposals]] — imports `accept_items`, `delete_proposal_item`, `edit_proposal_item`, `refresh_proposal_item_validation`, `reject_items`, `reset_items`; statically calls `accept_items`, `delete_proposal_item`, `edit_proposal_item`, `refresh_proposal_item_validation`, `reject_items`, `reset_items`
- [[Reference/Modules/learnloop_sidecar/handlers/queue|learnloop_sidecar.handlers.queue]] — imports `queue_accepted_diagnostic_followups`; statically calls `queue_accepted_diagnostic_followups`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/client|learnloop.ai.client]] — imports `AIProviderClient`
- [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]] — imports `AIInvalidOutput`, `CodexInterrupted`, `CodexTurnTimeout`, `CodexUnavailable`; calls `AIInvalidOutput`
- [[Reference/Modules/learnloop/ai/execution|learnloop.ai.execution]] — imports `ModelCheckpoint`, `checkpointed`, `model_settings`; calls `ModelCheckpoint`, `checkpointed`, `model_settings`
- [[Reference/Modules/learnloop/ai/runs|learnloop.ai.runs]] — imports `finish_agent_run`; calls `finish_agent_run`
- [[Reference/Modules/learnloop/ai/strict_schema|learnloop.ai.strict_schema]] — imports `strict_output_schema`; calls `strict_output_schema`
- [[Reference/Modules/learnloop/ai/transport|learnloop.ai.transport]] — imports `execute_structured_operation`; calls `execute_structured_operation`
- [[Reference/Modules/learnloop/ai/usage|learnloop.ai.usage]] — imports `consume_client_usage`; calls `consume_client_usage`
- [[Reference/Modules/learnloop/attempt_types|learnloop.attempt_types]] — imports `unsupported_attempt_types`; calls `unsupported_attempt_types`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/content/authoring/authoring_gates|learnloop.content.authoring.authoring_gates]] — imports `selected_response_reasons`; calls `selected_response_reasons`
- [[Reference/Modules/learnloop/content/authoring/persona_gate|learnloop.content.authoring.persona_gate]] — imports `GateDecision`, `PersonaGate`; calls `PersonaGate`
- [[Reference/Modules/learnloop/content/authoring/practice_leakage|learnloop.content.authoring.practice_leakage]] — imports `HeldQuestionsUnreadable`, `held_question_screen`; calls `held_question_screen`
- [[Reference/Modules/learnloop/content/proposals/ai_contracts|learnloop.content.proposals.ai_contracts]] — imports `AUTHORING_PROMPT_VERSION`, `AuthoringContext`, `AuthoringProposal`, `AuthoringProposalItem`, `DIAGNOSTIC_AUTHORING_PROMPT`, `DIAGNOSTIC_AUTHORING_PROMPT_VERSION`, `SourceRef`, `authoring_prompt`; calls `AuthoringContext`, `authoring_prompt`
- [[Reference/Modules/learnloop/content/proposals/create_ids|learnloop.content.proposals.create_ids]] — imports `reserve_vault_create_ids`; calls `reserve_vault_create_ids`
- [[Reference/Modules/learnloop/content/proposals/patches|learnloop.content.proposals.patches]] — imports `PatchApplyResult`, `apply_accepted_items`, `refuse_while_an_apply_is_outstanding`, `refuse_while_an_apply_names_items`, `reject_applied_items`; calls `apply_accepted_items`, `refuse_while_an_apply_is_outstanding`, `refuse_while_an_apply_names_items`, `reject_applied_items`
- [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]] — imports `held_item`, `held_items`; calls `held_item`, `held_items`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/db/stores/learner_model|learnloop.db.stores.learner_model]] — imports `MisconceptionRecord`
- [[Reference/Modules/learnloop/diagnosis/diagnostic_gate|learnloop.diagnosis.diagnostic_gate]] — imports `GateResult`, `run_discrimination_gate`; calls `run_discrimination_gate`
- [[Reference/Modules/learnloop/diagnosis/missing_vocabulary|learnloop.diagnosis.missing_vocabulary]] — imports `record_authoring_facet_abstention_notes`; calls `record_authoring_facet_abstention_notes`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`, `snake_case`; calls `new_ulid`, `snake_case`
- [[Reference/Modules/learnloop/ops/vault_lock|learnloop.ops.vault_lock]] — imports `vault_mutation_lock`; calls `vault_mutation_lock`
- [[Reference/Modules/learnloop/vault/loader|learnloop.vault.loader]] — imports `load_vault`; calls `load_vault`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `CAPABILITY_VOCABULARY`, `LoadedVault`, `learning_object_facet_union`; calls `learning_object_facet_union`
- [[Reference/Modules/learnloop/vault/paths|learnloop.vault.paths]] — imports `VaultPaths`; calls `VaultPaths`
- [[Reference/Modules/learnloop/vault/repository|learnloop.vault.repository]] — imports `vault_repository`; calls `vault_repository`
- [[Reference/Modules/learnloop/vault/required_method|learnloop.vault.required_method]] — imports `is_source_statement`, `learning_object_method_targets`, `method_targets`, `normalize_required_method`, `rewrites_decided_statement`, `same_statement`; calls `is_source_statement`, `learning_object_method_targets`, `method_targets`, `normalize_required_method`, `rewrites_decided_statement`, `same_statement`

### Platform and third-party dependencies

- Standard library: `__future__`, `dataclasses`, `hashlib`, `json`, `math`, `pathlib`, `typing`
- Third party: `pydantic`

## Larger workflow participation

Use this module in context through:

- [[Import Canonical Sources]]
- [[Build a Study Map]]

Static participation evidence comes from [[Reference/Modules/learnloop/cli/runtime|learnloop.cli.runtime]], [[Reference/Modules/learnloop/content/authoring/jobs|learnloop.content.authoring.jobs]], [[Reference/Modules/learnloop/content/authoring/practice_generation|learnloop.content.authoring.practice_generation]], [[Reference/Modules/learnloop/content/authoring/rung_variants|learnloop.content.authoring.rung_variants]], [[Reference/Modules/learnloop/content/pipeline/add_source|learnloop.content.pipeline.add_source]] and 7 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/ad23_contract_helpers.py](../../../../../../../tests/ad23_contract_helpers.py) — direct import
- [tests/identity_pins_helpers.py](../../../../../../../tests/identity_pins_helpers.py) — direct import
- [tests/test_ad23_contract.py](../../../../../../../tests/test_ad23_contract.py) — direct import
  - `test_a_commissioned_repair_after_protection_changed_mid_call_is_refused`
- [tests/test_agent_runs.py](../../../../../../../tests/test_agent_runs.py) — direct import
  - `test_generate_authoring_proposal_with_fake_client_has_lineage`
  - `test_persist_authoring_proposal_records_agent_run`
- [tests/test_apply_recovery.py](../../../../../../../tests/test_apply_recovery.py) — direct import
  - `test_an_undo_with_a_pending_intent_is_refused`
  - `test_deleting_a_pending_item_is_refused_while_an_apply_is_outstanding`
  - `test_editing_an_item_an_outstanding_intent_names_is_refused`
  - `test_rejecting_a_pending_item_is_refused_while_an_apply_is_outstanding`
- [tests/test_assessment_hold_authoring.py](../../../../../../../tests/test_assessment_hold_authoring.py) — direct import
  - `test_a_repair_that_returns_a_held_question_keeps_the_item_it_would_replace`
  - `test_an_imported_proposal_leaves_out_a_held_question`
  - `test_diagnostic_authoring_leaves_out_a_held_question_and_keeps_its_need_open`
  - `test_generic_authoring_leaves_out_a_returned_held_question`
- [tests/test_assessment_hold_readers.py](../../../../../../../tests/test_assessment_hold_readers.py) — direct import
  - `test_a_diagnostic_authoring_context_carries_no_held_source_item`
  - `test_an_authoring_request_lists_no_held_item_among_the_existing_ones`
- [tests/test_authoring_context.py](../../../../../../../tests/test_authoring_context.py) — direct import
  - `test_authoring_context_carries_focus_concepts_and_facets`
  - `test_authoring_context_filters_by_subject`
  - `test_authoring_context_includes_blueprint_facets_before_items_exist`
  - `test_authoring_context_includes_explicit_source_refs`
  - `test_authoring_context_is_deterministic_and_hashable`
  - `test_authoring_context_stats_report_request_size`
- [tests/test_authoring_contract.py](../../../../../../../tests/test_authoring_contract.py) — direct import
  - `test_misconception_answer_with_keyed_fatal_error_is_valid`
  - `test_misconception_answer_without_keyed_fatal_error_is_invalid`
  - `test_no_misconception_answer_owes_nothing`
  - `test_refresh_door_never_remediates`
  - `test_refresh_door_passes_the_remediated_payload`
  - `test_refresh_door_reports_the_same_errors_as_the_generation_door`
- [tests/test_authoring_create_ids.py](../../../../../../../tests/test_authoring_create_ids.py) — direct import
  - `test_checkpoint_replay_keeps_minted_ids_and_applies_nothing_twice`
  - `test_fresh_and_checkpointed_authoring_keep_the_same_minted_and_named_ids`
  - `test_named_recorded_answer_produces_byte_identical_rows`
  - `test_vault_collision_uses_first_free_suffix_and_checkpoint_keeps_it`
- [tests/test_cli_append_units.py](../../../../../../../tests/test_cli_append_units.py) — direct import
  - `test_a_wholly_rejected_append_leaves_its_units_new`
- [tests/test_cli_generate_practice.py](../../../../../../../tests/test_cli_generate_practice.py) — direct import
  - `test_accepting_diagnostic_proposal_queues_today_followup`
- [tests/test_conjunctive_instruments.py](../../../../../../../tests/test_conjunctive_instruments.py) — direct import
- [tests/test_diagnostic_generation.py](../../../../../../../tests/test_diagnostic_generation.py) — direct import
  - `test_generate_diagnostic_accepted_and_reviewed`
  - `test_generate_diagnostic_gate_failure_reopens_need`
- [tests/test_diagnostic_review_policy.py](../../../../../../../tests/test_diagnostic_review_policy.py) — direct import
  - `test_context_none_unchanged`
  - `test_hard_error_missing_consistent_answer`
  - `test_hard_error_no_keyed_fatal`
  - `test_hard_error_surface_family_matches_source`
  - `test_missing_context_is_hard_error`
  - `test_soft_warnings_footprint`
  - `test_valid_diagnostic_reviews`
- [tests/test_doctor.py](../../../../../../../tests/test_doctor.py) — direct import
  - `test_doctor_warns_on_duplicate_diagnostic_practice_proposals`
- [tests/test_e2e_codex_mock.py](../../../../../../../tests/test_e2e_codex_mock.py) — direct import
  - `test_codex_mocked_end_to_end`
- [tests/test_empty_first_build.py](../../../../../../../tests/test_empty_first_build.py) — direct import
  - `test_empty_topic_and_rejected_match_share_the_same_two_passes`
- [tests/test_exercise_authoring.py](../../../../../../../tests/test_exercise_authoring.py) — direct import
  - `test_missing_weights_are_not_uniformly_backfilled_and_smears_are_flagged`
- [tests/test_followup_generate_e2e.py](../../../../../../../tests/test_followup_generate_e2e.py) — direct import
  - `test_a_recorded_need_fills_textbook_first_without_a_click`
- [tests/test_held_authoring_regressions.py](../../../../../../../tests/test_held_authoring_regressions.py) — direct import
  - `test_a_filtered_batch_never_sends_its_rationale_to_the_repair_model`
  - `test_filtered_topic_replaces_summary_and_rationale_before_checkpointing`
  - `test_filtered_topic_retries_with_a_new_checkpoint_and_keeps_successful_parts`
  - `test_legacy_sealed_prompt_hash_still_drops_an_exact_duplicate`
  - `test_unrelated_numbers_and_distinct_operators_survive_import`
- [tests/test_ingest_runner.py](../../../../../../../tests/test_ingest_runner.py) — direct import
  - `test_goal_population_handler_generates_and_applies_practice`
- [tests/test_method_phrasing_report.py](../../../../../../../tests/test_method_phrasing_report.py) — direct import
  - `test_f3_a_repair_refuses_a_rubric_edited_before_acceptance`
  - `test_f3_an_accepted_repair_writes_no_proposal_only_key`
  - `test_f5_the_required_methods_own_criteria_are_never_ledgered_as_verdicts`
  - `test_repairs_are_pending_proposals_applied_only_on_accept`
- [tests/test_patch_applier.py](../../../../../../../tests/test_patch_applier.py) — direct import
  - `test_reject_accepted_concept_create_blocks_when_referenced`
  - `test_reject_accepted_concept_create_removes_concept`
  - `test_reject_proposal_item_does_not_mutate_yaml`
- [tests/test_proposal_persistence.py](../../../../../../../tests/test_proposal_persistence.py) — direct import
  - `test_accept_learning_object_create_adds_missing_concept_for_graph`
  - `test_ai_proposal_acceptance_records_ai_origin`
  - `test_auto_apply_batches_dependency_order_for_new_lo_and_practice_item`
  - `test_canonical_source_refs_flow_into_learning_object_provenance`
  - `test_create_payload_missing_required_fields_is_invalid`
  - `test_edit_proposal_item_updates_payload_and_refreshes_duplicate_validation`
  - `test_failed_repair_call_keeps_original_invalid_item`
  - `test_generate_persists_one_item_per_proposal_item`
  - `test_generated_item_local_criterion_may_honestly_omit_facets`
  - `test_generated_practice_missing_evidence_facets_is_invalid`
  - `test_generated_practice_missing_evidence_weights_is_not_smeared`
  - `test_generated_practice_missing_reward_metadata_is_invalid`
  - `test_generated_practice_rejects_unknown_metadata_keys`
  - `test_generated_practice_rubric_criterion_total_defines_grading_scale`
  - `test_generated_practice_single_facet_backfills_criterion_facet_weights`
  - `test_invalid_concept_edge_proposal_is_persisted_invalid`
  - `test_invalid_generated_item_gets_one_repair_round_trip`
  - `test_manual_practice_missing_evidence_weights_is_warning`
  - `test_practice_item_without_resolved_rubric_is_invalid_until_edited`
  - `test_registry_backed_vault_rejects_unknown_evidence_facet`
  - `test_reject_route_item_is_persisted_invalid_and_not_applied`
  - `test_source_grounded_auto_apply_accepts_low_risk_create`
  - `test_source_linked_generated_practice_missing_audit_is_invalid`
  - `test_source_linked_generated_practice_with_passed_audit_auto_applies`
  - `test_timed_out_repair_fails_without_persisting_first_pass`
  - `test_unresolved_source_ref_is_persisted_invalid`
  - `test_update_learning_object_proposal_preserves_existing_required_fields`
  - `test_update_practice_item_proposal_preserves_existing_learning_object`
  - `test_valid_proposal_skips_repair_round_trip`
- [tests/test_proposal_review_policy.py](../../../../../../../tests/test_proposal_review_policy.py) — direct import
  - `test_concept_changes_are_not_auto_applied`
  - `test_generated_practice_item_failed_audit_requires_review`
  - `test_generated_practice_item_missing_audit_requires_review`
  - `test_generated_practice_item_passed_audit_can_auto_apply`
  - `test_id_collision_requires_review`
  - `test_low_risk_create_can_auto_apply`
  - `test_manual_context_auto_apply_route_still_requires_review`
  - `test_missing_source_refs_requires_review`
  - `test_modification_requires_review`
  - `test_reject_route_stays_reject`
  - `test_source_grounded_existing_concept_edge_can_auto_apply`
- [tests/test_required_method_authority.py](../../../../../../../tests/test_required_method_authority.py) — direct import
  - `test_a_generated_proposal_never_changes_a_source_items_field`
  - `test_the_owner_override_on_a_generated_item_changes_only_the_field`
  - `test_the_owner_overrides_a_source_decision_and_clears_it_through_proposals`
- [tests/test_required_method_items.py](../../../../../../../tests/test_required_method_items.py) — direct import
  - `test_an_authoring_proposal_keeps_a_required_method_only_on_a_method_target`
  - `test_the_authoring_context_names_method_targets_only_where_they_are`
- [tests/test_required_method_reopened.py](../../../../../../../tests/test_required_method_reopened.py) — direct import
  - `test_f15_a_generated_items_new_prompt_is_stored_as_generated`
  - `test_f15_a_generated_update_renaming_the_method_changes_only_the_field`
  - `test_f15_a_generated_update_that_rewrites_a_judged_source_statement_is_refused`
  - `test_f15_a_whitespace_only_restatement_keeps_the_verbatim_statement_and_applies`
  - `test_f15_an_owner_edit_of_a_pending_update_cannot_rewrite_the_statement_either`
  - `test_f16_a_generated_items_override_is_ledgered_and_the_write_is_idempotent`
  - `test_f16_a_generated_update_is_no_owner_verdict`
  - `test_f16_an_accepted_override_appends_the_owners_verdict_superseding_the_judgment`
- [tests/test_required_method_round3.py](../../../../../../../tests/test_required_method_round3.py) — direct import
  - `test_f14_a_generated_update_quoting_the_sentence_is_stored_verbatim_and_the_block_rendered`
  - `test_f21_clearing_or_renaming_never_edits_the_statement`
- [tests/test_required_method_round3_review.py](../../../../../../../tests/test_required_method_round3_review.py) — direct import
- [tests/test_rerun_proposals.py](../../../../../../../tests/test_rerun_proposals.py) — direct import
  - `test_a_bootstrap_whose_proposal_was_wholly_rejected_pays_for_a_fresh_one`
  - `test_a_partly_rejected_proposal_is_returned_with_its_rejections_kept`
  - `test_a_repaired_candidate_equal_to_a_rejected_proposal_is_refused`
  - `test_an_append_whose_proposal_was_wholly_rejected_pays_for_a_fresh_one`
- [tests/test_section_question_parts.py](../../../../../../../tests/test_section_question_parts.py) — direct import
  - `test_a_crash_after_a_topics_apply_resumes_its_proposal_and_asks_nothing_twice`
  - `test_crash_after_apply_reuses_the_same_proposal_and_applies_nothing_twice`
  - `test_later_rebuild_reuses_the_finished_section`
  - `test_repair_answer_is_saved_before_downstream_failure`
- [tests/test_show.py](../../../../../../../tests/test_show.py) — direct import
  - `test_show_inspects_every_deterministic_id`
- [tests/test_source_ingestion.py](../../../../../../../tests/test_source_ingestion.py) — direct import
  - `test_composite_note_id_locator_source_ref_resolves`
  - `test_regrounded_update_clears_active_source_span_events`
  - `test_reject_auto_applied_ingest_items_deactivates_created_entities`
  - `test_section_level_source_ref_resolves_to_child_chunks`
  - `test_youtube_missing_source_ref_accepts_registered_note_timecoded_id`
  - `test_youtube_missing_source_ref_is_reconstructed_from_timecoded_id`
  - `test_youtube_missing_source_ref_without_timecoded_id_stays_invalid`
  - `test_youtube_time_range_source_refs_can_span_caption_cues`
- [tests/test_structured_transport_parity.py](../../../../../../../tests/test_structured_transport_parity.py) — direct import
- [tests/test_synthesis_tail_golden.py](../../../../../../../tests/test_synthesis_tail_golden.py) — direct import
  - `test_append_rejected_match_then_a_gate_failure_with_another_run_saving`
  - `test_append_rerun_after_a_wholly_rejected_proposal`
  - `test_bootstrap_rerun_after_a_wholly_rejected_proposal`
- [tests/test_teach_back_generation.py](../../../../../../../tests/test_teach_back_generation.py) — direct import
  - `test_rubric_errors_reject_bad_tier_value`
  - `test_teach_back_item_missing_core_criterion_for_facet_is_invalid`
  - `test_teach_back_item_with_unmapped_criterion_is_invalid`
  - `test_teach_back_item_without_rubric_is_invalid_despite_default_rubrics`
  - `test_well_formed_teach_back_item_is_valid`
- [tests/test_tutor_promotion_service.py](../../../../../../../tests/test_tutor_promotion_service.py) — direct import
  - `test_accepting_reviewed_promotion_makes_original_request_schedulable`
  - `test_rejecting_and_resetting_review_updates_promotion_request_state`
- [tests/test_ux_phase2_error_type_proposals.py](../../../../../../../tests/test_ux_phase2_error_type_proposals.py) — direct import

## Modification guidance

- Change proposals policy here when content owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/content/proposals/proposals.py](../../../../../../../src/learnloop/content/proposals/proposals.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
