# Lesson steps in the background, LS6: step 0 (what the hold protects), and spec revision 6 drafted

Branch `lessons/ls6`, from `origin/main` at `80f0f511cd` (LS0 to LS5 landed). The design is
[spec_lesson_steps_background_v1.md](../specs/spec_lesson_steps_background_v1.md) (revision 5): §6 (the hold,
"LS6-lite"), §6.4 (its cost), §13.8 (LS6), §9 (revision 5's reconciliation), §10 (LS7), §14, §17. **Nothing was built.**
This record is the analysis the stage's step 0 was asked for: what harm the hold prevents, traced in the code; which parts
of §6 serve that harm and which serve something else; whether accounting by reconciliation can replace the refusals; the
size of each option; and what LS7 needs. The analysis supports an amendment, so the spec now carries **revision 6
(draft)** of §6 and §13.8 and the passages they touch. Revision 5's text of every changed passage is kept verbatim at the
end of this record. No source file, test, migration, tag, identity pin or golden changed.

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

