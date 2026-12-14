---
title: "learnloop.substrate.shadow_rebuild"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/substrate/shadow_rebuild.py"
source_paths:
  - "src/learnloop/substrate/shadow_rebuild.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.substrate"
layer: "domain"
concepts:
  - "Learning System"
  - "State and Persistence"
workflows:
  - "Rebuild and Shadow Compare"
aliases:
  - "learnloop.substrate.shadow_rebuild module"
  - "src/learnloop/substrate/shadow_rebuild.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-substrate"
---

# `learnloop.substrate.shadow_rebuild`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/substrate/_package|learnloop.substrate]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.substrate.shadow_rebuild` exists within [[Reference/Modules/learnloop/substrate/_package|learnloop.substrate]] to own the behavior summarized by its module contract: Evaluate a whole-vault rebuild without writing to the live database.

The authoritative system-level explanation remains in [[Learning System]], [[State and Persistence]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/substrate/shadow_rebuild.py](../../../../../../src/learnloop/substrate/shadow_rebuild.py) |
| Source lines | 647 |
| Owning package | [[Reference/Modules/learnloop/substrate/_package|learnloop.substrate]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class ShadowRebuildError(RuntimeError)` ([source](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 37) — Base error for a shadow rebuild that could not be evaluated safely.
- `class ConfigOverrideError(ShadowRebuildError, ValueError)` ([source](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 41) — A ``--set dotted.path=value`` assignment is malformed or invalid.
- `class LiveDatabaseChangedError(ShadowRebuildError)` ([source](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 45) — The live SQLite file changed while a shadow rebuild was running.
  - `__init__(self, before: str, after: str)` (line 48; internal)
- `class ShadowRebuildResult` ([source](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 58) — Candidate replay result, semantic deltas, and live-isolation proof.
  - `live_database_unchanged(self) -> bool` (line 88; public)
  - `as_dict(self) -> dict[str, Any]` (line 91; public)
- `build_candidate_config(config: LearnLoopConfig, assignments: Sequence[str]=(), *, vault_root: Path | None=None) -> tuple[LearnLoopConfig, dict[str, Any]]` ([source](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 238) — Return a validated config with repeated dotted assignments applied.
- `shadow_rebuild(vault: LoadedVault, *, assignments: Sequence[str]=(), observe: Callable[[LoadedVault, Repository], Any] | None=None) -> ShadowRebuildResult` ([source](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 312) — Replay all history on a scratch DB and compare learner projections.
- `learner_state_snapshot(repository: Repository, *, include_calibration_effects: bool=False) -> dict[str, dict[tuple[Any, ...], dict[str, Any]]]` ([source](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 454) — Read semantic rows for a shadow report or an atomic import's before/after report.
- `semantic_diff(before: Mapping[str, Mapping[tuple[Any, ...], Mapping[str, Any]]], after: Mapping[str, Mapping[tuple[Any, ...], Mapping[str, Any]]]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 556) — Compare the families selected by the snapshot, excluding write stamps and surrogate ids.

### Module constants

- `_PROJECTION_SPECS` ([src/learnloop/substrate/shadow_rebuild.py](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 121)
- `_CALIBRATION_SPECS` ([src/learnloop/substrate/shadow_rebuild.py](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 216)
- `GATE_RECORD_COLUMNS` ([src/learnloop/substrate/shadow_rebuild.py](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 488)
- `_GATE_EMPTY` ([src/learnloop/substrate/shadow_rebuild.py](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 489)

### Explicit exports

`__all__` declares:

- `ConfigOverrideError`
- `LiveDatabaseChangedError`
- `ShadowRebuildError`
- `ShadowRebuildResult`
- `build_candidate_config`
- `shadow_rebuild`
- `learner_state_snapshot`
- `semantic_diff`

## Internal implementation anchors

- `class _ProjectionSpec` ([source](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 111)
- `_observed(observe: Callable[[LoadedVault, Repository], Any], vault: LoadedVault, repository: Repository, side: str) -> Any` ([source](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 406)
- `_parse_override_value(raw_value: str) -> Any` ([source](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 418)
- `_sha256_database(path: Path) -> str` ([source](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 425) — Digest of the main database file followed by its ``-wal``.
- `_backup_database(source: Repository, destination: Repository) -> None` ([source](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 446) — Make a transactionally consistent copy using the requested attach APIs.
- `_gate_records(repository: Repository) -> dict[str, tuple[Any, ...]]` ([source](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 492)
- `_forecast_digests(repository: Repository) -> dict[str, str]` ([source](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 501) — One digest per family, in stable identity order with JSON values decoded before hashing.
- `_ledger_counts(repository: Repository) -> dict[str, int]` ([source](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 526) — Rows per ledger and receipt table (``db.table_roles``), the tables a replay must not write history into.
- `_gate_records_diff(before: Mapping[str, tuple[Any, ...]], after: Mapping[str, tuple[Any, ...]]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 538) — Counts only: rows on each side, rows the gate wrote something on before, and rows whose records changed.
- `_key_fields_for_projection(projection: str) -> frozenset[str]` ([source](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 610)
- `_numeric_delta(before: Mapping[str, Any] | None, after: Mapping[str, Any] | None) -> dict[str, int | float]` ([source](../../../../../../src/learnloop/substrate/shadow_rebuild.py), line 617)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/cli/runtime|learnloop.cli.runtime]] — imports `ShadowRebuildError`, `shadow_rebuild`
- [[Reference/Modules/learnloop/ops/calibration|learnloop.ops.calibration]] — imports `learner_state_snapshot`, `semantic_diff`; statically calls `learner_state_snapshot`, `semantic_diff`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `OLDEST_SUPPORTED`
- [[Reference/Modules/learnloop/config/__init__|learnloop.config]] — imports `LearnLoopConfig`
- [[Reference/Modules/learnloop/config/retired|learnloop.config.retired]] — imports `carry_retired_values`; calls `carry_retired_values`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/db/table_roles|learnloop.db.table_roles]] — imports `TABLE_ROLES`, `TableRole`
- [[Reference/Modules/learnloop/substrate/rebuild_orchestrator|learnloop.substrate.rebuild_orchestrator]] — imports `OrchestratedRebuildResult`, `rebuild_all_derived_state`; calls `rebuild_all_derived_state`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `LoadedVault`
- [[Reference/Modules/learnloop/vault/paths|learnloop.vault.paths]] — imports `VaultPaths`; calls `VaultPaths`
- [[Reference/Modules/learnloop/version_floor|learnloop.version_floor]] — imports `is_below_floor`, `is_unknown`, `may_open_below_floor`; calls `is_below_floor`, `is_unknown`, `may_open_below_floor`

### Platform and third-party dependencies

- Standard library: `__future__`, `contextlib`, `copy`, `dataclasses`, `hashlib`, `json`, `pathlib`, `tempfile`, `typing`
- Third party: `pydantic`

## Larger workflow participation

Use this module in context through:

- [[Rebuild and Shadow Compare]]

Static participation evidence comes from [[Reference/Modules/learnloop/cli/runtime|learnloop.cli.runtime]], [[Reference/Modules/learnloop/ops/calibration|learnloop.ops.calibration]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/followup_fg1d_probe_shadow_helpers.py](../../../../../../tests/followup_fg1d_probe_shadow_helpers.py) — direct import
- [tests/rebuild_equivalence_helpers.py](../../../../../../tests/rebuild_equivalence_helpers.py) — direct import
- [tests/test_approach_map_replay.py](../../../../../../tests/test_approach_map_replay.py) — direct import
  - `test_rebuild_and_replay_call_no_model_and_never_read_approach_maps`
- [tests/test_batch3_landing.py](../../../../../../tests/test_batch3_landing.py) — direct import
- [tests/test_calibration_import_rebuild.py](../../../../../../tests/test_calibration_import_rebuild.py) — direct import
- [tests/test_check_end_records.py](../../../../../../tests/test_check_end_records.py) — direct import
  - `test_rebuild_replay_shadow_migration_and_upgrade_end_no_check_and_write_no_record`
- [tests/test_codex_transport_retired.py](../../../../../../tests/test_codex_transport_retired.py) — direct import
  - `test_an_attempt_graded_by_codex_replays_identically`
- [tests/test_cold_retry_reschedule.py](../../../../../../tests/test_cold_retry_reschedule.py) — direct import
  - `test_a_shadow_rebuild_is_zero_with_the_fresh_retries_present`
- [tests/test_curriculum_c0b_landing.py](../../../../../../tests/test_curriculum_c0b_landing.py) — direct import
  - `test_iii_a_shadow_rebuild_is_zero_with_the_checks_present`
- [tests/test_curriculum_c1_plan_follows_path.py](../../../../../../tests/test_curriculum_c1_plan_follows_path.py) — direct import
  - `test_a_shadow_rebuild_is_zero_and_never_reads_a_deliverable_path`
- [tests/test_followup_fg1d_probe_shadow.py](../../../../../../tests/test_followup_fg1d_probe_shadow.py) — direct import
  - `test_a_generated_probes_answer_on_its_presentation_reads_zero_in_the_shadow`
  - `test_an_answer_without_its_presentation_is_incidental_on_both_sides`
  - `test_the_diagnosis_job_after_the_answer_changes_nothing_further`
- [tests/test_followup_rival_factor.py](../../../../../../tests/test_followup_rival_factor.py) — direct import
- [tests/test_forecast_receipts.py](../../../../../../tests/test_forecast_receipts.py) — direct import
  - `test_replay_neither_reads_nor_writes_forecast_receipts`
- [tests/test_gate_records_survive_replay.py](../../../../../../tests/test_gate_records_survive_replay.py) — direct import
  - `test_the_shadow_rebuild_compares_the_gates_records`
- [tests/test_help_fold_attach_successor.py](../../../../../../tests/test_help_fold_attach_successor.py) — direct import
  - `test_a_rebuild_changes_no_attempt_and_a_shadow_rebuild_is_zero`
- [tests/test_hint_telemetry.py](../../../../../../tests/test_hint_telemetry.py) — direct import
  - `test_rebuild_with_help_assists_populated_calls_no_model_and_never_reads_it`
- [tests/test_lesson_reply_priming.py](../../../../../../tests/test_lesson_reply_priming.py) — direct import
  - `test_replay_carries_the_recorded_priming_facts_verbatim`
- [tests/test_lesson_steps_ls3_bindings.py](../../../../../../tests/test_lesson_steps_ls3_bindings.py) — direct import
  - `test_a_protection_close_keeps_a_saved_probe_answer_with_no_attempt_grade_or_evidence`
- [tests/test_lesson_weight_facts_integration.py](../../../../../../tests/test_lesson_weight_facts_integration.py) — direct import
  - `test_the_shadow_reports_forecast_digests_hold_across_two_rebuilds_at_the_facts_tag`
- [tests/test_model_grade_lane.py](../../../../../../tests/test_model_grade_lane.py) — direct import
  - `test_replay_reenters_each_attempts_stored_lane`
- [tests/test_probe_held_release.py](../../../../../../tests/test_probe_held_release.py) — direct import
  - `test_a_rebuild_reproduces_the_live_rows`
- [tests/test_reader_digest_narrative.py](../../../../../../tests/test_reader_digest_narrative.py) — direct import
  - `test_rebuild_shadow_is_zero_with_a_narrative_present`
- [tests/test_reader_followups.py](../../../../../../tests/test_reader_followups.py) — direct import
  - `test_rebuild_shadow_is_zero_with_follow_ups_present`
- [tests/test_reader_followups_successor.py](../../../../../../tests/test_reader_followups_successor.py) — direct import
  - `test_replay_plans_nothing_and_a_shadow_rebuild_is_zero`
- [tests/test_reference_gate_imports.py](../../../../../../tests/test_reference_gate_imports.py) — direct import
  - `test_a_shadow_rebuild_at_the_tag_shows_zero_deltas`
  - `test_the_projection_reads_the_recorded_status_on_replay`
  - `test_the_regraded_grade_is_gated_live_and_on_rebuild`
- [tests/test_regrade_contract_successor.py](../../../../../../tests/test_regrade_contract_successor.py) — direct import
  - `test_a_held_unrecorded_grade_is_no_evidence`
- [tests/test_replay_keeps_diagnosis_ids.py](../../../../../../tests/test_replay_keeps_diagnosis_ids.py) — direct import
  - `test_the_shadow_rebuild_reports_no_difference`
- [tests/test_retired_config_identities.py](../../../../../../tests/test_retired_config_identities.py) — direct import
  - `test_a_shadow_candidate_built_without_assignments_keeps_every_retired_value`
  - `test_a_shadow_candidate_cannot_assign_a_retired_field`
- [tests/test_reveal_verdicts.py](../../../../../../tests/test_reveal_verdicts.py) — direct import
  - `test_a_verdict_after_the_submit_changes_nothing_about_that_attempt_and_shows_marked`
- [tests/test_ro1_upgrade_report.py](../../../../../../tests/test_ro1_upgrade_report.py) — direct import
  - `test_an_observer_failure_is_a_shadow_failure`
  - `test_the_observer_reads_the_live_database_read_only_with_commitments`
  - `test_the_report_counts_the_queue_and_load_admission_counts`
  - `test_the_shadow_rebuild_reports_the_upgrades_schedule_effects`
  - `test_with_the_factor_kept_the_shadow_reports_no_schedule_change`
- [tests/test_shadow_rebuild.py](../../../../../../tests/test_shadow_rebuild.py) — direct import
  - `test_a_live_database_that_changes_during_the_run_is_refused`
  - `test_grade_receipt_digest_ignores_json_layout_and_detects_same_count_value_changes`
  - `test_shadow_compares_canonical_surprise_receipt_and_subject_kl`
  - `test_shadow_rebuild_rejects_unknown_override_without_touching_live_db`
  - `test_shadow_rebuild_reports_semantic_diff_and_proves_live_db_isolation`
- [tests/test_teacher_te1_successor.py](../../../../../../tests/test_teacher_te1_successor.py) — direct import
  - `test_a_shadow_rebuild_after_a_lesson_has_zero_projection_deltas`
- [tests/test_teacher_te2_lessons.py](../../../../../../tests/test_teacher_te2_lessons.py) — direct import
  - `test_rebuild_equivalence_on_a_lesson_with_a_probe`
- [tests/test_version_floor.py](../../../../../../tests/test_version_floor.py) — direct import
  - `test_a_shadow_rebuild_cannot_be_forced_below_the_floor`
  - `test_a_shadow_rebuild_cannot_be_forced_to_a_tag_this_code_does_not_know`

## Modification guidance

- Change shadow rebuild policy here when substrate owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/substrate/shadow_rebuild.py](../../../../../../src/learnloop/substrate/shadow_rebuild.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
