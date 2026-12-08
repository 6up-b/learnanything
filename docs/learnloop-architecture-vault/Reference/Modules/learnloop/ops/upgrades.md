---
title: "learnloop.ops.upgrades"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/ops/upgrades.py"
source_paths:
  - "src/learnloop/ops/upgrades.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.ops"
layer: "domain"
concepts:
  - "State and Persistence"
  - "Configuration"
workflows:
  - "Doctor Migrations and Recovery"
aliases:
  - "learnloop.ops.upgrades module"
  - "src/learnloop/ops/upgrades.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-ops"
---

# `learnloop.ops.upgrades`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/ops/_package|learnloop.ops]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.ops.upgrades` exists within [[Reference/Modules/learnloop/ops/_package|learnloop.ops]] to own the behavior summarized by its module contract: ``learnloop upgrade``: the vault upgrade table, from the oldest supported tag up.

The authoritative system-level explanation remains in [[State and Persistence]], [[Configuration]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/ops/upgrades.py](../../../../../../src/learnloop/ops/upgrades.py) |
| Source lines | 778 |
| Owning package | [[Reference/Modules/learnloop/ops/_package|learnloop.ops]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class UpgradeResult` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 94)
- `class UnpublishedTag(RuntimeError)` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 103) — The config read back after the publication does not name the successor; the activation does not commit.
- `class Activation` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 108) — How a link activates: ``run`` derives the tag's state inside the activation's transaction, and ``committed`` reads the receipt that transaction writes, so it is true exactly when an activation committed.
- `class Link` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 308)
  - `predecessor(self) -> str` (line 313; public)
- `targets(links: Sequence[Link] | None=None) -> tuple[str, ...]` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 414) — The tags ``learnloop upgrade --to`` accepts.
- `upgrade(root: Path, *, to: str=LATEST_ALGORITHM_VERSION, clock: Clock | None=None, links: Sequence[Link] | None=None) -> UpgradeResult` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 420) — Bring the vault at ``root`` to ``to`` through the table, one activation per row from its own tag.
- `complete_interrupted_activation(root: Path, *, vault: LoadedVault | None=None, clock: Clock | None=None, links: Sequence[Link] | None=None) -> str | None` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 538) — Finish an activation a dead process left journalled; the tag it completed, or None.
- `write_activation_journal(path: Path, predecessor: str, target: str) -> None` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 683) — Write the journal durably: temporary file, fsync, rename, directory fsync.
- `publish_algorithm_version(config_path: Path, from_version: str | None, to_version: str, *, renamed: Callable[[], None] | None=None) -> None` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 699) — The config's durable publication: the rename lands before the caller commits, and after a power loss it is never older than the commit (the temporary file is fsynced before the rename, the directory after it).
- `published_algorithm_version(config_path: Path) -> str | None` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 714) — The tag the config at ``config_path`` names, parsed as every opener parses it; None when it names none.
- `rewrite_algorithm_version(config_path: Path, from_version: str | None, to_version: str, *, durable: bool=False) -> None` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 721) — Atomically set the config's ``[algorithms] algorithm_version`` to ``to_version`` (write-temp + rename), keeping every comment and the layout.

### Module constants

- `UPGRADES` ([src/learnloop/ops/upgrades.py](../../../../../../src/learnloop/ops/upgrades.py), line 318)

### Explicit exports

`__all__` declares:

- `UPGRADES`
- `Activation`
- `Link`
- `UnpublishedTag`
- `UpgradeResult`
- `complete_interrupted_activation`
- `idempotent_projection`
- `legacy_lifecycle_inputs_then_rebuild`
- `legacy_mastery_seeds_then_rebuild`
- `legacy_order_then_rebuild`
- `publish_algorithm_version`
- `published_algorithm_version`
- `rewrite_algorithm_version`
- `targets`
- `upgrade`
- `whole_vault_rebuild`
- `write_activation_journal`

## Internal implementation anchors

- `_project(vault: LoadedVault, repository: Repository, predecessor: str, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 119)
- `_projection_committed(repository: Repository, tag: str) -> bool` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 123)
- `_rebuild(vault: LoadedVault, repository: Repository, predecessor: str, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 133)
- `_rebuild_committed(repository: Repository, tag: str) -> bool` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 137)
- `_rank_then_rebuild(vault: LoadedVault, repository: Repository, predecessor: str, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 150)
- `class _ObservationOnly(Exception)` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 171) — Unwinds the observation pass's savepoint: it reads what the predecessor's replay reads and keeps nothing.
- `_observe_legacy_lifecycle_inputs(vault: LoadedVault, repository: Repository, clock: Clock | None)` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 175)
- `_reconstruct_then_rebuild(vault: LoadedVault, repository: Repository, predecessor: str, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 191)
- `_observe_legacy_mastery_seeds(vault: LoadedVault, repository: Repository, clock: Clock | None)` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 209)
- `_seed_then_rebuild(vault: LoadedVault, repository: Repository, predecessor: str, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 224)
- `_freeze_grade_curves(repository: Repository, predecessor: str) -> bool` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 243)
- `_revised_beliefs_then_rebuild(vault: LoadedVault, repository: Repository, predecessor: str, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 255)
- `_legacy_inputs_then_project(vault: LoadedVault, repository: Repository, predecessor: str, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 275)
- `_named_or_unknown(root: Path) -> str` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 442)
- `_upgrade(root: Path, *, to: str, clock: Clock | None, links: Sequence[Link]) -> UpgradeResult` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 449)
- `_start_from_the_database(root: Path, sqlite_path: Path, named: str) -> tuple[str, list[str], str | None]` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 469) — The tag the walk starts from, the notes of a repair, and a refusal.
- `_walk_to(root: Path, *, to: str, original: str, completed: str | None, clock: Clock | None, links: Sequence[Link], by_tag: dict[str, Link]) -> UpgradeResult` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 493)
- `_walk(links: Sequence[Link], original: str, to: str) -> list[Link] | None` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 519) — The rows from the one whose predecessor is ``original`` through ``to``; None when there is no such path (a jump: ``original`` is no predecessor in the table, or is past ``to``).
- `_unknown_journal(sqlite_path: Path) -> str` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 531)
- `_activate(root: Path, link: Link, *, publish: bool, clock: Clock | None) -> bool` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 583) — Activate ``link`` in one transaction; ``publish``: the config still names its predecessor.
- `_activation_transaction(repository: Repository, link: Link, *, snapshot_history: bool, publish: bool)` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 602)
- `_activate_as_writer(root: Path, link: Link, *, publish: bool, clock: Clock | None) -> bool` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 614)
- `_journal_path(vault: LoadedVault) -> Path` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 679)
- `_fsync_directory(directory: Path) -> None` ([source](../../../../../../src/learnloop/ops/upgrades.py), line 752)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]] — imports `targets`, `upgrade`; statically calls `targets`, `upgrade`
- [[Reference/Modules/learnloop/cli/runtime|learnloop.cli.runtime]] — imports `complete_interrupted_activation`; statically calls `complete_interrupted_activation`
- [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]] — imports `complete_interrupted_activation`; statically calls `complete_interrupted_activation`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/activation_journal|learnloop.activation_journal]] — imports `module`; calls `completing_activation`, `journal_path`, `message`, `pending`, `read`
- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `AD_LABEL_SIGNAL_RETIRED_ALGORITHM_VERSION`, `APPLICATION_ORDER_ALGORITHM_VERSION`, `COMMITTED_CHECK_DELIVERY_ALGORITHM_VERSION`, `DELAYED_GENERATED_ALGORITHM_VERSION`, `DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION`, `EVIDENCE_READING_FIX_ALGORITHM_VERSION`, `EXAM_STRATA_RETIRED_ALGORITHM_VERSION`, `FACET_BELIEF_FIX_ALGORITHM_VERSION`, `FORECAST_SCORING_ALGORITHM_VERSION`, `GRADE_CHANNEL_FIX_ALGORITHM_VERSION`, `INLINE_CHECK_ALGORITHM_VERSION`, `LABEL_RETIRED_ALGORITHM_VERSION`, `LATEST_ALGORITHM_VERSION`, `LESSON_WEIGHT_CURVES_ALGORITHM_VERSION`, `LESSON_WEIGHT_FACTS_ALGORITHM_VERSION`, `LIFECYCLE_INPUTS_ALGORITHM_VERSION`, `MASTERY_SEED_ALGORITHM_VERSION`, `NOT_RIGHT_NOW_ALGORITHM_VERSION`, `OPEN_LESSONS_ALGORITHM_VERSION`, `OUTCOME_FIXES_ALGORITHM_VERSION`, `OWN_DISCLOSURE_ALGORITHM_VERSION`, `PAD_TEXT_ALGORITHM_VERSION`, `PROBE_ROUTER_ALGORITHM_VERSION`, `PROBE_ROUTER_FIXES_ALGORITHM_VERSION`, `REVEAL_VERDICT_ALGORITHM_VERSION`, `REVISED_PROBE_READING_ALGORITHM_VERSION`, `SECTION_END_ALGORITHM_VERSION`, `SELECTED_FORECAST_ALGORITHM_VERSION`, `SUCCESSOR_CHAIN`, `UNTAKEN_EPISODE_END_ALGORITHM_VERSION`, `WB3_ALGORITHM_VERSION`
- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `reproject_revised_probe_beliefs`; calls `reproject_revised_probe_beliefs`
- [[Reference/Modules/learnloop/attempts/lifecycle_inputs|learnloop.attempts.lifecycle_inputs]] — imports `reconstructing_legacy_lifecycle_inputs`; calls `reconstructing_legacy_lifecycle_inputs`
- [[Reference/Modules/learnloop/attempts/surprise|learnloop.attempts.surprise]] — imports `score_bucket`; calls `score_bucket`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/config/__init__|learnloop.config]] — imports `load_config`; calls `load_config`
- [[Reference/Modules/learnloop/db/connection|learnloop.db.connection]] — imports `connect`; calls `connect`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/db/stores/attempts|learnloop.db.stores.attempts]] — imports `rank_legacy_attempts`, `record_legacy_lifecycle_inputs`; calls `rank_legacy_attempts`, `record_legacy_lifecycle_inputs`
- [[Reference/Modules/learnloop/db/stores/grade_curves|learnloop.db.stores.grade_curves]] — imports `snapshot_grade_curves`; calls `snapshot_grade_curves`
- [[Reference/Modules/learnloop/db/stores/legacy_captures|learnloop.db.stores.legacy_captures]] — imports `reconstruct_legacy`; calls `reconstruct_legacy`
- [[Reference/Modules/learnloop/db/stores/practice_state|learnloop.db.stores.practice_state]] — imports `record_legacy_mastery_seeds`; calls `record_legacy_mastery_seeds`
- [[Reference/Modules/learnloop/db/writer_fence|learnloop.db.writer_fence]] — imports `module`; calls `advance`, `observe`, `recorded_tag`, `writing_under`
- [[Reference/Modules/learnloop/learner/mastery_seed|learnloop.learner.mastery_seed]] — imports `reconstructing_legacy_mastery_seeds`; calls `reconstructing_legacy_mastery_seeds`
- [[Reference/Modules/learnloop/ops/settings_store|learnloop.ops.settings_store]] — imports `updated_config_text`; calls `updated_config_text`
- [[Reference/Modules/learnloop/params/parameter_registry|learnloop.params.parameter_registry]] — imports `module`; calls `freeze_manifest`, `refresh`
- [[Reference/Modules/learnloop/substrate/p0_projection|learnloop.substrate.p0_projection]] — imports `activate_p0_projection`; calls `activate_p0_projection`
- [[Reference/Modules/learnloop/substrate/rebuild_orchestrator|learnloop.substrate.rebuild_orchestrator]] — imports `rebuild_all_derived_state`; calls `rebuild_all_derived_state`
- [[Reference/Modules/learnloop/vault/loader|learnloop.vault.loader]] — imports `load_vault`; calls `load_vault`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `LoadedVault`
- [[Reference/Modules/learnloop/vault/paths|learnloop.vault.paths]] — imports `VaultPaths`; calls `VaultPaths`
- [[Reference/Modules/learnloop/vault/repository|learnloop.vault.repository]] — imports `open_vault_repository`; calls `open_vault_repository`
- [[Reference/Modules/learnloop/vault/required_method|learnloop.vault.required_method]] — imports `presented_prompt`
- [[Reference/Modules/learnloop/vault_lock|learnloop.vault_lock]] — imports `vault_mutation_lock`; calls `vault_mutation_lock`
- [[Reference/Modules/learnloop/version_floor|learnloop.version_floor]] — imports `BelowOldestSupported`, `refuse_journal_below_floor`; calls `refuse_journal_below_floor`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `dataclasses`, `json`, `os`, `pathlib`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Doctor Migrations and Recovery]]

Static participation evidence comes from [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]], [[Reference/Modules/learnloop/cli/runtime|learnloop.cli.runtime]], [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/followups_nov2_help_fold_helpers.py](../../../../../../tests/followups_nov2_help_fold_helpers.py) — direct import
- [tests/helpers.py](../../../../../../tests/helpers.py) — direct import
- [tests/test_ad_denial_log.py](../../../../../../tests/test_ad_denial_log.py) — direct import
  - `test_a_failed_upgrade_leaves_the_log_in_place`
  - `test_f1_a_denial_after_the_upgrade_returned_stays_live`
  - `test_v2_f1_an_unmarked_upgrade_leaves_the_log_live`
- [tests/test_ad_label_signal_retired.py](../../../../../../tests/test_ad_label_signal_retired.py) — direct import
  - `test_a_vault_born_at_the_tag_replays_as_an_upgraded_one`
  - `test_from_the_tag_the_replay_reads_no_label_and_the_recorded_rows_stand`
- [tests/test_batch3_landing.py](../../../../../../tests/test_batch3_landing.py) — direct import
  - `test_i_a_figure_goal_from_the_ask_rail_or_the_tutor_never_spends_an_ask_question`
  - `test_iii_a_figure_grant_never_meters_an_ask_and_an_ask_grant_meters_it_under_the_cap`
- [tests/test_capture_copies.py](../../../../../../tests/test_capture_copies.py) — direct import
- [tests/test_capture_tag_activation.py](../../../../../../tests/test_capture_tag_activation.py) — direct import
  - `test_a_renamed_topic_s_original_title_quoted_in_the_learner_s_words_certifies_nothing`
  - `test_f2_and_f3_history_released_by_the_old_switch_is_withheld_after_the_upgrade`
  - `test_live_history_naming_authored_topics_is_frozen_incomplete_once_and_withheld_at_the_tag`
  - `test_the_head_fixture_upgraded_to_the_tag_rebuilds_deterministically_and_writes_no_raw_rows`
- [tests/test_evidence_reading_successor.py](../../../../../../tests/test_evidence_reading_successor.py) — direct import
  - `test_the_upgrade_moves_every_case_once_and_a_second_rebuild_moves_nothing`
- [tests/test_exam_pool_strata_retired.py](../../../../../../tests/test_exam_pool_strata_retired.py) — direct import
  - `test_a_reservation_recorded_before_the_upgrade_keeps_its_strata`
- [tests/test_facet_belief_successor.py](../../../../../../tests/test_facet_belief_successor.py) — direct import
  - `test_the_upgrade_derives_the_successors_state_from_the_history`
- [tests/test_grade_curves_capture_integrity.py](../../../../../../tests/test_grade_curves_capture_integrity.py) — direct import
  - `test_a_grade_committed_after_another_process_upgraded_keeps_its_curve`
- [tests/test_input_capture_successor.py](../../../../../../tests/test_input_capture_successor.py) — direct import
  - `test_capture_tag_is_the_immediate_successor_and_has_an_activation`
- [tests/test_learner_report_superseded.py](../../../../../../tests/test_learner_report_superseded.py) — direct import
  - `test_a_global_claim_made_after_materialization_rebuilds_to_live`
- [tests/test_lesson_steps_ls4.py](../../../../../../tests/test_lesson_steps_ls4.py) — direct import
- [tests/test_lesson_weight_facts.py](../../../../../../tests/test_lesson_weight_facts.py) — direct import
  - `test_the_window_query_counts_what_the_freeze_will_not_reconstruct`
- [tests/test_mastery_seed_replay.py](../../../../../../tests/test_mastery_seed_replay.py) — direct import
  - `test_the_upgrade_changes_nothing_where_no_claim_came_after_materialization`
  - `test_the_upgrade_freezes_the_predecessors_seeds_then_new_claims_seed_nothing`
- [tests/test_mvp017_route_check_replay.py](../../../../../../tests/test_mvp017_route_check_replay.py) — direct import
  - `test_an_mvp017_history_at_the_floor_replays_its_grades_and_then_changes_nothing`
- [tests/test_probe_held_release.py](../../../../../../tests/test_probe_held_release.py) — direct import
  - `test_a_writer_bound_to_another_tag_cannot_commit_a_revisions_marginals`
  - `test_the_upgrade_reads_the_revisions_already_on_record`
- [tests/test_probe_router_replay.py](../../../../../../tests/test_probe_router_replay.py) — direct import
  - `test_a_predecessor_decisions_pin_answered_after_activation_rebuilds_to_the_live_rows`
  - `test_the_same_history_rebuilds_to_the_same_rows_at_the_predecessor_and_at_the_tag`
  - `test_the_upgrade_row_is_an_idempotent_projection`
- [tests/test_rebuild_closed_row_answer.py](../../../../../../tests/test_rebuild_closed_row_answer.py) — direct import
  - `test_the_upgrade_changes_nothing_where_no_sibling_changed`
  - `test_the_upgrade_freezes_the_predecessors_reading_then_new_answers_capture_their_own`
- [tests/test_robust_completion_gate.py](../../../../../../tests/test_robust_completion_gate.py) — direct import
  - `test_the_upgrade_to_the_fix_does_not_re_decide_a_recorded_episode`
- [tests/test_route_rules_in_grader.py](../../../../../../tests/test_route_rules_in_grader.py) — direct import
  - `test_f5_a_regrade_supersedes_an_mvp017_route_check_verdict`
- [tests/test_same_second_order.py](../../../../../../tests/test_same_second_order.py) — direct import
  - `test_the_upgrade_ranks_legacy_attempts_in_id_order_then_new_ones_follow_in_application_order`
- [tests/test_section_end.py](../../../../../../tests/test_section_end.py) — direct import
  - `test_the_upgrade_finishes_nothing_recorded_before_it_and_a_new_end_finishes_once`
- [tests/test_split_diagnosis_capture.py](../../../../../../tests/test_split_diagnosis_capture.py) — direct import
  - `test_nested_producer_race_is_frozen_or_explicitly_incomplete`
- [tests/test_teacher_te5_grade_curves.py](../../../../../../tests/test_teacher_te5_grade_curves.py) — direct import
  - `test_a_copy_graded_with_the_label_freezes_the_label_free_curve_after_the_walk`
  - `test_an_unapplied_adjudication_before_the_upgrade_is_not_given_the_applied_epochs_curve`
  - `test_pool_only_endpoint_uses_its_snapshot_and_reports_an_unapplied_replacement`
  - `test_upgrade_freezes_once_then_refits_and_rebuilds_twice`
  - `test_upgrade_labels_superseded_epochs_and_keeps_a_legacy_stamp`
- [tests/test_upgrades.py](../../../../../../tests/test_upgrades.py) — direct import
  - `test_a_failure_before_the_commit_leaves_the_predecessor_readable_and_no_journal`
  - `test_a_journal_left_after_the_commit_is_just_removed`
  - `test_a_journal_that_cannot_be_read_is_kept_and_the_vault_is_not_opened`
  - `test_a_jump_is_refused_and_nothing_changes`
  - `test_a_link_activates_from_its_predecessor_and_a_rerun_does_nothing`
  - `test_a_real_death_after_the_journal_before_the_publication_leaves_the_predecessor`
  - `test_a_real_death_after_the_publication_is_completed_by_the_next_command`
  - `test_a_vault_born_at_the_tag_completes_its_activation_once`
  - `test_a_wrong_scope_receipt_under_the_tag_does_not_complete_the_activation`
  - `test_an_activation_that_cannot_complete_stops_the_opener`
  - `test_an_mcp_server_already_attached_stops_serving_when_a_journal_appears`
  - `test_each_activation_kind_commits_its_own_receipt_once`
  - `test_the_floor_reaches_each_tag_through_the_table`
  - `test_the_journal_is_written_before_the_publication_and_the_commit_follows_it`
  - `test_the_publication_changes_the_setting_not_the_same_text_elsewhere`
  - `test_the_table_is_the_chain_from_the_floor_one_row_per_tag`
  - `test_the_upgrade_command_completes_its_own_interrupted_activation`
- [tests/test_writer_fence.py](../../../../../../tests/test_writer_fence.py) — direct import
  - `test_a_death_after_the_publication_keeps_the_database_tag_until_the_completion`
  - `test_a_death_between_the_activation_and_the_publication_leaves_the_predecessor_in_force`
  - `test_a_fenced_writer_bound_to_no_tag_is_not_refused`
  - `test_a_pool_never_hands_a_connection_to_another_binding`
  - `test_a_predecessor_binary_cannot_grade_or_regrade_after_the_activation`
  - `test_a_wal_reader_from_before_the_activation_cannot_commit_after_it`
  - `test_after_a_fenced_activation_a_predecessor_binary_is_refused_whatever_tag_it_knows`
  - `test_every_fenced_write_refuses_a_writer_bound_to_another_tag`
  - `test_every_link_from_the_curves_moves_the_fence_and_a_reloaded_grade_writes_under_it`
- [tests/test_writer_fence_recovery.py](../../../../../../tests/test_writer_fence_recovery.py) — direct import
  - `test_a_content_only_vault_with_no_database_takes_the_upgrade_path`
  - `test_an_existing_database_that_cannot_be_read_still_stops_the_upgrade`
  - `test_the_desktop_survives_a_restored_older_config_and_says_to_run_upgrade`
  - `test_the_owners_tag_walks_to_the_head_with_its_history`
- [tests/test_writer_fence_scopes.py](../../../../../../tests/test_writer_fence_scopes.py) — direct import
  - `test_an_activation_refuses_a_database_at_another_tag_than_its_predecessor`
  - `test_an_upgrade_from_a_restored_older_config_never_moves_the_database_back`
  - `test_an_upgrade_to_the_restored_configs_own_tag_repairs_the_config`
- [tests/writer_fence_helpers.py](../../../../../../tests/writer_fence_helpers.py) — direct import

## Modification guidance

- Make changes here when the responsibility remains upgrades within learnloop.ops; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/ops/upgrades.py](../../../../../../src/learnloop/ops/upgrades.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
