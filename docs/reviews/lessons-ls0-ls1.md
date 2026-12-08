# Lesson steps in the background, LS0 and LS1: the defects already on main

Branch `lessons/ls0-ls1`, from `origin/main` at `919caf1ee7`. The design is
[spec_lesson_steps_background_v1.md](../specs/spec_lesson_steps_background_v1.md) (revision 4): §13.1 (LS0), §13.2 (LS1),
§2.3 (the defects), §12 (the withdrawn-check words), §18 (the findings each answers). Both stages fix defects that exist
on main today and land alone, before any background execution. **No migration, no algorithm tag, no config key, no kill
switch.** No identity pin or golden moved (`tests/test_identity_pins.py` and `tests/test_structure_ratchets.py` pass
unchanged). Nothing of LS1b or later is built.

## LS0: the lesson screen (`apps/learnloop-tauri/src/screens/LessonView.tsx`)

| Item | What the learner sees now | Tests (`LessonScreen.continue.test.tsx` unless named) |
|---|---|---|
| No automatic resume (UX-118, LS0-1) | Opening a lesson only reads it: Today's *Continue*, the Lessons tab, a desk window that restores a lesson tab, a suggestion's Start that finds its lesson open. A lesson whose step still waits for the teacher says *The teacher hasn’t answered your last step yet.* with a *Continue* button (the screen's one primary) and *Continue asks the teacher now. If LearnLoop closed or lost contact while the teacher was writing, that answer may already have been paid for, so continuing can be paid for a second time.* `resume` is sent only on that press. Not shown while *Try again* stands for the step after an outage, while a step runs, or with lessons switched off (UX-112's read-only lesson still offers only reading and *Close the lesson*) | the six `LS0-1` cases (mount, nothing waiting, desk window, suggestion's Start, lessons off, after an outage); TE5-R8's case in `LessonScreen.test.tsx` and UX-112's in `LessonScreen.readOnly.test.tsx` rewritten from "resumes on mount" to "resumes on the press" |
| An unknown outcome never refills the box (LS0-2) | After a reply or a prediction whose outcome the desktop host could not confirm (`sidecar_timeout`, or any rejection whose `details.outcome` is `unknown`: a broken pipe, a reaped sidecar), the words are not put back in the box and not sent again. A panel says *This may not have been sent.*, shows the words, explains that sending them again asks the teacher a second time, which can be paid for twice, and offers *Send again* (the same input, once, on the press) and *Discard*. The lesson as it stands is read at once, so a step that did reach it shows, and one still waiting for the teacher offers *Continue*. A step the sidecar answered with a failure still puts its words back in the box, as before | the four `LS0-2` cases, the recogniser's case, and "a step that failed outright … still puts the words back" |
| Saved answers fill their fields (LS0-3) | An answer saved before its grade (`openCheck.submitted`, `probe.submitted`, which the sidecar already sent; `submitted` added to the DTOs) comes back in the answer, thinking and confidence fields, so *Submit answer* grades the same text. A field the learner has typed in is never overwritten; only empty ones are filled | the three `LS0-3` cases |
| Withdrawn-check words (§12) | A later check withdrawn because a lesson reply's text covered its answer says *No cold check this time: a lesson reply covered the answer to this question.*, never "the lesson had already shown the answer" (`answer_shown`). A check the screen could not test because the lesson's record could not be read back (`displayed_content_unrecoverable`, before: the general "it couldn’t be set") says *we couldn’t check the question against everything the lesson wrote*. `restates_lesson` says *repeated the lesson’s own words* (before: "what the lesson showed"), by the same rule: never tell the learner unseen material was shown. The Lessons place shows the same sentences (`delayedCheckWords`) | `LessonView.delayedChecks.test.tsx`: the cases table and "a check withdrawn because a lesson reply covered its answer never says the answer was shown" |

Not changed, and why: the in-lesson notice *That reply gave the check's answer away, so the check was withdrawn* (sidecar
copy, about the reply right above it, which the synchronous screen shows at once); a guard failure's kind (§12's "never
always exam") belongs to the held surfaces of LS6 and the screen of LS8, and no LS0 surface words a guard failure as
"exam". The phone and the terminal app send no `resume` (checked: no `awaiting_teacher` reader there).

## LS1: the sidecar

| Item | The defect | The fix | Test (`tests/test_lesson_steps_ls1.py`) |
|---|---|---|---|
| (a) A thread that cannot start | `PolledJobs.start` registered the job and its id, then spawned its thread; a spawn that raised left a `queued` job with no thread for ever, its id remembered (a repeat answered "queued", or `expired` once dropped), and a running slot taken | everything after registration (the grant, the spawn) is in one `try`: on any failure both entries are removed (only if they are still this job's) and the failure reaches the request. This is the registry itself, so every polled-job user has it | `test_ls1_1_a_job_whose_thread_cannot_start_is_not_registered` (through `companion.ask`, `server._handle`'s path: no job, no remembered id, the one slot free, the same id runs fresh); `test_ls1_1_every_registry_rolls_back_a_start_whose_thread_failed[True/False]` (remembering and forgetting registries) |
| (b) Replacing a saved answer | `_save_submission` deleted the old checkpoint on one connection and saved the new one on another: a crash or failure between them left no saved answer | a new store method `replace_model_checkpoint` deletes and inserts on one short connection in one transaction (as `save_model_checkpoint`, under `allow_late_model_records`); the first save is unchanged | `test_ls1_2_a_failure_while_replacing_a_saved_answer_keeps_the_old_one` (fault injected in the insert: the old answer stays, all fields; then the edited answer replaces it, one row) |
| (c) The close reads inside its transaction | `_close` read the lesson's closed state, its partial receipts (from the action's start) and its check rows before its `BEGIN IMMEDIATE`; a partial receipt another process committed during the recap was committed again by the close (its receipt listed the node's check as its own, not as the partial receipt's), and a close by another process made the second close fail with `UNIQUE constraint failed: lesson_receipts.lesson_id` | inside its transaction, first, the close re-reads the lesson's recorded state (`_reread_ledger`: the lesson row, turns, checks, plans, partial receipts and what they imply, on the close's own connection, its caller's writes included); a lesson closed meanwhile returns at once, writing nothing; every decision after (the vault reload, landed nodes, shown items, `committed_before`, kept answers, the receipt) reads the refreshed state | `test_ls1_3_a_partial_receipt_committed_during_the_recap_is_not_committed_again`, `test_ls1_3_a_close_by_another_process_during_the_recap_is_not_closed_twice`, `test_ls1_3_a_question_made_ready_during_the_recap_is_retired_once` (each with a real second process, `subprocess`, committing while the teacher fake writes the recap) |
| (d) The usage row in `finally` | `_teach`'s `finally` appended the action's `usage` row; when the action was already failing (the teacher unavailable) and that append also failed (a busy database), its `OperationalError` replaced the teacher's failure | any failure of the action is kept; the usage append (`_append_usage`) raises its own failure only when the action succeeded; otherwise it is logged and chained onto the action's failure as a note (`add_note`), which is what the learner is told. The budget path (which handles the failure and closes) is unchanged | `test_ls1_4_a_busy_usage_append_raises_the_teachers_failure` (a counted blank turn, then a correction that fails; the usage append raises `database is locked`) |

**Where the spec and the code disagreed (the code wins).** §2.3 and §13.2 say the close reads "probe statuses" before its
transaction. On main it already read them inside it: `_close_te2` runs inside the close's `atomic()` and reads the turns on
its pinned connection, so a `probe_ready` another process committed before the close's `BEGIN IMMEDIATE` was seen and its
probe retired, item and all. `test_ls1_3_a_question_made_ready_during_the_recap_is_retired_once` passes at the base and pins
it. The rest of (c) (closed state, partial receipts, check rows, the turns behind landed and shown items) was read outside
and is fixed. The spec's invariant LS1-3 is met for both.

## Fail-first results (at the base `919caf1ee7`, before the fixes)

- Python, `tests/test_lesson_steps_ls1.py`: 8 cases; 7 failed for the defect each names (LS1-1: the job and its id stayed
  registered in all three; LS1-2: `assert None is not None`, no saved answer; LS1-3 partial receipt: the final receipt's
  entry had no `partial_receipt` mark; LS1-3 close: `UNIQUE constraint failed: lesson_receipts.lesson_id`; LS1-4: the
  `OperationalError` was raised, not the `LessonError`). 1 passed at the base (the ready quick question, above).
- Desktop, with `LessonView.tsx` at the base and the new tests: 15 failed, 34 passed in the four lesson files. In the new
  file 11 of 15 failed (LS0-1 on mount, desk window and suggestion's Start; the recogniser; the four LS0-2 cases; the three
  LS0-3 cases); 4 passed at the base and guard behaviour kept (nothing waiting, lessons off, after an outage, an outright
  failure refilling the box). The suggestion's Start case failed only on the missing *Continue*: that path did not send
  `resume` at the base (`lesson_exists` already only read the lesson). Plus the rewritten TE5-R8 and UX-112 cases and the
  two withdrawn-check cases.

## Counts (after the fixes)

- Python: the 8 new cases pass in the default lane, with `--durable-sqlite` (WAL, `synchronous=FULL`) and with
  `--fresh-connections`.
- The selection: `scripts/affected_tests.py` picks 563 files for `polled_jobs.py`, 656 for `teacher/service.py` and 1,572
  for `db/stores/model_calls.py`, far over the 200-file bound, so I ran the directly touched set: every test file that names
  the polled-job registry, every `test_teacher_*` and `test_lesson*` file, every file that reads model checkpoints or lesson
  submissions, the writer-fence and checkpoint files, and the structural set (identity pins, structure ratchets,
  architecture, test layout, SQLite file copies): 123 files, 2,546 passed, 5 skipped, none failed, at `-n 2` in a 3 GB scope.
- Desktop: `npm run typecheck` clean; vitest (2 workers, 3 GB scope) 120 passed in the 14 lesson files (`LessonScreen*`,
  `LessonView*`, `desks/lesson/*`, Today's lesson cards, `lessons/*`), and 444 passed in the 11 source-scanning and copy
  files (`copy/*`, `workbenchNouns`, `wb3Words`, `retryWiring`, `shellChrome`, `attentionBudget`, `keymap`).
- `ruff check` and `lint-imports --no-cache` (56 contracts kept) clean.

## Not run or not verified

- The landing gate (`-n 8`, both gates) and the full vitest suite: left for the orchestrator's gate. The Python files the
  affected-tests script selects beyond the directly touched set above were not run.
- No real window: the screens were tested in vitest only, not in the Tauri webview or the desks harness; the Continue and
  unsent panels' look beside the mockup is not checked.
- The desktop host's exact rejection shapes are read from `src-tauri/src/errors.rs` and `sidecar.rs`
  (`CommandError::timeout`, `outcome_unknown`, `protocol`, each with `details.outcome = "unknown"`); the tests use those
  shapes, not a live host.
- Ledger: UX-118 is updated (fixed here, not landed) and UX-107's first half is noted as fixed by LS0. The other defects of
  §2.3 that LS0 and LS1 fix had no ledger row (the spec names them by review); I minted none.
