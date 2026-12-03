# Refactor J3: drop the next approved dead-table family

Branch `refactor/j3-table-drops`. The first build (a Codex worker, commit `f34c926b12`) was on
`a7810f08a6` (`mvp-0.79`, migration head 277); the landing preparation (Opus, section "Landing preparation and
review" at the end) merged origin/main at `cbcb52eead`, renumbered the migration, reviewed the diff, removed one
module the build left without a caller (J3-2), upgraded the head fixture and ran the owner-copy checks.

Migration **278**, `drop_dead_table_remainder`, removes six tables and their 19 indexes/autoindexes (25 objects).
It was built as 280 while 278 and 279 were reserved for another branch; nothing on main holds either, so it became
the next after main's 277 (file name and header only: tests discover it by name, and no test or script names the
number). No algorithm tag or configuration changes.

The sections from "Per-table proof" to "Files by logical change" are the first build's record, kept as written
except where the landing preparation says otherwise; read "280" there as 278.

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


## Landing preparation and review (2026-12-02)

Done in this worktree by an Opus implementer acting as the diff's reviewer; no push.

**Merge and renumbering.** `git merge origin/main` (`cbcb52eead`, `mvp-0.79`, head 277) merged cleanly: no unmerged
path, no conflict marker; the ledger and status files auto-merged (the J3-1 row, appended into the WB3 section by the
merge, now has its own section). The branch touched no generated note or golden. `git mv` 280 to
`278_drop_dead_table_remainder.sql` and the header's "reserved" line dropped; no test, helper, record tool or script
named 280 (the tests find the migration by name and its predecessors from `discover_migrations()`).

**Per-table verdicts, re-proved on the merged tree.** A literal search for each table name, and for the partial names
(`familiarity_kernel`, `shadow_component`, `lapse_episode`, `exam_profile`, `outcome_window`) over `src` (with the
sidecar and phone host), `scripts`, `apps`, `tests` and the vault's scripts finds no SQL against any of the six outside
migrations 001-277 and the new migration's tests. The hits that remain are unrelated: `exam_profile` is the synthesis
context's in-memory dict (`content/synthesis/exam_profile.py`), and `activity_card_state.lapse_episode_id` is a
plain column (migration 075, no `REFERENCES`; no caller passes a value, so it stays NULL). Main's newer code
(workbench v3, K9.17, structured contracts) names none of them. Dynamic imports (`import_module` in `ai/__init__`,
the pipeline job registry, the scoreboard, the valuation) name no removed module or function, and no config key, CLI
command (`tests/cli_surface.json` unchanged) or sidecar handler does. On the head fixture `PRAGMA foreign_key_list`
over every table finds no foreign key into the six, and no view or trigger names them.

| Table | Verdict |
|---|---|
| `controller_outcome_windows` | Droppable. Its three store functions and the `randomization_layer` wrapper had only the deleted test as caller. |
| `familiarity_kernel_events` | Droppable. Written only by `ensure_model` and `_append_kernel_event`, both reached only from the removed scoring and admission chain; the kept CLI gate reads `familiarity_kernel_models` alone. |
| `familiarity_kernel_features` | Droppable. `_cache_feature`/`cached_feature` served only `score_kinship` and `consulted_discount`, which had no `src` caller. |
| `shadow_component_events` | Droppable. `promote_component`, `_append_component_event`, `component_events` were test-only; state sync's `retire_expired_telemetry` touches `composed_selector_telemetry_horizons` only. |
| `source_exam_profiles` | Droppable. The store CRUD had only its legacy test; the doctor's deprecated-table count was the one reader (telemetry for this very retirement; ADR-010), replaced by the guard and the owner-copy counts below. No frontend or sidecar reads `deprecated_table_row_counts`. |
| `lapse_episodes` | Droppable. No reader or writer at all; its one foreign key points out to the kept `card_lineages`. |
| `progression_policy_versions` | Untouched (role, indexes, rows): it is the parent of the retained `activity_family_authoring`. J4. |
| `p2_ladder_*` (two) | Untouched: migration 084 seeds them; their drop is the owner's call. |

**Removed code was unreached; one more module was.** The build's deletions check out against the callers above. It
left `src/learnloop/sim/kinship_admission.py` with no importer: its one caller was the removed
`kinship_feature.run_admission_gate` (function-local import), it was named only in an import-linter ignore, and its
docstring pointed at the removed `_default_judge`. Deleted with its `pyproject.toml` ignore (ledger J3-2); nothing
tested it except through the deleted kinship tests. The registered constants `ADMISSION_MIN_DISCOUNT_SHIFT` and
`COMPONENT_PROMOTION_MARGIN` stay, as the build said: `parameter_registry.refresh` hashes every registered entry
into the vault's parameter manifest, so removing them would move that hash; the registry's comments now say so.

**The 13 deleted tests.** Eight in `test_kinship_feature.py` called `score_kinship`, `ensure_model`,
`consulted_discount` and `run_admission_gate` (removed); the kept readers they also touched (`model_row`,
`is_admitted`, `active_model_id`) are exercised by `test_open_world_gate.py`'s two condition-six tests, whose setup now
inserts an admitted model row directly, with no assertion changed. One `test_randomization_layer` test used only the
outcome-window API, three `test_shadow_components` tests only `promote_component`/`component_events`, one
`test_source_layer` test only the exam-profile CRUD. Each removed only coverage of removed code.

**Inventories and doctor.** `REGISTERED_SQL_OWNERS` counts SQL *writers*; `kinship_feature.py` now only reads, so its
removal is required by the idle-owner check. The five function-local edges removed from
`architecture_function_local_domain_imports.txt` are exactly the imports inside the removed functions. The doctor's
deprecated list keeps `source_locator_schemes`; the three expected collections in `test_doctor.py` lost only the
`source_exam_profiles` entry.

**Guard and refusal.** Unchanged J2 code (`NonEmptyDropError`, raised before the first pending migration writes). The
six one-row tests assert the plain message ("was not upgraded … still hold rows: <table> (1 row). Nothing was changed
and no row was deleted …"), the version, the counts, byte-identical bytes and no companion file; the older-database
test shows the refusal comes before an earlier pending migration applies.

**Export and schema hash.** `substrate/dataset.py` exports every RAW_LEDGER and RECEIPT table, so the three RECEIPT
files (`familiarity_kernel_events`, `familiarity_kernel_features`, `shadow_component_events`) are no longer written;
they were empty. `schema_sha256` is computed over the snapshot's `sqlite_master` and only written to the manifest;
nothing compares it, and every migration moves it. Neither touches an upgrade.

**Head fixture.** Rebuilt from origin/main's tracked 277 file (blob `d301ffa66f`, identical on the branch) by the
"Adding a migration" procedure: `[278]` applied under `UPGRADE_SCRATCH_COPY`, 25 objects removed, none added, no
remaining definition changed, only `schema_migrations` rows changed, integrity ok, foreign keys clean, rollback mode,
no companions; README section added. Fail-first: with the 277 file the eight tests the build listed fail
(the new fixture test, `test_migrations`' head check, the six `test_rebuild_orchestrator` cases); with the 278 file
all 59 tests in those three files pass.

**Owner copies (counts only).** Backup-API copies of the owner's three floor vaults (`linear_algebra`, `probability`,
`arxiv_v2`, made Nov 12 at mvp-0.58, schema 255; not the live vaults) under gitignored `fixtures-local/`. Before
migrating, every one of the six tables, `progression_policy_versions` and `activity_family_authoring` held **0 rows in
all three copies**, so the guard would admit them. `learnloop upgrade` took each from mvp-0.58 to mvp-0.79 (schema
278) with exit 0; the six tables are gone, `integrity_check` ok and `foreign_key_check` empty on each; `doctor` reports
no `sqlite:` issue (its errors are the copies' content and layout findings, the same kinds as before this step). The
owner-lane tests in `test_migrations.py` (every fixture upgrades with clean foreign keys), `test_migrate_fresh.py`,
`test_doctor.py`, `test_collection_dataset.py` and the new migration test passed with `LEARNLOOP_OWNER_VAULTS` set
(151 passed, 2 skipped for the retired `arxiv` and `conic-sections`). The copies were deleted. The live vaults were not
opened: the owner's own upgrade is where the guard meets them.

**Targeted gate at the landing preparation's tip** (every run in a 5G scope through an isolated environment; no full
suite: `scripts/affected_tests.py --base origin/main` answers "full suite" for a migration, and the changed `src`
files alone reach 1,497 test files). Core list, 92 files at `-n 6` (the new and J2 migration tests, the 16 earlier
migration-diff tests, `test_migrations`, `test_migrate_fresh`, `test_rebuild_*`, `test_shadow_rebuild`,
`test_doctor`, `test_table_roles`, `test_table_review`, `test_tracked_fixture_databases`, `test_public_tip_guards`,
`test_sqlite_file_copies`, `test_architecture`, `test_test_layout`, `test_identity_pins`,
`test_retired_config_identities`, `test_structure_ratchets`, `test_cli_help_snapshot`,
`test_effective_defaults_golden`, `test_collection_dataset`, `test_coordinated_migrations`, `test_upgrades`, the
grade-application, due-queue and scheduler goldens, the changed modules' tests): **1927 passed, 4 skipped**. Every
other test file naming a changed module, the doctor, the dataset export, state sync or the table roles, 241 files in
three chunks at `-n 4`: **1774 passed, 12 skipped; 1767 passed, 19 skipped; 898 passed, 6 skipped**. No identity pin
moved and no golden changed. `ruff check` clean; `lint-imports --no-cache` 55 kept, 0 broken;
`check_gate_partition.py` 35,887 landing + 66 arc-close, each once. The vault references were regenerated once after
the source commits (the six table notes and the sim module's note go), all four validators pass, and a second run
changes nothing.

**Not verified here.** The full suite and the durability lane (the orchestrator's landing gate); the owner's live
vaults (only the Nov 12 floor copies were counted); P-shadow comparisons; any GUI.
