# Lesson steps in the background, LS6: step 0 (what the hold protects), spec revisions 6, 7 and 8; LS6a built and landed; LS6b's census and spec revision 9 (Option B); LS6b-1 built (revision 9.3)

Branch `lessons/ls6`, from `origin/main` at `80f0f511cd` (LS0 to LS5 landed). The design is
[spec_lesson_steps_background_v1.md](../specs/spec_lesson_steps_background_v1.md) (revision 5): §6 (the hold,
"LS6-lite"), §6.4 (its cost), §13.8 (LS6), §9 (revision 5's reconciliation), §10 (LS7), §14, §17. **Nothing was built.**
This record is the analysis the stage's step 0 was asked for: what harm the hold prevents, traced in the code; which parts
of §6 serve that harm and which serve something else; whether accounting by reconciliation can replace the refusals; the
size of each option; and what LS7 needs. The analysis supports an amendment, so the spec now carries **revision 6
(draft)** of §6 and §13.8 and the passages they touch. Revision 5's text of every changed passage is kept verbatim at the
end of this record. No source file, test, migration, tag, identity pin or golden changed.

**Afterwards (same day).** Revision 6 was reviewed "build after these changes": the vault-wide hold goes, but a cold
answer exposed during its grading is refused at application (not recorded as primed), and the ordering repair as drafted
is not a safe transaction boundary. "Revision 7" below verifies each point of that review in the code and lays out two
complete options for the owner (spec §6.1A and §6.1B), with a recommendation (Option B). The spec now carries **revision 7
(draft)**; revision 6's replaced spec text is in appendix C, revision 5's in appendices A and B. Still docs only.

**Afterwards again (same day).** Revision 7 was reviewed: LS6a "build after changes", LS6b "build a corrected Option B".
"Revision 8" below verifies that review, makes LS6a complete and buildable now (its measurement protocol, export
contract, step order and invariants), respecifies Option B to its real shape (two landings, the largest stage of the
spec) and corrects Option A briefly. The spec now carries **revision 8 (draft)**; revision 7's replaced text is in
appendix D.

**LS6a built (same day).** "LS6a: built" below is the build record: the census, migration 284, the boundary debts, the
drain of due generated checks, the measurement protocol, the eliciting answer in one transaction, the exam-Finish
defect pinned (UX-186) and the copy and counters LS6a produces; no eligibility decision changed and no tag.

**LS6b design (2026-12-10).** The owner chose Option B (Q16) with decisions on Q18, Q19, Q24, Q26 and Q27, and Option A
was dropped. A third design review (of revision 8's Option B) found it short of an implementation contract in eight
places. "LS6b: census" below is step 0 of LS6b, taken from the code at `c2af235499`; "Revision 9" verifies the review
point by point and says how the spec's revision 9 (draft) answers each. Revision 8's replaced text, Option A's included,
is in appendix E. Docs only: no source, test, migration, tag, pin or golden changed.

**LS6b-1 built (2026-12-10).** A scoped design review of LS6b-1 gave ten findings and a checklist; each was checked in
the code, the spec's LS6b-1 contract was amended first (revision 9.1), and LS6b-1 was built to it: migration 285, the
evidence order in four stores, the submission records captured at every source and linked at application, the census,
the gate and the proofs. No algorithm tag, no decision changed. "LS6b-1: built" below is the build record.

## LS6b-1: built (2026-12-10)

Branch `lessons/ls6b`, worktree `learnanything-ls01`, on `origin/main` `c2af235499` (main had not moved at the end).
**Migration 285, no algorithm tag, no config key, no kill switch.** No eligibility, priming, coldness, scheduling,
grading, serving or report decision changed: `stamp_watermark`, the fold, its refold and every existing read are as on
main (the five readers that select every column of an ordered table hide the new column, so they return the same keys).
Identity pins 376 passed, no golden, schema dump, CLI snapshot, export collection version or seeded draw moved, the
structure ratchets hold without `--write`, no import cycle or frozen edge was added. LS6b-2 is not built. Not landed.

### The scoped review's ten findings, checked in the code

| # | Finding | Verified at | Verdict |
|---|---|---|---|
| 1 | No failure contract; the fence's refusal is a `BaseException`; a fenced capture before the unfenced exam answer or freeze checkpoint adds a refusal; synchronous capture cannot make every interleaving identical | `db/writer_fence.WriterFenceRefusal(BaseException)`; `GUARDED` has no exam or session table | **Confirmed** |
| 2 | Capture ids from `new_ulid()` shift the router's next decision id and seed | `ids.UlidStream`'s docstring says exactly this; the inertness test's "next authoritative id" check fails when the capture draws one (mutation self-test) | **Confirmed** |
| 3 | Revision 9's DDL had no index for the allocator's global maxima | the DDL; the query plan now shows six covering-index searches | **Confirmed** |
| 4 | Practice keys can be None; teach-back's `conversation_id` can be None; check refs `c1`, `c2` are lesson-local; the binding was outside the unique key | `handlers/practice.answering_key` returns None for None; `teach_back.finish_teach_back` (`conversation_id: str \| None`); `service._pose_check` (`f"c{len(state.minted) + 1}"`) | **Confirmed** |
| 5 | LS6a's admission is keyed by the trace hash; a changed declaration makes a new revision but returns the old admission | `cold_outcomes._admit` (`trace_hash`), `cold_submissions.insert_admission` (`INSERT OR IGNORE`, returns the stored row) | **Confirmed** (tested: the admission keeps the first record) |
| 6 | `read_fold` returns scalars only; capture placement for lesson checks, probes, exam answers and the freeze | `hint_fold.read_fold` → `(count, primed, since)`; `service._answer_check` grades before `record_answered_check`; `probes.record_answer` grades with `CK.grade_answer`; `upsert_exam_answer` returns None and keeps an existing row; `patch_checkpoint` raises before the freeze is saved | **Confirmed** |
| 7 | `protected_tables.COLUMNS` is a second exhaustive registry | `tests/test_ad_protected_tables.py` | **Confirmed** |
| 8 | Application/parent integrity, every identity's no-replace guard, the admission's FK | the DDL | **Confirmed** |
| 9 | Both arms of the differential share the code; frozen time and default fixtures hide effects; token searches miss constants | the proposal | **Confirmed** |
| 10 | Full payloads have an unbounded storage cost; the export carries them twice | `substrate/dataset.py` writes `snapshot.sqlite` and the JSONL | **Confirmed** |

Nothing in the review was found wrong. Two refinements: the closed help membership is enforced by the schema
(`help_row_count` and a trigger), not only by the capture's single transaction; and the base-main comparison is
recorded evidence at this tip, not a standing test (below).

### Revision 9.1 (written first, step 0)

The spec's §6.1B gained B16 (the capture contract: failure, lock time and the attainable contract, ids, keys, the
field contract, storage); B2 (the allocator's six indexed lookups and SQL shape; same-connection reads of uncommitted
rows), B3 (`revision_hash` over payload and binding; LS6a's admissions untouched and the future domain-separated
identity), B11 (the static gate's reach) and B12 (the DDL as built) were amended, and §13.8's LS6b-1 steps and
invariants were rewritten to the review's table. Why: each change is one of the findings above; nothing in LS6b-2's
text moved.

### The checklist, item by item

| Item | Applied how |
|---|---|
| Best-effort failure handling and the bounded concurrency contract | B16. `evidence_capture._write`: the payload built and hashed inside the failure boundary, then one unit (its own `atomic()` before grading; a savepoint inside exam Next, the CLI's exam answer, the eliciting answer and a historical writer's application); any `Exception` rolls the unit back, is logged by source and kind, and leaves the draft without a record. `_link`: the application link in a savepoint of the application. Before writing, `writer_fence.would_refuse` (new, non-raising, counts nothing) under the unit's lock; a stale process skips. A refusal of an authoritative write is never caught (no `BaseException` handler was added) |
| An independent id stream | `evidence_capture._IDS = UlidStream()` for record ids (`es_…`) and unkeyed identities (`unkeyed:…`); nothing in the capture calls `new_ulid`, `keyed_ulid` or a seed |
| Both global-max indexes, six indexed lookups | `idx_evidence_submissions_cutoff`, `idx_evidence_submission_applications_position`; `evidence_order.CUTOFF` is the scalar `MAX` of six `COALESCE((SELECT MAX(c) FROM t WHERE c IS NOT NULL), 0)` lookups; `NEXT` adds one; `cutoff()` reads it |
| Every source key, the unkeyed fallback, the binding identity | B16's key table; `revision_hash` = SHA-256 of `payload_version`, a newline and the canonical `{binding, payload}`; the binding carries `reference_content_hash(item)` (prompt, expected answer, rubric, required method) and the contract version, check reference or asked criteria |
| LS6a admission keys and rows preserved; the future association | `insert_admission` writes `evidence_submission_id` only on the creating insert (`INSERT OR IGNORE`), hides it from the returned row; LS6a's hash and de-duplication unchanged; `revision:<hash>` reserved for LS6b-2's admissions (spec B3) |
| Complete payloads, connection-bound help, unknown as null | B16's field table. Practice door: the composed trace, attempt type, declarations, presentation ids, confidence, surface; `help_json` `observed` with the door's scalars and server-fold scalars; help rows by the fold's own `help_assists._fold_rows` read on the capture connection (`help_assists.fold_row_levels`, new, read-only); the fold's held and worked ids as the door observed them; question hints `null`. Other live sources: `not_evaluated` help and measurement; no admission, entitlement or frozen-help result is manufactured |
| Parent/link integrity, no-replace guards, nullable admission FK | migration 285: no-update, no-delete and no-replace triggers on all three tables (the record's natural key included), `evidence_submission_help_closed`, `evidence_submission_applications_own_record` (owner kind, item, interpretation), paired anchor CHECKs, nonnegative places, `cold_submission_admissions.evidence_submission_id REFERENCES evidence_submissions(id)` |
| Both AD registries, the fence registry, migration expectations, fixture, schema references | `column_classes` (four tables, metadata) and `protected_tables.COLUMNS` (three tables, value); `writer_fence.GUARDED` (records, applications); twenty earlier migration tests subtract `EVIDENCE_ORDER_ADDED_OBJECTS` and the altered tables (`tests/evidence_order_migration_helpers.py`); the head fixture upgraded in place; the database references regenerated with the vault's notes |
| B1–B7 strengthened | the invariants below |
| Old decisions, `stamp_watermark`, authoritative ids, existing payloads and checkpoints unchanged | the differential proof, the base-main comparison, identity pins |

### What was built, by step

0. **The contract and the census** (spec revision 9.1; `tests/test_lesson_steps_ls6b_census.py` with
   `tests/lesson_steps_ls6b_census_helpers.py`). The scan reads every module, function and class body under `src/`,
   resolves SQL through module-level string constants, imported constants and f-strings, and records each owner's texts,
   names and calls. `READERS` classifies all 398 census sites (SUB 15, HELP 9, OWN 12, HIST 38, REC 5, LIVE 93,
   LIFECYCLE 13, WRITER 87, SHARED 22, STORE 48, INFRA 5, CAPTURE 2, NOT_DECISION 49), each with the decision it feeds
   and its class's LS6b-2 case (`CASES`); entries marked "(by module)" were classified from module and name, not read
   line by line. `ORDERED_INSERTS`, `SOURCES` (the 28 callers of the application step, each with its capture source or
   "never") and `CAPTURE_SITES` (the 18 callers of a capture entry point).
1. **Migration 285** (`migrations/285_evidence_order_and_submissions.sql`; roles in `db/table_roles.py`, RAW_LEDGER,
   exported). The head fixture: a backup-API copy of the tracked 284 file in the scratchpad, `apply_migrations` under
   `upgrade_allowance(UPGRADE_SCRATCH_COPY)` applied `[285]` only, `wal_checkpoint(TRUNCATE)` (0, 0, 0),
   `journal_mode=DELETE`, `integrity_check` ok, `foreign_key_check` empty; thirty-one objects added, none removed, five
   definitions changed (their added column), every existing row unchanged in its existing columns, the new tables empty,
   `schema_migrations` gains 285; written into place with `backup_database`; header bytes 1/1, no companion files,
   8,286,208 bytes (2,023 pages, no freelist); the README's section.
2. **The order** (`db/evidence_order.py`: `NEXT`, `CUTOFF`, `cutoff`, `hide`). `insert_reveal_event`,
   `reveal_verdicts.record_input`, `lessons.insert_check`, `insert_source_exposure_event` take the place in their INSERT;
   `reveal_events`, `reveal_events_for_target`, `source_exposure_events`, `lessons.checks` and `reveal_verdicts.input_for`
   hide it.
3. **The capture** (`db/stores/evidence_submissions.py`: `find_revision`, `records_for_key`, `record_identity`,
   `verdict_watermark`, `anchors`, `insert_record`, `insert_application`; `attempts/evidence_capture.py`). Anchors:
   `F` from the item's `submit_order` applications (NULL while none exists), `A` the largest `legacy` position, `T` the
   latest attempt with no link or a `historical` one, `P` the latest attempt (by `created_at`, then id; a historical
   capture excludes its own attempt). Interpretation `legacy` for live sources, `historical` for historical writers.
4. **Capture at every source.** The practice door at the tracked entry point's first decision
   (`_resolve_attempt_target`, gated by `cold_outcomes.first_live_decision()`; the measurement key handed in), a plain
   self-grade's final standing on its freeze's record when key, item, trace hash and interpretation match; the freeze
   (`handlers/practice.record_self_grade_disclosure`, after `patch_checkpoint`); exam Next and the CLI's new exam answer
   (keyed by the persisted answer id; the record looked up at Finish by `staged_exam_record`); teach-back's close
   (`finish_teach_back`, before grading); a lesson's check (`service._answer_check`, before `CK.grade_answer`, through
   `prepare_check_attempt(evidence_submission_id=...)`) and probe (`probes.record_answer`, before `CK.grade_answer`); the
   eliciting answer (`record_eliciting_response`, in its one transaction, through `reveal_ledger.capture_eliciting_response`);
   the historical writers (`@historical_writer`: exam seeding, observation imports, rung-variant self-report, recall
   calibration, the two sims) at application. Package-crossing callers take the entry points re-exported from
   `attempts.attempts` (and `reveal_ledger`), whose edges are already frozen: no new import-linter edge.
   `AttemptDraft.evidence_submission_id` (default None).
5. **The link** (`evidence_capture.link_application`, beside `record_attempt_knowledge` under `not replace_existing`),
   and the eliciting answer's report link (`owner_kind = 'causal_report'`).
6. **Recovery as de-duplication:** the unit's first act is `find_revision`; a found record is returned unchanged.
7. **The proofs** (below).

### Invariants and their tests

| Invariant | Tests | Kind |
|---|---|---|
| LS6-B1 the order | `tests/test_lesson_steps_ls6b_order.py`: `…every_store_places_its_row_on_any_connection_inside_a_transaction_or_alone` (all four stores, repository and supplied connections, consecutive places), `…a_rolled_back_savepoint_frees_its_places_and_a_rolled_back_transaction_commits_none`, `…places_follow_commit_order_across_two_processes` (a child holds its placed row uncommitted; the parent's insert waits and takes the next place), `…deleting_the_largest_exposure_row_never_frees_a_place_a_record_has_seen`, `…each_of_the_six_lookups_is_an_index_read_over_a_large_unplaced_population` (40,000 NULL rows, `EXPLAIN QUERY PLAN`: six covering-index searches, no scan), `…backups_the_snapshot_and_the_jsonl_keep_places_and_records_and_a_rebuild_clears_none` | subprocess + default |
| LS6-B2 one capture unit | `…a_display_committed_by_another_process_during_a_capture_lands_wholly_after_it` (the child reaches its insert under the capture's lock; the record's cutoff excludes it, its place is later) | subprocess |
| LS6-B3 identity | `tests/test_lesson_steps_ls6b_capture.py`: `…resend_of_the_same_revision_finds_its_record_and_changed_words_make_another`, `…unchanged_words_under_an_edited_item_are_another_revision`, `…two_lessons_check_references_are_their_own`, `…an_unkeyed_invocation_is_its_own_identity_and_its_nested_doors_capture_nothing_more`, `…the_cli_preflight_captures_nothing`, `…an_admission_names_the_record_only_when_it_creates_the_row`, `…a_failed_capture_leaves_the_admission_without_a_record`, `…a_resend_to_an_applied_key_returns_todays_result_and_captures_nothing` (the sidecar), `…a_self_grade_final_stands_on_its_freeze…`, `…an_edited_self_grade_final_is_captured_anew_beside_its_freeze`; the id stream: the inertness test's next-id check and its mutation self-test | default |
| LS6-B4 every source | `…every_live_door_links_its_new_attempt_to_a_practice_door_record`, `…each_source_links_its_attempts_to_records_of_its_own_source[exam, teach-back, lesson check, lesson probe, exam seeding]`, `…the_eliciting_answer_links_its_report`, `…an_exam_answer_staged_before_records_existed_is_applied_without_a_link`, `…a_skipped_live_capture_is_never_recorded_historical`, `…replay_a_regrade_and_a_rebuild_capture_and_link_nothing`; static: `SOURCES`, `CAPTURE_SITES`, `…the_link_is_written_only_for_a_new_attempt` | default + static |
| LS6-B5 inertness | `tests/test_lesson_steps_ls6b_inertness.py`: nine journeys (cold task answered; refused then unkeyed; exam sitting; teach-back; eliciting; exam seeding with its rebuild; lesson check; lesson probe; self-grade freeze and final through the sidecar), each run with capture landed and stubbed (`stub_capture`: every entry point, the link and `NEXT`), ids seeded (`normalize_helpers.seed_ids` and the streams of their own), the clock and the model-call stamps frozen, never normalized: results and errors equal, the next authoritative id equal, every pre-285 table equal row for row; faults at the record, its help rows, the link, the build and a read inside the unit, a stale fence binding, a busy database (each: the same answer and tables as the stub); an outer rollback taking the shadow writes with it; three mutation self-tests (a capture that draws an authoritative id, one that writes an existing table, a decision on the record) each detected | default |
| LS6-B6 preservation and export | `tests/test_evidence_order_migration.py` (objects, five altered tables, both AD registries, the fence registry, the fixture empty and unplaced, append-only and every identity guarded, paired anchors, closed help, an application agreeing with its record, the admission's FK); the order test's backup, snapshot, JSONL (learner words present) and rebuild case | default |
| LS6-B7 the census and the gate | the census test (398 sites, inserts, doors, capture callers, no reader of the new objects outside the capture, no unhidden `SELECT *`), and five detector self-tests (a read through a module constant, through an imported constant, a `SELECT *` that keeps the place, a decision on the record id, an unclassified capture caller) | static |

### The base-main comparison

The nine journeys were run once on the base (`git archive c2af235499` into the scratchpad, the base's own conftest,
this worktree's interpreter with the base's `src` first on the path) and once on the branch, each under the same
seeding and frozen clocks, dumping the results, the next authoritative id and every table that existed before 285.
All nine are equal in all three, `schema_migrations` aside (its 285 row and the template's build-time `applied_at`):
443 tables, 300 to 567 rows per journey. It closes the case the two arms cannot (a change unconditional in the shared
code). It is evidence at this tip, not a standing test: a standing comparison needs the base tree in the gate.

### Measured cost (durability lane: production pragmas, WAL, `synchronous=FULL`; this machine, another worker running)

The capture unit before grading: median 45 ms, p95 81 ms over 40 submissions, almost all of it the commit's fsync (a
reveal-row insert's own commit is 43 ms on the same disk). A whole practice submission: median 1,083 ms with capture,
1,076 ms stubbed (within noise of the one extra commit). An ordered insert with 20,000 unplaced rows: median 43.24 ms
placed, 43.27 ms unplaced. Record sizes: a practice record's four JSON columns 709 bytes for a one-line answer; a short
teach-back transcript's payload 490 bytes; both grow linearly with the learner's text, and the export holds each twice.

### Deviations, with reasons

1. **Held help rows** are the door's own observation (the fold's `held_union`, `held_worked`), not re-read under the
   capture's lock: the held reader is the sidecar's callable, and re-reading it in the capture would add a call on the
   answer's path; LS6b-2 reads the whole fold inside its capture. **Question-hint ids** are not collected
   (`question_hint_ids: null`): the door's count is in `help_json`, the rows are unknown, never reported as none.
2. **The freeze-reuse lookup** runs before the capture's transaction (a read of an immutable record); the new-record
   path looks up again inside the unit.
3. **The practice door's record is captured after the door's decision reads** (the decision was taken on its own
   reads; the record's cutoff and watermark are read later under the capture's lock). Correct for a shadow record;
   LS6b-2 decides on the record's window.
4. **A refused-before-grading submission gets a record too**: a record is a capture, not an acceptance (B3).
5. **Entry points re-exported** through `attempts.attempts` (exam, teach-back, the historical writers) and
   `reveal_ledger.capture_eliciting_response` (the causal report's writer), so no frozen cross-package edge or cycle
   grows.
6. **The base-main comparison** is recorded evidence, not a standing test (above).
7. **Sims and seeding write historical records** (one record and one link per attempt): storage in simulated vaults.
8. **LS6-B2** is shown for a display; a verdict or help delivery racing a capture is not separately tested (the same
   write lock orders them).

### Not covered (stated)

- Each surface on the practice door (inline check, pad, workbench, TUI, phone host) is captured through the one tracked
  entry point and tested through it; no surface-by-surface capture test (their own suites pass unchanged).
- No test runs the capture with a real cross-process busy timeout (the busy case raises at the capture's transaction).
- A process killed between a capture's commit and grading leaves a record with no link and no attempt: intended (a
  capture is not an acceptance), not tested.
- The census's "(by module)" classifications await LS6b-2's step 0 read.

### Test runs (each in a 4G scope, `-n 2`, at most 20 files, one run at a time)

Migration and earlier upgrade diffs: 97 passed, then 151 with the registries and fixture tests; infrastructure (AD
tables, collection, export, public tip, rebuild orchestrator, table roles, layout, tracked fixtures, writer fence ×3,
migrations): 396 passed, 2 skipped; exposure behaviour (display accounting, reveal identity, verdicts, feedback,
coldness, intervention outcomes, lesson weight, span view, tutor, delayed checks, TE8a, CLI snapshot, self-grade, LS6a
drain and debts): 318 passed; doors and lessons (CLI attempt, exam, hints H2b, LS3 to LS5, TE1, TE5, TUI): 341 passed;
phone, pads, replay, rebuild, regrade, sims, TE2, TE6: 323 passed, 4 skipped; inline, workbench and door sessions: 560
passed; LS6a and neighbours after the last source change: 137 passed, 1 xfailed; the new files with their neighbours:
105 passed, 2 xfailed; the new tests and the ratchets: 62 passed. Alone: `tests/test_identity_pins.py` 376 passed,
`tests/test_architecture.py` 18 passed, `tests/test_lesson_steps_ls2_census.py` 9 passed,
`tests/test_structure_ratchets.py` 3 passed. `ruff check`, `lint-imports --no-cache` (56 kept) and
`check_gate_partition.py` (37,233: landing 37,166 + arc-close 67) clean at the tip. The capture version is `submission-capture/1` (a name for the contract, not the stage). The landing gate is the orchestrator's.

### Review and redesign (2026-12-10, after the implementation review: "rework")

The implementation review judged the first build "rework": a reproducible case lost an exam answer while Next reported
success. The orchestrator's decisions for this round: a shadow write never joins an authoritative transaction; every
capture that did is removed for LS6b-2; the fence never fails open; identity covers the effective assessment; capture's
costs are bounded; provenance is separated; the census reaches run-time-table readers; the proof compares values and
gains journeys; shadow metadata never reads the caller's clock. `origin/main` (`26f7f97835`) was merged first
(comment-only conflicts in three generated notes, kept as ours and regenerated). Each finding was checked in the code
before acting; none was found wrong.

| # | Finding | Checked | What changed |
|---|---|---|---|
| 1 | A savepoint cannot isolate a capture failure SQLite turns into a whole-transaction rollback | **Confirmed** (exam Next's capture joined `_queue_exam_answer`'s `atomic()`; `AtomicConnection.__exit__` rolls back to a savepoint that SQLite already dropped with the transaction, `_write` caught the cleanup's error, and the outer commit had nothing left) | The rule: a capture is its own transaction, finished before the answer's work begins on its connection, and does nothing on a connection already in a transaction (`evidence_capture._joined`: an `atomic()` or a pinned connection with pending work; the connection is read, never entered, since entering a pinned connection commits). Removed: exam Next and the CLI's exam answer, the eliciting answer, every historical writer (`@historical_writer` is gone; seeding, imports, rung self-report, recall calibration and both simulators are byte-equal to main) and every application link (`link_application`, `insert_application`, the re-exports). Those files were restored to main's text. Tested with real failures: `PRAGMA max_page_count` (a full database), a progress-handler interrupt and a second connection holding `BEGIN IMMEDIATE` each roll the capture back, leave the connection out of any transaction and usable, and leave no record |
| 2 | `would_refuse` returned False on any query error: a stale process whose fence query was interrupted proceeded to the guarded insert and met `WriterFenceRefusal` (a `BaseException`) on an unfenced path | **Confirmed** | `writer_fence.allows_optional_write`: True only for an answered "would not refuse"; any `sqlite3.Error` is no. Tested on the unfenced freeze RPC with a stale fence row and a real progress-handler interruption of the check: the freeze returns as without capture, nothing is raised or recorded, no refusal counted; a self-test shows the trigger's refusal is real when the check is bypassed |
| 3 | The revision hashed the item's inline rubric, not an inherited default rubric | **Confirmed** (`LoadedVault.rubric_for_item` falls back to `default_rubrics[practice_mode]`) | `binding_json.assessment` = `reference_content_hash(item)` and the digest of `rubric_for_item(item)` (the vault's own `content_hash`); the door adds its graded rubric's digest; teach-back binds each asked criterion's content digest. Test: an item without a rubric of its own, its default rubric changed, unchanged words: a new revision |
| 4 | Freeze reuse compared key, item, interpretation and trace only, oldest first | **Confirmed** | Reuse runs inside the capture's transaction, newest first, and also requires the same `assessment`; anything else captures a new practice record. Tests: an item edited between freeze and final captures anew; with freezes under two assessments, a final stands on the one of its own assessment |
| 5 | The time anchor walked the item's linked history; the help guard counted earlier rows (quadratic) | **Confirmed** (measured below) | Migration 285 changed (not landed): help rows carry a distinct `ordinal` (`UNIQUE (submission_id, ordinal)`) and the guard checks `NEW.ordinal < help_row_count` by one lookup of the record; the head fixture was upgraded again from main's 284 file by the documented procedure (thirty-two objects added, five definitions changed, `[285]` only, (0, 0, 0), header bytes 1/1, integrity ok, foreign keys empty, 8,290,304 bytes). The frontier and time anchor are not evaluated (`anchors_json`); the two anchors read are one indexed lookup each. Tests: the last help row's guard costs the same VM instructions for a record of 8 rows and of 512 (the old guard: 148 against 1,656 instructions on the same schema, checked by hand); both anchor queries plan as `SEARCH` with no temporary B-tree |
| 6 | One `observed` help object mixed the door's counts with rows read later; the measurement attributed a later key lookup to the earlier decision | **Confirmed** | `help_json` = `door` (`door_decision`), `fold_rows` (`read_at_capture`), `held_rows` (`door_observation`), `question_hints` (`not_evaluated`); `measurement_json` = `decision` (`door_decision`) and `key` (`read_at_capture`). The draft is not refolded |
| 7 | The census missed run-time-table readers; `MaterialView.rows` returned the place unhidden | **Confirmed**, and one more found: `attempts.facts._select` (`SELECT *` from `reveal_events`, feeding attempt facts) | Hidden at `MaterialView.rows` and `MaterialView.lookup`, `facts._select` and `scripts/reveal_stored_collect.rows`; `dataset._ordered_table_rows` is the intended exporter. The scanner now reads `scripts/`, `+` chains of strings, quoted table names and f-strings whose table is a run-time value; `GENERIC_READERS` classifies all sixty such readers (hides, never an ordered table, named columns or an aggregate, or infrastructure showing every column on purpose) and checks that those classified as hiding do. Detector self-tests added for a quoted and a composed `SELECT *` and for a run-time-table reader |
| 8 | Lesson journeys compared response keys; no journeys for most doors; mocked faults | **Confirmed** | Every journey compares whole returned values; journeys added for a hinted practice answer, the workbench with carried help, a pad, an inline check, an empty stuck answer, the real CLI, the TUI, a generated delayed check, an observation import, a rung self-report and a recall calibration; each runs in a fresh process per arm (process caches, lazy templates and background threads are then the same for both arms), with the sidecar's background threads held (post-attempt work waits, a background job runs where it is started) and the hint latency clocks held, all equally in both arms. Real failures replace the mocked ones (finding 1) |
| 9 | Capture read the caller's clock | **Confirmed** | `finalized_at` reads the system clock (`utc_now_iso()`); no capture function takes a clock. Test: a submission with a caller clock that advances on every read gives equal values and tables with capture landed and stubbed |

**Where the record above was false, corrected.** "Captured at every source" and the source list in step 4: the exam,
eliciting and historical captures no longer exist. "The link" (step 5) and every invariant naming applications: no
application is written in LS6b-1. "Every existing read is as on main (the five readers that select every column hide
the new column)": `MaterialView.rows` and `lookup` and `facts._select` returned the place until this round (no decision
consumed it: downstream code reads named fields, and the identity pins never moved). The census reading "nothing outside
the capture modules reads the column": it could not see run-time-table readers. "Anchors F, A, T, P read": F and T are
not evaluated. The help guard's cost and the time anchor's walk were not bounded.

**What remains capturing, and where its transaction sits.** The practice door: at a tracked entry point's first
decision in `_resolve_attempt_target`, before grading; every live door reaches it outside any transaction (the
journeys show each leaves a record: desktop, hinted, workbench, pad, inline check, empty stuck, CLI, TUI, delayed check).
The self-grade freeze: after `patch_checkpoint` commits. Teach-back's close: in `finish_teach_back` before grading (corrected in the verification round: a simulated
teach-back in `sim/runner` reaches the same code, and until then captured too; since revision 9.3 a close with a
simulator origin captures nothing, like every simulated source). A lesson's check: `service._answer_check`
after `_save_submission` commits and before `CK.grade_answer`. A lesson's probe: `probes.record_answer` before
`CK.grade_answer`. Each is its own transaction; the guard would skip any of them called inside one.

**Inertness evidence, this round.** All twenty journeys, each arm in a fresh process: equal returned values, the same
next authoritative id, every pre-285 table equal row for row, landed against stubbed (run twice: twenty passed both
times); the capturing ones leave a record, the six deferred ones leave none. The same twenty journeys on main
(`26f7f97835`, `git archive` into the scratchpad, main's conftest) against the branch: equal in values, next id and all
443 pre-existing tables (`schema_migrations`' 285 row and build-time `applied_at` aside). Identity pins 376 passed.

**A rule broken during this round, reported.** To compare against main, I first ran the journeys from a script outside
pytest. Outside pytest the test isolation (an empty config directory, the router and hint models off, the Decider's
keys removed) does not apply, so those child processes used the machine's real LearnLoop configuration: the CLI and
TUI journeys made real grading and diagnosis calls through the ChatGPT plan (`chatgpt_low`, `gpt-6.1-sol`; twelve
completed model-call receipts across the two trees), and three debugging runs of the inline-check journey made one real
OpenRouter Decider call each (`perplexity/pplx-decider-v1.2`). The comparisons were rerun inside pytest, where no real
call is made (zero completed receipts for the CLI and TUI journeys); the vaults those calls wrote were scratch copies.

**Not covered.** No phone-host journey (its job runner threads make the order of id draws vary between runs); the
phone reaches the same tracked door. No simulator journey for `sim/runner` and `sim/diagnostic_validation` (both
byte-equal to main; neither calls a capture entry point, checked statically); a simulated teach-back's close captured
like a live one until the verification round, and captures nothing since (tested). A process killed between a capture's commit and grading leaves a record no attempt follows (intended).

**Test runs, this round** (4G scope, `-n 2`, at most 20 files, one at a time): the inertness file's journeys 20 passed
(86 s and 87 s, two runs), its other cases 11 passed; capture 17 passed; order and migration 17 passed; census 15
passed; infrastructure and LS6a neighbours (census, migrations, writer fence ×2, AD tables and readings, collection,
roles, tracked fixtures, layout, rebuild, the stored-reveal script) 464 passed, 2 skipped; the twenty earlier upgrade
diffs 94 passed; lessons, exam, teach-back, reveal, display, tutor, delayed checks, span view, coldness, CLI, TUI and
veil 384 passed; adaptive difficulty and attempt facts 300 passed; hints, pads, workbench, phone, assessment hold,
lessons LS4/LS5, observations, recall calibration, replay and rebuild equivalence 353 passed, 4 skipped, 2 xfailed;
at the tip, the five LS6b-1 test files 80 passed. Alone at the tip: identity pins 376 passed, architecture 18 passed,
LS2 census 9 passed, structure ratchets 3 passed. `ruff check`, `lint-imports --no-cache` (56 kept) and
`check_gate_partition.py` (37,246: landing 37,179 + arc-close 67) clean.

### Verification and limits (2026-12-10, after the verification review: "rework", the last bounded round)

The verification review found the transaction-aborting savepoint and the fail-open fence repaired, and reproduced what
remained. The orchestrator's bar for this round: on connections as production opens them, a capture never loses,
alters or fails an answer through a realistic failure; contrived injections and a disk within a few pages of full are
stated limits, not defects. Mechanism was removed where possible and none added beyond the guards the findings named.

| # | Finding | What changed |
|---|---|---|
| 1 | On a supplied connection with Python 3.12's `autocommit=True`, the capture's `BEGIN IMMEDIATE` survived its `commit()`: an uncommitted record's id was returned and the answer's `atomic()` then refused to start | `evidence_capture._unsupported` (was `_joined`) also skips, logged, unless `connection.autocommit == sqlite3.LEGACY_TRANSACTION_CONTROL`. No capture-owned connection. Test, for `autocommit=True` and `False`: nothing captured, the capture leaves the connection's transaction state and mode as it found them, and the caller's next write goes exactly as it goes with no capture |
| 2 | Freeze reuse ignored the graded contract and rubric, and read and decoded every revision under a key while holding the writer lock | Freeze reuse removed (`_reused_freeze`, `_freeze_binding`, `_Capture.reuse`); `records_for_key` deleted (no other caller). A self-grade final captures its own practice record beside its freeze's. The resend lookup is the store's `REVISION`, one probe of the unique index on (source, key, revision hash), with a plan test |
| 3 | Two error-hunt items alike but for their worked solution had one revision; the trace contract was outside the identity | `assessment()` = the digest of the whole item as the vault loads it (every field a grader could read, and the rest) and of the rubric it is graded by, through `vault.hashes.content_hash` (identity pins unchanged; no `--write`). Deliberately over-inclusive: any item edit is a new revision, the conservative direction; the spec says "the same effective assessment, the same revision" is not promised. Tests: the reviewer's error-hunt pair (`2 + 2 = 4` / `2 + 2 = 5`) and a changed trace contract each give a new revision |
| 4 | `INSERT OR REPLACE` at a help row's occupied ordinal under another help id swapped the row | The help rows' replace guard rejects a collision on either unique identity. Every other table in 285 with more than one unique identity checked: the records' guard already covered both of theirs; the applications have one; the four ordered tables gained a second (the place), so each gains `*_place_given_once` (a REPLACE naming a taken place would delete its holder and give a place a record may have seen to another row). Head fixture upgraded again from main's 284 file by the documented procedure (thirty-six objects added, five definitions changed, `[285]` only, (0, 0, 0), header bytes 1/1, integrity ok, foreign keys empty, 8,294,400 bytes). Tests: the reviewer's exact statement, the same help at its ordinal, and a REPLACE at a taken place on `source_exposure_events` |
| 5 | A simulated teach-back's close captured | `at_teach_back_close` takes `evidence_origin`; a simulator origin captures nothing. Test through `finish_teach_back` with `evidence_origin="simulator"`: no record, the close itself completes. The record's two sentences above are corrected |
| 6 | `reading_exposures._Rows.rows` returned the place and was classified "never an ordered table"; `data_quality.rows` was classified "named columns" though it selects every column by default | `_Rows.rows` hides the place, classified HIDES; behavioural test through its real `source_exposure_events` read (`not_yet_swept`). `data_quality.rows` reclassified to what it does: every column unless named, its only callers reading tables none of which is ordered. The other 58 generic readers re-checked by reading each one's callers (the tables each is handed, and whether a star read reaches an ordered table): none changed. Two classifications changed in all |
| 7 | A cold task's measurement key was labelled `read_at_capture` though derived from the door's inputs; `table_roles` described application writes as present | A `followup_task:` key is `derived_from_door_inputs`; a delayed check's key (or its absence) stays `read_at_capture`. Tests for both. The roles comment says the applications have no writer yet |
| 8 | The fault tests checked a reveal write, not the answer | Each real failure (a page cap at the record's first new page, a progress-handler interrupt inside the capture's transaction, a second connection holding `BEGIN IMMEDIATE` across the capture) is met inside the capture of a whole live answer on one borrowed connection; the test continues that answer and compares it with the same answer with capture stubbed: the same returned value, next authoritative id and every pre-285 table, no record, and the capture's skip was the SQLite error itself |
| 9 | Limits the bounded rule does not remove | Stated as accepted in B16, naming the reproductions: (a) a capture commits before the answer, so on a database within a few pages of its limit it can take the space the answer needed (the reviewer's 40-page cap and 100,000-byte answer); (b) a borrowed connection whose COMMIT and ROLLBACK are both refused loses its pin (the reviewer's authorizer); (c) a successful capture resets `defer_foreign_keys` (no production caller sets it; a static test fails the day one does); (d) timing and interleavings with background workers, which the journeys hold still; no phone-host journey; (e) `BaseException`s propagate by design; (f) unkeyed records and several revisions under one key cannot be joined exactly until links exist |

Not done, by instruction: a capture-owned connection, a storage budget, persistence after the answer, real-worker
interleaving harnesses, a phone-host journey.

**Test runs, the verification round** (4G scope, `-n 2`, at most 20 files, one at a time): the five LS6b-1 test files
88 passed; the twenty-one earlier upgrade-diff files 53 and 44 passed. Alone: identity pins 376 passed, architecture
18 passed, LS2 census 9 passed, structure ratchets 3 passed. `ruff check`, `lint-imports --no-cache` (56 kept) and
`check_gate_partition.py` (37,254: landing 37,187 + arc-close 67) clean. References regenerated under `env -i` and
validated (no errors).

**Rules broken during this round, reported.** Before the orchestrator's isolation rule was applied to them, the head
fixture's upgrade and check scripts and two one-line Python commands that import learnloop (a backup copy, a list of
a model's fields) ran outside pytest without `env -i`; none can make a model call (database copies and migrations
only). And a shell word-splitting mistake started one pytest run with no file list (the whole suite, `-n 2`, in a 4G
scope) for about three minutes before it was stopped; nothing it wrote is tracked.

## LS6b: census (2026-12-10)

Branch `lessons/ls6b`, at `origin/main` `c2af235499` (LS6a landed at `e9feda852b`, migration head 284). No test was run
and no model was called.

**How I searched.** (1) An AST scan over `src/` (a scratch script, not committed) listing, for every mention of a token,
the innermost enclosing function: the exposure and help tables (`reveal_events`, `reveal_verdicts`,
`reveal_judgment_inputs`, `reveal_watermarks`, `lesson_checks`, `help_assists`, `question_events`, `hint_equivalent`,
`source_exposure_events`): 342 function sites, 102 of them for the first five tables; and every shared reader helper
(`answer_shown`, `read_answer_shown`, `answer_shown_where`, `items_shown`, `shown_exists`, `rows_shown`, `total_shown`,
`shown_before_sql`, `submit_exposure`, `production_admissibility`, `production_reveal_ids`, `answer_exposure`,
`topic_exposure`, `primed_if_exposed`, `auto_primed_draft`, `verdict_rows`, `reveal_events_for_target`,
`reveal_verdict_rows_for_target`, `reveal_knowledge`, `stream_rows_for_target`, `gave_away_by_verdict`,
`verdicts_between`, `items_revealed_between`, `serve_time_exposure`, `shown_items`, `repository_knowledge`,
`attempt_knowledge`, `connection_knowledge`, `vault_knowledge`, `current_watermark`, `stamp_watermark`,
`cold_task_holds`, `reveals_holding`, `answer_provenance`, `submit_decision[_and_inputs]`, `check_once_at_attempt`,
`cold_check_due_now`, `verdict_ledger_source`, `verdict_given_items`): 121 sites. (2) `grep` for every `INSERT INTO`,
`UPDATE` and `DELETE FROM` on those tables and on `followup_tasks`, and for the callers of every writer found
(`insert_reveal_event`, `record_reveal[_strict]`, the routine-display and repair writers, `record_input`, `insert_check`,
`insert_assist`, `mark_shown`, `insert_source_exposure_event`, `record_shown_spans`, `write_event`,
`insert_delayed_event`, `withdraw_cold_measurement`, `defer_followup_task`, `expire_followup_task`,
`consume_followup_task`, `create_followup_task`, `serve_eligibility.gather` / `decide` / `retime`). (3) LS6a's door
inventory (`tests/test_lesson_steps_ls6a_census.py` `DOORS`) as the list of acceptance surfaces, each door read. Each
row below was read at the cited function; rows marked *(by window)* were classified from the function's window
arguments and docstring rather than a full read of every consumer downstream. Sites that only render text, report
counts or serve UI (companion, transcripts, Reader reports, telemetry) are counted in the last row of table 3 and not
listed one by one.

### 1. Exposure and help writers

"Instant" is the moment of the exposure the row represents; "transaction" is where the row commits. `RE` is
`db/stores/questions.QuestionStoreMixin.insert_reveal_event` (the one insert into `reveal_events`; it opens
`self.connection()` and commits, which inside a caller's `atomic()` is that transaction).

| # | Writer (file: function) | Table | Instant represented | Transaction |
|---|---|---|---|---|
| W1 | `source_retrieval/display_accounting.record_lesson_display` (from `teacher/service`'s display accounting: an accepted turn, a figure, grader feedback, a probe's first serve) | `reveal_events` via `record_reveal_strict` → `RE` | the lesson display's publication | the accepted turn's own `atomic()` (strict: a failure rolls the display back) |
| W2 | `display_accounting.record_tutor_display` (from `tutor/tutor_qa`) | `reveal_events` (tutor answer, cited spans) | the reply's display | each row its own commit (best effort, `record_reveal`); **not** the transaction of the `question_events` update (W14) or the judgment input (W12): a tutor display's writes are three commits |
| W3 | `display_accounting.record_comparison`, `record_retrieval` (Compare Sources, Find Sources after an attempt) | `reveal_events` | the display | own commit (best effort) |
| W4 | `reveal_ledger.record_repair_display_reveals` ← `handlers/feedback` (first feedback open), `diagnosis/split/card.debit_displayed_repairs`, `debit_escalated_repairs` | `reveal_events` (`repair_display`) | the repair's first display | own commits (best effort) |
| W5 | `reveal_ledger.record_feedback_answer_display_reveal` (`handlers/feedback`) | `reveal_events` (routine `answer_display`) | each moment the answer is on screen (renewed every interval); counts by **coverage** in time | own commit; `created_at` passed by the writer |
| W6 | `reveal_ledger.record_self_grade_disclosure_display` (`handlers/practice._record_disclosure_display`) | `reveal_events` (routine, unlinked, carries the frozen trace's hash) | each display of the key on a pending self-grade | the RPC's `atomic()` with the ownership check |
| W7 | `reveal_ledger.record_self_grade_disclosure_reveal` (`handlers/sessions.settle_self_grade_disclosure`) | `reveal_events` | **retrospective**: restates the key displays W6 already recorded; committed draft: a linked row after the attempt; abandoned: an unlinked row stamped at settlement | own commit (best effort) |
| W8 | `reveal_ledger.record_answer_display_reveal` (`tui/screens/feedback`: the worked answer after an empty stuck answer) | `reveal_events` (`answer_display`, linked) | the display after the attempt | own commit |
| W9 | `teacher/probes.record_answer` (the overlap row, basis `lesson:<id>`) | `reveal_events` | **retrospective**: teaching delivered earlier in the lesson, measured against the probe's answer | the probe answer's application `atomic()`, after grading |
| W10 | `handlers/hints._deliver`, `handlers/workbench_help._deliver`, `handlers/figures` (attempt figure) | `reveal_events` + `help_assists` (W13) | the help's delivery | one `atomic()` with the help row's shown mark or insert (strict) |
| W11 | `intent/inline_administration` (opened veil, selective-veil exposure); `workbench/compare_methods.open_comparison` | `reveal_events` (direct `RE`) | the opening; the comparison's display | the administration's `atomic()`; the comparison's `atomic()` with its `help_assists` row. The comparison **forward-stamps** `created_at` to `max(now, attempt + 1 s)` so it falls after its attempt |
| W12 | `tutor/reveal_inputs.record_display_input` → `db/stores/reveal_verdicts.record_input` (takes a **connection**) | `reveal_judgment_inputs` | the tutor reply's display (what was shown) | its own `atomic()`, after W2's rows |
| W13 | `db/stores/help_assists`: `insert_assist` (hint, workbench help, figure, comparison, `teacher/service._record_help`, `tutor_qa.withheld_record`, authored-hint reveal via `hints/telemetry.record_authored_reveal`), `mark_shown`, `mark_bridge_shown`, `settle_bridge`, `settle_compare`, `bind_figure`, `bind_workbench_rows` | `help_assists` | `shown_at` (delivery), distinct from `requested_at`; an authored hint has **no reveal row** (counted at level 3 by the server, or by the client's `hints_used`) | the delivery's `atomic()` (UPDATE `shown = 1, shown_at`); `mark_shown` refuses once the submission's attempt exists |
| W14 | `tutor/tutor_qa.ask_question` → `update_question_event_answer` (`hint_equivalent`), `reader/reader_dialogue` (`_record_cold_hint_equivalent`, `submit_reading_question`), `source_retrieval/library_ask`, `handlers/reader_tutor` | `question_events` | the answered question (help counted as a hint) | own commit |
| W15 | `repository.insert_source_exposure_event` ← `display_accounting.record_shown_spans` (interventions, chat telemetry, library ask ×2, library exercises, Reader tutor), `reader/span_view` (×2), `reader/workbench._record_book_exposure`, `diagnosis/remediation` (a repair's delivery) | `source_exposure_events` | the passage's display | own commits. **Rows are deleted** with their source (`Repository.delete_source_artifact`) |
| W16 | `db/stores/lessons.insert_check` ← `teacher/checks.record_answered_check`, `withdraw_check` (takes a **connection**) | `lesson_checks` | a lesson's check answered or withdrawn: for every other measurement on the learning object, re-teaching (`delayed_check_exposure.topic_exposure`) | the check answer's `atomic()` with its attempt; the withdrawal's own `atomic()`; `created_at` passed by the caller |
| W17 | `attempts/reveal_verdict_job` → `reveal_verdicts.insert_verdict` | `reveal_verdicts` | knowledge about a display (not exposure); its `seq` is already `MAX + 1` in the statement | the job's transaction |
| W18 | `db/stores/source_service` (`instructional_impressions`) | impressions | a proposal strip showing a prompt | own commit; read only by live selection (`shown_items`) |
| W19 | `_apply_attempt_in_transaction` → `practice_attempts.primed`, `hints_used`; `record_attempt_knowledge` (`reveal_watermarks`) | attempt row | the answer's own exposure and help, as decided | the application transaction |

**Found against revision 8:** revision 8 ordered three stores (reveal rows, judgment inputs, `lesson_checks`). Two more
exposure ledgers feed attempt-relative decisions: `source_exposure_events` (the final coldness receipt's scan,
`attempts/coldness_receipt._scan_exposures`, and independence readers), whose rows can be deleted; and help, carried
by `help_assists` (`shown_at` updates) and `question_events` (`hint_equivalent`), neither of which a display order
reaches. A tutor display is three commits (W2, W12, W14), so a submission can fall between them. Several writers pass
`created_at` themselves (W5, W11's forward stamp, W16), so a stamp is not the insert instant. The codebase already has
two counter-free orders: `reveal_verdicts.seq` (`MAX(seq) + 1` inside the inserting statement) and
`attempt_application_order.sequence` (`INTEGER PRIMARY KEY`, migration 261).

### 2. Acceptance surfaces

"Final payload" is when the evidence-bearing payload reaches the server; "identity today" is what deduplicates it; the
last column is where revision 9 captures the submission record.

| # | Surface (file: function) | Final payload reaches the server | Identity today | Record captured (revision 9) |
|---|---|---|---|---|
| A1 | Practice desktop, Check once, cold and delayed checks, diagnostic probes, placement (`handlers/practice.submit_attempt_on`) | the RPC, after `answering_key` (a successor key when the bound offer was answered elsewhere) and before grading; `_stamp_hint_submission` already stamps `help_assists.submitted_at` before grading | `submission_id` (client key); `attempt_submission_receipts`; unique `practice_attempts.submission_id` (migration 053); `_cached_submission` returns a committed attempt's result **without comparing the text**; LS6a admission unique on (`submission_id`, `payload_hash`, `measurement_key`) | `_resolve_attempt_target`'s first door decision under `cold_outcomes.track` (the live entry points), before grading |
| A2 | Phone host (routes into A1; requires a submission key; refuses self-grade) | as A1 | as A1 | as A1 |
| A3 | Inline check (`handlers/inline_checks.check_submit_inline`) | as A1, key `IA.attempt_submission_key(submission_id)`; the administration is reserved first | administration token + key | as A1 |
| A4 | Pad block (`handlers/pads._hand_to_attempt`) | as A1, key `pad:<id>` | as A1 | as A1 |
| A5 | Workbench (`handlers/workbench.workbench_submit`) | as A1, key `WB.submission_id_for(session)`, composed answer | as A1 | as A1 |
| A6 | TUI (`tui/screens/feedback.FeedbackScreen._submit`, `tui/screens/practice.PracticeScreen.submit_stuck_empty`) | the library door call | the draft's `submission_id` if any | as A1 (same tracked doors) |
| A7 | CLI (`cli/app.attempt`) | after the answer is typed; `validate_attempt_draft` and `plan_grading_calls` are preflight, before it | none beyond A1's | as A1; never at preflight |
| A8 | Empty stuck (`handlers/practice._record_empty_stuck`, TUI) | the RPC; recorded at once as a zero | as A1 | as A1 |
| A9 | Self-grade freeze (`handlers/practice.record_self_grade_disclosure` without `display_id`) | the freeze RPC: the whole trace into the session checkpoint (`patch_checkpoint`), before the key is shown | (`session_id`, `submission_id`, item) in the checkpoint; mutable | the freeze RPC, source `self_grade_freeze`, binding the trace's hash and item |
| A10 | Self-grade final (A1 with `self_grade`) | A1 | A1; an edited trace loses the exemption (`reveal_ledger.serving_draft`) | reuses A9's record only for the same key, item and trace hash; else a new record at A1 |
| A11 | Exam Next (`goals/exam_session.queue_exam_answer`) | Next, inside its `atomic()`; replacement text refused | (`session_id`, `practice_item_id`) row; attempt id `keyed_ulid(answer id)` | the same `atomic()`, source `exam_answer` |
| A12 | Exam CLI answer (`exam_session.record_exam_answer`, a new answer) | with its grade, inside its `atomic()` | as A11 | the same `atomic()` |
| A13 | Exam Finish (`exam_session._apply_and_complete`) | no new payload: applies A11/A12 answers, each in its own `atomic()`, `reveal_window_bounded` at its own instant | as A11 | none: applies with A11's record; an answer staged before LS6b-1 has none (legacy) |
| A14 | Teach-back close (`tutor/teach_back.finish_teach_back`, early finish included; pad teach-back) | the closing request renders `transcript_md` and the asked criteria, then grades | `conversation_id` (the paid-result operation key; a changed transcript is another request) | in `finish_teach_back`, after rendering and before grading, source `teach_back_close` |
| A15 | A lesson's check answer (`teacher/checks.record_answered_check`) | `lesson.turn` `answer_check` (LS3's input row), graded in the step | the lesson input and check ref; attempt id | in the step before grading, source `lesson_check_answer` |
| A16 | A lesson's probe answer (`teacher/probes.record_answer`) | `answer_probe`, graded in the step | the probe's attempt id (minted at serve) | in the step before grading, source `lesson_probe_answer` (the overlap row W9 moves before it under the tag) |
| A17 | Eliciting repair answer (`diagnosis/causal_attribution.record_eliciting_response`) | the request (model-free) | the causal report | its one transaction (LS6a), source `eliciting_response`, owner kind `causal_report` |
| A18 | Historical writers: exam seeding (`goals/exam_seeding.seed_exam_attempts`), observation imports (`attempts/observations._emit_attempt`), rung-variant self-report (`content/authoring/rung_variants.request_rung_variant`), recall calibration (`learner/recall_calibration._attempt`), sims (`sim/runner._simulate_one_attempt`, `sim/diagnostic_validation._submit_response`) | at application; some at a **backdated** instant (window bounded at their own instant) | the attempt id | at application, source `historical`, interpretation `historical` |
| A19 | Regrades, adjudications | none (existing evidence) | the attempt | never: reuse the attempt's record |
| A20 | Replay and rebuild (`attempts.replay_existing_attempt`, `replace_existing`) | none | the attempt | never: read the attempt's record |

`attempts.reveal_total_for_submission` has no production caller (tests only).

### 3. Readers of exposure or help that feed a decision

Classes: **SUB** (the submission's own decision: switches to the record's frozen window), **HELP** (the submission's
help: switches to the frozen help), **OWN** (independence of an evidence owner: its upper bound switches to the owner's
cutoff, its own lower bound kept), **HIST** (a later reading of an applied answer: switches to that answer's frozen
window when it has one), **LIVE** (a current-state or serving question: must not switch), **REC** (LS6a's measurement
records). "Upper" is the read's upper bound today; "lower" its lower bound; knowledge is how verdicts are admitted.

| # | Reader (file: function) | Lower today | Upper today | Knowledge | Decision fed | Class |
|---|---|---|---|---|---|---|
| R1 | `attempts/attempts.auto_primed_draft` (door and application) → `serve_eligibility.submit_exposure` (via `gather`) | item's last attempt (`created_at`, exclusive; linked post-attempt rows inclusive); routine rows by coverage from `at` | none live (every committed row; a routine row stamped after `at` counts); `window_until` for historical writers | the draft's watermark (`stamp_watermark`, a separate read) | `primed` forced; auto-prime total | SUB |
| R2 | `attempts.submit_decision_and_inputs` → `serve_eligibility.decide(SUBMIT)` (door, graded door's own check, application `compute_attempt_application` → `_resolve_attempt_target`) | as R1; tasks: open tasks now | as R1 | as R1 | admit, refuse (late refusal), task claimed | SUB |
| R3 | `delayed_check_exposure.for_live_answer` → `answer_exposure` → `topic_exposure` (`primed_if_exposed`, in the application) | the check's commitment (or ready) | `at` = application (`until=now`) | draft watermark | the answer primed; the check `exposed` with the attempt | SUB |
| R4 | `attempts/hint_fold.read_fold`, `refolded_draft` (application refold), `attach_keyed` / `attach_keyless` / `attach_held`; `handlers/practice._server_hint_fold`, `_held_reader`, `_held_parts_with_window`, `_window_authored_reveals`; `handlers/workbench._carried_server_hints` | keyed: the submission key; keyless: the session's rows after the item's last attempt; held: open workbench problems | door read; **re-read in the application transaction** (only raised) | none | `hints_used`, `primed`, worked help taken (help-taken conversion), the rows attached | HELP |
| R5 | `tutor/tutor_qa.hint_equivalents_for_submission` (`handlers/practice`, `handlers/workbench`, `handlers/tutor_qa`) | item's last attempt `created_at` | the door's read (not re-read) | none | question hints folded into `hints_used` | HELP |
| R6 | `serve_eligibility.check_once_at_attempt` ← `scheduling/intent/serving` (`cold_at`, settlement), `daily_plan/check_delivery._answer`, `intent/inline_administration.outcome` | the item's previous attempt; the check's commitment | the attempt's `created_at` (application instant) | the attempt's recorded watermark | whether an attempt answered a Check once cold (commitment satisfied) | SUB (a measurement revision 8 did not list) |
| R7 | `attempts/reveal_decisions.stamp_watermark`, `decision_knowledge`, `record_attempt_knowledge` | — | the verdict maximum at the door's read | — | what verdicts every SUB read applies | SUB |
| R8 | `reveal_ledger.production_admissibility` / `production_reveal_ids` ← `teacher/probes.record_answer` | caller's `since` (none: lifetime) | `produced_at` = now inside the write lock (application) | the probe draft's watermark | the probe's independence (`diagnostic_exposure`) | OWN |
| R9 | the same ← `placement/state.evaluate_independence`, `field/outcomes._qualifies_for_field_memory_retrieval` | lifetime / caller's | the production's `created_at` | the attempt's recorded watermark | placement evidence; field memory | OWN |
| R10 | the same ← `diagnosis/causal_attribution.record_eliciting_response` | lifetime | the request instant, in its one transaction | live | the causal report's independence | OWN |
| R11 | `diagnosis/probe_episodes` (`known_exposure`, `probe_answer_admissibility`, `answer_exposure`, `_reread_exposure`, `effective_episode_observations`, `revised_observation_row`), `diagnosis/probe_evidence._record_presentation_observation` | the presentation | the answer | the attempt's | probe observations admitted | OWN |
| R12 | `substrate/intervention_outcomes._passes_intervention_coldness_checks`, `exposure_evidence` *(by window)* | intervention | the outcome attempt | connection's | intervention outcome coldness | OWN |
| R13 | `attempts/coldness_receipt._evaluate`, `_scan_exposures` (reveals, `source_exposure_events`, `question_events`, deliveries), `evaluate_final_coldness`, `repair_surface_hard_contamination` | the source attempt (repair) or `certified_at` (certification) | the cold attempt's `created_at` (application) or `now` | the cold attempt's | final coldness receipt (sibling and context exposure); the repair-effect claim | HIST (also runs inside withdrawal, R26) |
| R14 | `learner/lesson_weight.qualifying_outcomes` (`shown_before_sql`: no reveal on the item before the attempt), `_checks`, `tables_through`, `_replay_in_snapshot`, `any_lessons`, `lesson_check_mass` | lifetime (before the attempt) | the attempt's `created_at` (`before`) | the attempt's watermark (SQL twin) | which attempts resolve a lesson check; the check's mass (runs under rebuild) | HIST |
| R15 | `tutor_qa.hint_equivalents_for_attempt` (`handlers/serializers`), `hints/report._other_assistance`, `attempts/facts.collect_facts` / `_facts` | the previous attempt | the attempt's `created_at` | — | the attempt's reported question hints and assistance class (`facts` feeds the field and diagnoser reads) | HIST |
| R16 | `learner_context._traces` (`shown_exists` per trace) | lifetime | each trace's attempt | the attempt's | the grader's and diagnoser's context ("exposed before this answer") | HIST |
| R17 | `diagnosis/text_gaps/provenance._revealed_before` *(by window)* | lifetime | `at` (the reading) | connection's | a text-gap's provenance | HIST |
| R18 | `recognition/ledger._reveals`; `router/outcomes._Ledger._index_exposures`, `_index_presentations` *(by window)* | lifetime | each attempt's time (exposures indexed by time) | — | recognition's reading of an attempt; the router outcome's coldness covariates | HIST (Q33) |
| R19 | AD: `adaptive_difficulty/serve_inputs.pre_exposed`, `history_card._Reads` (bounded at `served_at`), `material_view.MaterialView` (`reveals`, `withheld_reveal_ids`, `_lesson_exposure`), `replay.load_events`, `outcomes.help_questions_from_rows`, `report._delayed_exposures` | serve / lifetime | serve instant / now | the vault's | AD's serve-time inputs and training history | LIVE (serve-time records, frozen when served); AD's per-attempt help features: Q33 |
| R20 | Serving: `scheduling/scheduler.cold_check_decision`, `_defer_revealed_cold_followups`, `deferred_cold_followups`; `diagnosis/probe_presentations` (PROBE); `diagnosis/quick_check._candidate_items`; `scheduling/intent/serving` (`eligibility`, CHECK_ONCE); `serve_eligibility.cold_check_due_now` ← `daily_plan/put_off.deferrals`, `learnloop_sidecar/deferral_view.deadline_check` | task / check creation; last attempt | now | live | serve, defer, withdraw, label | LIVE (its writes: R26, R27) |
| R21 | Delayed checks, serving side: `scheduling/lesson_delayed.exposure_since`, `current_state`, `lifecycle`, `due_items`, `serve_refusal`, `record_exposures`; `lesson_delayed_serve` (serve path); `delayed_checks.revealed_items`; `teacher/delayed.commit_checks`, `delayed_generated.screen`, `exposure_of` | commitment | now | live | close the check; publish or not | LIVE (closure); the answered-state readers (`state`, `lifecycle`, `forecast_report.resolve_lesson_check`) also read entitlement (B9) |
| R22 | Selection and protection: `db/stores/source_service.shown_items`, `serve_time_exposure`; `scheduling/intent/followup_gate`; `diagnosis/followups._recheck_source_first_independence`; `scheduling/serving_exclusions.out_of_timing_serving_exclusions` (`items_revealed_between`); `daily_plan/objective_inputs.check_eligible_items`; `practice_index/retrieval.filter_context`; `source_retrieval/deliverable_path.check_item`; `content/sources/exam_material.exposed_items`; `instructional/exposure.independent_check_eligibility`, `studied_worked_examples`; `instructional/reader_followups.revealed_families`; `intent/inline_administration.mark_released` | lifetime / window | now | live | what may be served, held out, offered | LIVE |
| R23 | Lesson-side accounting: `teacher/service` (`_receipt`, `_receipt_exposure`, `_close`, `_delayed_screen`, `partial_receipt_in_transaction`, `_lesson_reveals`), `teacher/displays.screen_inputs`, `teacher/brief` | the lesson | now | live | receipts, screens, the lesson's own guards | LIVE |
| R24 | Budgets and summaries: `diagnosis/remediation.episode_reveal_spend`; `daily_plan/router_card.CardGatherer._interaction`; `router_objective` (`question_state._reveals`, `_assists`, `checks.Ledger`, `picks`, `cold_timing`); `hints/service.reveal_basis`, `reveal_exempt`; `handlers/figures._reveal_written`; `hints/outcome`; `workbench` (`help_outcomes`, `ladder.served_claims`, `check.session_calls_on`, `passage_draw`) | episode / week / item | now | — | a repair's reveal budget; router inputs; idempotence of writers | LIVE |
| R25 | `attempts/cold_outcomes` (`_admit`, `_observe`, `_reveal_bases`, `lesson_names`), `teacher/cold_report` | admission's seen set | application | draft's | LS6a's admission and disposition | REC |
| — | Not decisions: transcripts, companion, Reader reports and manifests, `hints/report*`, `router_objective/report`, `ops/contamination/report`, telemetry, source analytics, field classification CLI, evaluation banks (the remaining table sites) | | | | | not classified as readers |

Counts: SUB 5 rows (R1, R2, R3, R6, R7), HELP 2 (R4, R5), OWN 5 (R8 to R12), HIST 6 (R13 to R18), LIVE 6 groups (R19
to R24, about 60 functions), REC 1 (R25). The census test (revision 9, B11) holds the per-function list.

**Found against revision 8:** a Check once (intent commitments and inline administrations) is a cold measurement decided
at the attempt (R6, bounded at the application instant), outside LS6a's measurement scope and absent from revision 8's
reader list. Help totals have two sources (R4, R5) and the question source has a gap on main today: a hint-equivalent
question asked between a submission's door read and its application is counted by neither that submission (read at the
door) nor the next (its window opens at the first one's application), while the post hoc reconstruction (R15) counts it
for the first. Timeline readers (R18) and the grader's context (R16) read exposure per attempt by time. The serving
path of a generated check reads its exposure inside its write transaction (`lesson_delayed_serve`), while the worker
(`record_exposures`) and the door (`serve_refusal`) read before theirs.

### 4. Lifecycle writers (close, withdraw, retime or expose a measurement)

| # | Writer (file: function) | What it does | Transaction | Driven by |
|---|---|---|---|---|
| L1 | `scheduling/scheduler.apply_eligibility_writes` → `serve_eligibility.retime` → `remediation` store `defer_followup_task` | pushes a cold task's `not_before` (monotone; never `expires_at`) | own commit per task | a routine display or reveal since the task (exposure) |
| L2 | `apply_eligibility_writes` → `diagnosis/remediation.withdraw_cold_measurement` (reasons `COLD_CHECK_ANSWER_SHOWN`, `COLD_CHECK_PRACTISED_SINCE_SCHEDULED`) | causal outcome `WITHDRAWN`, final coldness receipt (R13), task expired, episode abandoned and reservation released | one `atomic()`, task re-read inside | exposure; an attempt since the task |
| L3 | `remediation` assisted reschedule (stage `submit`, `COLD_CHECK_HELP_TAKEN`) → L2 with `release_reservation=False`, then a replacement task | as L2, plus a fresh `cold_retry` | L2's, then the creation | another (assisted) attempt |
| L4 | `remediation` store `due_followup_tasks` (lazy expiry sweep at serving builds), `expire_followup_task` (stale certificate) | `expired`; releases the episode's reservation | own commit | time (`expires_at`); a withdrawn claim |
| L5 | `remediation` store `consume_followup_task` | `consumed` with the attempt | the answer's application | the answer |
| L6 | `scheduling/lesson_delayed.record_exposures` (the worker) | `identity.withdraw` + `exposed` | one `atomic()`, exposure read **before** it | exposure since the commitment |
| L7 | `lesson_delayed.serve_refusal` (a door) | the same pair | one `atomic()`, read before it | exposure |
| L8 | `scheduling/lesson_delayed_serve` (serve and publish) | `exposed` (`SHOWN_BEFORE_PUBLICATION`, or exposure), `served`, `missing` (content gone) | one `atomic()`, read **inside** | exposure; the lesson moving since the claim; content |
| L9 | `teacher/delayed_generated.screen_and_commit`, `screen_at_serve`; `teacher/delayed_drain` (LS6a) | `ready` or `missing`; a screen's `exposed` verdict | the caller's / one `atomic()` | the committing lesson's screen (a verdict, not row exposure) |
| L10 | `attempts/delayed_check_exposure.record_answer_exposure` (from the application) | `exposed` with the attempt | the application | the answer's own exposure (R3) |
| L11 | `intent/inline_administration.mark_released` | an administration released (never cold again) | own | no candidate servable cold (exposure) |
| L12 | Check once settlement (`scheduling/intent/serving`, `commitment_events` `disposition_changed`) | satisfied or not by an attempt | the settlement's | R6 at the attempt |
| L13 | Episode closure, item retirement or edit (`deactivate_practice_item_serving`), binding staleness | ends entitlement | their own | unrelated to exposure |
| L14 | `teacher/checks.withdraw_check` | a lesson's check withdrawn (overlap) | own | the lesson's display overlap |

Every cold task created today carries `expires_at` (the three creation sites: `remediation` ×2,
`goals/certification_cold_probe`); the column is nullable, so older rows may lack it. A generated delayed check has a
due date and no expiry: `lesson_delayed.past` makes only a check still being written `missing`, never a ready one.
Ownership is checked at a submission's acceptance (`handlers/sessions.require_owned_session`): a device handoff does not
end an accepted submission; a session that has ended refuses later writes, a resend included.

## Revision 9: the third design review verified; Option B made an implementation contract

The third design review (of revision 8's Option B, 2026-12-10; kept outside the repository) judged "build LS6b-1 after
the changes below; do not switch readers yet" and gave eight findings. Each was checked in the code at `c2af235499`
before use. The spec now carries **revision 9 (draft)** of §6.1B, §13.8's LS6b part, §14, §15 and §17 (and the status
lines, §6's heading, §6.3's first paragraph, §6.4, §18, §19); Option A is out of the spec. Revision 8's replaced text,
Option A's whole section included, is in appendix E.

### R9.1 The review's findings, checked

| # | Finding | Verified | Where revision 9 answers it |
|---|---|---|---|
| 1 | LS6b-1 and the activation contract contradict each other: B11 writes records at every source, B5 says attempts before the tag have no record, LS6-B12 says nothing below the tag writes one; replacing `stamp_watermark`'s read in LS6b-1 changes decisions | **Confirmed** (the three sentences are in revision 8; `attempts/reveal_decisions.stamp_watermark` is a separate read whose value every submit decision applies) | B5: a record's `capture_version` and its immutable `interpretation` (`legacy`, `submit_order`, `historical`), chosen at capture from the writer fence's tag; presence never selects; LS6b-1 writes `legacy`/`historical` only and keeps `stamp_watermark` as today; the straddling cases (exam staged before or during LS6b-1, a freeze, a grading or recovery across activation, a regrade, a rebuild) each named; LS6-B12 rewritten to forbid `submit_order` interpretation, not capture |
| 2 | The record needs an authoritative identity and replay contract; relation to LS6a's admission | **Confirmed**: `_cached_submission` (`handlers/practice`) checks the item and returns the committed result without comparing the text; `practice_attempts.submission_id` is unique (migration 053); a lesson probe has an attempt id and no practice key; an eliciting response writes a causal report, not an attempt; a freeze is a checkpoint field with no paid capture; the admission exists only for a measured live submission, includes refusals before grading, is unique on (`submission_id`, `payload_hash`, `measurement_key`), and teach-back has none (LS6a deviation 2) | B3: one canonical table `evidence_submissions` (the payload itself, its versioned hash, the assessment binding, help, measurement, the knowledge pair and anchors), identity (`source`, `submission_key`, `payload_hash`) as the server-owned revision; changed words under a key are a new revision, one attempt per key still (the first applied revision owns it; an applied key returns today's result and captures nothing); `evidence_submission_applications` links each attempt or causal report to its record in the application transaction; capture versus acceptance (an admission with `admitted` referencing the record); lookup before any exposure read; regrades and replay reuse. The admission gains `evidence_submission_id`; LS6a rows keep their meaning |
| 3 | Three ordered stores do not cover help (`help_assists` shown updates, the transactional refold, carried help) | **Confirmed**: `help_assists.mark_shown` is an UPDATE of `shown, shown_at`; `hint_fold.refolded_draft` re-reads the fold in the application transaction and only raises; an authored hint has no reveal row; question hints come from `question_events` | B7: the help is frozen in the record (the fold's scalars and every counted `help_assists` and `question_events` id, read in the capture transaction); a `submit_order` application uses it without a refold and attaches only those ids; help shown after capture is carried to the next answer on the item (the reviewer's warning about hiding it) |
| 4 | Pending transitions lack a lifecycle and provenance model | **Confirmed**: LS6a has no sweep; follow-up tasks have `expires_at` and retiming never extends it (`defer_followup_task`); a generated check's due date is not an expiry (`lesson_delayed.past`); handoff is not abandonment (`require_owned_session`); `withdraw_cold_measurement` writes an outcome, a receipt, the expiry and the episode's end in one transaction; the worker and the door read exposure before their transaction | B9: a table per measurement. No stored pending state: a cold task's exposure- or attempt-driven withdrawal is held, inside the withdrawal's own transaction, while an entitled unresolved submission exists, bounded by the task's `expires_at` and the existing terminal events; a retime applies at once and the accepted answer keeps the task it was bound to at capture; a generated check is closed at once (with its causes stored) and an entitled answer still answers it cold. Entitlement is the answer's own frozen decision, so the verdict dimension is in it |
| 5 | Legacy, shadow-captured and tagged rows need a compatibility matrix | **Confirmed** (revision 8 left all five of the reviewer's cases open) | B6: the frozen window with three anchors (the frontier of `submit_order` cutoffs, the largest legacy application position, the latest unlinked or historical attempt's time) and the unpositioned rows by time bounded at `finalized_at`; the matrix of row kinds by interpretation, live and rebuild |
| 6 | The allocator's operational contract (connections, backup, repair, rebuild, old writers, verdict association) | **Confirmed**: `lessons.insert_check` and `reveal_verdicts.record_input` take a connection; `Repository.atomic()` is `BEGIN IMMEDIATE` and nests as savepoints; the dataset export writes `snapshot.sqlite` and JSONL files and I found no JSONL restore in `substrate/dataset.py` | B2: **no counter table**. Each ordered row's place is `1 + MAX` over every ordered column and every recorded cutoff and application position, computed inside the inserting statement (the precedent of `reveal_verdicts.seq` and of migration 261's rowid order), so it works on whatever connection a store is given, needs no repair, survives backup and rebuild as row data, and a deleted row (`source_exposure_events` are deleted with their source) can never free a place a record has seen. Old binaries write NULL, read as unpositioned (conservative). Verdict display order = the judgment input's place |
| 7 | Classification and export must cover the completed schema | **Confirmed** (`adaptive_difficulty/column_classes`: a classified table's new column must be classified; a table outside `protected_tables.ROLES` is unreadable inside an AD operation) | B12: every new object's role, AD class, rebuild and export, learner text classed as content |
| 8 | The behavioural census needs completeness enforcement and distinct expected decisions | **Confirmed** (revision 8's fixture asserted "exactly the before-Submit rows" for every reader, wrong for live readers and different lower bounds) | B11: the census test (every enclosing function of the search's sites classified, unclassified fails, vanished fails), classes from the census, an expected decision per class that differs when the filter is removed, four mutation self-tests on the shared window helper |

### R9.2 Where the review is wrong, or where revision 9 departs from its suggestion

- **Finding 6's counter.** Nothing is wrong in the review's analysis of a counter table, but the counter is not needed:
  a statement-level `MAX + 1` gives the same commit-ordered places without the ownership problem (the store adds a
  subquery to its own INSERT on the connection it already has) and without repair, rebuild or restore rules. The
  maximum includes recorded cutoffs because a source's exposure rows can be deleted.
- **Finding 4's transition state table.** The review asked for "a transition state table" per measurement type; I give
  it as a specification table, not a database table: a hold is a predicate each writer re-evaluates inside its own
  transaction over immutable rows (the exposure, the record, its admission and disposition), so there is no pending
  row to deduplicate, release or sweep. Its "store cause ids, cause kind, display and verdict knowledge" is kept only for
  a generated check's `exposed` event (audit); the decision itself is the accepted answer's frozen decision.
- **The worker "reads before its write transaction"**: true of `lesson_delayed.record_exposures` and `serve_refusal`;
  the serve path (`lesson_delayed_serve`) reads inside its transaction. A refinement.
- **Nothing else.** The review's facts checked out (`_cached_submission`, migration 053, `queue_exam_answer`'s refusal,
  the empty stuck zero, the connection-taking stores, `withdraw_cold_measurement`'s irreversible outcomes, the screen
  writer's separate reason, the export's snapshot).

### R9.3 What the census adds that neither revision 8 nor the review named

1. `source_exposure_events` is an exposure ledger read by attempt-relative decisions (the final coldness receipt) and is
   deletable; revision 9 orders it.
2. Check once (commitments, inline administrations) is a cold measurement decided at the attempt (R6, L11, L12).
3. A tutor display is three commits; a submission can fall between them (B8 states what counts).
4. Main's question-hint gap (census table 3): closed under the tag by the frozen help, Q34 below it.
5. Historical writers can be backdated; they must never raise the frontier (B6: `historical` interpretation, by time).
6. Under B an exam answer is decided as of Next, so UX-186 no longer fires on a display between Next and Finish, but it
   still fires when the exposure precedes Next and a cold task is due: Q23 is still needed.
7. Every current cold task has an `expires_at`; older rows may not (B9 holds none of those).

### R9.4 LS6b-1 and LS6b-2 in short

**LS6b-1** (migration 285, no tag, decision-inert): `evidence_seq` on `reveal_events`, `reveal_judgment_inputs`,
`lesson_checks`, `source_exposure_events`; `evidence_submissions`, `evidence_submission_help`,
`evidence_submission_applications`; `cold_submission_admissions.evidence_submission_id`. The order in four stores; the
capture at every source of census table 2 (interpretation `legacy` or `historical`); the application link; the
recovery lookup as deduplication only. Proven inert by a differential run (capture on against capture stubbed out:
every pre-existing table equal) and a static check that nothing outside the capture modules reads the new objects.
**LS6b-2** (no migration, the tag): the window helper, `submit_order` capture with the help read inside it, the readers
of classes SUB, HELP, OWN and HIST switched, the holds and entitlement in the lifecycle writers and the check readers,
the probe overlap moved, the verdict filters, the exam-Finish fix if Q23 says so, the upgrade row, the behavioural gate
and rebuild equivalence. Step plans and invariants: spec §13.8.

### R9.5 Owner questions (spec §17)

| Q | Decision | Default | Cost of the default |
|---|---|---|---|
| Q23 | UX-186, the exam-Finish defect: exam attempts exempt from the cold-task refusal | **fix in LS6b-2, under its tag** (the review's placement); a recorded defect exception now remains possible | until then a sitting cannot complete while a cold task is due on an answered item exposed before Next |
| Q28 | attempt-driven withdrawals (practised since scheduled; the assisted retry's withdrawal) held for an accepted answer like exposure-driven ones | yes | in the rare overlap, the assisted path schedules no replacement check |
| Q29 | help shown after Submit carried to the next answer on the item | yes | a fold change; an authored hint revealed after Submit reaches the next answer's count |
| Q30 | the self-grade freeze and teach-back's close take the submit decision and hold entitlement (LS6a's deviation 2 ends under the tag) | yes | one decision at the freeze and at the close |
| Q31 | an edited answer resent under an already applied key | keep today's answer (the earlier result; no record) | a surface may appear to have accepted the edit |
| Q32 | Check once settlement read on the attempt's frozen window; LS6a's measurement records not extended to it now | yes; records later | Check once has no admission or disposition counters |
| Q33 | historical timelines (recognition, the router outcome's coldness covariates, the grader's context, AD's per-attempt help features) read a tagged attempt as of its cutoff | yes | AD registers the two new link tables as protected; four more readers switch |
| Q34 | main's question-hint gap below the tag | ledger, not fixed below the tag | old attempts keep the gap |

### R9.6 Not established (revision 9)

Whether `intent/inline_administration.mark_released` can release an administration whose answer is in flight (B9
says what to do either way; LS6b-2's step 0 reads it); whether an attempt can be applied on an item a generated check's
`identity.withdraw` has closed (needed for a delayed check's entitlement; read in LS6b-2's step 0); whether any reader
in the "by window" rows has a consumer that changes its class; the cost of the capture on the practice door's hot path
(a write and a few indexed maxima; not measured); whether the export's collection version must move with three more
JSONL files (precedent says no). No test was run and no model was called.

## LS6a: built (2026-12-09)

Built on this branch on top of the revision 8 analysis below, after merging `origin/main` (comment-only commits).
**One migration (284), no algorithm tag, no config key, no kill switch.** No eligibility decision changes: a late
refusal stays a refusal. No identity pin moved (`tests/test_identity_pins.py`: 376 passed), the structure ratchets
are unchanged (`tests/test_structure_ratchets.py` passes without `--write`), the dataset export's collection version
does not move, no import cycle was added. LS6b (either option) and LS7 are not built. Not landed.

### Step 0: the census

**Evidence doors against 6.1.3.** Every function under `src/` that calls into the one application step is listed with
its class in `tests/test_lesson_steps_ls6a_census.py` (`DOORS`); an unclassified caller fails. The table holds: the
grading doors (`submit_attempt_on`, which practice, Check once, cold and delayed checks, the phone host, diagnostic
probes and placement reach through the practice RPC; `check_submit_inline`; pads' `_hand_to_attempt`;
`workbench_submit`; the TUI's `FeedbackScreen._submit` and `PracticeScreen.submit_stuck_empty`; the CLI's `attempt`;
and inside `attempts.attempts` the agent doors, the self-graded, empty-stuck and graded doors), exam Finish
(`_apply_and_complete`), teach-back grading (`_grade_and_apply_transcript`), a lesson's own check and probe answers
(`checks.record_answered_check`, `probes.record_answer`), and the historical writers (exam seeding, observation
imports, rung-variant self-report, recall calibration, the two sims, replay). Every new attempt row is written by
`stores/attempts.record_attempt_outcome`, called only by `_persist_attempt_application`, called only by
`_apply_attempt_in_transaction` (only from `apply_attempt`), whose exposure reads (`auto_primed_draft`,
`delayed_check_exposure.primed_if_exposed`, and the eligibility decision inside `compute_attempt_application`) precede
the write; `insert_practice_attempt` has no production caller.

**Callers of `_resolve_attempt_target`.** Door: `_complete_attempt_with_agent_fallback`,
`_complete_attempt_with_agent_required`, `complete_self_graded_attempt`, `complete_empty_stuck_attempt` (through its
callers) and `complete_codex_graded_attempt`. Preflight (never a submission): `validate_attempt_draft` and
`plan_grading_calls`, both the CLI's, before the answer is typed. Application: `_compute_resolved_grade_application`
(through `compute_attempt_application`). Replay: the same call with `replay=True`, which takes no decision.
**Found:** the agent doors' graded path decides a second time after grading, in `complete_codex_graded_attempt`
before it applies (outside the application's transaction); a display committed during grading is refused there first,
and only one committed between that check and the application's `BEGIN IMMEDIATE` is refused inside the application.
Both are "refusals after the door admitted", and LS6a records both as `refused_at_application` (deviation 3).

**Doors that reach a cold measurement and where their decision before grading runs.** The grading doors, in
`_resolve_attempt_target` at the door, after the draft's priming is forced from the ledger. Exam Next stages an
immutable answer and decides nothing; Finish decides at application only. Teach-back decides at application only (no
decision before grading: deviation 2). A lesson's own answers decide inside the step after grading.

**Each surface's handling of a refusal** (does the typed text stay):

| Surface | After a refusal |
|---|---|
| Practice, Check once, cold and delayed checks (`PracticeScreen.tsx` `submit`) | stays: the draft is flushed before the submit and the field is not cleared; the message is shown (`onError`) |
| Diagnostic probe dialogue (`DialogueProbe.tsx`) | stays (`setPhase("asking")`, the field untouched) |
| Inline check (`desks/checks/controller.ts` `submit`) | stays: *couldn't send your answer · … · it is kept here* |
| Pad block (`desks/pads/PadOverlays.tsx`) | stays: the block is saved before it is submitted; the failure is shown on the block |
| Workbench (`useWorkbenchSession.ts` `submit`) | stays: the session's steps are persisted before the submit |
| Phone (`learnloop-mobile` `QuestionScreen.tsx`) | stays: the draft is saved before the submit; `setFailure` |
| TUI (`tui/screens/feedback.py`) | stays on the practice screen beneath, but the feedback screen calls it a grading failure and offers a self-grade its door refuses again: UX-187 (ledgered, pre-existing) |
| CLI (`learnloop attempt`) | the preflight decides before the answer is typed; a refusal after grading prints the refusal, and the typed answer is gone with the prompt (pre-existing; not changed) |

**No hold exists.** No `step_running` and no lesson-lock acquire on any answer path, in `src/` or the desktop app.
`tests/test_lesson_steps_ls6a_census.py::test_no_module_on_an_answers_way_takes_the_lesson_lock` pins it statically
for the answer modules, and the behavioural tests below pin it at runtime.

**The export.** `substrate/dataset._export_snapshot` exports `RAW_LEDGER` and `RECEIPT` tables, `WORKFLOW` ones only
when listed as captured, minus `CAPTURE_EXCLUDED_TABLES`. So the two receipts are exported as two new JSONL files and
`lesson_boundary_debts` is not (it is also in the exclusion registry as a second guard). The collection version
(`outcome_contract.COLLECTION_VERSION`, `learnloop-events-v1`) does not move: it names the events contract, and adding
receipt files is additive; migration 282 added two RECEIPT tables the same way with the version unchanged.

**The exam-Finish defect is real** (reproduced; see step 6).

### What was built, by step

1. **The migration** (`migrations/284_lesson_boundary_debts_and_cold_outcomes.sql`): `lesson_boundary_debts`
   (WORKFLOW; `id, boundary, origin, recorded_at, drained_at, drained_by`, one CHECK, one index), and the append-only
   RECEIPT tables `cold_submission_admissions` (unique on submission, payload hash and measurement key; a refusal names
   its reason) and `cold_submission_dispositions` (unique per admission; a recorded attempt names its id, a refusal its
   reason), each with no-update and no-delete triggers; no writer fence (no tag decides what they record). Roles in
   `db/table_roles.py`, the debts also in `CAPTURE_EXCLUDED_TABLES`. The head fixture upgraded in place by CLAUDE.md's
   procedure: a backup-API copy of the tracked 283 file in the scratchpad, `apply_migrations` under
   `upgrade_allowance(UPGRADE_SCRATCH_COPY)` applied `[284]` only, `wal_checkpoint(TRUNCATE)` (0, 0, 0),
   `journal_mode=DELETE`, `integrity_check` ok, `foreign_key_check` empty, fifteen objects added and none removed or
   changed, the tracked file replaced through `backup_database`, header bytes 1/1, no companion files, 8,200,192 bytes;
   the README's section. The twenty earlier migration tests whose upgrade diffs run to the head subtract
   `DEBTS_AND_OUTCOMES_ADDED_OBJECTS` (`tests/boundary_debts_migration_helpers.py`). No AD-classified table gained a
   column. The database references are regenerated with the vault's notes after these commits.
2. **Boundary debts** (`teacher/boundary_debts.py`, the store `db/stores/lesson_boundary_debts.py`,
   `step_lock.admission` and `step_lock.acquire_admitted`, `service._repay_debts`, `service.partial_receipt_in_transaction`
   split out of `write_partial_receipt`, `service.PARTIAL_RECEIPTS`). A boundary (`at_boundary`, reached from
   `service.partial_receipts_at`) takes `lesson-admission.lock`, tries the lesson lock shared without waiting, and on
   contention commits a debt before letting the admission lock go, then starts its waiter (the sidecar's: a background
   job of its context, `lesson_boundaries._waiter_spawner`; else a daemon thread under the vault's writer-fence scope).
   Free, it repays outstanding debts first (`drain`) or writes as before (`open_lessons.write_at_boundary`). Every
   exclusive admission takes the lesson lock inside the admission lock (`acquire_admitted`, in `_step` and in
   `view_lesson`) and repays outstanding debts after its item inventory and before its first write. A drain reads the
   items before its transaction, then in one `BEGIN IMMEDIATE` claims the outstanding rows
   (`UPDATE … SET drained_at = ?, drained_by = ? WHERE id = ? AND drained_at IS NULL`) and writes every open lesson's
   receipt, each in a savepoint; a drain that claims no row writes nothing.
3. **The drain of due generated checks** (`teacher/delayed_drain.py` `drain_due`, `screen_due_now`;
   `lesson_delayed_serve.publish_check`; `delayed_generated.closed_exposure` and `closed_entry`, moved from
   `followup_run.lesson_delayed`). At every step admission (take_turn, open_lesson), after the debts, on the step's own
   item snapshot (each publication added to it with `inventory.add_item`): each due generated check whose question is
   written is attempted once, isolated: screened if it needs one (never screened, or screened before its lesson's latest
   turn), then published through the serving build's own publisher; rejected by its screen it is recorded `exposed`;
   an operational failure is logged by id and kind, counted in the outcome, and leaves the check in its state. **The
   screen job's skip:** `followup_run.lesson_delayed._screen_at_serve` takes the lesson lock shared without waiting and
   beside a step is `Parked` (`STEP_RUNNING`, its run given back) for the job's existing retry wait.
4. **The measurement protocol** (`attempts/cold_outcomes.py`, the store `db/stores/cold_submissions.py`,
   `attempts/errors.py`). The grading doors run inside `cold_outcomes.track` (`@cold_outcomes.tracked` on the five
   completion functions; a nested door is tracked by the outer one). In `_resolve_attempt_target`
   (`submit_decision_and_inputs` now returns the inputs with the decision): the first decision of a tracked submission
   writes its admission (`at_door`) when it names a cold measurement (`measurement_key`: the due cold task the decision
   answers, else a ready generated delayed check on the item); every later decision (the graded door's own check, the
   application, a fallback door) is compared with it (`at_application`): the reveal rows its exposure counted that the
   admission had not seen, and whether the pure decision on the seen rows alone (with the door's own priming) differs.
   A refusal raises `EligibilityRefused` (an `AttemptValidationError` carrying the decision and its stage). The success
   disposition is written beside `record_attempt_knowledge` in the attempt's transaction (`record_applied`); a refusal
   after admission is written by `track` once the exception has left every transaction. `INSERT OR IGNORE` keeps the
   first admission and the first disposition. `cold_outcomes.report` gives the counters.
5. **The eliciting answer** (`diagnosis/causal_attribution.record_eliciting_response`): the suggestions are read first;
   the independence read (`production_admissibility`) and the report's insert are one write transaction.
6. **The exam-Finish defect**: reproduced, not changed (the owner has not decided Q23).
   `tests/test_lesson_steps_ls6a_exam_finish.py::test_today_finish_raises_on_such_an_answer_every_time` pins today's
   refusal; `…::test_finish_applies_such_an_answer_primed_claims_no_task_and_completes_the_sitting` is a strict xfail
   (raises `AttemptValidationError`). Ledger **UX-186**. **Proposed fix** (spec 6.1.7): in `serve_eligibility._decide_submit`,
   the cold-task refusal does not apply when `inputs.attempt_type` is `exam_attempt` or `exam_evidence`: such an answer
   is admitted, primed as the ledger says, and claims no task (`task_ids` empty), so Finish completes and the cold task
   stays for its own serve. It changes which answers are admitted, so it lands with the owner's recorded defect
   exception in `docs/algorithm-change-playbook.md` (no history changes: no sitting with such an answer could complete
   before) or under LS6b's tag; the xfail then passes and the pin is removed.
7. **The copy and the counters.** A late refusal decided by a lesson's display reads *Your lesson covered this answer
   while it was being checked, so it can't count as your check on your own, and it wasn't recorded.* in place of
   today's *a cold retry must be unassisted and unprimed: its answer was shown (…)*, also when the agent door's
   self-grade fallback meets the same refusal; every surface shows the refusal's words (step 0's table). The counters are
   in `learnloop teacher report` (`teacher/report.lesson_report`: `cold_submissions` and its lines).
8. **The gate**: the orchestrator's. Runs below.

### Invariants and their tests

| Invariant | Test | Kind |
|---|---|---|
| LS6-1 no lesson hold on answers | `tests/test_lesson_steps_ls6a_census.py::test_answers_complete_beside_a_step_held_in_another_process_without_the_lesson_lock` (two child processes hold the lesson lock of two vaults; a cold practice submission, an empty stuck answer, an eliciting answer, an exam's Next and Finish complete with no lesson-lock or admission-lock call), `::test_a_step_is_admitted_at_once_while_an_answer_is_being_graded`, `::test_no_module_on_an_answers_way_takes_the_lesson_lock` (static, the sidecar's practice, inline, pad, workbench, exam, teach-back and feedback handlers, the TUI, the attempts package) | subprocess + default + static |
| LS6-2 a lesson's own answers stay lesson steps | `::test_a_lessons_own_answer_from_a_second_window_while_a_step_runs_is_lesson_busy[answer_check, answer_probe]`; stale ones: `tests/test_lesson_steps_ls3_table.py` (`answer_check-refusal`, `answer_probe-refusal`) | default (regression pin) |
| LS6-3 the evidence-door census | `::test_every_evidence_door_is_classified`, `::test_every_new_attempt_is_written_by_the_one_application_step_with_its_exposure_read_before_the_write` | static |
| LS6-4 the eliciting answer in one transaction | `::test_the_eliciting_answer_reads_its_independence_and_inserts_its_report_in_one_transaction` (both inside one pinned transaction) | default |
| LS6-5 boundary debts | `tests/test_lesson_steps_ls6a_debts.py`: `…_records_a_debt_its_waiter_repays_when_the_step_lets_go`, `…_without_a_step_a_boundary_writes_as_before_and_records_no_debt`, `…_a_later_admission_in_another_process_repays_the_debt_before_its_first_write` (subprocess; the child's first write sees no outstanding debt), `…_an_admission_waits_for_a_boundary_caught_between_its_failed_attempt_and_its_debt` (the boundary paused between its failed attempt and its insert; the admission is seen polling, never reaching its first write, until the debt commits; its first write finds the debt repaid), `…_two_waiters_released_together_write_the_receipts_once`, `…_a_drain_whose_marks_change_no_row_writes_nothing`, `…_a_debt_outlives_the_process_that_recorded_it` (SIGKILL), `…_a_waiter_stopped_with_its_context_leaves_the_debt_for_the_next_vault_opening` (the vault switch), `…_a_rebuild_repays_no_debt`, `…_a_boundary_inside_the_vault_lock_leaves_its_receipts_to_a_waiter`, `…_every_partial_receipt_is_written_while_the_lesson_lock_is_held[boundary, waiter, admission]` | subprocess + default |
| LS6-6 the drain of due generated checks | `tests/test_lesson_steps_ls6a_drain.py`: written check screened and published before the step's first write; rejected recorded exposed and the step goes on; failing file write leaves it claimed and the step goes on (then the claimed-check rule); crash between claim and file repaired before the next turn; unfinished left to its job; lesson moved after its screen screened again; another lesson's admission drains it; the screen job waits beside a running step | default |
| LS6-7 the measurement protocol | `tests/test_lesson_steps_ls6a_measurement.py`: (a) `…_is_admitted_before_grading_with_the_rows_its_decision_saw`, `…_a_refusal_before_grading_writes_a_refused_admission_and_no_disposition`; (b) `…_a_fault_that_rolls_the_attempt_back_leaves_no_disposition`; (c) `…_a_lesson_display_committed_while_the_answer_is_graded_is_a_refusal_at_application_recorded_after_the_rollback` (the display by a child process); the agent door: `…_the_agent_doors_fallback_meets_the_same_refusal_and_writes_no_second_disposition`; (d) `…_a_resend_adds_no_admission_and_changed_words_are_a_new_one`; (e) `…_a_process_killed_between_admission_and_decision_leaves_an_unresolved_admission_a_resend_resolves` (SIGKILL); (f) `…_the_preflight_replay_and_a_rebuild_write_nothing`, `…_a_door_outside_the_record_…_write_nothing`; (g) `…_the_report_counts_each_disposition_over_admitted_cold_submissions`, `…_the_teacher_report_carries_the_counters` | default + subprocess |
| LS6-8 old lessons | regression pins kept: `tests/test_teacher_te8a_open_lessons.py::test_below_the_tag_an_open_lesson_writes_nothing_and_is_only_left_out`, `…::test_a_lesson_opened_below_the_tag_keeps_its_predecessors_record_after_the_upgrade`, `tests/test_teacher_te8a_serve_screen.py::test_below_the_tag_a_served_question_writes_no_reveal_and_freezes_only_its_own_item` | default |
| LS6-9 preservation and export | `tests/test_lesson_steps_ls6a_census.py::test_the_export_carries_the_cold_submission_receipts_without_words_and_never_a_boundary_debt` (the JSONL, a backup and the export's snapshot); rebuild: LS6-5's and LS6-7(f)'s | default |
| LS6-10 the exam-Finish defect | without the owner's exception: the pin and the strict xfail above; ledger UX-186 | default |
| LS6-11 the copy | `…_measurement.py` (c) and the agent door's case (the words, never "shown"), `…_a_late_refusal_by_a_display_that_is_not_a_lesson_keeps_todays_words`; each surface keeps the text: step 0's table (read, unchanged code; no frontend test added) | default |

Mutation checks, applied by hand and reverted: with the admission drain of due checks disabled, six of the eight drain
tests fail; with `acquire_admitted` not holding the admission lock, the handshake test fails (the admission reaches its
first write while the debt is uncommitted).

### Deviations from the spec, with reasons

1. **`door`** is the draft's `entry_surface` (`desktop_practice`, the inline check's, the workbench's, …) rather than a
   new enumeration: it is the surface name every door already records on the attempt.
2. **Teach-back** is not tracked: it takes no decision before grading, so it has no cold submission under 6.1.4's own
   scope; its refusals at application are not recorded. Recording them would need a decision before grading that
   teach-back does not take today.
3. **Refusals after admission** come from the graded door's own check before it applies (step 0's finding) or from the
   application; both are `refused_at_application`, and `EligibilityRefused.stage` says `application` for both.
4. **The overlap facts.** The late rows are the rows the later decision's exposure counted (`submit_exposure.counted`)
   that the admission had not seen. For a cold task, `late_decisive` compares the later decision's verdict and reason
   with the pure decision on the seen rows with the door's priming. For a delayed check (no refusal exists), it is true
   when the answer's own transaction found the check exposed and the door's read had not.
5. **The late refusal's words** name a lesson, so they are used only when the late rows include a lesson's row and were
   decisive; any other late refusal keeps today's words.
6. **`drained_by`** was added to the debt row (waiter, admission, boundary), for the audit and the tests.
7. **A writing view** repays debts under its exclusive lock but runs no due-check drain: it is not a step's admission
   and holds no step snapshot.
8. **A boundary called inside the vault mutation lock** (a workbench submit starts its session there) cannot take the
   lesson lock in order: it records a debt and leaves it to its waiter.
9. **The debt drain** claims its rows first and writes the receipts after, in the same transaction (equivalent to
   "receipts, then the update, rolled back on no row", and it writes nothing when it claims nothing).
10. **The static lesson-writer census** classifies `write_partial_receipt` as handed in (`HANDLE`): the debts take the
    writers as a value so they never import the service (an import cycle otherwise); a behavioural test checks each
    receipt is written under the lock.
11. **A TE8a test changed by design:** a claimed check whose file was lost is now repaired at the next step's admission
    before its turn (§6.3); `test_a_claimed_check_whose_file_was_not_written_is_never_published_after_its_lesson_went_on`
    keeps the old rule's coverage with the admission drain off (a journal moved by a writing view's recovery).
12. **Refactors to stay inside the ratchets:** `AttemptValidationError` moved to `attempts/errors.py` (re-exported
    unchanged from `attempts.attempts`; its module name is now `learnloop.attempts.errors`); `submit_decision` returns
    `submit_decision_and_inputs(...)[1]`.

### Not covered (stated)

- **The read-it-first prompt** (§6.4: Today, practice entry points and the phone's queue) and the practice line on an
  attempt primed by an unopened lesson row (6.1.8) are **not built**: both are new frontend surfaces (desktop and phone)
  with their own derived "not opened" read, larger than the rest of this stage's copy; proposed as the next small step
  before LS6b.
- **Two of §6.4's separate counters** are not built: attempts primed by a lesson row of a teacher turn with no later
  foreground interval (no attempt-to-row link exists to read), and checks withdrawn or recorded exposed on such a row
  before any attempt. "Refused before grading on a `lesson:` row" is approximated as a lesson row among the rows the
  refused decision saw.
- **LS6-1's behavioural run** covers the library doors (practice, empty stuck, eliciting, exam Next and Finish); the
  inline check, pad, workbench, phone, TUI, CLI, teach-back and self-grade freeze are covered statically (no lesson-lock
  import on their way) and by their shared doors, not each run beside a held step.
- A refusal at a door called inside a caller's transaction would write its admission or disposition into that
  transaction (none of the census's grading doors is called inside one).

### Defects found

- **UX-186** (the exam-Finish defect): real, pinned, for the owner (Q23).
- **UX-187** (new, pre-existing): the TUI calls an eligibility refusal a grading failure and offers a self-grade that is
  refused again.

### Test runs (each inside a 5G scope, `-n 2`, at most 25 files)

Migration and roles: 196 + 3 passed; export, rebuild, AD tables, public tip, LS3: 128 passed, 2 skipped. The
lesson-steps and teacher suites: 439 passed, 1 xfailed (LS1 to LS6a, TE0, TE1b); 252 passed (TE1, TE2, TE2-log, TE5);
263 passed, 2 skipped (TE6, TE8a, collection, migrations, table roles, tracked fixtures, rebuild); attempts and
eligibility: 913 + 808 passed; surfaces: 363 passed (CLI, exam, pads, teach-back, TUI, inline, workbench, mobile).
Alone: `tests/test_architecture.py` 18 passed; `tests/test_identity_pins.py` 376 passed;
`tests/test_lesson_steps_ls2_census.py` 9 passed; `tests/test_structure_ratchets.py` 3 passed. `ruff check`,
`lint-imports --no-cache` (56 kept) and `check_gate_partition.py` (37,137: landing 37,070 + arc-close 67) clean.
`scripts/affected_tests.py` names the full suite (a migration); the landing gate is the orchestrator's.

### Second review and fix round (2026-12-09, the last)

The verification review confirmed the original blockers fixed, eligibility unchanged against `origin/main` and the
migration sound, and judged "land after fixes" on what remained. Each point was checked in the code before the fix.
Tests are in `tests/test_lesson_steps_ls6a_edges.py` (renamed from the first round's file: a test file is not named for
a fix round).

| Item | Verified | Fix | Test |
|---|---|---|---|
| 1. Whole-drain rollback let one failing lesson starve the others | **Confirmed** | Each lesson's receipt is its own savepoint again; when one fails, the drain takes back its marks in the same transaction (`lesson_boundary_debts.unclaim`), so the others' receipts commit and the debt stays owed for the failed lesson alone (a written receipt records nothing new on the next drain) | `test_a_lesson_whose_receipt_keeps_failing_keeps_its_debt_while_the_others_receipts_commit` (two lessons, repeated drains, a step's admission as the foreground caller, then the repair); `test_a_receipt_that_fails_after_the_claim_leaves_the_debt_outstanding` |
| 2. Terminal delayed exposure lost its causes; the closed-lesson branch kept only the first row; re-teaching named no lesson | **Confirmed** | `answer_provenance` keeps the `exposed` event's identity and reads the rows its rule counted at the event's instant; the closed-lesson branch keeps every counted row through `reveal_ledger.production_reveal_ids` (the same read; `production_admissibility`'s answer is unchanged, pinned by `tests/test_reveal_read_identity.py`); `cold_outcomes.lesson_names` resolves lessons from reveal rows and from another lesson's checks. The eligibility reader (`topic_exposure`, `answer_exposure`) is untouched | `test_a_terminal_exposure_keeps_its_event_and_the_rows_that_caused_it`, `test_another_lessons_check_on_the_learning_object_is_the_re_teaching_it_names` |
| 3. The two attribution counters overcount and miss cases | **Confirmed by reading** (not reproduced: removed) | Removed with their code. `teacher/cold_report.py` keeps only what the stored admissions and dispositions say: admitted, recorded and answered cold, refused at application, refused on resend, unresolved, late overlap and decisive (naming lessons from both kinds of provenance), refused before grading on a row its refusal named | the measurement tests' report cases |
| 4. A refused resend was told the exposure happened while it was being checked | **Confirmed** | `refused_on_resend` keeps the door's ordinary refusal words | `test_a_resend_refused_at_its_door_resolves_the_admitted_submission` (now pins the ordinary words) |
| 5. `acquire_admitted(wait_s=None)` bounded only the admission | **Confirmed** | None waits for both locks without a deadline (`admission(wait_s=None)`) | `test_a_positive_budget_is_shared_by_the_admission_and_the_lesson_lock` |
| 6. The disposition-write test did not reach the write on the old path | **Confirmed** | The exposure now lands before the fallback door's own check, and the test asserts the failing write was reached | `test_a_disposition_that_cannot_be_written_never_replaces_the_refusal` |

**Disagreements:** none. One adjustment: the re-teaching test's other lesson is opened on the same learning object, so its
opening displays may decide `why` first; the test asserts the re-teaching is recorded apart and names that lesson,
which is what the provenance owes.

**The named follow-up (LS6a is not complete without it).** The read-it-first prompt, the primed-practice line, and the
two attribution counters ("attempts primed by a lesson reply the learner had not opened"; "cold or generated checks
ended on such a row before any attempt"). The counters need their own design, with the review's five points as its
requirements: (1) attribute priming only where the counted rows support it (a manual or below-threshold priming is not a
lesson's), including a delayed check's learning-object-wide exposure and its terminal provenance; (2) explain a
generated check's end by the event that ended it (a screen can record `exposed` before any `ready`, and judges its own
lesson's displays, which the answer rule partly exempts), with "before any attempt" applied to generated checks too;
(3) compare activity intervals at their own precision (a millisecond end in the reply's second is "opened"); (4) bounded
cost (exposure history batched per target, attempts in order, interval lookups indexed, a scaling check); (5) the
foreground proxy's limits said in the report's words.

The follow-up's design (the derived "not opened" read, the surfaces' words, the counters against these five points,
no persisted change, four stages and the owner's questions) is in
[lessons-ls6a-followup-design.md](lessons-ls6a-followup-design.md).

**Recorded limitations (unchanged by this round):** no measurement test through the real phone host; no test of a real
vault switch cancelling a waiter (cancellation is simulated); a refusal's disposition written inside a caller's outer
transaction is a savepoint that rolls back with it (no live caller does this); the tracker checks neither the
repository nor the submission of a nested door (no live path mixes them).

Runs (4G scope, `-n 2`, at most 20 files, one at a time): the reached files 238 passed, 1 xfailed; 858 passed (the
identity test of the admissibility reader failed on a first version that added a field to its result, and passed after
the read moved to `production_reveal_ids`); 252 passed. Alone: identity pins 376, architecture 18, LS2 census 9,
ratchets 3 passed. ruff, lint-imports (56 kept), the gate partition (37,161: landing 37,094 + arc-close 67) clean.

### Review and fix round (2026-12-09)

The implementation review judged LS6a "land after fixes" (eligibility unchanged, the migration, the eliciting
transaction and the normal debt concurrency sound). Each finding was checked in the code and reproduced by a test run
against the reviewed tip (`7f7b2daa2e`, in a scratch worktree, the new tests copied in) before the fix; the tests below
failed there unless marked. Tests are in `tests/test_lesson_steps_ls6a_edges.py` unless named.

| # | Finding | Verified | Fix | Test |
|---|---|---|---|---|
| 1 | A successful intermediate check latched and hid the application's refusal | **Confirmed** (the agent door, grader unavailable: the self-grade door's check succeeded, a display committed after it, the application refused, no disposition was written) | Only a refusal latches; every successful decision after admission is replaced by the next, so the application's own decision is the one recorded (`cold_outcomes._observe`, `_Tracker.latest` / `.refusal`) | `test_exposure_after_the_fallbacks_successful_check_is_the_refusal_at_application` |
| 2 | A resend reused the admission id but compared against its own current state | **Confirmed** (crash, display, unchanged resend refused at its door: one admitted row, no disposition) | `insert_admission` returns the stored row; the admission now stores what a later decision is compared with (`seen_reveal_ids_json`, `seen_check_ids_json`, `door_primed`, `door_auto_primed`, `door_exposed`, and `refusal_reveal_ids_json`); a resend's decision is compared with them; an admitted submission whose resend its door refuses is resolved `refused_on_resend` (a new admission refused at its door stays `refused_before_grading`) | `test_a_resend_refused_at_its_door_resolves_the_admitted_submission`, `test_a_resend_that_proceeds_is_measured_against_the_first_admissions_rows` |
| 3 | A delayed check's overlap read the item's rows only; its initial exposure was read after the admission committed; the report gated decisive counts on late item rows | **Confirmed** | `delayed_check_exposure.answer_provenance`: the delayed rule's own reads (item and learning object, the closed lesson's admissibility) with the rows it counted and another lesson's checks apart (re-teaching, `late_check_ids_json`); read inside the admission's write transaction; the report counts decisive overlap on its own | `test_a_delayed_checks_overlap_is_read_learning_object_wide_and_counted_decisive` |
| 4 | A failed receipt consumed its debt | **Confirmed** | The drain no longer isolates receipts: any failure rolls the whole transaction back, its marks with it | `test_a_receipt_that_fails_after_the_claim_leaves_the_debt_outstanding`; `test_a_process_killed_inside_the_drains_transaction_leaves_the_debt_and_writes_no_receipt` (passed before: the transaction was already atomic against death) |
| 5 | `lesson.view` waited behind the admission lock; two separate waits | **Confirmed** | `acquire_admitted` takes one deadline for both locks; an admission lock still held at the deadline is `LessonBusy`, so a zero-wait view falls back to the read-only view at once | `test_a_view_falls_back_to_the_read_only_view_at_once_while_the_admission_is_held` |
| 6 | A failed disposition write replaced the refusal | **Confirmed** | `track` logs the write's failure by admission id and kind and re-raises the refusal; the admission stays unresolved | `test_a_disposition_that_cannot_be_written_never_replaces_the_refusal` |
| 7 | Historical callers of the shared grading functions recorded admissions; a submission not cold at its door could gain an admission after grading | **Confirmed** (both) | Only the live entry points are tracked (`_complete_attempt_with_agent_fallback`, `_complete_attempt_with_agent_required`, and the sidecar's and the TUI's empty stuck answer); the first decision is latched cold or not, and never at application | `test_a_shared_grading_function_outside_a_live_entry_point_records_nothing`, `test_a_submission_not_cold_at_its_door_gains_no_admission_when_a_task_falls_due_while_it_is_graded` |
| 8 | An unopenable lock was taken as proof that nobody holds it | **Confirmed** | The boundary keeps a debt (no receipts); the screen job is parked; `step_lock.admission` raises `StepLockUnavailable` for an unopenable file | `test_a_boundary_whose_lock_cannot_be_opened_keeps_a_debt_and_writes_no_receipt`, `test_the_screen_job_waits_when_the_lock_cannot_be_opened` |
| note | `EligibilityRefused` did not pickle | **Confirmed** | `__reduce__` | `test_a_refusal_survives_pickling` |
| note | Comment-rule text introduced or rewritten | **Confirmed** | `submit_decision_and_inputs`'s docstring and `step_lock`'s module docstring restated behaviourally | — |
| coverage | A regrade, unreadable-check isolation in the drain, death inside the drain's transaction, the handshake test's own bound | — | added | `test_a_regrade_writes_nothing` (passed before), `test_lesson_steps_ls6a_drain.py::test_one_check_that_cannot_be_drained_never_stops_the_others` (passed before), the drain death test above; the handshake test now waits on its events (its admission bound set to the test's wait) |

**Nothing in the review was wrong.** One refinement: for finding 7's second half the reviewer's scenario needs the task to
fall due between the live door's decision and a nested door's (the self-grade door after the agent door); a task falling
due only after every door's decision never produced an admission before either.

**The two left-out counters are built** (`teacher/cold_report.py`, also in `learnloop teacher report`): attempts primed by
a lesson reply the learner had not opened (each primed attempt's counted rows reconstructed by submit's own exposure
rule at the attempt's instant, its window opened by the item's attempt before, with the verdicts its watermark admits;
a row of `lesson:<id>` whose lesson shows no foreground interval ending after the row and starting by the attempt), and
cold or generated checks ended on such a row before any attempt (a withdrawn cold retry's own named rows; a
certification probe's rows as the rule counted them at its withdrawal, which names none; a generated check's rows as its
exposure rule counted them at its recorded exposure). "Refused before grading on a lesson's row" now reads the rows the
refusal named (stored). Tests: `test_the_report_counts_an_attempt_primed_by_an_unopened_lesson_reply`,
`test_an_attempt_primed_by_another_display_is_not_counted_as_a_lesson_replys`,
`test_the_report_counts_a_cold_check_withdrawn_on_an_unopened_lesson_reply_before_any_attempt`,
`test_a_foreground_interval_after_the_reply_and_before_the_moment_means_opened`.

**The retry guarantee's stated limit.** A claimed but unfiled generated check (its file write failed, or the process died
between claim and file) is repaired by the next drain or serving build only while its lesson has not moved since the
claim; once the lesson advances, the retained claimed-check rule records it `exposed` and never publishes it
(`test_lesson_steps_ls6a_drain.py::test_a_failing_file_write_leaves_the_check_claimed_and_the_step_goes_on`). A crash
inside a step's admission drain is repaired before that lesson's next turn, since the crashed step wrote nothing.

**Superseded in the build record above:** deviation 4's delayed-check overlap (now from the delayed rule itself);
"Two of §6.4's separate counters are not built" (built); the measurement test names now go through a live entry point
(`tests/lesson_steps_ls6a_helpers.submit`, the agent door with its grader unavailable); deviation 9 stands (claim first)
but a failed receipt now rolls the claim back. Still not built: **the read-it-first prompt and the primed-practice
line** (frontend, desktop and phone), a named follow-up; LS6a is not complete without them.

Runs (5G scope, `-n 2`, at most 25 files): lesson steps, boundaries, TE8a, export and migrations 477 passed, 2 skipped,
1 xfailed; attempts and surfaces 1030 passed; delayed checks, surfaces and infrastructure 278 passed; alone:
architecture 18, identity pins 376, LS2 census 9, ratchets 3 passed. ruff, lint-imports (56 kept) and the gate partition
(37,161: landing 37,094 + arc-close 67) clean.

## Revision 8: the second design review, verified; LS6a made buildable; Option B corrected

The second design review (of revision 7, 2026-12-09) judged LS6a "build after changes" and LS6b "build a corrected Option
B", neither ready as written. Each point was checked in the code at `80f0f511cd` before use. The spec now carries
**revision 8 (draft)**: §6.1 (LS6a, complete), §6.1A (Option A, corrected briefly), §6.1B (Option B, respecified),
§6.4, §6.5, §13.8 (LS6a's step order and invariants; Option B's invariants), §14 to §19. Revision 7's replaced text is in
appendix D. The revision 7 and revision 6 sections below are kept as written.

### R8.1 The review's points, checked

| # | Point | Checked | Notes |
|---|---|---|---|
| 1 | LS6a has no independent measurement path: a refusal at application rolls back whatever is written with it; disposition and overlap mixed in one enum; no admission record, retry identity, unresolved case or exact denominator | **Confirmed** (the application transaction is one `BEGIN IMMEDIATE`; revision 7's single enum had both `cold` and `display_after_submit`) | Answered by 6.1.4 |
| 2 | Table roles do not decide the JSONL; the debts' drain must commit with its receipts | **Confirmed**: `substrate/dataset._export_snapshot` exports `RAW_LEDGER` and `RECEIPT` tables, `WORKFLOW` ones only if listed as captured, minus `CAPTURE_EXCLUDED_TABLES` | Refinement: `lesson_boundary_debts` (`WORKFLOW`) would not have been exported anyway; the outcome tables (`RECEIPT`) would have been. Revision 8 exports them deliberately (no learner words) and adds the debts to the exclusion registry as a second guard (Q27) |
| 2 | "No implemented revision-5 answer hold to remove from main" | **Confirmed** (no `step_running`, no answer-door acquire in `src/`) | Stated in §6 |
| 3 | B's cutoff must bind immutable evidence; a self-grade placeholder could carry its freeze's cutoff into an edited answer | **Confirmed**: `reveal_ledger.serving_draft` says a restoring surface can let a frozen answer be edited and saved, and the exemption then lapses | §6.1B B3 |
| 3 | CLI preflight is not a submission | **Confirmed** (`validate_attempt_draft` exists so a door can validate before asking for the answer) | B3; LS6a's admission never writes at preflight |
| 4 | Two watermarks are not one snapshot; staged answers persist no watermark | **Confirmed**: `stamp_watermark` reads on its own; `queue_exam_answer` stores no watermark | B3's one transaction |
| 5 | No precedence over later task transitions | **Confirmed**: `delayed_check_exposure.answer_exposure` treats a recorded `exposed` as terminal; `lesson_delayed`'s worker writes it independently; `topic_exposure` reads later `lesson_checks` | B4, Q24 |
| 6 | Cutoffs are not monotone in application order | **Confirmed in shape**: `serve_eligibility.gather` takes the item's most recent attempt; an exam applies its answers at Finish, after any practice answer submitted meanwhile | B5 |
| 7 | Q19's default would refuse a recovered accepted answer | **Confirmed**: the practice door decides eligibility (`_resolve_attempt_target`) before `_start_blind_grading` restores the kept grade | Refinement: a committed attempt is already returned before any decision (`submit_attempt_on` calls `_cached_submission` first); the loss is an accepted, graded answer not yet applied. Q19's default changed |
| 8 | Insertion order is not always the time of the exposure (the probe overlap row) | **Confirmed**: `probes.record_answer` inserts it inside its transaction after grading, measuring teaching already delivered | B6 |
| 9 | The census must be behavioural | Accepted (a design point) | B9 |
| 9 | Insertion routes converge | **Confirmed**: every reveal row is inserted by the one store insert (`db/stores/questions.py`), reached from `reveal_ledger` (two writers), `intent/inline_administration.py` and `workbench/compare_methods.py`; `lesson_checks` by `stores/lessons.insert_check` | Addition: `reveal_events`, `reveal_judgment_inputs` and `lesson_checks` are AD-classified tables, so their new columns must be classified in `adaptive_difficulty/column_classes.py` (its completeness test fails otherwise); added to LS6b-1 |
| 10 | A-ii is not today's history | **Confirmed**, all three: `_decide_cold_check` retimes (defers) a task held by a routine display rather than withdrawing it; it considers every unexpired cold task; `remediation`'s assisted reschedule returns without a replacement when no active task is found | §6.1A, Q17, Q25 |
| 11 | A's deferral contract incomplete; `slow_notice_after` is a warning | **Confirmed** (spec §10.4, §16) | §6.1A |

**Where the review is wrong:** nowhere material. Two refinements, above: the debts table would not have reached the JSONL
by role alone, and the practice door already answers a committed attempt before deciding.

### R8.2 LS6a, buildable now (spec 6.1, 13.8)

What it does, whatever the owner chooses: no vault-wide hold (nothing to remove: none exists), lesson answers still
lesson mutations, the evidence-door census, boundary debts with the drain and its receipts in one transaction, the drain
of due generated checks, the eliciting answer in one transaction, the exam-Finish defect fixed (Q23), and the
**measurement protocol**:

- an **admission** row per cold submission, at the door after the payload is final and before grading (submission id,
  payload hash, item, measurement key, door, admitted or refused before grading, the ids of the reveal rows the decision
  saw, the verdict watermark), unique on submission, payload and measurement, so a resend adds none;
- one **disposition** per admission: `attempt_recorded` (written in the attempt's own transaction) or
  `refused_at_application` (written by the door's wrapper in a new transaction after the rollback, from a typed refusal
  carrying the decision); overlap facts in separate columns (late reveal ids by row identity, and whether they were
  decisive, from the pure decision re-run on the seen rows);
- **unresolved** = an admission without a disposition (no sweep, no timeout); the **denominator** = admitted cold
  submissions (accepted operations);
- replay, rebuild, regrades, seeding and the preflight write nothing; the tables are `RECEIPT`, exported in the JSONL,
  kept in backups.

Under LS6a a late refusal stays a refusal and is recorded and worded as one. **Ready to build:** yes, with the step order
in §13.8 (step 0: the census, including each surface's handling of a refusal and the export's collection version) and
invariants LS6-1 to LS6-11 (four with subprocess cases). Size about LS3's. One owner call precedes its step 6 (Q23).

### R8.3 Option B, corrected (spec 6.1B)

Shape: an immutable, server-owned **submission record** (binding, payload hash, cutoff and verdict watermark read in one
transaction, the moment the evidence became final, the item's frontier as its lower bound, its measurement), written at
seven sources (practice door, exam Next, teach-back's closing request, self-grade freeze with mismatch rules, a lesson's
answer acceptance, the eliciting answer, historical writers at application); a **sequence** allocated per row at three
stores (reveal rows, judgment inputs, `lesson_checks`); **precedence**: exposure-driven transitions with later
provenance are pending on an unresolved accepted answer and void when it applies, unrelated invalidations still win;
a **monotone frontier** separate from each answer's frozen interval; the same operation keeps its cutoff on recovery;
the probe overlap row moved before the record; routine displays and help after Submit excluded; verdict rows carrying
the display's sequence; a call-site reader census enforced by a same-second behavioural fixture, live and after rebuild,
with a self-test.

**Stages: two landings after LS6a.** LS6b-1 (records and sequence; carries the **migration**; no tag, nothing reads them)
and LS6b-2 (the decisions; carries the **tag**, `idempotent_projection`). **Size:** the largest stage of the spec, larger
than LS4 and LS5 together: a migration (a counter, four columns, a record table), three store allocations, seven record
sources and a recovery lookup; then a reader switch over a census of about 30 modules' call sites (a dozen or more
functions, Python and SQL), precedence in four transition writers, two fixtures and the upgrade machinery. Twelve
invariants (LS6-B1 to LS6-B12), five with subprocess cases.

### R8.4 Option A, corrected (spec 6.1A)

Kept as the fallback, not at builder level: a tag by default (Q17); the late refusal admitted as practice with the task
still active, so the assisted path withdraws it with its own reason and schedules a replacement (Q25), routine exposure
retimed as a serve would, delayed checks through their own lifecycle; the publication repair with guards refreshed on
each retry, a defined deadline and a durable deferred state per caller, and a foreground wait on the synchronous path
before LS7. It still loses every cold answer whose grading spans a priming display.

### R8.5 Recommendation: still Option B

The corrected sizes make B clearly the larger build (two landings, the largest stage) and A smaller but no longer cheap
(a tag by default, a replacement-check path, the publication repair with its deferral states). The owner's rules decide
it as before: B keeps an accepted answer and its coldness, so it neither throws away an accepted answer nor starves
cold-check data; it waits for nothing (no foreground cost from a background concern) and uses no chosen constant; A loses
every cold answer whose grading spans a priming display, which background lessons make ordinary. LS6a should be built now
either way: it measures exactly that loss under today's rule, so the owner can see its size before LS6b lands.

### R8.6 Owner decisions (spec §17), with defaults

| Q | Decision | Default | Cost of the default |
|---|---|---|---|
| Q1 | no vault-wide hold | yes | none (no hold exists on main) |
| Q4 | the read-it-first prompt and counters | yes | counters show what happened, not whether text was read; no acceptable rate set |
| Q15 | (A) the publication repair with refreshed guards, deadline and deferral states | yes, if A | whole-second waits under the lesson lock; foreground before LS7 |
| Q16 | Option A or B | **B**, two landings | the largest stage: migration, tag, behavioural reader gate |
| Q17 | (A) its tag | **a tag** (changed) | one upgrade row |
| Q18 | (B) an exam answer's exposure at its Next, with both watermarks in its record | Next | none |
| Q19 | (B) the same accepted operation keeps its cutoff; a new submission gets a new one | **yes** (changed) | a record lookup on resend |
| Q20 | LS6a's measurement protocol | yes | two short writes per cold submission |
| Q21 | the eliciting answer in one transaction | yes | none |
| Q22 | LS6a now; LS6b (B: two landings) before LS7 | yes | LS7 waits for LS6b |
| Q23 | the exam-Finish defect fixed in LS6a as a recorded defect exception | **fix in LS6a** (new) | a playbook entry |
| Q24 | (B) an accepted answer prevails over later exposure-driven changes to its measurement; unrelated invalidations still win | **yes** (new) | provenance in four writers and a pending state |
| Q25 | (A) keep the replacement cold check (admit with the task active) | **preserve** (new) | one more check scheduled |
| Q26 | (B) routine displays and help after Submit excluded | **yes** (new) | none |
| Q27 | export the two outcome tables in the JSONL; not the debts | **yes** (new) | two JSONL files; the export's collection version may move |

### R8.7 Not established (revision 8)

The full reader census for Option B (call sites in about 30 modules; the review and I each read a subset); whether each
answer surface keeps the text in its field on a refusal (LS6a's step 0 checks); whether the export's collection version
must move with two new exported tables; how often a grading spans a display's commit (LS6a measures it); whether any
identity pin moves under B (none expected; not run). No test was run and no model was called.

## Revision 7: the design review of revision 6, verified, and two options

The design review of revision 6 (2026-12-09, "build after these changes") agreed to drop the vault-wide hold and found the
draft not ready. Each of its points was checked in the code at `80f0f511cd` before use; the result is below, followed by
the two options now in the spec (§6.1A, §6.1B), their sizes and costs, a recommendation and the owner decisions. The
revision 6 analysis further down is kept as written; R7.3 lists what in it is superseded. Revision 6's replaced spec text is
in appendix C.

### R7.1 The review's points, checked

| # | Point | Checked | Notes |
|---|---|---|---|
| 1 | A cold answer exposed during grading is refused at application, not recorded as primed | **Confirmed.** `_apply_attempt_in_transaction` primes the draft (`auto_primed_draft`), then `compute_attempt_application` → `_compute_resolved_grade_application` → `_resolve_attempt_target` runs `submit_decision` again; a primed draft on a due cold task gives `COLD_CHECK_PRIMED` (`serve_eligibility._decide_submit`) and raises `AttemptValidationError` inside the transaction, which writes nothing | One refinement: before the handler's `validation_error` (`handlers/practice.py`, the `except (AttemptValidationError, ValueError)`), `_complete_attempt_with_agent_fallback` catches the refusal, marks the grading run failed and tries `complete_self_graded_attempt`, which is refused by the same check. The paid grade is not deleted: at the capture tag it stays a `retained` paid result, restorable only by a resend of the same submission, which the cold guard refuses until a serve withdraws the task. So "thrown away" is right in effect. Revision 5's LS6-2 did protect an answer already being graded (its grading and commit held the shared lock; an admission waited, then answered `lesson_busy`). The analysis's "the hold loses a superset" claim (§0, §2.2) is false as stated: for an answer already grading at a step's admission, the hold kept it cold and revision 6 loses it |
| 2 | A retry inside `_record_reveals` / `record_lesson_display` is not a transaction boundary | **Confirmed.** `Repository.atomic` makes a nested block a savepoint (its docstring); `_append` appends to `state.turns` after its own (nested) block, before the outer commit; `probes.record_answer` applies the probe's own attempt, then accounts the feedback with `account(feedback, vault_now=shown)`, no `attempt_id`, in the same transaction; `probes.serve` calls `identity.claim_serve` before opening its display transaction | All four as the review says |
| 3 | The wait is unbounded in total and reaches synchronous views | **Confirmed.** Each wait is under a second but attempts can keep committing (an exam Finish applies one per transaction); `view_lesson` writes synchronously (recovery, first serve, a recorded result), and §10.1 keeps `lesson.view` synchronous in LS7 | — |
| 4 | The collision domain is wider than the items receiving rows | **Confirmed.** `production_admissibility` reads the item or its learning object; `coldness_receipt._scan_exposures` reads the cold item and its learning object plus a task's context learning objects; `_record_reveals` excludes minted items and accounts only the step's inventory | Revision 7's Option A takes every attempt in the second, vault-wide |
| 5 | The factual pillar needs narrowing and a census | **Confirmed**, each exception: `auto_primed_draft` returns at once for a draft already primed; `stamp_watermark` fixes verdict knowledge at the door; `record_eliciting_response` reads independence, then inserts, with no common transaction; regrades and replay keep historical priming (and there are grade and status updates of `practice_attempts` besides the new-attempt insert); the auto-prime read fails open on a lookup error | "The only live writer" in F3 should read "the only new-attempt insertion path" |
| 6 | The counters miss refusals that write no attempt | **Confirmed**: a refusal at application writes no attempt and no durable record (`log_decision` only logs); comparing second-precision stamps with a grading start misses same-second overlap; the learner could not have ignored a prompt that did not exist | — |
| Table | Surfaces converge; exam Finish has no single instant; teach-back's earlier turns are no cutoff; self-grade's freeze is not the final decision; lesson checks and probes apply inside outer transactions | **Confirmed** (`exam_session.finish_exam`'s loop reads its clock per answer; `teach_back.py` applies once; the freeze fixes the trace) | — |
| Display claim | Accounting at publication holds for accepted turns, figures and TE8a-accounted feedback and first serves; `_display_account` returns None below the open-lessons tag; LS7's no-text-before-commit is a requirement | **Confirmed** (`service._display_account`, `open_lessons_on`) | — |
| Drain | Publication rereads readiness and the screened turn before writing | **Confirmed** (`lesson_delayed_serve`: a served check, `_moved_since_claim`; an unserved one screened again when its lesson moved) | It also shows why the drain matters in LS7: a lesson that keeps moving sends every serving build to `_screen_again`; the admission drain gives a screen a turn that cannot move |

**Anything in the review found wrong:** nothing material. Two refinements: the paid grade is retained rather than deleted
(above), and the self-grade fallback runs (and fails) before the handler sees the refusal. One addition found while
checking: the exam's Finish loop does not catch an application refusal, so an exam answer whose item has a due cold task
that a display primed before Finish would make Finish raise. That is reachable by reading (`_decide_submit` checks the
first due task of any kind, whatever the attempt type) and pre-existing; not run. Option A's disposition covers the exam's
loop; Option B removes it for displays after the answer's Next.

### R7.2 The ordering table, corrected (the review's four-row form, verified)

Assuming enough relevant exposure, an otherwise eligible answer A, and a display T:

| T relative to A | Ordinary attempt | Due, unassisted cold task | Later readers |
|---|---|---|---|
| Before Submit | primed | normally refused before grading | T can count against A |
| During grading, before application | primed at application | **can be refused at application: no attempt; the grade kept but unusable** | for an accepted A, T is inside its window |
| After A, a later second | T does not prime A | A can complete cold | T is outside A's window and counts for the next submit |
| After A, the same second | T did not prime A at insertion | A may already have completed cold | the strict next-submit window can miss T; later inclusive readers (independence, the final coldness receipt, if evaluated after T) can count it against A |

### R7.3 What in the revision 6 analysis below is superseded

- §0 and §2.2-§2.4: "the hold does not turn the third case into a cold answer" and "a superset" are wrong for an answer
  already being graded at a step's admission (R7.1, 1).
- F3: "the only live writer" means the only new-attempt insertion path. F4: also qualified by an earlier priming kept, the
  verdict watermark from the door and a fail-open read. F6: true for an attempt that exists; an unassisted cold answer
  exposed at application is refused instead (R7.2).
- §2.1 and §2.3: the "during grading" column for cold tasks is R7.2's second row.
- §4 option R's mechanism (a retry inside the reveal writer, its "item it accounts" domain, "under a second") and §5's
  size row for it; §7's Q15 and Q16 as drafted; §10's invariants LS6-2 and LS6-3.
- Still standing: the separation of §3 (what of revision 5's §6 serves held answers and what serves boundaries,
  publication and the counters), F1, F2, F5, F7-F12, the same-second hazard itself, and §9's notes.

### R7.4 Option A in brief (spec §6.1A)

No algorithm tag only by an owner-recorded exception. Application-time exposure kept. **A1:** a refusal at application is
a late exposure when it counts reveal rows the door's pre-grading read had not seen (by row id); every grading door then
withdraws the due cold task with the standing-exposure disposition the next serve would write and applies the same answer
with the grade already paid for, admitted as primed practice by the unchanged decision; the learner reads *Recorded as
practice: your lesson covered this answer while it was being checked…*. Changing `_decide_submit` instead (A-i) is an
admissibility change and takes a tag (precedent: Reader CA2, `mvp-0.35`); the composite (A-ii) keeps every row's meaning
(precedent: KX4) and needs the owner's recorded exception. **A2:** the same-second order repaired at each display's
outermost publication transaction, by a first-statement check for any attempt in that second (vault-wide), a rollback, a
wait for the clock's next second and a retry of the publication only (captured result, figure, claim and kept grade
reused; inventory view not refreshed), `publication_deferred` past the step's own deadline, writing views returning the
read-only view.

- **Size:** two new modules (`attempts/late_exposure.py`, a publication-boundary helper), a typed refusal and seen-row ids
  in `attempts/attempts.py`, the catch at about six grading doors (the agent-fallback and required doors, the deterministic
  and self-graded doors, teach-back's grading, the exam's Finish loop), about seven publication call sites in
  `teacher/service.py` and `teacher/probes.py`, a new outcome (`publication_deferred`) through LS3's intake and LS8's
  *Continue*, the writing view's fallback, the practice words on desktop, phone, TUI and CLI; LS6a's migration only;
  invariants LS6-A1 and LS6-A2 (one subprocess case each, a static check).
- **Cold-check cost:** every cold answer whose grading spans the commit of a display that primes its item becomes
  practice (kept, with its grade); in LS7 that is the learner practising the lesson's topic while its teacher writes, at a
  rate of about grading time over the gap between such displays (not measured). Plus §6.4's before-Submit cost.
- **Residual:** the same-second case for non-lesson displays and for lesson weight's strict reader (a sub-threshold
  display just before an unprimed answer); history; whole-second waits under the lesson lock (other lesson actions meet
  `lesson_busy`, debts and the drain wait); a deferred publication's extra press.

### R7.5 Option B in brief (spec §6.1B)

One algorithm tag (`idempotent_projection`) and a migration. Exposure as of Submit: a one-row `evidence_sequence` table
incremented inside every transaction that writes a reveal row or a reveal judgment input; `reveal_events.seq` and
`reveal_judgment_inputs.display_seq` carry it; each answer records a cutoff (the sequence at its Submit) in
`attempt_exposure_cutoffs`, written in its application transaction; `exam_answers.display_cutoff` records the Next. Every
attempt-relative reader (`serve_eligibility`'s submit window and `shown_before_sql`, `production_admissibility`, the
coldness receipt, delayed-check exposure for a live answer, and whatever the step-0 reader census finds among about 30
modules) reads sequenced rows by cutoff, unsequenced ones as today. The same mechanism as the verdicts' `seq` and
`reveal_watermarks`, and the verdict watermark is already stamped at the same moment.

- **Size:** the migration (a table, three columns, a cutoff table, plus LS6a's two tables), the store's one reveal insert
  and the judgment-input insert, the door stamp (one place, plus the exam's Next, the self-grade freeze, teach-back's
  closing turn and the eliciting answer), the cutoff write beside `record_attempt_knowledge`, the attempt-relative readers
  (five known, the rest from the census), the tag's constant, upgrade row, test row and effective-defaults line; identity
  pins expected unchanged (the build confirms); no frontend change beyond LS6a's; invariants LS6-B1 to LS6-B7 (two
  subprocess cases, a rebuild-equivalence check, two static checks).
- **Cold-check cost:** none from a display that commits during grading; §6.4's before-Submit cost only.
- **Residual / not fixed:** a display committed before Submit but never opened; §9.8; rows and attempts from before the tag;
  routine-display coverage and `cold_task_holds` (time-based); the press-to-door moment; a resend's later cutoff; an
  eliciting answer decided at its own instant.

### R7.6 Side by side

| | Option A | Option B |
|---|---|---|
| Tag | yes (A-i), or none by an owner-recorded exception (A-ii) | one, `idempotent_projection` |
| Migration | none beyond LS6a's | yes (§6.1B, B2) |
| An answer sent before a display, graded across its commit | kept as practice; the cold check lost | decided as of Submit; can complete cold |
| Same-second order | repaired for lesson displays by waiting at publication | ordered by sequence for every surface's new rows |
| Waits | whole seconds under the lesson lock, bounded by the step's deadline, then `publication_deferred` | none |
| New learner-visible states | the practice line; a deferred publication's *Continue* | none |
| Reader changes | none | the attempt-relative readers (census) |
| Main build risk | every publication boundary and every grading door | the reader census and every Submit instant |

### R7.7 Recommendation: Option B

1. **LS7 makes the overlap ordinary.** Background steps run while the learner practises, often on the lesson's own topic.
   Under A every such cold answer whose grading spans a display is lost as a cold check (kept as practice, but lost as
   cold data), at a rate nothing bounds; under B none is. "Do not starve cold-check data" and "an accepted answer is not
   thrown away" both favour B, which keeps the answer and its coldness.
2. **What the learner could have seen is exactly what was committed before Submit.** B records that; A records "what was
   committed before application", which includes text that could not have reached the answer.
3. **Nothing sleeps.** A's repair waits in whole seconds under the lesson lock, so a background concern can make the
   learner's next lesson action meet `lesson_busy`, and it needs a deferral state. B orders by a sequence assigned in the
   writing transaction, with no chosen constants and no foreground cost.
4. **Consistency with what exists.** The verdict watermark is already fixed at the door through a transaction-assigned
   sequence (`reveal_verdicts.seq`, `reveal_watermarks`); B extends the same idea to the rows themselves.
5. **Neither is tag-free in substance.** A's natural form (A-i) takes a tag as Reader CA2's conversion did; A-ii needs a
   recorded exception. B takes one tag of the cheapest kind, and history is untouched.

B's costs, stated: a migration, a tag, and a step 0 that classifies about 30 reader modules, which makes LS6b the larger
build. If the owner prefers not to take a tag now, A-ii with its exception is the fallback, with its cold-check loss
counted by `cold_submission_outcomes` from the first day.

### R7.8 Owner decisions (spec §17), with defaults

| Q | Decision | Default | Cost of the default |
|---|---|---|---|
| Q1 | no vault-wide hold; answers outside a lesson accepted during a step | yes | none for the learner; what the hold protected moves to Q16 |
| Q16 | Option A or Option B | **B** | a migration, a tag, the reader census |
| Q15 | (A only) the ordering repair as §6.1A A2 | build it, if A | whole-second waits under the lesson lock; `publication_deferred` |
| Q17 | (A only) A-ii as a recorded no-tag exception, or A-i's tag | the exception, if A | a playbook entry |
| Q18 | (B only) an exam answer's exposure at its Next | Next | none; Finish keeps scheduling time |
| Q19 | (B only) a resend's cutoff is its own later read | later read | a display between the first press and the resend can prime it |
| Q20 | (both) `cold_submission_outcomes` | yes | one append per cold submission |
| Q21 | (both) the eliciting answer's read and insert in one transaction | yes | none |
| Q22 | (both) LS6 in two parts, LS7 after both | yes | LS7 waits for LS6b |
| Q4 | the prompt and counters, now from the outcomes table | yes | as before |

### R7.9 Not established (revision 7)

How often a grading spans a display's commit in LS7 (nothing measured; the outcomes table is how it would be known); the
full reader census for Option B (about 30 modules read the reveal ledger; five were read); whether any identity pin moves
under B (none expected; not run); whether a sleep at A2's boundary is acceptable on the exam's Finish (each answer is its
own transaction, so a long sitting could push a step to its deadline); the exam-Finish refusal edge in R7.1 (reachable by
reading, not run). No test was run and no model was called.

## Revision 6 analysis (2026-12-09; superseded where R7.3 says)

## 0. The short answer

The hold buys almost nothing for accounting, and it costs cold-check data. Main already decides every answer's exposure
**inside the answer's own write transaction**, against every reveal row committed before it, and every lesson display
commits its reveal rows **in the transaction that makes it visible**. SQLite's single writer orders the two transactions
on any thread and any process, so the later one always reads the earlier. Three orderings follow, and none of them gives
false cold credit:

- a display committed **after** the answer's commit was not visible when the learner answered; the answer is not primed
  by it, and the display's rows count for the item's next decisions (right);
- a display committed **before** the learner pressed Submit primes the answer where it overlaps its key, whether or not
  the learner opened it (§6.4's accepted cost, the same under the hold once the step ends);
- a display committed **while the answer was being graded** primes it although the learner could not have seen it
  (conservative: a cold check is withdrawn at its next serve).

The hold does not turn the third case into a cold answer. It refuses the answer; if the learner sends it again after the
step, the display has committed and primes it exactly as before. So for any item the step's text overlaps, the hold loses
every cold answer that would have been given during the step, where accepting answers loses only those whose grading
happens to span the display's commit.

The one real false-cold path is a **same-second** case, from the ledger's precision (stamps to the second) and its
readers' mixed strict and inclusive comparisons: a display committed in the same second **just after** an answer is
missed by the item's next submit (its window opens strictly after the last attempt) and is counted against the answer
itself by the inclusive readers (independence, the coldness receipt). The hold removes it for answers given during a step
only; a small ordering rule at the lesson display's commit removes it for every answer (§4).

Everything else in §6 (boundary debts, the admission handshake, the vault-wide drain of due checks, the read-it-first
prompt and the counters) serves other ends and stands; LS7 needs the debts and the drain whatever is decided about
answers. **Recommendation:** drop the hold; keep §6.2, §6.3 and §6.4; add the display-second rule, three pins and one
counter (option R, §4). It refuses nothing, needs no `step_running` field, no frontend state and no answer-surface census,
and it is a fraction of the hold's size.

## 1. What the code does today (verified by reading, at `80f0f511cd`)

| # | Fact | Where |
|---|---|---|
| F1 | A lesson display's reveal rows are written in the transaction that commits the display: the accepted turn (with `results_delivered` and the checkpoint's discard), a built figure, a check's or probe's grader feedback, a probe's first serve. The writer is strict: a failed row rolls the display back | `teacher/service.py` `_call_teacher` (the `with repository.atomic()` around `_record_reveals` and `_append`), `_visual`, `_display_account` → `_record_reveals` → `source_retrieval/display_accounting.py` `record_lesson_display` (`record_reveal_strict` inside `repository.atomic()`) |
| F2 | `Repository.atomic` is one `BEGIN IMMEDIATE` transaction on the pinned connection; reads inside it go through that connection | `db/repositories.py` `atomic`, `connection` |
| F3 | The only live writer of `practice_attempts` is `_persist_attempt_application` (→ `record_attempt_outcome`), called only from `_apply_attempt_in_transaction`, which `apply_attempt` runs inside `atomic()`. `insert_practice_attempt` has no caller in `src/`. Every recording path calls `apply_attempt`: practice, Check once, cold and delayed checks, the inline check, pads and the workbench (through `submit_attempt_on` and the `complete_attempt_*` doors), the phone host (the sidecar's `submit_attempt` on its allowlist, `learnloop_mobile/allowlist.py`), diagnostic probes, the exam's Finish, teach-back's grading, the lesson's own check and probe, exam seeding, the sims | `attempts/attempts.py` `apply_attempt` (3066), `_apply_attempt_in_transaction` (3163), `_persist_attempt_application` (3793); callers in `goals/exam_session.py`, `tutor/teach_back.py`, `teacher/checks.py`, `teacher/probes.py`, `sidecar handlers/practice.py`, `inline_checks.py`, `pads.py` |
| F4 | Inside that transaction, before the write and for every live (non-replay) attempt: `auto_primed_draft` forces `primed` from the reveal ledger (live window, no upper bound, or the exam's finish instant), and `delayed_check_exposure.primed_if_exposed` asks whether a generated delayed check's topic was shown since its commitment (`until=now`). Both read every reveal row committed before the transaction began | `_apply_attempt_in_transaction` lines 3171-3186; `attempts/delayed_check_exposure.py` `answer_exposure`, `topic_exposure` |
| F5 | Before grading, the door decides once more: `_resolve_attempt_target` → `auto_primed_draft` and `submit_decision`. On a cold task, an answer the ledger primes is **refused** (`COLD_CHECK_PRIMED`, words *a cold retry must be unassisted and unprimed: its answer was shown (tutor answer at …)*). Grading (a model request) runs after it, outside any transaction | `attempts/attempts.py` `_complete_attempt_with_agent_fallback` (707), `_resolve_attempt_target` (2752, 2762); `serve_eligibility.py` `_decide_submit` |
| F6 | A primed attempt never answers a cold measurement: the task stays open and the next serve withdraws it (answer shown, or practised since scheduled) | `diagnosis/remediation.py` `assisted_attempt`, the consume gate before `consume_followup_task`; `serve_eligibility._decide_cold_check` |
| F7 | Ledger stamps are to the second (`utc_now_iso` drops microseconds); an attempt's `created_at` is read once under its write lock | `clock.py` `utc_now_iso`; `apply_attempt` (the `FrozenClock` under the lock) |
| F8 | Window comparisons differ by reader: the next submit counts rows stamped **strictly after** the last attempt (`submit_exposure`: `row.created_at > since`); independence counts rows **at or before** the production (`production_admissibility`: `created_at <= produced_at`); the final coldness receipt scans up to the cold attempt's `created_at` inclusive (`_evaluate`: `interval_end = submit_at`); lesson weight's outcome reader requires no row **strictly before** the attempt (`shown_before_sql`, `<`) | `serve_eligibility.py` 1091, 865; `attempts/reveal_ledger.py` 398; `attempts/coldness_receipt.py` 1688-1731; `learner/lesson_weight.py` 1201 |
| F9 | The exam's Next saves an immutable answer (no attempt, no exposure decision); a background job grades it; Finish applies each answer in its own transaction with the window bounded at the finish instant (`reveal_window_bounded`) | `goals/exam_session.py` `queue_exam_answer` (329), `finish_exam` (551, the loop at 612-671); `learnloop_sidecar/exam_grading.py` |
| F10 | A lesson's text reaches the screen only from committed rows (views read the journal); LS7's `lesson.step_job` returns the view only when the job is done, and `running` carries a phase, no text | `service.view`; spec §10.3 |
| F11 | An attempt applies only reveal verdicts at or below the watermark stamped at its submit; an unjudged display counts by its rows | `serve_eligibility.Knowledge`, `attempts/reveal_decisions.decision_knowledge`; `reveal-adjudication-design.md` §2.4-2.5 |
| F12 | A lesson display reads no attempt to account itself: its rows name every item on the lesson's learning objects whose key its text overlaps (minted lesson items and its own served question excluded) | `service._record_reveals` |

## 2. The harm, traced (question 1)

Notation for one answer A on item X and one lesson display T that overlaps X's answer: *s* = the learner presses Submit,
*c* = A's transaction commits (after grading), *t* = T's transaction commits, *v* = T is on the learner's screen (*v* ≥ *t*,
and in LS7 possibly much later, or never).

### 2.1 Each accounting, by ordering

| Accounting | *t* < *s* | *s* < *t* < *c* (grading spans T) | *t* > *c*, later second | *t* > *c*, same second |
|---|---|---|---|---|
| A's priming (`auto_primed_draft`, pre-grading and in transaction) | primed (F4, F5) | primed in transaction (F4) | not primed by T | not primed by T |
| A's cold-task disposition | refused before grading (F5) if X is a cold check | task left open, withdrawn at next serve (F6) | consumed cold | consumed cold |
| A's delayed-check exposure (`primed_if_exposed`) | primed | primed | not by T | not by T |
| A's final coldness receipt (post-attempt, inclusive to A's stamp) | hard exposure | hard exposure | T outside | **T inside: hard exposure, cold verification lost** |
| Independence of A read later (`production_admissibility`, inclusive) | not independent | not independent | T outside | **T inside: not independent** |
| X's next submit (window strictly after A) | T absorbed by A (A was primed by it) | absorbed | T counts | **T missed: false cold credit** |
| T's own reveal rows | written at *t*, whatever A did (F12) | same | same | same |
| What the learner could have seen at *s* | T only if *v* < *s* | nothing of T | nothing of T | nothing of T |

So, against "what the learner could have seen": the first column is right when the learner opened T and conservative when
not (§6.4's cost); the second is conservative (a lost cold check, never false credit); the third is right; the fourth is
wrong in **both** directions at once: the answer's own later readers treat it as exposed (a cold verification lost), and
the item's next answer is treated as unexposed although T may since have been read (false cold credit). The fourth needs
the two commits in one wall-clock second and the second answer on X before anything else absorbs T.

Lesson weight's reader (F8, strict `<`, unprimed attempts only) has the mirror case: a display below the priming
threshold committed in the same second **just before** an unprimed attempt is not "shown before" it. That one is
pre-existing for every display surface, needs a sub-threshold display, and is not affected by the hold (an answer graded
deterministically right after a step can meet it); it is in the residual below.

### 2.2 Today on main, in LS7 without the hold, in LS7 with it

- **Main (synchronous step).** The sidecar's serial loop runs a desktop answer and a lesson turn one after the other, so
  on the desktop *s* < *t* < *c* and the same-second case need the phone host, the TUI or the CLI (separate processes),
  where every column of 2.1 already happens today. The hold, built on main, would refuse those three during a desktop step.
- **LS7, no hold.** The desktop's own answers join them: the learner practises while the teacher writes, which is the
  spec's goal (1). The table is unchanged; only the frequency of the second and fourth columns grows with how much the
  learner practises during steps.
- **LS7, the hold.** An answer cannot be given between admission and release. Columns two and four disappear **for
  answers given during a step**, and two costs appear: (a) every answer the learner would have given during the step
  waits; if it is sent after the step and T overlaps it, it is primed by T (column one) whether or not the learner read
  T, so the cold answers lost are a superset of column two's; (b) a step's admission waits for an answer already grading
  and then answers `lesson_busy` (§6.1, LS6-2), so the learner's Send in the lesson is refused while a practice answer
  grades. Columns one (after the step) and the residuals of §9.8 are untouched.

### 2.3 Surface by surface

"Lost" = a lost cold check or verification (conservative); "false" = false cold credit; "nothing" = no accounting
difference. Each row is LS7's background step; main differs only in which processes can overlap (2.2).

| Surface | Decided where | Without the hold | With the hold |
|---|---|---|---|
| Practice, Check once, cold and delayed checks (desktop, TUI, CLI, pads' `pad.submit_block`) | pre-grading refusal; priming in A's transaction (F3-F5) | T during grading: lost. T same second after A: false for X's next answer, lost for A's receipt. Otherwise right | the answer refused during the step; sent after: primed by T if T overlaps (lost, for every such answer, not only graded-across ones) |
| Reader inline check (`check.submit_inline`) | same door (`submit_attempt_on`) | as practice | as practice; `check.begin_inline` not held |
| Phone host (a second process) | same door, its own connection; SQLite orders it with the desktop's display transactions | as practice | as practice, plus the cross-process lock and the phone's held words |
| Diagnostic probes, placement answers | presentation refusal (`PROBE`), priming in A's transaction | as practice | as practice |
| Exam Next | an immutable save; no exposure decision (F9) | nothing | Next refused during the step; nothing saved meanwhile |
| Exam Finish | each answer applied in its own transaction, window bounded at the finish instant (F9) | any T committed before the Finish primes an answer saved before T (lost; also on main today, where Next and Finish already straddle lesson turns on the serial loop) | Finish refused during the step; after it, T primes the same answers (lost, the same) |
| Teach-back graded turn and grading | turns saved, graded once at the end through `apply_attempt` | T before the grading primes the graded answer (lost) | refused during the step; after it the same (lost) |
| Self-grade freeze and final submission | the freeze writes the learner's own disclosure (exempt for its own trace); the final submission is an attempt (F4) | T between freeze and submission primes it (lost) | refused during the step; after it the same |
| Lesson's own check, probe and prediction | inside the step, by its token | nothing | nothing |
| Generated delayed checks published or screened while a step runs | an item write (§9); `primed_if_exposed` in A's transaction; TE8a's claim rule | an answer before T's commit: right; after: judged on T's rows, which name the check if T's refresh read its file (else §9.8's residual) | the answer waits for the step; then the same rows decide; §9.8's residual unchanged |
| The step's brief and close (the teacher's prompt; delayed-check selection) | read at their own instants | an answer committed mid-step is not in a prompt already sent; the close selects with the attempts it reads (teaching quality, nothing evidential; also main with the phone) | nothing waits to be read |
| Boundary receipts | TE8a partial receipts; no attempt read decides them | nothing about answers (see §3 for the step's journal) | the same |

### 2.4 The answer to question 1

The hold prevents two things, both only for answers given during a step: the conservative priming of an answer whose
grading spans a display's commit, and the same-second ordering case. It does not prevent the first at all in effect (the
refused answer, resent, is primed by the same display), and it prevents the second at a cost of refusing every answer on
every surface for 30 to 83 seconds per step. Nothing on the step's side depends on answers being absent (F12): its reveal
rows, guards and inventory read no attempt.

## 3. Which parts of §6 serve that harm (question 2)

| Part of revision 5's §6 / §13.8 | What it is for | About held answers? | Needed by LS7 regardless? |
|---|---|---|---|
| §6.1 the rule, the shared non-blocking gate, `step_running`, the per-workflow table, the census of answer writers, the held words, "refuse, not queue"; LS6-1, LS6-2, LS6-3, LS6-7 | refusing answers during a step | yes, entirely | no |
| §6.2 boundary debts, the waiter, the admission handshake (`lesson-admission.lock`); LS6-4 | a TE8a partial receipt must not read a live step's partial journal (LS2's census left `write_partial_receipt` as its one `LATER` row for this); in LS7 Today's first plan and a session boundary routinely meet a background step | no | **yes** |
| §6.3 the vault-wide priority drain of due generated checks at every exclusive admission; LS6-5 | the step's inventory complete for written-but-unpublished due checks (their keys guarded, their items accounted) and publication liveness, under the exclusive lock where no journal moves | no (its first sentence's justification mentions answers; restated in revision 6) | **yes** (§10.3 runs it first) |
| §6.4 cost, the read-it-first prompt, the two counters; LS6-6 | answers after a display committed but before the learner opened it | no (holds under any rule) | yes for LS8's Today line |
| §6.5 lessons opened before these stages | its argument against review 3's below-tag blocker rests on "no answer can be given while it runs" | partly | restated: the blocker's scenario (a reply that finished unseen, then practice) is §6.4's conservative cost under either rule |
| The screen job's skip (§7.2, §13.8) | no lesson row written by the worker's screen while a step runs | no | yes |

## 4. The options (question 3)

### Option H: the hold as specified (revision 5)

Sound for what it guarantees; its guarantee is narrower than it reads (§2.4), and it is in tension with goal (1): while a
lesson's teacher writes, no answer can be given anywhere on the vault.

### Option R: answers decided at their own commit (recommended)

**The rule.** No answer is held. An answer's exposure is decided where main decides it, in its own write transaction
against every display committed before it (F3, F4); a display's exposure is recorded where main records it, in the
transaction that makes it visible (F1). Both are `BEGIN IMMEDIATE` transactions on one database, so one of them commits
first and the other reads it; the step needs nothing from the answer (F12), the answer reads everything committed by the
step. This is the reconciliation the brief asks about, and it already exists: what revision 6 adds is the guarantee that it
is the only mechanism, pinned by tests, plus one ordering repair.

**Can a reveal row and an attempt row disagree, and can the later writer see the earlier?** The later of the two
transactions always sees the earlier's committed rows: SQLite admits one writer at a time, `BEGIN IMMEDIATE` takes the
write lock at its start, and a write transaction reads the database as of the latest commit (rollback journal and WAL
alike). The lesson lock adds nothing to this order and is not needed for it. The two rows can disagree only in time
stamps, never in commit order:

- answer first: the display's rows are later by commit; they are later by stamp too unless the two share a second, which
  the rule below prevents;
- display first: the answer reads the display's rows and is primed by them where they overlap its key. This is right when
  the learner opened the display before Submit and conservative otherwise; whether it was opened is not observable (LP is
  the remedy if it matters, §13.12).

**The ordering repair: a lesson display never shares a second with an earlier answer on an item it accounts.** Inside the
display's transaction, before its rows are stamped, the writer reads whether an attempt on any item the display would
account (the lesson's learning objects' items, retained revisions included; the display's own linked attempt and the
lesson's minted items excluded) has `created_at` equal to the current second. If one has, it rolls back, waits for its
clock's next second outside the transaction, and tries again. Then every attempt committed before the display has an
earlier stamp, so the strict reader (the next submit) counts the display and the inclusive readers (independence, the
coldness receipt, the exam's bounded window) leave it out of the earlier answer, exactly as the commit order says. An
answer committed **after** the display in the same second reads it (committed) and is primed by it, which the inclusive
readers agree with; the next submit's window then correctly treats it as absorbed. The wait is under one second, derived
from the ledger's own precision, never a hand-set constant; it moves no row's meaning and backdates nothing (the stamp is
still the commit's time). In LS7 it is off the learner's path; on the synchronous path it can only meet an answer from
another process.

**Each surface of LS6-1's list.** Practice, the inline check, pads and the phone host: the same door and the same
in-transaction decision; the phone host is a second process on the same database file, which SQLite orders like a second
thread (F2). Exam Next: nothing to decide. Exam Finish: each answer's transaction reads the displays committed before it,
as on main. Teach-back and self-grade: their final application reads them, as on main. In every case the learner keeps
answering while the teacher writes.

**Residual gap, stated plainly.**

1. **An answer whose grading spans a display's commit** is counted primed by that display, although the learner could not
   have seen it (a cold check withdrawn at its next serve, or an answer counted as practice). It is a fraction of the hold's
   loss (§2.2 (a)); the counter measures it; deciding priming as of Submit instead would change persisted meaning (a tag)
   and is offered as an owner question with "not now" as the default.
2. **An answer given after a display committed but before the learner opened it** is counted primed (§6.4, unchanged, the
   same under the hold).
3. **§9.8's residual** (an item written after a display's refresh read it), unchanged, the same under the hold.
4. **Same-second cases this rule does not cover:** non-lesson displays (the tutor, hints, the Reader) against answers
   from another process, and lesson weight's strict reader for a sub-threshold display just before an unprimed answer.
   Pre-existing on main, not made more frequent by LS7 except through the lesson's own displays, which the rule covers in
   the direction that gives false credit; ledgered.
5. **A clock that goes back** between an answer and a display can still produce an equal or inverted pair; the ledger's
   readers already treat a row stamped after "now" specially; not addressed further.

### Option M1: hold only answers to items of the running lesson's learning objects

The held set is the set the display accounts, so it is the only one where ordering matters. It keeps every piece of H's
machinery (the gate at every answer door, the census, `step_running` with an item filter in the lock's words, the frontend
states) and the same conversion: a refused answer to an overlapping item, sent after the step, is primed. It frees answers
on other topics, which never needed holding. Not recommended.

### Option M2: hold only at the instant of the display's commit

SQLite's writer lock already is that hold: no answer can commit while a display's transaction is open. What it does not
order is the second-precision stamp, which is exactly R's ordering repair. M2 reduces to R.

## 5. Size and cost of each option (question 4)

Common to every option (stands, §3): the `lesson_boundary_debts` migration, its role, the fixture's empty table and the
earlier migrations' added-object sets; `lesson-admission.lock` and the handshake; the waiter; the drain of debts at
admission and at the next boundary; the vault-wide priority drain with three outcomes (synchronous `lesson.turn` now, LS7's
job later); the screen job's skip; the read-it-first prompt (Today, practice entry points, the phone) and the counters.

| | H (revision 5) | R (revision 6, recommended) | M1 |
|---|---|---|---|
| Answer doors changed | every door: the practice handlers (`handlers/practice.py`), exams (Next, Finish), inline checks, teach-back (turns, grading), self-grade (freeze, final), pads (attempt and teach-back blocks) and the workbench's submit (both missing from §6.1's table), TUI (feedback, practice), CLI (runtime, app, exam), the phone host; each takes the shared lock non-blocking at its outermost point, before the completion lock and any transaction (§7.3's order) | none | as H |
| Lesson side | admission waits for shared holders | the ordering repair in one place (`_record_reveals` or `record_lesson_display`): one read and a bounded retry | as H, plus the held item set in the lock's words |
| New refusal code and mapping | `step_running` in the sidecar, phone host, TUI and CLI | none | as H |
| Read-model fields | `step_running` on every held surface's reads | none | as H |
| Frontend states | disabled controls and words on about six desktop surfaces, the phone page, the TUI | the §6.4 line in answer feedback when a lesson display the learner had not opened primed it (also needed under H) | as H |
| Census | every writer of `practice_attempts`, `exam_answers`, teach-back and disclosure checkpoints, every grading door, classified; a test fails on an unclassified one | a static check that the one writer is reached through `_apply_attempt_in_transaction` with the two exposure reads before it | as H |
| Migrations, tags | the debts table (common); no tag | the same; no tag | the same |
| Tests | LS6-1 (seven surfaces, the phone host as a subprocess), LS6-2 (durability), LS6-3, LS6-7 (frontend), plus the common ones | absence pins (no answer door takes the lesson lock; an admission never waits for an answer), the in-transaction decision across processes, the ordering repair, the counter, plus the common ones | as H |
| Cost to the learner | no answer anywhere for 30 to 83 s per step; Send refused while an answer grades | nothing waits; a lesson display can wait under one second, off the learner's path in LS7 | answers on the lesson's topics wait |
| Cost to cold-check data | every cold answer that would have been given during a step on an item the step's text overlaps (resent after the step: primed) | only answers whose grading spans such a display's commit | as H for the lesson's topics |

R is a small fraction of H: no answer door changes and no frontend state beyond the copy line both need.

## 6. What LS7 needs from LS6 (question 5)

| LS7 dependency (§10) | Under H | Under R |
|---|---|---|
| §10.2 (2): admission under `lesson-admission.lock`, the debt rows read | from §6.2 | from §6.2 (unchanged) |
| §10.3: before the first write, the debts drained and due generated checks drained with the admission inventory | from §6.2, §6.3 | unchanged |
| §6.5 / §10.1 "requires LS6": no answer warmed by a background reply's timing | the hold (during a step only) | the in-transaction decision and the ordering repair, pinned (LS6-1 to LS6-4 of revision 6); the after-step case is §6.4's cost under both |
| §12 / LS8: held Submit words, the phone's held Submit, the walk's "Submit waits" | needed | removed; the read-it-first prompt and the Today line stay |
| §12 "another step running" (a second lesson) | LS2's `lesson_busy` | unchanged |
| POSIX background capability (§7.6) | LS2 | unchanged; without `fcntl` answers are not affected under R |

## 7. Owner decisions (revision 6, §17)

1. **Q1, restated: answers while a step runs.** Accepted and decided at their own commit against every display committed
   before it (revision 6), or refused for the step's length (revision 5)? *Recommended: accepted.* Cost: an answer whose
   grading spans a lesson display's commit, on an item that display overlaps, counts as practice. Revision 5's cost: every
   answer for 30 to 83 seconds per step, a lesson Send refused while an answer grades, and the same displays priming the
   resent answers.
2. **Q15 (new): the ordering repair.** A lesson display never commits in the same second as an earlier answer on an item
   it accounts (a wait of under a second), or ledger the same-second case? *Recommended: build it.* Cost: one read per
   display and a rare sub-second wait; without it, a same-second pair gives the item's next answer false cold credit and
   the earlier answer a lost cold verification.
3. **Q16 (new): grading that spans a display.** Keep main's rule (the answer's own transaction reads every display
   committed before it, so a display committed during its grading primes it), or decide priming as of Submit? *Recommended:
   keep*, and count it. Deciding as of Submit needs a recorded submit instant, a change of persisted meaning (an algorithm
   tag and the playbook), and meets the same second-precision question at Submit.
4. Q4 and Q5 stand (accept §6.4's cost with the prompt and the counters; the prompt on Today and the practice entry
   points), with the counter extended to answers primed by a display committed after their grading began.

## 8. Verified, and inferred

**Verified by reading** (`80f0f511cd`): F1 to F12; that every live attempt row is written through
`_apply_attempt_in_transaction` (callers listed in F3; `insert_practice_attempt` and `record_attempt_outcome` have no other
caller in `src/`); the pre-grading refusal on a cold task and its words; the consume gate; the window comparisons of the
four readers in F8; the exam's Finish loop; `pad.submit_block` and the inline check going through `submit_attempt_on`; the
LS2 census's `LATER` row for boundaries (`docs/reviews/lessons-ls1b-ls2.md`); the reveal adjudication design's watermark
rule and its own precedent of accepting a window of seconds for a late verdict (§2.5).

**Inferred, not run:** that a `BEGIN IMMEDIATE` transaction on the production connections (WAL, `synchronous=FULL`, ADR-015)
reads every commit made before it acquired the write lock (SQLite's documented behaviour; no test was run here); that no
reader outside F8 orders a lesson display against an attempt in a way the ordering repair leaves inconsistent (about 30
modules read the reveal ledger; F8's four were read, the others were not traced); that the lesson's own check answer
waiting on the completion lock held by a practice answer's post-attempt pipeline cannot deadlock under R (answers take no
lesson lock, so no cycle can include it); grading durations and how often a grading spans a display's commit (nothing
measured; the counter is how it would be known).

**Could not establish:** how often the same-second case occurs on a real vault (it needs one wall-clock second shared by
two commits on one item); whether any client already treats an in-transaction priming by a lesson reply with the §6.4
words (none found; LS8 owns the copy).

## 9. Noticed on the way (no change made)

- §6.1's table omits `pad.submit_block` (attempt and teach-back blocks) and `workbench.submit` (both through
  `submit_attempt_on`), and an eliciting repair's answer (`submit_eliciting_response`: its independence is read from the
  ledger at its own instant and stamped, model-free, `diagnosis/causal_attribution.py` `record_eliciting_response`); a
  census under H would have had to classify them. Under R the first two are practice answers and the third is decided at
  its own instant, with nothing to add.
- `teacher/step_lock.py`'s module docstring still names "LS5's item writers" and "LS6's held answers" as shared holders;
  revision 5 removed the first and revision 6 would remove the second (source, not changed here).
- The cold-check refusal's words (F5) say *its answer was shown (tutor answer at …)* when the row is a lesson display the
  learner may not have opened; §12's rule ("never tell the learner unseen material was shown") applies to it under either
  option.

## 10. The amendment drafted (spec revision 6, draft, not reviewed)

Where it is: the spec's header ("What changed in revision 6"), §6 (§6.1 rewritten; §6.2 unchanged; §6.3's first paragraph;
§6.4; §6.5), §13.8 (rewritten), and the passages listed there. Revision 5's text of each is in the appendices below.

Restated invariants for LS6 (spec §13.8), with their test kinds:

| Id | Invariant | Kind |
|---|---|---|
| LS6-1 | no answer waits for a step: every surface of revision 5's LS6-1, plus a pad block, completes without acquiring the lesson lock while another process's step holds it; an admission is not delayed by an answer being graded | subprocess; default |
| LS6-2 | each answer is decided at its own commit: a display committed during its grading primes it (a cold check's task left open); a display committed after, in a later second, does not, and primes the next submit | subprocess; default |
| LS6-3 | the ordering repair: a display meeting an attempt in its second commits in a later one; the next submit counts it, the earlier attempt's independence and receipt do not; linked and unaccounted attempts do not delay it | default (controllable clock), seen failing with the check removed |
| LS6-4 | static: every live attempt write goes through `_apply_attempt_in_transaction` with both exposure reads before it; no answer door acquires the lesson lock | static |
| LS6-5 | boundaries (revision 5's LS6-4, unchanged) | subprocess |
| LS6-6 | the drain (revision 5's LS6-5, unchanged) | default |
| LS6-7 | the counters, extended to answers primed by a display committed during their grading; the §6.4 feedback line | default + frontend |

Owner decisions it needs (spec §17): Q1 restated (accept answers, decided at commit; recommended), Q15 (build the ordering
repair; recommended), Q16 (keep main's in-transaction rule for a display that commits during grading; recommended, counted),
Q4 extended. Effect on §10: none in its text; LS7 still requires LS6 (the debts and the drain it runs first, and the
answer rule now stated and pinned). Effect on §14: LS6's row renamed, same dependency (LS2), same migration, no tag; the
paragraph says what LS6 does on the synchronous path. LS8 (§12, §13.10) loses the held-Submit state and its walk step.

## Appendix A: revision 5's §6, verbatim

> ## 6. The hold (LS6, "LS6-lite"): exposure at acceptance, no answers during a step
>
> ### 6.1 The rule
>
> Exposure accounting stays exactly as on main: reveal rows at acceptance, in the accepting transaction. **While a lesson
> step runs on a vault, no evidence-bearing answer can be accepted on that vault.** "A step runs" means the exclusive
> lesson lock is held by a step (LS2). The lesson's own answers inside the step pass by its token.
>
> - **How:** the step of a workflow that accepts, grades or applies a learner's answer takes the lesson lock **shared**,
>   non-blocking, for that request only, before any other lock; if a step holds it, that request is refused at once
>   (`step_running`) before anything is graded or paid. A step's admission waits at most `admission_wait` for shared holders,
>   then answers `lesson_busy`. A shared hold never spans the learner's typing, a sitting, or a human prompt (the CLI asks
>   for the answer first, then takes the lock). **Already-accepted work is never undone by a later refusal:** a saved exam
>   answer, a paid grade (kept by `paid_results`), a frozen disclosure, a teach-back turn all stay; only the step that was
>   refused is retried.
> - **Not held:** reading, the Reader, browsing, Today and the plan, opening and typing into any question, hints and the
>   tutor, beginning an inline check, lesson views, notes; and maintenance that creates no new learner answer (regrades,
>   rebuilds).
>
> | Workflow | Step that takes the shared lock (one request each) | Refused during a step |
> |---|---|---|
> | Practice, Check once, cold and delayed checks, diagnostic probes, placement answers (desktop, phone host, TUI) | the submission: grading and the attempt's commit | the submission; the field keeps the text |
> | Reader inline check | `check.submit_inline` (grading and commit); `check.begin_inline` is not held | the submit |
> | Exam sitting | each Next (the immutable `exam_answers` save, `goals/exam_session.py:329`) and Finish (grading and the attempts, `:551`); an unfinished sitting holds nothing | that Next or Finish; saved answers stay saved |
> | Teach-back | each turn whose text is later graded as evidence (its save and any model call of that request), and the final grading | that turn or the grading; earlier turns stay |
> | Self-grade | the disclosure freeze (the frozen trace) and the final submission, each its own request | that request; a frozen disclosure stays |
> | CLI attempt | after the answer is typed: grading and commit | the commit; the CLI prints why and keeps the answer on screen |
> | Imports writing historical attempts | not held (they answer no current exposure); items they write are taken up by a running step's next refresh (§9) | — |
> | Regrades | not held (no new answer; each reads as of its attempt) | — |
>
> LS6's step 0 is a census of every writer of `practice_attempts`, `exam_answers`, teach-back and disclosure checkpoints and
> every grading door, each classified by this table; a test fails on an unclassified one.
>
> - **What the learner sees:** the held control reads *Submit · when the teacher finishes* (*Next ·*, *Finish ·*) and is
>   disabled while a step runs, re-enabling itself when it ends (a cheap `step_running` field on the surfaces' existing
>   reads; the phone likewise, *Answers wait while your lesson's teacher is writing on the desktop*). The server refusal is
>   the backstop. **A typed answer is never lost:** a refused request clears nothing, and surfaces with draft persistence
>   keep the text across a restart as today. Nothing is auto-submitted when the step ends.
>
> **Refuse, not queue.** A queued answer would be committed after the step, judged against the step's reveal rows anyway,
> and sent automatically. Refusing with the control disabled says the same thing honestly. Neither side is fair to the
> other under `flock` (a stream of submissions can delay a step, steps can delay Submit); with one learner that is accepted.
>
> ### 6.2 Boundaries: a boundary that meets a step becomes a durable debt
>
> A TE8a boundary (session end and start, vault open, the day's first plan) takes the lesson lock **shared**,
> non-blocking. If no step runs, it writes as today. If a step runs, it inserts a row in `lesson_boundary_debts` (new;
> role `WORKFLOW`: boundary, origin, recorded_at, drained_at) and returns. A debt is drained, writing every open lesson's
> partial receipt as `write_partial_receipt` does today, by whichever comes first:
>
> - **every exclusive admission**, in any context or process, before its step's first write (§10.3), so no later step can
>   overtake it;
> - **a waiter** the recording context starts at once (a background job blocking on the shared lock, holding nothing else),
>   which drains when the blocking step releases, with no further request needed;
> - the next boundary, which drains outstanding debts first.
>
> **The admission handshake.** A failed shared attempt and the debt's insertion are two acts, and an exclusive admission
> could fall between them. So both sides take a second, short lock first: `lesson-admission.lock`, an exclusive `flock`
> beside the step lock, released on process death. A boundary holds it across "try the step lock shared; on failure, insert
> and commit its debt row". An exclusive admission holds it across "acquire the step lock exclusively (bounded by
> `admission_wait`); read the debt rows". It is never held across model work, a drain, or anything but those acts plus one
> short transaction. **Invariant:** every debt whose boundary failed its shared attempt is committed before any exclusive
> admission that acquires the step lock after that failure reads the debts, so that admission's step drains it before its
> first write. Order: the admission lock before the step lock, always. A boundary that cannot get the admission lock within
> `admission_wait` (only a stuck holder could cause it) still inserts its debt and starts its waiter, so the debt is never
> lost; only then can one step overtake it.
>
> The debt lives in the vault's database, so it survives the recording context, a vault switch (drained when the vault is
> next open, whose own open is a boundary) and process death; the desktop's next vault open is the fallback after a crash,
> not the live guarantee. A lesson closed meanwhile is skipped (its close committed its nodes; the writer refuses a closed
> lesson). The receipt's meaning is **main's, unchanged**: what had landed when it is written, each lesson dated from its own
> last activity at drain time (`teacher/open_lessons.py:80-107`, TE8a's rule, so no scheduling meaning changes). No cutoff is
> reproduced, nothing is backdated, and no boundary reads a live step's partial journal (only a crash can leave one, as on
> main).
>
> ### 6.3 Delayed-check publication: a critical section at every exclusive admission
>
> With no answer possible during a step, publication needs no holding (revision 5): a check a serving build publishes during
> a step is an item write like any other, so the step's next refresh (§9) takes it up and the step's later displays account
> it; a display made before its publication cannot have shown it as a published question. TE8a's rule stays as built (a partial receipt's check is claimed only while its lesson's `MAX(seq)` equals its latest
> passing screen's turn).
>
> **The drain.** The screen at serve is model-free (`teacher/delayed_generated.py:297-337`, one write transaction). Every
> exclusive admission (any lesson, any process), after its complete admission inventory (§9.3) and before its step's first write, runs a
> **priority drain** over **all due generated checks on the vault** whose question is written (`ready`, or written and
> awaiting its screen at serve), using that snapshot, never a reload of its own. Checks whose generation is unfinished are
> left to their job: there is nothing to screen. Each eligible check is **attempted once per drain**, isolated from the
> others, with one of three outcomes:
>
> - **published**: screened if it needs one, passed, claimed, its file written (vault lock, then database), and added to the
>   snapshot;
> - **rejected by its screen**: recorded `exposed`, terminal (a screening verdict);
> - **operational failure** (its content or learning object unreadable for the moment, as `_record_content_gone` already
>   treats an unsettled file; a file write that raises): nothing is recorded as a verdict; the check stays in its durable
>   state (ready, due, unpublished, or claimed and unfiled), which is its retry obligation for every later drain and serving
>   build; the failure is logged by id and kind and counted. The admission continues.
>
> Under the exclusive lock no lesson's journal can move, so each screen's turn is still the latest at its claim. **The
> guarantee, exactly:** every due generated check whose question is written is attempted at every exclusive admission on the
> vault, and when no step comes, at every serving build and screen job; it is published at the first attempt that finds its
> content readable and its file writable, unless its screen rejects it. No check can block an admission. A crash between
> claim and file is repaired by a later drain or serving build before any later turn, under TE8a's claimed-check rule.
>
> ### 6.4 What it costs
>
> - **An answer given after a step finished but before the learner read the reply** is judged against the reply's reveal
>   rows, so on items the reply's text overlaps it counts primed (or the delayed check is withdrawn) although the reply was
>   unseen. Conservative in one direction only: an answer is never counted cold after its answer was shown.
> - **AD counts a landed node's lesson opportunity** from its receipt even if the reply that landed it is never read (as
>   on main when the learner closes the window on a reply).
> - **Answers wait** while a step runs (30 to 83 s today; §6.1); item writes do not (§9, revision 5); everything else in
>   the app stays usable.
>
> **Mitigation.** Today and every practice entry point (Today's practice start, Check once, the phone's queue) show, when
> a lesson has a reply the learner has not opened, *The teacher replied in your lesson on X. Read it first?* with *Read it*
> and *Practise anyway*. "Not opened" is derived from durable rows: the lesson's last accepted teacher turn is later than
> the end of its lesson screen's last foreground interval (`lesson_activity_intervals`). It is a hint, read by no evidence
> rule. If the learner practises anyway, the answer is recorded as usual; where it counts primed, the feedback says *Your
> lesson's last reply covered this answer, so it counts as practice*, never that the learner was shown it.
>
> **Why it is small, and what would make it large.** It touches only answers on items of the lesson's LOs whose answers
> the reply overlaps, given in the window between the step's end and the learner opening the lesson, by a learner who
> ignored the prompt. It becomes large if the learner habitually leaves lessons and practises the same topic before
> reading replies, or if replies restate keys broadly. **The counter** (a proxy: a foreground interval shows the lesson
> was opened, not read): the teacher report gains "answered before opening the reply": attempts whose priming or
> admissibility read found a `lesson:<id>` reveal row from a teacher turn with no later foreground interval of that lesson
> before the attempt; and, separately, generated or cold checks withdrawn or recorded `exposed` on such a row before any
> attempt existed. By month. If they grow, LP is the remedy.
>
> ### 6.5 Lessons opened before these stages
>
> Nothing in LS6-lite has a tag, so no lesson is "below" it: the hold applies to every lesson on the vault, which answers
> review 3's below-tag blocker (a lesson running in the background with acceptance-time reveals can no longer warm an
> answer by timing, because no answer can be given while it runs). What still distinguishes old lessons is what already
> did: TE8a's per-lesson tag (partial receipts only for lessons opened at `mvp-0.87`). Background execution (LS7)
> requires LS5 and LS6 to have landed.

## Appendix B: revision 5's other passages that revision 6 changes, verbatim

Line numbers are revision 5's at `80f0f511cd`. Not repeated here because nothing was removed or the change is mechanical: §19 (a paragraph added), and §18's six rows that cited revision 5's LS6-4 (boundaries) and LS6-5 (the drain), which now cite LS6-5 and LS6-6 (renumbering only; the text of those invariants is unchanged, see §13.8 above).

**The status lines** (lines 8-10, 12, 21-22; the rest of the paragraph is unchanged):

> **Review status:** reviewed three times (2026-12-07); the last verdict was "build after these changes", and revision 4
> applies them. Revision 5 (2026-12-08, a draft for review) changes LS5 only, after LS5's step 0 (below). The stages are
> built in order (§14), with an adversarial review after each stage.
>
> **Status:** revision 5 (revision 4 for everything but LS5). LS0 and LS1 landed at `d1725e2642` on 2026-12-08 (record:
> …
> a decision. Revision 5 is the decision drafted from it (below), reviewed "build after these changes" and amended; LS5 as
> amended is built on branch `lessons/ls5`, not landed (no migration, no tag). LS6 onwards are not built. The text below is the design as written; line references

**§2.3, one row of the defects table** (lines 112-112):

> | An answer (practice, phone, inline check) can commit while a lesson turn runs in another process, so its coldness depends on whether the turn's reveal rows committed first | no rule | (review 2, blocker 4) |

**§2.4, its paragraph** (lines 123-129):

> Every accepted turn writes `tutor_answer` (and `source_review`) reveal rows for each item on the lesson's LOs, in the
> turn's own transaction, basis `lesson:<id>` (`source_retrieval/display_accounting.py:158-181`); from TE8a, grader
> feedback and a served probe's question likewise (`S:2192-2213`). Every "was the answer shown" reader reads these rows:
> `serve_eligibility`, `reveal_ledger.production_admissibility`, `attempts/delayed_check_exposure.py`, the probe answer's
> independence, AD's pre-exposure, lesson weight, intervention outcomes. On main the screen shows a turn within
> milliseconds of its acceptance, so "accepted" and "shown" coincide. In the background they come apart. Revision 1 tried
> to move every reader to "shown"; revision 2 keeps "accepted" and stops answers from being given in the gap (§6).

**§4, item 1** (lines 148-152):

> 1. **Ownership (LS2).** One `flock` per vault beside the database, released on process death. A lesson step holds it
>    **exclusively**. Everything that must not overlap a step holds it **shared**: an answer's acceptance and grading, a
>    boundary, the probe worker's commit. So nothing that changes evidence commits while a step runs, on any process on
>    the machine, and two steps never overlap. (Revision 5: item writes are not held; LS5 keeps the step's inventory
>    current instead.)

**§4, item 5** (lines 162-165):

> 5. **The hold (LS6, "LS6-lite").** Exposure stays at acceptance exactly as on main. While a step runs, no evidence-bearing
>    answer can be accepted anywhere on the vault (§6.1 has the per-workflow table). A boundary that meets a step becomes a
>    durable debt drained before any later step's first write; every exclusive admission first screens and publishes the
>    vault's due generated checks.

**§7.2, one row of the takers table** (lines 414-414):

> | An answer workflow's held step (§6.1) | shared, non-blocking | `step_running`, nothing graded |

**§7.2, the census sentence** (lines 418-420):

> A census test lists every caller of `lessons.append_turn`, `_append`, `close_lesson`, `insert_receipt`, every attempt and
> answer writer (§6.1), and fails on one outside the protocol. Item writers are not in it from revision 5 (§9); LS5's static
> check is over the step's guarded displays instead (§13.7, LS5-6).

**§7.6, two bullets** (lines 449-453):

> - **No `fcntl`** (Windows): there is no cross-process ownership. The lock is in-process only, background execution is
>   off, and two instances or a second host on one vault can still buy one turn twice and commit an answer during a step,
>   as on main today. This is a scoped guarantee, not a fail-closed one (Q11 asks whether to refuse lessons there instead).
> - **The lock file cannot be created or opened**: lesson writers and held submissions are refused (*Lessons can't be
>   changed on this vault right now*); views are read-only.

**§12, the held surfaces** (lines 793-794):

> *Close it* hidden while a step runs. **Held surfaces:** §6.1's Submit wording. **Phone:** the held Submit and the
> read-it-first prompt; no lesson writer.

**§13.8, LS6** (lines 922-940):

> ### 13.8 LS6: the hold ("LS6-lite")
>
> Scope: §6: the per-workflow gate with its census; `step_running` on held surfaces' reads and their wording; boundary debts
> with the waiter and the admission drain; the vault-wide priority drain of due checks (in the synchronous `lesson.turn`
> too) with its three outcomes; the admission handshake; the screen job's skip; the read-it-first prompt and the report's two counters. Persisted: **migration**
> (`lesson_boundary_debts`, `WORKFLOW`, the fixture). Tag: **none** (exposure, receipts and publication keep main's
> meanings). Invariants: LS6-1 with a step blocked mid-request, a practice submission, an inline check submission, an exam
> Next and Finish, a teach-back graded turn, a self-grade freeze and a phone submission are each refused before any grade,
> and nothing already saved is lost (subprocess for the phone host); LS6-2 a request already grading makes a step admission
> answer `lesson_busy`, and its attempt commits (durability); LS6-3 the step's own check answer passes (default); LS6-4 a
> boundary during a step writes a debt; the debt is drained once, by the waiter at the step's release with no further
> request, or by a later admission in another process before its first write; with the boundary paused between its failed
> shared attempt and its insert, a competing admission waits on the admission lock and drains the debt before its first
> write; a debt survives a vault switch and a process death (subprocess); LS6-5 every due written generated check on the
> vault, of any lesson, is attempted once per admission before the step's first write: passed ones are published, rejected
> ones recorded `exposed`, an unreadable one or a failing file write leaves the check as it was and the admission continues;
> an unfinished one is left; a crash between claim and file is repaired before the next turn (default); LS6-6 the counters count an attempt after a step and before the lesson was opened, and a withdrawal on such a row
> (default); LS6-7 a refused request keeps its field (frontend). Cost: §6.4. Review focus: the census; the drain's ordering;
> the waiter.

**§13.10, LS8's invariants and walk** (lines 957-960):

> Scope: §12. Persisted: nothing. Invariants (frontend, harness): LS8-1 words cleared only on their own id's terminal state;
> LS8-2 leaving and returning attaches without a request; LS8-3 each state renders with its words and focus; LS8-4 nothing
> auto-sends; LS8-5 no copy calls unseen material shown. Walk (owner or orchestrator): send, leave, practise (Submit waits),
> return to a finished reply; kill the app mid-step; see the unknown state and unsent words.

**§13.12, the end of item 8 and the closing paragraph** (lines 1023-1026):

>    codes and copy. Never tell the learner that unseen material was shown." (LS0 and LS8 already apply this to LS6-lite.)
>
> Section numbers quoted above (§6.3, §6.5, §11, Q14) are revision 1's. LP would need its own migration and tag, and would
> keep the hold (§6.1) or replace it explicitly.

**§14, LS6's row** (lines 1039-1039):

> | LS6 the hold | LS2 | **yes** (`lesson_boundary_debts`) | no |

**§14, the paragraph after the table** (lines 1045-1049):

> Built in this order, with an adversarial review after each stage. LS0, LS1, LS1b may run at once; LS3, LS4, LS5 and LS6
> beside each other after LS2. LS5 and LS6 are each useful alone on the synchronous path (LS5 closes main's stale-snapshot
> gap for items written before a display, by any thread or process; LS6 closes the "answer during a turn" race). LS6's
> drain uses LS5's admission snapshot; if LS6 lands first, its drain uses a settled load until LS5 lands. The two lock files (`lesson-step.lock`,
> `lesson-admission.lock`) are files beside the database, not migrations.

**§15** (lines 1053-1057):

> **No stage up to LS9 changes persisted meaning, so none takes an algorithm tag.** LS5 keeps the inventory an unchanged
> rule reads current at each display; LS6-lite refuses requests and moves when owed work runs, while exposure, receipts and publication keep main's
> meanings. LS3's and LS6's tables and LS4's receipt keys are workflow and audit state no rule reads. No stage backdates a row
> or writes a reveal row later than the display it accounts. Replay reads ledgers and recomputes none; no `DERIVED` table is
> added. Only LP, if ever built, would take a tag.

**§16, `admission_wait`** (lines 1063-1063):

> | `admission_wait` | the connection's `busy_timeout` | other holders hold the lock briefly (one transaction, or one submission) |

**§17, Q1** (lines 1069-1070):

> 1. **Answers during a step:** refused with the control disabled and re-enabled at the step's end (the answer kept), or
>    queued and sent automatically after? *Recommended: refused;* a queued answer is judged after the step anyway.

**§18, R2 B4** (lines 1121-1121):

> | R2 B4: unseen background replies change evidence; one admission rule | §6.1 no answer accepted during a step, every workflow, every host; §6.4 cost stated, mitigated, counted |

**§18, R4 M5** (lines 1143-1143):

> | R4 M5: staged answer paths | §6.1 per-workflow gate table with finite holds and accepted work preserved, LS6-1 |

## Appendix C: revision 6's spec text that revision 7 replaces, verbatim

Each passage as it stood at commit `153bc026d2` (revision 6, draft).

**§6 heading, preamble and §6.1:**

> ## 6. Answers during a step (LS6, revision 6, draft): exposure at acceptance, each answer decided at its own commit
>
> Revision 5's §6 ("the hold": no evidence-bearing answer accepted while a step runs) is kept verbatim in
> `docs/reviews/lessons-ls6.md`, beside the step-0 analysis that led to this revision. §6.2 is unchanged; §6.3 changes in its
> first paragraph only.
>
> ### 6.1 The rule
>
> Exposure accounting stays exactly as on main: a lesson display's reveal rows are written in the transaction that commits
> the display (§2.4), and the screen shows only committed rows (LS7's job state carries no text until it is done). **No
> answer is held while a step runs.** Every evidence-bearing answer, on every surface and host, is accepted as on main, and
> its exposure is decided where main already decides it, in the answer's own write transaction: `attempts.apply_attempt`
> runs `_apply_attempt_in_transaction` in one `BEGIN IMMEDIATE` transaction, and before `_persist_attempt_application` (the
> only live writer of `practice_attempts`) it forces `primed` from the reveal ledger (`auto_primed_draft`) and asks whether a
> generated delayed check's topic was shown since its commitment (`delayed_check_exposure.primed_if_exposed`), reading every
> reveal row committed before it. SQLite admits one writer at a time, so an answer's transaction and a display's are ordered
> on any thread and any process on the machine, and the later one reads the earlier. A display reads no attempt to account
> itself (its rows name every item on its learning objects whose key its text overlaps), so nothing on the step's side waits
> for, or reconciles with, an answer.
>
> | A lesson display commits | Could the learner have seen it when answering? | The answer is recorded |
> |---|---|---|
> | before Submit | only if they opened it | primed by it where it overlaps the answer's key (§6.4's cost when unopened); a cold check's answer so primed is refused before grading, as on main |
> | while the answer is graded | no | primed by it in the answer's transaction (conservative: §6.4; Q16) |
> | after the answer's commit | no | not primed by it; its rows count for the item's next decisions |
>
> **The ordering repair (Q15).** The ledger stamps rows to the second (`clock.utc_now_iso`), and its readers order a display
> against an attempt by stamp: the item's next submit counts rows stamped strictly after its last attempt
> (`serve_eligibility.submit_exposure`), while independence, the coldness receipt and an exam's bounded window read up to an
> attempt inclusively (`reveal_ledger.production_admissibility`, `coldness_receipt._evaluate`). A display committed in the
> same second just after an answer would be missed by the item's next submit (false cold credit) and counted against the
> answer itself (a cold verification lost). So **a lesson display never commits in the same second as an earlier answer on
> an item it accounts**: inside the display's transaction, before its rows are stamped, the writer reads whether an attempt
> on any item it would account (the items of the lesson's learning objects and the retained revisions, §9.3; the display's
> own linked attempt and the lesson's minted items excluded) carries the current second; if one does, the writer rolls back,
> waits outside the transaction for its clock's next second, and tries again. Every attempt committed before the display then
> carries an earlier stamp, so the strict and the inclusive readers agree with the commit order; an answer committed after
> the display in the same second reads it (it is committed) and is primed by it, which the inclusive readers agree with. The
> wait is under a second (the ledger's own precision, not a chosen value) and off the learner's path in LS7; no row's meaning
> changes and nothing is backdated: the stamp is still the commit's time. Ledgered, not repaired: the same-second case for
> other display surfaces (the tutor, hints, the Reader) against another process's answer, and lesson weight's strict reader
> (`serve_eligibility.shown_before_sql`) for a display below the priming threshold committed just before an unprimed answer;
> both pre-existing.
>
> - **What the learner sees:** nothing new while a step runs; every Submit, Next and Finish works as on main. Where an answer
>   counts as practice because of a lesson display the learner had not opened (§6.4), its feedback says so in §6.4's words,
>   never that the learner was shown it; the cold-check refusal before grading (`serve_eligibility._decide_submit`, *its
>   answer was shown (…)*) follows the same rule (§12).
> - **No taker.** No answer workflow takes the lesson lock: practice, Check once, cold and delayed checks, diagnostic probes,
>   placement answers, the Reader's inline check, pads (`pad.submit_block`), the workbench, the exam's Next and Finish,
>   teach-back, self-grade, an eliciting repair's answer, the CLI, the TUI and the phone host. A step's admission never waits
>   for an answer. Imports writing historical attempts and regrades are as on main.
> - **Why not hold them (revision 5).** A held answer sent after the step is judged against the step's displays anyway, so for
>   every item a display overlaps, the hold loses each cold answer that would have been given during the step, where this rule
>   loses only those whose grading spans the display's commit. The hold also refused every answer for 30 to 83 seconds per
>   step, and a lesson's Send while an answer was grading. Its one accounting gain, the same-second case for answers given
>   during a step, is the ordering repair's for every answer.

**§6.4 and §6.5:**

> ### 6.4 What it costs
>
> - **An answer given after a lesson display committed but before the learner opened it** (after a step, or while the answer
>   itself was being graded) is judged against the display's reveal rows, so on items the display's text overlaps it counts
>   primed (or the delayed check is withdrawn) although the display was unseen. Conservative in one direction only: an answer
>   is never counted cold after its answer was shown.
> - **AD counts a landed node's lesson opportunity** from its receipt even if the reply that landed it is never read (as
>   on main when the learner closes the window on a reply).
> - **Nothing waits for a step** but a second step (Q3) and a lesson display that meets the ordering repair (§6.1, under a
>   second, off the learner's path in LS7): answers, item writes (§9) and everything else stay usable.
>
> **Mitigation.** Today and every practice entry point (Today's practice start, Check once, the phone's queue) show, when
> a lesson has a reply the learner has not opened, *The teacher replied in your lesson on X. Read it first?* with *Read it*
> and *Practise anyway*. "Not opened" is derived from durable rows: the lesson's last accepted teacher turn is later than
> the end of its lesson screen's last foreground interval (`lesson_activity_intervals`). It is a hint, read by no evidence
> rule. If the learner practises anyway, the answer is recorded as usual; where it counts primed, the feedback says *Your
> lesson's last reply covered this answer, so it counts as practice*, never that the learner was shown it.
>
> **Why it is small, and what would make it large.** It touches only answers on items of the lesson's LOs whose answers
> a display overlaps, given in the window between the display's commit and the learner opening the lesson (or while the
> answer was being graded), by a learner who ignored the prompt. It becomes large if the learner habitually leaves lessons
> and practises the same topic before reading replies, or if replies restate keys broadly. **The counter** (a proxy: a
> foreground interval shows the lesson was opened, not read): the teacher report gains "answered before opening the reply":
> attempts whose priming or admissibility read found a `lesson:<id>` reveal row from a teacher turn with no later foreground
> interval of that lesson before the attempt, and among them those whose row is stamped after the attempt's grading began
> (its grading run's start: the answer was in flight when the display committed); and, separately, generated or cold checks
> withdrawn or recorded `exposed` on such a row before any attempt existed. By month. If they grow, LP is the remedy (or
> Q16's alternative for the in-flight part).
>
> ### 6.5 Lessons opened before these stages
>
> Nothing in LS6 has a tag, so no lesson is "below" it: every lesson on the vault is under §6.1's rule. Review 3's below-tag
> blocker (a lesson running in the background with acceptance-time reveals warming an answer by timing) is answered by §6.1:
> a display can prime an answer only if it committed before the answer did, it is never missed by a later answer on the same
> item (the ordering repair), and the timing dependence that remains is §6.4's conservative cost (a reply that finished
> unseen), which revision 5's hold also left once the step ended; LP remains its remedy. What still distinguishes old
> lessons is what already did: TE8a's per-lesson tag (partial receipts only for lessons opened at `mvp-0.87`). Background
> execution (LS7) requires LS5 and LS6 to have landed.

**§13.8:**

> ### 13.8 LS6: boundaries, the drain, and answers decided at their own commit (revision 6, draft)
>
> Scope: §6 (revision 6): boundary debts with the waiter and the admission drain; the vault-wide priority drain of due checks
> (in the synchronous `lesson.turn` too) with its three outcomes; the admission handshake; the screen job's skip; the ordering
> repair at a lesson display's commit (§6.1, Q15); the read-it-first prompt, §6.4's feedback line and the report's counters.
> No answer surface changes and none gains a lock, a refusal or a state. Persisted: **migration** (`lesson_boundary_debts`,
> `WORKFLOW`, the fixture). Tag: **none** (exposure, receipts and publication keep main's meanings; the ordering repair moves
> a display's commit by under a second, never a meaning). Invariants, each with the test kind that proves it:
>
> - **LS6-1** no answer waits for a step: with a step blocked mid-request in another process (the exclusive lock held), a
>   practice submission, an inline check submission, a pad block, an exam Next and Finish, a teach-back graded turn and its
>   grading, a self-grade freeze and final submission, and a phone submission each complete without acquiring the lesson
>   lock (subprocess, the phone host as a second process); and a step admission while an answer is being graded is admitted
>   at once, the answer committing beside the step (default). A regression pin of an absent gate, as LS5-5.
> - **LS6-2** each answer is decided at its own commit: a lesson display committed by another process while an answer is
>   being graded (the grader double blocked on an event) primes that answer where the display overlaps its key, and a cold
>   check's answer so primed leaves its task open to be withdrawn at its next serve (subprocess); a display committed after
>   the answer's commit, in a later second, does not prime it and does prime the item's next submit (default).
> - **LS6-3** the ordering repair: with an attempt on an item the display accounts committed in the display's second, the
>   display's rows carry a later second, the item's next submit counts them, and the earlier attempt's independence and final
>   coldness receipt do not (default, a controllable clock); an attempt linked to the display (a lesson check's feedback on
>   its own answer) and an attempt on an item the display does not account do not delay it (default). Seen failing with the
>   check removed.
> - **LS6-4** static: every live write of `practice_attempts` is reached only through `_apply_attempt_in_transaction`, with
>   the priming read (`auto_primed_draft`) and the delayed-check exposure read (`primed_if_exposed`) before the write in that
>   transaction; no answer door's call path acquires the lesson lock (over LS2's census graph).
> - **LS6-5** (revision 5's LS6-4) a boundary during a step writes a debt; the debt is drained once, by the waiter at the
>   step's release with no further request, or by a later admission in another process before its first write; with the
>   boundary paused between its failed shared attempt and its insert, a competing admission waits on the admission lock and
>   drains the debt before its first write; a debt survives a vault switch and a process death (subprocess).
> - **LS6-6** (revision 5's LS6-5) every due written generated check on the vault, of any lesson, is attempted once per
>   admission before the step's first write: passed ones are published, rejected ones recorded `exposed`, an unreadable one or
>   a failing file write leaves the check as it was and the admission continues; an unfinished one is left; a crash between
>   claim and file is repaired before the next turn (default).
> - **LS6-7** (revision 5's LS6-6, extended) the counters count an attempt after a lesson display and before the lesson was
>   opened, among them an attempt primed by a display stamped after its grading began, and a withdrawal on such a row
>   (default); the feedback of an answer primed by an unopened lesson display shows §6.4's line, never that the learner was
>   shown the answer (frontend + default).
>
> Withdrawn with the hold: revision 5's LS6-1 (each answer surface refused during a step), LS6-2 (an admission answering
> `lesson_busy` while an answer grades), LS6-3 (the step's own check answer passing by its token: nothing is held now) and
> LS6-7 (a refused request keeps its field); the census of answer writers becomes LS6-4's static check. Cost: §6.4. Review
> focus: the drain's ordering; the waiter; the ordering repair's item set and its retry; that no answer door gained a lesson
> lock or a refusal.

**status: review line:**

> Revision 6
> (2026-12-09, **a draft for review**) changes LS6 only, after LS6's step 0 (below).

**status line:**

> revision 6, a draft, for LS6.

**status: LS6 step 0 sentence:**

> is on branch `lessons/ls6` (record: `docs/reviews/lessons-ls6.md`); revision 6 is drafted from it and is not reviewed.

**revision 7 note anchor:**

> **Built from five reviews.**

**§2.3 row:**

> (review 2, blocker 4; revision 6: §6.1's ordering repair) |

**§2.4 sentence:**

> Revision 6 keeps "accepted" and gives answers in the gap: each answer is decided in its own transaction against the
> displays committed before it, which on main already holds across processes (§6.1).

**§4 item 5:**

> 5. **Answers decided at their own commit (LS6, revision 6).** Exposure stays at acceptance exactly as on main, and no
>    answer waits for a step: each is decided in its own write transaction against every display committed before it, and a
>    lesson display never commits in the same second as an earlier answer on an item it accounts (§6.1). A boundary that
>    meets a step becomes a durable debt drained before any later step's first write; every exclusive admission first
>    screens and publishes the vault's due generated checks.

**§6.3 first paragraph:**

> it; an answer to it is decided at its own commit against the displays committed before it (§6.1), and a display made
> before its publication cannot have shown it as a published question.

**§6.3 'revision 6' tag:**

> Answers are not held (§6.1, revision 6), and neither

**§7.2 row:**

> | Answer workflows (§6.1, revision 6) | **not takers**: each answer is decided in its own transaction; a step's admission never waits for one | — |

**§7.2 census:**

> answer writers are not in it from revision 6 (§6.1), whose static check is that every live attempt
> write goes through `_apply_attempt_in_transaction` and no answer door acquires the lesson lock (LS6-4).

**§12 answer surfaces:**

> **Answer surfaces** (revision 6): no held state; the §6.4 line where an unopened lesson
> display primed an answer, and the cold-check refusal's words likewise never say the learner was shown it.

**§14 row:**

> | LS6 boundaries, the drain, answers decided at their commit (revision 6) | LS2 | **yes** (`lesson_boundary_debts`) | no |

**§14 LS7 row:**

> | LS7 background execution (with minimum desktop wiring) | LS1, LS3, LS4, LS5, LS6 | no | no |

**§14 paragraph:**

> gap for items written before a display, by any thread or process; LS6 makes boundaries and publication safe beside a
> running step, pins that every answer is decided at its own commit, and repairs the same-second order). LS6's

**§15:**

> **No stage up to LS9 changes persisted meaning, so none takes an algorithm tag.** LS5 keeps the inventory an unchanged
> rule reads current at each display; LS6 refuses nothing and moves when owed work runs, and its ordering repair moves a
> lesson display's commit by under a second, while exposure, receipts and publication keep main's meanings.

**§15 tables:**

> LS3's and LS6's tables and LS4's receipt keys are workflow and audit state no rule reads.

**§15 LP:**

> added. Only LP, if ever built, would take a tag.

**Q1:**

> 1. **Answers during a step** (restated in revision 6): accepted and decided at their own commit against every display
>    committed before it, or refused with the control disabled until the step ends (revision 5)? *Recommended: accepted.*
>    Cost: an answer whose grading spans a lesson display's commit, on an item that display overlaps, counts as practice
>    (counted, §6.4). Refusing costs every answer for 30 to 83 seconds per step and a lesson's Send while an answer grades,
>    and the displays prime the resent answers anyway (`docs/reviews/lessons-ls6.md` §2).

**Q4:**

> (Revision 6: the counter also counts answers primed by a display committed while
>    they were being graded.)

**Q15-16:**

> 15. **The ordering repair** (revision 6): a lesson display never commits in the same second as an earlier answer on an item
>     it accounts (it waits for its clock's next second, outside its transaction), or ledger the same-second case?
>     *Recommended: build it.* Cost: one read per lesson display and a rare wait under a second, off the learner's path in
>     LS7. Without it, such a pair gives the item's next answer false cold credit and the earlier answer a lost cold
>     verification.
> 16. **An answer whose grading spans a lesson display's commit** (revision 6): keep main's rule (the answer's transaction
>     reads every display committed before it, so such a display primes it), or decide priming as of Submit? *Recommended:
>     keep*, and count it (§6.4). Deciding as of Submit needs a recorded submit instant, changes persisted meaning (an
>     algorithm tag, the playbook) and meets the same second-precision question at Submit; worth it only if the counter shows
>     the in-flight part matters.

**§18 R2 B4:**

> | R2 B4: unseen background replies change evidence; one admission rule | §6.1 (revision 6): one rule for every workflow and host, each answer decided in its own transaction against every display committed before it, the same-second order repaired (Q15); §6.4 cost stated, mitigated, counted. (Revision 5 held every answer during a step; `docs/reviews/lessons-ls6.md`) |

**§18 LS6 step 0 row:**

> | §6.1 revision 6: no hold, the ordering repair, LS6-1 to LS6-4; §6.2 to §6.4 kept; Q1, Q15, Q16 |

**§19:**

> **From the reviews, not re-read by me:**

## Appendix D: revision 7's spec text that revision 8 replaces, verbatim

Each passage as it stood at commit `0dac4991f3` (revision 7, draft).

**§6 heading, preamble, §6.1, §6.1A, §6.1B:**

> ## 6. Answers during a step (LS6, revision 7, draft): no vault-wide hold; two options for the owner
>
> Revision 5's §6 (the hold) and revision 6's (each answer decided at its own commit, with a sleep-based ordering repair)
> are kept verbatim in `docs/reviews/lessons-ls6.md`, beside the analysis and the design review that led here. Revision 6's
> review agreed that the vault-wide hold goes and found two faults in what replaced it: a cold answer whose grading spans a
> display's commit is **refused** at application (no attempt is written; the grade it paid for is kept but cannot be used),
> not recorded as primed; and the ordering repair cannot be a retry inside the reveal writer. Revision 7 states what stands
> under either choice (§6.1) and two complete options (§6.1A, §6.1B) for the owner (Q16). §6.2 and §6.3 are unchanged.
>
> ### 6.1 What stands under either option
>
> - **No vault-wide hold.** No answer workflow outside a lesson takes the lesson lock (the census below). A step's admission
>   never waits for an answer. Ordinary contention (SQLite's writer, the completion lock, the vault mutation lock) is
>   untouched and can still make a request wait, as on main.
> - **A lesson's own answers stay lesson mutations.** `lesson.turn`'s `answer_check`, `answer_probe` and
>   `answer_prediction`, from any window, take the exclusive lock and pass LS3's stale-reference and idempotency checks, as
>   built.
> - **Accounting at publication.** Newly published lesson content has its required accounting committed no later than its
>   publication: an accepted turn and a built figure always; grader feedback and a probe's first serve for lessons opened at
>   the open-lessons tag (`OPEN_LESSONS_ALGORITHM_VERSION`, `mvp-0.87`). Redisplays (the feed, a look-back, a recovered view
>   of committed rows, a served probe shown again with its pinned question) account nothing. LS7's job state carries no
>   result text before its publication commits (an LS7 invariant).
> - **Old lessons, per lesson.** A lesson opened below the open-lessons tag keeps main's behaviour: its grader feedback and
>   first serves are not accounted (`service._display_account` returns None) and it writes no partial receipts. Neither
>   option changes that.
> - **Boundary debts** (§6.2), **the drain** (§6.3), the screen job's skip, the read-it-first prompt (§6.4).
> - **The eliciting repair's answer** (`diagnosis/causal_attribution.py` `record_eliciting_response`, model-free) reads its
>   independence and inserts its report in one transaction, so its stamped independence is decided at one instant.
> - **Honest counters.** A `cold_submission_outcomes` table (role `RECEIPT`, append-only, read only by the teacher report):
>   one row per cold-task submission at the point its outcome is decided, including outcomes that write no attempt:
>   submission id, task id, item, outcome (`cold`, `refused_before_grading`, `exposed_during_grading`, `refused_other`,
>   and under Option B `display_after_submit` for a display that committed after Submit and before application), the
>   reveal row ids that decided it, its grading run, recorded_at. The denominator is every cold-task submission that reached
>   a grading door.
>
> **The evidence-door census.** Every door that creates or changes evidence, where its exposure is decided today, and what
> each option does. A test (LS6-3) fails on an unclassified door.
>
> | Door | Evidence | Exposure decided today | Option A | Option B |
> |---|---|---|---|---|
> | Practice, Check once, cold and delayed checks, the inline check, pads, the workbench, the phone host, the TUI, the CLI, diagnostic probes, placement | a new attempt, through `_apply_attempt_in_transaction` (the only new-attempt insertion path) | before grading (`_resolve_attempt_target`: `auto_primed_draft`, `submit_decision`), and again inside the application transaction (`auto_primed_draft`, `primed_if_exposed`, and `compute_attempt_application` → `_resolve_attempt_target` → `submit_decision`, which can refuse); a draft already primed stays primed; verdict knowledge is frozen at the door's `stamp_watermark`; a failed ledger read admits | application-time, with the late-exposure disposition (§6.1A) | as of Submit (§6.1B) |
> | Exam Next | an immutable saved answer and its asynchronous grade | nothing | nothing | records the answer's cutoff |
> | Exam Finish | one attempt per answer, each in its own transaction (no single Finish instant) | window bounded at each answer's own application instant | that rule, with the disposition | each answer's Next cutoff |
> | Teach-back grading (pad teach-back included) | one attempt for the transcript | at application | that, with the disposition | the cutoff of the turn that closes the transcript |
> | Self-grade | the freeze fixes the trace and its own-disclosure exemption; the final submission is the attempt | at the final application | that, with the disposition | the freeze's cutoff |
> | A lesson's check and probe answers | attempts inside the step (lesson mutations); probe independence read in the step's transaction | at application, inside the step | unchanged (the step's own displays are excluded or linked) | the step's acceptance of the answer |
> | Eliciting repair answer | a causal report with stamped independence | read, then insert, no common transaction (today) | one transaction (above) | one transaction; its instant is its cutoff |
> | Regrades, adjudications, replay, rebuild | existing evidence | keep their historical priming and knowledge | unchanged | unchanged (they read recorded cutoffs) |
> | Imports and exam seeding, sims, measurement corrections, self-report | historical attempts | bounded windows at their own instants | unchanged | unchanged (no cutoff: time rules) |
>
> ### 6.1A Option A: application-time exposure kept; an accepted answer never thrown away; the same-second order repaired at publication
>
> **A1. The late-exposure disposition.** Today a cold-task answer that passed the door's decision before grading and was
> graded can be refused at application when a display committed during its grading: `compute_attempt_application` →
> `_resolve_attempt_target` → `submit_decision` returns `COLD_CHECK_PRIMED`, the transaction writes nothing, the
> agent-fallback door then tries a self-grade, which is refused the same way, and the learner gets `validation_error`
> (*a cold retry must be unassisted and unprimed: its answer was shown (…)*). The grade stays a retained paid result that
> only a resend of the same submission could restore, and the cold guard refuses that resend until a serve has withdrawn the
> task. Option A replaces that ending:
>
> - **Detection by row identity, never by time.** The door's decision before grading records on the draft the ids of every
>   reveal row its read saw (`AttemptDraft.seen_reveal_ids`, in memory, beside `reveal_watermark`). At application, a
>   refusal is a **late exposure** when the rows it counts include rows outside that set and the seen rows alone would not
>   have refused it; `_resolve_attempt_target` then raises `ExposedDuringGrading` (a subclass of `AttemptValidationError`)
>   carrying the decision and the late row ids. Every other refusal is unchanged.
> - **The disposition (A-ii, the recommended form).** One helper (`attempts/late_exposure.py`), called by every grading door
>   (`_complete_attempt_with_agent_fallback`, `complete_attempt_with_ai_required`, the deterministic and self-graded doors,
>   teach-back's grading, the exam's Finish loop), catches it **before** any self-grade fallback and, in one new
>   transaction: (1) withdraws the item's due cold tasks with the disposition the item's next serve would write for standing
>   exposure (`COLD_CHECK_ANSWER_SHOWN`, as `serve_eligibility._decide_cold_check` withdraws), naming the late rows; (2)
>   applies the same answer with the grade already paid for (the kept result: no second request) through the unchanged
>   `apply_attempt`. With no cold task active, the unchanged decision admits it as ordinary practice, primed. The attempt's
>   debug payload records `exposed_during_grading` with the late row ids (no rule reads it), and `cold_submission_outcomes`
>   records the outcome.
> - **What the learner sees:** the grade and feedback as usual, with *Recorded as practice: your lesson covered this answer
>   while it was being checked, so it doesn't count as your check on your own.* Never "you were shown".
> - **Persisted meaning: Option A is not tag-free by default.** (A-i) Changing `_decide_submit` itself, so that such a
>   refusal becomes an admitted practice answer, changes admissibility semantics, which the playbook puts under a tag; the
>   precedent is Reader CA2's conversion of a help-taken cold answer from refused to practice, which took `mvp-0.35`. Its row
>   would be `Link(tag, idempotent_projection)`: only new answers behave differently, and replay applies recorded attempts.
>   (A-ii) The composite above writes only rows the current rules write for a sequence the learner can already perform (the
>   refusal, the item served again so that the task is withdrawn, the same submission sent again with its kept grade
>   restored), so every row keeps its meaning, as in the playbook's KX4 exception ("the same accept path, eligibility checks
>   and serving rules as one the learner accepts with a tap"). It still changes what one Submit records, so it is tag-free
>   only by an owner decision recorded in the playbook (Q17); otherwise A-i's tag applies.
> - **Unchanged:** a refusal before grading (a display committed before Submit; §6.4's cost).
>
> **A2. The same-second order, at an outermost publication boundary.** The ledger stamps to the second; the next submit
> counts rows stamped strictly after the last attempt, while independence, the coldness receipt and an exam's bounded window
> read up to an attempt inclusively. A lesson display committed in the same second just after an attempt is missed by the
> next submit (false cold credit) and counted against the attempt (a cold verification lost).
>
> - **The collision domain, from the readers.** The next submit is item-local; independence, delayed-check exposure and the
>   coldness receipt read across the learning object (the receipt also a task's context learning object); minted and
>   historical items are outside the step's inventory. The domain is therefore **every attempt committed in the display's
>   second, vault-wide**: it covers every reader without a per-reader proof, and attempts are seconds apart in practice. A
>   narrower domain needs that proof and is not proposed.
> - **The boundary.** Each lesson display caller has one outermost publication transaction, the one that commits the
>   display and its reveal rows: `_call_teacher`'s accepted turn, `_visual`, `_answer_check`'s check-result transaction,
>   `probes.record_answer` (the answer, the probe's own attempt, the feedback, the result), `probes.serve`'s first serve, and
>   `finish_recorded` and `recover` (views and recovery). That transaction runs on one clock instant (frozen, as
>   `apply_attempt` freezes its own), and its **first statement**, before any write and before any in-memory journal append,
>   asks whether any attempt carries that instant's second. The operation's own attempt (a probe's, a lesson check's) is
>   applied later in the same transaction, so the check never meets it; how its own feedback is read against it stays main's
>   rule. Reveal rows written inside a transaction that another caller opened with writes already in it are a defect (static
>   test).
> - **On a conflict:** roll back (nothing has been written or appended), wait outside the transaction until the clock's next
>   second (the time to that second, from the clock; no chosen value), and retry **the publication only**, reusing LS4's
>   captured teacher result (its checkpoint is discarded only inside the publication transaction), a built figure (stored
>   before publication), the kept grade (`retained` until published there), the probe's identity claim (granted before; not
>   claimed again), and the boundary's inventory view and guard verdicts (not refreshed: the wait falls inside §9.8's
>   refresh-to-commit residual). Journal-derived memory is re-derived from the journal on a retry if anything was appended
>   (a guard; the first-statement rule makes it a no-op).
> - **Total latency.** Each wait is under a second; their number is not bounded. Retries continue while the step's own
>   deadline (`slow_notice_after`, §16) allows; past it the step ends `publication_deferred`: the result stays captured,
>   nothing is resent, and *Continue*, or the next writing view, publishes it without a model request. While a step retries,
>   other lesson actions answer `lesson_busy`, boundary debts wait for the waiter, and the next admission's drain waits.
> - **Synchronous views never wait.** A writing `lesson.view` that meets a conflict returns the read-only view (§7.4); its
>   owed publication stays owed.
> - **Not repaired:** non-lesson displays (the tutor, hints, the Reader) against another process's answer; lesson weight's
>   strict reader (`shown_before_sql`) for a display below the priming threshold just before an unprimed answer; history.
>
> **A3. What Option A costs in cold checks, and where.** Every cold answer whose grading spans the commit of a lesson display
> that primes its item becomes practice (kept, with its grade; lost as a cold check). In LS7 this is the case the stage
> creates: the learner practises the lesson's topic while its teacher writes, and each step commits at least one display
> every 30 to 83 seconds; the share of such cold answers lost is roughly the grading time over the interval between such
> displays. Not measured; `cold_submission_outcomes` measures it. Plus §6.4's before-Submit cost.
>
> ### 6.1B Option B: exposure as of Submit, ordered by a transaction-assigned sequence (one algorithm tag)
>
> **B1. The rule.** An answer's exposure is what had been committed when the learner sent it. Each evidence-bearing answer
> records a **cutoff** at its Submit: the value of the evidence sequence then. Its priming, its cold-task decision at
> application, its delayed-check exposure, and every later reader asking "was it shown before this answer" read reveal rows
> with sequence at or below that cutoff (and, for windows that open at the previous answer, above the previous answer's
> cutoff). A display committed during grading can neither prime nor refuse the answer; it counts for the item's next one.
> The verdict watermark is already stamped at the door (`reveal_decisions.stamp_watermark`, `reveal_watermarks`), so display
> knowledge and verdict knowledge are then fixed at the same moment. Ordering comes from the sequence, never from
> second-precision stamps, so nothing sleeps and no publication is retried.
>
> **B2. What is stored (a migration: yes).**
>
> | Object | Kind | Written by |
> |---|---|---|
> | `evidence_sequence` (one row, `value INTEGER NOT NULL`) | new table, role `WORKFLOW` (never cleared, never replayed) | incremented inside each transaction that inserts a reveal row or a reveal judgment input (`UPDATE … SET value = value + 1 RETURNING value`); under `BEGIN IMMEDIATE` its values follow commit order, and a rolled-back transaction leaves no row carrying its value |
> | `reveal_events.seq INTEGER` (NULL for rows before the tag), with a unique partial index | new column | the store's one insert (`insert_reveal_event`), for every surface |
> | `reveal_judgment_inputs.display_seq INTEGER` | new column | the display that records its judgment input, so a verdict that finds a reveal in a display that wrote no row is ordered too |
> | `attempt_exposure_cutoffs` (`attempt_id` primary key, `cutoff INTEGER NOT NULL`, `source` in `submit`, `exam_next`, `teach_back_final`, `self_grade_freeze`, `resend`, `lesson_step`, `recorded_at`) | new table, role `RAW_LEDGER`, append-only triggers | the attempt's application transaction, beside `record_attempt_knowledge` |
> | `exam_answers.display_cutoff INTEGER` | new column | the exam's Next |
> | `cold_submission_outcomes` | §6.1 (both options) | each decision point |
>
> Each step follows the repository's migration procedure (table roles, the migration-head fixture upgraded in place, earlier
> migrations' added-object sets, the database references regenerated).
>
> **B3. Where each answer gets its Submit instant.**
>
> - **Practice doors** (desktop, phone host, TUI, CLI, inline check, pads, workbench, diagnostic probes, placement): the
>   door's first decision, before grading (`_resolve_attempt_target`, beside `stamp_watermark`), reads the sequence onto the
>   draft (`AttemptDraft.display_cutoff`). The phone host reads the shared table in its own process. A misecho's ask-again
>   keeps the draft's cutoff.
> - **A resend of the same submission** (a lost response, a restored paid grade): its own door read, a later cutoff
>   (conservative); the first cutoff is not persisted before the attempt exists (Q19).
> - **Exam:** each Next records its cutoff on `exam_answers`; Finish applies each answer with its Next cutoff for exposure and
>   its own application instant for scheduling (the forgetting clocks still start at Finish, as today).
> - **Teach-back:** the request that closes the transcript for grading.
> - **Self-grade:** the freeze's cutoff, recorded in the frozen-trace checkpoint's payload and used by the final submission;
>   a draft without one uses the final submission's door read.
> - **A lesson's check and probe answers:** the step's acceptance of the answer, before grading.
> - **The eliciting repair answer:** its one transaction (§6.1).
> - **Historical writers** (seeding, sims, measurement corrections, self-report): no cutoff; today's time rules.
>
> **B4. Readers that change.** The build's step 0 classifies every reader of `reveal_events` and `reveal_verdicts` (about 30
> modules) as **attempt-relative** (switches to cutoffs and sequence) or **time-coverage** (unchanged), and a static test
> keeps the classification. Known attempt-relative readers:
>
> - `serve_eligibility`: `gather` carries the last attempt's cutoff; `submit_exposure`, `answer_shown_where` and
>   `total_shown` count a sequenced row when `seq > previous cutoff AND seq <= cutoff`; an unsequenced row by today's time
>   rule; a previous attempt without a cutoff precedes every sequenced row. Routine-display coverage stays time-based. The
>   cold guard at application reads the same window, so a display after Submit cannot refuse.
> - `reveal_ledger.production_admissibility`: a production with a cutoff reads sequenced rows at or below it, `since` as the
>   previous production's cutoff where one is given.
> - `coldness_receipt._evaluate` and `_scan_exposures`: for sequenced rows, the interval runs from the source attempt's cutoff
>   to the cold attempt's.
> - `serve_eligibility.shown_before_sql` (lesson weight): `r.seq <= cutoff(a)` for sequenced rows.
> - `delayed_check_exposure.answer_exposure` and `topic_exposure` for a live answer: up to its cutoff (the serving doors keep
>   "now").
> - `attempts.reveal_total_for_submission` and `tutor_qa.hint_equivalents_for_submission` (the same window); AD's material
>   and history readers, plan records, recognition, the contamination report: classified in step 0.
> - Not changed: `serve_eligibility.cold_task_holds` (a reveal after a task's creation; tasks carry no sequence).
>
> **B5. The tag.** One new `algorithm_version` (exposure at Submit) under `docs/algorithm-change-playbook.md`: one constant,
> `Link(tag, idempotent_projection)` in `ops/upgrades.py` (only new answers behave differently: rows before the tag carry no
> sequence and attempts before it no cutoff, every reader keeps today's rule for them, so a rebuild reproduces history; new
> rows' sequences and new attempts' cutoffs are raw and replay reads them), its `EXPECTED_ACTIVATIONS` row. Below the tag
> nothing writes a sequence or a cutoff. Goldens: `tests/goldens/effective_defaults.toml` (the tag's line). Identity pins:
> none expected (no registered pin dumps `AttemptDraft`, `EligibilityInputs` or reveal rows; RA1 hashes the reveal
> judgment's input, so `display_seq` stays out of `input_hash`); the build confirms with `tests/test_identity_pins.py`.
>
> **B6. What the learner sees:** nothing new. A cold answer sent before a display stays cold; the late refusal disappears.
>
> **B7. What Option B does not fix:** a display committed before Submit but never opened (§6.4's cost, unchanged); §9.8's
> residual; rows and attempts from before the tag (their same-second cases stay as on main); routine-display coverage
> (time-based by design); `cold_task_holds` (time-based); the moment between the learner's press and the door's read
> (milliseconds, conservative); a resend's later cutoff (conservative); an eliciting answer decided at its own instant.
>
> **B8. What Option B costs in cold checks:** nothing from a display that commits during grading; §6.4's before-Submit cost
> only.

**§6.4 and §6.5:**

> ### 6.4 What it costs
>
> - **An answer sent after a lesson display committed but before the learner opened it** is judged against the display's
>   reveal rows, so on items the display's text overlaps it counts primed (a cold check's answer is refused before grading,
>   or a delayed check is withdrawn) although the display was unseen. Conservative in one direction only. Under both
>   options.
> - **An answer whose grading spans a display's commit:** under Option A it is recorded as practice (kept, with its grade;
>   the cold check lost); under Option B it is decided as of its Submit and the display counts for the next answer. The
>   learner could not have ignored a prompt here: none existed when they sent it.
> - **AD counts a landed node's lesson opportunity** from its receipt even if the reply that landed it is never read (as
>   on main when the learner closes the window on a reply).
> - **Waiting.** No answer waits for a step. Under Option A a step can wait in whole seconds while attempts keep committing
>   (bounded by the step's own deadline, then `publication_deferred`), and other lesson actions meet `lesson_busy`
>   meanwhile; under Option B nothing waits.
>
> **Mitigation.** Today and every practice entry point (Today's practice start, Check once, the phone's queue) show, when
> a lesson has a reply the learner has not opened, *The teacher replied in your lesson on X. Read it first?* with *Read it*
> and *Practise anyway*. "Not opened" is derived from durable rows: the lesson's last accepted teacher turn is later than
> the end of its lesson screen's last foreground interval (`lesson_activity_intervals`). It is a hint, read by no evidence
> rule. If the learner practises anyway, the answer is recorded as usual; where it counts primed, the feedback says *Your
> lesson's last reply covered this answer, so it counts as practice*, never that the learner was shown it.
>
> **The counters** (both options). From `cold_submission_outcomes` (§6.1): per month, cold-task submissions that reached a
> grading door (the denominator), and among them those refused before grading on a lesson row, those recorded
> `exposed_during_grading` (Option A) and those with a `display_after_submit` (Option B: what Option A would have lost), each
> with the lesson rows named. Beside them, from the ledgers: attempts primed by a `lesson:<id>` row of a teacher turn with no
> later foreground interval of that lesson before the attempt (a proxy: a foreground interval shows the lesson was opened,
> not read), and generated or cold checks withdrawn or recorded `exposed` on such a row before any attempt existed. If they
> grow, LP is the remedy for the before-Submit part.
>
> ### 6.5 Lessons opened before these stages
>
> Neither option changes a lesson's own accounting tag. A lesson opened at the open-lessons tag (`mvp-0.87`) accounts every
> newly published display (§6.1) and writes partial receipts; a lesson opened below it accounts accepted turns and figures
> only and writes no partial receipts, as on main. Under Option B the sequence and the cutoffs are vault-wide from the
> exposure tag on, whatever tag a lesson was opened at: a reveal row written by an old lesson after the tag carries a
> sequence like any other. Background execution (LS7) requires LS5 and LS6 (both its parts, §14) to have landed.

**§13.8:**

> ### 13.8 LS6: boundaries, the drain, and answers during a step (revision 7, draft; two parts)
>
> LS6 lands in two parts. **LS6a** (both options): §6.1's common pieces, §6.2, §6.3, the screen job's skip, the counters
> table and §6.4's prompt and words. **LS6b**: the option the owner chooses (§6.1A or §6.1B). Persisted: **migration** for
> LS6a (`lesson_boundary_debts`, `WORKFLOW`; `cold_submission_outcomes`, `RECEIPT`; the fixture); Option B adds its own
> (§6.1B, B2). Tag: none for LS6a; Option B one (`idempotent_projection`); Option A one unless the owner records A-ii's
> exception (Q17). Invariants, each with the test kind that proves it:
>
> **LS6a (both options)**
>
> - **LS6-1** no lesson hold on answers: with a step blocked mid-request in another process (the exclusive lesson lock
>   held), a practice submission, an inline check submission, a pad block, a workbench submission, an exam Next and Finish,
>   a teach-back graded turn and its grading, a self-grade freeze and final submission, a TUI and a CLI attempt, an eliciting
>   repair answer and a phone submission each complete without acquiring the lesson lock (subprocess, the phone host as a
>   second process); a step admission while an answer is being graded is admitted at once (default). It asserts the absence
>   of the lesson lock only: ordinary SQLite contention, the completion lock and the vault lock may still make a request
>   wait.
> - **LS6-2** a lesson's own answers stay lesson mutations: a second window's `answer_check` or `answer_probe` while a step
>   runs answers `lesson_busy`, and a stale one is `returned` as LS3 built (default; a regression pin).
> - **LS6-3** the evidence-door census: every new-attempt insertion goes through `_apply_attempt_in_transaction` with its
>   exposure reads before the write; every door of §6.1's census table is classified, and an unclassified door fails
>   (static).
> - **LS6-4** the eliciting repair answer reads its independence and inserts its report in one transaction (default).
> - **LS6-5** (revision 5's LS6-4) a boundary during a step writes a debt; the debt is drained once, by the waiter at the
>   step's release with no further request, or by a later admission in another process before its first write; with the
>   boundary paused between its failed shared attempt and its insert, a competing admission waits on the admission lock and
>   drains the debt before its first write; a debt survives a vault switch and a process death; and, under Option A, a debt
>   recorded while a step retries a publication is drained at that step's release, including one that ends
>   `publication_deferred` (subprocess).
> - **LS6-6** (revision 5's LS6-5) every due written generated check on the vault, of any lesson, is attempted once per
>   admission before the step's first write: passed ones are published, rejected ones recorded `exposed`, an unreadable one
>   or a failing file write leaves the check as it was and the admission continues; an unfinished one is left; a crash
>   between claim and file is repaired before the next turn; a serve just before a display reserves no coldness (the answer
>   is decided by the option's rule) (default).
> - **LS6-7** the counters: a `cold_submission_outcomes` row at every decision point, refusals that write no attempt
>   included, with the denominator; the report's monthly figures; §6.4's feedback line, never "shown" (default + frontend).
> - **LS6-8** old lessons: a lesson opened below the open-lessons tag accounts accepted turns and figures, not feedback or
>   first serves, and writes no partial receipt (default; a regression pin).
>
> **LS6b, Option A**
>
> - **LS6-A1** the late-exposure disposition: a display committed by another process while a cold answer is graded leaves the
>   answer recorded as practice, primed, with the grade it paid for (one model request in all), the task withdrawn
>   `COLD_CHECK_ANSWER_SHOWN` naming the late rows, the outcome row written, and the learner's words (subprocess; frontend
>   for the words); a display committed before Submit is still refused before grading (default); rows the door's read saw,
>   even in the same second, are not late (default); no self-grade fallback runs for it (default); the exam's Finish loop and
>   teach-back's grading take the same disposition (default).
> - **LS6-A2** the ordering repair: with an attempt committed in the display's second, the display commits in a later second;
>   the next submit counts it; the earlier attempt's independence and final coldness receipt do not (default, a controllable
>   clock); an attempt on a sibling item of the learning object, and one on a minted or historical item, delay it too
>   (default); the operation's own attempt (a probe answer, a lesson check) never delays it and never loops (default); a
>   conflict leaves the database and the lesson's journal memory unchanged, and the retry reuses the captured result, the
>   built figure, the identity claim and the kept grade with no second model request (default, fault injection); repeated
>   conflicts past the step's deadline end `publication_deferred`, and *Continue* publishes without a model request (default);
>   a writing view meeting a conflict returns the read-only view and the publication stays owed (default); a crash between
>   the rollback and the retry is repaired by recovery, once (subprocess); the check is the first statement of each
>   publication transaction (static).
>
> **LS6b, Option B**
>
> - **LS6-B1** exposure as of Submit: a display committed by another process while an answer is graded neither primes nor
>   refuses it; its cold task is consumed cold; the display primes the item's next submit (subprocess).
> - **LS6-B2** sequence ordering: an attempt and a display stamped in one second are ordered by sequence in every changed
>   reader (default, a frozen clock).
> - **LS6-B3** legacy: rows without a sequence and attempts without a cutoff read exactly as before; a same-version rebuild of
>   the golden fixture reproduces the projection (default).
> - **LS6-B4** Submit instants: an exam answer saved before a display and finished after it is not primed by it; teach-back's
>   closing turn, the self-grade freeze and a resend give their cutoffs as §6.1B (B3) says (default); the phone host's
>   cutoff is read from the shared table (subprocess).
> - **LS6-B5** the sequence follows commit order across two processes, and a rolled-back display leaves no row carrying its
>   value (subprocess).
> - **LS6-B6** the upgrade: the tag's row in `EXPECTED_ACTIVATIONS`, an idempotent re-run, and nothing below the tag writes a
>   sequence or a cutoff (default, `tests/test_upgrades.py`).
> - **LS6-B7** the reader census: every reader of `reveal_events` and `reveal_verdicts` is classified attempt-relative (reads
>   cutoffs) or time-coverage (static).
>
> Withdrawn: revision 5's LS6-1 (each answer surface refused during a step), LS6-2 (an admission answering `lesson_busy`
> while an answer grades), LS6-3 (the step's own check passing by its token) and LS6-7 (a refused request keeps its field);
> revision 6's LS6-2 ("recorded as primed", which the code does not do) and LS6-3 (a retry inside the reveal writer). Cost:
> §6.4. Review focus: under A, every publication boundary and the disposition at every door; under B, the reader census and
> every Submit instant; under both, debt and drain progress.

**review status:**

> revision 7
> (2026-12-09, **a draft for the owner's choice and review**) answers that review with two options for LS6.

**status line:**

> revision 7, a draft with two options, for LS6.

**status LS6 step0:**

> revision 7 is drafted from that review and is not reviewed.

**rev8 note:**

> **Built from five reviews.**

**§14 rows:**

> | LS6a boundaries, the drain, the census, the counters (revision 7) | LS2 | **yes** (`lesson_boundary_debts`, `cold_submission_outcomes`) | no |
> | LS6b answers during a step: Option A or Option B (revision 7, Q16) | LS6a | A: no; B: **yes** (§6.1B, B2) | A: yes unless Q17 records the exception; B: **yes** (`idempotent_projection`) |
> | LS7 background execution (with minimum desktop wiring) | LS1, LS3, LS4, LS5, LS6a, LS6b | no | no |

**§15:**

> **Up to LS9 only LS6b may change persisted meaning** (revision 7).

**§15 tables:**

> LS3's and LS6a's tables and LS4's receipt keys are workflow and audit state no rule reads.

**§17 Q15 to Q22:**

> 15. **Option A only: the ordering repair** (restated in revision 7): at each display's outermost publication transaction,
>     a first-statement check for any attempt in that second, a rollback and a wait for the clock's next second, retries of
>     the publication only, `publication_deferred` past the step's deadline, and writing views that never wait? *Recommended,
>     if A is chosen: build it as §6.1A (A2) says.* Cost: whole-second waits under the lesson lock while attempts keep
>     committing, and a deferred publication's *Continue*. Without it: a same-second pair gives the item's next answer false
>     cold credit and the earlier answer a lost cold verification.
> 16. **Option A or Option B** (revision 7): keep application-time exposure and record an answer whose grading spans a
>     display's commit as practice, with its grade (A, §6.1A); or decide exposure as of Submit, ordered by a sequence (B,
>     §6.1B)? *Recommended: B.* A costs every such cold answer as a cold check (frequent in LS7, where the learner practises
>     the lesson's topic while its teacher writes) and adds whole-second waits under the lesson lock; B costs a migration, one
>     tag (`idempotent_projection`) and a reader census, and loses no cold answer to a display it could not have seen.
> 17. **Option A only: its tag.** Record A-ii (the composite of existing rules) as a no-tag exception in the playbook, as KX4
>     was, or mint a tag (A-i, as Reader CA2 did)? *Recommended, if A is chosen: the exception*; every row it writes keeps
>     its meaning.
> 18. **Option B only: an exam answer's exposure at its Next**, not at Finish? *Recommended: Next.* The answer cannot change
>     after Next; Finish keeps scheduling time.
> 19. **Option B only: a resend's cutoff** is its own (later) door read rather than a persisted first cutoff? *Recommended:
>     the later read* (conservative; persisting the first would need it in the paid-result row).
> 20. **Both: `cold_submission_outcomes`** (one row per cold-task submission at its decision, refusals included)?
>     *Recommended: yes*; without it the loss that writes no attempt cannot be counted.
> 21. **Both: the eliciting repair answer decided in one transaction** with its insert? *Recommended: yes*; model-free, one
>     request.
> 22. **Both: LS6 in two parts, LS7 after both** (§14)? *Recommended: yes.*

**§18 rev7 review row anchor:**

> | Pre-existing: restored words; empty saved fields;

**§19:**

> **From the reviews, not re-read by me:**

## Appendix E: revision 8's spec text that revision 9 replaces, verbatim (Option A included)

Each passage as it stood at `c2af235499` (revision 8 for LS6, draft; LS6a landed). Option A (§6.1A) is the owner's
dropped option, kept here whole so it can be recovered.

**Status line:**

> **Status:** revision 5 (revision 4 for everything but LS5); revision 8, a draft, for LS6 (LS6a built on branch
> `lessons/ls6`, not landed, record `docs/reviews/lessons-ls6.md` "LS6a: built" and its review and fix round: migration
> 284, no tag, no eligibility decision changed, the exam-Finish defect pinned and ledgered as UX-186 for Q23, two review
> and fix rounds; **not complete**: the read-it-first prompt, the primed-practice line and §6.4's two attribution counters
> (attempts primed by an unopened lesson reply; checks ended on one) are a named follow-up needing their own design, with
> the second review's requirements in the record; LS6b awaiting the owner's choice).

**§6 heading and preamble:**

> ## 6. Answers during a step (LS6, revision 8, draft): LS6a now; LS6b chosen between two options
>
> Revision 5's §6 (the hold), revision 6's (each answer decided at its own commit) and revision 7's (two options) are kept
> verbatim in `docs/reviews/lessons-ls6.md`. Two design reviews followed. The second (2026-12-09) found LS6a sound in
> direction but not buildable alone (no measurement protocol, no export contract), Option B right but missing four pieces
> (an immutable submission record, one knowledge snapshot, precedence over later task changes, out-of-order completion),
> and Option A's composite not equivalent to today's history. Revision 8 makes **LS6a** complete and buildable now,
> whatever the owner chooses (§6.1); corrects **Option B** to its real shape (§6.1B); and corrects **Option A** briefly as
> the fallback (§6.1A). §6.2 and §6.3 are unchanged.

**§6.1A and §6.1B:**

> ### 6.1A Option A (the fallback): application-time exposure, the answer kept, the order repaired at publication
>
> Corrected after the second review; not specified to builder level unless the owner chooses it.
>
> - **Tag by default (Q17).** Admitting, as practice, an answer today's rule refuses changes evidence admission and task
>   history; it takes a tag (`idempotent_projection`), as Reader CA2's conversion took `mvp-0.35`. A no-tag exception is the
>   owner's to grant after reading the consequences below.
> - **Revision 7's composite was not equivalent to today's history.** It withdrew "due" cold tasks with a copied reason; a
>   real serve (`serve_eligibility._decide_cold_check`) considers every unexpired cold task, due or not, and **retimes**
>   (defers) a task held only by a routine display instead of withdrawing it. Withdrawal is substantial history (a causal
>   outcome, a final coldness receipt, the task expired, possibly the episode abandoned and its reservation released), and
>   withdrawing before applying the practice answer removes the active task that `remediation`'s assisted-cold-retry path
>   needs to schedule a **replacement** cold check (it returns without one when the task is gone).
> - **Corrected disposition:** a late refusal (detected by row identity against the admission's seen set, 6.1.4) is
>   admitted as practice **with the cold task still active**, through the same branch the help-taken conversion uses (the
>   decision admits it, primed, claiming no task), so the existing assisted path withdraws the task with its own reason and
>   schedules the replacement (Q25, default: preserve the replacement check). Generated delayed checks keep their own
>   lifecycle (the answer's `primed_if_exposed` records `exposed`). Exam Next and teach-back need their own seen-row sets at
>   Next and at the closing request.
> - **The publication repair (Q15),** as revision 7 specified it (outermost publication transaction, first-statement check
>   for any attempt in that second, rollback, a wait for the clock's next second, retry of the publication only), with:
>   guards and the inventory **refreshed and re-run** on every retry (no widening of LS5's refresh-to-commit gap); a
>   deadline with a defined start (the publication's first attempt), clock (monotonic) and length (the step's own request
>   deadline, the provider timeout plus a correction's remainder, §16; `slow_notice_after` is only a warning); a durable
>   deferred state per caller (an accepted turn: its LS4 checkpoint stays, the intake row `pending`, *Continue* runs recovery;
>   a figure: rebuilt from its stored record; a check's feedback and a probe's: finished from the kept grade by the view's
>   recovery; a first serve: the next writing view), the job answering `failed` with `publication_deferred`; and on the
>   synchronous path before LS7 the wait is in the foreground. Residual named: an operation's own attempt and its unlinked
>   feedback in one second (probe feedback passes no `attempt_id`) keep main's reading.
> - **Cost:** every cold answer whose grading spans a priming display's commit is lost as a cold check (kept as practice,
>   with a replacement scheduled); whole-second waits under the lesson lock.
>
> ### 6.1B Option B (recommended): exposure as of Submit, on an immutable submission record, ordered by sequence
>
> **B1. The rule.** An answer's exposure is what had been committed when its evidence became final. A server-owned,
> immutable **submission record** captures, in one database snapshot, the answer's binding, its payload, its exposure
> cutoff, its verdict watermark and its measurement. Every decision about that answer, at application and later, reads
> exposure with sequence at or below its cutoff, and an exposure-driven change to its measurement with later provenance
> does not disqualify it. Ordering comes from a sequence assigned in the writing transaction, never from second-precision
> stamps. Nothing sleeps and no publication is retried.
>
> **B2. The sequence.** One counter table (`evidence_sequence`, one row, role `WORKFLOW`, never cleared). Allocation and
> insertion happen in the **same** transaction at the stores, not in callers: `insert_reveal_event` (every reveal writer
> converges there: `record_reveal[_strict]`, the routine-display helper, the workbench comparison and the inline veil's
> direct calls), the reveal judgment input insert (so a display with no positive row is ordered), and the `lesson_checks`
> insert (re-teaching is an exposure fact, `delayed_check_exposure.topic_exposure` reads it). Per row (`value = value + 1
> RETURNING value`), each store opening its own `atomic()` (a savepoint inside a caller's), so a rolled-back row leaves no
> row carrying its value. The counter survives rebuild (no rebuild clears it or the raw rows) and doctor checks at open that
> it is at least the largest stored sequence, raising it if not.
>
> **B3. The submission record** (`evidence_submissions`, role `RAW_LEDGER`, append-only, immutable by trigger):
> `id`, `submission_key` (the door's submission id, or the exam answer, transcript, freeze or lesson answer identity),
> `practice_item_id`, `assessment_binding` (contract version and item revision hash), `payload_hash` (the complete
> evidence-bearing payload: the answer and explanation, the whole graded transcript, the frozen trace),
> `source` (`practice_submit`, `exam_next`, `teach_back_close`, `self_grade_freeze`, `lesson_answer`, `eliciting`,
> `historical`), `finalized_at`, `exposure_cutoff` (the sequence), `verdict_watermark` (the largest verdict sequence),
> `lower_bound` (the item's exposure frontier at that moment, B5), `measurement_key` (6.1.4's, if any) with the
> measurement's state at that moment. Written in **one short transaction** that reads both sequences, the frontier and the
> measurement and inserts the row, so the pair never straddles a commit; `stamp_watermark`'s separate read goes. The cutoff
> is never client-supplied.
>
> - **Ordinary practice and phone:** at the door, after the final payload is accepted and before grading. Never at the CLI
>   preflight (it validates before the answer is typed) or at draft creation.
> - **Exam:** at Next (its text is already immutable); Finish applies each answer with its record.
> - **Teach-back:** at the request that closes the transcript for grading, early finish included; earlier turns are not
>   cutoffs.
> - **Self-grade:** at the freeze, binding the frozen trace's hash. The final submission reuses that record only when its
>   trace hashes to the frozen one; otherwise it gets a new record at the final submission and loses the freeze's
>   disclosure exemption, as `serving_draft` already treats an edited draft (a placeholder frozen to reserve coldness, then
>   edited after opening the solution, is decided as of the edit).
> - **A lesson's check and probe answers:** at the step's acceptance of the answer.
> - **Historical writers** (seeding, sims, corrections, self-report): a record at application, `source = historical`,
>   cutoff = the sequence then (they absorb what was committed when they apply, as their bounded windows do today).
> - **Same operation, new submission (Q19):** a resend or recovery of the **same** accepted operation (same submission key
>   and payload hash) finds its record and keeps its cutoff and watermark, so an accepted, graded answer whose process died
>   before application is applied as of its original Submit; a committed attempt is still returned before any decision
>   (`_cached_submission`, as today). Changed words, an edited transcript or a new trace are a new submission and a new
>   record.
> - **"I don't know"** accepted as such is an immutable answer like any other; an empty or placeholder submission reserves
>   nothing for a later edit (the edit is a new record).
>
> **B4. Precedence over later changes to the measurement (Q24).** An accepted submission is bound to its measurement at
> its cutoff. An **exposure-driven** transition of that measurement whose provenance sequence is above the cutoff closes it
> to **new** submissions but does not disqualify the accepted one: a serving build's withdrawal for standing exposure, its
> retiming for a routine display, a generated delayed check recorded `exposed` (by the worker, a door or a serve), another
> lesson's check on the learning object (re-teaching). Each such writer records its provenance (the largest sequence among
> the rows that decided it) and, when an unresolved accepted submission is bound to the measurement with a lower cutoff,
> writes the transition as **pending** on that submission instead of applying it; the answer's application resolves it (the
> answer answers its measurement as of its cutoff, and the pending transition is void) or, if the answer is refused for
> another reason or its submission is abandoned, the transition applies. **Unrelated invalidations still win:** expiry by
> time, the item retired or edited, a stale identity or binding, the episode closed, the committing lesson's own screen
> refusing a generated check, an unpublishable sealed check. `delayed_check_exposure.answer_exposure` no longer trusts a
> recorded terminal `exposed` blindly for an accepted submission: it compares the event's provenance with the cutoff.
>
> **B5. Lower bound and frontier.** Two separate things. The **answer's interval** is frozen at submission:
> `(lower_bound, exposure_cutoff]`, `lower_bound` being the item's exposure frontier then. The **item's frontier** is the
> largest cutoff among the item's applied attempts (computed from records, monotone: a later application with a smaller
> cutoff never lowers it), and it is the lower bound future submissions take. So an exam answer finalized at 10 and applied
> after a practice answer at 11 reads `(its own lower bound, 10]`, and the next submission's lower bound stays 11. Attempts
> from before the tag have no record and precede every sequenced row; post-tag historical writers have records (B3), so
> no cutoff-free attempt exists after the tag.
>
> **B6. Retrospective writers.** The writer audit classifies each reveal writer by **when the exposure it records
> occurred**, not by when it inserts. Contemporaneous displays take their sequence at insert. Found retrospective:
> `probes.record_answer`'s overlap row (the probe's answer measured against teaching already delivered, inserted after
> grading). Under B it is measured and inserted at the step's acceptance of the probe answer, **before** the submission
> record is written (it is model-free), so it lies inside the answer's interval. The audit lists any other such writer.
>
> **B7. Routine displays and help after Submit (Q26).** A routine display counts for an answer only if its sequence is at
> or below the cutoff; its coverage duration stays time-based and is evaluated at the record's `finalized_at`, not at
> application. Help shown for the same submission after its cutoff (a hint delivered during grading, folded by
> `_refold_server_hints`) is excluded likewise. So nothing shown after Submit primes the accepted answer.
>
> **B8. Verdicts.** `verdict_stream_row` and its SQL twins (`verdict_given_items`, `shown_before_sql`'s verdict branch)
> carry the display's sequence (from its reveal rows or its judgment input, so a zero-count display has one too). A read
> applies both filters: display sequence at or below the cutoff, verdict sequence at or below the watermark, keeping the
> verdicts' replacement semantics.
>
> **B9. The readers: a behavioural gate.** Step 0 censuses query and helper call sites (not modules: one module can hold an
> attempt-relative and a live-serving read), each with its upper and lower bound, its knowledge source and the decisions
> downstream; indirect consumers count. Must be treated: submit eligibility and auto-priming (Python and SQL); production
> independence (probes, placement, field and causal evidence); final coldness receipts (sibling and context exposure);
> lesson weight; delayed-check answer classification and its lifecycle consumers (terminal `exposed`, `lesson_checks`);
> submission hint totals and retained positive priming; AD material and history, recognition, plan records and the
> contamination report, each by the question its query answers. The gate is a **same-second fixture**: one item, one cold
> task, one generated delayed check, exposure rows before Submit, during grading and after application, all stamped in one
> second, a verdict on each, a re-teaching check, an exam answer applied after a later practice answer; every classified
> public decision is exercised live and after a rebuild, and each must include exactly the before-Submit rows. A self-test
> drops the cutoff filter from one Python reader (`submit_exposure`) and one SQL reader (`shown_before_sql`) and requires
> the fixture to fail.
>
> **B10. The tag and rebuild.** `Link(tag, idempotent_projection)`: old evidence keeps its interpretation (no record, no
> sequence: today's rules), new records and sequences are raw replay inputs, no historical order is fabricated. Rebuild
> equivalence runs on a fixture holding tagged attempts with records, verdicts, a reversed application order and task
> transitions, not only legacy data. Goldens: `tests/goldens/effective_defaults.toml`; identity pins none expected (no pin
> dumps `AttemptDraft`, `EligibilityInputs` or reveal rows; `display_seq` stays out of RA1's `input_hash`); confirmed in the
> build.
>
> **B11. Stages.** Two landings after LS6a:
>
> | Landing | Content | Migration | Tag |
> |---|---|---|---|
> | **LS6b-1** records and sequence | the counter, `reveal_events.seq`, `reveal_judgment_inputs.display_seq`, `lesson_checks.seq`, `evidence_submissions`; allocation at the three stores; records written at every source of B3 in one snapshot; recovery finds its record; the new columns classified in AD's `column_classes.py` (`reveal_events`, `reveal_judgment_inputs` and `lesson_checks` are AD-classified tables, whose completeness test fails otherwise); the writer audit (B6) and the reader census (B9) as step 0; nothing reads the records yet | **yes** | no (records only; no decision changes) |
> | **LS6b-2** decisions as of Submit | the classified readers switched (B9 gate), the precedence rule in the transition writers (B4), the probe overlap moved (B6), routine displays and help (B7), verdict filters (B8), the exam-Finish fix if not in LS6a, the upgrade row, its test row, the golden; rebuild equivalence | no | **yes** |
>
> **B12. Size, honestly.** The largest stage of this spec: LS6b-1 is about one migration (one table, four columns, one
> record table), three store allocations, record writers at seven sources and a recovery lookup; LS6b-2 is the reader switch
> over a census of about 30 modules' call sites (expect a dozen or more functions in Python and SQL), four transition
> writers (the serving build's withdrawal and retime, the delayed-check worker, the delayed-check door and serve,
> re-teaching), the probe overlap move, two fixtures (same-second gate, rebuild equivalence) and the upgrade machinery.
> Together larger than LS4 and LS5 combined.
>
> **B13. What the learner sees:** nothing new; an answer sent before a display keeps its coldness; the late refusal is gone.
>
> **B14. What Option B does not fix:** a display committed before Submit but never opened (§6.4); §9.8; evidence from before
> the tag; the press-to-door moment; selective veils keep their content rules (opening a veiled passage before Submit still
> counts; B changes only which exposures can reach an already immutable answer).

**§6.3, one phrase:**

> it; an answer to it is decided by §6.1A's or §6.1B's rule like any other,

**§6.4, second bullet:**

> - **An answer whose grading spans a display's commit:** with LS6a alone (main's rule) it is refused at application and
>   not recorded; under Option A it is recorded as practice with a replacement cold check scheduled; under Option B it is
>   decided as of its Submit and the display counts for the next answer. The learner could not have ignored a prompt here:
>   none existed when they sent it.

**§6.4, fourth bullet:**

> - **Waiting.** No answer waits for a step. Under Option A a step can wait in whole seconds while attempts keep committing
>   (bounded by its deadline, then `publication_deferred`); under Option B nothing waits.

**§6.5, one sentence:**

> Under Option B the sequence and the submission records are vault-wide
> from the exposure tag on, whatever tag a lesson was opened at.

**§13.8 heading and preamble:**

> ### 13.8 LS6: boundaries, the drain, measurement, and answers during a step (revision 8, draft)
>
> LS6 lands as **LS6a** (now, either option) and **LS6b** (the owner's choice: Option B as two landings, LS6b-1 and LS6b-2,
> §6.1B B11; or Option A as one, §6.1A).

**§13.8, LS6b part:**

> **LS6b, Option B** (§6.1B; invariants of LS6b-1 and LS6b-2):
>
> - **LS6-B1** the sequence follows commit order across two processes; a rolled-back row leaves no row with its value; a
>   multi-row display gets one value per row; doctor raises a counter below the largest stored value (subprocess, default).
> - **LS6-B2** one snapshot: a submission record's cutoff and verdict watermark come from one transaction; a display or
>   verdict committed by another process between the door's two reads cannot split them (subprocess).
> - **LS6-B3** immutable submissions: a self-grade placeholder frozen, the solution opened, the answer edited: the final
>   submission gets a new record and loses the freeze's exemption; a teach-back transcript changed before closing, an exam
>   answer, an "I don't know", an empty submission later edited, the CLI preflight (no record), a client-supplied cutoff
>   (ignored) (default).
> - **LS6-B4** exposure as of Submit: a display committed by another process during grading neither primes nor refuses the
>   answer; its cold task is consumed cold; the display primes the next submit (subprocess).
> - **LS6-B5** precedence: races of the worker's terminal `exposed`, a serving build's withdrawal, a retime, another
>   lesson's check and the answer's application: an exposure-driven transition with later provenance is pending and void
>   once the answer applies; an unrelated invalidation (expiry, retirement, stale binding) still refuses it (default, with a
>   subprocess case for the worker).
> - **LS6-B6** out-of-order completion: an exam answer finalized at 10 applied after a practice answer at 11: its interval is
>   its own, the frontier stays 11; equal cutoffs; a post-tag historical attempt has a record (default).
> - **LS6-B7** recovery: an accepted, graded answer whose process died before application is applied with its original
>   cutoff after a display (subprocess); a new submission gets a new cutoff (default).
> - **LS6-B8** the probe overlap row lies inside the probe answer's interval (default).
> - **LS6-B9** routine displays and help after Submit do not prime the accepted answer (default).
> - **LS6-B10** verdict rows carry the display's sequence and both filters apply (default).
> - **LS6-B11** the behavioural gate (§6.1B B9): the same-second fixture through every classified public decision, live and
>   after a rebuild; the self-test that dropping a cutoff filter fails it (default).
> - **LS6-B12** the upgrade: the tag's row, an idempotent re-run, nothing below the tag writes a sequence or a record;
>   rebuild equivalence on the tagged fixture (default, `tests/test_upgrades.py`).
>
> **LS6b, Option A** (if chosen; invariants as revision 7's LS6-A1 and LS6-A2, corrected): the late refusal admitted as
> practice with the task active and the replacement cold check scheduled; routine exposure retimed, not withdrawn;
> delayed checks through their own lifecycle; the publication repair with refreshed guards, the deadline, the durable
> deferred state per caller, and the foreground case before LS7.
>
> Withdrawn: revision 5's LS6-1, LS6-2, LS6-3, LS6-7; revision 6's LS6-2 and LS6-3; revision 7's LS6-7 (one table mixing
> disposition and overlap, no admission record). Cost: §6.4. Review focus: LS6a's protocol at every door and after
> rollback; under B, the record at every source, precedence and the reader gate.

**§14, LS6 rows:**

> | LS6a boundaries, the drain, the census, the measurement protocol (revision 8) | LS2 | **yes** (`lesson_boundary_debts`, `cold_submission_admissions`, `cold_submission_dispositions`) | no (the exam-Finish fix only with Q23's recorded exception) |
> | LS6b-1 (Option B) records and sequence | LS6a | **yes** (§6.1B, B11) | no |
> | LS6b-2 (Option B) decisions as of Submit | LS6b-1 | no | **yes** (`idempotent_projection`) |
> | LS6b (Option A instead, the fallback) | LS6a | no | yes by default (Q17) |

**§14, LS7 row:**

> | LS7 background execution (with minimum desktop wiring) | LS1, LS3, LS4, LS5, LS6a, LS6b (B: both landings) | no | no |

**§15, first paragraph:**

> **Up to LS9 only LS6b may change persisted meaning** (revision 8: under Option B its second landing, LS6b-2; and
> LS6a's exam-Finish fix only with the owner's recorded defect exception, Q23). LS5 keeps the inventory an unchanged rule reads
> current at each display; LS6a refuses nothing and moves when owed work runs, while exposure, receipts and publication keep
> main's meanings. LS6b's Option B decides exposure as of Submit (one tag, `idempotent_projection`, §6.1B); Option A changes
> what one Submit records when a display commits during grading, which takes a tag unless the owner records an exception
> (Q17), and its ordering repair moves a lesson display's commit in whole seconds without changing a row's meaning. LS3's and LS6a's tables, LS6b-1's records before LS6b-2 reads them, and LS4's receipt keys are workflow and audit state no rule reads.

**§17, Q15 to Q19:**

> 15. **Option A only: the publication repair** (restated in revision 8): §6.1A's first-statement check, rollback, wait for
>     the clock's next second and retry, with guards refreshed on every retry, a deadline (from the publication's first
>     attempt, monotonic, the step's own request deadline) and a durable deferred state per caller? *Recommended, if A is
>     chosen: yes.* Cost: whole-second waits under the lesson lock, in the foreground on the synchronous path before LS7; a
>     deferred publication's *Continue*.
> 16. **Option A or Option B** (revision 8)? *Recommended: B* (§6.1B), built as two landings. Cost: the largest stage of this
>     spec (a migration, a tag, a call-site reader census with a behavioural gate, precedence in four transition writers).
>     A costs every cold answer whose grading spans a priming display (kept as practice), a tag by default, and the
>     publication repair's waits.
> 17. **Option A only: its tag.** *Recommended, if A is chosen: a tag* (`idempotent_projection`). A no-tag exception would
>     have to accept that admitting such an answer changes evidence admission and task history (an attempt where today
>     there is none, the task's withdrawal and replacement by the assisted path).
> 18. **Option B only: an exam answer's exposure at its Next**, with the answer and both watermarks bound in its record?
>     *Recommended: Next.* Cost: none; Finish keeps scheduling time.
> 19. **Option B only: recovery and resend** (restated): the same accepted operation (same submission key and payload hash)
>     keeps its record's cutoff; a genuinely new submission gets a new one? *Recommended: yes.* The revision 7 default (every
>     resend a later cutoff) would refuse an accepted, graded answer recovered after a display.

**§17, Q23 to Q27:**

> 23. **The exam-Finish defect** (6.1.7): fix it in LS6a (exam attempts exempt from the cold-task refusal; they never answer
>     a cold measurement) as a recorded defect exception, or pin it and fix it under LS6b's tag? *Recommended: fix in LS6a.*
>     Cost: a playbook entry; without the fix a sitting cannot complete while such a task is due.
> 24. **Option B only: an accepted answer against a later change to its measurement** (§6.1B B4): an exposure-driven
>     withdrawal, retime, terminal `exposed` or re-teaching with provenance after the answer's cutoff is pending and void once
>     the answer applies; unrelated invalidations still refuse it? *Recommended: yes.* Cost: provenance recorded by four
>     transition writers and a pending state; the alternative lets a display the learner could not have seen remove the
>     measurement their answer was sent for.
> 25. **Option A only: the replacement cold check.** Admit a late-exposed answer as practice with the task still active, so
>     the assisted-retry path schedules a replacement check? *Recommended: preserve the replacement.* Cost: one more cold
>     check scheduled; the alternative (revision 7's composite) loses it.
> 26. **Option B only: routine displays and help after Submit** excluded from the accepted answer (by sequence; coverage
>     evaluated at `finalized_at`)? *Recommended: yes*, consistent with B's promise. Cost: none in data; an answer cannot
>     change after Submit.
> 27. **Both: the dataset export of LS6a's tables**: the two outcome tables exported in the JSONL (no learner words),
>     `lesson_boundary_debts` not? *Recommended: yes.* Cost: two more JSONL files; step 0 checks whether the export's
>     collection version moves.

**§2.3, one cell:**

> (review 2, blocker 4; revision 7: §6.1A's repair or §6.1B's sequence) |

**§2.4, one sentence:**

> graded is the owner's choice between §6.1A (application time, the answer kept as practice) and §6.1B (as of Submit).

**§4, item 5:**

> 5. **No answer waits for a step (LS6, revision 7).** Exposure stays at acceptance, and an answer already sent is never
>    thrown away: either it is decided at application and, if a display committed during its grading, kept as practice
>    (§6.1A), or it is decided as of its Submit, with reveal rows and answers ordered by a sequence (§6.1B; one tag). A

**§12, answer surfaces:**

> display primed an answer; under Option A, *Recorded as practice: your lesson covered this answer while it was being
> checked, so it doesn't count as your check on your own* (§6.1A); the cold-check refusal's words likewise never say the
> learner was shown it.

## Appendix F: revision 9.1's text that revision 9.2 replaces, verbatim

### B4 (revision 9)

**B4. Where each source captures** (census table 2):

| Source | Capture | Payload | Transaction |
|---|---|---|---|
| Practice door (desktop, phone, inline, pad, workbench, TUI, CLI, empty stuck; A1 to A8) | `_resolve_attempt_target`'s first door decision under `cold_outcomes.track`, after the draft is final and before grading; never at the CLI preflight or a draft save | the composed trace, attempt type, declared stuck and "I don't know", the presentation ids | its own short `atomic()`, before the admission |
| Self-grade freeze (A9) | the freeze RPC, before the key is shown | the trace | its own `atomic()` |
| Self-grade final (A10) | reuses the freeze's record when the key, the item, the trace hash and the interpretation match; otherwise a new practice-door record | — | — |
| Exam Next, the CLI's exam answer (A11, A12) | the answer's insert | the answer | `queue_exam_answer`'s / `record_exam_answer`'s `atomic()` |
| Teach-back close (A14), early finish included | `finish_teach_back`, after the transcript is rendered, before grading | the transcript and the asked criteria | its own `atomic()` |
| A lesson's check and probe answers (A15, A16) | in the step, at the answer's acceptance, before grading | the answer | a short `atomic()` under the lesson lock |
| Eliciting answer (A17) | its one transaction (LS6a) | the response | the same |
| Historical writers (A18) | at application | the attempt's answer | the application transaction |
| Regrades, replay, rebuild (A19, A20) | never | — | — |

An empty or placeholder submission and "I don't know" are immutable answers like any other; a later edit is a new
revision.


### B16 (revision 9.1)

**B16. LS6b-1's capture contract (revision 9.1).** It binds every `legacy` and `historical` capture and link; LS6b-2
restates it for `submit_order`, whose decisions depend on the record and so cannot be best effort.

- *Failure: best effort, never a new failure.* A capture before grading (the practice door, the freeze, teach-back's
  close, a lesson's check and probe answers) runs in its own short `atomic()`; a capture inside an existing transaction
  (exam Next, the CLI's exam answer, the eliciting answer, a historical writer's capture at application) and every
  application link run in a savepoint of it (a nested `atomic()`). An ordinary failure (any `Exception`: a constraint, a
  trigger, a busy database after the connection's busy timeout, a defect) rolls back the shadow unit only, is logged by
  source and exception kind (never the learner's words), and leaves the draft's record id None, so no link is written
  and the attempt is read `legacy`. Before any shadow write, under that unit's write lock, the capture asks the writer
  fence's own rule without raising and without counting a refusal (`writer_fence.would_refuse`) and skips the write for
  a stale binding, so the fence's `BaseException` is never raised by a shadow write: no refusal is introduced before a
  path's first authoritative fenced write (the exam answer and the freeze checkpoint are unfenced today). A refusal of
  an existing authoritative write is never caught. Nothing returned by a capture is read by a decision: the only value
  that leaves it is the record id on the draft, read only by the link writer and LS6a's admission writer.
- *Lock time and the attainable contract.* The capture before grading adds one `BEGIN IMMEDIATE` transaction to the
  answer's path: its wait for the writer lock is bounded by the connection's busy timeout (after which the capture is
  skipped, the answer unchanged), and its own work is a fixed set of indexed reads (the revision lookup, the six
  maxima, the verdict maximum, the anchors, the measurement read, the help rows) and 1 + (help rows) inserts; each
  ordered insert adds six index seeks; each application adds one link insert (one savepoint). The stage record states
  the measured cost. What is guaranteed is: for the same order of authoritative operations, unchanged decision logic
  and unchanged effects on every table that existed before migration 285, bounded overhead, and no shadow-induced
  refusal. No synchronous write can make every wall-clock interleaving identical: the capture holds the writer lock for
  its duration, so a concurrent writer can wait for it (or, past its own busy timeout, fail as it would behind any other
  writer), and an answer's grading starts that much later.
- *Ids.* Every record id (`es_` + a ULID) and every shadow-only identity comes from the capture module's own
  `ids.UlidStream`, never `new_ulid()`, a `keyed_ulid` of an authoritative row, a seed or a sequence; LS6-B5 checks
  that the next authoritative id, the router's draw seed and its selected arm are the same with capture on or off.
- *Keys* (`submission_key`, `keyed`):

| Source | `submission_key` | Unkeyed fallback |
|---|---|---|
| `practice_door` | the draft's `submission_id` after `answering_key` (a successor key included) | none sent (CLI, TUI): `unkeyed:<stream id>`, minted once per tracked live invocation at its first decision and carried on the draft (as the record id) through its nested fallback and graded doors; a separate invocation is another identity (`keyed = 0`); the draft's `submission_id` is never changed |
| `self_grade_freeze` | the freeze's `submission_id` (the RPC refuses a blank one) | — |
| `exam_answer` | the exam answer's persisted id, read back after its insert (the store returns none and keeps an existing row) | — |
| `teach_back_close` | `conversation_id` | none: `unkeyed:<stream id>` per close request (`keyed = 0`), as its paid-result recovery treats it |
| `lesson_check_answer` | `lesson:<lesson_id>:check:<check_ref>` (check refs are lesson-local, `c1`, `c2`, …) | — |
| `lesson_probe_answer` | `lesson:<lesson_id>:probe:<attempt_id>` | — |
| `eliciting_response` | the causal report's id | — |
| `historical` | the attempt's id | — |

- *Fields.* `payload_version` names the payload's shape per source (`<source>/1`); `capture_version` names the whole
  capture contract (`submission-capture/1`). JSON `null` is an unknown field, never `0`, `false` or `{}`; an anchor that cannot be
  read is NULL. Status words: `observed` (read at capture, a fact), `door_decision` (the decision the door took before
  the capture, recorded as taken), `not_evaluated` (LS6b-1 decides nothing there: no admission, entitlement, frozen
  help or measurement binding is manufactured).

| Source | `payload_json` | `binding_json` | `help_json` (and help rows) | `measurement_json` |
|---|---|---|---|---|
| `practice_door` | `learner_answer_md` (the composed trace), `attempt_type`, `declared_stuck`, `declared_dont_know`, `elicited_explanation_md`, `probe_presentation_id`, `plan_presentation_id`, `answer_confidence`, `entry_surface` | `practice_item_id`, `assessment_contract_version_id`, `item_reference_hash` (`reference_content_hash`: prompt, expected answer, rubric, required method) | `observed`: the draft's `hints_used`, `primed`, `auto_primed_reveal_total` as the door decided them, and the server fold's scalars (null without a fold); rows: the fold's own row definition (`help_assists._fold_rows`, keyed or keyless) read on the capture connection under its lock (`hint` levels 1-3, `primed` levels 4-5), and the fold's held union and worked rows as the door observed them (`held`, `worked`); question hints: `question_hint_ids: null` (not collected) | `door_decision`: the key (`followup_task:<id>`, `lesson_delayed:…` or null), the verdict, reason and task ids of the door's decision and its instant |
| `self_grade_freeze` | `learner_answer_md` (the composed trace), `answer_md`, `explanation_md`, `trace_hash` | `practice_item_id`, `item_reference_hash` | `not_evaluated` | `not_evaluated` |
| `exam_answer` | `answer_md`, `exam_session_id` | `practice_item_id`, `item_reference_hash` | `not_evaluated` | `not_evaluated` |
| `teach_back_close` | `transcript_md`, `asked_criterion_ids` | `practice_item_id`, `item_reference_hash`, `asked_criterion_ids` | `not_evaluated` | `not_evaluated` |
| `lesson_check_answer` | `answer`, `check_ref` | `practice_item_id`, `item_reference_hash`, `lesson_id`, `check_ref` | `not_evaluated` | `not_evaluated` |
| `lesson_probe_answer` | `answer`, `probe_id` | `practice_item_id`, `item_reference_hash`, `lesson_id`, `probe_id` | `not_evaluated` | `not_evaluated` |
| `eliciting_response` | `response_md`, `suggestion_index`, `suggestion_id`, `factor_id`, `attempt_id` | `practice_item_id`, `attempt_id` | `not_evaluated` | `not_evaluated` |
| `historical` | `learner_answer_md`, `attempt_type`, `entry_surface`, `evidence_origin` | `practice_item_id`, `item_reference_hash` (null when the item is gone) | `observed`: the attempt's `hints_used` and `primed` as applied | `not_evaluated` |

  The knowledge (`exposure_cutoff`, `verdict_watermark`) and the anchors are read under the capture's lock for every
  source: `F` (the largest cutoff among the item's `submit_order` applications: NULL while none exists), `A` (the
  largest `applied_position` among its `legacy` applications), `T` (its latest attempt with no link or a `historical`
  one) and `P` (its latest attempt), each attempt by `created_at` then id (the tie-break is the id; the window rules read
  only the time). For a historical capture, written in the application's transaction after its attempt row, `T` and
  `P` exclude that attempt itself. `stamp_watermark`, the fold, its refold and every decision are untouched: the
  record's watermark and help are shadow.
- *Storage.* Full payloads are permanent extra copies: a teach-back transcript, a composed trace and each edited
  revision of an unsuccessful submission are stored again, and the export carries them twice (in `snapshot.sqlite` and
  in the JSONL). The payload is canonicalized and hashed in Python before the capture's transaction opens. No size
  limit is set in LS6b-1; if one is ever set, an over-limit capture is skipped observably (logged, no record), never
  truncated or refused. The stage record states measured sizes for representative cases.


### §13.8, LS6b-1 (revision 9.1)

**LS6b-1: records and order (migration 285, no tag, no decision changes; revision 9.1).** One implementer, in this
order; each step runs its affected tests (`scripts/affected_tests.py`), ruff, lint-imports and the identity pins.

0. **Census re-check, and this contract.** Revision 9.1 written first (B2, B3, B11, B12, B16 and these steps), so the
   migration built is the one specified. Re-run the record's search (census tables 1 to 4) at the branch's base; write
   `tests/test_lesson_steps_ls6b_census.py` with `READERS` (every function the search finds, its class, its decision,
   its LS6b-2 case; readers, writers and infrastructure apart; module-level SQL included), `WRITERS` (every ordered or
   help writer) and `SOURCES` (every caller of the application step, from LS6a's `DOORS`, each with its capture source
   or "never", and every caller of a capture function); an unclassified or vanished entry fails.
1. **Migration 285** (§6.1B B12, as built): the four columns and indexes, the three tables with their triggers and fence
   triggers, the admission's column with its foreign key. Roles in `db/table_roles.py`; the four columns in
   `column_classes.py` and three in `protected_tables.COLUMNS`; the two fenced pairs in `writer_fence.GUARDED`; the
   head fixture upgraded in place by CLAUDE.md's procedure; the added objects subtracted (and the five altered tables
   named) in the earlier migrations' upgrade diffs; the database references regenerated after the commits.
2. **The order** (`db/evidence_order.py`): the `NEXT` fragment (six indexed maxima, B2), `cutoff(connection)` and
   `hide(row)`; the four stores' INSERTs take the place (`insert_reveal_event`, `reveal_verdicts.record_input`,
   `lessons.insert_check`, `insert_source_exposure_event`); the five readers that select `*` hide the column. Nothing
   else changes in those stores.
3. **The capture** (`db/stores/evidence_submissions.py`, `attempts/evidence_capture.py`): B16's payload, binding and
   key per source, the revision hash computed before the transaction; in one unit (its own `atomic()` or a savepoint):
   the fence asked without raising, the lookup of the revision (a found record is returned as it is: no child is
   appended), the cutoff, the verdict watermark, the anchors, the measurement and the help rows (read on that
   connection), and the inserts. Interpretation `legacy` for live sources, `historical` for historical ones. Ids from
   the module's own stream. Every failure is B16's.
4. **Capture at every source** of B4 and B16, each through the capture module; the draft carries the record's id
   (`AttemptDraft.evidence_submission_id`, read only by step 5 and LS6a's admission writer); LS6a's admission writes
   `evidence_submission_id` only when it creates the admission. `stamp_watermark`, the fold, the refold and every
   decision stay exactly as on main.
5. **The application link** in `_apply_attempt_in_transaction` (beside `record_attempt_knowledge`, in a savepoint)
   and in the eliciting answer's transaction, with `applied_position`; a historical writer's capture at application.
6. **Recovery as deduplication:** a resend of the same revision finds its record and captures nothing new; nothing
   else reads it.
7. **The proofs:** LS6-B1 to LS6-B7 below, including the differential test and a base-main comparison.
8. **The landing gate** (the orchestrator's).

**LS6b-1 invariants** (revision 9.1 amends each as the scoped review asked):

- **LS6-B1** the order: places follow commit order across two processes and are increasing within one transaction;
  each of the four stores allocates, on a repository connection and on a supplied one, inside a caller's `atomic()`
  and alone; several inserts in one transaction take consecutive places; a rolled-back savepoint frees its places for
  the transaction's later rows and a rolled-back transaction leaves no committed row with its place; deleting the
  largest `source_exposure_events` row never lets a later place fall at or below a recorded cutoff or application
  position; each of the six lookups is an index read on a vault with a large NULL population (query plan); a backup
  and the export's snapshot keep every place (subprocess, default).
- **LS6-B2** one capture unit: a record's cutoff, watermark, anchors, help rows and measurement are read under one
  write lock on one connection; a display, verdict or help delivery committed by another process during a capture
  lands wholly before or wholly after it (subprocess). Each transaction, not each logical display: a tutor display
  spans commits by design.
- **LS6-B3** identity: one record per (source, key, revision); changed words under a key are a second revision, and an
  edited item or rubric under unchanged words too; an unkeyed invocation gets its own identity and its nested doors
  capture nothing more; two lessons' `c1` with the same words are two records; a resend to an applied key returns
  today's result and captures nothing; a freeze record is reused only for the same key, item, trace hash and
  interpretation; the CLI preflight captures nothing; LS6a's admission names a record only when created, and a resend's
  existing admission is unchanged; record ids come from their own stream (default).
- **LS6-B4** every source: each live door's new attempt has a link naming a live-source record, each historical
  writer's a `historical` one, and an eliciting answer's report a link to its record; an exam answer staged before
  migration 285 and a capture that failed or was skipped have no link (read `legacy`), and no uncaptured live answer is
  ever recorded `historical`; replay, a regrade, an adjudication and a rebuild capture and link nothing (static census
  + default).
- **LS6-B5** decision inertness (the differential proof): the same journeys (the LS6a measurement fixtures, a cold task
  answered and refused, a generated check, a self-grade with a freeze, an exam sitting, a teach-back, a lesson check and
  probe, an eliciting answer, a historical import) are run with the capture as landed and with the capture, the link
  and the order stubbed to write nothing (a test switch), under a frozen clock and seeded ids, with **authoritative ids
  kept, not normalized**: every table that existed before migration 285 is equal row for row, its new columns aside,
  and the returned results and errors are equal; the next authoritative id, a router draw's seed and its arm are equal.
  Failure injection at the parent, help and link writes, a stale writer-fence binding, a busy database, a duplicate
  request, an unkeyed request, an outer rollback and a deterministic concurrent schedule each leave the answer's
  result and the pre-285 tables as the stub does. A base-main comparison (the same journeys run on the branch's base,
  recorded in the stage record) closes the case the two arms cannot: a change that is unconditional in the shared
  code. Statically, no function outside the capture and order modules reads the new tables or `evidence_seq` (the
  census test). `stamp_watermark` is unchanged and the identity pins pass (default, static, subprocess).
- **LS6-B6** preservation and export: the JSONL holds the three tables (the payload's learner text included, by Q27),
  pre-285 rows keep NULL places and existing admissions keep NULL records, children and links agree with their parents
  (the triggers refuse a disagreeing link and a late help row), a source deletion keeps every record, a backup keeps
  every new object, the upgraded head fixture holds the new objects empty with its rows unchanged, a rebuild clears
  none and writes none (default).
- **LS6-B7** the census's completeness (static), with mutation self-tests: an aliased read of an ordered column through
  a module constant, a `SELECT *` that does not hide the column, an unclassified caller of a capture function and a
  decision on the draft's record id each fail the gate.

**LS6b-1 size:** one migration, a small order module, four one-line store changes and five hidden columns, a capture
module and store, calls at nine sources, one link write, three test files and a helper; about LS6a's size.

## Appendix G: revision 9.2's text that revision 9.3 replaces, verbatim

### B3, the binding sentence (revision 9.2)

`binding_json` holds the assessment (per source, B16: the
  contract version, the item's reference content hash, which covers its prompt, expected answer and rubric, the asked
  criteria, the lesson references).

### B4, two rows (revision 9.2)

| Self-grade final (A10) | reuses the freeze's record when the key, the item, the trace hash and the interpretation match; otherwise a new practice-door record | — | — |
| Teach-back close (A14), early finish included | `finish_teach_back`, after the transcript is rendered, before grading | the transcript and the asked criteria | its own `atomic()` |

### B12, the help rows' replace guard (revision 9.2)

```sql
CREATE TRIGGER evidence_submission_help_no_replace BEFORE INSERT ON evidence_submission_help
WHEN EXISTS (SELECT 1 FROM evidence_submission_help WHERE submission_id = NEW.submission_id
 AND help_kind = NEW.help_kind AND help_id = NEW.help_id)
BEGIN SELECT RAISE(ABORT, 'evidence_submission_help identity is immutable'); END;
```

### B16 (revision 9.2)

**B16. LS6b-1's capture contract (revision 9.2).** It binds every `legacy` capture; LS6b-2 restates it for
`submit_order`, whose decisions depend on the record and so cannot be best effort.

- *A shadow write never joins an authoritative transaction.* A capture is its own transaction (`Repository.atomic()`
  opened by the capture), finished before the answer's authoritative work begins on that connection. If the connection
  is already in a transaction (an `atomic()`, a pinned connection with work pending) the capture does nothing and logs
  it. Why: a savepoint cannot isolate a failure SQLite turns into a whole-transaction rollback (`SQLITE_FULL`,
  `SQLITE_INTERRUPT`, some I/O errors); the answer's work would be lost while its call reports success. So a source
  whose capture could only be written inside the answer's own transaction captures nothing in LS6b-1:

| Source | LS6b-1 | Where its capture runs |
|---|---|---|
| Practice door (desktop, phone, inline, pad, workbench, TUI, CLI, empty stuck) | captures | `_resolve_attempt_target` at a tracked entry point's first decision, before grading: its own transaction; the door is outside any transaction (checked) |
| Self-grade freeze | captures | the freeze RPC, after `patch_checkpoint` has committed: its own transaction |
| Self-grade final | stands on its freeze's record or captures as the practice door | as the practice door |
| Teach-back close | captures | `finish_teach_back`, after the transcript is rendered, before grading: its own transaction |
| A lesson's check and probe answers | capture | `service._answer_check` and `probes.record_answer`, before `CK.grade_answer`: their own transactions |
| Exam Next, the CLI's exam answer, the eliciting answer, historical writers (seeding, imports, rung self-report, recall calibration, the simulators) | **nothing** | deferred to LS6b-2, inside their transactions, where the record is authoritative |
| Application links | **nothing** | deferred to LS6b-2, in the application's transaction |

- *Failure.* Any ordinary failure (any `Exception`) rolls back the capture's own transaction and leaves no record and
  no record id; a full database, an interrupt and a busy database held by another connection each leave the
  connection out of any transaction and usable (tested with real SQLite failures).
- *The fence: a clear yes or nothing.* Under the capture's lock, `writer_fence.allows_optional_write` asks the
  triggers' own rule; any failure to ask (an interrupted query) is no answer, and no answer skips the capture. No
  refusal is counted or raised, so a capture can never raise `WriterFenceRefusal` where the path had none.
- *Ids and clocks.* Record ids and shadow-only identities come from the capture's own `ids.UlidStream`; the record's
  `finalized_at` reads the system clock, never the caller's (a clock that advances on every read would otherwise shift
  the answer's own stamps).
- *Keys* (`submission_key`, `keyed`): the practice door's key after `answering_key`, or `unkeyed:<stream id>` once per
  tracked invocation; the freeze's `submission_id`; teach-back's `conversation_id`, or `unkeyed:<stream id>` per close;
  `lesson:<lesson_id>:check:<check_ref>`; `lesson:<lesson_id>:probe:<attempt_id>`.
- *The revision binds the effective assessment.* `binding_json.assessment` = the item's reference content hash
  (prompt, expected answer, inline rubric, required method) and the digest of the rubric it is graded by
  (`rubric_for_item`: an inherited default rubric included), by the vault's own content hash; the practice door adds
  the contract version and the graded rubric's digest; teach-back the asked criteria by content digest; a lesson's
  check and probe their lesson references. A self-grade final stands on the newest freeze record of the same key, item,
  trace, interpretation **and assessment**; anything that differs is captured as a new practice record.
- *Fields and provenance.* `payload_version` `<source>/1`; `capture_version` `submission-capture/1`. Provenance words:
  `door_decision` (as the door decided it, before the capture), `read_at_capture` (read inside the capture's
  transaction), `door_observation` (what the door observed and handed over), `not_evaluated`. The practice door's
  `help_json` = `door` (its counts and server-fold scalars, `door_decision`), `fold_rows` (`read_at_capture`: the fold's
  own row definition on the capture's connection; help rows `hint`, `primed`, `none`), `held_rows` (`door_observation`:
  help rows `held`, `worked`), `question_hints` (`not_evaluated`); a door's count and the rows read later may disagree,
  and each says when it was observed. `measurement_json` = `decision` (`door_decision`: verdict, reason, task ids,
  instant) and `key` (`read_at_capture`: the measurement key's lookup). Other sources: `not_evaluated` help and
  measurement. The draft is never refolded to make a record agree with itself.
- *Anchors: bounded reads only.* `legacy_position_anchor` (an endpoint of the applications' item index) and the item's
  last attempt (one descending step of `idx_practice_attempts_item_created`) are read; the frontier and the time anchor
  would walk the item's linked history under the writer lock and are left NULL, `anchors_json` saying
  `not_evaluated`. Help membership costs one lookup of the record per row.
- *Joining a record to its attempt* (no link in LS6b-1): a practice door's record by the attempt's submission key and
  item; a lesson check's by its lesson and check reference; a probe's by its attempt id in its key; a teach-back's by
  its conversation; an unkeyed record cannot be joined exactly (it is kept as what was submitted).
- *Lock time and the attainable contract.* A capture adds one short `BEGIN IMMEDIATE` transaction before grading, its
  wait bounded by the connection's busy timeout (then skipped). What is guaranteed: for the same order of authoritative
  operations, unchanged decision logic, unchanged effects on every table that existed before migration 285, and no
  shadow-induced refusal; a capture delays the answer's grading by its own duration.
- *Storage.* Full payloads are permanent extra copies (the export carries them twice); no size limit is set; one, if
  ever set, skips observably, never truncates.

### §13.8, LS6b-1's capture part and invariants (revision 9.2)

3. **The capture** (B16): own transaction only, fence by a clear yes, effective assessment, provenance, bounded
   anchors, the system clock; at the practice door, the freeze, teach-back's close and a lesson's check and probe
   answers. LS6a's admission names the record only when it creates the row.

**LS6b-1 invariants** (revision 9.2):

- **LS6-B1** the order: commit order across processes, consecutive places within a transaction, rollback, deletion
  floors, six index endpoint reads, backups and the export (subprocess, default).
- **LS6-B2** one capture unit, under one lock; another process's display lands wholly after it (subprocess).
- **LS6-B3** identity: revisions over payload and effective assessment (an inherited default rubric's change is a new
  revision), unkeyed identities, lesson-scoped keys, a resend to an applied key captures nothing, freeze reuse only
  under the same assessment (an item edited between freeze and final captures anew), the preflight captures nothing,
  admissions name a record only on creation (default).
- **LS6-B4** the sources: each capturing source leaves a record; exam Next, the CLI's exam answer, the eliciting answer,
  every historical writer and every application leave none (default, static).
- **LS6-B5** inertness: every journey (cold answered; refused then unkeyed; a lesson's check and probe; the freeze and
  its final; teach-back; a hinted answer; the workbench with carried help; a pad; an inline check; an empty stuck
  answer; the CLI; the TUI; a generated delayed check; and, capturing nothing, the exam sitting, the eliciting answer,
  exam seeding, an observation import, a rung self-report, a recall calibration) run in a fresh process with capture
  landed and stubbed returns equal values (not keys), the same next authoritative id and every pre-285 table equal,
  and the same journeys on the branch's base are equal too; a full database, an interrupt and a busy database inside
  a capture leave the connection usable and the answer unchanged; an interrupted fence check and a stale process skip
  without a refusal; a capture never joins an open transaction; a caller's advancing clock is never read; three
  mutation self-tests (subprocess, default).
- **LS6-B6** preservation and export; the fixture; every guard, the ordinal bound included, and the cost of a help
  row's guard independent of its record's size; the anchors' plans (default).
- **LS6-B7** the census and the gate, with detector self-tests for module constants, imported constants, a kept
  place, a decision on the record id, an unclassified capture caller, a quoted and a composed `SELECT *` and a reader
  of a run-time table (static).
