# Migration-head fixture

**Holds migration 285 (`285_evidence_order_and_submissions.sql`), the head.** The directory's name carries no number (since
refactor A2): a new migration upgrades `state.sqlite` here in place, in rollback mode, and adds a section below naming
the new head; no test or script changes for the number (`CLAUDE.md`, "Adding a migration"). Tests reach it
through `MIGRATION_HEAD_FIXTURE` in `tests/helpers.py`; `tests/test_migrations.py` checks that it holds the newest
file in `migrations/` and stays in rollback mode. Older sections below name the numbered directories it was renamed
from, as they were then.

## Lesson steps LS6b-1's evidence order and submission records (migration 285), `lessons/ls6b`, 2026-12-10

Upgraded in place (no rename) on main's 284 file (LS6a's, below) by the B1 procedure below:
`285_evidence_order_and_submissions.sql` (a nullable `evidence_seq` column with a partial unique index on each of
`reveal_events`, `reveal_judgment_inputs`, `lesson_checks` and `source_exposure_events`; three new append-only
RAW_LEDGER tables, `evidence_submissions` (with its `anchors_json`), `evidence_submission_help` (each row an ordinal
below its record's declared count) and `evidence_submission_applications`, with their
autoindexes, indexes, no-update, no-delete and no-replace triggers, the help table's closed-membership trigger, the
applications' own-record trigger and the writer fence's insert triggers on the records and the applications; a
trigger on each of the four ordered tables that gives a place once; and a
nullable `evidence_submission_id` column, a foreign key to the records, on `cold_submission_admissions`) applied through
`learnloop.db.migrate.apply_migrations` on a backup-API copy of the tracked 284 file, outside the checkout, under
`upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[285]` only; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok, `foreign_key_check` empty; the tracked file removed and
the copy written into its place with `backup_database`, no companion files. Compared with the 284 file: thirty-six
objects added (the three tables, their five autoindexes, eleven indexes, four new `evidence_seq` indexes among them, and
seventeen triggers), none removed; five definitions changed, each by its added column (`reveal_events`,
`reveal_judgment_inputs`, `lesson_checks`, `source_exposure_events`, `cold_submission_admissions`); every existing row
is unchanged in its existing columns (the four ordered tables and the admissions hold no row in this fixture), the new
tables are empty, and the only existing table whose rows changed is `schema_migrations` (gains 285). The file is
8,294,400 bytes (2,025 pages of 4,096, none on the freelist). Rebuilt the same day, after the implementation review,
from main's 284 file by the same procedure, when the help rows gained their ordinal (a constant-cost membership
check) and the records their `anchors_json` (`[285]` only, (0, 0, 0), header bytes 1/1, integrity ok, foreign keys
empty). Rebuilt again the same day, after the verification review, the same way, when the help rows' replace
guard came to cover their ordinal identity too and each ordered table gained its place-given-once trigger (`[285]`
only, (0, 0, 0), header bytes 1/1, integrity ok, foreign keys empty).

## Lesson steps LS6a's boundary debts and cold-submission receipts (migration 284), `lessons/ls6`, 2026-12-09

Upgraded in place (no rename) on main's 283 file (LS3's, blob `7a082643d9`, below) by the B1 procedure below:
`284_lesson_boundary_debts_and_cold_outcomes.sql` (the new WORKFLOW table `lesson_boundary_debts`, with its autoindex and
its index, no trigger and no writer fence; and two new append-only RECEIPT tables, `cold_submission_admissions` and
`cold_submission_dispositions`, each with two autoindexes, an index and its no-update and no-delete triggers, no writer
fence) applied through `learnloop.db.migrate.apply_migrations` on a backup-API copy of the tracked 283 file, outside the
checkout, under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[284]` only; `wal_checkpoint(TRUNCATE)`
(0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok, `foreign_key_check` empty; the tracked file
removed and the copy written into its place with `backup_database`, no companion files. Compared with the 283 file:
fifteen objects added (the three tables, their five autoindexes, their three indexes and the four append-only triggers),
none removed, no definition changed; the three new tables are empty (asserted by `tests/test_boundary_debts_migration.py`)
and the only existing table whose rows changed is `schema_migrations` (gains 284). The file is 8,200,192 bytes (2,002
pages of 4,096, none on the freelist). Rebuilt the same day, in the implementation review's fix round, from the same
283 file by the same procedure after 284 gained the admissions' stored comparison inputs and the third disposition
(`[284]` only, (0, 0, 0), header bytes 1/1, integrity ok, foreign keys empty, the same fifteen objects, the same size).

## Lesson steps LS3's outbox (migration 283), `lessons/ls3`, 2026-12-08

Upgraded in place (no rename) on main's 282 file (TE8a's, blob `838f046ba4`, below) by the B1 procedure below:
`283_lesson_inputs.sql` (the new WORKFLOW table `lesson_inputs`, the lesson outbox, with its autoindex and its two
indexes; no trigger and no writer fence) applied through `learnloop.db.migrate.apply_migrations` on a backup-API copy of
the tracked 282 file, outside the checkout, under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[283]` only;
`wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok,
`foreign_key_check` empty; the tracked file removed and the copy written into its place with `backup_database`, no
companion files. Compared with the 282 file: four objects added (the table, its autoindex and its two indexes), none
removed, no definition changed; the new table is empty (asserted by `tests/test_lesson_inputs_migration.py`) and the only
existing table whose rows changed is `schema_migrations` (gains 283). The file is 8,151,040 bytes (1,990 pages of 4,096,
none on the freelist).

## Teacher v2 TE8a's partial receipts and screens (migration 282), `teacher/te8a-open-lessons`, 2026-12-07

Upgraded in place (no rename) on main's 281 file (reveal adjudication's, blob `4482aca85b`, below) by the B1 procedure
below: `282_lesson_partial_receipts.sql` (two new append-only RECEIPT tables: `lesson_partial_receipts`, with its two
autoindexes, its index, its no-update and no-delete triggers and its writer-fence insert trigger; and
`lesson_delayed_screens`, with its two autoindexes, its no-update and no-delete triggers and its writer-fence insert
trigger) applied through `learnloop.db.migrate.apply_migrations` on a backup-API copy of the tracked 281 file, outside
the checkout, under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[282]` only; `wal_checkpoint(TRUNCATE)`
(0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok, `foreign_key_check` empty; the tracked file
removed and the copy written into its place with `backup_database`, no companion files. Compared with the 281 file:
thirteen objects added (the two tables, their four autoindexes, the one index, the four append-only triggers and the two
writer-fence triggers), none removed, no definition changed; both new tables are empty and the only existing table whose
rows changed is `schema_migrations` (gains 282). The file is 8,134,656 bytes (1,986 pages of 4,096, none on the
freelist). Rebuilt when the branch merged main at `034fb46dc7`; its earlier 282 file stood on main's 280 file.

## Reveal adjudication (migration 281), `decider/reveal-adjudication-stage1`, 2026-12-07

Rebuilt from origin/main's tracked 280 file at `cf8a42b4a1` (blob `cc66e457dd`, D8's, below) by the B1 procedure below:
`281_reveal_verdicts.sql` (the append-only `reveal_verdicts` table, now with its `seq` and `key_stated` columns and
the `no_input` and `budget_spent` statuses, its three autoindexes, item and learning-object indexes, its
replacing-insert guard refusing a reused `seq` as well; the append-only `reveal_judgment_inputs` and `reveal_watermarks`
tables with their autoindexes; the update, delete and replacing-insert guards of all three and their three
`writer_fence_<table>_insert` triggers) applied through `learnloop.db.migrate.apply_migrations` on a backup-API copy
outside the checkout under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[281]` only;
`wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty; the tracked file removed and the copy written into its place with `backup_database`, no
companion files. Compared with the 280 file: twenty-three objects added (three tables, six autoindexes, two indexes,
twelve triggers), none removed, none redefined, and the only table whose rows changed is `schema_migrations` (gains
281). The new tables are empty. The file is 8,101,888 bytes (1,978 pages of 4,096, none on the freelist). This rebuild
replaces the branch's earlier 281 files: the first (2026-12-06), whose table had neither column and no companion
tables, and the second (2026-12-07), whose status list lacked `budget_spent` and whose replacing-insert guard did not
compare `seq`.

## D8 input provenance (migration 280), `refactor/d8-provenance`, 2026-12-04

Upgraded in place (base: origin/main's tracked 279 file at `ffe95eac68`, blob `feeb94fcf8`, TE6's, below) by the B1 procedure
below: `280_diagnosis_input_captures.sql` (the append-only `diagnosis_input_captures` ledger with its two autoindexes
and its update, delete and replacing-insert guards; `text_write_provenance` gains the nullable `capture_id` and
`capture_selection_json`, an index on the first, a replacing-insert guard and the two guards that bind a
capture-backed record to recorded captures and fragments; five `writer_fence_<table>_insert` triggers) applied through
`learnloop.db.migrate.apply_migrations` on a backup-API copy outside the checkout under
`upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[280]` only; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and `foreign_key_check` empty; the tracked file removed
and the copy written into its place with `backup_database`, no companion files. Compared with the 279 file: fifteen
objects added (the table, its two autoindexes, the index, the eleven triggers), none removed, `text_write_provenance`
alone redefined (its two added columns), and the only table whose rows changed is `schema_migrations` (gains 280).
The new ledger is empty: historical captures are written by the successor's activation, never by the migration. The
file stays 8,097,792 bytes (1,977 pages of 4,096, 12 of them on the freelist). The branch first built this migration
as 279 on the 278 file; this rebuild on main's 279 replaces that one.

## Teacher TE6's generated delayed checks (migration 279), `teacher/te6-generated-delayed-checks`, 2026-12-02

Upgraded in place (no rename) on main's 278 file (refactor J3's, blob `b2885c8dbb`, below) by the B1 procedure below:
`279_teacher_te6_delayed_generated.sql` (`followup_generation_jobs.kind` and `generated_probe_items.source` gain
`lesson_delayed`, each table rebuilt with its index and append-only triggers recreated; the new append-only RECEIPT
table `lesson_delayed_checks` and the new append-only RAW_LEDGER table `lesson_delayed_sealed`, each with its index,
its no-update and no-delete triggers and its writer-fence insert trigger) applied through
`learnloop.db.migrate.apply_migrations` on a backup-API copy of the tracked 278 file, outside the checkout, under
`upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[279]` only; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok, `foreign_key_check` empty; the tracked file removed and
the copy written into its place with `backup_database`, no companion files. Compared with the 278 file: fourteen
objects added (the two tables, their four autoindexes, two indexes, four append-only triggers and two writer-fence
triggers), none removed, and the only changed definitions are the two rebuilt tables'. Both rebuilt tables were empty
here; the only table whose rows changed is `schema_migrations` (gains 279). The file stays 8,097,792 bytes (1,977
pages of 4,096, 19 of them on the freelist). The branch first built 279 on the 277 file; this rebuild on 278 replaces
that one.

## Refactor J3 (migration 278), `refactor/j3-table-drops`, 2026-12-02

Upgraded in place (base: origin/main's tracked 277 file at `cbcb52eead`, blob `d301ffa66f`, the same blob as the
branch's) by the B1 procedure below: `278_drop_dead_table_remainder.sql` (drops six empty tables no code reads or
writes any more: `controller_outcome_windows`, `familiarity_kernel_events`, `familiarity_kernel_features`,
`shadow_component_events`, `source_exam_profiles` and `lapse_episodes`; the upgrade refuses a database in which any
of them holds a row) applied through `learnloop.db.migrate.apply_migrations` on a backup-API copy outside the
checkout under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[278]` only; `wal_checkpoint(TRUNCATE)`
(0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and `foreign_key_check` empty; the tracked
file removed and the copy written into its place with `backup_database`, no companion files. Compared with the 277
file: twenty-five objects removed (the six tables, their ten autoindexes and their nine indexes), none added, no
remaining object's definition changed, and the only table whose rows changed is `schema_migrations` (gains 278). The
six tables were empty here. The file stays 8,097,792 bytes (1,977 pages of 4,096, 29 of them on the freelist, as
nothing in the procedure vacuums).

## Reader Workbench v3, FormulaDAG & Daily Adherence (migration 277), `feat/workbench-v3-adherence`, 2026-12-01

Upgraded in place (base: origin/main's tracked 276 file, blob `eb81ad34f3`, the same blob as the branch's base) by the
B1 procedure below: `277_wb3_reader_workbench_v3_and_adherence.sql` (ten new tables: `source_symbol_defs`,
`source_formula_dags`, `source_section_scaffolds`, `reading_path_section_passes`, `pad_block_syncs`, `pad_lenses`,
`adherence_pause_days`, `session_cliffhangers`, `item_deferrals`, `attempt_reactions` with append-only guards and
indexes; columns on `desks` and `companion_exchange_context`; widened CHECK constraints on `desk_windows`,
`pad_block_versions` and `source_annotation_versions`) applied through `learnloop.db.migrate.apply_migrations` on a
backup-API copy outside the checkout under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[277]` only;
`wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok,
`foreign_key_check` empty; the tracked file removed and the copy written into its place with `backup_database`, no
companion files. Rebuilt when the branch merged origin/main (the tag became mvp-0.78; the schema is unchanged): its
`sqlite_master` is identical to the branch's first build of this file. The file is 8,097,792 bytes.

## The writer fence's further writes (migration 276), `refactor/writer-fence-round-2` (ledger WF-R2, WF-R6, WF-R8, WF-R9), 2026-11-25

Upgraded in place (no rename; base: the writer fence's head 275) by the B1 procedure below:
`276_writer_fence_more_writes.sql` (five `writer_fence_<table>_<event>` triggers: `plan_presentations`,
`probe_presentations` and `grade_adjudications` inserts, and a Reader section's first completion on
`reader_section_progress`, insert and update) applied through `learnloop.db.migrate.apply_migrations` on a backup-API
copy of the tracked 275 file, outside the checkout, under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied
`[276]` only; `wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok,
`foreign_key_check` empty; the tracked file removed and the copy written into its place with `backup_database`, no
companion files. Compared with the 275 file: five triggers added, nothing removed or redefined, and the only table
whose rows changed is `schema_migrations` (gains 276). The file is 7,929,856 bytes.

## The writer fence (migration 275), `refactor/writer-fence` (ledger L42-R2), 2026-11-25

Upgraded in place (no rename; base: the lesson-weight replay inputs' head 274) by the B1 procedure below:
`275_writer_fence.sql` (the one-row `writer_fence` table, its delete guard `writer_fence_no_delete`, and eleven
`writer_fence_<table>_<event>` triggers fencing the tag-dependent writes) applied through
`learnloop.db.migrate.apply_migrations` on a backup-API copy of the tracked 274 file, outside the checkout, under
`upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[275]` only; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok, `foreign_key_check` empty; the tracked file removed and
the copy written into its place with `backup_database`, no companion files. Compared with the 274 file: thirteen
objects added (the table, its delete guard and the eleven fence triggers), nothing removed or redefined, and the only
table whose rows changed is `schema_migrations` (gains 275). `writer_fence` is empty: its row is written by a vault's
first fence-aware activation, never by the migration. The file is 7,925,760 bytes.

## Lesson-weight replay inputs (migration 274), `teacher/te5-consolidation` (L4-2, built as mvp-0.71, now mvp-0.72), 2026-11-24

Upgraded in place (no rename; base: the probe router's continuation head 273) by the B1 procedure below:
`274_attempt_grade_curves.sql` (the append-only `attempt_grade_curves` table, its three guard triggers, the replacement
guard refusing an existing rowid as well as an existing key, and its primary key's autoindex; redone from the 273 file
after the review fix round changed that guard) applied through `learnloop.db.migrate.apply_migrations` on a backup-API copy of the tracked 273 file,
outside the checkout, under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[274]` only;
`wal_checkpoint(TRUNCATE)`, `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok, `foreign_key_check` empty;
the tracked file removed and the copy written into its place with `backup_database`, no companion files. Compared with
the 273 file: five objects added (the table, `attempt_grade_curves_no_delete`, `_no_replace`, `_no_update` and
`sqlite_autoindex_attempt_grade_curves_1`), nothing removed or redefined, and the only table whose rows changed is
`schema_migrations` (gains 274). The new table is empty: the curves of history are frozen by the upgrade's activation,
never by the migration. The file is 7,913,472 bytes.

## The probe router's continuation (migration 273), `refactor/g2-fix-2`, 2026-11-24

Upgraded in place (no rename; base: the Reader's retirement head 272) by the B1 procedure below:
`273_probe_episode_router_stop.sql` (`probe_episodes.completion_reason` gains `'router_stop'`, the table rebuilt with
its three indexes; 272 touched no part of `probe_episodes`) applied through `learnloop.db.migrate.apply_migrations` on
a backup-API copy of the tracked 272 file, outside the checkout, under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which
applied `[273]` only; `wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check`
ok, `foreign_key_check` empty; the tracked file removed and the copy written into its place with `backup_database`, no
companion files. Compared with the 272 file: nothing added or removed, `probe_episodes` alone redefined (its indexes
recreated with the same definitions), and the only table whose rows changed is `schema_migrations` (gains 273). The
file is 7,913,472 bytes.

## Reader workbench v2, the Reader's retirement (migration 272), `reader/rd-retire-extraction`, 2026-11-24

Upgraded in place (no rename; base: the inline checks' fix round's head 271) by the B1 procedure below:
`272_reader_workbench_preparing_windows.sql` (`desk_windows.kind` gains `'preparing'`, the table rebuilt with its
index; 271 touched no part of `desk_windows`) applied through `learnloop.db.migrate.apply_migrations` on a backup-API
copy of the tracked 271 file, outside the checkout, under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied
`[272]` only; `wal_checkpoint(TRUNCATE)`, `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok,
`foreign_key_check` empty; the tracked file removed and the copy written into its place with `backup_database`, no
companion files. Compared with the 271 file: nothing added or removed, `desk_windows` alone redefined, and the only
table whose rows changed is `schema_migrations` (gains 272). The file is 7,909,376 bytes. (The branch first numbered
it 271; it was renumbered when the inline checks' fix round's 271 landed first.)

## Reader workbench v2 inline checks' fix round (migration 271), `reader/rd7-fix-backend`, 2026-11-24

Upgraded in place (no rename; base: the inline checks' head 270) by the B1 procedure below:
`271_reader_workbench_inline_checks_fix.sql` (five columns on `check_administrations`, the replacing-insert guard
`check_administrations_no_replace`, and `check_veil_sets_no_replace` and `video_chapters_no_replace_decided` recreated
to refuse an explicit-rowid replacement) applied through `learnloop.db.migrate.apply_migrations` on a backup-API copy
of the tracked 270 file, outside the checkout, under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[271]`
only; `wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok,
`foreign_key_check` empty; the tracked file removed and the copy written into its place with `backup_database`, no
companion files. Compared with the 270 file: the five columns and one trigger added, two triggers redefined, nothing
removed, and the only table whose rows changed is `schema_migrations` (gains 271). The file is 7,901,184 bytes.

## Reader workbench v2 inline checks (migration 270), `reader/rd7a-inline-checks-backend`, 2026-11-23

Upgraded in place (no rename; base: the pen fix round's head 269) by the B1 procedure below:
`270_reader_workbench_inline_checks.sql` (`check_administrations` and `check_veil_sets` with their indexes and
triggers, and the video chapters' replacement guard `video_chapters_no_replace_decided`) applied through
`learnloop.db.migrate.apply_migrations` on a backup-API copy of the tracked 269 file, outside the checkout, under
`upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[270]` only; `wal_checkpoint(TRUNCATE)`,
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok; the tracked file removed and the copy written into its
place with `backup_database`, no companion files. Compared with the 269 file: 270's objects added, nothing removed or
redefined, and the only table whose rows changed is `schema_migrations` (gains 270). The file is 7,901,184 bytes.

## Pen and ink fix round (migration 269), `reader/rd8fix`, 2026-11-23

Upgraded in place (no rename; base: the second workbench batch, head 268) by the B1 procedure below:
`269_ink_transcriptions_guard.sql` (the replacing-INSERT guard of `ink_transcriptions` recreated to refuse an insert
meeting either of its keys) applied through `learnloop.db.migrate.apply_migrations` on a backup-API copy of the
tracked 268 file, outside the checkout, under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[269]` only;
`wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty; the tracked file removed and the copy written into its place with `backup_database`, no
companion files. Compared with the 268 file: no object added or removed, one definition changed (the trigger
`ink_transcriptions_no_replace`), and the only table whose rows changed is `schema_migrations` (gains 269). The file
stays 7,860,224 bytes. (This fix round first numbered it 270; it was renumbered before landing so no gap reaches
main, and redone from the tracked 268 file.)

## Reader workbench v2 suggested video chapters (migration 268), `reader/rd10-video-carried`, 2026-11-23

Upgraded in place (no rename; base: the tracked 267 file of `reader/rd8a-pen-ui` at `ca1ad9d240`) by the B1 procedure
below: `268_reader_workbench_video_chapters.sql` (one new table, `video_chapters` WORKFLOW, a chapter decided once and a
decided chapter kept by trigger, empty here) applied through `learnloop.db.migrate.apply_migrations` on a backup-API
copy outside the checkout under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[268]` only;
`wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty; the tracked file removed and the copy written into its place with `backup_database`, no
companion files. Compared with the 267 file: 5 objects added (the table, its autoindex, one index and two triggers), no
existing definition changed, and the only existing table whose rows changed is `schema_migrations` (gains 268). The
file grows from 7,847,936 to 7,860,224 bytes.

## Reader workbench v2 pen and ink (migration 267), `reader/rd8a-ink-backend`, 2026-11-23

Upgraded in place (no rename; base: main at `ba7884c102`, head 266) by the B1 procedure below:
`267_reader_workbench_ink.sql` (two new tables, `ink_strokes` RAW_LEDGER, owned by an ink block, an annotation or a
source's reading (`owner_kind` `'block'`, `'annotation'`, `'source'`), and `ink_transcriptions` RECEIPT (a block's or an
annotation's only), each refusing UPDATE, DELETE and a replacing INSERT by trigger, both empty here; rebuilt the same
day from the tracked 266 copy after the migration, not yet landed, gained the `'source'` owner) applied through
`learnloop.db.migrate.apply_migrations` on a backup-API copy outside the checkout under
`upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[267]` only; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and `foreign_key_check` empty; the tracked file removed
and the copy written into its place with `backup_database`, no companion files. Compared with the 266 file: 12 objects
added (the two tables, three autoindexes, one index and six triggers), no existing definition changed, and the only
table whose rows changed is `schema_migrations` (gains 267). The file grows from 7,831,552 to 7,847,936 bytes.

## Reader workbench v2 scratchpads (migration 266), `reader/rd4a-pads-backend`, 2026-11-23

Upgraded in place (no rename; base: main at `b495b1e67f`, head 265) by the B1 procedure below:
`266_reader_workbench_pads.sql` (five new tables, `pad_block_submissions` RAW_LEDGER, `carried_questions` WORKFLOW,
`carried_question_events` RAW_LEDGER, `pad_proposals` RECEIPT and `proposal_labels` RAW_LEDGER, the append-only ones
refusing UPDATE, DELETE and a replacing INSERT by trigger, all empty here; `learner_text_gaps.source_kind` and
`learner_text_gap_jobs.source_kind` gain `pad_text` and `learner_text_gap_reversals.reversal` gains `superseded` and
`retracted`, each table rebuilt with every row, index and trigger kept) applied through
`learnloop.db.migrate.apply_migrations` on a backup-API copy outside the checkout under
`upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[266]` only; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and `foreign_key_check` empty; the tracked file removed
and the copy written into its place with `backup_database`, no companion files. Compared with the 265 file: 28 objects
added (the five tables, six autoindexes, five indexes and twelve triggers), three existing definitions changed (the
three rebuilt tables, in their CHECK alone), and the only table whose rows changed is `schema_migrations` (gains 266).
The file grows from 7,737,344 to 7,831,552 bytes.

## Refactor D8 gap 3 (migration 265), `refactor/d8-mastery-seed`, 2026-11-22

Upgraded in place (no rename; base: main at `54be27df69`, head 264, after the merge that brought the Reader workbench
v2 fix round's 264 under it) by the B1 procedure below: `265_mastery_seed_inputs.sql` (one new table, `mastery_seed_inputs`, RAW_LEDGER,
one row per learning object with the claims its mastery was first seeded from, empty here: nothing is backfilled by
the migration, and the fixture is at `mvp-0.6`, below the tag whose upgrade reconstructs legacy rows) applied through
`learnloop.db.migrate.apply_migrations` on a backup-API copy outside the checkout under
`upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[265]` only; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and `foreign_key_check` empty; the tracked file removed
and the copy written into its place with `backup_database`, no companion files. Compared with the 264 file: two
objects added (the table and the autoindex of its TEXT primary key), no existing object's definition changed, and the
only existing table whose rows changed is `schema_migrations` (gains 265). Redone on main's 264 file after the fix
round landed first. The file grows from 7,729,152 to 7,737,344 bytes (two pages).

## Reader workbench v2 fix round (migration 264), `reader/rd0-fix-round`, 2026-11-22

Upgraded in place (no rename; base: main at `ca104b4983`, head 263, after the merge that brought D8 gap 2's 263 under it) by the B1 procedure below:
`264_reader_workbench_guards.sql` (five BEFORE INSERT guards refusing a replacing insert on 262's append-only tables;
one new table, `projection_initializations`, RECEIPT, append-only by three triggers, empty here; one partial
expression index on `interaction_events`) applied through `learnloop.db.migrate.apply_migrations` on a backup-API
copy outside the checkout under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[264]` only;
`wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty; the tracked file removed and the copy written into its place with `backup_database`, no
companion files. Compared with the 263 file: eleven objects added (the table, its autoindex, the index and eight
triggers), no existing object's definition changed, and the only table whose rows changed is `schema_migrations`
(gains 264). Redone on main's 263 file after D8 gap 2 landed first. The file is 7,729,152 bytes.

## Refactor D8 gap 2 (migration 263), `refactor/d8-retired-items`, 2026-11-22

Upgraded in place (no rename; base: main at `9a65a449d2`, head 262, after the merge that brought RD0's 262 under it) by
the B1 procedure below: `263_attempt_lifecycle_inputs.sql` (one new table, `attempt_lifecycle_inputs`, RAW_LEDGER, one
row per attempt with the required facet set its grade application read, a foreign key to `practice_attempts`, empty
here: nothing is backfilled by the migration, and the fixture is at `mvp-0.6`, below the tag whose upgrade
reconstructs legacy rows) applied through `learnloop.db.migrate.apply_migrations` on a backup-API copy outside the
checkout under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[263]` only; `wal_checkpoint(TRUNCATE)`
(0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and `foreign_key_check` empty; the tracked
file removed and the copy written into its place with `backup_database`, no companion files. Compared with the 262
file: two objects added (the table and the autoindex of its TEXT primary key), no existing object's definition
changed, and the only existing table whose rows changed is `schema_migrations` (gains 263). Redone on main's 262 file
after RD0 landed first. The file is 7,712,768 bytes (two pages more).

## Reader workbench v2 RD0 (migration 262), `reader/rd0-foundations`, 2026-11-22

Upgraded in place (no rename; base: main at `544a6d529a`, head 261, after the merge that brought D8's 261 under it) by the B1 procedure below:
`262_reader_workbench_foundations.sql` (ten new tables: `desks`, `desk_windows`, `pads` WORKFLOW; `desk_op_receipts`,
`pad_op_receipts` RECEIPT; `pad_block_versions`, `pad_block_anchors`, `companion_exchange_context` RAW_LEDGER,
append-only by trigger; `question_event_spans`, `learner_text_gap_spans` DERIVED, one replayer each; all empty here)
applied through `learnloop.db.migrate.apply_migrations` on a backup-API copy outside the checkout under
`upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[262]` only; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and `foreign_key_check` empty; the tracked file removed
and the copy written into its place with `backup_database`, no companion files. Compared with the 261 file: 41 objects
added (the ten tables, their eight autoindexes, twelve indexes and eleven triggers), no existing object's definition
changed, and the only table whose rows changed is `schema_migrations` (gains 262). Redone on main's 261 file after D8
landed first. The file is 7,704,576 bytes.

## Refactor D8 gap 1 (migration 261), `refactor/d8-same-second-order`, 2026-11-22

Upgraded in place (no rename; base: main at `533495a5c9`, head 260) by the B1 procedure below:
`261_attempt_application_order.sql` (one new table, `attempt_application_order`, RAW_LEDGER, one row per attempt
with its application sequence, a deferred foreign key to `practice_attempts`, empty here: nothing is backfilled by
the migration, and the fixture is at `mvp-0.6`, below the tag whose upgrade ranks legacy attempts) applied through
`learnloop.db.migrate.apply_migrations` on a backup-API copy outside the checkout under
`upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[261]` only; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and `foreign_key_check` empty; the tracked file removed
and the copy written into its place with `backup_database`, no companion files. Compared with the 260 file: two
objects added (the table and the autoindex of its `attempt_id` UNIQUE constraint; the INTEGER PRIMARY KEY has none),
no existing object's definition changed, and the only existing table whose rows changed is `schema_migrations`
(gains 261). The file stays 7,626,752 bytes: the new pages came from the freelist.

## Refactor J2 (migration 260), `refactor/j2-drop-dead-tables`, 2026-11-21

Upgraded in place (no rename; base: main at `ef403d953d`, head 259) by the B1 procedure below:
`260_drop_dead_tables.sql` (drops five empty tables no code reads or writes: `angle_inventories`,
`family_evidence_cap_policies`, `controller_constraint_manifests`, `controller_prequential_reports` and
`learner_theta`; the upgrade refuses a database in which any of them holds a row) applied through
`learnloop.db.migrate.apply_migrations` on a backup-API copy outside the checkout under
`upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[260]` only; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and `foreign_key_check` empty; the tracked file removed
and the copy written into its place with `backup_database`, no companion files. Compared with the 259 file: sixteen
objects removed (the five tables, their seven autoindexes and their four indexes), none added, no remaining object's
definition changed, and the only table whose rows changed is `schema_migrations` (gains 260). The five tables were
empty here. The file stays 7,626,752 bytes (1,862 pages of 4,096): the sixteen freed pages are on the freelist, as
nothing in the procedure vacuums.

## The first evening, step 5 (migration 259), `ux/first-evening-section-end`, 2026-11-21

Upgraded in place (no rename; base: `ux/first-evening-wording-and-wait` merged into the step's branch, head 258) by the
B1 procedure below: `259_reader_section_completion_cause.sql` (two nullable columns on `reader_section_progress`,
`completion_cause` and `completion_algorithm_version`, by `ALTER TABLE ... ADD COLUMN`; no backfill) applied through
`learnloop.db.migrate.apply_migrations` on a backup-API copy outside the checkout under
`upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[259]` only; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and `foreign_key_check` empty; the tracked file removed
and the copy written into its place with `backup_database`, no companion files. Compared with the 258 file: no object
added, one definition changed (`reader_section_progress`, its two new columns), and the only rows that changed are
`schema_migrations`'s (gains 259); every existing progress row reads NULL in both new columns.

## The first evening, step 6 (migration 258), `ux/first-evening-build-wait`, 2026-11-21

Upgraded in place (no rename; base: `ux/first-evening-next-practice` at `1ac9290577`, head 257) by the B1 procedure
below: `258_ingest_job_progress.sql` (one new table, `ingest_job_progress`, WORKFLOW, one row per ingest job, no
index of its own, empty here) applied through `learnloop.db.migrate.apply_migrations` on a backup-API copy outside the
checkout under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[258]` only; `wal_checkpoint(TRUNCATE)`
(0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and `foreign_key_check` empty; the tracked
file removed and the copy written into its place with `backup_database`, no companion files. Compared with the 257
file: two objects added (the table and its primary key's autoindex), no existing object's definition changed, and the
only existing table whose rows changed is `schema_migrations` (gains 258): nothing is backfilled.

## The first evening, step 3 (migration 257), `ux/first-evening-topic-work`, 2026-11-21

Upgraded in place (no rename; base: main at `5508b1a9bb`, head 256) by the B1 procedure below:
`257_reader_topic_question_work.sql` (one new table, `reader_topic_question_work`, WORKFLOW, one row per topic and
purpose, three indexes, empty here) applied through `learnloop.db.migrate.apply_migrations` on a backup-API copy
outside the checkout under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[257]` only;
`wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty; the tracked file removed and the copy written into its place with `backup_database`, no
companion files. Compared with the 256 file: six objects added (the table, its two autoindexes and its three
indexes), no existing object's definition changed, and the only table whose rows changed is `schema_migrations`
(gains 257): nothing is backfilled, no section stamp or queued job is touched.

## The first evening, step 2 (migration 256), `ux/first-evening-seen-spans`, 2026-11-20

Upgraded in place (no rename; base: main at `4e824350ba`, head 255) by the B1 procedure below:
`256_reader_seen_spans.sql` (two new tables, `reader_seen_spans` and `reader_section_ends`, WORKFLOW, append-only by
two triggers each, one index on the first, empty here) applied through `learnloop.db.migrate.apply_migrations` on a
backup-API copy outside the checkout under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[256]` only;
`wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty; the tracked file removed and the copy written into its place with `backup_database`, no
companion files. Compared with the 255 file: nine objects added (the two tables, their autoindexes, the index and the
four triggers), no existing object's definition changed, and the only table whose rows changed is `schema_migrations`
(gains 256): no passage is backfilled from `reader_section_progress`'s counts. The head holds 229 through 256.

## Refactor K3.5 (migration 255), `refactor/k3.5-apply-recovery`, 2026-11-12

Upgraded in place (no rename; base: main at `72ace2968a`, head 254) by the B1 procedure below:
`255_apply_intents_conflicted.sql` (rebuilds `apply_intents` temp-then-rename so `status` also admits `conflicted` and
`set_aside`, adds the nullable `conflict_json`, `conflicted_at` and `set_aside_at`, and recreates
`idx_apply_intents_status` unchanged) applied through `learnloop.db.migrate.apply_migrations` on a backup-API copy
outside the checkout under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[255]` only;
`wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty; written back with `backup_database`, no companion files. Compared with the 254 file: the
only object whose definition changed is the `apply_intents` table (it holds no rows here), and the only table whose
rows changed is `schema_migrations` (gains 255). The head holds 229 through 255.

## Arc B close fix round (migration 254), `refactor/arcB-review-fixes`, 2026-11-10

Upgraded in place (no rename; base: main at `e0aae08684`, head 253) by the B1 procedure below:
`254_decision_records_payload_retention.sql` (replaces the trigger `decision_records_no_update` with one that also
allows clearing `alternatives_json` and `facts_json` to their fixed placeholders on a row over a day old; no table,
column or index changes) applied through `learnloop.db.migrate.apply_migrations` on a backup-API copy outside the
checkout under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`, which applied `[254]` only; `wal_checkpoint(TRUNCATE)`
(0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and `foreign_key_check` empty; written back
with `backup_database`, no companion files. Compared with the 253 file: the only object whose definition changed is
that trigger, and the only table whose rows changed is `schema_migrations` (gains 254). The head holds 229 through 254.

## Refactor B1 (migration 253), `refactor/b1-decision-record`, 2026-11-10

Upgraded in place (no rename; base: main at `0f11cb1053`, head 252). `253_decision_records.sql` (one new table,
`decision_records`, RECEIPT, append-only by two triggers, four indexes, empty here; one nullable column,
`model_call_receipts.trace_id`, and its partial index) applied through `learnloop.db.migrate.apply_migrations` on a
backup-API copy of the tracked, sanitized `state.sqlite` outside the checkout, under `upgrade_allowance(UPGRADE_SCRATCH_COPY)`,
which applied `[253]` only; `wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check`
ok and `foreign_key_check` empty; the tracked file removed and the copy written into its place with `backup_database`, in
rollback mode, with no companion files. No row changes (only `schema_migrations` gains 253; every receipt's `trace_id`
stays NULL); the only existing object whose definition changed is the `model_call_receipts` table. The head holds 229
through 253.

## Refactor A2: the name loses its number, 2026-11-09

Renamed from `migration_head_252` with `git mv` (every file a pure rename; `state.sqlite` byte-identical, still in
rollback mode, header bytes 1/1, `integrity_check` ok). No migration applied. The head holds 229 through 252.

## Sanitized in storage S0 (2026-10-25)

`docs/specs/spec_storage_sync_v1.md` §7.2. This fixture holds **no third-party
text and none of the owner's words**. `scripts/sanitize_migration_head_fixture.py`
ran on a backup-API copy of the tracked fixture (migration head 220) and:

- replaced the YouTube transcript (`canonical-sources/raw/note_source_youtube_video_hvjkcmzfix8_…bin`,
  94 caption cues) with project-authored captions about parabolas
  (`scripts/sanitized_head_transcript.py`), keeping every cue's `start` and
  `duration` and the `video_id`, so the JSON shape and every `t=` locator are
  unchanged; regenerated the note from it in the same format; rewrote the
  quotes in the accepted ingest proposal (`proposed_patches.source_refs_json`)
  from the new captions at the same locators;
- reworded the focus-directrix concept description that had been copied
  from the video (`concepts/concepts.yaml` and its accepted proposal item);
- replaced the owner's six answers (`practice_attempts.learner_answer_md`)
  with synthetic answers of the same kind (same item, grade and mistake), and
  the grader text that quoted them (one `error_events.repair_plan_json`
  evidence, two `grading_evidence` rows);
- ran in one transaction with `secure_delete`, then `VACUUM` (earlier table
  rebuilds had left old rows in reused pages), checking that every row and
  rowid, `sqlite_master` and the applied migrations are unchanged, that
  `integrity_check` is ok and `foreign_key_check` empty, and that the journal
  mode is still DELETE (header bytes 1/1);
- swept every file, every text column and the database's raw bytes: no
  eight-word window of the old transcript and no old answer remains
  (`tests/fixtures/sanitized_head_sweep.json` holds only their hashes;
  `tests/test_public_tip_guards.py` repeats the sweep).

What stays is the *shape* of the six attempts (items, grades, order and times
on 2026-05-30 and 05-31), which the upgrade and replay tests replay, and the
note's ids, title and `content_hash` (an identity label from the original
capture, no longer the hash of the stored captions). The owner approves this
at S0's checkpoint (D6). Rebuilding the head for a new migration keeps the
sanitized content: apply the migration to a backup-API copy of this fixture,
as before.

## Recognition and effort RE0 (migration 252), landing of `capture/re0`, 2026-11-09

Renamed from `migration_head_251` at RE0's landing (base: main at `0a6e8bda4e`, head 251, merged into the branch).
`252_attempt_active_seconds.sql` (one nullable column, `practice_attempts.active_seconds INTEGER CHECK (active_seconds IS
NULL OR active_seconds >= 0)`, on a RAW_LEDGER table; no new table) applied through `learnloop.db.migrate.apply_migrations`
on a backup-API copy of the tracked, sanitized `migration_head_251/state.sqlite` outside the checkout, under the test-helper
upgrade allowance, which applied `[252]` only; `wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes
1/1), `integrity_check` ok and `foreign_key_check` empty; written into place from a backup-API copy in rollback mode, with no
companion files. No row changes (only `schema_migrations` gains 252; the six attempts' `active_seconds` stay NULL); the only
object whose definition changed is the `practice_attempts` table. The head holds 229 through 252.

## Instruct hand-off IH3 (migration 251), `instruct/handoff`, 2026-11-08

Renamed from `migration_head_250` on the instruct hand-off branch (base: IH2's commit on top of main at `ccb6573987`, head
250). Numbered 251 here; renumbered at landing if another migration lands first (the number lives in the migration's file
name, this directory's name, the head pins and `SCHEMA_HEAD` in the two reference scripts). `251_router_learner_preferences.sql`
(one new table, `router_learner_preferences`, RAW_LEDGER, append-only by two triggers, three indexes; empty here) applied through
`learnloop.db.migrate.apply_migrations` on a backup-API copy of the tracked, sanitized `migration_head_250/state.sqlite`
outside the checkout, under the test-helper upgrade allowance, which applied `[251]` only; `wal_checkpoint(TRUNCATE)`
(0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and `foreign_key_check` empty; written into
place from a backup-API copy in rollback mode, with no companion files. No row changes (only `schema_migrations` gains
251); no existing object's definition changed. The head holds 229 through 251.

## Phone V3 (migration 250), `phone/v3-probes`, 2026-11-07

Renamed from `migration_head_249` on phone V3's branch (base: main at `14b2ed09ab`, head 249). Numbered 250 while TE3b
lands in parallel; renumbered at landing if another migration lands first. `250_help_assists_phone_surface.sql`
(`help_assists` rebuilt temp-then-rename with the surface CHECK widened by `'phone_practice'`; the same 63 columns,
CHECKs, six indexes and two append-only triggers; the table is empty here) applied through
`learnloop.db.migrate.apply_migrations` on a backup-API copy of the tracked, sanitized `migration_head_249/state.sqlite`
outside the checkout, under the scratch-copy upgrade allowance, which applied `[250]` only; `wal_checkpoint(TRUNCATE)`
(0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and `foreign_key_check` empty; written into
place from a backup-API copy in rollback mode, with no companion files. No row changes (only `schema_migrations` gains
250); the only object whose definition changed is the `help_assists` table. The head holds 229 through 250.

## Teacher TE3a (migration 249), `ad/te3a-lesson-opportunity`, 2026-11-06

Renamed from `migration_head_248` at TE3a's landing (main at `23182034c6`, TE2 landed with migration 248; TE3a was
built on `5565bede25` as migration 248 and renumbered 249). `249_ad_lesson_opportunities.sql`
(`ad_reading_opportunities` rebuilt temp-then-rename with the kind CHECK widened by `'lesson'`; the same columns, keys,
indexes and append-only triggers; the table is empty here) applied through `learnloop.db.migrate.apply_migrations` on a
backup-API copy of main's tracked, sanitized `migration_head_248/state.sqlite` outside the checkout, under the
scratch-copy upgrade allowance, which applied `[249]` only; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and `foreign_key_check` empty; written into place from
a backup-API copy in rollback mode, with no companion files. No row changes (only `schema_migrations` gains 249). The
head holds 229 through 249.

## Teacher TE2 (migration 248), `teacher/te2`, 2026-11-06

Renamed from `migration_head_247` on TE2's branch (base: main at `5565bede25`).
`248_teacher_te2_sources.sql` (the CHECK rebuilds of `followup_generation_jobs.kind`, `generated_probe_items.source`,
`learner_text_gaps.source_kind` and `learner_text_gap_jobs.source_kind`, every row and id preserved; and
`lesson_episodes.refusal_reason` with its close-once trigger recreated) applied through
`learnloop.db.migrate.apply_migrations` on a backup-API copy of the tracked, sanitized
`migration_head_247/state.sqlite` outside the checkout, under the scratch-copy upgrade allowance, which applied
`[248]` only; `wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty; written into place from a backup-API copy in rollback mode, with no companion files. No
row changes (only `schema_migrations` gains 248). The head holds 229 through 248. If another branch lands 248 first,
this migration is renumbered and the head rebuilt from main's head the same way.

## Teacher TE2-log (migration 247), `teacher/te2-log`, 2026-11-05

Renamed from `migration_head_246` on TE2-log's branch (base: main at `c2e810f940`).
`247_lesson_episodes.sql` (two RECEIPT tables, `lesson_episodes` and `lesson_activity_intervals`, empty, with their
indexes and guards) applied through `learnloop.db.migrate.apply_migrations` on a backup-API copy of the tracked,
sanitized `migration_head_246/state.sqlite` outside the checkout, under the scratch-copy upgrade allowance, which
applied `[247]` only; `wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes 1/1),
`integrity_check` ok and `foreign_key_check` empty; written into place from a backup-API copy in rollback mode,
with no companion files. No row changes (only `schema_migrations` gains 247). The head holds 229 through 247. If
another branch lands 247 first, this migration is renumbered and the head rebuilt from main's head the same way.

## Router objective RO4 (migration 246), `router/ro4-objective`, 2026-11-05

Renamed from `migration_head_245` on RO4's branch (base: RO2's branch at `cf1019a3cf`).
`246_router_objective_traces.sql` (one append-only RECEIPT table, `router_objective_traces`, empty, with its two
indexes and its two guards) applied through `learnloop.db.migrate.apply_migrations` on a backup-API copy of the
tracked, sanitized `migration_head_245/state.sqlite` outside the checkout, under the scratch-copy upgrade allowance;
`wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty; written into place from a backup-API copy in rollback mode, with no companion files. No
row changes. The head holds 229 through 246.

At RO4's landing onto main (`d963f80952`: RO2 landed with its second pass, FG1d), rebuilt from main's tracked,
sanitized `migration_head_245/state.sqlite` (a backup-API copy outside the checkout) with `apply_migrations` under
the scratch-copy allowance, which applied `[246]` only: the traces table and the rebuild of `goal_contract_versions`
for the `use_weight_change` class (the head has no contract row, so none moved: 0 before, 0 after, the table's
columns identical); `wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes 1/1),
`integrity_check` ok, `foreign_key_check` empty, `router_objective_traces` empty; written into place from a
backup-API copy, with no companion files. Its schema and every table's row count match the branch's earlier build.

## Router objective RO2 (migration 245), `router/ro2-forecaster`, 2026-11-04

Renamed from `migration_head_244` on RO2's branch (base: RO1's landing branch at `248421272c`).
`245_history_forecaster.sql` (one append-only RECEIPT table, `ad_history_forecast_draws`, empty, with its
index and its two guards) applied through `learnloop.db.migrate.apply_migrations` on a backup-API copy of the
tracked, sanitized `migration_head_244/state.sqlite` outside the checkout, under the scratch-copy upgrade
allowance; `wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes 1/1), `integrity_check`
ok and `foreign_key_check` empty; copied into place with the backup API, with no companion files. No row
changes. The head holds 229 through 245.

At RO2's landing onto main (`79a1ce32a9`: RO1 and FG1d), main's tracked `migration_head_244/state.sqlite` is the
same blob as the one this head was built from (`929b55ae0e`; FG1d added no migration), so the head stands. Checked by
rebuilding it: a backup-API copy of main's 244 outside the checkout, `apply_migrations` under the scratch-copy
allowance applied `[245]` only, and its `iterdump` matches this file line for line except the one
`schema_migrations` row's `applied_at`.

## Router objective RO1 (migration 244), `router/ro1-interval`, 2026-11-04

Renamed from `migration_head_243` at RO1's landing onto main (FG1c took 242, RO0 243). `244_availability_time.sql` (three
nullable columns: `practice_attempts.received_at`, `received_at_source`, `derived_state_rebuilds.projection_switches_json`;
the backfill of imported exam rows from their ULID time) applied through `learnloop.db.migrate.apply_migrations` on a
backup-API copy of the tracked, sanitized `migration_head_243/state.sqlite` (main `90a2f430c9`) outside the checkout,
under the scratch-copy upgrade allowance; `wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header bytes 1/1),
`integrity_check` ok and `foreign_key_check` empty; copied into place with the backup API, with no companion files. The
six attempts are not exam imports, so the backfill wrote nothing and every new column is null. RO0's replaced update
guards are untouched (244 alters neither table). The head holds 229 through 244.

## Router objective RO0 (migration 243), `router/ro0-logging`, 2026-11-04

Renamed from `migration_head_242` at RO0's landing onto main (FG1c took 242). `243_router_objective_receipts.sql` (eight
additive columns on five older tables, three empty RECEIPT tables, and the update guards of `plan_presentations`,
`decision_objectives` and `decision_measurement_events` replaced with guards that allow RO0's one fill, landing ruling R1) applied
through `learnloop.db.migrate.apply_migrations` on a backup-API copy of the tracked, sanitized `migration_head_242/state.sqlite`
(main `d1a77ac634`) outside the checkout, under the scratch-copy upgrade allowance; `wal_checkpoint(TRUNCATE)`,
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and `foreign_key_check` empty; copied into place with the backup
API, with no companion files. No row changes. The head holds 229 through 243.

## Learner marks on hypotheses (migration 242), `followup/fg1c-marks`, 2026-11-04

Renamed from `migration_head_241`. `242_hypothesis_marks.sql` (three additive tables, empty) applied through
`learnloop.db.migrate.apply_migrations` on a backup-API copy of the tracked fixture, `PRAGMA journal_mode=DELETE`,
`integrity_check` ok, `foreign_key_check` empty, and copied into place with the backup API, with no companion files.
The head holds 229 through 242.

## Follow-up generate and serve (migration 241), `followup/fg1-generate-serve`, 2026-11-03

Renamed from `migration_head_240`. `241_followup_generate_serve.sql` (six additive tables, empty) applied through
`learnloop.db.migrate.apply_migrations` on a backup-API copy of the tracked fixture, `PRAGMA journal_mode=DELETE`,
`integrity_check` ok, `foreign_key_check` empty, and copied into place with the backup API, with no companion files.
The head holds 229 through 241.

## Data capture (migration 240), `data/capture-a1-a6`, 2026-11-03

Renamed from `migration_head_239` (`docs/reviews/data-capture-a1-a6.md`, ruling R5). Rebuilt from the tracked, sanitized
`migration_head_239/state.sqlite` (main `02f7cbec2d`): a backup-API copy outside the checkout with only
`240_data_capture.sql` (five append-only receipt tables, empty) applied through `learnloop.db.migrate.apply_migrations` under the
test suite's upgrade allowance, `wal_checkpoint(TRUNCATE)`, `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty, and copied into place with the backup API, with no companion files. The head holds 229 through 240.

## Mobile M2a (migration 239), `mobile/m2a`, 2026-11-03

Renamed from `migration_head_238` (`docs/reviews/mobile-m2a.md`). Rebuilt from the tracked, sanitized
`migration_head_238/state.sqlite` (main `42aeeec9ec`): a backup-API copy under `fixtures-local/` with only
`239_mobile_jobs.sql` (`mobile_jobs`, a workflow table, empty) applied through
`learnloop.db.migrate.apply_migrations` under the scratch-copy allowance (`UPGRADE_SCRATCH_COPY`), then
`wal_checkpoint(TRUNCATE)`, `journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty, and copied into place with the backup API, with no companion files. The head
holds 229 through 239. The data-capture stage renumbers to 240 at its own landing.

## Reader RW5c P1 (migration 238), `reader/rw5c-p1`, 2026-11-02

Renamed from `migration_head_237` (`docs/reviews/reader-rw5c-p1.md`). Rebuilt from
the tracked, sanitized `migration_head_237/state.sqlite` (main `aae65635b6`): a
backup-API copy under `fixtures-local/` with only `238_figure_source_checks.sql`
applied through `learnloop.db.migrate.apply_migrations` under the scratch-copy
allowance (`UPGRADE_SCRATCH_COPY`), then `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty, and copied into place with the backup API, with no
companion files. The head holds 229 through 238.

* 238 adds exactly its objects: `figure_source_checks` (RAW_LEDGER), its primary
  key's autoindex, `idx_figure_source_checks_figure` and the append-only triggers
  `figure_source_checks_no_update` and `figure_source_checks_no_delete`, with no row.

No other object changed definition and only `schema_migrations` gained a row
(238); every other table's rows are identical, so the sanitized content carries
over (every companion file is byte-identical).

## Reader RW5d P5 (migration 237), landing of `reader/rw5d-p5-prefetch`, 2026-11-02

Renamed from `migration_head_236` at P5's landing onto main
(`docs/reviews/reader-rw5d-p5-prefetch.md`, "Landing onto main"). The branch
built its migration as 236; follow-ups Nov 2's 235 and teacher TE1b's 236
landed first, so it is renumbered 237 and the branch's own rebuilds are
replaced. Rebuilt from main's tracked, sanitized
`migration_head_236/state.sqlite` (main `1d244af053`): a backup-API copy under
`fixtures-local/` with only `237_figure_prefetch.sql` applied through
`learnloop.db.migrate.apply_migrations` under the scratch-copy allowance
(`UPGRADE_SCRATCH_COPY`), then `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty, and copied into place with the backup API, with no
companion files. The head holds 229 through 237.

* 237 adds exactly its objects: `figure_prefetch_decisions` and
  `plan_usage_pauses` (RAW_LEDGER), their indexes (`plan_usage_pauses`' unique
  `hit_at` autoindex included) and append-only triggers, and the partial index
  `idx_figure_requests_prefetch_decision` on `figure_requests`, with no row.

Against main's 236 head no other object changed definition and only
`schema_migrations` gained a row (237); every other table's rows are
identical, so the sanitized content carries over (every companion file is
byte-identical to main's).

## Teacher TE1b (migration 236), landing of `teacher/te1b-router-suggestions`, 2026-11-02

Renamed from `migration_head_235` at TE1b's landing onto main
(`docs/reviews/teacher-te1b-router-suggestions.md`, "Landing onto main"). The
branch numbered its migration 236 from the start (follow-ups Nov 2's 235 landed
first), so 236 keeps its number and the branch's own rebuilds are replaced.
Rebuilt from main's tracked, sanitized `migration_head_235/state.sqlite` (main
`f9bc4254b3`): a backup-API copy under `fixtures-local/` with only
`236_router_lesson_suggestions.sql` applied through
`learnloop.db.migrate.apply_migrations` under the scratch-copy allowance
(`UPGRADE_SCRATCH_COPY`), then `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty, and copied into place with the backup API, with no
companion files. The head holds 229 through 236.

* 236 adds exactly its objects: `router_suggestion_responses` (RAW_LEDGER, no
  row), its primary-key autoindex, its index, its two partial UNIQUE indexes
  (one learner response and at most one reservation release per decision;
  landing ruling R2) and append-only triggers; and rebuilds `router_decisions`
  (its `decision_kind` CHECK gains `lesson_suggestion`; every row and id kept,
  the same indexes and triggers, no row in this fixture).

Against main's 235 head only those definitions changed and only
`schema_migrations` gained a row (236); every other table's rows are
identical, so the sanitized content carries over (every companion file is
byte-identical to main's).

## Follow-ups Nov 2 (migration 235), landing of `fix/followups-nov2`, 2026-11-02

Renamed from `migration_head_234` at the follow-ups' landing onto main
(`docs/reviews/followups-nov2.md`, "Landing onto main"). The branch built 235
on main's 231 head (`67c05ed37c`); RW5d P3's 232, curriculum C2b's 233 and
teacher TE1's 234 landed first, so 235 keeps its number and the branch's own
rebuilds are replaced. Rebuilt from main's tracked, sanitized
`migration_head_234/state.sqlite` (main `1a33bb5db3`): a backup-API copy under
`fixtures-local/` with only `235_learner_gap_unlinked_reversal.sql` applied
through `learnloop.db.migrate.apply_migrations` under the scratch-copy
allowance (`UPGRADE_SCRATCH_COPY`), then `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty, and copied into place with the backup API, with no
companion files. The head holds 229 through 235.

* 235 adds no object: it rebuilds `learner_text_gap_reversals` in place
  (temp-then-rename under `PRAGMA foreign_keys = OFF`, the FK-safe precedent of
  208, 212 and 231), whose `reversal` CHECK gains `unlinked` (C5 ruling R2: a
  gap read from a note that is no longer linked is set aside); the same
  columns, key, foreign key and append-only triggers, every row and id kept
  (this fixture holds no reversal).

Against main's 234 head only that definition changed and only
`schema_migrations` gained a row (235); every other table's rows are
identical, so the sanitized content carries over (every companion file is
byte-identical to main's).

## Teacher TE1 (migration 234), branch `teacher/te1-first-lesson`, 2026-11-02

Renamed from `migration_head_233` at TE1's landing
(`docs/reviews/teacher-te1-first-lesson.md`, "Landing onto main"; TE1's
migration was 230 on its branch and is renumbered 234 after learner
data-relax 2's 230, curriculum C5's 231, Reader RW5d P3's 232 and curriculum
C2b's 233). Rebuilt from main's tracked, sanitized
`migration_head_233/state.sqlite` (main `19c72752b3`): a backup-API copy under
`fixtures-local/` with only `234_teacher_lessons.sql` applied through
`learnloop.db.migrate.apply_migrations` under the scratch-copy allowance
(`UPGRADE_SCRATCH_COPY`), then `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty, and copied into place with the backup API, with no
companion files. The head holds 229 through 234.

* 234 adds exactly its objects: `lessons`, `lesson_turns`, `lesson_plans`
  (RAW_LEDGER), `lesson_turn_payloads` (WORKFLOW), `lesson_checks` and
  `lesson_receipts` (RECEIPT), `lesson_weight_state`, `lesson_weight_trace` and
  `confidence_calibration_state` (DERIVED, one replayer), their autoindexes,
  indexes and the ledger triggers, with no row (no lesson is in this fixture);
  and rebuilds `source_tool_calls` (its `caller_kind` CHECK gains `teacher`;
  the same columns, indexes and append-only triggers, every row kept: it has
  none here).

Against main's 233 head no other object changed definition and only
`schema_migrations` gained a row (234); every other table's rows are identical,
so the sanitized content carries over (every companion file is byte-identical
to main's).

## Curriculum C2b (migration 233), landing of `curriculum/c2b-vault-notes`, 2026-11-02

Renamed from `migration_head_232` at C2b's landing onto main
(`docs/reviews/curriculum-c2b-vault-notes.md`, "Landing onto main"). The
branch built 233 on main's 231 head (`6b9cb117ba`); RW5d P3's 232 landed
first, so 233 keeps its number and the branch's own rebuild is replaced.
Rebuilt from main's tracked, sanitized `migration_head_232/state.sqlite`
(main `947200afee`): a backup-API copy under `fixtures-local/` with only
`233_learner_notes_vault_origin.sql` applied through
`learnloop.db.migrate.apply_migrations` under the scratch-copy allowance
(`UPGRADE_SCRATCH_COPY`), then `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty, and copied into place with the backup API, with no
companion files. The head holds 229, 230, 231, 232 and 233.

* 233 adds no table: it rebuilds `learner_notes` in place (temp-then-rename
  under `PRAGMA foreign_keys = OFF`, the precedent of 208, 212 and 231), whose
  `origin` CHECK gains `vault`, whose `path` and `line` become nullable (a
  vault note has neither), and which gains `vault_ref_kind` (`annotation` |
  `capture`) and `vault_ref_id`, with CHECKs that a `vault` row carries its
  reference and any other row its path and line. The same index and
  append-only triggers; every row and id kept (the fixture holds no note).

Against main's 232 head only that definition changed and only
`schema_migrations` gained a row (233); every other table's rows are
identical, so the sanitized content carries over (every companion file is
byte-identical to main's).

## Reader RW5d P3 (migration 232), landing of `reader/rw5d-p3-figures-help`, 2026-11-01

Renamed from `migration_head_231` at P3's landing onto main
(`docs/reviews/reader-rw5d-p3-figures-help.md`, "Landing onto main"). The
branch built 232 on main's 230 head (`c0017b5740`); curriculum C5's 231
landed first, so 232 keeps its number and the branch's own rebuild is
replaced. Rebuilt from main's tracked, sanitized
`migration_head_231/state.sqlite` (main `de73fbda51`): a backup-API copy
under `fixtures-local/` with only `232_help_assist_figures.sql` applied
through `learnloop.db.migrate.apply_migrations` under the scratch-copy
allowance (`UPGRADE_SCRATCH_COPY`), then `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty, and copied into place with the backup API, with no
companion files. The head holds 229, 230, 231 and 232.

* 232 rebuilds `help_assists` (temp-then-rename under `foreign_keys = OFF`;
  no foreign key names it): `assist_kind` gains `figure`, `hint_kind` gains
  `explore_figure`, `request` gains `take_step`, and the nullable
  `figure_id TEXT` is added (set once: `help_assists_identity_fixed` is
  recreated with that clause), with the new index `idx_help_assists_figure`.
  This fixture holds no help_assists row, so no row moved.
* 232 also rebuilds `figure_predictions` (Codex review F7, F9;
  temp-then-rename; no foreign key names it): `extraction_id` becomes
  nullable, `assist_id TEXT` (the attempt's figure row) and
  `explained_at TEXT` (set once with the explanation) are added, the
  explanation trigger is recreated (it also fixes `assist_id`) and
  `idx_figure_predictions_assist` is new. This fixture holds no
  figure_predictions row.

Against main's 231 head only those definitions changed and only
`schema_migrations` gained a row (232); every other table's rows are
identical, so the sanitized content carries over (every companion file is
byte-identical to main's).

## Curriculum C5 (migration 231), branch `curriculum/c5-notes-as-learner-text`, 2026-11-01

Renamed from `migration_head_230` at C5's landing
(`docs/reviews/curriculum-c5-notes-as-learner-text.md`, "Landing onto main").
Rebuilt from main's tracked, sanitized `migration_head_230/state.sqlite` (main
`c0017b5740`, learner data-relax 2 landed): a backup-API copy under
`fixtures-local/` with only `231_learner_note_source_kind.sql` applied through
`learnloop.db.migrate.apply_migrations` under the scratch-copy allowance
(`UPGRADE_SCRATCH_COPY`), then `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty, and copied into place with the backup API, with no
companion files. The head holds 229, 230 and 231.

* 231 adds no object: it rebuilds `learner_text_gaps` and
  `learner_text_gap_jobs` in place (temp-then-rename under
  `PRAGMA foreign_keys = OFF`, the FK-safe precedent of 208 and 212), whose
  `source_kind` CHECKs gain `learner_note`; the same columns, keys, indexes and
  append-only triggers, every row and id kept.

Against main's 230 head only those two definitions changed and only
`schema_migrations` gained a row (231); every table's rows are identical, so the
sanitized content carries over (every companion file is byte-identical to
main's). No note text is in this fixture.

## Learner data-relax 2 (migration 230), branch `learner/data-relax-2`, 2026-11-01

Renamed from `migration_head_229` on the data-relax-2 branch
(`docs/reviews/learner-data-relax-2.md`). Rebuilt from main's tracked,
sanitized `migration_head_229/state.sqlite` (main `7401484f91`): a backup-API
copy under `fixtures-local/` with only `230_help_assist_work_md.sql` applied
through `learnloop.db.migrate.apply_migrations` under the scratch-copy
allowance (`UPGRADE_SCRATCH_COPY`), then `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty, and copied into place with the backup API, with no
companion files.

* 230 alters exactly one object: `help_assists` gains the nullable
  `work_md TEXT` (RAW_LEDGER; the learner's draft when help was asked for).
  No row has one (this fixture holds no help_assists row with a draft).

No other object changed definition, and only `schema_migrations` gained a row
(230); every other table's rows are identical, so the sanitized content carries
over (every companion file is byte-identical to main's).

## Curriculum C2 (migration 229), branch `curriculum/c2-notes-linked`, 2026-11-01

Renamed from `migration_head_228` on the C2 branch
(`docs/reviews/curriculum-c2-notes-linked.md`). Rebuilt from main's tracked,
sanitized `migration_head_228/state.sqlite` (main `2eb4bf6e61`): a backup-API
copy under `fixtures-local/` with only `229_learner_notes.sql` applied through
`learnloop.db.migrate.apply_migrations` under the scratch-copy allowance
(`UPGRADE_SCRATCH_COPY`), then `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty, and copied into place with the backup API, with no
companion files.

* 229 adds exactly its objects: `learner_notes` and `learner_note_links`
  (both RAW_LEDGER), their three autoindexes, four indexes and four
  append-only triggers, with no row (no note text is in this fixture).

No other object changed definition, and only `schema_migrations` gained a row
(229); every other table's rows are identical, so the sanitized content carries
over (every companion file is byte-identical to main's).

## Reader RW6b part 1 (migration 227), landing of `reader/rw6b-followups`, 2026-10-31

Curriculum C0b's 228 landed first, so at the landing of RW6b part 1 onto main
`94494b4cc` (`docs/reviews/reader-rw6b-p1-followups.md`, "Landing onto main")
this head keeps its name and now holds 226 + 227 + 228; the branch's own
`migration_head_227` rename was dropped. Rebuilt from main's tracked,
sanitized `migration_head_228/state.sqlite`: a backup-API copy under
`fixtures-local/` with only `227_reader_session_digests.sql` applied through
`learnloop.db.migrate.apply_migrations` under the scratch-copy allowance
(`UPGRADE_SCRATCH_COPY`; the runner is set-based, so 227 applies after 228),
then `wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE` (header
bytes 1/1), `integrity_check` ok and `foreign_key_check` empty, and copied
into place with the backup API, with no companion files.

* 227 (Reader RW6b, `spec_reader_workbench_v1` §9.4) adds the WORKFLOW
  `reader_session_digests` (its autoindex, its UNIQUE autoindex and two
  indexes), with no row.

No other object changed definition, and only `schema_migrations` gained a row
(227); every other table's rows are identical, so the sanitized content carries
over (every companion file is byte-identical to main's).

## Curriculum C0b (migration 228), branch `curriculum/c0b-scope-path`, 2026-10-31

Renamed from `migration_head_226` on the C0b branch
(`docs/reviews/curriculum-c0b-scope-path.md`). Rebuilt from main's tracked,
sanitized `migration_head_226/state.sqlite` (main `5b3f66059`): a backup-API
copy with only `228_deliverable_curriculum.sql` applied through
`learnloop.db.migrate.apply_migrations` under the scratch-copy allowance
(`UPGRADE_SCRATCH_COPY`), then `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty, and copied into place with the backup API, with no
companion files.

* 228 adds exactly its objects: `deliverable_scope_inputs` (RAW_LEDGER),
  `deliverable_scope_resolutions` and `deliverable_path_sections` (WORKFLOW),
  their three autoindexes, five indexes and six append-only triggers, with no
  row.

No other object changed definition, and only `schema_migrations` gained a row
(228); every other table's rows are identical, so the sanitized content carries
over (every companion file is byte-identical to main's). Reader RW6b part 1
holds 227 on its own branch: if it lands first, this head is rebuilt at the
landing on main's 227 the same way (228 stays 228); if this lands first, 227
is applied after it (the runner has no contiguity rule).

## Mobile PR-4 (migration 226), landing of stage `mobile-pr3-pr4`, 2026-10-27

Renamed from `migration_head_225` at the landing of mobile PR-3/PR-4 onto
main `a25e9b45d` (`docs/reviews/mobile-pr3-pr4.md`, "Landing onto main"). The
branch built its session-ownership migration as 225 on `5c6a0834f`; the
learner-report successor's 225 landed first, so it is 226 here and the
branch's own `migration_head_225` was dropped. Rebuilt from main's tracked,
sanitized `migration_head_225/state.sqlite`: a backup-API copy with only
`226_session_ownership.sql` applied through
`learnloop.db.migrate.apply_migrations` under the scratch-copy allowance
(`UPGRADE_SCRATCH_COPY`), then `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty, and copied into place with the backup API, with no
companion files.

* 226 (mobile PR-4, `spec_mobile_tailnet_v1` §6.5) adds
  `sessions.owner_device_id` (NULL: the desktop) and
  `sessions.owner_generation` (0) to the existing table, and the RECEIPT
  `session_handoffs` (its autoindex, one index and two append-only
  triggers), with no row.

No other object changed definition, and only `schema_migrations` gained a
row (226). The fixture's two sessions keep every value and read `(NULL, 0)`
in the new columns; every other table's rows are identical, so the sanitized
content carries over (every companion file is byte-identical to main's).

## Replaced learner claims kept (migration 225), branch `lp/learner-report-superseded`, 2026-10-27

Renamed from `migration_head_224` on the successor mvp-0.36's branch
(`docs/reviews/lp-learner-report-superseded.md`). Rebuilt from main's tracked,
sanitized `migration_head_224/state.sqlite` (main `5c6a0834f`): a backup-API
copy with only `225_learner_claim_superseded_by.sql` applied through
`learnloop.db.migrate.apply_migrations` under the scratch-copy allowance
(`UPGRADE_SCRATCH_COPY`), then `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty, and copied into place with the backup API, with no
companion files. 225 adds one nullable column, `learner_claims.superseded_by`
(the claim that replaced this one; NULL on every row, and this fixture has no
claim); no other object changed and only `schema_migrations` gained a row, so
the sanitized content carries over. If another stage lands 225 first, the
landing renumbers this one and rebuilds the head the same way.

## Batch landing: Reader CA2 (223) + Reader RW5d P1 (224), 2026-10-26

Renamed from `migration_head_222` at the batch landing onto main (Reader CA2,
RW5d P1 and local retrieval P2). Rebuilt from main's tracked, sanitized
`migration_head_222/state.sqlite` (git `1335df0c0`): a backup-API copy with
`223_workbench_earlier_opened.sql` then `224_figure_requests.sql` applied
through `learnloop.db.migrate.apply_migrations` under the scratch-copy
allowance (`UPGRADE_SCRATCH_COPY`), then `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty, and copied into place with the backup API, with no
companion files.

* 223 (Reader CA2, one Ask; numbered 221 on `reader/ca2-one-ask`,
  docs/reviews/reader-ca2-one-ask-codex-review.md, "Fix round (orchestrator)",
  F15 and F1) adds `workbench_sessions.earlier_opened_at` (LIFECYCLE state on a
  WORKFLOW table: when an earlier attempt's help the answer box's draft opened
  was carried onto the problem; NULL on every row, and this fixture has no
  workbench row).
* 224 (Reader RW5d P1, "Show me") adds exactly its objects (`figure_requests`,
  its autoindex, two indexes and two triggers, and
  `idx_interactive_figures_request`) and rebuilds `interactive_figures` (its
  CHECKs widened, its new columns; it had no row).

No other object changed: against main's 222 only `workbench_sessions` and
`interactive_figures` changed definition, and only `schema_migrations` gained
rows (223, 224); every other table's rows are identical, so the sanitized
content carries over. Against the RW5d branch's own head (224 on 222, without
223) only `workbench_sessions` differs. Both stage branches' own heads (CA2's
`migration_head_221`, 221 on 220; RW5d's 224 on 222) were dropped at the
landing.

## Curriculum C0a (migration 222, landed 2026-10-25)

Renamed from `migration_head_221` at C0a's landing onto main. A backup-API
copy of the sanitized head at 221 with only `222_section_coverage.sql`
applied (`UPGRADE_SCRATCH_COPY`), then `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok and
`foreign_key_check` empty, and copied into place with the backup API. It adds
exactly 222's objects (`section_coverage`, its autoindex, three indexes and
two triggers), with no row; no other object changed and only
`schema_migrations` gained a row. The sanitized content is unchanged (it was
built from the tracked copy). The C0a branch's own head (222 on 220, without
221) was dropped at the landing.

## History

This is a copy of the small conic-sections vault upgraded through migration
226, adaptive difficulty AD2+AD3's 214 included (the runner is set-based, so 214
applied after 215-218 at AD2+AD3's compose rounds, 219 on that head at RW2d's
landing, 220 on that one at local contextual retrieval P1's landing, 221 on
that one on the LP-min (a) claim-fixes branch, 222 on that one at
curriculum C0a's landing, 223 then 224 on that one at the batch landing of
Reader CA2 and RW5d P1, 225 on that one on the mvp-0.36 branch, and 226 on
that one at mobile PR-4's landing). Migration 167 adds the learner-field F1 read model
(`facet_outcome_observations`, `question_classifications`); migration 168 adds
PF-a activity-family membership events, proposals and family memory state;
migration 169 adds the practice index (`facet_dossiers`,
`practice_index_proposals`, `practice_eval_queries`,
`practice_index_evaluations`); migration 170 adds the Slice 1 M2
blind-grading/diagnosis split (`blind_grade_records`, `attempt_diagnoses`,
`diagnosis_context_receipts`, `diagnosis_feedback`,
`diagnosis_would_merge_log`, `diagnosis_wait_receipts`, `post_attempt_jobs`,
and the `diagnostic_augmentation_receipts.grader_mode` column); migration 171
adds mobile M1 capture (`capture_inbox`, `capture_routes`, `mobile_devices`,
`mobile_pairings`, `mobile_pairing_attempts`, `mobile_pairing_guard`,
`mobile_request_log`); migration 172 adds the Slice A Phase 6 placement
receipts (`assumption_decisions`, `assumption_returns`,
`placement_quick_checks`); migration 173 adds the quick check's
presentations (`placement_quick_check_items` and
`placement_quick_checks.request_id`); migration 174 adds Slice A
Phase 5a's PF-b generation tables (`pf_candidates`, `item_skeletons`,
`item_fingerprints`); migration 175 (router R0) labels judgment-call receipts
(`model_call_receipts.judge`, `question_set_version`, `state_hash`) and
rebuilds `judgment_ledger` so it records the Decider's verdicts as
`judge = 'decider'`; migration 176 adds Slice 2 T1's recurrence groups with
authority (`hypothesis_recurrence_groups`, `hypothesis_recurrence_review`,
`hypothesis_recurrence_state`, `recurrence_escalations`,
`judgment_work_claims`, `recurrence_guard_cases`) and rebuilds
`diagnosis_feedback` so it accepts the `escalation:` ratings; migration 177
adds Slice 2 T6's FTS5 keyword index over source blocks (`source_block_fts`,
DERIVED, with its insert, delete and update triggers on
`source_document_blocks`; the delete paths match the block's identity as well
as its rowid); migration 178 adds the stuck prompt's
`practice_attempts.declared_stuck` flag; migration 179 rebuilds the
append-only `reveal_events` (same columns, indexes and triggers) so its
`source_kind` CHECK also accepts `answer_display`; migration 180 adds
daily-loop DL1's finite plan (`daily_plans`, WORKFLOW, and the
`attention_blocks` plan columns `daily_plan_id`, `plan_ordinal`, `lane`,
`chosen_by`, `decision_ref`, `reading_json` with the unique
`idx_attention_blocks_plan`; built as DL1's 174 and renumbered at its merge)
and rebuilds the learner field's DERIVED `facet_outcome_observations` (same
columns, key and index) so its `serving_origin` CHECK also accepts
`daily_plan` (owner decision 2026-10-12); migration 181 adds router R1's
decision ledger (`router_decisions`, RAW_LEDGER, append-only) and its outcome
cache (`router_outcomes`, DERIVED; built as R1's 176 and renumbered at its
merge); migration 182 adds learner-text gaps (`learner_text_gaps` and
`learner_text_gap_reversals`, RAW_LEDGER, append-only; `learner_text_gap_jobs`,
WORKFLOW; `learner_gap_check_advances` and `learner_gap_commitments`,
RECEIPT; built as the branch's 177 and renumbered at its merge); migration
183 adds facet identity's action ledger (`facet_identity_actions`, WORKFLOW:
each judge-applied merge or absorb with the facets.yaml entries before and
after it and its undo; built as the branch's 172 and renumbered at its
merge); migration 184 adds EVSI calibration Part B's `voi_forecasts`
(RECEIPT, append-only by trigger: the forecast every live
value-of-information decision ran on; built as the branch's 184 with 181-183
reserved, so it kept its number at its merge); migration 185 (reader
workbench RW1a) gives `reader_authored_questions` its quick-check scopes
(`scope_kind`, `question_style` with all five values, `anchor_span_ids_json`,
`inquiry_root_event_id`, `self_check`, and the unique partial index
`idx_reader_authored_questions_inquiry`; columns only, no rebuild; built as
RW1a's 189 with 184-188 held for branches in flight, and renumbered at its
merge); migration 186 rebuilds the append-only `grading_clarifications` (same
columns, index and trigger) so its `trigger` CHECK also accepts
`route_check_disagreement` (mvp-0.17's proofs-and-explanations route check;
built on grading/proof-alternatives as 185 with the placeholder tag mvp-0.15
while main's merge chain added 181-184, it kept 185 at its merge after 184,
where its tag became mvp-0.17, and was renumbered 186 when it landed after
RW1a's 185). Migrations 187-195 add the canonical-sources service
(spec_source_practice_and_probes_v1; built on sources/canonical-practice as
184-192 and renumbered at its merge after main's 184-186): 187 the proposal
callers (`practice_index_proposals.caller`, `caller_ref`, `intent`) and the
append-only `instructional_impressions`; 188 textbook-exercise imports
(`source_exercise_imports`, WORKFLOW), the append-only `reference_key_checks`
and `practice_attempts.reference_status` (the certification gate, C3,
mvp-0.18); 189 `source_comparisons` (WORKFLOW); 190
`practice_index_proposals.valuation_json` and `provisional_json`; 191
`source_exercise_imports.need_id`; 192 the append-only tool receipts
`source_tool_calls` (RECEIPT); 193 the append-only `retrieval_interventions`
(RAW_LEDGER) and their DERIVED outcome join `retrieval_intervention_outcomes`
(one replayer); 194 the daily cap's shared reservations `source_service_spend`
(WORKFLOW); 195 rebuilds it for the spend accounting (`legacy`,
`lease_expires_at`, `resolved_by`, the `released` state) and indexes
`model_call_receipts` by `started_at` and `parent_call_id`.
Migrations 196-197 come from facet locks removed and the facet authority
chokepoint (facets/locks-and-depends-on and merge/facet-locks; built there as
188, then 185-186, and renumbered at their landing after main's 185-195): 196
rebuilds `facet_identity_actions` (same columns, rows and indexes) so its
CHECKs also accept `action = 'reword'` (a facet version a proposal apply, a
Library save or the owner's one-tap confirm wrote, the old entry kept for the
undo; a `proposed` reword is one held for the owner's confirm) and
`origin IN ('proposal', 'registry')` (facet locks removed, owner 2026-10-12);
197 adds `facet_registry_saves` (WORKFLOW: the write-ahead intent of a Library
save or a confirm that records the owner's manual-authority verdicts, settled
by recovery from facets.yaml; Codex re-review 2 of the facet authority
chokepoint, F7).
Migrations 198-199 come from UX Phase 1 (`ux/phase1-first-run`; built there as
186-187 while main's chain held 181-183, and renumbered at their landing after
main's 184-197): 198 adds `source_artifacts.keep_local` (the learner's "Keep
this book on this computer") and the WORKFLOW table `source_auto_build_state`
(a book's automatic-build generation, advanced by Undo, and the reading
position a running build could not act on yet); 199 makes that position one
durable request per book, adding `source_auto_build_state.wanted_revision`,
`wanted_attempts` and `wanted_retry_at`.
Migrations 200-201 come from value-of-information stopping (successor
mvp-0.21, `serving/voi-stopping`; built there as 187-188 with the placeholder
tag mvp-0.17 and renumbered at their landing after main's 184-199): 200
rebuilds `probe_episodes` (same columns, rows and indexes) so its
`completion_reason` CHECK also accepts `value_of_information_stop` and adds
the nullable `completion_detail_json` (the stop decision with its forecast);
201 adds `followup_value_decisions` (RECEIPT, append-only by trigger: one row
per follow-up value decision, with its own id, per-attempt ordinal and
source-attempt link) and backfills it from legacy `decision_features`
follow-up rows that carry a `voi_stopping` body (none here).
Migration 202 comes from router R2a (successor mvp-0.23, `router/r2a`, the
staged frame on Today; built there as 205, a placeholder number, and
renumbered 202 at its landing after main's 200-201): it
rebuilds the append-only `router_decisions` (same columns, rows, indexes and
triggers, plus an index on `controller_decision_id`) so its `decision_kind`
CHECK also accepts `plan_interrupt` (R2c); adds `router_outcomes.action_binding`,
`r_next_reference_status` and `r_cold_reference_status` (DERIVED); adds the
append-only `plan_presentations` (RAW_LEDGER: one row per plan item served,
the exact decision -> presentation -> attempt receipt) and
`practice_attempts.plan_presentation_id` with its partial unique index; and
adds `router_decision_payloads` (WORKFLOW: the learner-state card each
decision stored).
Migration 203 comes from the chat frontend's C1a (`mcp/c1-read-context`, the
MCP adapter; built there as 210, a placeholder number, and renumbered 203 at
its landing after main's 202): it rebuilds `interaction_events` (same columns,
rows and indexes) so its `kind` CHECK also accepts `chat_tool_call` (one row
per MCP tool call a chat host made) and its `origin` CHECK also accepts
`chat_host`.
Migration 204 comes from exam protection by extraction identity
(`fix/reread-safety`, docs/reviews/exam-protection-identity.md; built there as
225, a placeholder number, and renumbered 204 at its landing after main's
203): it adds `source_held_out_signal_marks` (RAW_LEDGER, never updated by
trigger: the held-out signals each fresh inventory marked on the reading its
model run read, with its revision and the role it was made under) and
backfills it from `source_unit_inventories` (none here).
Migration 205 comes from diagnosis input provenance
(`diagnosis/input-provenance`, spec_mcp_frontend_c1 §4.8,
docs/reviews/diagnosis-input-provenance.md; built there as 204, a placeholder
number, and renumbered 205 at its landing after re-read safety's 204): it adds
`text_write_provenance` (RAW_LEDGER, append-only by trigger: one row per write
of a model-written text, or per grading, naming what it was written from),
`error_event_lineage` (RAW_LEDGER, append-only by trigger: the error events a
regrade re-minted and the ids they replace, or a retired id with no
replacement, Q9) and `question_events.assessment_contract_version_id` (the
item contract a learner question was asked about, Q10; NULL on every row this
fixture already had). Both tables are empty here.
Migration 206 comes from saved diagnosis forecasts
(`diagnosis/forecast-receipts`, docs/reviews/diagnosis-forecast-receipts.md;
built there as 230, a placeholder number, and renumbered 206 at its landing
after diagnosis input provenance's 205): it adds `forecast_receipts` (RECEIPT,
append-only by trigger: one forecast per row, written in the transaction of
the decision that made it, with its exact binding or the reason it has none;
no rows here).
Migration 207 comes from reader workbench RW2a (`reader/rw2a`, the resumable
scratchpad, docs/reviews/reader-workbench-RW2a.md): it adds
`workbench_sessions` (WORKFLOW: a problem worked in steps, opened at once
before its exercise import binds it, with every CHECK'd column created with
all its values, the assessment contract it shows and the answer box's hints
carried into steps, and the serve it answers) and `workbench_steps` (RAW_LEDGER, append-only by trigger:
versions, tombstones and undos under the client's idempotency key). Both
tables are empty here. Rebuilt after the stage's Codex review added
`assessment_contract_version_id` and `carried_hints` to 207, and again after
its re-review added `scheduler_candidate_id` and `plan_presentation_id` (the
serve a problem answers, kept across a resume); each time the same chain: a
backup-API copy of the base's `migration_head_206` with only the revised 207
applied.
Migration 208 comes from reader workbench RW1b (`reader/rw1b`, the intent
box and active reading, docs/reviews/reader-workbench-RW1b.md): it rebuilds
`learner_text_gaps` and `learner_text_gap_jobs` temp-then-rename so their
`source_kind` CHECK admits `workbench_text` and `reader_formative` (one
widening for both kinds; every row, index and append-only trigger kept), adds
`reader_authored_questions.answer_basis` (`source` | `model`, NULL on section
and inquiry rows) and the UNIQUE selection reuse key on
`reader_authored_questions`. Both rebuilt tables are empty here.

Migration 209 comes from reader workbench RW4a (`reader/rw4a`, library
questions and source comparison, docs/reviews/reader-workbench-RW4a.md): it
adds `library_asks` (WORKFLOW: one row per "ask your library", with the
sources service's find_sources manifests, the organizer's lines, the
comparison and tutor exchange it led to, and RW4d's `kept_json` / `kept_at`).
The table is empty here.

Migration 210 comes from adaptive hints H0 (`hints/h0`, hint telemetry,
docs/reviews/adaptive-hints-H0.md): it adds `help_assists` (RAW_LEDGER: one
row per assist shown on any surface, shared with the Reader workbench and
created once with every column and CHECK value both specs write; H0 writes
the practice screen's authored-hint reveals, bound to the attempt by the
client's submission key), with its five indexes and its no-delete and
fixed-identity triggers (a later binding may go from NULL to a value once).
The table is empty here. Rebuilt for the H0 Codex review fixes
(docs/reviews/hints-h0-codex-review.md: `submission_id`, `submitted_at`, the
submission index and the once-set bindings) the same way, from the base's
`migration_head_209` with only the edited 210 applied, and rebuilt again the
same way for the review's round 2 (`submit_latency_seconds`, stamped with
`submitted_at` and fixed with it).

Migration 211 comes from adaptive hints H1 (`hints/h1`, approach maps,
docs/reviews/adaptive-hints-H1.md): it adds `approach_maps` (WORKFLOW: one
immutable row per approach-map version of a practice item, keyed by the item
revision and the seeds' hashes, a new version superseding the last), with its
two indexes and its no-update and no-delete triggers. The table is empty here.

Migration 212 comes from adaptive hints H2b (`hints/h2b`, the practice
screen's hint panel, docs/reviews/adaptive-hints-H2b.md): it widens
`learner_text_gaps.source_kind` and `learner_text_gap_jobs.source_kind` with
`hint_feedback` (the practice screen's "doesn't connect" text and
discriminating answers), rebuilding both tables temp-then-rename under
`PRAGMA foreign_keys = OFF` exactly as 208 did (every row, index and
append-only trigger kept). Both tables are empty here.

Migration 213 comes from adaptive difficulty AD1 (`adaptive-difficulty/ad1`,
measure and log, docs/reviews/adaptive-difficulty-ad1.md): it adds the
nullable `practice_attempts.difficulty_rating` and
`practice_attempts.first_hint_progress` (CHECKed vocabularies), the
nullable `question_events.answered_at` (Codex review F4) and
`question_events.answer_mode` (CHECKed: `answer_directly`, `help_me_reason`,
`ask_me_first`; fix round 4, V5), `item_serve_inputs` and `ad_reading_opportunities` (RECEIPT, each with its
indexes and no-update and no-delete triggers) and `item_forecast_payloads`
(WORKFLOW). Item forecasts are kind `item_unassisted_success` rows in
migration 206's `forecast_receipts`, no table of their own. The new tables
are empty here.

Migration 214 comes from adaptive difficulty AD2+AD3 (`adaptive-difficulty/ad23`,
practice in the band and the subject view live, one successor `mvp-0.30` on DL2's `mvp-0.29`;
docs/reviews/adaptive-difficulty-ad23.md): it adds `ad_selections` and
`ad_dose_offers` (RAW_LEDGER), `ad_commission_results`, `ad_relatedness_runs`
and `ad_coupling_versions` (RECEIPT; each of the five append-only by trigger,
with its indexes), and `ad_state`, `ad_attempt_trace` (DERIVED, the AD
replayer) and `item_forecast_scores` (DERIVED, the forecast-score replayer).
`ad_selections.generating_job_id` names the durable job a generation-origin
commission was drawn in (its expiry starts when that job finishes) and
`ad_commission_results.landed_after_expiry` marks a landing recorded after its
commission expired (both added inside 214 at the stage's fix round 5, Codex
verify F14 and F15); at fix round 6 `ad_commission_results` gained
`features_match` and its uniqueness became `UNIQUE(practice_item_id)` (one
owner per landed item, verify F15 and F16). At the AD23 redesign's round 2 (2026-10-21) every AD artefact table AD reads back gained `protection_epoch` (the protection epoch its row was computed under): `ad_selections`, `ad_commission_results` and `ad_dose_offers` (a last column inside 214), `item_serve_inputs` (an added column), and `ad_reading_opportunities`, rebuilt with the same columns, indexes and triggers plus `protection_epoch`, its two uniqueness constraints gaining the epoch (a receipt of another epoch is swept again under the current projection). Existing rows read the empty epoch. The new tables are empty here.

Migration 215 comes from reader workbench RW3b (`reader/rw3b`, discovered
cues, docs/reviews/reader-workbench-RW3b.md): it adds `passage_links`
(WORKFLOW, append-only by trigger: the cue judge's picks per target state and
passage, each citing its `judgment_ledger` verdict, with its verified quote,
pick rank, retrieval ranks and proposed roles) and `reader_cue_impressions`
(RECEIPT: one row per visit and cue, shown or not with its reason, the
holdout's seed and propensity, `p_open` and its source, and the learner's
first response, written once by trigger). Both tables are empty here.

Migration 218 comes from plan-first transport T1 (`merge/t1-onto-main`,
redesign D round 5, docs/reviews/ai-plan-first-transport-t1.md): it adds the
nullable `ingest_batches.origin_method` (the action, an RPC method, whose
request created the batch, so a batch resumed after a sidecar restart asks
again as its action; grants and tokens stay per session). Nothing else is
altered; the column is NULL on every batch here.

Rebuilt at adaptive difficulty AD2+AD3's compose onto T1 (`adaptive-difficulty/ad23`, the merge of
main `bd0bb7267`) as a backup-API copy of main's `migration_head_218` with only 214 applied, through
`learnloop.db.migrate.apply_migrations` under the scratch-copy upgrade allowance
(`UPGRADE_SCRATCH_COPY`; `wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE`, header bytes
1/1, `integrity_check` ok, `foreign_key_check` empty), copied into place with the backup API, with no
companion files. The directory kept its name then: the highest version present was still 218.
Before that, rebuilt at T1's round as a backup-API copy of this directory's
`migration_head_217` (git `ad6dad0c4`) with only 218 applied, through
`learnloop.db.migrate.apply_migrations` under the scratch-copy upgrade
allowance (`UPGRADE_SCRATCH_COPY`; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE`, header bytes 1/1, `integrity_check` ok,
`foreign_key_check` empty), copied into place with the backup API, with no
companion files; `migration_head_217` was renamed to this directory.

Migration 219 comes from reader workbench RW2d (`reader/rw2d`, workbench
signals in the learner field, docs/reviews/reader-workbench-RW2d.md): it adds
`field_signal_receipts` (RECEIPT, append-only by trigger: what the
predecessor's field derivation and placement rule would have decided where
the workbench signals changed a fast-track or quick-check decision, with its
LO index and its no-update and no-delete triggers) and, since the RW2d
re-review's F3, the `workbench_sessions.contract_subject_id` column (the
subject recorded with a session's frozen assessment contract; NULL on every
session from before 219). The table is empty here.

Rebuilt at RW2d's landing onto main (`merge/rw2d-onto-main`, main `e25739a96`)
as a backup-API copy of main's `migration_head_218` (which holds adaptive
difficulty AD2+AD3's 214) with only 219 applied, through
`learnloop.db.migrate.apply_migrations` under the scratch-copy upgrade
allowance (`UPGRADE_SCRATCH_COPY`; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE`, header bytes 1/1, `integrity_check` ok,
`foreign_key_check` empty), copied into place with the backup API, with no
companion files; `migration_head_218` was renamed to this directory. 219's
objects (the table, its two indexes and triggers, and the
`workbench_sessions` column) are identical to the RW2d branch's head. On the
branch it had been rebuilt the same way from the 218 database at git
`bd0bb7267` (no 214), and again at the re-review fix (F3, the added column).

Migration 220 comes from local contextual retrieval P1a/P1b
(`retrieval/local-p1`, docs/reviews/retrieval-local-p1.md,
spec_local_contextual_retrieval_v1 §4.4, §9.2; numbered 219 on its branch and
renumbered at its landing, after RW2d's 219): it adds `embedding_spaces`
(WORKFLOW: each embedding space a vault has used for source retrieval, its
pins, status and stored canaries), `retrieval_feedback` (RECEIPT, append-only
by trigger: one `query` row per logged search, one `delivered` row per span,
and the `cited` / `opened` / `anchored` signals naming the query receipt they
answer) and `retrieval_fusion_posteriors` (DERIVED, one replayer
`retrieval_fusion_posteriors`: the fusion posterior per context, refitted
from the feedback in order). All three are empty here.

Rebuilt at local retrieval P1's landing onto main (`merge/lr-p1-onto-main`,
main `6e1d40717`) as a backup-API copy of main's `migration_head_219` (which
holds 214 and RW2d's 219) with only 220 applied, through
`learnloop.db.migrate.apply_migrations` under the scratch-copy upgrade
allowance (`UPGRADE_SCRATCH_COPY`; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE`, header bytes 1/1, `integrity_check` ok,
`foreign_key_check` empty), copied into place with the backup API, with no
companion files; `migration_head_219` was renamed to this directory. 220's ten
objects (three tables, their autoindexes and `retrieval_feedback`'s two
indexes and two triggers) are identical to the branch's head; no other
object changed and only `schema_migrations` gained a row. On the branch it
had been rebuilt the same way from the 218 database at git `5cefbd3c1` (no
214, no RW2d 219).

Migration 221 comes from learned parameters LP-min (a), the claim fixes
(`lp/claim-fixes`, docs/reviews/lp-claim-fixes-codex-review.md, re-review
F7): it adds one nullable column, `learner_claims.applied_after_attempts`
(the number of the claim's learning object's attempts already applied when
the claim-fixes successor's re-anchor applied it, recorded in the claim's own
transaction; replay applies the claim after that many attempts). Numbered
221 on its branch and kept at landing (reader workbench RW7b, which landed
first, added no migration). The fixture has no claims, so the column is
empty.

Rebuilt on the branch from the sanitized `migration_head_220` (main
`fa2eb72f8`) as a backup-API copy with only 221 applied, through
`learnloop.db.migrate.apply_migrations` under the scratch-copy upgrade
allowance (`UPGRADE_SCRATCH_COPY`; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE`, header bytes 1/1, `integrity_check` ok,
`foreign_key_check` empty), copied into place with the backup API, with no
companion files; `migration_head_220` was renamed to this directory. Only
`learner_claims`'s definition changed, and `schema_migrations` gained a row;
the sanitized content is unchanged. At the landing onto main (`eae00d58a`,
whose `migration_head_220` is byte-identical to `fa2eb72f8`'s) the head was
rebuilt the same way from main's `migration_head_220`: the rebuilt database
dumps identically to this one apart from 221's `applied_at` stamp, so this
file was kept (docs/reviews/lp-min-claim-fixes.md, "Landing onto main").

Migration 217 comes from reader workbench RW7a (`reader/rw7a`, reading paths
in the Guide, docs/reviews/reader-workbench-RW7a.md): it adds
`reader_path_sections` (WORKFLOW, append-only by trigger: the path judge's
label per reading, depth, state key and section with its reason, the
exercise worth trying and its `judgment_ledger` verdict, unique among judge
rows; the learner's "read it anyway" / "skip it" as rows of their own) and
`reader_path_depths` (WORKFLOW, append-only by trigger: the Guide's depth
choice per source). Both tables are empty here.

Migration 216 comes from reader workbench RW5a (`reader/rw5a`, explorable
figures, docs/reviews/reader-workbench-RW5a.md): it adds `interactive_figures`
(WORKFLOW: built figure versions, the declarative spec, its verification,
every span sent and the reuse key, with four indexes, one unique) and
`figure_predictions` (RAW_LEDGER: the learner's prediction, its observed
readout and the one-time "what changed?", unique per figure and prediction,
an index, and the no-delete and explanation-once triggers). Nothing is
altered. Both tables are empty here.

Rebuilt at the RW5a landing (`merge/rw5a-onto-main`) as a backup-API copy of
main's `migration_head_217` (git `c80c54cbb`) with only 216 applied, through
`learnloop.db.migrate.apply_migrations` under the scratch-copy upgrade
allowance (`UPGRADE_SCRATCH_COPY`; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE`, header bytes 1/1, `integrity_check` ok,
`foreign_key_check` empty), copied into place with the backup API, with no
companion files. The directory keeps its name: the highest version present
is still 217. The stage's own `migration_head_216` (a backup-API copy of
`migration_head_213` of git `e14b4e4ff` with only 216 applied) was not kept.
Before that rebuild, main's `migration_head_217` was
built as a backup-API copy of the base's `migration_head_215` (git
`a76c8358a`) with only 217 applied, through
`learnloop.db.migrate.apply_migrations` under the scratch-copy upgrade
allowance (`UPGRADE_SCRATCH_COPY`; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE`, header bytes 1/1, `integrity_check` ok,
`foreign_key_check` empty), copied into place with the backup API, with no
companion files; `migration_head_215` was renamed to this directory.
`migration_head_215` was itself a backup-API copy of the base's `migration_head_213` (git
`c9ad9cce1`) with only 215 applied, through
`learnloop.db.migrate.apply_migrations` under the scratch-copy upgrade
allowance (`UPGRADE_SCRATCH_COPY`; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE`, header bytes 1/1, `integrity_check` ok,
`foreign_key_check` empty), copied into place with the backup API, with no
companion files; `migration_head_213` was renamed to that directory.
`migration_head_213` was itself a backup-API copy of the base's `migration_head_212` (git
`16a0071f2`) with only 213 applied, through
`learnloop.db.migrate.apply_migrations` under the scratch-copy upgrade
allowance (`UPGRADE_SCRATCH_COPY`; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE`, header bytes 1/1, `integrity_check` ok,
`foreign_key_check` empty), copied into place with the backup API, with no
companion files; `migration_head_212` was renamed to this directory. Rebuilt
the same way at AD1 fix round 4 (V5, `answer_mode` added inside 213): the
same `migration_head_212` of git `16a0071f2`, only 213 applied,
`wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE`, header bytes
1/1, `integrity_check` ok, `foreign_key_check` empty, no companion files.
`migration_head_212` was a backup-API copy of the base's `migration_head_211` (git
`5b2efaf24`) with only 212 applied, by the same chain as before:
`migration_head_211` was a backup-API copy of `migration_head_210` (git
`cdcd70601`) with only 211 applied, `migration_head_210` was a backup-API copy of `migration_head_209` (git
`610e61dc0`) with only 210 applied, `migration_head_209` was a backup-API copy of `migration_head_208` (git
`8eb1ba5d2`) with only 209 applied, `migration_head_208` a backup-API copy of
`migration_head_207` with only 208 applied, that of `migration_head_206` with only 207 applied (itself a backup-API copy
of `migration_head_205` with only 206 applied, that of
`migration_head_204` with only 205 applied, that of `migration_head_203`
with only 204 applied, that of `migration_head_202` with only 203 applied,
that of `migration_head_201` with only 202 applied, that of
`migration_head_199` with only 200-201 applied, that of `migration_head_197`
with only 198-199 applied, that of `migration_head_195` with only 196-197
applied, and that of `migration_head_186` with 187-195 applied), through
`learnloop.db.migrate.apply_migrations` under the test suite's
upgrade allowance (`UPGRADE_TEST_HELPER`; checkpointed with
`wal_checkpoint(TRUNCATE)`, rollback journal, `integrity_check` ok,
`foreign_key_check` clean), then copied into place with the backup API, with
no companion files. It
pins current-head schema coverage while the original populated fixture and
the other vaults remain at historical versions for upgrade-path tests.

The database is kept in rollback mode (`PRAGMA journal_mode=DELETE`) so the
tracked file is self-contained, with no committed data in a WAL companion.
