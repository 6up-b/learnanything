---
title: "learnloop.db.stores.input_captures"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/db/stores/input_captures.py"
source_paths:
  - "src/learnloop/db/stores/input_captures.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.db.stores"
layer: "infrastructure"
concepts:
  - "State and Persistence"
  - "Architecture Overview"
workflows:
  - "Inspect Persistent State"
  - "Doctor Migrations and Recovery"
aliases:
  - "learnloop.db.stores.input_captures module"
  - "src/learnloop/db/stores/input_captures.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-db-stores"
---

# `learnloop.db.stores.input_captures`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.db.stores.input_captures` exists within [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] to own the behavior summarized by its module contract: Immutable context evidence.

The authoritative system-level explanation remains in [[State and Persistence]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/db/stores/input_captures.py](../../../../../../../src/learnloop/db/stores/input_captures.py) |
| Source lines | 464 |
| Owning package | [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `canonical(value: Any) -> str` ([source](../../../../../../../src/learnloop/db/stores/input_captures.py), line 24)
- `digest(value: str) -> str` ([source](../../../../../../../src/learnloop/db/stores/input_captures.py), line 28)
- `class Capture` ([source](../../../../../../../src/learnloop/db/stores/input_captures.py), line 33)
  - `build(cls, *, owner_kind: str, owner_id: str, owner_revision: str, purpose: str, basis: str, algorithm_version: str, builder_version: str, prompt_version: str, cutoff: Mapping[str, Any], fragments: list[dict[str, Any]], dependencies: Mapping[str, Any], record: WriteRecord, rendering: Mapping[str, Any]) -> Capture` (line 52; public)
  - `validate(self) -> None` (line 78; public)
  - `record(self) -> WriteRecord` (line 92; public)
  - `capture_bytes(self) -> int` (line 96; public)
- `get(connection: Any, capture_id: str) -> Capture | None` ([source](../../../../../../../src/learnloop/db/stores/input_captures.py), line 103)
- `require(connection: Any, capture_id: str) -> Capture` ([source](../../../../../../../src/learnloop/db/stores/input_captures.py), line 114)
- `insert(connection: Any, capture: Capture, *, recorded_at: str) -> str` ([source](../../../../../../../src/learnloop/db/stores/input_captures.py), line 121) — Caller owns the transaction, including its job ownership check.
- `resolve(connection: Any, capture_id: str, selection: list[str] | None=None) -> WriteRecord` ([source](../../../../../../../src/learnloop/db/stores/input_captures.py), line 140) — Resolve only frozen entries, never current content or grading heads.
- `resolve_references(connection: Any, capture_id: str | None, selection_json: str | None) -> WriteRecord` ([source](../../../../../../../src/learnloop/db/stores/input_captures.py), line 156)
- `legacy_for_write(connection: Any, row_id: str) -> Capture | None` ([source](../../../../../../../src/learnloop/db/stores/input_captures.py), line 174)
- `origin_selections(connection: Any, kind: str, record_id: str) -> list[dict[str, Any]] | None` ([source](../../../../../../../src/learnloop/db/stores/input_captures.py), line 182) — Every frozen record one text speaks through, as selections of whole captures: an at-tag row's own capture and selections, a historical row's activation capture (its labelled uncertainty with it).
- `validate_references(connection: Any) -> None` ([source](../../../../../../../src/learnloop/db/stores/input_captures.py), line 217) — Read-only rebuild/doctor guard: missing successor inputs require a live repair.
- `integrity_problems(connection: Any, *, at_tag: bool) -> list[str]` ([source](../../../../../../../src/learnloop/db/stores/input_captures.py), line 245) — What doctor reports and a rebuild warns of (read-only; nothing here reconstructs a capture): a capture reference that no longer resolves, and, at the tag, a mandatory producer's text recorded without its capture.
- `payload_report(capture: Capture, payload: str | None) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/input_captures.py), line 276) — Compare retained receipt bytes; absent/mismatched payloads stay missing.
- `packet_detail(connection: Any, capture_id: str) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/input_captures.py), line 285) — What an evidence packet (EP2) reads for one model input: this capture is its detail row, with no second record of the same input.
- `dependency_graph(connection: Any, original: WriteRecord) -> tuple[WriteRecord, dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/input_captures.py), line 318) — Expand legacy edges without replacing an unknown revision by today's head.
- `pinned_payloads(connection: Any, record: WriteRecord) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/input_captures.py), line 416) — Inventory retained immutable payloads using explicit pins, never a current head.

### Module constants

- `CAPTURE_VERSION` ([src/learnloop/db/stores/input_captures.py](../../../../../../../src/learnloop/db/stores/input_captures.py), line 19)
- `REFERENCE_VERSION` ([src/learnloop/db/stores/input_captures.py](../../../../../../../src/learnloop/db/stores/input_captures.py), line 20)
- `BASES` ([src/learnloop/db/stores/input_captures.py](../../../../../../../src/learnloop/db/stores/input_captures.py), line 21)
- `_COLUMNS` ([src/learnloop/db/stores/input_captures.py](../../../../../../../src/learnloop/db/stores/input_captures.py), line 100)
- `MANDATORY_WRITERS` ([src/learnloop/db/stores/input_captures.py](../../../../../../../src/learnloop/db/stores/input_captures.py), line 236)

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/ai/input_capture|learnloop.ai.input_capture]] — imports `Capture`, `canonical`, `dependency_graph`, `digest`, `insert`, `pinned_payloads`, `require`, `resolve`; statically calls `canonical`, `dependency_graph`, `digest`, `insert`, `pinned_payloads`, `require`, `resolve`
- [[Reference/Modules/learnloop/attempts/input_capture|learnloop.attempts.input_capture]] — imports `CaptureIntegrityError`, `canonical`, `digest`, `require`; statically calls `CaptureIntegrityError`, `canonical`, `digest`, `require`
- [[Reference/Modules/learnloop/attempts/paid_grades|learnloop.attempts.paid_grades]] — imports `CaptureIntegrityError`, `require`; statically calls `CaptureIntegrityError`, `require`
- [[Reference/Modules/learnloop/db/stores/legacy_captures|learnloop.db.stores.legacy_captures]] — imports `Capture`, `REFERENCE_VERSION`, `canonical`, `digest`, `insert`, `legacy_for_write`, `resolve_references`; statically calls `canonical`, `digest`, `insert`, `legacy_for_write`, `resolve_references`
- [[Reference/Modules/learnloop/db/stores/packets|learnloop.db.stores.packets]] — imports `packet_detail`; statically calls `packet_detail`
- [[Reference/Modules/learnloop/db/stores/write_provenance|learnloop.db.stores.write_provenance]] — imports `CaptureIntegrityError`, `REFERENCE_VERSION`, `canonical`, `legacy_for_write`, `origin_selections`, `resolve_references`; statically calls `canonical`, `legacy_for_write`, `origin_selections`, `resolve_references`
- [[Reference/Modules/learnloop/diagnosis/causal_attribution|learnloop.diagnosis.causal_attribution]] — imports `CaptureIntegrityError`; statically calls `CaptureIntegrityError`
- [[Reference/Modules/learnloop/diagnosis/copy_capture|learnloop.diagnosis.copy_capture]] — imports `canonical`, `digest`, `origin_selections`, `require`; statically calls `canonical`, `digest`, `origin_selections`, `require`
- [[Reference/Modules/learnloop/diagnosis/offline_review/runner|learnloop.diagnosis.offline_review.runner]] — imports `CaptureIntegrityError`, `get`; statically calls `CaptureIntegrityError`, `get`
- [[Reference/Modules/learnloop/diagnosis/split/capture|learnloop.diagnosis.split.capture]] — imports `CaptureIntegrityError`, `canonical`, `digest`, `get`, `require`, `resolve_references`; statically calls `CaptureIntegrityError`, `canonical`, `digest`, `get`, `require`, `resolve_references`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/actions|learnloop.diagnosis.text_gaps.actions]] — imports `require`; statically calls `require`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/capture|learnloop.diagnosis.text_gaps.capture]] — imports `CaptureIntegrityError`, `canonical`, `dependency_graph`, `digest`, `get`, `require`; statically calls `CaptureIntegrityError`, `canonical`, `dependency_graph`, `digest`, `get`, `require`
- [[Reference/Modules/learnloop/ops/doctor|learnloop.ops.doctor]] — imports `integrity_problems`; statically calls `integrity_problems`
- [[Reference/Modules/learnloop/substrate/rebuild_orchestrator|learnloop.substrate.rebuild_orchestrator]] — imports `integrity_problems`, `validate_references`; statically calls `integrity_problems`, `validate_references`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/db/stores/provenance_records|learnloop.db.stores.provenance_records]] — imports `CaptureIntegrityError`, `Inputs`, `WriteRecord`, `_decode`, `refuse_provenance_write_in_replay`; calls `CaptureIntegrityError`, `WriteRecord`, `_decode`, `refuse_provenance_write_in_replay`
- [[Reference/Modules/learnloop/db/writer_fence|learnloop.db.writer_fence]] — imports `require_current`; calls `require_current`

### Platform and third-party dependencies

- Standard library: `__future__`, `dataclasses`, `hashlib`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Inspect Persistent State]]
- [[Doctor Migrations and Recovery]]

Static participation evidence comes from [[Reference/Modules/learnloop/ai/input_capture|learnloop.ai.input_capture]], [[Reference/Modules/learnloop/attempts/input_capture|learnloop.attempts.input_capture]], [[Reference/Modules/learnloop/attempts/paid_grades|learnloop.attempts.paid_grades]], [[Reference/Modules/learnloop/db/stores/legacy_captures|learnloop.db.stores.legacy_captures]], [[Reference/Modules/learnloop/db/stores/packets|learnloop.db.stores.packets]] and 9 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/identity_pins_helpers.py](../../../../../../../tests/identity_pins_helpers.py) — direct import
- [tests/test_capture_copies.py](../../../../../../../tests/test_capture_copies.py) — direct import
  - `test_a_same_text_version_of_a_historical_cause_carries_the_activation_s_frozen_record`
  - `test_authored_correction_keeps_frozen_facet_inputs`
  - `test_hypothesis_materialization_keeps_original_captures`
  - `test_replay_refuses_previously_unseen_hypothesis_before_raw_writes`
  - `test_same_text_version_carries_frozen_reference_without_new_capture`
- [tests/test_capture_payload_states.py](../../../../../../../tests/test_capture_payload_states.py) — direct import
  - `test_a_live_diagnosis_s_packets_are_exact_exactly_where_a_receipt_kept_the_bytes`
  - `test_a_snapshot_export_reports_every_entry_missing`
  - `test_the_request_is_exact_only_where_a_receipt_kept_its_bytes`
- [tests/test_capture_tag_activation.py](../../../../../../../tests/test_capture_tag_activation.py) — direct import
  - `test_a_renamed_topic_s_original_title_quoted_in_the_learner_s_words_certifies_nothing`
  - `test_f2_and_f3_history_released_by_the_old_switch_is_withheld_after_the_upgrade`
  - `test_live_history_naming_authored_topics_is_frozen_incomplete_once_and_withheld_at_the_tag`
  - `test_the_head_fixture_upgraded_to_the_tag_rebuilds_deterministically_and_writes_no_raw_rows`
- [tests/test_capture_transport.py](../../../../../../../tests/test_capture_transport.py) — direct import
  - `test_physical_and_corrected_requests_freeze_before_send`
  - `test_physical_envelope_includes_instructions_outside_input`
- [tests/test_ep2_packet_manifests.py](../../../../../../../tests/test_ep2_packet_manifests.py) — direct import
- [tests/test_gap_drafter_capture.py](../../../../../../../tests/test_gap_drafter_capture.py) — direct import
  - `test_draft_capture_precedes_dispatch_and_is_reused_for_publication`
  - `test_stale_partial_draft_is_repaired_without_orphaning_files`
- [tests/test_gap_reader_capture.py](../../../../../../../tests/test_gap_reader_capture.py) — direct import
  - `test_candidate_and_gap_roll_back_together_but_keep_the_paid_reading_capture`
  - `test_checkpointed_reading_reuses_capture_after_title_changes`
  - `test_stale_checkpoint_is_reread_as_a_recorded_live_repair`
- [tests/test_grading_capture.py](../../../../../../../tests/test_grading_capture.py) — direct import
  - `test_blind_grade_capture_precedes_send_and_binds_epoch`
  - `test_grading_request_retains_authoritative_contract_payload`
  - `test_paid_grade_survives_interrupted_publication`
  - `test_regrade_binds_new_request_to_new_epoch`
- [tests/test_input_capture_context.py](../../../../../../../tests/test_input_capture_context.py) — direct import
  - `test_authoritative_contract_is_retained_alongside_rendered_item`
  - `test_no_dependency_limit_or_payload_truncation`
  - `test_non_answer_dependencies_retain_each_shown_revision`
  - `test_pinned_source_and_question_revisions_are_not_discarded`
  - `test_prior_read_needs_every_dependency_stamp`
  - `test_safe_name_and_non_ascii_bytes_are_preserved`
  - `test_shown_name_is_checked_even_if_another_fragment_folded_the_topic`
  - `test_source_inventory_keeps_missing_spans_visible`
- [tests/test_input_capture_rebuild.py](../../../../../../../tests/test_input_capture_rebuild.py) — direct import
  - `test_rebuild_reports_missing_capture_before_projection_writes`
- [tests/test_input_capture_store.py](../../../../../../../tests/test_input_capture_store.py) — direct import
  - `test_a_captured_grading_never_reopens_a_current_c4_head`
  - `test_both_keys_are_immutable_even_without_recursive_triggers`
  - `test_capture_and_delayed_output_refuse_a_stale_writer`
  - `test_capture_rolls_back_with_its_transaction`
  - `test_conflicting_identity_is_rejected`
  - `test_empty_selection_cannot_promote_an_incomplete_capture`
  - `test_identity_is_owner_scoped_and_time_independent`
  - `test_legacy_reconstruction_preserves_evidence_and_every_union_contribution`
  - `test_missing_capture_requires_live_repair`
  - `test_missing_or_unreadable_c4_is_incomplete`
  - `test_nested_legacy_c4_keeps_edges_and_never_invents_dependency_contracts`
  - `test_output_reference_fails_closed_for_old_decoders_and_resolves_for_new`
  - `test_payload_availability_is_independent_of_semantic_completeness`
  - `test_rebuild_validation_never_writes_or_reconstructs`
  - `test_schema_refuses_a_selection_of_an_unknown_capture`
- [tests/test_legacy_capture_certification.py](../../../../../../../tests/test_legacy_capture_certification.py) — direct import
- [tests/test_offline_grading_capture.py](../../../../../../../tests/test_offline_grading_capture.py) — direct import
  - `test_completed_offline_diagnosis_is_validated_and_repair_is_durable`
  - `test_offline_diagnosis_receipts_retain_captures`
  - `test_offline_grade_checkpoint_carries_capture_without_changing_predecessor`
- [tests/test_regrade_paid_recovery.py](../../../../../../../tests/test_regrade_paid_recovery.py) — direct import
  - `test_a_retried_regrade_reuses_its_paid_run_and_request_capture`
- [tests/test_split_diagnosis_capture.py](../../../../../../../tests/test_split_diagnosis_capture.py) — direct import
  - `test_diagnosis_freezes_before_dispatch_and_publishes_reference`
  - `test_nested_producer_race_is_frozen_or_explicitly_incomplete`
  - `test_snapshot_entry_retains_its_shown_names`
  - `test_snapshot_selection_references_only_frozen_entries`
  - `test_unbound_diagnosis_checkpoint_gets_recorded_live_reread`

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/db/stores/input_captures.py](../../../../../../../src/learnloop/db/stores/input_captures.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
