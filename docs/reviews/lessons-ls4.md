# Lesson steps in the background, LS4: paid results

Branch `lessons/ls4-ls5`, from `origin/main` at `65837ad0f5` (LS0, LS1, LS1b, LS2 and LS3 landed). The design is
[spec_lesson_steps_background_v1.md](../specs/spec_lesson_steps_background_v1.md) (revision 4): §8 (paid results),
§13.6 (LS4), §2.3 (the defects it fixes), §16 (`capture_window`), §14 (order). **No migration, no algorithm tag, no
config key, no kill switch.** Receipts gain `budget_json` keys only. No identity pin or golden moved
(`tests/test_identity_pins.py` and `tests/test_structure_ratchets.py` pass unchanged). Nothing of LS5 or later is built.

## Step 0: what had to hold before building

- **No identity pin hashes `budget_json`.** `tests/identity_pins_helpers.py` names no receipt column and dumps no
  receipt into a hash, seed, manifest or structured prompt; the only readers of `budget_json` are accounting and audit
  (`ai.spend`, `db.stores.source_service`'s reservations, `structured_contracts.recovery_note`, the compaction's
  `teacher_lesson_id` read, the router's reserved dollars), and none of them reads the new keys. Checked by reading every
  `budget_json` reference under `src/` and the pins' helper; the pins test passes unchanged after the stage.
- **The teacher's prompt and the turn checkpoint's key are unchanged.** `service._prompt`, `_limited_prompt` and
  `_turn_checkpoint` (key: lesson, producing model, exact first prompt) are not touched; the capture writes under
  `_turn_checkpoint(...).key` as computed before. The prompt is pinned (`_teacher_goal_contract` in the pins' helper),
  and that pin passes unchanged.

Both held, so the stage went ahead.

## What was built

**The capture (§8.1).** `learnloop.db.stores.model_calls.PaidCapture`: a paid answer's restorable envelope, one
`model_work_checkpoints` row, written in the transaction that finishes the operation's receipt, with an explicit
`writer_fence.require_current` in that transaction (receipts and checkpoints carry no fence trigger). The transaction is
`BEGIN IMMEDIATE` on a short connection (as a receipt's finish already was); a busy database is retried, the answer held
in memory, until `capture_window` has passed; at the bound, or on any other storage failure, it raises
`learnloop.ai.errors.ResultNotSaved` and the receipt stays `started`; the fence's refusal is raised as it is and rolls
back receipt and envelope together. The finished receipt names its envelope (`budget_json.capture_key`).

- `ai/execution.py`: `PaidAnswerCapture` (the protocol this storage-free layer sees) and `capture_in_finish()`;
  `_record_finish` hands a completed call's capture to the receipt store's finish through a context variable, so no
  observer's event carries an object (events stay JSON). Its own best-effort handling is unchanged: `ResultNotSaved` and
  the fence's refusal are `BaseException`s and pass it.
- `ai/transport.py`: `execute_structured_operation(capture=...)` binds the answer that passed `check` (computing the
  envelope outside every transaction); a capture no receipt store took (no observer, or another database's) commits
  alone before the answer is returned.
- `db/stores/model_calls.py`: `record_model_event("finish")` commits the capture with the receipt when the capture is
  for its database; `finish_receipt` now says whether it finished this owner's started receipt.
- `ai/structured_contracts.py`: `checked_structured_call(captured=True)` does not save the accepted answer again (the
  send captured it, a correction's under the first request's key, as before).

**The teacher.** `service._request_teacher_turn` gives each send a capture of the wire turn as returned, under the turn
checkpoint's key (`paid_work.turn_capture`). Publication: the accepted turn's transaction now deletes the checkpoint
(moved inside it); each refusal (schema, contract, a guard) deletes it in the transaction that records the refused turn
(`_refuse_turn`), so a crash between the two can no longer leave either behind.

**The grader.** `checks.grade_capture`: at the capture tag the existing paid-result row (`lesson_check:<attempt>`, the
complete request's hash, binding `run_id`) in state `retained`, built by the new `paid_results.retained_row`; below the
tag the grade under the answer's identity, as it was kept. `grade_answer` passes it through
`request_vault_grading_proposal(capture=...)` and `request_blind_grading_proposal(capture=...)` (each of the three
result shapes maps to the stored proposal), validates after the capture (`_validated`, pure) and moves `retained` to
`validated`; a refused validation rejects the row (or drops the kept grade below the tag). `find_paid(retained=True)`
(new flag of `paid_results.restorable`, used by the lesson door only) restores a `retained` row and validates it again,
never asking again. Probes grade through the same function.

**Typed failures (§8.2).** `ResultNotSaved` is a `BaseException` (as the fence's refusal is), so no `except Exception`
takes it: not `_teach_loop`'s translation to `plan_unavailable`/`teacher_unavailable`, not Stop's fallback close, not
`grade_answer`'s handler. `_teach`'s `finally` records the action's usage with it as the failure (LS1 (d)); the call is
counted. Each lesson entry names it: `_take_turn` and `open_lesson` raise `LessonError("result_unsaved", ...)` with
§12's words *The teacher's reply arrived but couldn't be saved. Continue asks again, which may be paid a second time.*
and `retry` read from the ledger; `_answer_check` and `_answer_probe` name it first, before their broad handler, with
*Your answer's grade arrived but couldn't be saved. Submitting it again asks again, which may be paid a second time.*
The fence's refusal reaches the sidecar as before (`vault_upgraded_while_open`).

**Outcome unknown belongs to unresolved work (§8.3).** `learnloop/teacher/paid_work.py` (new). Every root receipt started
inside a lesson action carries `lesson_id` and `lesson_work` in `budget_json` (`annotate_calls`):

| Work | Key | Set around |
|---|---|---|
| a pending teacher call | `turn:<row>`: the learner's or code's row that opened it, the accepted turn whose reads it follows up, or the first turn refused after the last accepted one (`_pending_work`) | each `_call_teacher` in `_teach_loop` |
| an accepted turn's unexecuted effects (reads, figure author, an offer's resolver) | `turn:<accepted turn>` | `_execute`, in the loop and in `recover` |
| an unfinished topic request | `turn:<topic_requested row>` | `_finish_topic_request` (split out of `_finish_topic_requests`) |
| a saved, ungraded answer | `answer:<attempt>` | `grade_answer` in `_answer_check`, `record_answer` in `_answer_probe` |
| a typed command's own retrieval or resolution, before its row exists | `input:<request id>` | `_topic_decision` |
| an opening not yet written (a typed goal's plan) | `opening:<lesson>` under the lesson id minted for it | `TP.plan_open` in `_open_lesson` |

`open_lesson` now mints the lesson id before any work also without a request id, so the opening's receipts name it.
The view gains `continue_note`: for the lesson's unresolved work (`_unresolved_work`: the pending call, an unexecuted
turn, unfinished topic requests, the open check's or probe's saved submission), the first work whose newest annotated
root receipt is `started` reads `outcome_unknown`, one that failed (`failed`, `truncated`, `interrupted`) reads
`may_be_paid_again`; work no receipt names reads `outcome_unknown` (the legacy rule); `completed` says nothing. It is
read only while no step holds the lock (the read-only view of a running step carries none), queries the receipts only
when some work is unresolved, and writes nothing. A receipt of resolved work stays `started`.

**The screen (minimum).** `LessonView.tsx`: `result_unsaved` takes the outage path (its line, Try again doing what the
sidecar names, on the press), so the step's words, already in the lesson, are never put back into the box to be sent a
second time. `continue_note` is on the view (`continueNote` on the wire) and not yet worded; that is LS8's (§12).

## `capture_window` (§16)

§16 asks for it "from `busy_timeout` and the longest legitimate writer (an activation, a backup), measured in LS4".
Measured here, on synthetic vaults only (the owner's vaults were not opened): an activation (`learnloop upgrade`
mvp-0.85 → mvp-0.86 and → mvp-0.87 on the teacher test vault) took 0.09 to 0.15 s; a backup of the 8 MB migration-head
fixture through `db.copies.backup_database` took 0.03 s. A large vault's activation cannot be measured without the
owner's data. **Decision:** `model_calls.capture_window(request_seconds) = max(busy_timeout, the request's own
allowance)`: the provider timeout the request was sent under (the teacher's and the grader's own, 180 s by default),
never less than one `busy_timeout`. It is derived from existing parameters, covers both measured writers with a wide
margin, and decides only when the learner is told (nothing is resent). An activation that holds the write lock ends with
the fence's refusal at its commit whatever the window, which is §8.1's second case. The owner may prefer a tighter value
once a large vault's activation is measured.

**This is not a measurement** (review fix round): §16's measurement of the longest legitimate writer on a real
vault is still owed, entered as item 8 of `docs/reviews/measure-later.md`. Since the fix round each SQLite wait of a
capture is capped by what remains of its window, so the total cannot pass it.

## Invariants and their tests

`tests/test_lesson_steps_ls4.py` unless named; helpers in `tests/lesson_steps_ls4_helpers.py`. "Mutation" is the
mechanism removed in the finished tree (one at a time, by a script that restores and compares each file); every listed
test was seen failing under it, and passing again after.

| Invariant | Test | Kind | Seen failing under mutation |
|---|---|---|---|
| LS4-1 the write lock held by another connection at the capture: below the window one request and the turn recorded; above it one request, no turn, receipt `started`, `result_unsaved` | `test_ls4_1_a_busy_capture_is_retried_within_its_window_and_only_then_reported_unsaved[below_the_window, above_the_window]` (another connection holds `BEGIN IMMEDIATE` from the moment the answer returns; `busy_timeout` 0.2 s, window 2 s; held 0.8 s and 4 s) | durability (+ fresh connections) | yes: no busy retry fails `below`; no window bound fails `above`; a capture failure swallowed fails `above` |
| LS4-2 the fence's refusal rolls back receipt and capture together | `test_ls4_2_the_fences_refusal_rolls_back_the_receipt_and_the_capture_together` (another connection advances the database's tag while the request is out) | default | yes: the capture's `require_current` removed |
| LS4-3 no teacher or grader receipt is `completed` without its restorable envelope, under faults at every write | `tests/test_lesson_steps_ls4_faults.py::test_ls4_3_…_under_a_fault_at_every_write` (a check's answer: grader, then teacher; its 120 writes counted, then a process death at each one in turn on a fresh copy; after each: every completed teacher or grader receipt names its capture and still has it or had it consumed by its publication; a grade's row is always there; a recorded turn's checkpoint is never still kept) | default (fault injection) | yes: the capture committed apart from the receipt; no teacher capture (the checkpoint saved after the receipt, as on main); the publication's discard moved after its commit |
| LS4-4 a `retained` grade is validated again and published without a second request | `test_ls4_4_a_retained_grade_is_validated_again_and_published_without_a_second_request` (death after the capture, before `retained → validated`) | default | yes: `find_paid(retained=False)` |
| LS4-5 a capture failure during Stop leaves the lesson open and the error typed | `test_ls4_5_a_capture_failure_during_stop_leaves_the_lesson_open_and_the_error_typed`; beside it, grading's handler: `test_ls4_5_a_grade_whose_capture_fails_is_not_reported_as_grading_unavailable` | default (+ fresh connections) | yes: `ResultNotSaved` made an `Exception` fails the first (Stop's fallback closes the lesson); the grading clause removed fails the second (its words) |
| LS4-6 a `started` receipt of any phase makes its unresolved work read `outcome_unknown`; once a later step resolves it, or the lesson closes, nothing reads unknown and the old receipt is still `started` | `test_ls4_6_a_started_receipt_makes_its_unresolved_work_unknown_until_continue_resolves_it[teacher, grader, reads, resolver]` (a death at the commit that would finish the phase's receipt); `test_ls4_6_a_transport_failure_reads_may_be_paid_again_and_later_steps_resolve_unknown_work` (a failed receipt; new words answered resolve an unknown call; a close resolves another) | default | yes: the work annotation removed fails all five; reading every work the lesson's receipts ever named, instead of the unresolved ones, fails the second only (in the four phase cases the resolving step's own completed receipt names the same work, so that mutation cannot show there; the second test is the one that pins the rule) |
| (beside LS4-6) the note is read-only and absent while a step holds the lock | `test_ls4_6_the_note_is_read_only_and_absent_while_a_step_holds_the_lock` (whole-database dump compared) | default | the "absent while running" half: yes (the running check removed); the read-only half pins behaviour that already held |
| LS4-7 a result captured before an activation is reused after it when its identity matches; one returning after an activation is refused at capture and leaves the work unknown | `test_ls4_7_a_result_captured_before_an_activation_is_reused_after_it` (a child dies after the capture; a real `learnloop upgrade` in another process; a third process's Continue records the turn with no request); `test_ls4_7_a_result_returning_after_an_activation_is_refused_at_capture_and_leaves_the_work_unknown` (the activation commits while the child's request is out) | subprocess | yes: the checkpoint not passed (no reuse) fails the first; the capture's fence check removed fails the second. The first also held on main for this crash point (main saved the checkpoint after the receipt, before the guards); what is new is that a capture is fenced |
| LS4-8 an opening killed in its first request has its receipt linked to the minted lesson | `test_ls4_8_…_linked_to_the_minted_lesson[typed_goal, learning_object]` (a real `SIGKILL` in the typed goal's resolution, and in the first teacher request) | subprocess | yes: the opening's lesson annotation removed fails both |
| (annotation, happy path) | `test_ls4_receipts_name_the_lesson_and_work_of_every_phase_they_serve`; the figure author's receipt in a lesson's visual carries `lesson_id` and `turn:<accepted turn>` in `tests/fixtures/figure_build_golden.json` (`lesson_visual`, re-recorded for exactly that: two keys added, ids renumbered) | default | yes: the work annotation removed |
| (review focus) a correction's re-ask and a schema repair are captured | `test_ls4_a_corrections_answer_is_captured_under_the_first_requests_key_with_its_receipt` (a blank first answer, rejected inside its receipt; the correction's receipt completed naming the first request's key; a death before the turn is recorded leaves that row); `test_ls4_a_schema_repairs_answer_is_captured_with_its_operation` (two physical requests inside one operation: child receipts; the operation's answer captured) | default | yes: no teacher capture fails both |
| (census, behavioural) | `tests/test_lesson_steps_ls2_census.py::test_ls2_8_every_capture_of_a_lesson_paid_answer_happens_while_the_lesson_lock_is_held` | default | yes: the step lock made a no-op for steps |
| (screen) | `apps/learnloop-tauri/src/screens/LessonScreen.paidResults.test.tsx` | frontend | yes: the `result_unsaved` branch removed (the words went back into the box) |

The census: `paid_work.turn_capture` and `checks.grade_capture` join `PRIMITIVES` (a capture is written through an
instance, which the static walk cannot follow, so its constructors are what it names); the walk finds them only under
`take_turn` and `open_lesson` (through `_request_teacher_turn`, `_answer_check` and `probes.record_answer`), and the new
behavioural test checks every capture commit against the lock file.

## Every place a paid teacher or grader result returns, and its capture

| # | Where the answer returns | Captured |
|---|---|---|
| 1 | The teacher's first request: `_request_teacher_turn.send` → `execute_structured_operation` | yes, in its operation receipt's finish, under the turn checkpoint's key |
| 2 | A correction's re-ask (`checked_structured_answer`'s second send, through the same `send`) | yes, the same way, under the first request's key (a correction's root receipt also carries `structured_recovery`); restored only while the next first prompt still matches, which a refused blank turn prevents (UX-123) |
| 3 | A provider's schema repair (a second physical request inside one operation) | yes: the repaired answer is the operation's answer and is captured at the operation's finish; the physical requests are child receipts of other purposes (`chat_request`, `responses_request`), finished before it |
| 4 | A contract-rejected answer (blank message) | not captured, by design: rejected inside the receipt, which finishes `failed` with the answer on it (as on main); it never becomes restorable |
| 5 | A legacy endpoint's answer (`complete_legacy`) | yes: same operation, same finish |
| 6 | The grader, plain blind shape | yes: `request_blind_grading_proposal`'s third branch |
| 7 | The grader with a reference policy (`blind_result_model`) | yes: mapped through `as_blind_proposal()` then to the stored proposal |
| 8 | The grader with an answer prompt (`StuckBlindGradingProposal`) | yes: mapped the same way |
| 9 | A probe's grade (`probes.record_answer` → `grade_answer`) | yes: the same function as a lesson check's |
| 10 | A restored teacher turn (checkpoint fetch) or grade (paid row, or the kept grade below the tag) | nothing returns from a request; nothing to capture |

There is one teacher call site (`_request_teacher_turn`) and one grader call site (`grade_answer`) in `learnloop.teacher`;
a search for `execute_structured_operation`, `request_vault_grading_proposal` and `request_blind_grading_proposal` finds
no other. The resolver, retrieval reads and the figure author are not teacher or grader results: their receipts carry
the lesson and work (§8.3) but they are not captured (§8.1's table names only the teacher and the grader).

## Decisions on the way (small clarifications)

1. **The teacher's envelope has no `state` field.** §8.1's table says "result = the wire turn as returned, `state:
   retained`". The turn checkpoint keeps the wire turn exactly as before (its key and shape unchanged, so a checkpoint
   written before LS4 still reads); its state is its existence: present is retained, and both the publication and a
   refusal delete it in their own transaction. Only the grader's row, which has more states, records one.
2. **`ResultNotSaved` is a `BaseException`**, like the fence's refusal, so §8.2's "re-raised before" holds for every
   broad handler, not only the three the spec names; the lesson entries name it (`result_unsaved`).
3. **`capture_key`** (the envelope's key) is written on a capturing receipt's `budget_json`, beside `lesson_id` and
   `lesson_work`, like the existing `checkpoint_key`. Audit only; no reader.
4. **LS4-3's "receipt"** is a root receipt (one per logical call). A provider's physical requests are child receipts of
   other purposes; they finish before the operation's capture, as their usage is real either way.
5. **A refused grade below the capture tag is dropped** (by its exact stored value). Main kept a refused grade under the
   answer's identity and validated it again on every retry without ever asking again, so a deterministic refusal could
   never be graded; with LS4 a fresh grade is kept before it is validated, which would have made that common.
6. **The topic request's resolver** is keyed by the `topic_requested` row, so `_finish_topic_requests` was split into a
   loop and `_finish_topic_request` (the body, `continue` → `return`), behaviour unchanged.
7. **`continue_note` is not worded on the screen** (LS8, §12). The LS0 Continue panel already says a continued step may
   be paid a second time.

## Deferred, and why

- Today's card for an opening that never opened (LS3) does not yet say whether its request may have been paid; the
  receipts carry the minted lesson (LS4-8), and the wording is LS8's.
- The words of a lesson step refused by the fence: UX-122, fixed in the review fix round (below).
- The landing gate, the full vitest suite, `cargo check` and a real window: not run.

## Found on the way

- **UX-122** (ledgered; fixed in the review fix round below): a lesson step whose capture the writer fence refuses reaches the screen as the sidecar's
  generic `vault_upgraded_while_open` (*that change was not saved… try again*), and the screen's generic error path puts
  a reply's words back into an empty box, although the reply was journaled before the teacher was asked; sending them
  again adds a second copy and a second request. Pre-existing for any fence refusal during a lesson step; LS4 makes it
  reachable at every capture. Not fixed here: the wording and the state are LS8's (§12), and the sidecar's reload on a
  refusal must stay.
- **UX-123** (ledgered; fixed in the review fix round below, as a clarification of §8.1): a correction's captured answer is kept under the first
  request's key, but the refused blank turn it corrects enters the transcript before the correction is sent, so after a
  death between the capture and the turn's record, Continue builds another first prompt, misses the kept answer and
  pays again (reproduced by a scratch test; not kept). The capture holds (LS4-3); restoration "as today" (§8.1's
  table) is what misses. See "Spec problems" below.
- The refused-grade defect of decision 5 (fixed here).

## Spec problems found

- **§8.1, restoration by the exact first prompt, for a correction** (decided in the review fix round: restore by the unresolved turn's capture, below). The table keeps the turn checkpoint's key "as
  today" (the first prompt), and a correction's answer is captured under it; but the blank turn a correction answers is
  journaled first and the next prompt includes it, so a captured correction is never restored after a death before its
  turn is recorded (UX-123). Not changed here, since the fix changes what identifies a reusable turn (restore a lesson's
  unpublished captured turn by its lesson, which LS4 makes safe because a kept turn checkpoint is now always
  unpublished; or key the correction's capture differently). The owner or the spec's next revision decides.
- **§16 `capture_window`** asks for a measured value; only synthetic vaults could be measured. The value chosen is
  derived from the request's own allowance (above); a large vault's activation is still unmeasured.

## Commands run, and counts

All Python runs in a 5 GB scope (`systemd-run --user --scope -p MemoryMax=5G -p MemorySwapMax=1G`) at `-n 4` at most;
vitest at 2 workers in a 5 GB scope.

- `scripts/affected_tests.py` selects about 1,640 test files for these modules (the transport and the receipt store are
  under nearly everything), so, as in the earlier stages, the directly touched set was run: every test file naming the
  teacher or lessons, paid results or grades, the blind grader or the grading support, structured contracts, the model
  call store, receipts or checkpoints, `ai.execution`, `ai.transport`, `ai.errors`, the writer fence or the figure build
  golden, plus the structural set (identity pins, structure ratchets, test layout, architecture, rebuild orchestrator,
  SQLite file copies, public-tip guards, tracked fixture databases, the desktop RPC contract, the mobile allowlist, the
  CLI help snapshot): 527 files in four chunks, **19,264 passed, 20 skipped, 6 xfailed, 1 failed**. The failure was a
  test helper (`tests/joint_grading_helpers.py`'s stand-in for `request_vault_grading_proposal`, which lacked the new
  `capture` argument); after the helper was fixed, its two users and the other grader files (5 files) pass: 80 passed.
- The lesson-steps files (LS1, LS2, the census, the three LS3 files, the two LS4 files): 182 passed in the default lane,
  182 with `--durable-sqlite`, 182 with `--fresh-connections`.
- Two test expectations moved, each by LS4's keys only: `tests/test_teacher_te5_compaction.py` (a teacher receipt's
  `budget_json` now also holds `lesson_id`, `lesson_work`, `capture_key`) and `tests/fixtures/figure_build_golden.json`
  (`lesson_visual`: the figure author's receipt names its lesson and work; ids renumbered).
- The mutations: `tests/test_lesson_steps_ls4*.py` and the census test under each of 17 mutations, one at a time, by a
  script that restores and compares every file (table above); the frontend mutation by hand, restored and compared.
- `uv run ruff check` clean; `uv run lint-imports --no-cache`: 56 kept, 0 broken (a first version imported the AI layer
  from the receipt store, a new cycle; the capture's hand-off and `ResultNotSaved` moved to the leaf
  `learnloop/db/paid_capture.py`, re-exported by `learnloop.ai.errors`).
- Desktop: `npm run typecheck` clean; vitest over 31 files (every `LessonScreen*`, `LessonView*`, the desks' lesson
  files, Today's lesson cards, `App.lessonVault`, the copy and source-scanning files, the Lessons place): 626 passed.
- Measurements for `capture_window` (above): scratch scripts on synthetic vaults, outside the checkout's tests, with an
  isolated config directory and fake models only.

Not run: the landing gate (both gates at `-n 8`), the full vitest suite, `cargo check` (no Rust change), a real window.

## Review and fix round (2026-12-08: "land after fixes", three blockers)

The review found the capture transaction, checkpoint consumption, the grader path and the census sound. Each item below
has a test seen failing first, by a mutation of the finished tree (one at a time, by a script that restores and
compares each file) unless said otherwise. Python runs in a 5 GB scope at `-n 2`, at most 30 files per run.

**A clarification of §8.1, decided as the stage's design (the coordinator accepted it).** A captured answer is found
again for the same unresolved logical turn, whatever its next prompt would hash to: the unresolved turn's work
(`lesson_work`) and its receipts' `capture_key` are the reference. Before Continue (any teacher call of a turn) builds or
limits a prompt, `service._restored_turn` asks `paid_work.kept_turn` for the newest completed teacher receipt naming
exactly that work whose capture is still kept (unpublished: a turn checkpoint exists only until its publication or
refusal deletes it); the answer is read back as the turn's wire model, held to `TEACHER_MESSAGE_CONTRACT`, then goes
through the same contract check and guards as a fresh answer before it is published, and its publication deletes that
checkpoint. Never by the lesson alone: new words from the learner are another pending row, other work. The compaction
forecast is not consulted for a turn whose answer is restored (no prompt is built), so an unpublished answer's own
token counts cannot change that turn's identity; once published it counts as any answer. The turn checkpoint's key
(lesson, model, exact first prompt) is unchanged, still used for the request's own saved answer. No tag, no migration.

| # | Item | Change | Test | Seen failing first |
|---|---|---|---|---|
| 1 | (blocker, UX-123) a captured correction bought again after a restart | the restore above | `test_ls4_a_corrections_captured_answer_is_restored_by_continue_without_a_second_request` (death after the correction's capture, before publication; the view's note `answer_kept`; Continue: no request, the corrected turn published, its checkpoint consumed) | yes: restore by work removed (`kept_turn` not asked) |
| 2 | (blocker) the unpublished answer's token counts tip compaction and change the key | the restore above, before `_limited_prompt` | `test_ls4_a_capture_tipping_the_compaction_forecast_is_restored_by_continue` (a context limit; an answer 60,000 tokens long, larger than any before; precondition checked: the prompt a restart would build is now projected with another prefix; Continue: no request, the answer published) | yes: the same mutation |
| 1-2 | never by the lesson alone | `kept_turn` filters by the exact work | `test_ls4_a_later_reply_never_picks_up_an_older_capture` | yes: the work filter removed |
| 1-2 | `continue_note` must not read "resolved" for an answer that never reached the learner | new kind `answer_kept`: the work's newest attempt completed and its capture is still kept (a turn checkpoint, or a paid grade `retained`/`validated`) | the correction test's note | yes: `answer_kept` removed |
| 3 | (blocker, UX-122) a fence refusal after the words were journaled put them back in the composer | `service._describe_refusal` (in `take_turn` and `open_lesson`) attaches to the refusal its lesson, request id, the input's outbox state and `retry`; the sidecar keeps its reload and passes them on (`_fenced_write_error(details=...)`); `LessonView` reconciles `vault_upgraded_while_open` with `input` journaled, done or settled as `result_unsaved` (its own line: *LearnLoop was upgraded while the teacher was writing, so the reply wasn't saved. Your words are in the lesson. Try again asks the teacher again, which may be paid a second time.*); an input that never journaled keeps the generic path | `test_ls4_a_fence_refusal_of_a_journaled_step_names_its_lesson_and_input_through_the_sidecar` (through `server.serve`: a reply journaled, then an activation committed before its capture); `test_ls4_a_fence_refusal_names_an_input_that_never_journaled` (a grade refused: `pending`); `LessonScreen.paidResults.test.tsx` "an upgrade refusal after the reply was journaled keeps the words out of the box", "… before the words were journaled gives them back, sendable" | yes: the description removed fails both Python tests; the sidecar dropping it fails the first; the screen branch removed fails the first vitest case. The second vitest case pins behaviour that already held |
| 4 | pending command inputs and openings missing from outcome reporting | the view's note also reads each pending input of the lesson as work (`input:<id>`), counted only once a receipt names it (never by the legacy rule); `lesson.pending_inputs` gives each pending input an `outcome` (its `input:` work, and an opening's `opening:<lesson>` before its lesson row); both end when the input is journaled, replaced, discarded or returned by a close | `test_ls4_a_pending_commands_started_work_reads_unknown_until_the_input_is_discarded` (*Library tN*, a death at its retrieval's receipt finish; the view and the pending-input read say unknown; a discard ends it); the typed-goal case of LS4-8 now also checks the pending-input read | yes: the pending inputs left out of the view's work; the pending-input outcome removed (fails both) |
| 5 | the capture window could be overrun by one SQLite wait | each attempt sets `busy_timeout` to what remains of the window (`PRAGMA busy_timeout` on the capture's short connection); the value stays `max(busy_timeout, provider timeout)`, stated as not a measurement; `docs/reviews/measure-later.md` item 8 | `test_ls4_each_sqlite_wait_of_a_capture_is_capped_by_what_remains_of_its_window` (default 5 s `busy_timeout`, a 0.5 s window, a writer holding the lock 3 s: the capture gives up under 1.5 s) | yes: the cap removed (the capture then waited out the writer and succeeded) |
| 6 | tests stronger on storage than on recovery | the correction test resumes (item 1); the schema-repair test now runs the house fake for a real provider repair (`tests/live_dialogue_contract_helpers.chat`: the OpenAI-compatible client over a fake endpoint; the first response is not JSON, the provider's repair request answers), dies before publication, and resumes with no third request; the fault sweep resumes after each of its 120 deaths (the answer sent again under its id, then Continue) and fails on a kept grade asked for again or a kept turn bought again or not shown; a real `SIGKILL` between capture and publication, then Continue (`test_ls4_a_process_killed_between_capture_and_publication_is_resumed_without_a_second_request`) | as listed | the schema-repair resume, the sweep's resume and the `SIGKILL` case pass with the restore by work removed, because no refusal moved their prompt and the request's own saved answer is found by key; with both restorations removed (no restore by work and no checkpoint passed to the call) the sweep fails at its deaths between capture and publication (writes 109 to 111 among them) and the `SIGKILL` case fails |

The sweep is now about 18 s and marked `slow` (the landing gate runs it).

**Not done in this round.** Wording `continue_note` and the pending-input `outcome` on the screen stays LS8's.

**Counts (fix round).** Python in a 5 GB scope at `-n 2`, at most 30 files per run, one run at a time: every test file
naming the teacher or lessons, the writer fence or `vault_upgraded_while_open`, the model-call store or `PaidCapture`,
the pending-input read, the sidecar server, paid results or the joint grading helper, plus the structural set (identity
pins, structure ratchets, test layout, architecture, the desktop RPC contract, the mobile allowlist, the sidecar
contract, public-tip guards, SQLite file copies): 385 files in 13 runs, **16,822 passed, 20 skipped, 8 xfailed, none
failed**. The LS4 files and the census (36 cases) also with `--durable-sqlite` and with `--fresh-connections`: 36 passed
each. `ruff check` clean; `lint-imports --no-cache` 56 kept, 0 broken. Desktop: `npm run typecheck` clean; vitest at 2
workers over the same 31 files as the first round: 628 passed. Mutations: 8 for this round's items, each test above seen
failing (and one combined mutation for item 6). Not run: the landing gate, the full vitest suite, `cargo check`, a real
window.

## Second review and fix round (2026-12-08: "land after fixes", two new blockers)

The second review found the correction and compaction misses fixed, and restore by turn too permissive. The branch now
also holds a merge of `origin/main` (`98503d19a9`); this round is on top of it. Each item has a test seen failing first
by a mutation of the finished tree (one at a time, restored and compared), unless said otherwise. Python runs in a 5 GB
scope at `-n 2`, at most 30 files per run.

**B1 + B2, decided by the coordinator: a capture is reused only while its semantic identity matches.** A fresh teacher
request's root receipts now carry `capture_identity` and `capture_context` in `budget_json` (no migration, no tag):

- `capture_context` (`paid_work.context_digest`): the ledger rows the turn was produced in context of, every row of
  the lesson but spend and usage bookkeeping (`spend_reserved`, `spend`, `usage`) and the teacher turns refused after
  the row that opened the work (this work's own correction refusals). Any other row written since (a topic decision,
  a goal, another process's row) changes it.
- `capture_identity` (`service._turn_identity`): a hash of the producing route and model (`model_settings`, the
  checkpoint key's own route identity), the turn's schema, the prompt the lesson's state renders with those refusals
  removed and without the compaction projection (so instructions, doctrine, brief, plan, open questions, results and
  transcript), and `capture_context`.

Before Continue (any teacher call of a turn) builds or limits a prompt, `_restored_turn` recomputes the identity from
the current state and the current client and compares it with the kept capture's. Match: the answer is restored,
validated again, and published with the model that produced it (the receipt's, never the current client's).
Mismatch (another model or route, other instructions, a changed lesson): the capture is not used, the turn is asked
afresh, and the outcome's transaction (the accepted turn, or a refusal) deletes the stale capture. The lesson view
reads `answer_kept_outdated` when the capture's context no longer matches (*the lesson changed since: Continue asks
again, which may be paid a second time*); `answer_kept` now says the answer is kept for the lesson as it stands and is
reused unless the teacher's route or instructions changed since, which the view cannot see. Nothing was tuned to a
test: a context change the rule does not name is a mismatch (one more payment in a rare case).

| # | Item | Change | Test | Seen failing first |
|---|---|---|---|---|
| B1 | restore after a model change, misattributed | the identity check; the restored turn keeps its producer's model | `test_ls4_a_capture_is_not_restored_for_another_model_and_the_new_answer_names_its_own` (asked afresh, the new answer under the new model, the stale capture deleted) | yes: the identity check removed; and the stale capture kept |
| B1 | provenance of a restored answer | `payload.model` is the producing receipt's | `test_ls4_a_restored_answer_is_published_under_the_model_that_produced_it` | pins behaviour that held already: a match implies the same model, so the producer and the current client agree |
| B1 | an activation that changes the teacher's instructions | the identity covers the rendered instructions | `test_ls4_a_capture_before_a_prompt_changing_activation_is_not_restored_after_it` (subprocess: a child dies after its capture, a real `learnloop upgrade`, then a child whose instructions differ, as a successor's code would: asked afresh, the capture deleted) | yes: the identity check removed; and the stale capture kept |
| B1 | an activation with matching identity | restored, as before | `test_ls4_7_a_result_captured_before_an_activation_is_reused_after_it` | (the first round's test, still passing under the identity rule) |
| B2 | crash, then *Skip tN* / *Add tN*, then Continue | the decision's rows change `capture_context` | `test_ls4_a_topic_decision_after_the_capture_means_continue_asks_afresh[skip, add]` (the view reads `answer_kept` before the decision and `answer_kept_outdated` after; Continue asks afresh; the old answer never published; the capture deleted) | yes: the identity check removed; the outdated reading removed; the stale capture kept |
| B1/B2 | the correction and compaction cases still restore | the refusals and the projection are outside the identity | the first round's two tests | yes: restore by work removed |
| B3 | a failed read while describing a fence refusal lost the disposition | `_describe_refusal` attaches the lesson and request id at once; reads the input's state separately (a failed read sets `outcome: unknown`, which the screen's existing uncertain path reconciles by request id: the recovery panel, never the composer); reads the retry advice separately (a failure leaves only the advice out) | `test_ls4_a_fence_refusal_whose_input_cannot_be_read_says_its_outcome_is_unknown`, `test_ls4_a_fence_refusal_whose_retry_advice_cannot_be_read_keeps_its_input_state`; vitest "an upgrade refusal whose input could not be read is reconciled as uncertain, never put back" | yes: the first round's all-or-nothing `_describe_refusal` put back fails both Python tests; the vitest case pins the screen's existing `outcome: unknown` path |
| B4 | a command completed under another request id kept reading unknown | `_settle_matching_commands`: in the transaction that journals a topic decision (*Library*, *Add*, *Skip*, and a consumed Add's refusal), every other pending input of the lesson sending exactly that command on that offer is settled naming the row; other words, another offer and the opposite decision are left | `test_ls4_a_command_interrupted_in_its_resolution_is_settled_by_the_same_decision_under_another_id` (A dies in *Add tN*'s resolution; an interrupted *Skip tN* stays pending; B's *Add tN* settles A; both the view and the pending-input read stop saying unknown) | yes: the settling removed |

**Which recovery tests pin what the older key-based reuse already gave.** Ordinary checkpoint reuse by the exact first
prompt (main's, kept) restores an answer whenever nothing moved the prompt. So these pass without restore by turn and
pin recovery, not the new mechanism: `test_ls4_7_a_result_captured_before_an_activation_is_reused_after_it`, the
schema-repair test's resume, the fault sweep's resume after each death, the `SIGKILL` test, and
`test_ls4_a_restored_answer_is_published_under_the_model_that_produced_it`. The tests that fail without restore by turn
are the correction and compaction cases; the tests that fail without the identity rule are the model-change,
prompt-changing activation and topic-decision cases.

**Not done.** `continue_note`, `answer_kept_outdated` and the pending-input `outcome` are not worded on the screen (LS8).
A stale capture left by a call that ends with only blank refusals (the loop's failure close) is not deleted (the lesson
is closed, so nothing reads or restores it). The capture window stays provider-derived (measure-later item 8).

**An identity pin added, none moved.** `_turn_identity` is a compared identity, so `tests/test_identity_pins.py`
required it registered: site `LS4` in `tests/identity_pins_helpers.py` (a reply's turn with a correction refusal and
a usage row after it), recorded with `--write`; the only change to `tests/goldens/identities.toml` is the added
`LS4.identity` line. `tests/test_teacher_te5_compaction.py` now also expects `capture_identity` and `capture_context`
on a teacher receipt's `budget_json`.

**Counts (second round).** Python in a 5 GB scope at `-n 2`, at most 30 files per run, one run at a time: the directly
touched set on the merged tree (386 files in 13 runs): 16,841 passed, 20 skipped, 8 xfailed, after the two runs that
first failed on the pin registration and the compaction test's keys were run again (887 and 244 passed). The LS4
files and the census (44 cases) also with `--durable-sqlite` and with `--fresh-connections`: 44 passed each. `ruff
check` clean; `lint-imports --no-cache` 56 kept, 0 broken. Desktop: `npm run typecheck` clean; vitest at 2 workers over
the 31 files: 629 passed. Mutations: 6 for this round, each listed test seen failing. Not run: the landing gate, the full
vitest suite, `cargo check`, a real window.

## Third review: shrunk (2026-12-08: "rework"; the coordinator's decision)

The third review found that the semantic identity of the second round could be bypassed: a capture rejected for a
mismatch (an endpoint or reasoning-effort change with the same model name and prompt) was found again at once through
the older turn checkpoint path, whose key holds only the lesson, the model's name and the prompt, and published before
its deletion. Fixing that needs a distinct capture slot per unresolved turn with replacement semantics governing every
reuse path: more mechanism after two rounds of it. Restore-by-turn was therefore withdrawn for this landing, and the
stage shrunk to the first round's contract.

**Removed:** `service._restored_turn` and `service._turn_identity`, `paid_work.kept_turn`, `context_rows` and
`context_digest`, the receipts' `capture_identity` and `capture_context`, the `LS4.identity` pin (its registration in
`tests/identity_pins_helpers.py` and its line in `tests/goldens/identities.toml`; both files are now byte for byte as at
the merge `98503d19a9`, and no other pin moved), the `answer_kept` and `answer_kept_outdated` notes, and the tests of the
identity rule (model change, restored producer, topic decision after a capture, prompt-changing activation). The
publication again records the current client's model (which is the producing one: reuse is by a key that names it).

**Kept from the fix rounds:** the fence refusal's durable-input details with failure-tolerant reads (UX-122 stays
fixed); pending command inputs and openings in the outcome reporting (the view and `lesson.pending_inputs`); the per-wait
cap of the capture window; the settlement of pending command inputs by the same decision, now bound to the pending
input's saved revision (below); the real schema repair through the house fake; the fault sweep's resume after every
death; the `SIGKILL` case; the later-reply test.

**What LS4 now guarantees.** A teacher's turn and a lesson grade are stored restorably in the same fenced transaction
that finishes their receipt; a capture that cannot commit within its window says so (`result_unsaved`) and is never
resent; publication and refusal consume the turn's capture in their own transaction; a retained grade is validated
again, never asked for again; a capture failure keeps its type through every handler; every root receipt of a lesson
action names its lesson and work, and the lesson view and the pending-input read say what Continue or a resend would
meet; a captured teacher answer is reused when Continue's request is exactly the one it answered (the turn checkpoint's
key, as on main).

**What it does not guarantee.** A captured teacher answer is not reused when the request Continue builds hashes to
another key: after a correction's refusal entered the transcript (UX-123), or when the answer's own token counts moved
the compaction boundary (UX-124). Then Continue asks once more, which may be paid a second time; the lesson view says
`answer_unshown` (paid for and not shown; Continue shows it only if the next request is exactly the one it answered)
rather than promising it. The key's own limitation (UX-125: an endpoint or reasoning-effort change under the same model
name reuses an answer captured under the old settings) is pre-existing, not introduced here. `measure-later.md` item 9
asks how often the first two happen, to decide whether the capture-slot design is worth building.

**Settlement bound to the saved revision (the review's second finding).** `_settle_matching_commands` reads a pending
command against the lesson at its saved revision (`based_on_seq`): the offer it names must already have existed then;
an input without a binding is left pending. Test:
`test_ls4_a_command_written_before_its_offer_existed_is_not_settled_by_the_same_words_later` (A's *Add tN* was bound to
a revision before offer tN and died before validation; B's *Add tN* is journaled; A stays pending with its words). Seen
failing with the revision filter removed; the positive settlement test still passes.

**Characterization tests (today's behaviour, kept as the coordinator asked).**
`test_ls4_characterization_a_corrections_captured_answer_is_bought_again_by_continue` (a crash after the correction's
capture and before publication; the view's note `answer_unshown`; Continue sends exactly one more request and the
lesson recovers) and `test_ls4_characterization_a_capture_that_tips_the_compaction_forecast_is_bought_again` (the
precondition asserted: the restart prompt is projected from another prefix; Continue sends exactly one more request and
the lesson recovers). The `answer_unshown` note was seen failing with it removed; the request counts pin today's
behaviour (they were not run against the previous tip).

**LS4's invariants, each still holding (its test, run in this round):**

| Invariant | Holds | Test |
|---|---|---|
| LS4-1 the write lock at the capture: below the window, recorded; above, one request, no turn, receipt `started`, `result_unsaved` | yes | `test_ls4_1_a_busy_capture_is_retried_within_its_window_and_only_then_reported_unsaved[below_the_window, above_the_window]` (durability) |
| LS4-2 the fence's refusal rolls back receipt and capture together | yes | `test_ls4_2_the_fences_refusal_rolls_back_the_receipt_and_the_capture_together` |
| LS4-3 no teacher or grader receipt completed without its envelope, under faults at every write | yes | `tests/test_lesson_steps_ls4_faults.py::test_ls4_3_…` (its resume part holds under key reuse, since its step has no correction) |
| LS4-4 a retained grade validated again, published without a second request | yes | `test_ls4_4_a_retained_grade_is_validated_again_and_published_without_a_second_request` |
| LS4-5 a capture failure during Stop leaves the lesson open, the error typed | yes | `test_ls4_5_a_capture_failure_during_stop_leaves_the_lesson_open_and_the_error_typed`, `test_ls4_5_a_grade_whose_capture_fails_is_not_reported_as_grading_unavailable` |
| LS4-6 a started receipt of any phase makes unresolved work unknown; resolved work stops reading unknown, the old receipt still started | yes | `test_ls4_6_…[teacher, grader, reads, resolver]`, `test_ls4_6_a_transport_failure_reads_may_be_paid_again_and_later_steps_resolve_unknown_work`, `test_ls4_6_the_note_is_read_only_and_absent_while_a_step_holds_the_lock` |
| LS4-7 a result captured before an activation is reused after it when its identity matches; one returning after is refused at capture and leaves the work unknown | yes (identity = the turn checkpoint's key, §8.1 "as today") | `test_ls4_7_a_result_captured_before_an_activation_is_reused_after_it`, `test_ls4_7_a_result_returning_after_an_activation_is_refused_at_capture_and_leaves_the_work_unknown` |
| LS4-8 an opening killed in its first request has its receipt linked to the minted lesson | yes | `test_ls4_8_…[typed_goal, learning_object]` |

**Ledger.** UX-123 reopened (open; the reviewer's judgment: uncommon, one extra teacher request per occurrence, a fix
needs a capture-slot design); UX-124 added (the compaction-key case, open); UX-125 added (the older key's settings
limitation, pre-existing, open). UX-122 stays fixed.

**Counts (third round).** Python in a 5 GB scope at `-n 2`, at most 30 files per run, one run at a time: the directly
touched set (386 files in 13 runs, identity pins and structure ratchets among them): 16,836 passed, 20 skipped,
8 xfailed, none failed. The LS4 files and the census (40 cases) with `--durable-sqlite` and with `--fresh-connections`:
40 passed each. `ruff check` clean; `lint-imports --no-cache` 56 kept, 0 broken. Desktop: `npm run typecheck` clean;
vitest at 2 workers over the 31 files: 629 passed. Mutations: the revision filter removed and the `answer_unshown`
note removed, each failing its test. Not run: the landing gate, the full vitest suite, `cargo check`, a real window.
