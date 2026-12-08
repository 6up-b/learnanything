# Lesson steps in the background: design v2 ("leave and come back")

> **Status: reviewed 2026-12-07, verdict "redesign": not to be built as written.** The two goals need durable input
> reconciliation, a delivery/exposure rule for replies the learner has not seen, fair publication and honest boundary
> semantics, which conflict with "whole, unchanged, no durable additions"; the scope is with the owner. The nine
> blockers (the review is kept outside the repo):
> 1. An uncertain paid request is still resent automatically (a receipt finished before its checkpoint was saved reads
>    as settled; a `failed` timeout may have been paid). **Pre-existing on main** (the screen's auto-resume): UX-118.
> 2. Sent text is volatile until the job journals it (recovery and unfinished topic decisions run first, for every
>    action). Main has the window only for an app restart during the synchronous turn; v2 widens it to leaving.
> 3. Acknowledging by "a learner row after the seq at Send" can clear another window's input. Introduced by v2.
> 4. A reply the learner never sees records its reveals at once, so a check answered meanwhile turns warm by timing.
>    Introduced by v2 (main's serial loop keeps the desktop from answering a check during a turn).
> 5. A write-capable view (probe serving) skips the inventory check, so another process's published check is missed.
>    **Pre-existing on main** across processes: UX-117.
> 6. An ordinary item created on the lesson's topics during a turn gets no reveal record. **Pre-existing on main**
>    across processes: UX-116 (v2 adds the in-process form).
> 7. Publication deferral can starve generated checks (every serving build lands during a step). Introduced by v2.
> 8. Deferred boundaries cannot reproduce a receipt as of their cutoff, and are lost on exit; R3's fallback backdates
>    learning. Introduced by v2.
> 9. Close hides a saved, ungraded answer. **Pre-existing on main**: UX-115, fixed on this branch (`take_turn` close,
>    Stop and the sidecar's close keep it unassessed, as the budget close does).
>
> Another process publishing a lesson's check during a turn (the first review's blocker 1, cross-process) is part of
> UX-117.

Supersedes design D ([`ux-cancellable-lesson-steps-design.md`](ux-cancellable-lesson-steps-design.md)), which the
adversarial review of 2026-12-07 rejected (verdict "redesign"; the review is kept outside the repo). That note's §1
(what main does today, with file references) is the baseline here and is not repeated. Design only; nothing is built.
Base: `origin/main` `40f568c66e` (mvp-0.87). Branch `ux/cancellable-lesson-steps`.

References: `S` = `src/learnloop/teacher/service.py`, `H` = `src/learnloop_sidecar/handlers/lesson.py`,
`LDS` = `src/learnloop/scheduling/lesson_delayed_serve.py`, `LV` = `apps/learnloop-tauri/src/screens/LessonView.tsx`,
`PJ` = `src/learnloop_sidecar/polled_jobs.py`.

## 0. The design in one paragraph

A lesson step runs main's `lesson.turn` work (the handler's checks, `open_lesson` or `take_turn`) **whole and
unchanged** on a polled job, so the sidecar loop and the desktop client's mutex are free while the teacher writes. The
screen polls. The learner can **stop waiting** (leave the screen; the teacher is never stopped): the reply arrives, is
paid for, is recorded exactly as main records it, and is there on return. Three foundations make that safe, and each
is useful on main's synchronous path too: **one lesson step per vault at a time across every process** (an OS file
lock, released on process death), **no generated delayed check published while a lesson step holds it**, and **paid
results that survive a busy database**, with an explicit, worded *Continue* when a restart leaves a request's outcome
unknown. No accept/resume split, no step id threaded through grading, no request-boundary cancellation, no special
cancelled-Stop. No migration, no algorithm tag.

## 1. The review's findings, one by one

The review and the code agree on every finding I checked. One nuance: blocker 1 has a cross-process form **on main
today** (the phone host's or the CLI's serving build can publish a lesson's check while the desktop's synchronous turn
of that lesson is in flight, and the desktop's vault does not have the item until it reloads), so v2's fix also closes
a pre-existing hole.

| # | Finding (review) | v2 |
|---|---|---|
| B1 | A delayed check published during a step is missing from that step's exposure inventory (`S:2243`, `LDS:160-221`, `lesson_delayed_sealed.reserved_digests`) | **Removed.** Publication of generated delayed checks takes the lesson-step lock without waiting and publishes nothing while a step holds it, on every host (§2.1, §2.2). The step's inventory is checked under the lock at its start (§2.3). |
| B2 | Two desktop instances buy one pending turn twice; separate spend readings | **Removed** with the same lock: every lesson driver in every process takes it (§2.2), so one step per vault runs at a time and its `_spent_usd` read is the only one. |
| B3 | The submission's step id is not preserved through grading (`S:1459`, `S:755`) | **Not applicable**: v2 adds no step id and no write to grading; `_answer_check` runs as on main. |
| B4 | A paid result is lost when its capture meets a busy database or the writer fence (`ai/execution.py:347`, `teacher/checks.py:305-325`) | **Removed for busy**: the job retries the capture write under ownership up to a bound (§2.5). **Fence**: never written under another tag; the result is dropped and the learner is told, with an explicit Continue (ledger row L5). |
| B5 | A restart repeats an uncertain paid request automatically (the screen auto-resumes on mount, `LV:337-343`) | **Removed**: a request whose start receipt has no finish reads as `outcome_unknown`; nothing resends it automatically; *Continue* is the learner's act, worded (§2.6). A strict no-second-charge guarantee is impossible without provider idempotency; v2 makes the charge explicit. |
| B6 | Command inputs (*Library t7*, *Add t7*) are volatile while their work runs (`S:1303`, `S:1324`) | **Bounded**: main's order is kept; the screen keeps every unrecorded input in an app-level pending map until the ledger shows it (§3). A command lost to a restart loses nothing of value: its offer stays open in the lesson and its links can be pressed again. |
| B7 | Admission failure leaves a lock with no job | **Removed**: nothing is written before the worker starts (v2 has no accept step); the request takes the lock, then starts the job, handing the lock over; any failure before the hand-over releases it (§2.4). |
| M1 | The cancel/send boundary is not atomic | **Not applicable**: v2 cancels no request. (§7 says what true cancel would need.) |
| M2 | "Nothing written after accept" is false on several cancel paths | **Not applicable**: no accept, no cancel; every write is main's. |
| M3 | The read-only view still writes through `PR.finish_recorded` (`S:3314-3318`) | **Removed**: a view that cannot take the lock is read-only through and through, `finish_recorded` and probe serving included; a view that can take it runs main's view, recovery included, under ownership (§2.7). |
| M4 | Skipped TE8a boundaries have no eventual delivery; the day latch swallows them (`handlers/daily_plan.py:443-446`, `open_lessons.py:80`) | **Removed**: a skipped lesson is recorded with the boundary's cutoff and drained on the loop when ownership is free, before another step is admitted (§2.8). |
| M5 | Close is not reliably no-model (`take_turn` runs `_finish_topic_requests` with the resolver first, `S:1192`) | **Removed**: every `lesson.turn` action, Close included, goes through the job (§2.9). |
| — | Context-drop is not process death (BG's bounded joins) | Agreed. The lock is the authority; tests kill a subprocess (V11). A context close never admits a competitor while its worker lives: the worker still holds the lock. |
| — | A live but wedged worker | Ownership is never released on a timer. The learner can leave; other lessons' steps say why they wait; after twice the route's timeout the screen says restarting LearnLoop stops it (§4). |
| — | App exit depends on managed-state teardown | Unchanged and now harmless to correctness: whichever way the process ends, the lock goes with it and an unfinished request reads as `outcome_unknown`. |
| — | `refs.step` identity implications | Not applicable: v2 writes no new key. |

## 2. The design

### 2.1 The lesson-step lock

`learnloop.teacher.step_lock`: one advisory `fcntl.flock` on a file beside the database
(`<db dir>/lesson-step.lock`), the pattern of `attempts/completion_lock.py` and `vault_lock.py` (released on close,
on exit and on process death; never on a timer). The holder writes `{pid, lesson_id, started_at, host}` into the file
for display only; a reader trusts it only after a non-blocking lock attempt fails (the lock is held). Separate opens
in one process exclude each other (flock is per open file description), so the desktop's own loop and its job thread
are excluded like two processes. Lock order everywhere: lesson-step lock, then the vault lock, then SQLite's writer.

Why one per vault and not one per lesson: it closes B1 and B2 with one primitive. A teacher display accounts reveals
for every item on the lesson's topics, including another lesson's checks on the same topic (`S:2243-2244`), so a
per-lesson lock would not stop a sibling's check publishing mid-step. One learner runs one lesson at a time; a second
lesson's step waits for the first (Q2).

### 2.2 Who takes it

| Taker | How | On contention |
|---|---|---|
| a lesson step (`lesson.step`, §2.4) | bounded wait (2 s, a publication holds it for milliseconds) on the request thread, then handed to the job | `lesson_busy` (retryable), naming the holder's lesson from the file; nothing written |
| legacy synchronous `lesson.turn` (kept for tests and the harness) | the same bounded wait, held for the call | `lesson_busy` |
| `publish_due` (`LDS:49-87`), called by `scheduler.serve_due_queue` on every host (desktop handlers, the phone host's plan and queue builds, CLI `app.py:2076`, TUI `tui/state.py:55`) | non-blocking, held across the build's generated-check loop (claim and file write) | publishes no generated check this build; each stays ready and the next serving build publishes it |
| `lesson.view` (write-capable: recovery, `finish_recorded`, probe serving) | non-blocking, held for the view | the read-only view (§2.7) |
| TE8a partial receipts (`write_at_boundary`) | non-blocking, per boundary | the boundary is recorded for later (§2.8) |

Windows has no `fcntl`; there the lock degrades to an in-process `threading.Lock` (cross-process exclusion absent, as
for the completion lock today): ledger row L4.

### 2.3 What the job reads

The job reads the context's vault through a **shallow view taken at admission**: the vault object with its
practice-item and topic maps copied (no file read). On main nothing in the desktop process mutates the vault during a
turn (the loop is serial); while a job runs the loop still mutates `ctx.vault` in place (`context.py:896`, `:918`,
`handlers/item_authoring.py:291`, `diagnosis/probe_remint.py:293`), and iterating a dict another thread resizes can
raise. The copied maps give the job exactly main's semantics: the vault as it was when the step started. What can still
change under it: files edited or items authored on the loop (the job sees the admission-time version, as a turn on
main did), and ordinary items another path creates during the step (ledger row L1, pre-existing).

**Inventory check, under the lock, at the job's start:** the generated delayed checks already served on the lesson's
topics (`lesson_delayed_checks` rows with `served`, read from the database) must all be in the view; if one is missing
(another process published it before this step, and this context has not reloaded), the job loads the vault fresh for
this step (`load_vault`, as `_answer_check` already does for a missing item, `S:1444`). Because no generated check can
be published while the step holds the lock, that inventory then holds for the whole step, and `reserved_digests` (read
fresh by the guards on each call) still holds every unpublished question.

### 2.4 Admission and the job

`lesson.step(request_id, …lesson.turn's input)` on the loop, copying `companion.ask` / `companion.ask_job`
(`handlers/companion_ask.py:189`, client-minted ids, `remember_ids=True`) and the hints job (`practice.hint_job`):

1. The handler's no-write checks as today (`H:235-258`: the check hold, the switch, a protected selection, an opening's
   entry); after-hooks and deferred boundaries owed by an earlier step are drained (§2.8, §2.10).
2. Take the lock (bounded). Contention: `lesson_busy`, nothing written.
3. Start the job (`PJ.start`, capacity checked there). The job's work owns the lock's descriptor and closes it in its
   `finally`, after its last write. If `PJ.start` refuses (`jobs_busy`, `request_ids_full`) or the thread cannot start,
   the request releases the lock and answers the error: **nothing was written**, since all writing happens in the job.
4. The job runs `H.lesson_turn`'s body (the clients, `PR.held_serving` re-entered on its thread, `open_lesson` or
   `take_turn`) unchanged, under the job's receipts owner `lesson.step:<lesson_id>:<request_id>` (the lesson id in the
   owner is what §2.6 reads). An opening's job has no lesson id until `open_lesson` mints it: the owner names the
   request, and the lock is what keeps a *Continue* on the just-written lesson from running beside it (B2's same-process
   form, UX-100).

`lesson.step_job(request_id)` answers at once: running, done (the view), or failed (the error, with the plan-first
fallback offer relayed once, under the action `lesson.turn` so one "Use OpenRouter instead" grant covers the lesson,
UX-108). Why polling alone frees both serial points: each `lesson.step` and `lesson.step_job` returns in milliseconds,
so the Rust client releases its mutex between them (`sidecar.rs:219-268`) and the stdin loop reads the next line
(`server.py:37-53`); the review agrees.

### 2.5 Paid results and a busy database

A result is safe once its capture is written: the teacher turn's checkpoint (`S:1899-1909`, saved through
`ModelCheckpoint.save`, `ai/execution.py:347`) and the inline grade's run finish plus checkpoint or paid-result record
(`teacher/checks.py:313-325`). After that, any failure is recoverable at no new cost (resume reuses the checkpoint).
So only the capture writes get a retry: on `database is locked/busy` the job keeps the result in memory and retries
with backoff for up to **60 s** (twelve busy timeouts), holding the lock. At the bound the job ends `result_unsaved`
(retryable), drops the result, and releases the lock; nothing of the turn is journaled. A writer-fence refusal is not
retried (it refuses every write this process makes under the old tag): the job ends `vault_upgraded_while_open`, the
result is dropped. Both say plainly that *Continue* asks again and may be paid again (§4). Main today: either failure
raises out of the turn, the learner's step stays journaled, and *Try again* or the next auto-resume buys the turn
again without saying so.

### 2.6 Outcome unknown after a restart

Every model request has a durable `started` receipt before it is sent (`db/stores/model_calls.py:118-131`). A lesson
reads as **`outcome_unknown`** when it awaits the teacher, no step holds the lock, and the latest teacher- or
grader-purpose receipt owned by a step of this lesson (§2.4's owner) is still `started`. The view says so; the screen
never resumes such a lesson by itself (main auto-resumes on mount, `LV:337-343`; Today's *Continue* opens the lesson);
the lesson's own *Continue* is the learner's explicit act, worded. A crash before a request was actually sent reads the
same way (conservative). Receipts of legacy `lesson.turn` owners carry no lesson id and are not read.

### 2.7 Views while a step runs

`lesson.view` tries the lock without waiting. Held elsewhere: `view_lesson(read_only=True)`: no `recover`, no
`PR.finish_recorded`, `held_serving(True)`, and a ready probe shown as neither served nor asked (it is served when the
lesson can be written again). Acquired: main's view, recovery and all, under the lock. So deferred recovery always runs
under ownership: in the next step (`take_turn` recovers first) or in the next view that gets the lock. The view adds
`step: {running, lesson_id}` from the lock file and `outcome_unknown` (§2.6). `lesson.list` and `lesson.open_lessons`
stay reads and add `working` for the holder's lesson.

### 2.8 TE8a boundaries

`write_at_boundary` takes the lock per boundary without waiting. Held: the context records the boundary in
`deferred_boundaries` (boundary name, and per open lesson the cutoff `last_activity(seq, ended_at)` read at the
boundary). The deferral is drained on the loop at the start of the next request once the lock is free, and always
before another step is admitted (§2.4 step 1), writing each receipt **as if the boundary had run then**: dated from the
recorded `ended_at`, and counting only nodes landed at or before the recorded `seq` (`write_partial_receipt` gains a
cutoff; nodes the step landed wait for the next boundary, which is what main does when a boundary precedes a turn).
The day latch stays as it is (`daily_plan.py:443-446`): the deferral holds the boundary, so the latch cannot swallow
it. A process that ends with a deferral pending loses it in memory; the next process's first plan build is its own
`new_day` boundary.

### 2.9 Which actions stay synchronous

None of `lesson.turn`'s actions: every one (open, reply, prediction, check and probe answers, typed commands, stop,
resume, teach anyway, **close**) is a step in the job, because any of them can reach a model (close through
`_finish_topic_requests`, `S:1192`). A close with nothing to finish takes milliseconds in the job. Synchronous and
genuinely no-model: `lesson.view` (§2.7), `lesson.list`, `lesson.open_lessons`, `lesson.activity`,
`lesson.suggestion`, `lesson.suggestion_respond`. `lesson.goal` (a typed goal's resolution) makes one plan call on the
loop today and stays so in v2 (ledger row L2).

### 2.10 After a step

What `H:297-312` does after a turn (a reload when the vault changed or a typed goal opened, waking the post-attempt
worker, figure prefetch) touches the context, so the job queues it and the loop runs it once at the start of the next
request of any kind, not on the screen's poll: a learner who left still gets the reload.

## 3. The learner's input (main's order, kept)

| Action | Durably recorded today | The screen holds it until | Leaving the screen | A job failure | A restart |
|---|---|---|---|---|---|
| reply | `learner_reply`, after the turn's no-model and model-capable recovery and any unfinished *Add* (`S:1174-1192`), before the teacher's call | the poll's view shows a learner entry after the seq the screen knew at Send (the lock means no other writer adds one) | kept in an app-level pending map keyed by lesson; restored on return | recorded: Try again resumes it; not recorded: words stay in the box | recorded: in the ledger; not recorded (a crash inside the pre-journal window): lost, as on main (L3) |
| prediction | `prediction_answer`, same point | same | same | same | same |
| check or probe answer | the submission checkpoint before the grader (`S:1459`), the answer row with its grade | the submission (the view's `submitted`) or the answer row | fields restored from the pending map, else from `submitted` | the saved submission is shown back; Submit grades the same text under the same attempt | from `submitted` (the screen fills empty fields from it: main ignores it today, fixed in B2) |
| *Library t7* / *Add t7* | only after retrieval or resolution (`S:1303`, `S:1324`) | its action row (`library_lookup`, `topic_requested`/`declined`) | pending map | words stay | lost; the offer is still open and its links still send it |
| opening | an LO's: no text; a typed goal's words: held by the goal box until the lesson row exists | the lesson exists | pending map | stays in the box | lost before the lesson row (L3) |
| stop | `learner_stop` before the recap call | (no text) | — | lesson awaits the recap; Continue | same |
| close | `learner_stop` and the close in one action in the job | (no text) | — | Close again | Close again |

Main's input defects named in the old note's §1.7: **restored words re-sent** (after an unknown outcome the words go
back in the box though the ledger may hold them): fixed, the screen restores nothing silently and holds words only
until the ledger shows them; **empty saved-answer fields**: fixed (B2 fills from `submitted`); **a close strands a
saved, ungraded answer**: a change to what close writes, so not in v2 (L6, Q5). No new store of learner text.

## 4. The screen

The remade screen's look and the mockup's lines (3b, 3c, 3f, 3h); the link sits where the mockup's *Cancel* is.

| State | Words | Controls |
|---|---|---|
| waiting | *◐ The teacher is writing… · Stop waiting* / *This can take a minute or two. You can leave: the reply will be here when you come back.* (*Checking your answer…*, *The teacher is planning your lesson…* likewise) | *Stop waiting*; the box and Send disabled |
| stopped waiting | back to the place it was opened over, with the notice *The teacher is still writing. Your lesson is on Today, and the reply will be there.* | — |
| came back, still running | the lesson as recorded, then the waiting line (no new request) | *Stop waiting* |
| came back, reply finished | the lesson with the reply in place | as usual |
| failed | as today (3h), with *Use OpenRouter instead* when offered | *Try again* |
| reply not saved (§2.5) | *The teacher's reply arrived but couldn't be saved. Continue asks the teacher again, which may be paid a second time.* | *Continue* |
| outcome unknown (§2.6) | *LearnLoop closed while the teacher was writing, so it isn't known whether the reply was finished. Continue asks again, which may be paid a second time.* | *Continue* (never automatic) |
| another step running | *The teacher is writing in another lesson* (or *in another LearnLoop window*)*. You can send this when that's done.* (words kept) | Send returns when it ends |
| very long | after twice the route's timeout: *This is taking much longer than it should. Restarting LearnLoop stops it; your words are kept.* | *Stop waiting* |

Keyboard: *Stop waiting* is a button after the waiting line in the tab order; no new shortcut. A desk lesson window
shows the waiting line without the link (the window does not block the desk) and polls only while live.
**Today:** *Continue your lesson on Dot product · step 2 of 3 · the teacher is writing*; *Close it* is not shown while
it writes. **Lessons tab:** the open row reads *… · the teacher is writing…* · *Continue*. **Phone:** unchanged
(`{title, held}`).

## 5. Invariants and their tests

Real path: `learnloop_sidecar.server._handle` (and `serve()` for V5) with the real handlers, a vault from
`tests/helpers.py`, model doubles that block on an event; a second process is a subprocess. Every concurrent test is
`@pytest.mark.durability` (WAL).

| # | Invariant | Test |
|---|---|---|
| V1 | One lesson step per vault at a time, across processes | two subprocesses resume the same pending turn: one runs, the other gets `lesson_busy`; one teacher request, one turn, one reservation |
| V2 | No generated delayed check is published while a step holds the lock, on any host | with a step blocked mid-request: a desktop serving build, a phone-host (secondary context) build and a CLI subprocess build publish nothing; the check stays ready; after release the next build publishes it |
| V3 | A step writes what `lesson.turn` writes, in the same order | a scripted lesson (open, reply, prediction, check, typed *Add*, stop) through `lesson.step` and through `lesson.turn`: equal ledgers, receipts and reveal rows (ids and times aside) |
| V4 | A view while a step runs writes nothing | with a step blocked and a recorded probe answer whose result is owed: every table's row count and `MAX(seq)` unchanged across `lesson.view`, `lesson.list`, `lesson.open_lessons`; after release the next view writes the result once |
| V5 | Other reads are answered during a step | through `serve()`: `rpc.ping`, a Today read and `lesson.list` answer before the step finishes |
| V6 | An admission failure releases ownership and writes nothing | `jobs_busy` forced, then thread start forced to fail: no row written, and the next step is admitted |
| V7 | A paid result survives a busy database | another connection holds the write lock for 10 s at the capture: one teacher request, the turn recorded; held past the bound: `result_unsaved`, one request, no teacher turn, the lock released |
| V8 | An unknown outcome is never resent automatically | a lesson with a `started` teacher receipt and no step: the view says `outcome_unknown`; vitest: no `resume` on mount or on Today's *Continue*, only on the lesson's *Continue* |
| V9 | A deferred boundary is written, once, with its own cutoff | a `new_day` boundary during a step: no receipt then; after release and before the next step one receipt, dated from the boundary's cutoff, without the step's nodes; a second plan read writes nothing more |
| V10 | The learner's words are never cleared before the ledger shows them | vitest: leave and come back mid-step, a job failing before the reply is recorded, a lost poll |
| V11 | Ownership ends with the process | a subprocess holding the lock is killed (SIGKILL): the next step is admitted at once |
| V12 | The step's inventory is complete | a check published by another process before the step (this context not reloaded): the step's display records its reveal; a loop refresh of an item during the step raises nothing in the job |

## 6. Steps (foundations first; each lands alone)

| Step | What | Useful alone because |
|---|---|---|
| **F1** | `step_lock`; synchronous `lesson.turn` and write-capable `lesson.view` take it; the read-only view (V1, V4, V11) | two app instances can no longer buy one turn twice (B2), on main's own path |
| **F2** | `publish_due` defers while the lock is held, on every host (V2) | closes the cross-process exposure hole main has today |
| **F3** | the capture retry (§2.5) and `outcome_unknown` (§2.6), with the screen's no-auto-resume and its words (V7, V8) | no silent second charge on main's synchronous path |
| **F4** | TE8a deferral and drain with the boundary's cutoff (V9) | needed before any step runs off the loop |
| **B1** | `lesson.step` / `lesson.step_job` (§2.4), the shallow view and inventory check, after-hooks on the loop, close through the job, `working` (V3, V5, V6, V12) | the sidecar side of "leave and come back" |
| **B2** | Tauri passthroughs, client, DTOs; the screen polling, *Stop waiting*, the states of §4, the pending map, `submitted` filled; Today, the Lessons tab, the desk window, the harness (V10) | the learner-facing change |
| walk | on the real app: send, leave, return to a finished reply, kill the app mid-step and see the unknown state | — |

Gates per step: `scripts/affected_tests.py`, ruff, lint-imports, identity pins, references regenerated; durability lane
for F1, F2, F4, B1; vitest, typecheck and the harness for B2; an adversarial review after F1-F4 and after B1-B2.
**No migration** (the signal is a lock file, the deferral is memory, outcome-unknown reads existing receipts). **No
algorithm tag** (lesson writes and their order are main's; publication is deferred, never changed; the receipt cutoff
reproduces a boundary that ran before the step).

## 7. What true cancel would add later, on the same foundations

Refusing the next teacher or grader request after the learner's cancel: a cancel flag on the job, consulted by the
lesson's spend gate before admission and serialized with it, with successful admission as the irrevocable boundary
("already sent; it will be kept"); grading's cancel check moved before its run row is written; per-action
postconditions instead of "nothing written" (a cancelled Stop, a typed opening's topic files); the outage state as the
result, answered by *Continue*. The lock, the publication deferral, the capture retry and `outcome_unknown` stay as
they are. It saves money only in actions with several requests (a grade then the teacher, a read follow-up, a re-ask);
it never unsends a request.

## 8. Risks

- **R1.** One step per vault: a second lesson (another desk window) waits for the first (Q2).
- **R2.** A busy desktop delays its generated checks' publication by up to one step; a learner who keeps a lesson
  writing through every serving build of a day could see a check a build later (never earlier, never exposed).
- **R3.** The boundary cutoff needs `write_partial_receipt` to count nodes up to a seq; if `landed_nodes` cannot be cut
  cleanly, F4 falls back to dating from the cutoff and counting all nodes, and says so.
- **R4.** flock on network filesystems is unreliable; vaults are local (as for the two existing locks).
- **R5.** The 60 s capture bound is a `keep` constant, not a learned one; it only decides when the learner is told.
- **R6.** A wedged worker holds every lesson until LearnLoop restarts (never released on a timer, by rule).

## 9. Ledger rows v2 leaves (pre-existing on main, out of scope)

- **L1.** Ordinary items created on the lesson's topics by another path during a turn (the post-attempt worker, the
  phone host) are not in the turn's vault, so its display records no reveal on them.
- **L2.** `lesson.goal` (a typed goal's resolution) makes a plan call on the serial loop.
- **L3.** Input typed and sent but not yet journaled (inside the pre-journal window, or a command or typed goal before
  its record) is lost if the app restarts then.
- **L4.** Windows: no cross-process lesson-step lock.
- **L5.** A writer-fence refusal at a result's capture drops a paid result (the learner is told; Continue is explicit).
- **L6.** Closing a lesson strands a saved, ungraded answer (only the budget close keeps it as an unassessed answer).
- **L7.** The dataset export and main's `lesson_answer_submission` checkpoints (old note, Q6).

## 10. Questions for the owner

1. **Is "stop waiting" (leave and come back) acceptable as the first delivery of Cancel**, with true cancel (§7) a
   later step if wanted? *Recommended: yes*; it meets both goals (the app is free; the learner is not stuck), and true
   cancel saves money only in multi-request actions.
2. **One lesson step at a time per vault**, across lessons and windows. *Recommended: yes.*
3. **Generated delayed checks wait to be published while any lesson step runs.** *Recommended: yes* (seconds to a
   minute; it is what keeps a check cold).
4. **An unknown outcome is never resent by itself**; *Continue* says a second request may be paid. *Recommended: yes*,
   including Today's *Continue*, which only opens the lesson.
5. **A close keeps a saved, ungraded answer** (L6) as its own small step, outside v2. *Recommended: yes.*
6. **The 60 s bound** for saving a paid result against a busy database. *Recommended: 60 s.*
7. **Windows without the cross-process lock** (L4). *Recommended: accept for now.*
8. **`lesson.goal` off the loop** (L2) as a later step. *Recommended: later, the same job pattern.*
