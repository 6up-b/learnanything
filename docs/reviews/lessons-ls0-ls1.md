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
| An unknown outcome never refills the box (LS0-2) | After a reply, a prediction, or a check or quick-question answer whose outcome the desktop host could not confirm (`sidecar_timeout`, or any rejection whose `details.outcome` is `unknown`: a broken pipe, a reaped sidecar), the words are not put back in the box and not sent again; the lesson is read at once. The words then stand in a panel until the lesson shows them recorded or the learner presses *Discard* (the fix round's states below). A step the sidecar answered with a failure still puts its words back in the box, as before | see the fix round's table |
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
| (c) The close reads inside its transaction | `_close` read the lesson's closed state, its partial receipts (from the action's start), its check rows and its open check before its `BEGIN IMMEDIATE`; a partial receipt another process committed during the recap was committed again by the close (its receipt listed the node's check as its own, not as the partial receipt's), and a close by another process made the second close fail with `UNIQUE constraint failed: lesson_receipts.lesson_id` | inside its transaction, first, the close re-reads the lesson's recorded state (`_reread_ledger`: every `LessonState` field rebuilt from the ledger, the open check and prediction included since the fix round; only the action's spend gate is kept; on the close's own connection, its caller's writes included); a lesson closed meanwhile returns at once, writing nothing; every decision after (the vault reload, landed nodes, shown items, `committed_before`, kept answers, the receipt) reads the refreshed state | `test_ls1_3_a_partial_receipt_committed_during_the_recap_is_not_committed_again`, `test_ls1_3_a_close_by_another_process_during_the_recap_is_not_closed_twice`, `test_ls1_3_a_question_made_ready_during_the_recap_is_retired_once`, `test_ls1_3_an_answer_saved_by_another_process_during_the_recap_is_kept_unassessed` (each with a real second process, `subprocess`, committing while the teacher fake writes the recap) |
| (d) The usage row in `finally` | `_teach`'s `finally` appended the action's `usage` row; when the action was already failing (the teacher unavailable) and that append also failed (a busy database), its `OperationalError` replaced the teacher's failure | any failure of the action is kept; the usage append (`_append_usage`) raises its own failure only when the action succeeded; otherwise it is logged and chained onto the action's failure as a note (`add_note`), which is what the learner is told. The budget path (which handles the failure and closes) is unchanged | `test_ls1_4_a_busy_usage_append_raises_the_teachers_failure` (a counted blank turn, then a correction that fails; the usage append raises `database is locked`) |

**Where the spec and the code disagreed (the code wins).** §2.3 and §13.2 say the close reads "probe statuses" before its
transaction. On main it already read them inside it: `_close_te2` runs inside the close's `atomic()` and reads the turns on
its pinned connection, so a `probe_ready` another process committed before the close's `BEGIN IMMEDIATE` was seen and its
probe retired, item and all. `test_ls1_3_a_question_made_ready_during_the_recap_is_retired_once` passes at the base and pins
it. The rest of (c) (closed state, partial receipts, check rows, the turns behind landed and shown items) was read outside
and is fixed. The spec's invariant LS1-3 is met for both.

## Fix round after the adversarial review (2026-12-08: "land after fixes", three blockers, four majors)

The review's checked-and-fine list stands (no automatic resume on mounts, the registry rollback, the one-transaction
replace, receipts under `BEGIN IMMEDIATE`, the usage change). Each finding, its fix and its test
(`LessonScreen.continue.test.tsx` unless named):

| # | Finding | Fix | Test |
|---|---|---|---|
| 1 (blocker) | A desk opening that failed, or whose outcome was unknown, was sent again by itself when its window came back (the host deleted the failed turn, so the remounted `open` entry sent a new opening: a second lesson and payment) | `LessonDesk.shareOpening` keeps a failed turn for every later view of the opening; only `again` (the learner's press) replaces it; `dropOpening` forgets it. An opening whose outcome is unknown shows *This lesson may have started.* (*LearnLoop lost contact while starting it, so it may or may not have begun. Starting it again can start, and pay for, a second lesson.*) with *Start it again*; an answered failure shows its *Try again*, which now passes `again` | "an opening whose outcome is unknown is shown again when its window comes back, and sent again only on a press" (timeout on open, window closed, brought back: no second `open` until the press); "an opening that failed outright stays failed …" |
| 2 (blocker) | Unresolved words could vanish without *Discard*: a new Send replaced the panel, a Send again that failed cleared it, and Back or a closed window lost the view's copy | (i) **blocked, not separate entries** (the simpler): while a lesson has unresolved words, Send, Say it and Submit are disabled and the panel says *Nothing else is sent in this lesson until you send these words again or discard them.* (ii) Send again resolves the words only on its answer; an answered failure or another unknown outcome keeps them. (iii) The words live outside the view, in an app-level in-memory store keyed by lesson (`screens/lessonRecovery.ts`): Back, a closed desk window and a remount keep them. Quitting LearnLoop loses them: that is LS3's durable input; the panel says so in one line, *Kept until you send or discard them, while LearnLoop stays open.* | "(i) while the words stand an ordinary Send cannot replace them …", "(ii) Send again that fails with an answered error keeps the panel and the words", "(iii) the words outlive the view …", "a desk window removed and brought back keeps the words too" |
| 3 (blocker) | `_close` refreshed turns and checks but kept the action's stale `open_check`, so a check posed and answered (grade failed) by another process during the recap was not kept unassessed (UX-115) | `_reread_ledger` now refreshes every field `load_state` rebuilds from the ledger (audited: `_keep_saved_answers_unassessed` reads the open check, the probe from the turns and the saved submissions; the close and its receipt read the lesson row, brief, book, turns, checks, plans, partial receipts, minted items, landed nodes and forecasts), keeping only the action's spend gate | `tests/test_lesson_steps_ls1.py::test_ls1_3_an_answer_saved_by_another_process_during_the_recap_is_kept_unassessed` (a second process poses the check and saves the answer while the recap runs: one unassessed answer turn, with the close's reason, one close, one receipt, no submission left) |
| 4 (major) | Send again could add a second copy of a reply the lesson had already recorded | The panel waits for a lesson read made after the unknown outcome (*Checking whether it reached the lesson…*; nothing offered yet). Recorded is read from the lesson's own state: more learner entries than when the words were sent, and `awaitingTeacher`. Then the panel says *Your words reached the lesson.* and offers *Continue* (asks the teacher about the recorded step; one Continue on screen) instead of Send again. Recorded and already answered: resolved, nothing shown. Otherwise Send again stays, and its words say *sending it again adds a second copy to the conversation and asks the teacher, and pays, a second time* | "a reply the lesson recorded and that waits for the teacher offers Continue instead of Send again", "… already answered is resolved …", "nothing is offered until the lesson has been read …", the two `LS0-2` reply cases |
| 5 (major) | A resent prediction could answer a different prediction (the server attaches it to whatever is open) | Each unresolved step keeps the question it answers (a prediction's node and prompt, a check's or quick question's ref). When the read shows a different (or no) open question, the panel says *The question has moved on.*, keeps the words selectable for copying, and offers only *Discard* | "a prediction whose question moved on …", "a prediction whose question is still open can be sent again", "a check answer whose check moved on …" |
| 6 (major) | With lessons off, a restored desk lesson offered Continue and Stop (both refused) and no model-free Close | `LessonsHost.lessonsOff` (DeskShell sets it when the app hands the desks no `lessons`, i.e. lessons are off); `LessonPaper` shows a restored lesson read-only, as the Lessons page does (UX-112) | "with lessons off a desk's restored lesson is read-only: no Continue or Stop, the model-free Close" |
| 7 (major) | A failed lesson read (first or recovery) left no way back: an empty lesson, or an old view without Continue | Any failed read shows *Couldn’t read this lesson just now.* with *Read it again* (a lesson read, no model); unresolved words stay visible meanwhile (in their *checking* state); a read that then succeeds shows the waiting step's Continue or the recorded state | "a failed first read offers Read it again …", "a failed recovery read keeps the words visible …" |

**Deferred to LS3, and why.** What the screen does here is an interim on evidence the screen can see. LS3's outbox does it
exactly: (a) words that survive quitting LearnLoop (a durable `lesson_inputs` row; here they are in memory only);
(b) acknowledgment by request id in the transaction that records the step (here "recorded" is read from a count of the
learner's entries and `awaitingTeacher`, which another window's reply sent at the same moment could confuse); (c) the
server-side binding of a prediction, check or quick-question answer to the question it was written for (`prediction_ref`,
`stale_prediction`; checks and quick questions already carry their refs, a prediction does not), so a resend can never
attach to another question (here the screen withholds the resend when it sees the question changed); (d) `stale_revision`
for a free reply sent past new output.

**Fail-first (fix round).** Python: the new LS1-3 case failed at `5e0eae93ff` (`the saved answer is not in the
transcript`). Desktop: with the first round's `LessonView.tsx`, `host.ts` and `LessonPaper.tsx`, 17 of the file's 29
cases failed and 12 passed (the six LS0-1 cases, the recogniser, Discard, the outright failure, the three LS0-3 cases).

**Counts (fix round).** Python: the 9 LS1 cases pass; the directly touched set and the structural set (116 files) were run
again: 2,423 passed, 5 skipped, at `-n 2` in a 3 GB scope; `ruff check` and `lint-imports --no-cache` clean. Desktop: `npm run typecheck` clean; vitest 134 passed in the 14 lesson files and 1,508 passed in 130 files (all of
`screens/desks`, `copy`, and the source-scanning tests). A TypeScript file was added (`screens/lessonRecovery.ts`): the
desktop validator's counts are 476 files, 446 entry-reachable, 482 active.

## Second review of the fix round (2026-12-08: findings 1, 3, 7 fixed; 2, 4, 5 held in one window only; a read-only gap)

Screen only (no Python touched). **One input slot per lesson, shared by every view** (`screens/lessonRecovery.ts`): a view
reserves its lesson's slot before it sends a reply, prediction, check or quick-question answer, and before Send again
or Continue; while a step is in flight in any view, or words are unresolved, every other view holds Send, Say it and
Submit and says *Another window of this lesson is sending a step. Nothing else is sent here until it is answered.* The
reservation ends on the step's answer (an answered failure puts the words back in that view's box) or turns into
unresolved words on an unknown outcome, so two unknown outcomes can never overwrite each other (an opening's shared
identity is the desks' host's one opening turn per opening, already shared by every view of it). **The words' standing
belongs to the entry**: judged from a lesson read (or turn result) that started after the unknown outcome (the store
orders them by ticket), stored with the facts it was judged from (`judgedFrom`: learner entries, `awaitingTeacher`, the
open question), so every view, including one mounted later before its own read returns, shows the same panel and the
same actions, and no view enables Send again or Continue from its own older read; a newer read by any view re-judges it
for all. **Read-only (lessons off)** keeps the words selectable and *Discard* usable; only Send again and Continue are
withheld, with *Lessons are switched off, so these words can’t be sent. Copy them or discard them.* Tests
(`LessonScreen.continue.test.tsx`): "two views of one lesson: while A's step is in flight B cannot send; A's unknown
outcome shows A's words in both", "… the words' standing is the entry's …" (recorded, with a third view mounted later),
"… a prediction whose question moved on is withheld in the view that still shows the old one", "with lessons off
unresolved words stay visible with Discard …". Fail-first against the previous round's `LessonView.tsx` and
`lessonRecovery.ts`: all 4 failed (B's Send enabled; B showing `unconfirmed` where the entry was judged `recorded` and
`moved_on`; the read-only case on the store's changed API, where the old code's `!readOnly` gate hid the whole panel), 29
passed. After: `npm run typecheck` clean; vitest 33 in the file, 1,593 passed in 138 files (lesson screens, all of
`screens/desks`, Today's lesson cards, `lessons`, `copy`, `retryWiring`). No file added this round, so the validator's
counts stand. Still LS3's: words that survive quitting, and exact acknowledgment by request id.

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
