# Refactor J3: drop the next approved dead-table family

Working tree on `refactor/j3-table-drops`, based on `a7810f08a6cedc138f4f9ee07ae137cd191c9df2`
(`mvp-0.79`, migration head 277). No commit was made: this linked checkout's index is read-only in the worker sandbox.
The orchestrator commits the implementation and this record.

Migration **280**, `drop_dead_table_remainder`, removes six tables and their 19 indexes/autoindexes (25 objects).
**278 and 279 are reserved by the branch landing first.** The orchestrator must land those migrations first or
renumber this migration before use. Tests discover this migration by name and its two actual predecessors by the
migration inventory; the existing contiguous-number assertion remains intact and fails until the gap is resolved.
No algorithm tag or configuration changes.

## Per-table proof and decision

The owner's 2026-11-20 decision and the J3 brief authorize these removals after the readers' removal. Checks cover
`src/` (including CLI and sidecar), `apps/`, `scripts/`, all migration SQL, role declarations, the rebuild registry and
its runners, plus callers of every removed function. Before deletion, the only references to the removed APIs
outside their own dependency chains were the tests listed below. After deletion, a literal-name search for the six
dropped tables returns **no matches in src, scripts or apps**. Historical migration definitions remain intact.

A fresh synthetic database built through 277 gives zero rows in each candidate, including progression policies.
`PRAGMA foreign_key_list` over every table finds just one incoming candidate edge:
`activity_family_authoring.progression_policy_version_id → progression_policy_versions.id`.
No view or trigger names any candidate. Migration SQL has no seeding of the six dropped tables.
These are schema/code facts, not a claim about the owner's vault row counts.

| Table | Role before | Reader/writer proof | Decision |
|---|---|---|---|
| `controller_outcome_windows` | WORKFLOW | The three SQL functions in `scheduling/controller_store.py` (`open_outcome_window`, `resolve_outcome_window`, `outcome_window_row`) and the wrapper in `randomization_layer.py` have only test callers. No serving or replay caller. No incoming FK, migration seed, view or trigger. | Drop; remove those four functions and the window-only test. Keep randomization assignments, snapshots and all their callers. |
| `familiarity_kernel_events` | RECEIPT | `ensure_model` and `_append_kernel_event` are reached only through the unused scoring/admission APIs in `kinship_feature.py`. The production caller is `open_world_gate.evaluate_gate → is_admitted → active_model_id/model_row`, which reads **familiarity_kernel_models**, not events. No incoming FK or seed. | Drop; remove the unused admission/scoring chain. Keep all three model readers byte-for-byte at the AST level and keep the models table. |
| `familiarity_kernel_features` | RECEIPT | `_cache_feature` and `cached_feature` are used only by the removed scoring/discount APIs; no production caller. The only additional schema object is migration 101's self-feature unique index. No incoming FK or seed. | Drop with its indexes and the unused scoring/discount code. |
| `shadow_component_events` | RECEIPT | `promote_component`, `_append_component_event`, `component_events` and `_margin_value_hash` have only test callers. `state_sync → retire_expired_telemetry` reads/writes **composed_selector_telemetry_horizons**, not these events. No incoming FK or seed. | Drop; remove the four event/promotion functions and their three tests. Keep telemetry retirement and its tests, prediction telemetry and the action-chooser refusal guard. |
| `source_exam_profiles` | COMPAT | Store `upsert_exam_profile`, `get_exam_profile` and `_decode_exam_profile` have only the legacy CRUD test as caller. Doctor's generic deprecated-table row count is telemetry, not serving or replay; remove this entry exactly as J2 removed learner_theta. No incoming FK or seed. | Drop; remove CRUD and its test, doctor telemetry entry and seed/expected-name entries. Nonempty vaults are now refused by the pre-write guard instead of opened and warned about. |
| `lapse_episodes` | WORKFLOW | No SQL reader/writer in src, CLI, sidecar, apps or scripts; only the role entry. No replayer, seed, incoming FK, view or trigger. Its outgoing FK is to the retained `card_lineages`. | Drop. |
| `progression_policy_versions` | RAW_LEDGER | No direct serving/replay SQL against this table. However migration 074's **retained child** `activity_family_authoring` references it. Child readers remain in `db/stores/activity.py:activity_family_authoring` and `activity_family_authoring_purposes`, called by `substrate/activities.py:activate_family_version`, `link_cross_purpose_families`, `inspect_angle_coverage`, and `author_family_version`; the child also remains in RAW_LEDGER export. The name audit alone does not establish those authoring entry points as live serving callers; the FK is independently sufficient to block this isolated parent drop. | **Leave**, including its role and all indexes. J4's authoring/pattern family owns the child removal and then the parent, under strategy §2.12 and J2's explicit deferral. Do not leave a retained table referencing a missing parent. |

The two `p2_ladder` tables stay: migration 084 seeds rows, and their drop remains the owner's decision.
No other group B/F table is added to this family.

## Implementation and guard

Each DROP has J2's exact `-- refuse-upgrade-if-rows: <table>` marker. `db/migrate.py` is unchanged.
Its existing `NonEmptyDropError` names the table and count and says nothing changed and no row was deleted.
The six one-row refusal tests verify the message, migration version, row counts, byte-identical file and absence of
companion files. A database two actual migrations behind with rows in two family tables is refused before the first
pending migration writes. Fresh builds and empty-family upgrades work. The exact-diff test verifies all 25 removed
objects, no additions, identical remaining SQL definitions, identical retained row multisets (including 084's seeded
ladder rows), clean integrity and clean foreign keys.

The registered constants `kinship_feature:ADMISSION_MIN_DISCOUNT_SHIFT` and
`shadow_components:COMPONENT_PROMOTION_MARGIN` stay at their existing values. Removing these would change parameter
manifests/registry refresh; deleting their unused consumers does not authorize changing that observable surface.
The live telemetry horizon constant also stays. No parameter registry or config file changes.

Reference generator/validator **source** lists lose source_exam_profiles and shadow_component_events. No generated
Reference file is edited or regenerated. The orchestrator must handle the six obsolete table notes during landing.

## Assertions and tests removed

- Delete all eight tests in `test_kinship_feature.py`: they exercise only the removed scoring, discount firewall,
  admission writer and cache. The kept model admission reader remains tested by `test_open_world_gate.py`.
- Delete `test_randomization_layer::test_outcome_window_anchored_to_next_spaced_cold_review`, the sole test of the
  deleted outcome-window API. All randomization/propensity assertions remain.
- Delete the three `test_shadow_components` component-promotion tests (emits evidence; insufficient evidence;
  does not beat incumbent). Keep prediction authority, monolithic chooser refusal and all telemetry/sync assertions.
- Delete `test_source_layer::test_contested_exam_profile_crud_remains_until_owner_telemetry`, the removed CRUD's test.
- In `test_doctor.py`, remove the source_exam_profiles seed and its entry in **three expected collections** (two
  count dictionaries, one warning entity set). Severity, stop-and-escalate and nonmutation assertions stay.
- In `test_open_world_gate.py`, replace the removed admission writer as setup with a historical admitted-model SQL
  row. **No assertion changes**: the live CLI still sees admission and still refuses enablement without its schema.
- In the 16 migration-diff files below, each existing exclusion of `J2_DROPPED_OBJECTS` becomes the union with the
  exact `J3_DROPPED_OBJECTS` set. No broader exemption and no changed expected definition. This accounts for an
  intentional schema removal, as J2 did. The new isolated migration test separately proves that exact set.
- New migration tests follow J2, adding retained-row multiset equality. The helper initially sorted by rowid, which
  fails for WITHOUT ROWID tables; it now compares Counters, preserving duplicate counts (ledger J3-1).
- Identity pins, identity shapes, all goldens, head-fixture assertions and the contiguous-number assertion are unchanged.

## Behaviour proof and limits

The claim is preservation of served/replayed learning behaviour on vaults admitted by the guard, not identical
schema metadata. An AST comparison against HEAD of every retained function in the seven changed source files
found **198 retained functions, zero changed bodies**. Removed functions have the caller proof above. The role
changes affect no DERIVED table, replayer or protected-table list. Identity pins and goldens are not regenerated.
The CLI admission-reader test uses an existing-model scenario so that deleting the writer does not erase coverage
of history that a real vault can still contain. Rebuild and golden results are below.

As in J2, schema-derived output deliberately changes: dataset-export omits three formerly empty RECEIPT JSONL
files (`familiarity_kernel_events`, `familiarity_kernel_features`, `shadow_component_events`) and has a new schema
hash; doctor omits the `source_exam_profiles` count key. A vault with rows in any dropped table is refused unchanged.
These are not claims of byte-identical output for every command or successful upgrades for every vault.
Owner-vault behaviour and P-shadow comparisons cannot be measured in this sandbox.

## Validation

All Python/tool commands use the prepared venv with this clean environment (no uv):

```sh
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" \
  CODEX_HOME="$PWD/.codex-scratch/codex" LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" \
  LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp" <command>
```

All test commands are sequential `python -m pytest -q -n 1 -p no:cacheprovider` followed by explicit files.
No full suite, sockets, GUI, network or model call. Scratch output is removed after recording results.

The explicit test groups and observed result lines:

1. `tests/test_identity_pins.py`: **370 passed in 17.33s**.
2. Family/callers: `tests/test_drop_dead_table_remainder_migration.py`, `tests/test_drop_dead_tables_migration.py`,
   `tests/test_open_world_gate.py`, `tests/test_randomization_layer.py`, `tests/test_shadow_components.py`,
   `tests/test_source_layer.py`, `tests/test_doctor.py`, `tests/test_table_roles.py`, `tests/test_migrations.py`:
   **4 failed, 118 passed, 1 skipped in 33.13s**. One failure was the new rowid helper bug, fixed and rerun in group 3;
   two need the fixture at 280; the contiguous-number test reports exactly the reserved `[278, 279]`.
3. Exact migration-diff tests: `tests/test_drop_dead_table_remainder_migration.py` plus
   `tests/test_ad1_migration.py`, `tests/test_ad23_migration.py`, `tests/test_approach_maps_schema.py`,
   `tests/test_help_assist_figures_migration.py`, `tests/test_help_assist_work_md_migration.py`,
   `tests/test_help_assists_schema.py`, `tests/test_learner_claim_application_migration.py`,
   `tests/test_learner_claim_superseded_migration.py`, `tests/test_library_asks_migration.py`,
   `tests/test_reader_ca2_fix_orchestrator.py`, `tests/test_reader_rw3b_migration.py`,
   `tests/test_reader_rw7a_migration.py`, `tests/test_retrieval_spaces_migration.py`,
   `tests/test_rw2d_receipts_migration.py`, `tests/test_section_coverage_migration.py`,
   `tests/test_t1_batch_origin_migration.py`: **1 failed, 94 passed in 63.47s**.
   Only failure: the new test requiring the tracked head fixture at 280. All 16 earlier migration diffs pass.
4. Rebuild/export/goldens: `tests/test_rebuild_orchestrator.py`, `tests/test_shadow_rebuild.py`,
   `tests/test_rebuild_equivalence.py`, `tests/test_rebuild_equivalence_review.py`,
   `tests/test_rebuild_history_appends.py`, `tests/test_rebuild_writes_no_grade_record.py`,
   `tests/test_rebuild_closed_row_answer.py`, `tests/test_collection_dataset.py`,
   `tests/test_effective_defaults_golden.py`, `tests/test_cli_help_snapshot.py`:
   **6 failed, 195 passed, 2 skipped in 103.87s**. All six failures need the fixture at 280 (below).

5. Final pins/structure/goldens: `tests/test_identity_pins.py`, `tests/test_architecture.py`,
   `tests/test_test_layout.py`, `tests/test_structure_ratchets.py`, `tests/test_table_review.py`,
   `tests/test_tracked_fixture_databases.py`, `tests/test_grade_application_golden.py`,
   `tests/test_due_queue_golden.py`, `tests/test_scheduler_golden.py`, `tests/test_activity_contract_extensions.py`:
   **2 failed, 433 passed in 68.89s**. Both failures were stale architecture registrations for removed code:
   five function-local edges and the kinship SQL-writer owner. Remove those exact registrations (a stricter
   ratchet, no assertion edits); architecture rerun recorded below. Identity pins passed again unchanged, as did
   defaults/CLI (group 4), grade-application, due-queue and scheduler goldens. No golden file changed.

6. `tests/test_architecture.py` after shrinking the inventories: **18 passed in 32.61s**.
7. `ruff check`: **All checks passed!** (the targeted changed-file check also passed).
8. `lint-imports --no-cache`: **Contracts: 55 kept, 0 broken.**
9. `git diff --check`: exit 0. Diff checks show no edits to the head fixture/README, CLAUDE.md, golden files or
   generated Reference tree. Source caller/schema audits and the AST preservation check are described above.

All source changes were present for the second identity-pin run; no pin moved. No source commit was made, so there
was no per-commit rerun boundary. Commits, the fixture update and reference generation are explicitly delegated to
the orchestrator by the task's sandbox rules; no attempt was made to bypass the read-only index.

## Landing work and checks not runnable here

**Need the fixture at 280** (or the final renumbered head), not changes to these assertions:

- `test_drop_dead_table_remainder_migration::test_the_head_fixture_holds_it_in_rollback_mode_without_the_tables`.
- `test_migrations::test_repository_carries_a_fixture_at_the_current_migration_head`.
- Six tests in `test_rebuild_orchestrator` fail with `UncoordinatedMigrationError` on an unupgraded fixture copy:
  `test_live_rebuild_failure_preserves_all_published_state`,
  `test_live_rebuild_completeness_failure_publishes_nothing`,
  `test_content_recalibration_replay_cannot_lose_its_ingest_lease_midway`,
  `test_umbrella_accounts_for_every_raw_attempt_and_records_one_receipt`,
  `test_golden_projection_survives_one_umbrella_rebuild_exactly_and_stale_rows_clear`,
  `test_same_version_full_rebuild_is_semantically_idempotent_on_golden_fixture`.

`test_migrations::test_the_migration_files_are_contiguous_from_the_oldest_to_the_head` needs the reserved 278/279
branch first (or renumbering). Do not add these numbers to the historical skip set.

The fixture database and README are untouched, as explicitly required. Rebuild tests that depend on that fixture
are **not green yet**; no all-vault equivalence claim is made. Owner copies, backup/size measurements, GUI rendering,
socket/browser/bubblewrap tests, and live/paid model calls are not runnable here and were not attempted.
No run was killed. The full suite and vault reference generation were intentionally not run.

The orchestrator's landing lane must:

1. Resolve the migration gap **before** applying this branch to a vault; commit with the required co-author trailer.
2. Back up and upgrade the tracked head fixture using CLAUDE.md's backup-API procedure, update its README, then
   rerun the eight fixture-dependent tests above and the contiguous-number check.
3. On backup-API copies of every owner vault to be upgraded, count the six tables before the upgrade. A nonzero
   count means stop and preserve the rows, not empty the table to pass the guard. Record bytes, page_count and
   freelist_count before/after; run coordinated upgrade, integrity/foreign-key checks, doctor and P-shadow comparisons.
4. Remove the six obsolete generated table notes and regenerate/validate vault references once on the landing tip.

## Files by logical change

- Guarded schema removal (new): `migrations/280_drop_dead_table_remainder.sql`,
  `tests/drop_dead_table_remainder_migration_helpers.py`, `tests/test_drop_dead_table_remainder_migration.py`.
- Retire APIs/roles/telemetry: `src/learnloop/db/stores/source_documents.py`, `src/learnloop/db/table_roles.py`,
  `src/learnloop/ops/doctor.py`, `src/learnloop/scheduling/controller_store.py`,
  `src/learnloop/scheduling/kinship_feature.py`, `src/learnloop/scheduling/randomization_layer.py`,
  `src/learnloop/scheduling/shadow_components.py`.
- Corresponding tests: delete `tests/test_kinship_feature.py`; edit `tests/test_doctor.py`,
  `tests/test_open_world_gate.py`, `tests/test_randomization_layer.py`, `tests/test_shadow_components.py`,
  `tests/test_source_layer.py`. Tighten `tests/test_architecture.py`'s SQL-owner list and
  `tests/architecture_function_local_domain_imports.txt`'s frozen-edge inventory.
- Earlier schema-diff expectations: the 16 existing migration/schema test files named in validation group 3.
- Reference tooling source lists: `docs/learnloop-architecture-vault/_scripts/db_generate_reference.py`,
  `docs/learnloop-architecture-vault/_scripts/db_validate_reference.py`.
- Record: new `docs/reviews/refactor-j3.md`, `docs/reviews/refactor-status.md` (J3 row only),
  `docs/reviews/refactor-bug-ledger.md` (J3-1).

