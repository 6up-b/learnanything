---
title: "learnloop.substrate.dataset"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/substrate/dataset.py"
source_paths:
  - "src/learnloop/substrate/dataset.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.substrate"
layer: "domain"
concepts:
  - "Learning System"
  - "State and Persistence"
workflows:
  - "Inspect Persistent State"
  - "Rebuild and Shadow Compare"
aliases:
  - "learnloop.substrate.dataset module"
  - "src/learnloop/substrate/dataset.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-substrate"
---

# `learnloop.substrate.dataset`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/substrate/_package|learnloop.substrate]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.substrate.dataset` exists within [[Reference/Modules/learnloop/substrate/_package|learnloop.substrate]] to own the behavior summarized by its module contract: Reproducible local datasets from SQLite backups, never a live projection.

The authoritative system-level explanation remains in [[Learning System]], [[State and Persistence]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/substrate/dataset.py](../../../../../../src/learnloop/substrate/dataset.py) |
| Source lines | 752 |
| Owning package | [[Reference/Modules/learnloop/substrate/_package|learnloop.substrate]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `parse_embargo(text: str) -> timedelta` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 120) — Parse an embargo duration such as `7d`, `36h`, `90m`, `30s` or `0`.
- `split_policy_parameters(policy: str, embargo: timedelta=DEFAULT_EMBARGO) -> dict[str, Any]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 142) — The parameters a policy actually uses, for the manifest and quality report.
- `split_policy_description(policy: str) -> str` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 151) — The split rule and the evaluation claim it does and does not support.
- `split_assignments(attempts: list[dict[str, Any]], contracts: list[dict[str, Any]], source_links: Iterable[dict[str, Any]]=(), *, policy: str=DEFAULT_SPLIT_POLICY, embargo: timedelta=DEFAULT_EMBARGO) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 387) — Assign attempts to train, validation and test under a named policy.
- `split_counts(assignments: Iterable[dict[str, Any]], policy: str, embargo: timedelta=DEFAULT_EMBARGO) -> dict[str, Any]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 412) — Rows per split label, named by the policy that produced them.
- `outcome_records(connection: sqlite3.Connection) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 523)
- `export_dataset(sqlite_path: Path, output: Path, *, split_policy: str=DEFAULT_SPLIT_POLICY, embargo: timedelta=DEFAULT_EMBARGO) -> dict[str, Any]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 696) — Back up `sqlite_path` into a new `output` directory and export from the copy.

### Module constants

- `_CAPTURED_WORKFLOW_TABLES` ([src/learnloop/substrate/dataset.py](../../../../../../src/learnloop/substrate/dataset.py), line 31)
- `DATASET_VERSION` ([src/learnloop/substrate/dataset.py](../../../../../../src/learnloop/substrate/dataset.py), line 46)
- `_SPLIT_ATTEMPT_COLUMNS` ([src/learnloop/substrate/dataset.py](../../../../../../src/learnloop/substrate/dataset.py), line 48)
- `_SOURCE_LINK_ENTITY_TYPES` ([src/learnloop/substrate/dataset.py](../../../../../../src/learnloop/substrate/dataset.py), line 49)
- `SPLIT_POLICIES` ([src/learnloop/substrate/dataset.py](../../../../../../src/learnloop/substrate/dataset.py), line 84)
- `DEFAULT_SPLIT_POLICY` ([src/learnloop/substrate/dataset.py](../../../../../../src/learnloop/substrate/dataset.py), line 85)
- `DEFAULT_EMBARGO` ([src/learnloop/substrate/dataset.py](../../../../../../src/learnloop/substrate/dataset.py), line 86)
- `_EMBARGO_UNITS` ([src/learnloop/substrate/dataset.py](../../../../../../src/learnloop/substrate/dataset.py), line 88)
- `_EMBARGO_PATTERN` ([src/learnloop/substrate/dataset.py](../../../../../../src/learnloop/substrate/dataset.py), line 89)
- `_SPLIT_RULES` ([src/learnloop/substrate/dataset.py](../../../../../../src/learnloop/substrate/dataset.py), line 91)
- `_UNVERSIONED_SPLIT_NOTE` ([src/learnloop/substrate/dataset.py](../../../../../../src/learnloop/substrate/dataset.py), line 115)

## Internal implementation anchors

- `_json(value: Any) -> str` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 52)
- `_hash_file(path: Path) -> str` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 56)
- `_fsync_file(path: Path) -> None` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 61)
- `_fsync_directory(path: Path) -> None` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 66)
- `_timestamp(value: str) -> datetime` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 74)
- `_check_split_policy(policy: str, embargo: timedelta) -> None` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 135)
- `_contract_lineage(contract: dict[str, Any]) -> set[str]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 157) — Content-lineage keys an assessment contract records.
- `_source_link_lineage(link: dict[str, Any]) -> str | None` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 177) — A cited source span, qualified by its source so locators cannot collide.
- `class _LineageGroups` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 185) — Union-find whose component root is the lexicographically smallest key.
- `_chronological_cutoffs(times: list[datetime]) -> tuple[datetime | None, datetime | None]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 209) — The 70% and 85% timestamps.
- `_temporal_cutoffs(times: list[datetime]) -> tuple[datetime | None, datetime | None]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 219) — The 70% and 85% timestamps of one learning object's distinct times.
- `_utc_timestamp(value: str) -> datetime` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 233) — A timestamp in UTC, reading a value without an offset as UTC rather than as the host's local time, so assignments do not depend on the host zone.
- `_chronological_bucket(when: datetime, first: datetime | None, second: datetime | None) -> str` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 242)
- `_content_lineage_by_attempt(attempts: list[dict[str, Any]], contracts: list[dict[str, Any]], source_links: Iterable[dict[str, Any]]) -> dict[str, set[str]]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 250) — Each attempt's content-lineage keys from its item and learning object.
- `_is_eligible(attempt: dict[str, Any], lineage: set[str]) -> bool` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 274) — Only human attempts whose content can be traced define cutoffs and buckets.
- `_ineligible_label(attempt: dict[str, Any]) -> str` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 279)
- `_chronological_order(attempts: list[dict[str, Any]]) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 285)
- `_assignment_row(attempt: dict[str, Any], group_hash: str, chronological: str, lineage: set[str]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 289)
- `_content_family_splits(attempts: list[dict[str, Any]], lineage_by_attempt: dict[str, set[str]]) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 299) — Whole content families per global chronological bucket.
- `_temporal_splits(attempts: list[dict[str, Any]], lineage_by_attempt: dict[str, set[str]], embargo: timedelta) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 339) — Chronological splits within each learning object, with an embargo.
- `_index_by(values: Iterable[dict[str, Any]], key: str) -> dict[Any, list[dict[str, Any]]]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 429)
- `_cold_receipt_status(derived: dict[str, Any], observed: dict[str, Any], *, held: bool=False) -> str` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 436) — Label status of one final coldness receipt.
- `_r_next(source: dict[str, Any], future: dict[str, Any] | None, pfc_states: Mapping[str, str] | None=None, held: Collection[str]=frozenset()) -> dict[str, Any]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 463)
- `_f_label(adjudication: dict[str, Any] | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 511)
- `_write_jsonl(target: Path, values: Iterable[Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 615) — Write, hash and fsync one artifact in a single pass.
- `_write_manifest(output: Path, manifest: dict[str, Any]) -> None` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 630) — Publish the manifest atomically, after every artifact is durable.
- `_ordered_table_rows(connection: sqlite3.Connection, table: str) -> Iterable[dict[str, Any]]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 645) — Stream a table in a stable order rather than loading it whole.
- `_split_source_links(connection: sqlite3.Connection, tables: set[str]) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 653)
- `_export_snapshot(snapshot: Path, output: Path, *, split_policy: str, embargo: timedelta) -> dict[str, Any]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 661)
- `_export_into(sqlite_path: Path, output: Path, *, split_policy: str, embargo: timedelta) -> dict[str, Any]` ([source](../../../../../../src/learnloop/substrate/dataset.py), line 719)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/cli/data|learnloop.cli.data]] — imports `DEFAULT_SPLIT_POLICY`, `export_dataset`, `parse_embargo`; statically calls `export_dataset`, `parse_embargo`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `parse_utc`; calls `parse_utc`
- [[Reference/Modules/learnloop/db/connection|learnloop.db.connection]] — imports `connect`; calls `connect`
- [[Reference/Modules/learnloop/db/copies|learnloop.db.copies]] — imports `backup_database`; calls `backup_database`
- [[Reference/Modules/learnloop/db/table_roles|learnloop.db.table_roles]] — imports `CAPTURE_EXCLUDED_TABLES`, `TABLE_ROLES`, `TableRole`
- [[Reference/Modules/learnloop/held_grades|learnloop.held_grades]] — imports `held_for_review_attempts`; calls `held_for_review_attempts`
- [[Reference/Modules/learnloop/outcome_contract|learnloop.outcome_contract]] — imports `COLLECTION_VERSION`, `GRADE_HELD_FOR_REVIEW`, `LABEL_VERSION`, `retention_exclusions`; calls `retention_exclusions`
- [[Reference/Modules/learnloop/substrate/canonical_projection|learnloop.substrate.canonical_projection]] — imports `pfc_assessments`; calls `pfc_assessments`
- [[Reference/Modules/learnloop/substrate/data_quality|learnloop.substrate.data_quality]] — imports `inspect_collection`, `rows`, `table_names`; calls `inspect_collection`, `rows`, `table_names`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `datetime`, `hashlib`, `json`, `os`, `pathlib`, `re`, `shutil`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Inspect Persistent State]]
- [[Rebuild and Shadow Compare]]

Static participation evidence comes from [[Reference/Modules/learnloop/cli/data|learnloop.cli.data]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_collection_dataset.py](../../../../../../tests/test_collection_dataset.py) — direct import
  - `test_cold_receipt_status_keeps_unscorable_and_dispositions_distinct`
  - `test_content_policy_quarantines_learning_objects_revisited_across_cutoffs`
  - `test_content_split_on_a_copy_of_the_linear_algebra_fixture_finds_real_families`
  - `test_dataset_export_cli_reports_sqlite_errors_and_removes_partial_output`
  - `test_exact_offer_survives_refresh_recovery_and_dataset_export`
  - `test_export_gives_up_on_a_source_locked_after_its_probe_and_removes_the_export`
  - `test_export_preserves_censored_repair_disposition_as_distinct_from_failure`
  - `test_failed_export_leaves_no_manifest_and_no_partial_directory`
  - `test_independent_content_families_both_land_in_splits`
  - `test_manifest_is_published_by_atomic_rename`
  - `test_non_human_attempts_do_not_move_a_learning_objects_temporal_cutoffs`
  - `test_non_human_attempts_do_not_quarantine_a_human_family`
  - `test_parse_embargo_reads_durations`
  - `test_parse_embargo_refuses_other_text`
  - `test_production_lane_and_live_backup_preserve_committed_state`
  - `test_scored_item_text_is_snapshotted_once_per_revision_and_exported`
  - `test_source_spans_join_learning_objects_into_one_family`
  - `test_split_assignments_are_independent_of_input_order`
  - `test_split_assignments_never_join_families_through_a_surface_format_label`
  - `test_split_assignments_quarantine_content_families_across_time_boundaries`
  - `test_split_assignments_refuse_an_unknown_policy_or_negative_embargo`
  - `test_temporal_cutoffs_use_exact_integer_percentiles`
  - `test_temporal_embargo_boundary`
  - `test_temporal_policy_default_embargo_quarantines_holdouts_near_training`
  - `test_temporal_policy_keeps_equal_timestamps_in_one_bucket`
  - `test_temporal_policy_splits_each_learning_objects_own_history`
  - `test_temporal_split_on_a_copy_of_the_linear_algebra_fixture_has_holdouts`
- [tests/test_facet_identity_actions.py](../../../../../../tests/test_facet_identity_actions.py) — direct import
  - `test_dataset_exports_keep_the_merge_history_an_undo_removes_from_facet_merges`
- [tests/test_held_grade_evidence.py](../../../../../../tests/test_held_grade_evidence.py) — direct import
  - `test_f6_the_dataset_exports_no_held_score_as_observed`
  - `test_review_f1_a_regrade_into_a_hold_supersedes_the_assessed_grade_it_replaces`
- [tests/test_lesson_steps_ls3.py](../../../../../../tests/test_lesson_steps_ls3.py) — direct import
  - `test_ls3_9_no_jsonl_file_of_the_export_contains_an_outbox_row`
  - `test_ls3_9_the_exclusion_alone_keeps_the_outbox_out_even_were_its_role_exported`
- [tests/test_lesson_steps_ls6a_census.py](../../../../../../tests/test_lesson_steps_ls6a_census.py) — direct import
  - `test_the_export_carries_the_cold_submission_receipts_without_words_and_never_a_boundary_debt`
- [tests/test_lesson_steps_ls6b_order.py](../../../../../../tests/test_lesson_steps_ls6b_order.py) — direct import
  - `test_backups_the_snapshot_and_the_jsonl_keep_places_and_records_and_a_rebuild_clears_none`
- [tests/test_migrations.py](../../../../../../tests/test_migrations.py) — direct import
  - `test_head_163_database_upgrades_to_snapshots_and_fk_free_adjudications`
- [tests/test_pfc_unassessed_readers.py](../../../../../../tests/test_pfc_unassessed_readers.py) — direct import
  - `test_retention_reads_the_pfc_flag_as_informational`
- [tests/test_table_roles.py](../../../../../../tests/test_table_roles.py) — direct import
  - `test_the_role_consumers_treat_compat_and_workflow_alike`
- [tests/test_teacher_te6_delayed_check_walk.py](../../../../../../tests/test_teacher_te6_delayed_check_walk.py) — direct import

## Modification guidance

- Change dataset policy here when substrate owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/substrate/dataset.py](../../../../../../src/learnloop/substrate/dataset.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
