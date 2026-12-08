# Lesson steps in the background, LS1b and LS2: the typed goal off the loop, and the lesson lock

Branch `lessons/ls1b-ls2`, from `origin/main` at `d1725e2642` (LS0 and LS1 landed). The design is
[spec_lesson_steps_background_v1.md](../specs/spec_lesson_steps_background_v1.md) (revision 4): §13.3 (LS1b), §7 and §13.4
(LS2), §2 (what exists), §14 (order). **No migration, no algorithm tag, no config key, no kill switch.** The only new
persisted thing is the lock file `lesson-step.lock` beside the database. No identity pin or golden moved
(`tests/test_identity_pins.py` and `tests/test_structure_ratchets.py` pass unchanged). Nothing of LS3 or later is built.

## LS1b: `lesson.goal` off the serial loop

| Item | What it does now | Where |
|---|---|---|
| `lesson.goal` | Answers at once with a polled job (`{requestId, status, done, result, error}`): C0b's resolver runs on a thread the context owns (`polled_jobs`), with the vault and repository the request had open. It writes what the synchronous call wrote (the resolution and its ledger verdict), nothing else: no lesson row, no lock. A refusal before any call (exam words, lessons off) is the job's failure with the same code and words; lessons off is refused on the request itself, as before | `src/learnloop_sidecar/handlers/lesson.py` |
| `lesson.goal_job` (new, desktop only) | Reads the job at once, never waits: `running`, `done` with the resolution, `failed` with the error, `expired`, or `job_not_found` (another vault open, or a restart) | same; the Tauri passthrough in `commands.rs` and `main.rs`; the check door's `OPEN` list |
| The id | Client-minted `requestId` (required), remembered for the sidecar's life as `companion.ask`'s: the same id with the same words answers the same job (one resolution), with other words `request_reused` | same |
| The goal box | Mints one id per *Find*, polls through the app's one poller until the job is done, then shows the topics; a failed job or `job_not_found` ends the wait with its words; leaving the screen or a new *Find* stops the poll | `apps/learnloop-tauri/src/screens/LessonView.tsx`, `api/client.ts`, `api/dto.ts` (`LessonGoalJobDto`) |

**The review focus, a vault switch during the job.** The job belongs to the vault it started in (`polled_jobs`' own
guarantee): a switch interrupts it (its next model request is refused by the job's gate), its result is not delivered
(`failed`, `interrupted`, when its vault is opened again), a poll from the other vault answers `job_not_found`, and a
resolution its already-sent request returns is written into its own vault only. The handler touches no context state
(no reload, no worker wake), so nothing of the next vault is affected.

| Invariant | Test (`tests/test_lesson_steps_ls1b.py` unless named) | Seen failing first |
|---|---|---|
| LS1b-1 `rpc.ping` and a Today read answer while the resolver is blocked (default, through `serve()`) | `test_ls1b_1_ping_and_a_today_read_answer_while_the_resolver_is_blocked` (drives `server.serve` with a line generator; the Today read is `lesson.open_lessons`; asserts both were answered while the resolver was held, then that the poll returns the resolution and one resolution row was written, no lesson) | yes: against the base handler (patched only to accept `requestId`) the loop sat in the resolver until its bounded wait expired, and the polls never found a job |
| The vault switch | `test_ls1b_a_vault_switch_during_the_job_keeps_the_job_its_own_vaults` | not run against the base (the base has no job) |
| One job per id | `test_ls1b_the_same_request_id_answers_the_same_job_and_other_words_are_refused`; refusals: `test_ls1b_a_refusal_before_any_call_is_the_jobs_failure_with_its_words` | n/a (new behaviour) |
| The goal box polls | `LessonScreen.te2.test.tsx`: "LS1b: the goal box sends one request id, polls the job until it is done, …", "LS1b: a goal job that failed ends the wait …"; the four typed-goal cases there now answer with a done job | yes: with the base `LessonView.tsx` all 6 failed, the 3 other cases passed |

`tests/test_teacher_te2_sidecar.py` was updated (it called the synchronous handler) and pins `lesson.goal_job` desktop
only.

## LS2: ownership

### What was built

- **`src/learnloop/teacher/step_lock.py`** (new): one `flock` on `lesson-step.lock` per database however spelled,
  released on close, exit and process death, never on a timer. `acquire(repository, mode, wait_s, kind, lesson_id,
  request_id, token, cancelled)` and `hold(...)`: exclusive or shared; `wait_s` 0 (non-blocking), a bound, or None (wait,
  asking `cancelled` between tries). Raises `LessonBusy` (with the holder's words), `StepLockUnavailable` (the file
  cannot be opened) or `LockOrderViolation`. `running_step(sqlite_path)` reads the holder only after a failed
  non-blocking shared attempt. `background_capable()` is false without `fcntl`. `ADMISSION_WAIT_S` is §16's
  `admission_wait`, the connection's `busy_timeout` (`db.connection.BUSY_TIMEOUT_MS`); the polling interval is the vault
  mutation lock's own. No other constant.
- **The takers (§7.2) that are LS2's**: `service.take_turn` (every action, Close included) and `service.open_lesson`
  hold it exclusively for the whole action, bounded by the admission wait (`lesson_busy`, retryable, nothing written,
  `details.step` names the holder); the lesson's state, and so `_spent_usd` and the spend gate built from it, is read
  under it (`_take_turn`, `_open_lesson` are the old bodies). Both take an optional `token` (re-entrancy by token, for
  LS7's handoff).
- **The read-only view (§7.4)**: `service.view_lesson` takes it exclusively without waiting; without it, `view(...,
  writes=False)` runs no recovery, no `finish_recorded`, no probe serve (a ready or served probe reads *A quick question
  is waiting*, `probes.WAITING_FOR_STEP`), and the view carries `step: {running, lesson_id, kind}`. With it, main's view
  (which now also carries `step` with `running: false`).
- **`working` on `lesson.list` and `lesson.open_lessons`** (`service.working_lesson`): true on the lesson a step is
  running on. The phone's reduced `lesson.open_lessons` payload is unchanged.
- **The probe worker (§7.5)**: `followup_run/lesson_probe.py` generates with no lock, then everything it writes into the
  lesson (the item's persist, `probe_ready`, every `probe_refused`) waits for the shared lock holding nothing else, and
  `probes.record_ready` / `record_refused` take a `terminal` callback that writes the generation job's terminal state in
  their own transaction. `run` and `refuse` return whether they wrote it; `followup_run/jobs.py` settles the job itself
  only when they did not. A worker stopped while waiting (`StepWaitCancelled`) leaves the job leased and non-terminal
  (its lease expires, it runs again); an unopenable lock file ends the job `failed` (`lesson_lock_unavailable`), a
  job-table write only.
- **The order (§7.3)**: `step_lock.check_order` refuses inside a transaction of the repository (its `atomic()` or an open
  transaction on its pinned connection), inside the vault mutation lock (`vault_lock.held_by_this_thread`, new) or the
  completion lock (`completion_lock.held_by_this_thread`, new). A second acquire on a thread that holds the lock without
  its token is refused rather than waiting on itself.
- **The scoped guarantee (§7.6)**: without `fcntl` the lock is an in-process readers-writer lock and
  `background_capable()` is false (nothing consumes it until LS7); an unopenable file refuses every holder (writers say
  *Lessons can't be changed on this vault right now*, code `lessons_unavailable`) and views are read-only
  (`step.unavailable`).
- Desktop DTOs: `LessonViewDto.step`, `OpenLessonDto.working`, `LessonSummaryDto.working` (optional). No screen change:
  a `lesson_busy` refusal is an answered failure (the words go back in the box with its line); LS8 words the states.

### Invariants and their tests

`tests/test_lesson_steps_ls2.py` (children in `tests/lesson_steps_ls2_helpers.py`: each a real second Python process with
its own connections and its own open of the lock file):

| Invariant | Test | Kind | Seen failing first |
|---|---|---|---|
| LS2-1 two sidecars resuming one pending turn: one request, one turn, one reservation | `test_ls2_1_two_sidecars_resuming_one_pending_turn_send_one_request[waits]` (B waits for A's step, then finds nothing pending) and `[refused]` (A holds past B's admission wait: B `lesson_busy`); a metered teacher, so each request writes a `spend_reserved` row | subprocess (two) | yes, both: with the step's lock disabled the teacher log read `['A', 'B']` |
| LS2-2 SIGKILL of the holder frees the lock at once | `test_ls2_2_sigkill_of_the_holder_frees_the_lock_at_once` (a real `SIGKILL`; one non-blocking attempt succeeds right after `wait()`) | subprocess | no: it tests the new lock primitive itself, which has no base form |
| LS2-3 a view while another process holds the lock writes nothing; the next holder writes the owed result once | `test_ls2_3_a_view_while_another_process_holds_the_lock_writes_nothing_and_the_next_holder_writes_once` (a whole-database dump compared; the owed result is a ready quick question's first serve; also `working` on both lists) | subprocess | yes: with `view_lesson` not taking the lock, the view wrote the serve's rows (`generated_probe_burns`, `probe_served`) |
| LS2-4 a probe generated while a step runs commits item, `probe_ready` and the job's terminal state after the step, once | `test_ls2_4_a_probe_generated_while_a_step_runs_commits_after_the_step_once` (the worker in another process authors during a real `take_turn`; during the step: no `probe_ready`, job `leased`, no item; after: one each, job `done`, nothing left to run); `test_ls2_4_probe_ready_and_the_jobs_terminal_state_commit_in_one_transaction` (a failing terminal write rolls `probe_ready` back) | subprocess; default | yes, both: without the shared lock the worker committed during the step; with the terminal written apart, `probe_ready` stood without it |
| LS2-5 the acquire refuses inside a transaction, the vault lock or the completion lock | `test_ls2_5_the_acquire_refuses_inside_a_transaction_the_vault_lock_or_the_completion_lock` (also: the right order passes, a token re-enters, a missing token is refused, a shared token never covers a step); `test_ls2_5_a_lesson_step_inside_a_transaction_is_refused_before_it_writes` | default | yes, both: with `check_order` disabled, `DID NOT RAISE` |
| LS2-6 without `fcntl` the background capability is off | `test_ls2_6_without_fcntl_background_is_off_and_the_lock_is_in_process_only` (simulated: `step_lock.fcntl = None`; another thread is refused; no file is made; a lesson still runs) | default (simulated) | no: new primitive |
| LS2-7 an unopenable lock file refuses writers and held requests | `test_ls2_7_an_unopenable_lock_file_refuses_writers_and_held_requests` (a directory at the lock path: reply, Close and an opening refused `lessons_unavailable`; the view read-only and writing nothing; a shared acquire refused; the probe worker writes nothing and its job ends `failed`) | default | yes: with the step's lock disabled the writers wrote |
| LS2-8 the census | `tests/test_lesson_steps_ls2_census.py` (four tests, below) | static | n/a |

The fail-first runs disabled each mechanism in the finished tree (the step's lock a no-op, `view_lesson` without the
lock, `check_order` off, the worker without the shared lock and with the terminal written apart): 8 of the 10 cases
failed, each for the reason above; LS2-2 and LS2-6 passed, as they test the new primitive.

### The census (LS2-8) and the order over indirect callers

`tests/test_lesson_steps_ls2_census.py` builds a static call graph of `src/` (calls and references, resolved through
each module's imports; nested functions and classes belong to their top-level function, which is how the spend gate's
reservation rows, written from a nested class's `admit`, are followed to `_lesson_spend` and the steps). From every
lesson writer (`lessons.append_turn`, `insert_lesson`, `close_lesson`, `insert_receipt`, `insert_partial_receipt`) it
walks up to the roots and fails on a root that is neither a **taker** (`take_turn`, `open_lesson`, `view_lesson`, the
probe worker's `run` and `refuse`) nor **later** (a writer whose hold a later stage adds, with the stage). It found 47
functions on such paths, all under the five takers or the one later row. A second test checks the takers hold the lock
around their writes (the steps' bodies inside `_step`, the view's acquire before its recovery, every probe report inside
`_shared`). A third walks up from every taker to the roots (the sidecar's `lesson.turn` and `lesson.view` handlers, the
follow-up job runner up to the post-attempt worker) and finds no call made inside `atomic()`, the vault mutation lock or
the completion lock: the order of §7.3 holds over the indirect callers the static graph sees, and the runtime assertion
backs what it cannot see (instance methods, callbacks stored and called later).

The census lists lesson writers only. §7.2's sentence also names attempt and answer writers (§6.1) and item writers
(§9); those censuses are LS6's and LS5's scope (§13.7, §13.8) and will extend this file's classes.

### Decisions on the way (small clarifications, recorded here)

1. **Boundaries stay as on main.** `write_partial_receipt` (TE8a boundaries) does not take the lock in LS2: without
   LS6's durable debt, a boundary that met a step would have to wait (blocking Today) or drop its receipt. It is the
   census's one `LATER` row (LS6). So a boundary can still write a partial receipt during a step, as on main.
2. **Only exclusive holders write words**; a shared holder clears words a killed step left (no exclusive holder can
   coexist with it), so a reader never names a dead step. `step.running` is true only when an exclusive holder's words
   say so: a view refused by the probe worker's short shared hold is read-only with `running: false`.
3. **A same-thread re-acquire without the token is refused** (`LockOrderViolation`), never a self-wait.
4. **A late probe persists no item.** Main already checked "still preparing" before persisting; that check now runs
   under the shared lock, so nothing is persisted for a probe retired while the model wrote or while the worker waited.
   `record_ready`'s own late path (retire the item) stays for the race it guards.
5. **`step` on the view** is the spec's name; on `lesson.list` and `lesson.open_lessons`, `step` already means the plan
   position ("Step k of n"). The two never meet in one DTO today; LS8 should keep them apart.
6. **An opening's words name no lesson** (`lesson_id` is minted inside the opening), except a router suggestion's Start,
   whose lesson id is known.
7. `lesson_busy` is retryable; `take_turn` marks `retry: "repeat"` on `lesson_busy` and `lessons_unavailable` (nothing
   was recorded).

### LS1's tests that LS2 changed

Three LS1-3 cases had another process write the lesson while the recap was written. Since LS2 that cannot happen, so the
cases now pin the new behaviour (`tests/test_lesson_steps_ls1.py`): another process's Close and its turn are refused
`lesson_busy` with nothing written (one close, one receipt); the worker's report, authored during the recap, waits and
then finds its probe retired and writes nothing (no `probe_ready`, one `probe_retired`). The partial-receipt case is
unchanged (boundaries are LS6's). The close's in-transaction re-read (LS1 (c)) stays: it still guards the boundary case.

### Found on the way

- **UX-119** (ledgered, open): a death between the probe item's persist and its `probe_ready` leaves an orphan item, as on
  main (§7.5 names it as ledgered; no row existed).
- A worker waiting longer than its lease (`LEASE_SECONDS`, a step wedged for over 15 minutes) can be re-leased by another
  process, which generates again (subscription only); its report then finds the probe ready and retires its own item.
  The spec lists lease behaviour under long waits as not determined; nothing is lost or served twice.

## Commands run, and counts

All Python runs in a 5 GB scope at `-n 4` at most; vitest at 4 workers in a 5 GB scope.

- LS1b: the 4 LS1b cases and `test_teacher_te2_sidecar.py` (7 passed); the directly touched set (every test file naming
  `lesson.goal`, the check door, the lesson handler or the polled jobs, plus the RPC contract, the mobile allowlist,
  identity pins, structure ratchets, architecture and test layout): 29 files, 1,115 passed. Vitest: the three goal-box
  files (16 passed), then the lesson files and the source-scanning files (`copy/*`, `retryWiring`, `keymap`,
  `shellChrome`, `attentionBudget`, `wb3Words`, `workbenchNouns`): 23 files, 572 passed. `npm run typecheck` clean.
- LS2: `tests/test_lesson_steps_ls2.py` and the census: 14 passed; with `--durable-sqlite` and with
  `--fresh-connections`, the four lesson-steps files (LS1, LS1b, LS2, census): 27 passed each. The directly touched set
  (110 files naming the teacher service, probes, the probe worker, the follow-up job runner, the vault or completion
  lock, the lesson handler or the teacher fakes; plus identity pins, structure ratchets, architecture, test layout, the
  check door census, the RPC contract, the mobile allowlist, SQLite file copies): 1,338 + 1,422 passed after one fix (the
  structure ratchet caught a line-count rise in `db/repositories.py`; the transaction probe moved into `step_lock`).
  Vitest: 14 lesson and Today files, 134 passed; `npm run typecheck` clean.
- `uv run ruff check` and `uv run lint-imports --no-cache` (56 contracts kept): clean.

## Not run or not verified

- The landing gate (both gates at `-n 8`) and the full vitest suite: left for the orchestrator. `scripts/affected_tests.py`
  selects about 700 files for these changes; only the directly touched sets above were run.
- `cargo check` was not run (the Rust change is one more `sidecar_passthrough!` line and its entry in the handler list,
  checked by `tests/test_desktop_rpc_contract.py`).
- No real window: the goal box was tested in vitest only.
- No run on a host without `fcntl`: LS2-6 simulates it.

## Review and fix round (2026-12-08: "land after fixes", one blocker, seven findings)

Each finding, its fix and its test. Every test below was seen failing first, against the tree before its fix, except the
expired-lease case (no defect found; recorded).

| # | Finding | Fix | Test (seen failing first) |
|---|---|---|---|
| 1 (blocker) | A `lesson_busy` / `lessons_unavailable` refusal took the generic error path: the words went back into the box only if it was empty, so a newer draft, or a view left during the admission wait, lost them | The two codes are answered refusals where nothing was written: the words go to the shared recovery store (`screens/lessonRecovery.ts`) as a new state, `not_sent`, with their refusal (`reason`), offered with *Send again* and *Discard* (no Continue). The box keeps any newer draft. A later read never judges `not_sent` words recorded (another window's entry can raise the learner count); only "the question moved on" changes them. Words: *This wasn’t sent: the lesson was busy.* / *The teacher was writing in another lesson or another LearnLoop window, so nothing reached this lesson. Send it again when that’s done, or discard it.*; for `lessons_unavailable`, *Lessons can’t be changed right now…* | `LessonScreen.busy.test.tsx`, 9 cases: a reply with a newer draft typed during the wait, busy again on Send again then Discard, the view left during the wait, a later read with another window's entry, the unavailable wording, a prediction, a check answer, a quick-question answer, two desk windows. All 9 failed on the previous `LessonView.tsx` and `lessonRecovery.ts` |
| 2 | A quick question shown `waiting` because of the lock was never read again, and said "asked on the lesson screen" on the lesson screen | The read-only view marks it `held_by: "lesson_lock"`; the screen (not a desk window) reads the lesson again at the probe poll's cadence until a view with the lock serves it, whether the holder is a step or a short shared holder (`step.running` false). The poll re-arms on every read. The words: *A quick question is waiting. It appears here as soon as the teacher has finished writing.*, no "lesson screen" button. A desk window's waiting is unchanged | `LessonScreen.te2.test.tsx`: "LS2: a question held back by the lesson lock …" (failed: one read, no re-read); "LS2: a desk window's waiting question keeps its own words and does not poll" (guards the unchanged case) |
| 3 | A `writes=False` view still wrote through figure presentation: a sketch made under an older engine was verified again and its verdict appended to `judgment_ledger` | `view(writes=False)` carries the policy to `_figure_entry` and `visuals.lesson_view(reverify=False)`: a sketch still owed its verification in this process (`figures.view.sketch_reverification_pending`) is withheld for now (no figure, never its stale check lines); the next view with the lock verifies it, records the verdict once, and shows it. The exclusive view's verification time (each stale sketch within the verifier's own budget, no whole-view budget, writers excluded meanwhile) has no natural bound to derive: ledgered as **UX-120** with the scenario | `tests/test_lesson_steps_ls2.py::test_ls2_3_a_read_only_view_never_verifies_an_old_sketch_again_and_the_next_holder_does_once` (failed: "the read-only view wrote") |
| 4 | A probe whose job ended `failed` with the lock unavailable stayed `preparing` for ever | `probes.reconcile_lock_failures`: under the lock, a lesson step (`_take_turn`) and a writing view record the refusal (`generation_failed`) of a preparing probe whose job ended with `lesson_lock_unavailable`; nothing is generated again | `test_ls2_7_a_probe_stranded_while_the_lock_was_unavailable_is_refused_once_the_lock_is_back` (failed: `'preparing' == 'refused'`) |
| 5 | The final refusal's shared-lock wait ignored the worker's stop; a stop during the sleep was ignored if the next attempt succeeded | Both `_retry_or_fail` callers forward `cancelled` to `lesson_probe.refuse`; `step_lock` asks `cancelled` before every attempt (and the in-process lock likewise) | `test_ls2_5_a_stop_while_the_final_refusal_waits_for_the_lock_ends_the_wait_and_writes_nothing` (real holder process; failed: the wait went on after the stop); `test_ls2_5_a_stop_is_honoured_before_any_attempt_even_with_the_lock_free` (failed) |
| 6 | A token handed to another thread and released there left the acquiring thread's bookkeeping saying it held the lock | Live tokens are tracked in one process-wide registry, each with the process and thread that acquired it; `held_here` asks it, and a release from any thread removes the token. A forked child's release only closes its copy of the descriptor (no unlock), a few lines | `test_ls2_5_a_token_handed_to_another_thread_and_released_there_frees_the_acquiring_thread` (failed: still held here); `test_ls2_5_a_forked_child_releasing_a_token_leaves_the_parents_lock_held` (failed on the previous lock) |
| 7 | Leaving the goal box before the first `lesson.goal` answer registered a poll afterwards | A per-Find generation, ended by unmount and by a new Find: a late answer settles nothing and registers no poll | `LessonScreen.te2.test.tsx`: "LS1b review: leaving the screen before the first answer registers no poll afterwards" (failed) |
| 8 | The census is coverage, not a proof: registries and instance dispatch hide edges; a no-op `_step`/`_shared` kept the static checks green | `EXEMPT` names the writers of lesson-related rows outside the five primitives, with reasons (`episodes.record_intervals`, the delayed-check lifecycle and screen writers, `delayed.commit_checks`; the partial receipt stays `LATER`); a behavioural census checks every lesson write of an opening, the probe worker's report, a writing view's serve and a Close, as it is made, against the lock file (a separate open must be refused) | `test_lesson_steps_ls2_census.py::test_ls2_8_every_lesson_write_happens_while_the_lesson_lock_is_held` (failed with `_step` and `_shared` made no-ops: every write "free"); `test_ls2_8_every_exemption_names_a_function_that_exists` |
| — | Expired lease: the terminal callback's result (`finish_generation_job` fenced on the lease epoch) is ignored | No fix needed. The taken-over report still writes its `probe_ready` under the lock and its terminal write matches nothing; the new lease finds the probe ready, generates nothing and ends the job `done`: one question, one item, no lost or double publication | `test_ls2_4_a_report_whose_lease_was_taken_over_publishes_once_and_the_job_still_ends` (passes on the fix round's tree and on the previous one) |

**Stated limits of the lock and the census** (the review's notes, now explicit):

- The static census does not follow dynamic dispatch (a function stored in a registry or dict and called through it,
  a method called on an instance); the behavioural census and the runtime order assertion are what catch those.
- No fork support: a token is valid in the process that acquired it. A forked child's release only drops its copy;
  an inherited descriptor in a child that outlives its parent would keep the lock (no fork caller exists).
- A live lock file must never be deleted or replaced: a new file is a new inode, and holders of the old one would no
  longer exclude newcomers. Nothing in LearnLoop removes it; the tests that make it unopenable do so before any holder.
- No fairness: `flock` (and the in-process lock) grant in no order, so a stream of shared holders can delay a step's
  admission past its bound (`lesson_busy`), and steps can delay the probe worker's report. With one learner that is
  accepted (§6.1).
- The holder's words remain advisory: written after the lock is taken, read only after a failed attempt.

**Counts (fix round).** Python, in a 5 GB scope at `-n 4`: the touched set (the LS2 set plus every test file naming
the figure view or the teacher's visuals; 120 files) and the four lesson-steps files with the structural set: 1,453 +
1,592 passed. The lesson-steps files (36 cases) also pass with `--durable-sqlite` and with `--fresh-connections`.
`ruff check` and `lint-imports --no-cache` (56 kept) clean. Desktop: `npm run typecheck` clean; vitest at 2 workers,
26 files (lesson screens and views, desks' lesson, the Lessons place, Today, the copy and source-scanning files), 590
passed. Also fixed on the way: LS2-2 left the killed child's pipes open (a `ResourceWarning`). Not run: the landing gate,
the full vitest suite, `cargo check`.
