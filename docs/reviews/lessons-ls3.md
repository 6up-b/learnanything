# Lesson steps in the background, LS3: durable input (the lesson outbox)

Branch `lessons/ls3`, from `origin/main` at `30e6dec45c` (LS0, LS1, LS1b and LS2 landed). The design is
[spec_lesson_steps_background_v1.md](../specs/spec_lesson_steps_background_v1.md) (revision 4): §5 (durable input),
§13.5 (LS3), §7 (the lock it is admitted under), §14 (order). **One migration (283, `lesson_inputs`), no algorithm tag,
no config key, no kill switch.** No identity pin or golden moved (`tests/test_identity_pins.py` and
`tests/test_structure_ratchets.py` pass unchanged). UX-115 (§1's dependency) was already on main
(`_keep_saved_answers_unassessed`). Nothing of LS4 or later is built.

## What was built

**Persisted (migration 283).** `lesson_inputs`, the lesson outbox (§5.1): `request_id` (primary key), `lesson_id`,
`action`, `ref_json`, `based_on_seq`, `replaces`, `payload_json`, `input_hash`, `state` (`pending`, then one of
`journaled`, `done`, `settled`, `returned`), `disposition`, `result_turn_id`, `admitted_by`, `created_at`, `resolved_at`;
two CHECKs (a terminal state carries its instant; `returned` carries its disposition) and two indexes (by lesson and
state, by state and time). Table role `WORKFLOW` (`db/table_roles.py`), in `CAPTURE_EXCLUDED_TABLES`, no writer fence,
no replayer (it is not `DERIVED`). The migration-head fixture was upgraded in place by CLAUDE.md's procedure (backup-API
copy outside the checkout, `apply_migrations` under `upgrade_allowance(UPGRADE_SCRATCH_COPY)` applied `[283]` only,
`wal_checkpoint(TRUNCATE)` (0, 0, 0), `journal_mode=DELETE`, `integrity_check` ok, `foreign_key_check` empty, the tracked
file replaced through `backup_database`; four objects added, none removed or changed, the new table empty; the README's
new section). The 19 earlier migration tests whose upgrade diffs run to the head subtract
`LESSON_INPUTS_ADDED_OBJECTS` (`tests/lesson_inputs_migration_helpers.py`). The saved, ungraded answer's checkpoint record
gains `request_id` (§13.5).

**The service** (`src/learnloop/teacher/intake.py`, new; `teacher/service.py`, `teacher/probes.py`; the store
`db/stores/lesson_inputs.py`):

- `take_turn` and `open_lesson` take `request_id` (and `take_turn` `based_on_seq` and `replaces`; the references ride in
  the payload as before, with `prediction_ref` new). Before the lock, a terminal row of the same input is answered from
  at once (`_from_tombstone`: the lesson as it stands, or the refusal again; no work, no request); the same id with
  another input is `request_reused`. Under the lock (`_step`, which now writes the request id into the holder's words),
  `intake.admit` inserts the row `pending` before any work, or takes a `pending` row of the same input up again (an
  opening keeps the lesson id minted for it at admission). The view gains `revision` (the lesson's last row it shows)
  and `open_prediction.prediction_ref`; a step's view gains `input` (what became of its id); an error's details gain
  `request_id` and `input` (the row's state, or none).
- Validation under ownership (§5.2), at the places main already checked, through `_refuse` (returned with its
  disposition, then the refusal raised; without a request id exactly the error main raised): `probe_open`, `empty`,
  `stale_revision` (a reply or command with learner-visible output past `based_on_seq`), `stale_offer`,
  `stale_prediction` (no open prediction, or another one than `prediction_ref`), `stale_check`, `stale_probe` (also for
  Teach it anyway naming another question), `lesson_closed`.
- Every terminal state is written by `Intake.acknowledge(connection, state, row_id)` **inside the transaction of the row
  it names** (§5.3; table below). A resolve that finds the row no longer pending raises and rolls the transaction back.
- The close (`_inputs_at_close`, in the close's transaction): a Close's or a Continue's own input `done`; the request
  that saved an ungraded answer `journaled` with the unassessed answer row (UX-115's writer now returns the row);
  every other pending input of the lesson `returned(lesson_closed)`, words kept.
- Retention (§5.4): `journaled`, `settled` and `done` release the words in the same statement; `returned` and `pending`
  keep them; a journaled input naming another in `replaces` releases that one's words. Tombstones are never pruned.
- `intake.pending_inputs` (`lesson.pending_inputs`): model-free and read-only; the rows still the learner's to act on,
  one lesson's or the vault's, each with `lesson_exists` and `running` (the lock holder's words name it), and the state
  of each request id asked about. `intake.release` (`lesson.input_release`): the learner's Discard, under the lesson lock
  held shared and bounded by the admission wait.

**The sidecar** (`handlers/lesson.py`): `LessonTurnInput` gains `request_id`, `prediction_ref`, `based_on_seq`,
`replaces`; `lesson.pending_inputs` and `lesson.input_release` (desktop only; the check door's `OPEN` list; the Tauri
passthroughs in `commands.rs` and `main.rs`).

**The screen** (`screens/lessonRecovery.ts` rewritten, `LessonView.tsx`, `today/ContinueLessonCard.tsx`, `api/dto.ts`,
`api/client.ts`): the app-level map replaces LS0's heuristic panel. Every step carries a request id minted before it is
sent (`newRequestId`, a ULID); a reply its `basedOnSeq`, a prediction its `predictionRef`, Teach it anyway its
`probeRef`. The words stand as their id stands in the outbox, never as the feed suggests: `checking` (an unknown
outcome, until `lesson.pending_inputs` is read for the id), `pending` (Send sends the same id), `returned` (the refusal's
line; a returned reply is sent again as a new id that `replaces` it, based on the lesson as now shown, which the screen
reads at once; an answer whose question moved on is kept for copying only), `not_sent` (LS2's busy refusal, same id).
Held, done or settled: dropped. A lesson read for the first time in a view restores the lesson's pending and returned
words from the outbox (after a restart they are only there). Discard calls `lesson.input_release`; if that fails the
words stay and the reason is said. Try again after an outage resends the same id when nothing was recorded (`retry:
repeat`), an opening's included; *Start it again* on an opening whose outcome was unknown resends the same id, so a
lesson that began is opened, not begun twice. A check or quick-question answer whose grading failed is resent under its
id when its words are unchanged, edited words are a new id replacing it; after a restart such an answer stays in its
field (LS0-3's `submitted`) instead of a panel, and Submit reuses its id.

## Invariants and their tests

`tests/test_lesson_steps_ls3.py` unless named; helpers in `tests/lesson_steps_ls3_helpers.py` (the crash harness
`crash_at`: a `BaseException` raised inside the transaction that writes the input's terminal state, after the write, or
just after its commit; and the second-process child).

| Invariant | Test | Kind | Seen failing first |
|---|---|---|---|
| LS3-1 in the outbox before any model request | `test_ls3_1_the_input_is_in_the_outbox_before_any_model_request_of_its_action[reply, answer_check, stop, resume, open]` (the teacher or grader double reads the row at its first request) | default | yes: with admission moved after the work (mutation M1) 4 of 5 failed; the `open` case passed under that mutation because only `take_turn` was mutated |
| LS3-2 every row of §5.3, success / no-op / refusal, crash before and after the named row's commit | `tests/test_lesson_steps_ls3_table.py`: `test_ls3_2_each_cell_reaches_its_terminal_state_naming_its_row` (34 cells), `test_ls3_2_a_crash_at_the_named_rows_commit` (21 success and no-op cells × before/after), the five "pending" tests (grading failed for a check and a probe, the resolver down for an Add, the teacher down for a Continue, the route down for an opening) | default | yes, in part: with the reply's acknowledgment moved out of its row's transaction (M2) the crash-before case failed (it did not at first: the test then only counted rows after the crash; it now counts the named rows before the send, after the crash and after the resend); with tombstone answering removed (M3) 14 crash cases failed. Against the base everything fails trivially (no outbox) |
| LS3-3 the same id twice: one row, one request; another input: `request_reused` | `test_ls3_3_the_same_id_twice_is_one_row_and_one_request`, `test_ls3_3_another_input_under_the_same_id_is_request_reused_and_writes_nothing[words, revision, action, reference]` | default | yes: M3 (no tombstone) failed the first; with the hash check removed (M3b) all four of the second failed |
| LS3-4 a P1 answer after P2 opened is `returned(stale_prediction)`; a reply on an old revision `returned(stale_revision)` | `test_ls3_4_an_answer_to_p1_from_a_second_window_after_p2_opened_is_returned_stale_prediction`, `test_ls3_4_a_reply_based_on_an_old_revision_is_returned_stale_revision` (and `…_the_revision_counts_only_…` against false staleness) | default | yes: with both checks disabled (M4) both failed |
| LS3-5 a retry of a journaled id after a restart and from another instance is answered from its tombstone | `test_ls3_5_a_retry_of_a_journaled_id_is_answered_from_its_tombstone_after_a_restart_and_elsewhere` (two real child processes; their doubles log any model request: none) | subprocess | yes: M3 failed it |
| LS3-6 an opening killed during its resolution is listed vault-wide and resent under its id | `test_ls3_6_an_opening_killed_during_its_resolution_is_listed_vault_wide_and_resent_under_its_id` (a child holds the typed goal's resolution; a real `SIGKILL`; `pending_inputs()` lists it with no lesson; the resend opens the lesson under the minted id) | subprocess | yes: with the minted id ignored (M6) it failed |
| LS3-7 returned words survive a crash after being restored, released only by discard or a journaled replacement | default half: `test_ls3_7_returned_words_survive_a_crash_and_reads_and_are_released_only_by_a_discard`, `…_a_journaled_replacement_releases_the_words_it_replaces_and_a_returned_one_does_not`, `…_discarding_a_pending_input_returns_it_without_words`, `…_a_discard_waits_out_no_step_it_cannot_overlap`; frontend half: `apps/learnloop-tauri/src/screens/LessonScreen.inputs.test.tsx` ("returned and pending words come back after LearnLoop restarts, and only Discard lets them go", and 15 more) | default + frontend | yes: returned words released with the state (M7) failed 2; the replacement's release removed (M7b) failed 1; all 16 frontend cases failed with LS2's `LessonView.tsx` and `lessonRecovery.ts` (several on the missing request-id API itself) |
| LS3-8 Close resolves its own, the saved answer's and every other pending input in one transaction | `test_ls3_8_close_resolves_its_own_the_saved_answers_and_every_other_pending_input_together`, `test_ls3_8_the_three_resolutions_commit_with_the_close_or_not_at_all[before, after]`, `test_ls3_8_a_budget_close_journals_the_answer_it_keeps_in_the_same_transaction` | default | yes: with `_inputs_at_close` removed (M8) all three of the first two failed |
| LS3-9 no JSONL file of the export holds an outbox row | `test_ls3_9_no_jsonl_file_of_the_export_contains_an_outbox_row` (the database copy keeps them), `test_ls3_9_the_outbox_is_workflow_state_kept_out_of_the_captured_tables` | default | partly: removing it from `CAPTURE_EXCLUDED_TABLES` (M9) fails only the second; the JSONL check passes then too, because `WORKFLOW` tables are not exported anyway (the exclusion is a second guard, as the spec asks) |

Also: `tests/test_lesson_inputs_migration.py` (the migration adds only its objects; the head fixture holds the table
empty; one terminal state per row, returned rows keep their words); the sidecar round trip and the new RPCs
(`test_the_sidecar_carries_the_request_id_and_answers_the_new_rpcs`); `pending_inputs` writes nothing
(`test_pending_inputs_is_read_only`, a whole-database dump compared).

The mutations were applied to the finished tree one at a time by a script and reverted (files compared afterwards).

## §5.3's table and its tests

Each cell is a parameter of `test_ls3_2_each_cell_reaches_its_terminal_state_naming_its_row`; each success and no-op
cell also of `test_ls3_2_a_crash_at_the_named_rows_commit[before|after]`.

| Action | Success | No-op | Refused | Interrupted |
|---|---|---|---|---|
| `reply` (words) | `reply-success` (`learner_reply`) | — | `reply-refusal` (`stale_revision`), `reply_empty`, `reply_closed`, `reply_probe_open` | crash-before |
| `reply` (*Library tN*) | `library-success` (`library_lookup`) | `library-noop` (settled on the offer's decision) | `library-refusal` (an offer the library matched: `stale_offer`) | crash-before |
| `reply` (*Add tN*, *Skip tN*) | `add-success` (`topic_requested`), `skip-success` (`topic_declined`), `add_changed-success` (`topic_refused`) | `add-noop`, `skip-noop` | `add-refusal` (Add after Skip: `stale_offer`); the resolver down: `…_an_add_whose_resolver_is_down_stays_pending` | crash-before |
| `answer_prediction` | `answer_prediction-success` | — | `answer_prediction-refusal` (`stale_prediction`) | crash-before |
| `answer_check` | `answer_check-success` (the answer row in the grade's transaction) | `answer_check-noop` (the same text, already graded) | `answer_check-refusal` (`stale_check`); grading failed: `…_a_check_whose_grading_failed_stays_pending_…` | crash-before |
| `answer_probe` | `answer_probe-success` (`probe_answer` in `record_answer`'s transaction) | `answer_probe-noop` | `answer_probe-refusal`; grading failed: `…_a_probe_answer_whose_grading_failed_stays_pending` | crash-before |
| `stop` | `stop-success` (`learner_stop`) | — | `stop-refusal` (`lesson_closed`) | crash-before |
| `teach_anyway` | `teach_anyway-success` (`done`, `probe_retired`) | — | `teach_anyway-refusal` (`stale_probe`) | crash-before |
| `resume` | `resume-success` (`done`, the accepted turn) | `resume-noop` (`done`, the lesson's last row) | `resume-refusal` (`lesson_closed`) | `…_a_continue_whose_teacher_is_down_stays_pending_text_free` |
| `close` | `close-success` (`done`, `close`; plus LS3-8) | `close-noop` (`done`, the close row) | — | crash-before |
| `open` | `open-success` (journaled with its open turn) | `open-noop` (a suggestion's lesson already open: settled, `lesson_exists`) | `open-refusal` (`unknown_topic`) | `…_an_opening_whose_route_is_down_stays_pending_…`, LS3-6 |

## Decisions on the way (small clarifications)

1. **`request_id` is optional on `lesson.turn`.** The desktop always sends it; without it (the tests, the harness) the
   service behaves exactly as before and writes no outbox row. Making it required would change sixteen test files'
   calls for no learner-visible gain; LS7's `lesson.step` can require it.
2. **`done` releases the payload too** (§5.4 names `journaled` and `settled`): a control action carries no words, and
   its row becomes a tombstone like the others.
3. **Discarding a `pending` input** returns it `discarded` with its words released, so it can never be sent again.
4. **A replacement of a `pending` input** (a check answer edited after its grading failed, sent under a new id with
   `replaces`) returns the predecessor `replaced` and releases it when the replacement is journaled; `replaces` of a
   `returned` input releases its words (§5.4).
5. **`stale_offer`**: a command naming an offer that cannot be decided (the library matched it, or it was unavailable),
   or an offer decided the other way (Add after Skip, Skip after Add). The same decision again is `settled` naming the
   deciding row; *Library tN* on any decided offer is `settled`. A command naming no offer at all stays a plain reply,
   as on main (`topics.offer_decision`).
6. **Learner-visible output** for `stale_revision`: an accepted teacher turn and every row the feed shows that the
   learner did not write (`pose_prediction`, `pose_check`, `check_result`, `check_withdrawn`, `topic_offer`,
   `topic_refused`, `visual`, `close`, `goal_lo`, a probe served, its result, its refusal). The check applies to commands
   too, as §5.2 says. A reply without `based_on_seq` is not checked (older callers).
7. **An opening's refusals**: an outage or a busy lock (`plan_unavailable`, `teacher_unavailable`,
   `grading_unavailable`, `provider_unavailable`, `protection_changed`, `lesson_busy`, `lessons_unavailable`) and any
   non-lesson failure (the route not ready) leave it `pending`; every other `LessonError` before the lesson row returns it
   with that code (`protected` included, so the rare "protected, try again in a moment" is returned, and the learner
   starts again under a new id). A settled opening asked again is answered `lesson_exists`, as the first answer was.
8. **Every close resolves the lesson's other pending inputs** (`budget`, `goal_reached`, a protection change too, not only
   the Close action): §5.3's "every other pending input of the lesson" cannot be used once the lesson is closed. A step's
   own still-pending input caught by such a close (recovery closed the lesson for its budget before the reply was
   recorded) is returned `lesson_closed`, its words kept, and its view says so.
9. **A busy refusal's words are not durable.** §10.2 writes nothing when the lock is busy, so LS2's `not_sent` words stay
   in the app's memory only; the panel says *while LearnLoop stays open* for them and *even if LearnLoop closes* for words
   the outbox keeps.
10. **`known` is a list**, not a map keyed by request id: the wire camel-cases keys.
11. **Returned words go into the panel, not the box** (§5.5 says the box): putting them in the box would overwrite a newer
    draft, which the previous stage's review forbade. LS8 owns the final placement and words. Only a returned **reply**
    is sent again under a new binding; an answer written for a question that moved on (`stale_check`, `stale_probe`,
    `stale_prediction`, `stale_offer`) is kept for copying, because rebinding it would answer another question.
12. **The census**: the outbox's four writers join the primitives of `tests/test_lesson_steps_ls2_census.py`;
    `intake.release` is a taker (shared, bounded); `Intake.acknowledge` is a new `HANDLE` class (an instance method the
    static walk cannot follow; the new behavioural test checks every outbox write against the lock file); the takers'
    test also checks that `take_turn` and `open_lesson` admit inside `_step` and the discard writes inside its hold.

## Deferred, and why

- Today's card for an opening that never opened: built in the review's fix round (item 8 below).
- Words refused as busy across a restart (decision 9).
- The landing gate, the full vitest suite, `cargo check` (two more `sidecar_passthrough!` lines and their handler
  entries, as LS1b's), and a real window: not run.

## Found on the way

- **UX-121** (ledgered, open): after *Teach it anyway* and after a quick question's answer the service reloads the lesson
  without the action's spend gate, so a cap refusal on the next teacher request reads as *the teacher is unavailable*
  instead of a budget close. Found by reading; not reproduced. LS3's reload helper keeps that behaviour on purpose.

## Commands run, and counts

All Python runs in a 5 GB scope at `-n 4`; vitest at 2 workers in a 5 GB scope.

- `scripts/affected_tests.py` selects 826 test files for the changed modules (more with `table_roles.py`), so, as in
  LS2, the directly touched set was run: every test file naming the teacher service, probes, the lesson handler, the
  lesson store or outbox, the teacher or probe fakes, the check door, table roles, the dataset export, the mobile
  allowlist or the desktop RPC contract, the migration tests that subtract 282's objects, and the structural set
  (identity pins, structure ratchets, test layout, architecture, rebuild orchestrator, SQLite file copies, public-tip
  guards, tracked fixture databases): 209 files in four chunks, **3,324 passed, 5 skipped, none failed**.
- The LS3 files (`test_lesson_steps_ls3.py`, `test_lesson_steps_ls3_table.py`, `test_lesson_inputs_migration.py`) and the
  census: 119 passed, and again 119 with `--durable-sqlite` and 119 with `--fresh-connections`.
- `uv run ruff check` clean; `uv run lint-imports --no-cache`: 56 kept, 0 broken.
- Desktop: `npm run typecheck` clean; vitest over 34 files (every lesson screen and view file, the desks' lesson files,
  Today's files, the Lessons place, the copy files, `keymap`, `shellChrome`, `workbenchNouns`, `wb3Words`,
  `attentionBudget`): 852 passed; then `ContinueLessonCard.test.tsx` again after its change (1 passed).
- Vault references regenerated after the source commit (`_scripts/generate_all.py`, its own commit); `db_validate_reference.py`
  (no errors), `desktop_validate.py` (476/476 TypeScript files, 6/6 Rust), `module_validate.py` and `validate_vault.py`
  pass.

## Review and fix round (2026-12-08: "land after fixes", three blockers)

Every item of the adversarial review is fixed; none needed a design change. Each fix has a test, run first against
the tree before the fix (the pre-fix `service.py` and `intake.py`, or the pre-fix `LessonView.tsx`, `lessonRecovery.ts`
and `ContinueLessonCard.tsx`, copied in and back). Several of those runs fail on the new API itself (an export or a
parameter the old code lacks); the reason each test fails for its defect is named where it differs.

| # | Finding | Fix | Test (seen failing first) |
|---|---|---|---|
| 1 (blocker) | `replaces` could release another lesson's words | Under the lock, before the row is written, `intake.replacement_problem`: only a pending or returned input of the same lesson and action, for the same question (the same reference; any reply of the lesson for a reply), may be replaced; anything else is `replacement_refused` with nothing written. `intake.replace` checks lesson and action again before releasing. `replaces` is part of the request's identity hash. The screen's pending-answer keys are per vault, lesson, kind and question (`pendingKey`) | `tests/test_lesson_steps_ls3_bindings.py`: `test_replaces_naming_another_lessons_input_is_refused_and_its_words_are_kept`, `…_another_question_or_a_used_input_is_refused`, `test_the_replacement_relationship_is_part_of_the_requests_identity`, `test_a_replacement_releases_only_its_own_lessons_predecessor_even_unchecked`; `LessonScreen.outbox.test.tsx`: "a pending answer's id is remembered per vault and lesson…" (all failed) |
| 2 (blocker) | An input under a request id could omit its binding and answer a newer question | With a request id the binding is required (`intake.REQUIRED_BINDINGS`: a reply's `based_on_seq`, a prediction's `prediction_ref`, a check's `check_ref`, a probe answer's and Teach it anyway's `probe_ref`); a missing one is `binding_required` before anything is written. Without an id the old optional bindings stand | `test_an_input_under_a_request_id_without_its_binding_is_refused_and_nothing_is_written` (every action), `test_a_resend_of_an_unbound_prediction_can_never_attach_to_a_newer_one` (both failed) |
| 3 (blocker) | "Already answered" settled on the answer text alone, clearing different thinking | `_answered_already` compares the whole normalized submission (answer, thinking, confidence; a probe's answer and confidence); a differing one is `returned` (`stale_check` / `stale_probe`) with its words kept | `test_an_answer_with_the_same_text_but_other_thinking_is_returned_with_its_words_never_settled` (other thinking, other confidence, the same submission settled), `test_a_probe_answer_with_another_confidence_is_returned` (both failed) |
| 4 | Discarding a pending answer left its saved submission active | `intake.release` removes the answer's saved submission in the discard's transaction, only while the saved record still names that request (`model_calls.delete_checkpoint` with the stored record) | `test_discarding_a_pending_answer_drops_its_saved_submission_only_while_it_is_still_that_requests` (a newer submission survives the older request's discard; a close afterwards keeps nothing; failed) |
| 5 | Editing thinking or confidence reused an incompatible request id | The screen keeps the whole submitted answer (`submittedAnswer`: answer, thinking, confidence) per vault, lesson, kind and question; it reuses the id only for an identical input, and any change is a new id with `replaces`. Restoration after a restart matches the whole saved submission | `LessonScreen.outbox.test.tsx`: "after a failed grading, other thinking or another confidence is a new id…", "restoration matches the whole saved submission…" (both failed) |
| 6 | Outbox reconciliation stopped early | One effect drives it: while words are `checking` the outbox is asked for their id, again at the probe poll's cadence (`PROBE_POLL_MS`, the interval LS2 already reuses) while a step works on them; a failed read is retried at the same cadence; while the lesson has no words here its pending and returned words are fetched, and fetched again after each one is resolved (dropped), so the next one shows; nothing is marked done before a successful answer | "a request a step is still working on is asked about again until it resolves", "a failed first outbox read is tried again…", "after one kept input is resolved the next one is fetched and shown" (all failed) |
| 7 | A call without an id could consume a saved submission without acknowledging it | A saved submission keeps the request that saved it when the same submission is sent again without an id (`_submitted_by`, `_owner_of`); the grade's transaction journals that request with the answer row (`_acknowledge_answer`), also when a second window sends the identical submission under another id | `test_a_call_without_an_id_that_sends_a_saved_answer_again_journals_the_request_that_saved_it` (failed) |
| 8 | An opening that never opened had no recovery surface | Today's lesson card (`ContinueLessonCard`) lists, from `lesson.pending_inputs` vault-wide, each opening with no lesson row: *A lesson you started didn't open: "…"*, *Start it again* (a new lesson entry kind, `reopen`, that sends the opening as it was under its own request id: `reopening`) and *Discard* (`lesson.input_release`). Plain words; LS8 may restyle | "Today lists an opening that never opened…", "a suggestion's opening is sent again as the suggestion it was", "the lesson screen started from Today's list sends the opening under its own request id" (all failed) |
| 9 | Automatic closes did not keep an earlier saved submission | `_close` keeps eligible saved submissions unassessed for every close reason (budget, goal reached, protection, the learner's, a contract failure), journaling each one's request with its row in the close's transaction, then returns the remaining pending inputs | `test_a_teacher_close_keeps_an_earlier_saved_answer_unassessed_and_journals_its_request` (goal reached during a help reply; failed: the request was returned `lesson_closed`) |
| 10 | Recovery memory was not scoped to a vault | `lessonRecovery` keys words and reservations by vault and lesson; the app sets the open vault (`App.tsx`, `lessonRecovery.setVault(vaultRoot)`); every asynchronous answer (a step's outcome, an outbox read, a discard) is filed under the vault its request was made in | "unsent words of one vault never show in another holding the same lesson id…", "an outbox answer that arrives after a vault switch is filed under the vault it was asked in" (both failed) |
| 11 | Tests left guarantees partly untested | The cases above; a truly overlapping two-process test on one request id (`test_two_processes_overlapping_on_one_request_id_make_one_request_and_one_row`: A holds the lock in its teacher request, B sends the same id meanwhile, waits, and is answered from A's row: one request, one row); the behavioural census now runs the action matrix (opening, reply, refusal, prediction, a check whose grading failed and its resend, which is taken up again, `readmit`, Continue, a returned answer, Stop, Close, discards) and requires all four outbox writers to be seen under the lock; `test_ls3_9_the_exclusion_alone_keeps_the_outbox_out_even_were_its_role_exported` gives the table an exported role and checks the exclusion alone keeps it out | the overlap test passes before and after (it pins an existing guarantee); the census matrix fails with the step lock made a no-op (every write "free", `readmit` among them); the exclusion test fails with `lesson_inputs` removed from `CAPTURE_EXCLUDED_TABLES` |

**Decisions on the way.** `binding_required` and `replacement_refused` write nothing (no outbox row): the input was not
accepted, so there is nothing to return; the screen's ordinary answered-failure path keeps the words. A reply in the
test helper `Lesson.step` is bound to the revision the helper last saw, as the screen does; tests of a missing binding
say so (`unbound=True`). The automatic closes now add an unassessed answer turn for a saved, ungraded submission
(learner-visible in the transcript, *Saved. This answer wasn't graded.*); no grade, attempt or evidence, as UX-115's
close.

**Counts (fix round).** Python, 5 GB scope, `-n 4`: the directly touched set again with the new file (210 files):
3,337 passed, 5 skipped, none failed; the LS3 files and the census (132 cases) also with `--durable-sqlite` and with
`--fresh-connections`, 132 passed each. `ruff check` clean; `lint-imports --no-cache` 56 kept, 0 broken. Desktop:
`npm run typecheck` clean; vitest at 2 workers over 37 files (the earlier 34, `LessonScreen.outbox.test.tsx`,
`App.shell.test.tsx`, `App.lessonSuggestion.test.tsx`): 884 passed. Not run: the landing gate, the full vitest suite,
`cargo check`, a real window.

## Second review and fix round (2026-12-08: six items fixed, five partly; two new blockers)

Each fix has a test, run first against the tree before it (the previous tip's files copied in and back); where a test
pins something that already held, it is said.

| Item | Change | Test (seen failing first) |
|---|---|---|
| B1 (blocker): an edited answer could not be retried unchanged | The screen remembers, per vault, lesson, kind and question, the complete request a saved answer was sent as (its id, binding, words and `replaces`) and resends it verbatim for the same submission; any change is a new request replacing it. Restoration after a restart rebuilds that complete request from the outbox row (`inputFromRow`, shared with the panel's restore) | `LessonScreen.outbox.test.tsx`: "a check: A fails, an edit sends B replacing A, B fails, the unchanged Submit sends B exactly and succeeds", the same for a quick question (another confidence), "after a restart, a saved replacement answer is sent again verbatim, its replaced input named" (all three failed: B was resent without `replaces`) |
| B2 (blocker): the lesson overlay survived a vault switch | `App.tsx` unmounts the lesson overlay in the same synchronous step that drops the old vault's snapshot (`flushSync`), and `resetShellForVault` clears it too; the store's vault generation moves on every change of the open vault, and a lesson view drops any answer (a step's or a read's) that arrives after that change, while words a late failure leaves are still filed under the vault they were sent in | `src/app/App.lessonVault.test.tsx`, through the App's real transition (the menu's *Open another library*): the overlay is gone and never mounted in the new vault (failed); "a step's late answer from before a vault change is not shown" (failed); the late outbox-answer test now asserts vault A's resulting state (returned, with its disposition, under A's request id) |
| B3: a refused replacement stayed attached to its predecessor | On `replacement_refused` the screen forgets the remembered predecessor for that question, keeps the fields, reads the lesson again, and the next Submit is a new input of its own, sent only on the press | "a refused replacement forgets the input it named, keeps the fields, reads the lesson, and the next Submit is new" (failed) |
| B4: identical submissions under two ids could lose an owner | `_acknowledge_answer` journals, in the transaction that records the answer (its grade, its budget refusal, or its keeping unassessed at any close), every pending input of the lesson holding that very submission for that question, besides the action's own | `tests/test_lesson_steps_ls3_bindings.py`: `test_identical_submissions_under_two_ids_are_both_journaled_when_the_answer_is_graded[legacy, retry_b, retry_a]` (legacy and retry_b failed; retry_a already held, because the saved record then named B), `…_when_a_close_keeps_the_answer` (failed: A returned `lesson_closed`) |
| B5: Today offered unusable actions for live and refused openings | Today distinguishes an opening still being set up in another window (said so, nothing offered, read again at the diagnosis poll's cadence until it settles), one stopped before it existed (*Start it again* under the same id, *Discard*) and a refused one (its words kept for copying, *Discard*, no same-id restart; a new start is a new request) | "Today: an opening still being set up elsewhere…", "Today: a refused opening keeps its words…" (both failed) |
| B6 | Not a defect: no vault holds rows written by the first-round code (LS3 has never landed), so no request id predates the identity hash's `replaces` | — |
| Census | The behavioural census adds a quick question's answer, Teach it anyway on one being prepared and a topic command (*Skip tN*), each under a request id; the watcher now checks the lock file of the database the writer's connection is on | `test_ls2_8_every_outbox_write_of_probe_answers_teach_anyway_and_topic_commands_holds_the_lock` (passes; like its sibling it fails with the step lock made a no-op) |
| Two processes | The overlap test now uses a check answer, whose input stays pending until its grade, and a B-side handshake: B writes a marker when it tries to take the lesson lock; the test waits for it while A holds the lock in its grader, checks B has not finished, then releases A; one grading request, one row. (A reply is journaled before its teacher request, so B is then answered from the row at once; that is correct and was what the first version of the test saw.) | passes; it pins a guarantee that held |
| Automatic close | `test_a_protection_close_keeps_a_saved_probe_answer_with_no_attempt_grade_or_evidence`: a quick question's answer saved and ungraded, the vault's protection changes, Stop closes with `protection_changed`; the answer is kept unassessed with its request journaled; no `practice_attempts`, `grading_evidence`, `raw_grade_events` or `blind_grade_records` row; the shadow rebuild's learner-state diff is the same before and after the close | passes (item 9 of the first round already held) |
| Screen key | "a pending answer of one lesson is never reused by the same question of a fresh lesson in the same screen", through the screen (a protection-changed close, *Start a fresh lesson*, the same check ref) | failed against the first round's screen |

**Known cost, left as it is.** An identical answer whose only difference is the confidence tap is returned (it is not
the same submission), so the learner acts on it again even though the words match; the full-submission rule was chosen
over silently dropping the differing confidence.

**Counts (second round).** Python, 5 GB scope, `-n 4`: the directly touched set (210 files): 3,343 passed, 5 skipped,
none failed; the LS3 files and the census (138 cases) with `--durable-sqlite` and with `--fresh-connections`: 138 passed
each. `ruff check` clean; `lint-imports --no-cache` 56 kept, 0 broken. Desktop: `npm run typecheck` clean; vitest at 2
workers over 39 files (the earlier 37, `App.lessonVault.test.tsx`, `App.today.test.tsx`): 920 passed. Not run: the
landing gate, the full vitest suite, `cargo check`, a real window.
