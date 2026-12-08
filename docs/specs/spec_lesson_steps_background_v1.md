# Lesson steps in the background (LS): leave a long wait, use the app meanwhile, come back

A lesson turn takes 30 to 83 seconds today, and the whole desktop app waits behind it. This spec makes a lesson step
run in the background, so that (goal 1) the rest of the app is usable while the teacher writes and (goal 2) the
learner can leave a long wait and come back to it, even after LearnLoop restarts. True Cancel comes later, on the
same foundations.

**Status:** draft, revision 2, 2026-12-07, for the owner's review. Not queued. Nothing here is built. Base:
`origin/main` `253a0f832a` (head tag `mvp-0.87`, migration head 282). The owner chose this direction ("Lesson steps:
option A", 2026-12-07) after two designs were rejected in adversarial review. Revision 1 was itself reviewed "rework"
the same day: its staging and most foundations stood, but its presentation-gated exposure (old LS6) changed how
evidence is read everywhere and drew most blockers. Revision 2 keeps the two goals independent of it: exposure stays
at acceptance exactly as on main, and the timing problem is removed at the other end, by holding every
evidence-bearing answer while a lesson step runs (§6). Presentation-gated exposure becomes an optional later stage
(LP, §13.12), with that review's findings as its entry requirements.

**Built from three reviews.** Design D ("accept, then resume in a job; cancel stops further requests") and design v2
("the whole turn in a job, one lock per vault") were reviewed "redesign" (their notes and stage record are on branch
`ux/cancellable-lesson-steps`, `docs/reviews/ux-cancellable-lesson-steps-design.md` and
`ux-lesson-steps-in-background-design.md`, not on main at this writing). Revision 1 of this spec was reviewed
"rework". All three reviews are kept outside the repository. §3 says what is kept and what is not proposed again;
§18 traces every blocker and major of all three to the section or stage that answers it.

**Depends on:** UX-115 (Close keeps a saved, ungraded answer as an unassessed answer), being fixed now on branch
`ux/cancellable-lesson-steps`; LS3 and LS7 must not land before it.

References are repo-relative. `S` = `src/learnloop/teacher/service.py`, `H` = `src/learnloop_sidecar/handlers/lesson.py`,
`PJ` = `src/learnloop_sidecar/polled_jobs.py`, `LDS` = `src/learnloop/scheduling/lesson_delayed_serve.py`,
`LV` = `apps/learnloop-tauri/src/screens/LessonView.tsx`. Line numbers are at the base commit.

## 1. Standing rules that bind this spec

- **Avoid strictness that starves cold-check data** (the owner's standing lean). §6.4 says what the chosen rule costs
  and why it is small.
- **Proportionate protection** (owner, 2026-10-24): block only on realistic learner-visible harm or unapproved spend.
- **No made-up constants** (owner, 2026-10-24): every bound is a named parameter derived from an existing one (§16).
- **No kill switch** unless argued (owner, 2026-11-16); none is argued. **No shadow stages.** **Persisted meaning**
  changes follow `docs/algorithm-change-playbook.md`; this spec says "next tag" and assigns no number (another session
  may take `mvp-0.88`).
- **Public repository:** no learner data in tests or fixtures; synthetic text only.
- **Never resend a paid request on the learner's behalf.** A second paid call is an explicit act with honest words.

## 2. What exists today (checked at the base commit)

### 2.1 Why everything waits

The sidecar's stdin loop calls each handler inline (`src/learnloop_sidecar/server.py:37-53`); the desktop's Rust client
keeps one mutex across the whole call, one request in flight (`apps/learnloop-tauri/src-tauri/src/sidecar.rs`,
`call_issued_in` from line 219; 16-minute timeout at line 14). A polled job passes both: the starting request answers at
once, the work runs on a thread the context owns, short polls read its state (`PJ:1-30`; the companion's answer already
works so). All three reviews found this sound.

### 2.2 What a lesson step writes, in order

`take_turn` (`S:1142-1205`): load the state; the lesson's spend gate (`S:674-694`); the protection check; `recover`
(an interrupted turn's effects; reads and a visual can call models, `S:1013-1034`); `_finish_topic_requests` (the
resolver may be called, `S:1192`, for `close` too); then the action. A reply journals `learner_reply`, then calls the
teacher. A typed command (*Add t7*, *Library t7*) retrieves or resolves **before** its row is written (`S:1290-1343`).
`answer_prediction` attaches to whatever prediction is open now (`S:1275-1281`). A check answer saves its submission as a
checkpoint (`S:754-761`, a discard then a save), grades, then journals answer, application and `check_result` in one
transaction (`S:1429-1547`). Each teacher call saves its answer in a turn checkpoint after the receipt has finished,
and journals the accepted turn **with its reveal rows** in one transaction (`S:2083-2105`). Every write is its own
transaction, every effect is marked with its turn, and what waits is durable (`_pending_call`, `S:1079-1110`).

### 2.3 Defects on main that this spec fixes

| Defect | Where | Ledger |
|---|---|---|
| Close hides a saved, ungraded answer | `S:1239-1246` vs `S:785-808` | UX-115 (other branch) |
| After an unknown outcome the screen puts the words back although the ledger may hold them | `LV:326-330` | (D §1.7) |
| Saved answers come back with empty fields (`openCheck.submitted` unused) | `S:3394` | (D §1.6) |
| A lesson auto-resumes on mount, buying an uncertain paid request again | `LV:342` | UX-118 |
| Two app instances buy one pending turn twice, each with its own spend reading | `S:581-595` | (reviews 1, 2) |
| An answer (practice, phone, inline check) can commit while a lesson turn runs in another process, so its coldness depends on whether the turn's reveal rows committed first | no rule | (review 2, blocker 4) |
| Another process's published check is missing from a turn's guards and reveal rows; a view's probe serve reloads only when the probe's own item is missing | `S:2243`, `LDS:184-221`, `teacher/probes.py:339` | UX-117 |
| An ordinary item written during a turn is not in its inventory; `upsert_practice_item` writes a file with no registration row, and a known item edited meanwhile is read from the stale snapshot | `vault/writer.py:265`, `content/authoring/item_authoring.py:140` | UX-116 |
| `lesson_turns` and `reveal_events` are not fenced, so a process loaded before an activation can commit old accounting after it | `db/writer_fence.py:98` (`GUARDED`) | (review 3) |
| `lesson.goal` makes a model call on the serial loop | `H:336-351` | (v2 L2) |
| A polled job whose thread fails to start stays registered | `PJ:339-396` (registration `:365`, spawn `:395`) | (review 2) |
| The close reads partial receipts and probe statuses before its transaction | `S:2737-2750` | (new) |
| A paid answer can be marked finished on its receipt and lost before it is saved: the receipt's finish precedes the save and is itself best-effort; the grader keeps its paid result after the call returns | `ai/transport.py:263`, `ai/structured_contracts.py:454`, `ai/execution.py:681-691`, `teacher/checks.py:262-330` | (review 2) |
| A capture failure loses its type in `_teach_loop`, `_teach`'s `finally` and grading's broad `except`; Stop's fallback closes the lesson on any teacher failure | `S:1667-1690`, `S:1641-1645`, `S:1466` | (review 3) |

### 2.4 Exposure today, and the one assumption that breaks

Every accepted turn writes `tutor_answer` (and `source_review`) reveal rows for each item on the lesson's LOs, in the
turn's own transaction, basis `lesson:<id>` (`source_retrieval/display_accounting.py:158-181`); from TE8a, grader
feedback and a served probe's question likewise (`S:2192-2213`). Every "was the answer shown" reader reads these rows:
`serve_eligibility`, `reveal_ledger.production_admissibility`, `attempts/delayed_check_exposure.py`, the probe answer's
independence, AD's pre-exposure, lesson weight, intervention outcomes. On main the screen shows a turn within
milliseconds of its acceptance, so "accepted" and "shown" coincide. In the background they come apart. Revision 1 tried
to move every reader to "shown"; revision 2 keeps "accepted" and stops answers from being given in the gap (§6).

## 3. The rejected designs: kept, and not proposed again

**Not proposed again:** D's accept/resume split with a step id written into lesson rows; D's in-memory exclusivity;
request-boundary cancellation as the first deliverable; v2's "turn whole and unchanged, no durable additions"; v2's
lock **as a publication gate** (starvation) and its deferred boundaries replayed "as of" a cutoff (backdating);
acknowledgment by "a learner row after the seq at Send"; a completed receipt as proof the answer was saved; revision
1's presentation-gated exposure as a dependency of the goals (deferred to LP); revision 1's "settled prefix" boundary.

**Kept, because the reviews found them sound:** the polled-job transport; an independently loaded worker vault; an OS
lock released on process death, never on a timer, re-entrant by explicit token; contended views that write nothing;
every model-reaching action through the job, Close included; atomic journal acknowledgment in a separate outbox; a
durable `started` receipt read as "unknown" (never as proof of a charge); provider work outside transactions with
bounded capture retry and no resend; WORKFLOW classification of the outbox; Cancel optional and later.

## 4. The design in one page

1. **Ownership (LS2).** One `flock` per vault beside the database, released on process death. A lesson step holds it
   **exclusively**; an answer submission and the probe worker's journal commit hold it **shared**. So a step and an
   answer never overlap, on any host on the machine, and two steps never overlap.
2. **Durable input (LS3).** What the learner sent goes into an outbox before any work, keyed by a client request id,
   bound to its lesson, reference and revision, validated under ownership, acknowledged exactly in the transaction that
   records it, with text-free tombstones that outlive every run.
3. **Paid results (LS4).** A teacher's or grader's answer is captured in the same fenced transaction that finishes its
   receipt; a `started` receipt of any lesson phase reads "outcome unknown"; nothing resends by itself.
4. **Inventory and registration (LS5).** An item is servable only once registered with its revision; guards and reveal
   accounting read the registered inventory inside their writing transaction; a newly registered item is reconciled
   against the lesson displays already written on its LO; the affected writes are fenced.
5. **The hold (LS6, "LS6-lite").** Exposure stays at acceptance exactly as on main. While a lesson step runs, no
   evidence-bearing answer can be submitted anywhere on the vault. TE8a boundaries that meet a running step wait for it;
   a step's admission first screens and publishes its lesson's due generated checks.
6. Then **LS7** runs every model-reaching lesson action as a polled job, **LS8** gives the screen its states, **LS9**
   (if wanted) adds Cancel, and **LP** (optional, later) is presentation-gated exposure. **LS0, LS1, LS1b** fix
   pre-existing defects early.

## 5. Durable input (LS3)

### 5.1 The table

`lesson_inputs` (role `WORKFLOW`; never cleared by a rebuild, never replayed; added to `CAPTURE_EXCLUDED_TABLES`, so it
is excluded from the dataset JSONL; it is included in database backups, of which the export's `snapshot.sqlite` is one;
read by no rule and by no AD reader).

| Column | Meaning |
|---|---|
| `request_id` | primary key; a ULID the client mints before dispatch and reuses on every resend of the same input |
| `lesson_id` | the lesson; for an opening, the id minted at admission (§10.2) |
| `action`, `ref_json` | the action and its exact reference: `check_ref`, `probe_ref`, `prediction_ref` (the id of the turn that posed the prediction), the offer a typed command names, an opening's entry, LOs and selection |
| `based_on_seq` | the revision: the lesson's last row the screen had shown when the learner pressed Send |
| `replaces` | a `returned` request this input replaces, if any |
| `payload_json` | the learner's words; released per §5.4 |
| `input_hash` | hash of lesson, action, reference, revision and payload: the same id with another input is `request_reused` |
| `state` | `pending`, then one terminal: `journaled`, `done`, `settled`, `returned` (§5.3) |
| `disposition`, `result_turn_id` | the refusal code for `returned`; the lesson row the terminal state names otherwise |
| `admitted_by`, `created_at`, `resolved_at` | the sidecar run that admitted it (a `pending` row of a gone run is orphaned); instants |

### 5.2 Validation under ownership

The input is checked inside the job, holding the exclusive lock, before anything is consumed:

- **Referenced actions** (`answer_check`, `answer_probe`, `answer_prediction`, `teach_anyway`, a typed command) must
  name exactly the open check, probe, prediction, preparing probe, or unsettled offer; otherwise `returned` with
  `stale_check`, `stale_probe`, `stale_prediction`, `stale_offer`. `answer_prediction` gains `prediction_ref`, so an
  answer typed against prediction P1 in one window can never attach to P2 opened by another.
- **Free replies and commands** must be based on the lesson's latest learner-visible row (a teacher turn, a check
  result, a probe served, a close): if newer output exists past `based_on_seq`, the input is `returned(stale_revision)`,
  and the screen shows the new output with the words back in the box (*The teacher said something new. Read it, then
  send your message again.*). This is how "the learner sees intervening output before continuing" is enforced.
- **Control actions** (`stop`, `close`, `resume`) are not bound to content; `close` from Today needs no revision.

### 5.3 Every action's resolution

`journaled`: the input itself is recorded in a journal row. `done`: a control action, naming the durable row its work
produced. `settled`: the lesson already holds exactly this input or decision (same reference and text, or the offer
already settled), naming that row; decided by exact identity, never by "a later row". `returned`: the input cannot be
used; the code says why. Each terminal state is written **in the transaction of the row it names**.

| Action | Success | No-op | Refused | Interrupted |
|---|---|---|---|---|
| `reply` (words) | `journaled` (`learner_reply`) | — | `returned` (empty, `probe_open`, `stale_revision`, lesson closed) | `pending` |
| `reply` (*Library t7*) | `journaled` (`library_lookup`) | `settled` (offer settled) | `returned(stale_offer)` | `pending` (the retrieval ran or not) |
| `reply` (*Add t7*, *Skip*) | `journaled` (`topic_requested`, `topic_declined`, or `topic_refused` when the resolution changed: the command was consumed) | `settled` | `returned(stale_offer)`; an outage of the resolver: `pending` | `pending` |
| `answer_prediction` | `journaled` (`prediction_answer`) | — | `returned(stale_prediction)` | `pending` |
| `answer_check` | `journaled` (the answer row, in the grade's transaction) | `settled` (this text already answered under its attempt) | `returned(stale_check)`; grading failed: `pending`, submission saved, Submit resends the same id | `pending` |
| `answer_probe` | `journaled` (`probe_answer`, in `record_answer`'s transaction) | `settled` | `returned(stale_probe)`; grading failed: `pending` | `pending` |
| `stop` | `journaled` (`learner_stop`) | — | `returned(lesson_closed)` | `pending` |
| `teach_anyway` | `done` (`probe_retired`) | — | `returned(stale_probe)` | `pending` |
| `resume` | `done` (the accepted turn, or the close, it produced) | `done` (nothing pending: names the lesson's last row) | `returned` (code) | `pending` (text-free; the lesson's own state offers *Continue*) |
| `close` | `done` (`close`) **and**, in the same transaction, the request that saved an ungraded submission `journaled` (the unassessed answer row, UX-115), and every other pending input of the lesson `returned(lesson_closed)` | `done` (already closed) | — | `pending` |
| `open` | `journaled` (the lesson row and its `open` turn) | `settled` (`lesson_exists`) | `returned` (code) | `pending`, found vault-wide (§5.5) |

The service receives an `intake` handle (`acknowledge(connection, state, row_id)`, `settle`, `done`); each site in the
table calls it. No lesson row gains a key, so no transcript, prompt, checkpoint key or identity pin moves.

### 5.4 Retention

- **Payloads** are released (set NULL) only when the input is `journaled` or `settled` (the journal holds the words),
  or when the learner explicitly discards it, or when a replacement naming it in `replaces` is itself `journaled`.
  Rendering returned words in a box never releases them. A `returned` or `pending` row keeps its words across crashes.
- **Tombstones** (terminal rows with no payload: id, lesson, action, state, result row, hash, times) are kept
  indefinitely; they are about a hundred bytes per input, and they are what makes a retry of a lost response exact
  after any restart or from another instance. No run prunes them.
- The export: excluded from the dataset JSONL; included in database backups, as `lesson_turns` is. Main's saved,
  ungraded answers (`lesson_answer_submission`) are in the exported `model_work_checkpoints`; Q7.
- The migration-head fixture gains the table **empty**, asserted by a test.

### 5.5 Reconciliation

| Situation | What the screen does |
|---|---|
| Leaving the screen, the job running | Today and the lesson show "the teacher is writing"; on return the screen attaches by `request_id` |
| A lost response | `lesson.step_job(request_id)` answers from the job or the outbox row; new words are never sent |
| `pending`, no live job (a failure before journaling, or an orphan after a restart) | the words in the box: *This didn't reach the lesson. Send it again?*; Send resends the **same** id after validation (§5.2); never sent by itself |
| `returned` | the words in the box with the refusal's line, until discarded or replaced |
| An opening `pending` with no lesson row (died during its resolution) | `lesson.pending_inputs` is vault-wide: Today shows *A lesson you started didn't open: "…"* with *Start it again* (same id) or *Discard* |
| The same id again; another input under it | the job or the terminal state is answered; `request_reused` |
| Two windows | each clears only on its own ids' terminal states |

## 6. The hold (LS6, "LS6-lite"): exposure at acceptance, no answers during a step

### 6.1 The rule

Exposure accounting stays exactly as on main: reveal rows at acceptance, in the accepting transaction. **While a lesson
step runs on a vault, no evidence-bearing answer can be submitted on that vault.** "A step runs" means the exclusive
lesson lock is held by a step (LS2). The lesson's own answers inside the step (its check and probe answers) are the
step itself and pass by its token.

- **Held:** every submission that writes a practice attempt or grades a learner's answer: practice and Check once
  submissions, cold and delayed checks, Reader inline check submissions (`check.submit_inline`), diagnostic probe and
  placement answers, exam attempts, the phone host's submissions, the CLI's and TUI's attempts. LS6's step 0 lists
  every writer of `practice_attempts` and every grading door (a census test fails on a new one outside the gate).
- **Not held:** reading, the Reader, browsing, Today and the plan, opening and typing into any question, hints and the
  tutor, beginning an inline check, lesson views, notes.
- **How:** a submission takes the lesson lock **shared** at its entry, before grading and before any other lock, and
  holds it until its attempt commits. If a step holds it, the submission is refused at once (`step_running`), before
  anything is graded or paid. A step's admission waits at most `admission_wait` for shared holders, then answers
  `lesson_busy` (*Your practice answer is being checked; send this when it's done*). So neither side is ever refused
  after paying.
- **What the learner sees:** the Submit button of every held surface reads *Submit · when the teacher finishes* and is
  disabled while a step runs, re-enabling itself when the step ends (the surfaces read a cheap `step_running` field the
  sidecar adds to their existing reads; the phone likewise, *Answers wait while your lesson's teacher is writing on the
  desktop*). The server refusal is the backstop for a race or another host. **A typed answer is never lost:** a refused
  submission clears nothing; the field keeps its text, and surfaces with draft persistence keep it across a restart as
  they do today. Nothing is auto-submitted when the step ends: Submit is the learner's act.

**Refuse, not queue.** A queued answer would be committed after the step, so it would be judged against the step's
reveal rows anyway, and it would be an automatic send. Refusing with the button disabled says the same thing honestly.

### 6.2 Boundaries: a boundary that meets a step waits for it

A TE8a boundary (session end and start, vault open, the day's first plan) takes the lesson lock **shared**,
non-blocking. If no step runs, it writes as today. If a step runs, the boundary is **owed** in the context's memory and
written, at its write time, by the first of: this context's next request once no step runs; this context's next step
admission (before it takes the lock exclusively); the next boundary or close anywhere. A process that exits with an
owed boundary loses it, and the next process's vault-open boundary writes what landed, which is TE8a's existing retry
("the next boundary writes what was missed").

The receipt's meaning is **main's, unchanged**: what had landed when the receipt is written, dated from the lesson's
last activity then (`teacher/open_lessons.py:80-107`). No cutoff is reproduced, nothing is backdated, and a boundary
never reads a journal in the middle of a live step (only a crash can leave one, as on main). The day latch
(`handlers/daily_plan.py:443-446`) cannot swallow an owed boundary, which is held apart from it. The cost: checks
committed by an owed boundary are dated from up to one step later than if the boundary had run at once. This answers
review 3's "settled-prefix" finding by not needing a prefix: no boundary runs against a live step's partial journal.

### 6.3 Delayed-check publication: a critical section at step admission

With no answer possible during a step, publication needs no extra holding: a check published during a step cannot be
answered until the step ends, and a turn accepted after its publication accounts it (LS5's inventory). TE8a's rule stays
as built: a partial receipt's generated check is claimed only while its lesson's `MAX(seq)` equals its latest passing
screen's turn.

**Liveness without timing.** The screen at serve is model-free (`teacher/delayed_generated.py:297-337`, one write
transaction). So each step's job, holding the exclusive lock and before its first write, runs a **priority drain** for
its lesson: every due generated check of that lesson is screened against the journal as it stands and, if it passes,
claimed and its file written (vault lock, then database), all before the step can move the journal. Under the exclusive
lock nothing else appends to that lesson (the probe worker's commits are shared holders, excluded while the step holds
it), so the screen's turn is still the latest at the claim. Therefore a due check is published at the latest at its
lesson's next step (or earlier, at a serving build), unless its screen fails, which is terminal (`exposed`). A crash
between claim and file is repaired by the next drain or serving build before any later turn, from its seal, under TE8a's
existing claimed-check rule. The worker's own screen job skips (re-queues) while a step holds the lock: a screen of a live
step's journal would be stale at once.

### 6.4 What it costs

- **An answer given after a step finished but before the learner read the reply** is judged against the reply's reveal
  rows, so on items the reply's text overlaps it counts primed (or the delayed check is withdrawn) although the reply was
  unseen. Conservative in one direction only: an answer is never counted cold after its answer was shown.
- **AD counts a landed node's lesson opportunity** from its receipt even if the reply that landed it is never read (as
  on main when the learner closes the window on a reply).
- **Practice submissions wait** while a step runs (30 to 83 s today); everything else in the app stays usable.

**Mitigation.** Today and every practice entry point (Today's practice start, Check once, the phone's queue) show, when
a lesson has a reply the learner has not opened, *The teacher replied in your lesson on X. Read it first?* with *Read it*
and *Practise anyway*. "Not opened" is derived from durable rows: the lesson's last accepted teacher turn is later than
the end of its lesson screen's last foreground interval (`lesson_activity_intervals`). It is a hint, read by no evidence
rule. If the learner practises anyway, the answer is recorded as usual; where it counts primed, the feedback says *Your
lesson's last reply covered this answer, so it counts as practice*, never that the learner was shown it.

**Why it is small, and what would make it large.** It touches only answers on items of the lesson's LOs whose answers
the reply overlaps, given in the window between the step's end and the learner opening the lesson, by a learner who
ignored the prompt. It becomes large if the learner habitually leaves lessons and practises the same topic before
reading replies, or if replies restate keys broadly. **The counter:** the teacher report gains "answered before reading
the reply": attempts whose priming or admissibility read found a `lesson:<id>` reveal row from a teacher turn with no
later foreground interval of that lesson before the attempt, by month, with the cold checks it cost. If it grows, LP is
the remedy.

### 6.5 Lessons opened before these stages

Nothing in LS6-lite has a tag, so no lesson is "below" it: the hold applies to every lesson on the vault, which answers
review 3's below-tag blocker (a lesson running in the background with acceptance-time reveals can no longer warm an
answer by timing, because no answer can be given while it runs). What still distinguishes old lessons is what already
did: TE8a's per-lesson tag (partial receipts only for lessons opened at `mvp-0.87`). Background execution (LS7)
requires the vault at LS5's tag, because a background step reads its inventory through LS5.

## 7. Ownership (LS2)

### 7.1 The lock

`teacher/step_lock.py`: one advisory `flock` on `lesson-step.lock` beside the database, one per database however spelled
(as `attempts/completion_lock.py`), released on close, exit and process death, never on a timer. Exclusive (`LOCK_EX`)
for a step; shared (`LOCK_SH`) for short holders that must not overlap a step but may overlap each other. Holding it is
a token, handed from the admitting request to its job and passed to internal calls (re-entrancy by token: `flock`
excludes separate opens in one process, so the loop and a job exclude each other like two processes). The holder writes
`{pid, mode, kind, lesson_id, request_id, started_at}` into the file, for words only, trusted only after a non-blocking
attempt failed. One per vault (Q2): one learner runs one lesson at a time; per-lesson ownership needs cross-lesson proofs
for a second desk window writing at once.

### 7.2 Who takes it

| Taker | Mode | On contention |
|---|---|---|
| A lesson step: synchronous `lesson.turn` (until LS7), `lesson.step` admission, every action incl. Close | exclusive, bounded `admission_wait` | `lesson_busy`, nothing written |
| `lesson.view` with writes (recovery, `finish_recorded`, a probe serve) | exclusive, non-blocking | the read-only view (§7.4) |
| An answer submission (§6.1) | shared, non-blocking | `step_running`, nothing graded |
| The probe worker's journal commit | shared, non-blocking, after its outcome is persisted (§7.5), never during generation | the outcome stays owed |
| A TE8a boundary (§6.2), the worker's screen job (§6.3) | shared, non-blocking | owed / re-queued |
| Publication at a serving build | none (TE8a's turn rule decides; §6.3) | — |

A census test lists every caller of `lessons.append_turn`, `_append`, `close_lesson`, `insert_receipt` and every
attempt writer, and fails on one outside the protocol.

### 7.3 Order

Lesson lock first, then the completion lock and the vault mutation lock in the order the code already uses, then
SQLite's writer last. The acquire asserts it is not inside a transaction, the vault lock or the completion lock. No
model request runs inside a transaction or under the vault lock; the lesson lock (either mode) is the only lock held
across one. `_spent_usd` is read under the exclusive lock. LS2 proves the order over indirect callers (review 3 could not
determine it); until proved it is a requirement, checked by the assertion.

### 7.4 The read-only view

Without the lock a view runs no `recover`, no `finish_recorded`, no probe serve (a ready probe reads *A quick question
is waiting*), and adds `step: {running, lesson_id}`. With it, main's view, after draining owed probe outcomes.

### 7.5 The probe worker's owed outcome

The worker persists its **complete** outcome before its generation job becomes terminal, in one transaction with the
job's terminal state: `READY` with the item id and the admission receipt, or `REFUSED` with the reason, in a new
`lesson_probe_outcomes` table (role `WORKFLOW`; migration). It then tries the shared lock and journals the outcome; on
contention the outcome stays owed. Drains (the next exclusive holder at acquisition, a writing view, the worker's next
pass) journal it from the stored outcome and **never regenerate**. If the lesson closed or the probe is no longer
preparing when it is drained: a `READY` item is retired (`lesson_probe_unused`, as `record_ready`'s late path does), a
`REFUSED` writes nothing. A drained outcome is marked journaled in the journal's transaction.

### 7.6 Where the guarantee holds

- **POSIX hosts** (the platforms the app targets): the guarantee is cross-process.
- **No `fcntl`** (Windows): there is no cross-process ownership. The lock is in-process only, background execution is
  off, and two instances or a second host on one vault can still buy one turn twice and commit an answer during a step,
  as on main today. This is a scoped guarantee, not a fail-closed one (Q10 asks whether to refuse lessons there instead).
- **The lock file cannot be created or opened**: lesson writers and held submissions are refused (*Lessons can't be
  changed on this vault right now*); views are read-only.
- **Synced or network vaults**: `flock` covers one machine's inode; SQLite on such folders is already unsafe. Out of
  scope.

## 8. Paid results (LS4)

### 8.1 The capture contract

A capture is the paid answer, stored restorably, in **the same transaction that finishes its receipt**, with an explicit
writer-fence check in that transaction (receipts and checkpoints have no fence trigger today; the capture writes a fenced
marker or calls the fence's check, so a stale writer's capture rolls back whole). Provider work stays outside it.

| | Teacher turn | Grader (lesson check, probe) |
|---|---|---|
| Envelope | the turn checkpoint (key: lesson, model, exact first prompt, as today), result = the wire turn as returned, `state: retained` | the existing paid-result row (`attempts/paid_results.py`: operation `lesson_check:<attempt>` or the probe's, request hash, binding `run_id`), `state: retained` |
| Validation inside the receipt | the structured contract (schema and `TEACHER_MESSAGE_CONTRACT`) | the response's parse |
| Validation after the capture | `_contract_problem` and the guards, on the restored answer; a refusal discards it (as today) | `_validated` (pure), then `retained` → `validated` |
| Restoration | `_turn_checkpoint(...).fetch()` (as today) | `find_paid` restores `validated`; a `retained` row is validated again (validation is pure) and never re-requested |
| Publication | the accepted turn's transaction discards the checkpoint (moved inside it) | `published` in the check result's transaction (as today) |

On a busy error the job keeps the answer in memory and retries **only the capture transaction**, holding the lock, for at
most `capture_window` (§16). At the bound, or on the fence's refusal, the step ends `result_unsaved` or
`vault_upgraded_while_open`, the receipt stays `started`, and nothing is resent.

### 8.2 Typed failures survive every handler

`ResultNotSaved` (and the fence's refusal, already a `BaseException`) is re-raised before `_teach_loop`'s translation to
`plan_unavailable` / `teacher_unavailable` and **before Stop's fallback close** (a capture failure never closes a lesson
without its recap); through `_teach`'s `finally` (LS1 (d)); and through grading's broad `except` before its translation
to `grading_unavailable`. The unsafe-to-repeat state is read from durable receipts, never from the job's memory.

### 8.3 Outcome unknown, defined by the outstanding operation

Every root receipt started inside a lesson action carries `lesson_id` in `budget_json` (the existing annotation
mechanism), for every model-reaching phase: teacher, grader, resolver, retrieval reads, figure author. An opening's id is
minted at admission (§10.2), so its first request is linked before its lesson row exists. A lesson's operation is
**outstanding** when one of its receipts is `started` and no step holds the lock: `continue_note: outcome_unknown`; when
its latest receipt failed at the transport (a timeout may have been charged): `may_be_paid_again`. **Legacy rule:** a
lesson whose interrupted work (a pending call, an unexecuted turn, an unfinished topic request, an ungraded submission)
has no annotated receipt since its last journal row is read as `outcome_unknown`. Nothing sends a lesson's request
without the learner's act in that lesson; the auto-resume goes (LS0). A strict "never charged twice" needs provider
idempotency; this makes a second charge explicit.

## 9. Inventory and registration (LS5)

- **Registration before servable.** Every item writer (`vault/writer.py`'s `upsert_practice_item`, authoring, minting,
  publication of a generated check, ingestion) registers the item's id, LO and revision hash in the database, under the
  vault lock, in the section that writes its file. No door serves an item cold until its registration commits with the
  revision being served. Store: a new registry table, or a revision column on an existing item table if every writer can
  write it; step 0 decides (migration either way).
- **The inventory** (`lesson_inventory(vault, connection, learning_object_ids)`) is the registered items on those LOs,
  each read from the snapshot when the snapshot's revision equals the registered one, else from its sealed payload or a
  fresh read of its file (cached-revision validation). An item that cannot be read back fails the display closed. It is
  read **inside the writing transaction** (`BEGIN IMMEDIATE`, `db/repositories.py:382-410`) on every exposure-writing path:
  the accepted turn, grader feedback, `finish_recorded`, a view's probe serve; and by the guards at each teacher call and
  again inside the accepting transaction.
- **Reconciliation at registration.** A newly registered item is reconciled, in its registration's transaction, against
  every lesson display already accounted on its LO (accepted turns, visuals, feedback, served probe questions): the reveal
  rows those displays would have written for it are written, dated at registration, basis `lesson:<id>`. No earlier
  attempt on it exists, so no past verdict moves. A generated check's own committing lesson is skipped: its screen judged
  those displays (TE8a), and an item-specific row however small would make the check never cold.
- **Fencing.** Migration-backed fence triggers on the writes LS5's meaning governs: `lesson_turns` inserts of accepted
  teacher turns and their effects, and `reveal_events` inserts. A process loaded before LS5's activation then cannot commit
  an accepted turn or its old accounting after it: the trigger refuses, the turn's whole transaction (turn, reveal rows)
  rolls back, its paid answer stays captured (LS4), and the next request reloads and reuses it. Legacy path: as for every
  fenced table, a vault with no fence row is unfenced until its first fence-aware activation.

So **LS5 needs a migration and a tag** (it writes reveal rows the old code missed, withholds turns stating a newly
registered key, and changes which items are servable).

## 10. Background execution (LS7)

### 10.1 What runs where

Every `lesson.turn` action that can reach a model is a polled job: `open`, `reply` (and commands), `answer_prediction`,
`answer_check`, `answer_probe`, `stop`, `resume`, `teach_anyway`, `close` (it can reach the resolver, `S:1192`).
Synchronous and model-free: `lesson.view`, `lesson.list`, `lesson.open_lessons`, `lesson.activity`, `lesson.suggestion`,
`lesson.suggestion_respond`, `lesson.pending_inputs`, `lesson.input_release`. New desktop-only RPCs (pinned in
`tests/test_mobile_allowlist.py`): `lesson.step(request_id, …)`, `lesson.step_job(request_id)`. `lesson.turn` stays a thin
wrapper over the same path, waiting inline (tests, the harness). Requires the background capability (POSIX locking) and
the vault at LS5's tag.

### 10.2 Admission

On the request thread: (1) the handler's no-write checks and owed after-hooks; (2) the exclusive lock, bounded; busy:
`lesson_busy`, nothing written; (3) reserve registry capacity and the request id without inserting; (4) write the outbox
row (an opening's lesson id minted into it); (5) register and spawn as one step: if the thread cannot start, both
registry entries are removed (LS1 (a)), the outbox row is `returned(admission_failed)` with its words kept, the lock is
released; (6) the job owns the token from here and releases it in its `finally` after its last write. A death between (4)
and (6) leaves an orphaned `pending` row and an OS-released lock.

### 10.3 The job

First, under the exclusive lock: owed boundaries of this context (§6.2), owed probe outcomes (§7.5), the priority drain
of its lesson's due checks (§6.3). Then the handler's body with the intake handle, the token, the lesson annotation, the
receipts owner `lesson.step:<request_id>`, its writer-fence scope from `background_jobs.spawn`, and **its own vault**,
loaded at its start off the loop (freshness for exposure comes from LS5's inventory). The job's result is **job state**,
not a delivery: `lesson.step_job` answers `running` (with `phase` and whether a request was sent), `done` (the lesson
view), or `failed` (the typed error; the plan-first fallback offer relayed once under the action `lesson.turn`, so one
"Use OpenRouter instead" grant covers the lesson). After a restart it answers from the outbox.

### 10.4 After a step, leaving, exiting

After-hooks (a reload when the vault changed or a typed goal opened, the worker's wake, figure prefetch) carry the job's
vault key and epoch and run once on the loop at the next request whose context still has them; otherwise dropped. Leaving
the screen stops nothing. Exiting the app ends the process: the lock goes with it, a `started` receipt stays, an
unjournaled input stays `pending`; the next run shows both. A wedged worker keeps the lock until restart (never on a
timer); after `slow_notice_after` the screen says restarting stops it and the words are kept.

## 11. True Cancel (LS9, later, if wanted)

Cancel refuses the step's **next** model request before it is admitted; it never unsends an admitted request (finished,
paid, kept) and never takes back journaled words. The lesson gate's `admit` takes the job's control lock, checks
`cancelled`, writes `spend_reserved`, returns; Cancel takes the same lock, so after `admit` returns the request is "already
sent; it will be kept". Grading's cancel check moves before its `agent_run` row. Postconditions, each an outage state
*Continue* answers:

| Cancelled | Ledger after | Outbox |
|---|---|---|
| reply or prediction, before the teacher's request | the step journaled, awaiting the teacher | `journaled` |
| any action, during recovery or `_finish_topic_requests`, before journaling; a command before its retrieval or resolution | what recovery committed; nothing of the command | `returned(cancelled)`, words kept |
| check or probe answer, before the grader's request | submission saved, no attempt, no run row | `pending` |
| during the grader's request | grade, application, result as without cancel; the teacher not asked | `journaled` |
| a read follow-up or re-ask not yet admitted | the accepted turn kept; the follow-up owed | `journaled` |
| stop, before the recap | `learner_stop` journaled, lesson open awaiting its recap (Q9) | `journaled` |
| an opening, before its lesson row | no lesson; topics a typed opening's plan created stay, and the words say so | `returned(cancelled)` |
| an opening, after its lesson row | the lesson awaiting its first turn | `journaled` |

## 12. The screen (LS8)

The remade lesson screen's look, no new visual language.

| State | Words | Controls |
|---|---|---|
| Waiting | *◐ The teacher is writing… · Stop waiting* / *This can take a minute or two. You can leave: the reply will be here when you come back.* (likewise checking, planning) | *Stop waiting* |
| Left / back still running / back finished | *The teacher is still writing. Your lesson is on Today.* / the waiting line, attached / the reply in place | — |
| Failed (outage) | as today, with *Use OpenRouter instead* when offered | *Try again* |
| Outcome unknown | *LearnLoop closed while the teacher was working, so it isn't known whether it finished. Continue asks again, which may be paid a second time.* (subscription: *…counts against your plan again.*) | *Continue*, never automatic |
| Reply not saved | *The teacher's reply arrived but couldn't be saved. Continue asks again, which may be paid a second time.* | *Continue* |
| Unsent / returned / stale revision | §5.5's and §5.2's lines, the words in the box | Send (same id), *Discard* |
| Another step running | *The teacher is writing in another lesson* (*another LearnLoop window*)*. You can send this when that's done.* | Send returns when it ends |
| Very long | *This is taking much longer than it should. Restarting LearnLoop stops it; your words are kept.* | *Stop waiting* |

**Reason codes and copy for withdrawn checks** (review 3, minor): a check withdrawn because generated lesson text
overlapped its answer says *a lesson reply covered the answer to this question*, never "the lesson had already shown the
answer" (`LV:110` today), unless the learner had opened that reply; a check refused because accounting was unavailable
says so; a guard failure names its kind (exam material, a check's key), never always "exam". **Keyboard:** *Stop waiting*
right after the waiting line in the tab order; focus to the state's primary on settle; no new shortcut (Q12). **Desk
window:** the waiting line without the link, polling only while live. **Today / Lessons tab:** *· the teacher is writing*,
*· the teacher replied* (the §6.4 derivation), *· needs you* (unknown outcome, unsent words); pending openings (§5.5);
*Close it* hidden while a step runs. **Held surfaces:** §6.1's Submit wording. **Phone:** the held Submit and the
read-it-first prompt; no lesson writer.

## 13. Stages

Each stage lands alone from a clean worktree; per step `scripts/affected_tests.py`'s files, ruff, lint-imports, identity
pins, ratchets, references regenerated; the landing gate before push; an adversarial review after the stage. Lanes:
default (in-process through `server._handle`, `StructuredClientFake` doubles that block on an event), durability/WAL,
subprocess (a second process, or one killed), frontend (vitest, the harness).

### 13.1 LS0: the screen's pre-existing defects

Scope: no auto-resume on mount (`LV:342`), Today's *Continue* only opens; after `outcome_unknown` / `sidecar_timeout` the
words go into a *This may not have been sent* panel (*Send again* / *Discard*), never silently into the box (interim until
LS3); saved answers fill empty fields from `submitted`; withdrawn-check copy per §12. Persisted: nothing; no migration,
no tag. Invariants (frontend): LS0-1 no `resume` without a press, from mount, Today, a desk restore or a suggestion Start;
LS0-2 an unknown outcome never refills the box silently; LS0-3 saved fields fill, typed ones are never overwritten.
Cost: one press after an outage. Review focus: any remaining automatic `resume`.

### 13.2 LS1: the sidecar's pre-existing defects

Scope: (a) `PJ.start` removes both registry entries when its thread cannot start, for every polled-job user; (b)
`_save_submission` in one transaction; (c) `_close` re-reads closed state, partial receipts and probe statuses inside its
transaction; (d) `_teach`'s `finally` chains a cleanup failure instead of replacing the primary one. Persisted: nothing;
no migration, no tag. Invariants: LS1-1 a forced thread-start failure leaves no job or remembered id (default); LS1-2 a
crash between discard and save leaves old or new, never none (default, fault injection); LS1-3 a partial receipt or a
READY committed by another connection before a close is re-listed or retired once (subprocess); LS1-4 a busy usage append
raises the teacher's failure (default). Review focus: that (c) re-reads everything the close decides on.

### 13.3 LS1b: `lesson.goal` off the loop

Scope: `lesson.goal_job`, the goal box polling; it writes what it writes today. No lesson row, no lock. Persisted:
nothing; no migration, no tag. Invariant: LS1b-1 `rpc.ping` and a Today read answer while the resolver is blocked
(default, through `serve()`). Review focus: a vault switch during the job.

### 13.4 LS2: ownership

Scope: §7: the lock with both modes, the takers, the read-only view, `_spent_usd` under it, the order assertion, the
census, the probe outcome table and drain, the scoped guarantee, `working` on `lesson.list` / `lesson.open_lessons`.
Persisted: the lock file; **migration** (`lesson_probe_outcomes`, `WORKFLOW`, the fixture). Tag: none (it excludes; no
reading changes). Invariants: LS2-1 two sidecars resuming one pending turn send one request, one turn, one reservation
(subprocess); LS2-2 SIGKILL of the holder frees the lock at once (subprocess; never a context drop as a stand-in); LS2-3 a
view while another process holds the lock writes nothing, and the next holder writes the owed result once (subprocess);
LS2-4 a probe outcome produced while the lock is held is persisted with the job's terminal state, survives a restart, is
journaled once, never regenerated, and retired if its lesson closed (subprocess); LS2-5 the acquire refuses inside a
transaction, the vault lock or the completion lock (default); LS2-6 without `fcntl` the background capability is off
(default, simulated); LS2-7 an unopenable lock file refuses writers and held submissions (default); LS2-8 the census
(static). Cost: a second lesson waits. Review focus: writers outside the census; the order over indirect callers; the
token handoff; a stream of shared holders against a waiting step (each holds one submission).

### 13.5 LS3: durable input

Scope: §5 whole; `lesson.turn` takes `request_id` and the exact references; `lesson.pending_inputs`,
`lesson.input_release`; the screen's app-level map replaces LS0's panel. After UX-115 and LS2. Persisted: **migration**
(`lesson_inputs`, `WORKFLOW`, `CAPTURE_EXCLUDED_TABLES`, the empty-fixture assertion, earlier migrations' added-object
sets); the submission record gains `request_id`. Tag: none (transport state). Invariants: LS3-1 the input is in the outbox
before any model request of its action (default); LS3-2 each row of §5.3's table, for success, no-op, refusal and an
injected crash before and after the named row's commit (default); LS3-3 the same id twice: one row, one request; another
input: `request_reused` (default); LS3-4 a P1 answer from a second window after P2 opened is `returned(stale_prediction)`,
and a reply based on an old revision is `returned(stale_revision)` (default); LS3-5 a retry of a journaled id after a
restart and from another instance is answered from its tombstone (subprocess); LS3-6 an opening killed during its
resolution is listed vault-wide and resent under its id (subprocess); LS3-7 returned words survive a crash after being
restored into the box, and are released only by discard or a journaled replacement (frontend + default); LS3-8 Close
resolves its own request, the saved submission's and the lesson's other pending inputs in one transaction (default);
LS3-9 no JSONL file of the export contains an outbox row (default). Cost: one short write per input. Review focus:
exactness of every terminal state; revision validation; the export wording.

### 13.6 LS4: paid results

Scope: §8. Persisted: no table; receipts gain a `budget_json` key; no migration. Tag: none (step 0 confirms no identity pin
hashes `budget_json`, and that the teacher's prompt and checkpoint key are unchanged). Invariants: LS4-1 the write lock
held by another connection at the capture, below the window: one request, the turn recorded; above: one request, no turn,
receipt `started`, `result_unsaved` on the screen (durability); LS4-2 the fence's refusal rolls back receipt and capture
together (default); LS4-3 no receipt of a teacher or grader purpose is `completed` without its restorable envelope, under
faults at every write (default); LS4-4 a `retained` grade is validated again and published without a second request
(default); LS4-5 a capture failure during Stop leaves the lesson open and the error typed (default); LS4-6 a `started`
receipt of any phase (resolver, read, figure, teacher, grader) reads `outcome_unknown`; a legacy interrupted lesson
likewise (default); LS4-7 an opening killed in its first request has its receipt linked to the minted lesson (subprocess).
Cost: latency only under contention. Review focus: uncovered capture paths (a correction's re-ask, a schema repair).

### 13.7 LS5: inventory and registration

Scope: §9. Persisted: **migration** (the registry or its column; fence triggers on `lesson_turns` acceptance writes and
`reveal_events`; the fixture). Meaning: **next tag** (`idempotent_projection`, one constant, one upgrade row, one test
row), gated on the vault's tag. Invariants: LS5-1 a check published by another process after the step loaded its vault:
the turn's overlap writes its row, a turn stating its key is withheld (subprocess); LS5-2 an ordinary item written during
a step is not servable until registered, and once registered is reconciled against the step's turn (default); LS5-3 a known
item edited during a step is accounted by its new revision (default); LS5-4 a view's probe serve accounts another process's
publication (subprocess); LS5-5 an old process across the activation cannot commit an accepted turn or reveal row after it,
and its paid answer is reused by the next process (subprocess); LS5-6 a generated check's own lesson's displays write no
row at its publication (default); LS5-7 below the tag, rows equal the predecessor's (default). Replay: ledgers only;
rebuild byte-equal. Cost: one registered-item read per display, measured on a large synthetic fixture (not assumed).
Review focus: every item writer and serve door; the registration's place in the vault-locked section.

### 13.8 LS6: the hold ("LS6-lite")

Scope: §6: the shared-lock gate on every evidence submission (sidecar handlers, phone host, CLI, TUI) with the census;
`step_running` on held surfaces' reads and their Submit wording; owed boundaries; the priority drain at step admission
(runs in the synchronous `lesson.turn` too); the screen job's skip; the read-it-first prompt and the teacher report's
counter. Persisted: nothing new; no migration. Tag: **none** (no reading changes: exposure as on main; boundaries keep
main's meaning; publication keeps TE8a's rule). Invariants: LS6-1 with a step blocked mid-request, a practice submit, an
inline check submit and a phone submission are refused before any grade (subprocess for the phone host); LS6-2 a submit
already grading makes a step admission answer `lesson_busy`, and its attempt commits (durability); LS6-3 the step's own
check answer passes (default); LS6-4 a boundary during a step writes nothing then, and exactly once after it, by each drain
route (durability); LS6-5 a due generated check of the stepping lesson is screened and published before the step's first
write; a crash between claim and file is repaired before the next turn (default); LS6-6 the counter counts an attempt
made after a step and before the lesson was opened (default); LS6-7 a refused submission keeps the field (frontend).
Cost: §6.4. Review focus: every attempt writer in the census; the drain's ordering; the counter's definition.

### 13.9 LS7: background execution

Scope: §10. Persisted: nothing new; no migration, no tag. Invariants: LS7-1 `rpc.ping`, a Today read and `lesson.list`
answer through `serve()` while the teacher is blocked; the Rust mutex is free between polls (default; Rust unit test);
LS7-2 forced `jobs_busy` and thread-start failure leave no registry entry, the lock free, the outbox row `returned` with
its words or absent (default); LS7-3 a scripted lesson through `lesson.step` and through `lesson.turn` writes equal
ledgers, receipts and outbox states, ids and times aside (default); LS7-4 a Close whose resolver blocks leaves the loop free
(default); LS7-5 after-hooks run once, and not after a vault switch (default); LS7-6 a loop refresh of the vault during a
step raises nothing in the job (durability); LS7-7 a sidecar killed mid-request: lock free, outbox and receipt as reached,
nothing resent (subprocess). Cost: a vault load per step off the loop (measured). Review focus: admission failure paths;
hook binding; app exit.

### 13.10 LS8: the screen

Scope: §12. Persisted: nothing. Invariants (frontend, harness): LS8-1 words cleared only on their own id's terminal state;
LS8-2 leaving and returning attaches without a request; LS8-3 each state renders with its words and focus; LS8-4 nothing
auto-sends; LS8-5 no copy calls unseen material shown. Walk (owner or orchestrator): send, leave, practise (Submit waits),
return to a finished reply; kill the app mid-step; see the unknown state and unsent words.

### 13.11 LS9: true Cancel (if the owner wants it)

Scope: §11. Persisted: nothing; no migration, no tag. Invariants: LS9-1 a cancel racing `admit` either refuses with no
reservation and no receipt or reports the request admitted and keeps it (default, a barrier in the double); LS9-2 each row
of §11's table (default); LS9-3 a cancelled grade writes no run row (default). Review focus: the admission boundary.

### 13.12 LP: presentation-gated exposure (optional, later; not designed further)

The remedy if §6.4's counter shows the cost growing. Revision 1 designed it; review 3 found the following, recorded
verbatim as its entry requirements (scenario and smallest change, as the review wrote them):

1. **Generated views are not actual presentation.** "`_teach` returns `view(...)` inside the worker. LS6 enforces
   presentation in that builder; LS7 runs the handler body unchanged. Consequently a completed job can write presentations
   while the learner is away, before any poll. Even when moved to polling, an RPC can commit its presentation and then be
   discarded because the desk window paused, navigation occurred, or the connection died. Evidence still depends on
   delivery timing." Change: "Separate non-presenting job completion/state reads from delivery. Define an explicit surface
   presentation protocol and its ordering with check admission. Record what is actually observable—delivery authorization,
   render acknowledgment, or uncertain delivery—and specify uncertain-delivery treatment. Do not claim that any of these
   proves the learner read the text."
2. **Historical display ordering.** "An answer commits at 12:00:00, followed by a presentation later in that same second.
   `utc_now_iso` truncates microseconds. Historical readers using `<= attempt.created_at` can subsequently include the new
   reveal, although the original decision could not. The mvp-0.86 watermark limits **verdicts**, not raw reveal rows.
   Intervention outcomes and coldness reads are affected; lesson weight also reads reveal rows, contrary to §6.3's 'not
   displays.'" Change: "Freeze display knowledge as well as verdict knowledge, using durable commit ordering or an
   equivalent recorded exposure set. Require all historical readers to use it. Include both same-second orderings in the
   replay requirements; preserving ledger tables alone is insufficient."
3. **Generated facts still enter evidence readers.** "A background help reply withdraws another lesson's check before
   anyone sees the help. `topic_exposure` treats **any** later `lesson_checks` row, including that withdrawal, as
   `retaught_since`; an answer to the delayed check becomes primed despite no shown teaching. Separately, probe answering
   can synthesize reveals from `_taught(state)`, which reads generated text." Change: "Split protection decisions from
   evidence decisions at these readers. Bind re-teaching and probe backfill exposure to presented content and its
   historical cutoff. Keep generated-content withdrawal available without treating it as proof of shown teaching."
4. **AD opportunities and protection identities.** "An unpresented turn lands a node through its retention forecast; a
   boundary or close records it, and AD counts a lesson opportunity even if the reply is never delivered. Also, keeping
   frozen identities only at generation misses revisions first encountered at presentation and replaced before close.
   `_receipt_exposure` currently obtains reveals from the reveal ledger, so its advertised 'all generated' meaning would
   itself change." Change: "Explicitly distinguish generated node completion from delivered teaching opportunities.
   Specify what an abandoned, never-presented node contributes. Preserve presentation-time protection identities as well as
   generation-time identities, and define receipt protection exposure independently of evidence reveal rows."
5. **The settled-prefix boundary.** "A turn lands a forecast and then blocks in a read/visual before `turn_executed`. The
   proposed prefix excludes it, but the existing receipt writer independently reads all checks, forecasts, partial
   allocations, and reveals. Merely truncating `state.turns` does not define all those reads. Presentation rows and
   foreground intervals also have no journal-sequence membership rule; a newly opened, never-presented lesson may have no
   qualifying learner row at all." Change: "Define one transactional boundary snapshot, including the cutoff for every
   dependent collection, activity membership, and opening-time fallback. Persist enough cutoff information to reproduce
   the receipt's interpretation. Preserve the existing legitimate retry behavior for a boundary write that fails."
6. **Publication liveness.** "§6.5's argument assumes presentations are separated by 30–83 seconds. Views can deliver an
   accumulated sequence of already-generated rows, including feedback and visuals, from multiple processes. Its own
   'unless the screen job takes longer' exception also defeats the claimed bound. Counting refusals detects starvation but
   does not prevent it." Change: "Replace the timing argument with a specified publication opportunity: for example, a
   screen-and-claim critical section or a priority drain before admitting further presentation. Define the crash/restart
   and claim-to-file behavior without relying on teacher latency."
7. **Below-tag lessons.** "Q14 allows a lesson opened below LS6's tag to run in the background while retaining
   acceptance-time reveals. The learner leaves, practices, and receives warm/withdrawn evidence because an unseen reply
   finished. This is exactly the timing-dependent evidence blocker LS6 is meant to remove." Change: "Keep below-tag lessons
   synchronous until closed, or specify a durable, tagged transition for their remaining turns. Do not enable background
   execution for the legacy exposure path."
8. **Learner-visible explanations** (minor). "A generated but never-presented reply can legitimately withdraw a check
   under the chosen protection policy. Existing copy says 'the lesson had already shown the answer,' and §11's
   presentation-withheld copy attributes every refusal to an exam even though key/inventory guards can fail for other
   reasons." Change: "Separate generated-content conflict, demonstrated presentation, and unavailable accounting in reason
   codes and copy. Never tell the learner that unseen material was shown." (LS0 and LS8 already apply this to LS6-lite.)

Section numbers quoted above (§6.3, §6.5, §11, Q14) are revision 1's. LP would need its own migration and tag, and would
keep the hold (§6.1) or replace it explicitly.

## 14. Stage order and dependencies

| Stage | Depends on | Migration | Tag |
|---|---|---|---|
| LS0 screen defects | — | no | no |
| LS1 sidecar defects | — | no | no |
| LS1b `lesson.goal` job | LS1 (a) | no | no |
| LS2 ownership | LS1 | **yes** (`lesson_probe_outcomes`) | no |
| LS3 durable input | LS2, UX-115 | **yes** (`lesson_inputs`) | no |
| LS4 paid results | LS0, LS2 | no | no |
| LS5 inventory and registration | LS2 | **yes** (registry, fence triggers) | **next tag** |
| LS6 the hold | LS2 | no | no |
| LS7 background execution | LS1, LS3, LS4, LS5, LS6 | no | no |
| LS8 the screen | LS7 | no | no |
| LS9 true Cancel | LS7, owner yes | no | no |
| LP presentation-gated exposure | LS7, the counter's evidence, owner yes | yes | yes |

LS0, LS1, LS1b at once; LS3, LS4, LS5 and LS6 beside each other after LS2. LS6 is useful alone on the synchronous path
(it closes main's cross-process "answer during a turn" race).

## 15. Persisted meaning, in one place

Only **LS5** changes persisted meaning (one tag, `idempotent_projection`). LS6-lite changes no reading: exposure, receipts
and publication keep main's meanings; it refuses submissions and moves when owed work runs. LS2's and LS3's tables and
LS4's receipt key are workflow and audit state no rule reads. No stage backdates a row; LS5's reconciliation rows are dated
at registration, before any attempt on the item. Replay reads ledgers and recomputes none; no `DERIVED` table is added.

## 16. Parameters

| Name | Value | Why |
|---|---|---|
| `admission_wait` | the connection's `busy_timeout` | other holders hold the lock briefly (one transaction, or one submission) |
| `capture_window` | from `busy_timeout` and the longest legitimate writer (an activation, a backup), measured in LS4 | decides only when the learner is told; nothing is resent |
| `slow_notice_after` | the step's own request deadline (provider timeout plus a correction's remainder, `S:1921-1925`) | before it, a slow reply is normal |

## 17. Owner questions

1. **Submissions during a step:** refused with Submit disabled and re-enabled at the step's end (the answer kept), or
   queued and sent automatically after? *Recommended: refused;* a queued answer is judged after the step anyway.
2. **One lesson step per vault** (a second lesson or window waits)? *Recommended: yes.*
3. **Answering before reading the reply:** accept §6.4's cost with the read-it-first prompt and the counter, and build LP
   only if the counter grows? *Recommended: yes.*
4. **The read-it-first prompt** on Today and practice entry points (*Read it* / *Practise anyway*)? *Recommended: yes.*
5. **Owed boundaries** written when the step ends (checks dated up to one step later), rather than at the boundary's
   instant? *Recommended: yes.*
6. **Tombstones kept indefinitely** (about a hundred bytes per lesson input)? *Recommended: yes.*
7. **Exclude `lesson_answer_submission` checkpoints from the dataset JSONL?** *Recommended: yes, a small step beside LS3*
   (the export's collection version moves).
8. **Build true Cancel (LS9)?** *Recommended: not until "stop waiting" has been used.*
9. **Cancelling Stop before its recap** leaves the lesson open awaiting the recap? *Recommended: yes.*
10. **Without cross-process locking** (Windows): keep lessons synchronous with the duplicate-call risk stated, or refuse
    lesson mutations there? *Recommended: synchronous, stated;* the app targets POSIX hosts.
11. **LS5's reconciliation of newly registered items** against every lesson display on their LO (the review's correctness
    requirement)? *Recommended: yes.*
12. **A keyboard shortcut for Stop waiting?** *Recommended: none.*

## 18. Traceability: every blocker and major of all three reviews

R1 = design D's review, R2 = design v2's, R3 = this spec's revision 1.

| Finding | Resolved by |
|---|---|
| R1 B: a published check missing from the job's exposure inventory; `reserved_digests` | §9 inventory in the writing transaction for guards and accounting, LS5 |
| R1 B: two instances buy one turn twice; separate spend readings | §7 exclusive lock, `_spent_usd` under it, LS2 |
| R1 B: submission step id lost through grading; non-atomic replacement | §5.3 acknowledgment on the outbox in the answer row's transaction, the submission's `request_id`, LS3; LS1 (b) |
| R1 B: busy database or fence discards a paid result | §8.1 capture with the receipt, bounded retry, fence never bypassed, LS4 |
| R1 B: restart repeats an uncertain paid request | §8.3, LS0 + LS4 |
| R1 B: command inputs volatile | §5 outbox for every action, LS3 |
| R1 B: admission failure leaves a lock with no job | §10.2, LS1 (a) + LS7-2 |
| R1 M: cancel/send boundary not atomic | §11, LS9 |
| R1 M: "nothing written after accept" false | §11 postconditions; grading's check before its run row, LS9 |
| R1 M: the read-only view writes through `finish_recorded` | §7.4, LS2-3 |
| R1 M: skipped boundaries never delivered; the day latch | §6.2 owed and drained, held apart from the latch, LS6-4 |
| R1 M: Close not reliably model-free | §10.1 every action through the job, LS7-4 |
| R1 notes: context drop is not death; wedged worker; `refs.step`; app exit | LS2-2, LS7-7; §10.4; no lesson-row key (§5.3); §10.4 |
| R2 B1 (UX-118): automatic repayment; completed before saved; failed may be paid; unlinked owners | §8.1, §8.3 (every phase annotated, openings minted, legacy rule), LS0 + LS4 |
| R2 B2: sent text volatile | §5, LS3 |
| R2 B3: acknowledgment by a later row | §5.3 exact terminal states, LS3-2 |
| R2 B4: unseen background replies change evidence; one admission rule for checks and lessons | §6.1 no evidence submission during a step, on every host, inline checks held; §6.4 the remaining cost stated, mitigated and counted; LS6 |
| R2 B5 (UX-117): write-capable views bypass inventory | §9 on every exposure path incl. a view's probe serve and `finish_recorded`, LS5-4; §7.2 views under ownership |
| R2 B6 (UX-116): items created during a turn | §9 registration before servable, revision validation, reconciliation at registration, LS5-2, LS5-3 |
| R2 B7: generated checks starve | §6.3 publication not gated by the lock; priority screen-and-claim at step admission; liveness without timing, LS6-5 |
| R2 B8: deferred boundaries cannot reproduce their cutoff; lost on exit; backdating | §6.2 main's meaning kept, nothing reproduced or backdated; exit covered by TE8a's next-boundary retry |
| R2 B9 (UX-115): Close hides a saved answer | dependency; LS3 acknowledges its conversion (§5.3) |
| R2 M: probe-worker commits outside the census | §7.2, §7.5, LS2-4 |
| R2 M: capture failures lose their classification | §8.2, LS1 (d) + LS4-5 |
| R2 M: failed admission not rolled back | §10.2, LS1 (a) |
| R2 notes: lock order; shallow copy; cross-machine; hooks' vault and epoch | §7.3; §10.3 own vault; §7.6; §10.4 |
| R3 M (LS2): owed probe commits lack receipt or refusal; reconstruction not established | §7.5 complete outcome persisted with the job's terminal state; never regenerated; retirement when closed, LS2-4 |
| R3 M (LS2): unsupported locking called fail-closed | §7.6 scoped to POSIX, the risk stated, Q10 |
| R3 B (LS3): acknowledgments pruned by another run | §5.4 tombstones kept indefinitely, LS3-5 |
| R3 B (LS3): input binding across windows (predictions) | §5.2 exact references incl. `prediction_ref`, revision validation under ownership, binding in `input_hash`, LS3-4 |
| R3 B (LS3): openings with no lesson; returned words released on restore | §5.5 vault-wide `lesson.pending_inputs`; §5.4 release only on discard or journaled replacement, LS3-6, LS3-7 |
| R3 M (LS3): incomplete acknowledgment matrix (resume, teach_anyway, Close) | §5.3 exhaustive table with `done` for control actions and Close's several resolutions, LS3-2, LS3-8 |
| R3 m (LS3): retention/export wording | §5.1, §5.4: "excluded from dataset JSONL; included in database backups"; payload release distinct from terminal state; empty-fixture assertion |
| R3 M (LS4): capture contract does not match the grader or the fence | §8.1 teacher and grader envelopes, validation boundary, restoration, publication, explicit fence check, LS4-2..4 |
| R3 M (LS4): typed failure lost in `_teach_loop` and Stop; uncertainty limited to teacher/grader; legacy receipts | §8.2, §8.3 (outstanding operation across every phase; legacy rule), LS4-5, LS4-6 |
| R3 B (LS5): registration and revision gaps; items registered after a display | §9 registration authority, cached-revision validation, reconciliation as a correctness dependency, LS5-2, LS5-3, LS5-6 |
| R3 B (LS5): activation fencing | §9 migration-backed triggers on `lesson_turns` acceptance writes and `reveal_events`; the old process across the activation, LS5-5; LS5 takes a migration and a tag |
| R3 B (LS6/LS7): generated views are not presentation | not applicable to LS6-lite (no presentation rule); LP entry requirement 1 |
| R3 B (LS6): historical display ordering | not applicable to LS6-lite: no reveal row is written later than its turn's acceptance, so no new same-second inversion; the pre-existing case (an answer and a step's first reveal in one second) is no wider than on main; LP entry requirement 2 |
| R3 B (LS6): generated facts in evidence readers (`topic_exposure` re-teaching by a withdrawal, `_taught`) | consistent with LS6-lite's rule (generated is exposed), and stated as its cost; LP entry requirement 3 |
| R3 M (LS6): AD opportunities for never-presented nodes; protection identities | §6.4 stated as a cost (as on main); LP entry requirement 4 |
| R3 M (LS6): settled-prefix boundary incomplete | §6.2: boundaries wait for the step and keep main's meaning, so no prefix is defined; LP entry requirement 5 |
| R3 M (LS6): publication liveness relied on teacher latency | §6.3 screen-and-claim critical section at step admission, no timing; LP entry requirement 6 |
| R3 B (LS6/LS7): below-tag lessons in the background | §6.5: LS6-lite has no tag; the hold covers every lesson; LP entry requirement 7 |
| R3 m (LS6/LS8): learner-visible explanations | §12 reason codes and copy, LS0, LS8-5; LP entry requirement 8 |
| Pre-existing: restored words; empty saved fields; `lesson.goal` on the loop; close reads before its transaction | LS0; LS0; LS1b; LS1 (c) |

## 19. Checked, and not checked

**Checked in code at `253a0f832a`:** the serial loop; polled jobs' registration before spawn; `take_turn`'s order, the close
path, `_learner_action` (the prediction attaches to the open one), `_topic_decision`, `_answer_check`, `_answer_probe`,
`_teach` and `_teach_loop` (the broad handler and Stop's fallback close), `_call_teacher`'s one transaction with reveals,
`_close` reading partials before its transaction, `write_partial_receipt`, `last_activity`; `probes.record_ready`,
`record_refused`, `serve`, `finish_recorded`; `followup_run/lesson_probe.py` (the item persisted before `record_ready`);
`followup_generation_jobs`' columns; `record_lesson_display`; `delayed_check_exposure`; `production_admissibility`;
`publish_due`, `_publish`; `delayed_generated.screen_at_serve` (model-free, one transaction); `completion_lock`,
`vault_lock`, the writer fence and its `GUARDED` list (no `lesson_turns`, `reveal_events`, receipts or checkpoints);
`Repository.atomic` (`BEGIN IMMEDIATE`); `model_call`, `_record_finish`; `finish_receipt`'s `receipt_checkpoint`;
`attempts/paid_results.py`'s states; `teacher/checks.py`'s `grade_answer`; table roles; the dataset export's tables; the
lesson handler; `LV:110`, `LV:342`.

**From the reviews, not re-read by me:** the Rust client's lines; `vault/writer.py:265` and `item_authoring.py:140`;
`intervention_outcomes.py:159`, `lesson_weight.py:1170`; `teacher/topics.py:155`.

**Could not determine:** the lock order over indirect callers (LS2 proves it); whether every item writer can register
inside its vault-locked section and every serve door can check the registration (LS5 step 0; this decides LS5's size);
whether any identity pin hashes `budget_json` (LS4 step 0); whether every attempt writer can take the shared lock first
(LS6 step 0, census); the costs of a worker vault load, the inventory read and the capture window on a large vault (each
stage measures). No test was run and no model was called.
