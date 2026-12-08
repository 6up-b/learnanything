# Lesson steps in the background (LS): leave a long wait, use the app meanwhile, come back

A lesson turn takes 30 to 83 seconds today, and the whole desktop app waits behind it. This spec makes a lesson step
run in the background, so that (goal 1) the rest of the app is usable while the teacher writes and (goal 2) the
learner can leave a long wait and come back to it, even after LearnLoop restarts. True Cancel comes later, on the
same foundations.

**Status:** draft, 2026-12-07, for the owner's review. Not queued. The owner chose this direction ("Lesson steps:
option A", 2026-12-07) after two designs were rejected in adversarial review the same day. Nothing here is built.
Base: `origin/main` `253a0f832a` (head tag `mvp-0.87`, migration head 282).

**Built from the two rejections.** Design D ("accept, then resume in a job; cancel stops further requests") and design
v2 ("the whole turn in a job, one lock per vault") were both reviewed "redesign" (2026-12-07; the reviews are kept
outside the repository; the design notes and the stage record are on branch `ux/cancellable-lesson-steps`,
`docs/reviews/ux-cancellable-lesson-steps-design.md` and `ux-lesson-steps-in-background-design.md`, not on main at this
writing). The second review's conclusion is this spec's brief: the two goals need durable input reconciliation, a
delivery/exposure rule for replies the learner has not seen, fair publication, and honest boundary semantics, and
those cannot be had under "the turn whole and unchanged, no durable additions". §3 says what this spec keeps from the
rejected designs and what it does not propose again; §17 traces every blocker and major of both reviews to the
section or stage that answers it.

**Depends on:** UX-115 (Close keeps a saved, ungraded answer as an unassessed answer), being fixed now on branch
`ux/cancellable-lesson-steps`; LS3 and LS7 build on it and must not land before it. Nothing else outside this spec.

**Amends:** TE8a's partial-receipt semantics and its publication rule (`docs/reviews/teacher-te8a.md`), for lessons
opened at LS6's tag (§10). It contradicts nothing in reveal adjudication (`docs/reviews/algorithm-mvp-0.86.md`).

References are repo-relative. `S` = `src/learnloop/teacher/service.py`, `H` = `src/learnloop_sidecar/handlers/lesson.py`,
`PJ` = `src/learnloop_sidecar/polled_jobs.py`, `LDS` = `src/learnloop/scheduling/lesson_delayed_serve.py`,
`LV` = `apps/learnloop-tauri/src/screens/LessonView.tsx`. Line numbers are at the base commit.

## 1. Standing rules that bind this spec

- **Avoid strictness that starves cold-check data** (the owner's standing lean, restated in this spec's brief). §6
  chooses the delivery rule on it.
- **Proportionate protection** (owner, 2026-10-24): block only on realistic learner-visible harm or unapproved spend.
  Every mechanism below names the harm it prevents.
- **No made-up constants** (owner, 2026-10-24): every bound below is a named parameter derived from an existing one,
  with the reason; none is presented as tuned.
- **No kill switch** unless argued (owner, 2026-11-16). None is argued here.
- **No shadow stages**; each stage lands live. **Persisted meaning** changes follow `docs/algorithm-change-playbook.md`
  (head is `mvp-0.87`; another session may take `mvp-0.88`, so this spec says "next tag" and assigns no number).
- **Public repository:** no learner data in tests or fixtures; synthetic text only.
- **Never resend a paid request on the learner's behalf.** A second paid call is an explicit act with honest words
  (the second review's simplest rule, adopted).

## 2. What exists today (checked at the base commit)

### 2.1 Why everything waits

Two serial points. The sidecar's stdin loop calls each handler inline and reads the next line only after answering
(`src/learnloop_sidecar/server.py:37-53`). The desktop's Rust client keeps one mutex across the whole call and allows
one request in flight (`apps/learnloop-tauri/src-tauri/src/sidecar.rs`, `call_issued_in` from line 219, the 16-minute
`DEFAULT_RESPONSE_TIMEOUT_SECS` at line 14). The established way past both is a polled job: the starting request
answers at once, the work runs on a thread the context owns, short polls read its state (`PJ:1-30`; the companion's
answer, search and hints already work so). Because every start and poll returns quickly, the Rust mutex is released
between them and the loop reads the next line. Both reviews agree the transport part is sound.

### 2.2 What a lesson step writes, in order

`take_turn` (`S:1142-1205`): load the state; enter the lesson's spend gate (`S:674-694`); the protection check;
`recover` (an interrupted turn's unexecuted effects, reads and visual included: model calls possible, `S:1013-1034`);
`_finish_topic_requests` (a recorded *Add* not yet published: the resolver may be called, `S:1362-1408`; this runs for
`close` too); then the action. A reply journals `learner_reply` and calls the teacher (`S:1271-1281`). A typed command
(*Add t7*, *Library t7*) retrieves or resolves **before** its action row is written (`S:1290-1343`). A check answer saves
its submission as a checkpoint (`S:754-761`, a discard then a save, not atomic), grades, then journals the answer, the
check's application and `check_result` in one transaction (`S:1429-1547`). Each teacher call saves its answer in a
turn checkpoint once it passes its contract, and journals the accepted turn **with its reveal rows** in one transaction
(`S:2083-2105`, `_record_reveals` at `S:2216-2249`).

**Every write is its own transaction** and every effect is marked with its turn, so a crash at any boundary leaves a
state `resume` can finish. **What waits is durable**: a learner's step with no accepted turn after it is the lesson's
pending call (`_pending_call`, `S:1079-1110`).

### 2.3 What is not durable, or not exact, today

| Defect | Where | Ledger row |
|---|---|---|
| Close hides a saved, ungraded answer (only the budget close keeps it) | `S:1239-1246` vs `S:785-808` | UX-115, being fixed on the other branch |
| Restored words re-sent: after an unknown outcome the screen puts the words back although the ledger may hold them | `LV:326-330` | (named in D §1.7) |
| Saved answers come back with empty fields: the view's `openCheck.submitted` is not used | `S:3394`, `LV` | (named in D §1.6) |
| A lesson auto-resumes on mount, which can buy an uncertain paid request again | `LV:342` | UX-118 |
| Two app instances on one vault can buy one pending turn twice, each with its own spend reading | `S:581-595`, no cross-process owner | (both reviews) |
| Another process publishes a lesson's delayed check during a turn: the turn's vault lacks it, so its guards miss the key and its reveal rows miss the item; a view's probe serve reloads only when the probe's own item is missing | `S:2243`, `LDS:184-221`, `teacher/probes.py:339` | UX-117 |
| An ordinary item created on the lesson's topics during a turn gets no reveal record | `S:2243-2244` | UX-116 |
| `lesson.goal` makes a model call on the serial loop | `H:336-351` | (v2 L2) |
| A polled job whose thread fails to start stays registered with no thread | `PJ:339-396`, registration (`:365`) before `jobs.spawn` (`:395`) | (second review) |
| The close reads the lesson's partial receipts and probe statuses before its transaction | `S:2737-2750` | (new here; reachable across processes today) |
| A paid answer can be finished on its receipt and then lost before its checkpoint is saved: the receipt's finish precedes the checkpoint save, and the finish itself is best-effort | `src/learnloop/ai/transport.py:263`, `ai/structured_contracts.py:454`, `ai/execution.py:681-691` | (second review) |
| A capture failure loses its type: `_teach` appends usage in `finally`; grading translates every exception to `grading_unavailable` | `S:1641-1645`, `S:1466` | (second review) |

### 2.4 Exposure today

Every accepted turn writes `tutor_answer` (and `source_review`) reveal rows for each item on the lesson's LOs, by word
overlap, in the turn's own transaction, basis `lesson:<id>` (`source_retrieval/display_accounting.py:158-181`), and
freezes the exposed revisions on the turn (`EXPOSURE_KEY`). From TE8a, a check's grader feedback and a served probe's
question are accounted the same way (`S:2192-2213`). These rows are read by every "was the answer shown" reader:
`serve_eligibility` (submit's priming, cold-check serving), `reveal_ledger.production_admissibility` (independence,
LO-wide), `attempts/delayed_check_exposure.py` (a generated check's topic exposure, which leaves out the committing
lesson's own displays while it is open), the probe answer's independence, AD's pre-exposure. Reveal adjudication
judges tutor replies only; lesson display rows are never judged and always count by their amounts.

TE8a (`mvp-0.87`) writes partial receipts at four desktop boundaries (session end and start, vault open, the day's first
plan), dated from the lesson's last activity, which is its last turn of any kind or a foreground interval
(`teacher/open_lessons.py:80-107`); and publishes a partial receipt's generated check only while the lesson's
`MAX(seq)` equals its latest passing screen's turn (`LDS:111-130`, `:184-200`).

Today a turn's text is shown within milliseconds of being accepted, because the screen waits for it. That is the
assumption both rejected designs broke: in the background, "saved" and "shown" come apart.

## 3. The two rejected designs: what this spec keeps, and what it does not propose again

**Not proposed again:**

- D's accept/resume split with a step id threaded through grading and written into lesson rows (`refs.step`).
- D's in-memory exclusivity map (dies with the process, cannot exclude another process).
- Cancellation at the request boundary as the first deliverable (D §4.3).
- v2's "the turn whole and unchanged, no durable additions": no input store, no delivery rule.
- v2's lesson lock **as a publication gate** (publication skipped while any step runs: the starvation blocker) and v2's
  **deferred, in-memory boundaries** replayed "as of" a cutoff later (the backdating blocker).
- Acknowledging input by "a learner row after the seq at Send" (v2 §3).
- Treating a completed receipt as proof the paid answer was saved (v2 §2.6).

**Kept, because the reviews found them sound:** the polled-job transport (§2.1); an OS lock released on process
death and never on a timer; a contended view that is read-only through and through; every model-reaching `lesson.turn`
action going through the job, Close included; an explicit, worded *Continue* after an unknown outcome; best-effort
capture retry under ownership (never bypassing the writer fence); after-hooks run on the loop.

## 4. The design in one page

Four foundations, each a stage that lands on today's synchronous path and is useful there, then background execution,
then the screen, then Cancel.

1. **Durable input (LS3).** What the learner sent goes into a small outbox table before any work starts, keyed by
   vault and a client-minted request id, holding action, reference, revision and text. The code path that journals the
   input acknowledges that exact request in the same transaction. Nothing is ever acknowledged by inference. The outbox
   is transport state: never evidence, never exported, text erased at acknowledgment.
2. **Delivery and exposure (LS5, LS6).** A teacher's output is *saved* when accepted and *presented* when a lesson
   surface returns its text. Reveal rows are written at presentation, idempotently, against an item inventory read
   from the database inside the presenting transaction. Readers of evidence see presented text only; readers that
   protect (TE8a's screen, delayed-check picks, AD's guard) keep reading everything generated. This is the option that
   honours the owner's lean: nothing answered before the learner saw a reply is counted warm by it.
3. **Ownership (LS2).** One lesson-step owner per vault across processes: an `flock` beside the database, released on
   process death. Every lesson-journal writer is in the protocol, the probe worker's short commits included.
   Publication and TE8a boundaries are **not** gated by it: publication compares presentations, not turns, and
   boundaries read only the lesson's settled journal.
4. **Paid results (LS4).** A teacher's or grader's validated answer is saved in the same transaction that finishes its
   receipt, retried under ownership on a busy database, and every receipt carries its lesson. A `started` receipt
   with no finish reads as "outcome unknown". Nothing ever sends a lesson's request without the learner's explicit act.

Then **LS7** runs every model-reaching lesson action as a polled job on these foundations, **LS8** gives the screen its
states and words, and **LS9** (only if the owner wants it) adds true Cancel. **LS0, LS1, LS1b** fix the pre-existing
defects early, as their own small stages.

## 5. Foundation 1: durable input (the outbox)

### 5.1 The table

`lesson_inputs` (new; role `WORKFLOW`: in-flight lifecycle state, never cleared by a rebuild, never replayed; added to
`CAPTURE_EXCLUDED_TABLES`, so no dataset JSONL renders it; AD classification: not an evidence table, never read by AD).

| Column | Meaning |
|---|---|
| `request_id` | primary key; a ULID the client mints before dispatch and reuses on every resend of the same input |
| `lesson_id` | the lesson (for an opening, the id minted at admission, §9.2) |
| `action` | `reply`, `answer_prediction`, `answer_check`, `answer_probe`, `stop`, `close`, `resume`, `teach_anyway`, `open` |
| `ref_json` | what the input answers: `check_ref`, `probe_ref`, the offer a typed command names, an opening's entry, LOs and selection |
| `based_on_seq` | the revision: the lesson's last turn the screen had shown when the learner pressed Send |
| `payload_json` | the learner's words (`text`, `answer`, `thinking`, `tap`, a typed goal's words); NULL once resolved |
| `input_hash` | a hash of action, reference and payload, compared when the same id comes again (`request_reused`) |
| `state` | `pending`, then exactly one of `journaled`, `moot`, `returned` |
| `disposition` | for `returned`: the refusal's code (`stale_check`, `lesson_closed`, `admission_failed`, `cancelled`, ...) |
| `turn_id` | for `journaled` and `moot`: the lesson row that holds the input |
| `admitted_by` | the sidecar run that admitted it (a process start id): a `pending` row of a run that is gone is orphaned |
| `created_at`, `resolved_at` | instants |

### 5.2 Lifecycle and exact acknowledgment

- **Written** on the request thread at admission, after ownership is taken (§7) and before any work: one short
  transaction. A refusal before this point (busy, a check open, lessons off) writes nothing; the words stay in the box.
- **`journaled`** by the code that makes the input durable in the lesson journal, **in that write's own transaction**:
  `_append` of `learner_reply`, `prediction_answer`, `learner_stop`; the command rows (`library_lookup`,
  `topic_requested`, `topic_declined`, and `topic_refused` when the command was consumed by a changed resolution); the
  answer row in `_answer_check`'s grade transaction and in `probes.record_answer`'s; the unassessed-answer conversion of
  UX-115's close; an opening's lesson row and `open` turn. The service receives an `intake` handle with one method,
  `acknowledge(connection, turn_id)`; each of those sites calls it. No lesson row gains a key: the acknowledgment is
  written on the outbox row, not on the journal (so no transcript, prompt, turn-checkpoint key or identity pin moves,
  which was the open question of D's `refs.step`).
- **`moot`**, decided by the consumer inside its transaction by exact identity, never by "a later row": the offer the
  command names is already settled; the check or probe was already answered with exactly this text under the attempt
  this text binds (`_bound_attempt`); a `resume` or `close` found nothing to do. The `turn_id` names the row that
  already holds it.
- **`returned`** when the input cannot be used: a validation refusal in the job (`stale_check`, `probe_open`, no open
  prediction), the lesson closed before it was journaled (the close's transaction returns every pending row of its
  lesson that no live job holds), an admission that failed after the row was written (§9.2), and later a cancel before
  journaling (LS9). The text stays until the screen has restored it once and calls `lesson.input_release`, or the
  learner discards it.
- **Check answers** keep their submission checkpoint (`lesson_answer_submission`) as today, because grading identity
  binds to it (`_bound_attempt`). The submission record gains the `request_id` that produced it, so the close's
  conversion acknowledges exactly that request. `_save_submission` becomes one transaction (LS1).

### 5.3 Reconciliation

| Situation | What the outbox says | What the screen does |
|---|---|---|
| Leaving the screen, the job running | `pending` with a live job | Today and the lesson show "the teacher is writing"; on return the screen attaches (§11) |
| A lost response (a poll or the start's) | the row by `request_id` | the client asks `lesson.step_job(request_id)`; it never sends new words |
| The job failed before journaling | `pending`, no live job | the words back in the box with *This didn't reach the lesson. Send it again?*; Send resends under the **same** id |
| The job failed after journaling | `journaled` | nothing restored; the failure's own state (§8) |
| A refusal in the job | `returned` | the words back in the box once, with the refusal's words |
| Restart (app or sidecar) | `pending` rows of a gone run are orphans | shown in the lesson, never resent by themselves (§8.4) |
| The same id sent again | `pending` with a live job, or resolved | the running job or the resolution is answered; nothing starts |
| The same id with other input | `input_hash` differs | `request_reused`, nothing written |
| Two windows | each window's ids are its own | a window clears only what its own ids' acknowledgments name |
| The journal already holds the input | cannot be `pending`: the acknowledgment shares the journal write's transaction | (a legacy input sent with no request id has no outbox row, as today) |

### 5.4 Retention, export and the public repository

- Text is erased at `journaled` and `moot` (the journal holds it from then on, as today). `returned` keeps it until
  released or discarded. `pending` is never pruned by code: it is the learner's unsent words.
- Resolved rows (no text) are kept only for the run that admitted them, to answer a lost response; each vault open
  prunes resolved rows admitted by an earlier run. No retention parameter is needed.
- The dataset export renders nothing of it (`CAPTURE_EXCLUDED_TABLES`). The export's `snapshot.sqlite` is a whole-database
  backup and carries a `pending` row's text, as it carries `lesson_turns`, which holds the same words once journaled;
  that is the export's existing contract, not widened here.
- `model_work_checkpoints` is exported verbatim (`substrate/dataset.py:32-42`), and with it main's saved, ungraded
  lesson answers (`lesson_answer_submission`). Not made worse here; excluding that purpose from the JSONL is owner
  question Q7.
- Fixtures: the migration-head fixture gains the empty table; tests use synthetic words only.

## 6. Foundation 2: delivery and exposure

### 6.1 The choice

| | **A. Presentation-gated exposure (recommended)** | **B. Generated means exposed** |
|---|---|---|
| Rule | a display's reveal rows are written when a lesson surface returns its text, against the inventory read then | a display's reveal rows are written when it is accepted (as today), against the inventory read then |
| An item answered after the reply was saved and before the learner saw it | cold (correctly) | warm or withdrawn by worker timing (the second review's blocker 4) |
| An item created after the reply was saved and before the learner saw it | accounted at presentation | never accounted: the learner reads the reply, then answers the new item, counted cold although it may have seen its answer |
| Cold-check data | nothing lost | lost for every answer on a lesson's LOs given in the window between a reply's acceptance and its reading, on items the reply overlaps; with background steps that window is the time the learner is away, so it is exactly the "do practice while the teacher writes" case |
| Mechanism | one table, presentation in views, inventory read at presentation; a tag | an inventory read at acceptance (LS5 alone); no tag beyond LS5's |
| Honours the owner's lean | **yes** | no |

**Recommendation: A.** B is not only stricter, it is also wrong in one direction (the new-item case is a false cold).
The cost of B cannot be measured on a vault today, because on main the window is milliseconds; LS6's report counts
what A preserves (answers given between acceptance and presentation), so the owner sees the difference.

### 6.2 What "presented" means

- **Displayable rows**: an accepted `teacher_turn`, a `visual`, a `check_result`'s or `probe_result`'s grader feedback.
  A probe's question is already accounted at its serve, which happens only in a view that shows it (unchanged).
- **The presentation event**: any read that returns a displayable row's text to a lesson surface (the lesson screen, a
  desk lesson window, the synchronous `lesson.turn`'s returned view, LS7's finished `lesson.step_job`) first writes, in
  one transaction, a `lesson_presentations` row per displayable row it returns that has none, with that display's
  reveal rows. Today, the Lessons tab and the phone never return a turn's text and never present.
- **Idempotent**: one row per displayable row (UNIQUE), so two windows or a repeated poll write one record and one set
  of reveal rows.
- **Fail closed**: if the presentation cannot be written, the row's text is not returned (the screen says it could not
  open the reply and offers *Try again*), as the routine answer display already does (`attempts/reveal_ledger.py`,
  `DisplayNotRecorded`).
- **Admission shared with inline checks** (the second review's blocker 4, last clause): a presentation is refused while
  an inline check is open (the reply waits: *The teacher's reply is waiting until your check is answered.*), mirroring
  the existing hold that refuses a lesson step while a check is open. `check.begin_inline` while a step runs is allowed:
  the step's output cannot reach the learner until the check closes (Q3).
- **Guards re-run at presentation**: the reserved-question and key guards run again on the displayed text against the
  protection and the inventory in force at presentation. A display that now fails is shown as withheld, with no reveal
  rows, and the lesson ends at its next call by ruling R1, as today.

`lesson_presentations` (new; role `RAW_LEDGER`: a fact of what was shown, recomputable from nothing; append-only by
trigger; tag-dependent, so behind the writer fence): `turn_id` (unique), `lesson_id`, `presented_at`, `surface`
(`screen`, `window`, `turn`), `reveal_ids_json`, `inventory_json` (item ids and revisions accounted).

### 6.3 What every reader does with output saved but not presented

| Reader | Under A |
|---|---|
| Serve eligibility (submit's priming, cold-check serving), production admissibility, the coldness receipt, AD's pre-exposure, a probe answer's independence | sees no row of an unpresented display; sees it from its presentation instant on |
| `attempts/delayed_check_exposure.py` (a generated check's topic exposure) | the same: other lessons' rows count from presentation; the committing lesson's own rows stay out while it is open, as today |
| TE8a's screen at serve (`followup_run`, `teacher.displays.screen_exposure`) | reads every generated text in the journal, presented or not (protection side, unchanged: a check whose answer an unseen reply gave is withdrawn, because the learner will read it) |
| TE8a's publication claim (`LDS._publish`) | replaced for lessons at the tag: claims while no display of the lesson was **presented** after the screen's turn (§6.5) |
| Delayed-check picks (`shown_items`), the close's and partial receipt's `exposure` and frozen identities, AD's guard | over every generated display (protection side, unchanged) |
| The partial receipt's nodes and dating | settled turns only; dated by learner activity (§6.6) |
| Lesson weight | unchanged: it reads answered checks and forecasts, not displays |
| Reveal adjudication | unchanged: lesson displays are never judged; presentation rows carry no `question_event_id`; verdict watermarks are sequence-based, untouched |
| The teacher's own transcript | includes the turn (the learner presents it before they can write again) |
| Today and the Lessons tab | `reply_ready`: an accepted turn with no presentation, a durable fact (§11) |

The split is one rule: **what was generated decides what may be withheld or withdrawn; what was presented decides
whether an answer already given was cold.**

### 6.4 The inventory (LS5)

One reader, `lesson_inventory(vault, connection, learning_object_ids)`, used by every exposure-writing path and by the
guards: the context's snapshot's items on those LOs, **plus** every item the database registers on them that the
snapshot lacks (a published generated check's `served` event and identity, an item's state row), each read from the
snapshot, else from its sealed payload, else from a fresh load of its file. An item that cannot be read back fails the
display closed (as TE8a's screen already fails closed on an unreadable probe item). It is read **inside the writing
transaction** (`Repository.atomic()` is `BEGIN IMMEDIATE`, `db/repositories.py:382-410`), so a publication either
committed before it (and is seen) or commits after it (and its item is registered when its own later displays are
presented). Paths: the accepted turn's transaction (LS5), the presentation (LS6), `_display_account` for feedback, the
probe serve in a view (replacing `PR.serve`'s "reload only when the probe's own item is missing"), `finish_recorded`'s
feedback recovery; and the guards' key sets at each teacher call, checked again inside the accepting transaction.

**Residual, pre-existing:** an item registered *after* a display was presented gets no row from that display (UX-116's
remaining form, on main today across processes). Accepted for now with a measurement in LS6's report; a later stage
could account newly registered items against the lesson's presented texts before their first cold serve (Q11).

### 6.5 Fair publication

TE8a's turn comparison exists because a display between a check's screen and its publication is accounted against no
item. Under presentation-gated exposure only a *presented* display can be missed that way: a display generated before
publication and presented after it is accounted at presentation against the now-registered item. So, for lessons at
the tag, the claim and the file step publish while **no `lesson_presentations` row or probe serve of the lesson has a
turn seq above the screen's turn**; unpresented rows, the learner's own rows and spend rows no longer hold publication.

**Debt and drain.** A due, ready, unpublished check is the debt (already durable on its ledger). A publication attempt
runs at every serving build (today), and also as an after-hook on the loop right after a step settles and right after
the worker records a passing screen. Liveness: an attempt fails only if a presentation of that lesson landed between
its screen and the attempt; each such presentation is at least one teacher turn after the previous one (30 to 83 s
today), while the screen-then-attempt window is one screen job; so a check publishes within one step of being
screened unless the screen job takes longer than a teacher turn. Every refused attempt is counted with its reason in
the delivery report, so starvation would be visible, never silent.

### 6.6 Boundaries: the settled journal, never deferred

A TE8a boundary runs when it runs, whether or not a step holds the lesson, and records the lesson's **settled
journal**: every row before the first accepted turn whose `turn_executed` marker is not committed (`LessonState.unexecuted`,
`S:279`). Nodes landed in that prefix are receipted; a turn in flight is picked up by the next boundary. The receipt's
`seq` is the prefix's last row; its date is the lesson's last **learner activity** in the prefix: the later of its last
learner row, its last presentation and its last foreground interval (a job's code and teacher rows are not the
learner's activity: on main they are written while the learner watches; in the background they are not).

This is a **redefinition**, stated as one: a partial receipt means "what the settled journal held, dated by the
learner's own activity", where today it means "what the journal held, dated by its last row". Nothing is replayed as
of an earlier cutoff, nothing is deferred or queued in memory, and nothing is backdated: a boundary only ever writes
what was settled at its own instant. It needs no lock: it writes no lesson row, and the close re-reads partial
receipts inside its own transaction (LS1), so a boundary and a close never commit one node twice.

## 7. Foundation 3: ownership

### 7.1 The lock

`teacher/step_lock.py`: one advisory `fcntl.flock` on `lesson-step.lock` beside the database, one per database however
spelled (the pattern of `attempts/completion_lock.py`), released on close, on exit and on process death, **never on a
timer**. Holding it is a token object, handed explicitly from the admitting request to its job and passed to internal
calls (re-entrancy by token, not by thread: `flock` excludes separate opens in one process, so the loop and a job
exclude each other like two processes). The holder writes `{pid, lesson_id, request_id, started_at}` into the file for
display, trusted only after a non-blocking attempt failed.

**One per vault, not per lesson** (Q2). One learner runs one lesson at a time; per-lesson ownership would need proofs
across lessons (the cross-lesson item reservation, two spend gates, two closes committing on shared LOs) that buy only
a second desk window writing at once.

### 7.2 Who takes it

| Taker | How | On contention |
|---|---|---|
| A lesson driver: `lesson.turn` (today), `lesson.step` admission (LS7), every action, Close included | bounded wait `admission_wait` on the request thread, then held for the step | `lesson_busy`, naming the holder's lesson from the file; nothing written |
| `lesson.view` with writes (recovery, `finish_recorded`, a probe serve, `_view_te2`'s serve) | non-blocking | the read-only view (§7.4) |
| The probe worker's journal commit (`probes.record_ready`, `record_refused`) | non-blocking, taken after the item is persisted and outside every transaction; never held during generation | the commit is owed (§7.5) |
| Presentation (LS6), TE8a boundaries, publication, the TE6 screen job | **not taken**: none writes a lesson row (§6.5, §6.6) | — |

`admission_wait` is a parameter equal to the connection's `busy_timeout` (the existing bound on waiting for one writer),
because every other holder holds the lock for one short transaction; a driver never waits for another driver's step.
A census test lists every caller of `lessons.append_turn`, `_append`, `close_lesson` and `insert_receipt` and fails on
a new one outside the protocol (as `check_door_open.py` does for doors).

### 7.3 Order, and what a holder may do

Lesson-step lock, then (where a path takes them) the completion lock and the vault mutation lock in the order the code
already uses, then SQLite's writer lock last. The lock is never acquired while holding the vault lock, the completion
lock or a transaction (the acquire asserts all three), and no model request is ever made inside a transaction or under
the vault lock (the property both reviews asked to keep). The lesson lock is the only lock held across a model
request. `_spent_usd` is read under it, so one step's reading is the lesson's only one across processes.

### 7.4 The read-only view

A view that cannot take the lock runs no `recover`, no `finish_recorded`, no probe serve (a ready probe is shown as
*A quick question is waiting*, served when the lesson can be written), and adds `step: {running, lesson_id}` from the
lock file. It still presents (§6.2), which writes no lesson row. A view that takes the lock runs main's view, recovery
included, and first drains any owed probe commit.

### 7.5 The probe worker's owed commit

On contention the worker leaves the probe `preparing` with its item persisted and moves on; the commit is owed. It is
drained by the next holder of the lock at acquisition (a driver or a writing view, before anything else) and by the
worker's next pass. **Two options** for finding the owed commit after a restart: (a) from existing rows, if the persisted
probe item can be found by its lesson and node through its identity and provenance (no migration); (b) a nullable
`journal_item_id` on `followup_generation_jobs` (migration). LS2's step 0 reads the code and picks (a) if it holds.

### 7.6 Unsupported locking, read-only and synced vaults

- **No `fcntl`** (Windows): the lock degrades to an in-process lock (cross-process exclusion absent, as for the two
  existing locks), and the background capability is off: steps run synchronously as today (fail closed, Q10).
- **The lock file cannot be created or opened** (a read-only vault directory, a permission error): lesson writers are
  refused with *Lessons can't be changed on this vault right now*, and views are read-only.
- **Synced or network vaults**: `flock` excludes processes on one machine's inode, not replicas on two machines; SQLite
  on such a folder is already unsafe. Out of scope, as for the existing locks.

## 8. Foundation 4: boundaries and paid results

### 8.1 Boundaries

§6.6 is the boundary design: obligations are never deferred, so nothing needs to be durable or discoverable across
processes beyond what the boundary writes at its own instant; the as-of meaning is "the settled journal at the
boundary, dated by the learner's activity". Every desktop boundary runs as today on its operation's request
(`learnloop_sidecar/lesson_boundaries.py`), while a step runs or not; the day latch (`handlers/daily_plan.py:443-446`)
can no longer swallow a skipped boundary, because none is skipped.

### 8.2 Capture ordering

A paid answer is safe once it is saved; until then a crash, a busy database or the writer fence can lose it.

- **One transaction for the receipt's finish and the saved answer.** The teacher's request passes its turn
  checkpoint as the receipt's `receipt_checkpoint`, so `finish_receipt` (`db/stores/model_calls.py:43-60`) writes the
  validated answer in the same transaction that marks the receipt `completed` (the mechanism already exists; only
  source synthesis uses it). The grader's paid result is captured the same way. So `completed` means "saved"; a
  receipt that stays `started` means the outcome is unknown.
- **The finish is no longer best-effort for these purposes.** On a busy error the job keeps the answer in memory and
  retries the finishing transaction, holding the lesson lock, for at most `capture_window`, a parameter derived from
  the connection's `busy_timeout` and the longest legitimate writer the vault runs (an upgrade activation, a backup):
  it decides only when the learner is told, never whether anything is resent. At the bound the step ends
  `result_unsaved`. The writer fence's refusal is never retried or bypassed: the transaction rolls back whole, the
  receipt stays `started`, the step ends `vault_upgraded_while_open`.
- **Typed failures survive cleanup.** `ResultNotSaved` passes through `_teach`'s `finally` (the usage append can no
  longer replace it) and through grading's broad `except` (re-raised before the translation to
  `grading_unavailable`). The unsafe-to-repeat state never depends on the job's memory: it is read from the durable
  `started` receipt.

### 8.3 Every receipt knows its lesson

Every root receipt started inside a lesson action carries `lesson_id` in its `budget_json` (the existing annotation
mechanism, `ai/execution.py`'s `_annotations`). An opening's id is minted at admission and passed to `open_lesson`
(which already takes an id for suggested lessons), so an opening's first request is linked before its lesson row
exists; a typed opening's topic resolution is linked too. Receipts of earlier code carry no lesson and are read as
"unknown" conservatively when they are the lesson's latest.

### 8.4 Outcome unknown, and no automatic resend

- **Nothing sends a lesson's request without the learner's act in that lesson** (Send, Submit, *Continue*, *Try
  again*). The auto-resume on mount goes (LS0); Today's *Continue* only opens the lesson.
- The view derives `continue_note` from durable rows: `outcome_unknown` when the lesson awaits the teacher or holds an
  ungraded submission, no step holds the lock, and its latest teacher or grader receipt is `started`;
  `may_be_paid_again` when that receipt failed at the transport (a timeout or network failure may have been charged);
  none otherwise. The words (§11) say a second request may be paid (metered) or counted (subscription).
- A strict "never charged twice" cannot be had without provider idempotency; this makes the second charge explicit.

## 9. Background execution (LS7)

### 9.1 What runs where

Every `lesson.turn` action that can reach a model runs as a polled job: `open`, `reply` (and typed commands), `answer_prediction`,
`answer_check`, `answer_probe`, `stop`, `resume`, `teach_anyway`, and `close` (it can reach the resolver through
`_finish_topic_requests`, `S:1192`; with nothing to finish it takes milliseconds in the job). Synchronous, and genuinely
model-free: `lesson.view` (read-only when contended), `lesson.list`, `lesson.open_lessons`, `lesson.activity`,
`lesson.suggestion`, `lesson.suggestion_respond`. `lesson.goal` becomes a job in LS1b.

New RPCs, desktop only (pinned in `tests/test_mobile_allowlist.py`): `lesson.step(request_id, ...lesson.turn's input)`
and `lesson.step_job(request_id)`; `lesson.input_release(request_id, discard)`. `lesson.turn` stays as a thin wrapper
over the same path that waits inline (tests and the harness), so there is one code path.

### 9.2 Admission (cannot leak ownership, outbox rows or registry entries)

On the request thread, in order:

1. The handler's no-write checks as today (the check hold, the switch, a protected selection, an opening's entry), and
   the after-hooks owed by an earlier step (§9.4).
2. Take the lesson lock (bounded, §7.2). Busy: `lesson_busy`; nothing written; the words stay in the box.
3. Reserve job capacity and the request id in the registry without inserting (`jobs_busy`, `request_ids_full` are
   answered here, before anything durable).
4. Write the outbox row (§5.2); for an opening, mint the lesson id into it.
5. Register the job and start its thread as one step: if the thread cannot start, both registry entries are removed
   (LS1's fix to `PJ.start`), the outbox row is marked `returned(admission_failed)` and released in the same request,
   and the lock is released. The client gets the error and keeps its box.
6. The job owns the lock token from here and releases it in its `finally`, after its last write, after draining owed
   probe commits and queuing its after-hooks.

A process that dies between 4 and 6 leaves a `pending` row of a gone run (shown, never resent) and an OS-released lock.

### 9.3 The job

The job runs the handler's body (the clients, `PR.held_serving` entered again on its thread, `open_lesson` or
`take_turn`) with the intake handle (§5.2), the lock token (§7), under the job's receipts owner `lesson.step:<request_id>`
and the lesson annotation (§8.3), its writer-fence scope handed over by `background_jobs.spawn`. It loads **its own
vault** at its start, off the loop (the context's vault object is mutated by the loop: the D/v2 review's shallow-copy
question disappears); its freshness for exposure comes from the database inventory (§6.4), not from the object. A
plan-first fallback offer is relayed once by the poll that finds the job finished, under the action `lesson.turn`, so
one "Use OpenRouter instead" grant covers the lesson (UX-108's relay, from D).

`lesson.step_job` answers at once: `running` (with `phase`: `recovering`, `grading`, `teacher`, `effects`, and whether a
request was sent), `done` (the view, presented per §6.2), or `failed` (the typed error, the fallback offer once). With the
registry empty (after a restart) it answers from the outbox row and the lesson's view.

### 9.4 After a step, leaving, exiting

- **After-hooks** (a reload when the vault changed or a typed goal opened, the post-attempt worker's wake, figure
  prefetch, the publication attempt of §6.5) are queued by the job with its vault key and epoch, and run once on the
  loop at the start of the next request of any kind whose context still has that vault and epoch; otherwise dropped.
- **Leaving the screen** stops nothing: the job runs, the screen detaches, Today shows the lesson as writing.
- **Exiting the app** ends the sidecar (Rust kills the child when its client drops, or the loop sees EOF and the
  context's bounded joins end; either way the process dies): the lock goes with it, an unfinished request's receipt
  stays `started`, an unjournaled input stays `pending`. The next run shows both honestly (§8.4, §5.3).
- **A wedged worker** keeps the lock until LearnLoop restarts (never released on a timer). After `slow_notice_after`
  (the step's own request deadline: the provider timeout plus a correction's remainder, `S:1921-1925`, has passed) the
  screen says restarting LearnLoop stops it and the words are kept.

## 10. True Cancel (LS9, later, if wanted)

On these foundations, Cancel means: **the step's next model request is refused before it is admitted**. It cannot
unsend a request already admitted (it finishes, is paid, kept, and presented when the learner looks), and it never
takes back words already journaled (the learner writes a correction). It saves money only in steps with several
requests (a grade then the teacher, a read follow-up, a contract re-ask).

- **The admission boundary**: the lesson gate's `admit` takes the job's control lock, checks `cancelled`, writes the
  `spend_reserved` row, and returns, all under that lock; Cancel takes the same lock. Once `admit` has returned the
  request is "already sent; it will be kept" (the first review's major 1).
- **Grading's cancel check moves before its run row** (`agent_run`), so a cancelled grade writes no bookkeeping.
- **Per-action postconditions** (the first review's major 2), each an outage state *Continue* already answers:

| Cancelled | Ledger after | Outbox |
|---|---|---|
| reply or prediction, before the teacher's request | the step journaled, awaiting the teacher | `journaled` |
| any action, during recovery or `_finish_topic_requests`, before the input was journaled | what recovery committed | `returned(cancelled)`: the words back in the box |
| a typed command before its retrieval or resolution | nothing of the command | `returned(cancelled)` |
| check or probe answer, before the grader's request | the submission saved, no attempt, no run row | `pending` until the grade or the close |
| during the grader's request | the grade, application and result as without cancel; the teacher not asked | `journaled` |
| a read follow-up or re-ask not yet admitted | the accepted turn kept; the follow-up owed (`_pending_call`) | `journaled` |
| stop, before the recap | `learner_stop` journaled; the lesson open, awaiting its recap (Q9) | `journaled` |
| an opening, before its lesson row | nothing of the lesson; topics a typed opening's plan already created stay in the library, and the words say so | `returned(cancelled)` |
| an opening, after its lesson row | the lesson awaiting its first turn | `journaled` |

## 11. The screen (LS8)

The remade lesson screen's look (`styles/lessonScreen.css`, the mockup's 3b, 3c, 3f, 3h), no new visual language; the
waiting line is the app's `Waiting`.

| State | Words | Controls |
|---|---|---|
| Waiting | *◐ The teacher is writing… · Stop waiting* / *This can take a minute or two. You can leave: the reply will be here when you come back.* (likewise *Checking your answer…*, *The teacher is planning your lesson…*) | *Stop waiting*; the box and Send disabled |
| Stopped waiting / left | back where the lesson was opened from, with *The teacher is still writing. Your lesson is on Today.* | — |
| Back, still running | the lesson as recorded, then the waiting line (attached, no request) | *Stop waiting* |
| Back, reply finished | the reply in place (presented as it is shown) | as usual |
| Failed (outage) | as today (3h), with *Use OpenRouter instead* when offered | *Try again* |
| Outcome unknown | *LearnLoop closed while the teacher was writing, so it isn't known whether the reply was finished. Continue asks again, which may be paid a second time.* (subscription: *…counts against your plan again.*) | *Continue*, never automatic |
| Reply not saved | *The teacher's reply arrived but couldn't be saved. Continue asks again, which may be paid a second time.* | *Continue* |
| Unsent words (a `pending` row, no job) | the words in the box: *This didn't reach the lesson. Send it again?* | Send (same request), *Discard* |
| Refused words (`returned`) | the words in the box once, with the refusal's line (*This question closed…*) | as usual |
| Another step running | *The teacher is writing in another lesson* (*in another LearnLoop window*)*. You can send this when that's done.* (words kept) | Send returns when it ends |
| Reply waiting for a check | *The teacher's reply is waiting until your check is answered.* | link to the check |
| Withheld at presentation | *This reply quoted something kept for an exam, so it isn't shown.* | as usual |
| Couldn't open the reply | *Couldn't open the teacher's reply. Try again.* | *Try again* |
| Very long | after `slow_notice_after`: *This is taking much longer than it should. Restarting LearnLoop stops it; your words are kept.* | *Stop waiting* |

Saved answers fill empty fields from `submitted` (LS0). **Keyboard:** *Stop waiting* is a button right after the
waiting line in the tab order; when a step settles, focus goes to the state's primary control or the box; no new
shortcut (Q12). **Desk lesson window:** the waiting line without the link, polling only while live, presenting what it
shows. **Today:** *Continue your lesson on Dot product · the teacher is writing* / *· the teacher replied* /
*· needs you* (outcome unknown, unsent words); *Close it* hidden while a step runs. **Lessons tab:** the same suffixes on
the open row. **Phone:** unchanged (`{title, held}`; no lesson writer there).

## 12. Stages

Each stage lands alone from a clean worktree; per step: `scripts/affected_tests.py`'s files, `ruff check`,
`lint-imports`, identity pins, structure ratchets, references regenerated; the landing gate before each push; an
adversarial review after the stage (the per-phase rule). "Lanes": default (in-process through `server._handle` with
`StructuredClientFake` doubles that block on an event), durability/WAL (`@pytest.mark.durability`: a job writing while
the loop reads), subprocess (a second sidecar or a killed one), frontend (vitest; the harness's lesson run).

### 12.1 LS0: the screen's pre-existing defects

- **Goal.** No silent resend and no silent restore on main's synchronous path.
- **Scope.** (a) No auto-resume on mount (`LV:342`); Today's *Continue* opens only. (b) After `outcome_unknown` or
  `sidecar_timeout` from `lesson.turn`, the screen re-reads the lesson and shows the sent words in a panel *This may
  not have been sent* with *Send again* / *Discard*, never silently back in the box (an interim; LS3 replaces it with
  exact reconciliation). (c) Empty fields of a saved answer are filled from `openCheck.submitted`.
- **Persisted.** Nothing. No migration, no tag.
- **Invariants.** LS0-1 no `resume` is sent on mount or from Today (vitest, frontend lane). LS0-2 an unknown outcome
  never puts words back in the box without the panel (vitest). LS0-3 a saved, ungraded answer's fields are filled, and
  filled fields are never overwritten (vitest).
- **Learner sees.** *Continue* where the lesson used to resume by itself; the panel after a crash.
- **Cost.** One extra press after an outage. Data, money: none.
- **Risks.** A learner who expected the auto-resume waits on a lesson that is not working: the *Continue* line says
  why. **Review focus.** every path that could still call `resume` without a press (desk window restore, the
  suggestion card's Start).

### 12.2 LS1: the sidecar's pre-existing defects

- **Goal.** Remove four defects the later stages would otherwise inherit.
- **Scope.** (a) `PJ.start`: a thread that fails to start removes both registry entries and runs the job's
  abandon callback (for every polled-job user). (b) `_save_submission` replaces in one transaction. (c) `_close` reads
  the lesson's closed state, its partial receipts and its probes' statuses inside its own transaction (two desktop
  instances, or a boundary and a close, can no longer commit one node twice or leave a READY probe's item unretired).
  (d) `_teach`'s `finally` never replaces the primary exception (a cleanup failure is chained).
- **Persisted.** Nothing new. No migration. **Tag:** none (single-process behaviour unchanged; the races it removes
  wrote duplicate rows no rule intends).
- **Invariants.** LS1-1 a forced thread-start failure leaves no job, no remembered id, and the next start succeeds
  (default). LS1-2 a crash between the submission's discard and save (fault injection) leaves the old or the new
  record, never none (default). LS1-3 a partial receipt committed by another connection between a close's state load
  and its transaction is re-listed once, never committed again (subprocess). LS1-4 a READY written by another
  connection before the close is retired with its item (subprocess). LS1-5 a busy usage append after a teacher failure
  raises the teacher failure (default).
- **Learner sees.** Nothing. **Cost.** None. **Risks.** (c) widens the close's transaction by a few reads.
  **Review focus.** that (c) re-reads everything the close decides on, not only the partial receipts.

### 12.3 LS1b: `lesson.goal` off the loop

- **Goal.** A typed goal's resolution (one plan call) no longer holds the app.
- **Scope.** `lesson.goal_job` as a polled job (the companion's pattern), the goal box polling; it writes what it
  writes today (the resolution and its ledger verdict). No lesson row, so no lesson lock.
- **Persisted.** Nothing new. No migration, no tag.
- **Invariants.** LS1b-1 `rpc.ping` and a Today read answer while the resolver double is blocked (default, through
  `serve()`). LS1b-2 the same words resolve once (the existing reuse) whether polled once or many times (default).
- **Learner sees.** The goal box's waiting line; the app usable meanwhile. **Cost.** None.
- **Risks / review focus.** a vault switch during the job (the polled job's epoch rule).

### 12.4 LS2: ownership

- **Goal.** One lesson step per vault across processes, on today's synchronous path; every lesson-journal writer in
  the protocol.
- **Scope.** §7 whole: `teacher/step_lock.py`; synchronous `lesson.turn` takes it (bounded); `lesson.view` takes it
  non-blocking and is read-only through and through without it; the probe worker's commits (§7.5); `_spent_usd` under
  it; the order assertion; the census test; unsupported locking and unopenable lock files (§7.6); `lesson.open_lessons`
  and `lesson.list` add `working` for the holder's lesson.
- **Persisted.** The lock file (not the database). Migration only if §7.5's option (b) is needed. **Tag:** none: it
  excludes, it changes no reading.
- **Invariants.** LS2-1 two sidecars resuming one pending turn send one teacher request, write one turn and one
  reservation; the other answers `lesson_busy` (subprocess). LS2-2 a holder killed with SIGKILL frees the lock at once
  (subprocess; a context drop is not used as a stand-in). LS2-3 a view while another process holds the lock changes no
  table's row count or `MAX(seq)`, with a recorded probe answer whose result is owed; the next holder writes it once
  (subprocess). LS2-4 a probe READY arriving while the lock is held is owed and drained by the next holder, once, and
  survives a restart (subprocess). LS2-5 the acquire refuses inside a transaction, under the vault lock or under the
  completion lock (default). LS2-6 without `fcntl` the background capability reads false (default, simulated). LS2-7 an
  unopenable lock file refuses lesson writers with the words and serves read-only views (default). LS2-8 the census
  lists every journal writer (static).
- **Below / replay.** Nothing replayed reads the lock.
- **Learner sees.** A second window or instance: *The teacher is writing in another LearnLoop window*.
- **Cost.** A second lesson waits for the first. Data, money: none.
- **Risks.** A wedged step holds every lesson until restart (by rule). **Review focus.** every writer outside the
  census; the order proof including the completion lock; the token handoff.

### 12.5 LS3: durable input

- **Goal.** What the learner sent is never lost and never applied twice, with exact acknowledgment; useful alone on the
  synchronous path (an app crash mid-turn no longer loses or re-sends words).
- **Scope.** §5 whole: `lesson_inputs`; `lesson.turn` gains `request_id` (the screen mints it), writes the row after
  the lock and before the work; the intake handle and its acknowledgment sites; `moot` and `returned`; the close
  returns pending rows of its lesson; the view's `unsent` list; `lesson.input_release`; the screen's app-level map
  replaces LS0(b)'s panel. Depends on UX-115.
- **Persisted.** A new `WORKFLOW` table (migration; `table_roles.py`; `CAPTURE_EXCLUDED_TABLES`; the migration-head
  fixture upgraded per CLAUDE.md; earlier migrations' added-objects sets). The submission record gains `request_id`.
  **Tag:** none: transport state, read by no rule.
- **Invariants.** LS3-1 an input is in the outbox before any model request of its action (the double asserts it at
  its first request) (default). LS3-2 every acknowledgment is in the transaction of the journal write it names: a fault
  injected after that commit leaves the row `journaled`, before it `pending` (default). LS3-3 the same id twice: one
  journal row, one request; with other input `request_reused` (default). LS3-4 a window clears only on its own id's
  acknowledgment; another window's journal row never clears it (frontend + default). LS3-5 a killed sidecar between
  the outbox write and journaling: the row reads `pending`, orphaned, and nothing resends it (subprocess). LS3-6 a typed
  command killed during its retrieval stays `pending` with its offer reference; sent again, it is journaled once
  (subprocess). LS3-7 the close returns its lesson's pending rows with their text (default). LS3-8 no JSONL file of the
  export contains an outbox row (default). LS3-9 resolved rows carry no text (default).
- **Below / replay.** Nothing replayed reads it.
- **Learner sees.** Unsent words come back honestly after a crash; nothing is sent twice.
- **Cost.** One short write per input. Data, money: none.
- **Risks.** A forgotten acknowledgment site leaves a row `pending` after its input was journaled, which the screen
  would offer to resend: the census of journal writers (LS2-8) lists the sites, and LS3-2 is run for each action.
  **Review focus.** that every acknowledgment is exact (no "a later row"); the check answer's path through grading and
  the close's conversion; the export.

### 12.6 LS4: paid results

- **Goal.** A paid answer is saved with its receipt or the outcome reads unknown; nothing resends; typed failures reach
  the learner.
- **Scope.** §8.2 to §8.4: `receipt_checkpoint` for the teacher's turn and the grader's paid result; the strict finish
  with `capture_window`; `ResultNotSaved`; `lesson_id` on every receipt (openings via the minted id); `continue_note`
  in the view; the screen's words.
- **Persisted.** No table. Receipts gain a `budget_json` key. No migration. **Tag:** none (step 0 confirms no identity
  pin hashes `budget_json` and that the teacher's prompt and checkpoint key are unchanged).
- **Invariants.** LS4-1 a busy write lock held by another connection at the capture for less than the window: one
  request, the turn recorded (durability). LS4-2 held past the window: one request, no turn, the receipt `started`, the
  step `result_unsaved`, the lock released, and the error reaches the screen as such (durability). LS4-3 the fence's
  refusal at the capture rolls back receipt and answer together (default). LS4-4 no receipt is `completed` without its
  saved answer, for teacher and grader purposes, under faults injected at every write (default). LS4-5 a lesson with a
  `started` receipt and no holder reads `outcome_unknown`; nothing sends until *Continue* (default + frontend). LS4-6 an
  opening killed during its first request has its receipt linked to the minted lesson (subprocess).
- **Learner sees.** The outcome-unknown and reply-not-saved words; never a silent second charge.
- **Cost.** Latency only under contention, up to the window. Money: a *Continue* after an unknown outcome may pay
  again, now said.
- **Risks.** The window is long enough to look like a hang (the waiting line stays). **Review focus.** any capture
  path not coupled (a correction's re-ask, a schema repair); legacy receipts.

### 12.7 LS5: one inventory for guards and accounting (UX-117, UX-116 in flight)

- **Goal.** Every exposure write and every key guard sees every item the database registers on the lesson's LOs,
  including another process's published checks.
- **Scope.** §6.4's reader, at acceptance (this stage) and in every other exposure-writing path: feedback,
  `finish_recorded`, the probe serve in a view; the guards' key sets per call and again inside the accepting
  transaction.
- **Persisted.** No table. **Meaning: yes** (it writes reveal rows the old code missed and withholds turns stating a
  newly published key; future eligibility moves): the next tag, one constant, one upgrade row
  (`idempotent_projection`: only new events behave differently), one test row. Gated on the vault's tag.
- **Invariants.** LS5-1 a check published by another process after the step loaded its vault: a turn overlapping its
  answer writes its reveal row; a turn stating its key is withheld (subprocess). LS5-2 a view's probe serve accounts a
  check another process published, whatever the probe's own item (subprocess). LS5-3 an item that cannot be read back
  fails the display closed (default). LS5-4 below the tag the rows written equal the predecessor's (default).
- **Replay.** Nothing replayed recomputes reveal rows; rebuild byte-equal.
- **Learner sees.** Rarely, a withheld reply that would have stated a published check's answer.
- **Cost.** One indexed read per display. Data: it adds exposure the old code missed (correct, not a loss).
- **Risks.** An item-registration path that writes its file before its database row could be missed in the gap: step
  0 lists every registration path. **Review focus.** that the read is inside the writing transaction on every path.

### 12.8 LS6: delivery and exposure

- **Goal.** Saved and shown are separate facts; evidence reads what was shown; publication is fair; boundaries are
  honest.
- **Scope.** §6.2, §6.3, §6.5, §6.6: `lesson_presentations`; reveal rows moved from acceptance to presentation for
  lessons opened at the tag (the frozen `EXPOSURE_KEY` identities stay at acceptance, protection side); presentation in
  every lesson surface read; refusal while an inline check is open; guards re-run at presentation; publication by
  presentation after the screen, with the drain hooks; boundaries over the settled journal, dated by learner activity;
  `reply_ready` on Today and the Lessons tab; the delivery report (presentation lag, answers preserved cold by it,
  publication attempts refused and why, outcome-unknown counts).
- **Persisted.** A new `RAW_LEDGER` table (migration, append-only trigger, fence-guarded; `table_roles.py`; AD
  classification in the same migration; the fixture and the earlier migrations' added-objects sets). **Meaning: yes** (when reveal rows exist, the publication rule, the
  receipts' cutoff and dating): the next tag, one constant, one upgrade row (`idempotent_projection`), one test row.
  Gated per lesson by the lesson row's own tag (as `open_lessons_on(lesson.algorithm_version)`): a lesson opened below
  keeps accept-time rows, `MAX(seq)` publication and TE8a's dating until it closes.
- **Invariants.** LS6-1 an accepted, unpresented turn has no reveal row; a sibling item answered now is cold; after
  presentation its rows exist, dated then, and an answer after is primed (default). LS6-2 two surfaces presenting one
  turn write one record and one set of rows (durability). LS6-3 a presentation that cannot be written returns no text
  (default). LS6-4 no presentation while an inline check is open (default). LS6-5 a guard failing at presentation
  after a protection change shows the turn withheld with no rows (default). LS6-6 an unpresented turn after a screen
  does not hold publication; a presented one does and re-queues the screen; the drain hook publishes after the step
  settles (default). LS6-7 a boundary during a step blocked mid-request receipts only the settled journal, dated by
  learner activity; the next boundary receipts the in-flight node; no node twice (durability). LS6-8 a presentation row
  written after an attempt changes no recorded attempt's verdict on replay (default, rebuild byte-equal). LS6-9 below
  the tag: rows at acceptance, `MAX(seq)` publication, TE8a dating (default).
- **Replay.** Presentation and reveal rows are ledgers; nothing is recomputed; a recorded attempt keeps the rows it saw.
- **Learner sees.** On the synchronous path, nothing; afterwards, Today's *the teacher replied*.
- **Cost.** One transaction per presented turn (milliseconds). Data: preserves the cold readings B would lose.
- **Risks.** A lesson surface that shows text without presenting (a new desk view): the presentation is enforced in
  the view builder, not in each caller, and a test walks every RPC that returns turn text. **Review focus.** every
  reader in §6.3; the publication liveness argument; the boundary redefinition and its tag; below-tag lessons.

### 12.9 LS7: background execution

- **Goal.** Both goals: the app usable during a step; leave and come back across restarts.
- **Scope.** §9 whole: `lesson.step`, `lesson.step_job`, admission (§9.2), the job (own vault, intake, token,
  annotation), every model-reaching action through it, after-hooks bound to vault and epoch, the fallback relay; the
  Tauri passthroughs and client; the background capability (off without `fcntl`).
- **Persisted.** Nothing new. No migration. **Tag:** none: every write is LS2-LS6's, in main's order.
- **Invariants.** LS7-1 `rpc.ping`, a Today read and `lesson.list` answer through `serve()` while the teacher double is
  blocked (default); the Rust mutex is free between polls (Rust unit test). LS7-2 a forced `jobs_busy` and a forced
  thread-start failure leave no outbox row (or a `returned` one), no registry entry, the lock free (default). LS7-3 a
  scripted lesson (open, reply, prediction, check, typed *Add*, stop) through `lesson.step` and through `lesson.turn`
  writes equal ledgers, receipts, outbox dispositions and presentation rows, ids and times aside (default). LS7-4 a
  Close with an unfinished *Add* whose resolver blocks leaves the loop free (default). LS7-5 after-hooks run once, and
  not at all after a vault switch (default). LS7-6 a loop refresh of the vault during a step raises nothing in the job
  (durability). LS7-7 a sidecar killed mid-request: lock free, outbox `pending` or `journaled` as reached, the receipt
  `started`, nothing resent on the next run (subprocess).
- **Learner sees.** The app stays usable; Today shows the lesson writing.
- **Cost.** A vault load per step, off the loop (measured on a large synthetic fixture; it adds to a 30-83 s step).
  Money, data: none.
- **Risks.** Jobs in the durability lane make the gate slower. **Review focus.** admission's failure paths; the
  vault/epoch binding of hooks; app exit.

### 12.10 LS8: the screen

- **Goal.** §11's states and words, Today, the Lessons tab, the desk window, keyboard.
- **Scope.** The screen polls `lesson.step_job`; attaches on return; shows each state; *Stop waiting*; restores
  `returned` words once; offers `pending` ones; *Continue* with `continue_note`'s words.
- **Persisted.** Nothing. No migration, no tag.
- **Invariants.** LS8-1 words are cleared only on an acknowledgment naming their request (vitest). LS8-2 leaving and
  returning attaches without a request (vitest, harness). LS8-3 every state of §11 renders with its words and focus
  (vitest). LS8-4 nothing auto-sends (vitest).
- **Learner sees.** All of §11. **Cost.** None. **Risks.** Polling cost while away: polls only while a surface is live.
  **Review focus.** copy against the app's language; keyboard order; the desk window.
- **Walk.** On the real app (owner or orchestrator): send, leave, do practice, return to a finished reply; kill the app
  mid-step and see the unknown state and the unsent words.

### 12.11 LS9: true Cancel (only if the owner wants it, Q8)

- **Goal.** Stop a step's further paid requests.
- **Scope.** §10: the control lock serialized with `admit`; grading's check before its run row; the per-action
  postconditions; Cancel beside *Stop waiting*.
- **Persisted.** Nothing new. No migration. **Tag:** none: each result is an outage state the ledger already holds.
- **Invariants.** LS9-1 a cancel racing `admit` either refuses the request with no reservation and no receipt, or
  reports it admitted and keeps its result (default, with a barrier in the double). LS9-2 each row of §10's table holds
  exactly (default). LS9-3 a cancelled grade writes no run row (default). LS9-4 Cancel never changes an attempt,
  application or result already written (default).
- **Learner sees.** *Stopping… The teacher was already writing, so that reply will be kept.* when a request was out.
- **Cost.** Saves money only in multi-request steps. **Risks.** A learner expects Cancel to unsend.
  **Review focus.** the admission boundary; Stop and opening postconditions.

## 13. Stage order and dependencies

| Stage | Depends on | Migration | Tag |
|---|---|---|---|
| LS0 screen defects | — | no | no |
| LS1 sidecar defects | — | no | no |
| LS1b `lesson.goal` job | LS1 (a) | no | no |
| LS2 ownership | LS1 | only if §7.5 (b) | no |
| LS3 durable input | LS2, UX-115 | **yes** (`lesson_inputs`) | no |
| LS4 paid results | LS0, LS2 | no | no |
| LS5 inventory | LS2 | no | **next tag** |
| LS6 delivery and exposure | LS5 | **yes** (`lesson_presentations`) | **next tag** (or folded into LS5's, Q6) |
| LS7 background execution | LS1, LS2, LS3, LS4, LS6 | no | no |
| LS8 the screen | LS7 | no | no |
| LS9 true Cancel | LS7, owner yes | no | no |

LS0, LS1 and LS1b can start at once and beside each other; LS3, LS4 and LS5 beside each other after LS2.

## 14. Persisted meaning, in one place

- **LS5** and **LS6** change persisted meaning (which reveal rows exist and when; the publication rule; receipts'
  cutoff and dating): each the next tag under the playbook, `idempotent_projection` (only new events behave
  differently), no whole-vault rebuild; effective-defaults golden regenerated; identity pins unchanged (step 0 of each
  confirms).
- **LS3**'s table and **LS4**'s receipt key are transport and audit state no rule reads.
- **No stage backdates** a row: presentation rows and the rows they carry are written at their own instant; a boundary
  writes only what was settled at its own instant.
- **Replay** reads `lesson_presentations` and `reveal_events` as ledgers and never recomputes them; no `DERIVED` table
  is added.

## 15. Parameters

| Name | Value | Why |
|---|---|---|
| `admission_wait` | the connection's `busy_timeout` | other holders hold the lock for one transaction; a driver never waits for another step |
| `capture_window` | derived from `busy_timeout` and the longest legitimate writer (an activation, a backup), measured in LS4 | decides only when the learner is told; nothing is resent either way |
| `slow_notice_after` | the step's own request deadline (provider timeout plus a correction's remainder) | before it, a slow reply is a normal reply |

None is a tuned value; each is derived from an existing bound and only changes words or waiting.

## 16. Owner questions

1. **Delivery rule:** presentation-gated exposure (A) or generated means exposed (B)? *Recommended: A* (§6.1); it
   loses no cold-check data and closes a false-cold that B leaves.
2. **One lesson step per vault** across lessons and windows (a second waits), or per lesson? *Recommended: per vault.*
3. **An inline check begun while the teacher writes:** allow it (the reply waits to be shown until the check closes),
   or refuse the begin? *Recommended: allow.*
4. **The outbox in the vault's database** (covers everything from admission on), or also a client-side file for the
   milliseconds before admission? *Recommended: the database only;* before admission the words are in the box like any
   unsent text.
5. **Partial receipts dated by the learner's own activity** (their rows, presentations, foreground time), not by the
   job's rows? *Recommended: yes* (§6.6).
6. **LS5 and LS6 as two tags** (LS5 fixes a live cross-process defect now) or one? *Recommended: two;* fold only if
   they land together.
7. **Exclude `lesson_answer_submission` checkpoints from the dataset JSONL** (main's saved, ungraded answers are
   exported verbatim today)? *Recommended: yes, as a small step beside LS3;* it changes the export's contents, so its
   collection version moves.
8. **Build true Cancel (LS9) at all?** *Recommended: not until "stop waiting" has been used;* it saves money only in
   multi-request steps.
9. **Cancelling Stop before its recap:** leave the lesson open awaiting its recap, or close it without one (what an
   outage does)? *Recommended: leave it open;* closing commits checks, which only the learner's Close should do.
10. **Where locking is unsupported** (Windows): steps run synchronously as today? *Recommended: yes.*
11. **Items registered after a lesson display was presented** (UX-116's remaining form, pre-existing): measure first,
    then a stage that accounts them against the lesson's presented texts before their first cold serve?
    *Recommended: measure in LS6's report, decide then.*
12. **A keyboard shortcut for Stop waiting / Cancel** (Escape)? *Recommended: none;* Escape leaves other screens.
13. **Today's "the teacher replied" mark**, from presentation records (durable, no extra state)? *Recommended: yes.*
14. **Lessons opened below LS6's tag** keep accept-time exposure (B's cost) until closed, while still running in the
    background? *Recommended: yes;* they are few and close normally.

## 17. Traceability: every blocker and major of both reviews

"Review 1" is the review of design D; "Review 2" of design v2. Ledger ids from the v2 note's status block where given.

| Finding | Resolved by |
|---|---|
| R1 blocker: a published delayed check missing from the job's exposure inventory; publication removes it from `reserved_digests` | §6.4 (one inventory read from the database inside the writing transaction, for guards and accounting), LS5; §6.2 (accounting at presentation), LS6 |
| R1 blocker: two desktop instances buy one pending turn twice; separate spend readings | §7 (cross-process lock for every driver; `_spent_usd` under it), LS2 |
| R1 blocker: the submission's step id is lost through grading; the submission replacement is not atomic | §5.2 (acknowledgment on the outbox in the answer row's transaction; no key in lesson rows; the submission record carries the request id), LS3; atomic replacement, LS1 (b) |
| R1 blocker: a busy database or the fence discards a paid result, bought again | §8.2 (receipt-coupled capture, bounded retry under ownership, fence never bypassed), LS4 |
| R1 blocker: a restart automatically repeats an uncertain paid request | §8.4 (no automatic send; outcome unknown from durable receipts), LS0 + LS4 |
| R1 blocker: command inputs volatile while their work runs | §5 (the outbox holds every action, commands with their offer), LS3 |
| R1 blocker: admission failure leaves a lock with no job | §9.2 (capacity before anything durable; registration and spawn as one step; release on every failure), LS1 (a) + LS7 |
| R1 major: the cancel/send boundary is not atomic | §10 (the control lock serialized with `admit`; "already sent; it will be kept"), LS9 |
| R1 major: "nothing written after accept" false on several cancel paths | §10's per-action postconditions; grading's check before its run row, LS9 |
| R1 major: the read-only view still writes through `finish_recorded` | §7.4 (read-only through and through without the lock), LS2 |
| R1 major: skipped boundaries never delivered; the day latch swallows them | §6.6, §8.1 (boundaries never skip; settled journal), LS6 |
| R1 major: Close is not reliably model-free | §9.1 (every model-reaching action through the job, Close included), LS7 |
| R1 note: context drop is not process death | LS2-2 and LS7-7 kill a subprocess |
| R1 note: a live but wedged worker | §9.4 (never released on a timer; words after `slow_notice_after`), LS7, LS8 |
| R1 note: identity implications of `refs.step` | not applicable: no lesson row gains a key (§5.2) |
| R1 note: app exit depends on managed-state teardown | §9.4 (whatever ends the process, the lock goes with it; outcomes read from durable rows), LS7-7 |
| R2 blocker 1 (UX-118): automatic repayment; a completed receipt before its checkpoint; a failed timeout may be paid; openings and legacy owners unlinked | §8.2 (completed means saved), §8.3 (every receipt carries its lesson; openings via the minted id), §8.4 (never send without the learner's act), LS0 + LS4 |
| R2 blocker 2: sent text volatile (recovery and topic requests run before journaling, for every action) | §5 (outbox before any work), LS3 |
| R2 blocker 3: acknowledgment by "a later learner row" can clear another window's input | §5.2, §5.3 (exact acknowledgment by request id; per-window ids), LS3 |
| R2 blocker 4: unseen background replies change evidence; check opening and lesson delivery need one admission rule | §6 (presentation-gated exposure; presentation refused while a check is open; guards re-run at presentation), LS6 |
| R2 blocker 5 (UX-117): write-capable views bypass inventory reconciliation | §6.4 (every exposure-writing path, the view's probe serve and `finish_recorded` included), LS5; §7.2 (views under ownership), LS2 |
| R2 blocker 6 (UX-116): ordinary items created on the lesson's topics during a turn | §6.4 at presentation, LS6 (covers the turn and the wait until it is read); the form after presentation is pre-existing, accepted with a measurement (Q11) |
| R2 blocker 7: generated checks can starve | §6.5 (publication not gated by the lock; only presentations after the screen hold it; drain hooks; refused attempts counted), LS6 |
| R2 blocker 8: deferred boundaries cannot reproduce their cutoff; lost on exit; the fallback backdates | §6.6 (no deferral; the receipt's meaning redefined as the settled journal, under a tag; nothing backdated), LS6 |
| R2 blocker 9 (UX-115): Close hides a saved answer | pre-existing defect, fixed on branch `ux/cancellable-lesson-steps`; a dependency of LS3 and LS7; LS3 acknowledges its conversion |
| R2 major: the lock census misses probe-worker commits | §7.2, §7.5 (the worker in the protocol, non-blocking, owed commits drained), LS2 |
| R2 major: capture failures lose their classification | §8.2 (`ResultNotSaved` through cleanup and grading's translation; the unsafe state durable), LS1 (d) + LS4 |
| R2 major: releasing the lock does not roll back failed job admission | §9.2 step 5, LS1 (a) + LS7-2 |
| R2 note: a complete lock-order proof | §7.3 (order, the acquire's assertions, no model request in a transaction or under the vault lock), LS2-5 |
| R2 note: shallow-copy safety of the vault | §9.3 (the job loads its own vault; freshness from the database inventory) |
| R2 note: cross-machine, read-only, unsupported locking | §7.6, LS2-6, LS2-7 |
| R2 note: lifecycle handoff; after-hooks bound to vault and epoch | §9.4, LS7-5 |
| Pre-existing (D §1.7): restored words re-sent | LS0 (b), then LS3 |
| Pre-existing (D §1.6): saved answers with empty fields | LS0 (c) |
| Pre-existing (v2 L2): `lesson.goal` on the serial loop | LS1b |
| Pre-existing (new here): the close reads partial receipts and probe statuses before its transaction | LS1 (c) |

## 18. Checked, and not checked

**Checked in code at `253a0f832a`:** the serial loop (`server.py:37-53`); polled jobs' registration before spawn
(`polled_jobs.py`, `start`); `take_turn`'s order, the close path through `_finish_topic_requests`, `_learner_action`,
`_topic_decision`, `_answer_check`, `_answer_probe`, `_teach`'s `finally`, `_call_teacher`'s one transaction with
`_record_reveals`, the turn checkpoint, `_close` reading partial receipts before its transaction, `write_partial_receipt`
and `last_activity`, `open_lessons`; `probes.record_ready`, `record_refused`, `serve`, `finish_recorded`;
`record_lesson_display`; `delayed_check_exposure.topic_exposure`; `production_admissibility`; the routine display's
`DisplayNotRecorded`; `lesson_delayed_serve.publish_due` and `_publish`; `completion_lock`, `vault_lock`, the writer
fence's docstring; `Repository.atomic` (`BEGIN IMMEDIATE`); `model_call` and `_record_finish` (best-effort finish);
`finish_receipt`'s `receipt_checkpoint` and its one user; `ModelCheckpoint.save`; table roles of `lessons`,
`lesson_turns`, `reveal_events`, `model_call_receipts`, `lesson_partial_receipts`, `model_work_checkpoints`; the dataset
export's included tables; `followup_generation_jobs`' columns; the lesson handler; the screen's auto-resume (`LV:342`).

**From the rejected notes or the reviews, not re-read by me:** the Rust client's exact lines (`sidecar.rs:219-268`,
`:412-470`, `:486-517`); a typed opening's topic files before its lesson row (`teacher/topics.py:155`); grading's
`agent_run` row before its cancel point (`teacher/checks.py:305-325`); the loop's in-place vault mutations
(`context.py:896`, `:918`).

**Could not determine:** whether a persisted lesson probe item can be found from its lesson and node through existing
rows (§7.5 decides the migration); whether every item-registration path commits its database row no later than its
file (LS5 step 0); whether any identity pin hashes a receipt's `budget_json` (LS4 step 0); whether the completion lock is
ever taken inside the vault lock (LS2 proves the order); the cost of a vault load on a large vault (LS7 measures);
exactly what app close does to a sidecar mid-handler (it no longer matters for correctness: §9.4). No test was run and
no model was called.
