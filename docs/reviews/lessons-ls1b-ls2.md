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
