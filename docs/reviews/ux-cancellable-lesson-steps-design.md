# Cancellable lesson steps: design (Phase 1)

> **Status: rejected in adversarial review (2026-12-07, verdict "redesign": 7 blockers, 5 majors) and superseded by
> [`ux-lesson-steps-in-background-design.md`](ux-lesson-steps-in-background-design.md) (design v2, "leave and come
> back").** Design D below (§3-§10) is not to be built. Its §1 (what main does today) and §2 (why the withdrawn design
> failed) stay as the analysis v2 builds on; K0 (UX-97, §6) was built separately and stands.

The later stage named by the record of "Lessons you can find" ([`ux-lessons-you-can-find.md`](ux-lessons-you-can-find.md),
"Tried and withdrawn") and by the ledger's open rows UX-110 (no Cancel on a lesson wait) and UX-97 (a stale lesson ref
served as another lesson). Design only: nothing here is built. Base: `origin/main` at `40f568c66e` (head tag
`mvp-0.87`). Branch `ux/cancellable-lesson-steps`.

References are repo-relative. `S` = `src/learnloop/teacher/service.py`, `H` = `src/learnloop_sidecar/handlers/lesson.py`,
`SV` = `src/learnloop_sidecar/server.py`, `R` = `apps/learnloop-tauri/src-tauri/src/sidecar.rs`,
`LV` = `apps/learnloop-tauri/src/screens/LessonView.tsx`.

## 0. In short

- **What blocks today.** Two serial points, both of which must be passed: the sidecar's stdin loop calls each handler
  inline (`SV:37-53`), and the desktop's Rust client holds one mutex across the whole call and allows one request in
  flight (`R:219-268`, `R:412-470`, `R:486-517`). A 30 to 83 s `lesson.turn` holds both.
- **Recommended design ("accept, then resume in the background").** The part of a lesson step that makes no model call
  (validation, the refusals, the no-model recovery `lesson.view` already runs, and journaling the learner's step
  exactly as `take_turn` journals it today) runs on the request loop and answers at once. The rest is main's own
  `resume`, run as a polled job. One job per lesson, held in memory (it dies with the process). Cancel refuses the next
  teacher or grader request before it is sent; a request already sent finishes and is kept and shown (the owner's Q2
  of 2026-12-06). Nothing is written for a cancel: a cancelled step leaves exactly the state an outage at that request
  boundary leaves today, which `resume` already answers.
- **What it does not give.** It cannot stop a request already sent (it is paid and its answer is kept). It does not
  take back the learner's words. It does not let a second step of the same lesson start while one is in flight. In the
  common case (one teacher call, already sent) Cancel saves no money: it frees the learner, and the rest of the app was
  freed by running the work off the loop. A crash or app close during a request can still cost a second paid call on
  Continue, as on main.
- **No migration, no algorithm tag** (§4.8). UX-97: a named lesson ref that is no longer offered is refused, never
  replaced; nothing is written (§6).

## 1. What exists on main today

### 1.1 The path of a request, and why everything waits behind a turn

1. The screen calls `api.lessonTurn` (`LV:271-273`), a Tauri command (`apps/learnloop-tauri/src-tauri/src/main.rs:672`)
   that runs `SidecarManager::call` on a `spawn_blocking` thread (`apps/learnloop-tauri/src-tauri/src/commands.rs:7-23`).
2. `call_issued_in` (`R:219-268`) locks `state: Mutex<SidecarState>` and keeps the guard while `client.call` writes the
   request and blocks in `recv_timeout` for its response (`R:412-470`), up to `DEFAULT_RESPONSE_TIMEOUT_SECS` = 16 min
   (`R:14`). The client is strictly one request in flight: `parse_response` rejects a response whose id is not the one
   it sent (`R:486-517`). Every other desktop command (Today, the Lessons tab, a desk read, a vault switch's
   `initialize`) queues on that mutex; the queue is not FIFO, which is why commands carry a vault generation
   (`R:213-218`). Only native resources (the `llpdf://` protocol) avoid it, by design (`R:43-45`); `call_isolated`
   (`R:277-305`) spawns a separate process, used only for `run_cli_command`.
3. The sidecar's `serve()` (`SV:37-53`) reads one line from stdin, calls `_handle` inline, writes the response and only
   then reads the next line. The context is not shared between threads (the phone host gives each worker its own
   context for the same reason: `src/learnloop_mobile/runtime.py:1-10`).

So making Python concurrent alone would not help: the Rust mutex would still hold every command. And a multiplexed
transport (responses routed by id, the mutex held only for the write) would change every RPC's ordering assumption.
The established way around both is a **polled job**: the starting request answers at once, the work runs on a thread
the context owns, and short polls read its state (`src/learnloop_sidecar/polled_jobs.py:1-30`; the companion's
answer, search and hints already work this way).

### 1.2 `lesson.turn`, step by step

`H:235-313` checks the inline-check hold (`check_hold.refuse_while_check_open`, except for stop and close), the switch
(`require_active`), a protected selection (openings), resolves clients, then calls `S.open_lesson` (`S:858-989`) or
`S.take_turn` (`S:1142-1205`) under `PR.held_serving` (a context variable, `src/learnloop/teacher/probes.py:60-75`).
After it returns, on the loop: a reload when the vault changed or a typed goal opened, the post-attempt worker woken
(TE2), and figure prefetch notified (`H:297-312`).

`take_turn` in order, for a reply:

| # | What | Model call? | Written |
|---|---|---|---|
| 1 | `load_state`; a closed lesson returns its view | no | nothing |
| 2 | enter `_lesson_spend` (`S:674-694`): the lesson's `MeteredRequestGate`, set with `gate_model_requests` | no | nothing |
| 3 | `protection_changed` (ruling R1); changed → the lesson ends (`_end_for_protection`) | no | close |
| 4 | `recover(...)` (`S:1013-1034`): an interrupted turn's unmarked effects, reads and visual included | **yes** (reads may retrieve; a visual builds a figure) | effect rows, `turn_executed` |
| 5 | `_finish_topic_requests` (`S:1362-1408`): a recorded *Add* not yet published | **yes** (the resolver) | topic rows, a vault file |
| 6 | `_learner_action` (`S:1230-1287`): a typed command goes to `_topic_decision` (`S:1290-1343`, may retrieve or resolve before journaling); otherwise `learner_reply` is journaled (`S:1271`), with a `help_assists` row while a check is open | no | `learner_reply` |
| 7 | `_teach` → `_teach_loop` (`S:1627-1716`): one teacher call; a turn that asked for reads runs them and gets one follow-up call; a refused turn is re-asked (up to 3 failures close the lesson) | **yes** | per call: `spend_reserved`, then the accepted turn, then `spend` |
| 8 | per call, `_call_teacher` (`S:1964-2113`): the answer is saved in a turn checkpoint keyed by the lesson, the model and the exact prompt (`S:1899-1909`) as soon as it passes its contract, then guarded; in **one transaction** the delivered results, the accepted `teacher_turn` and its reveal rows (`S:2083-2105`) | (the call) | `teacher_turn` + reveals |
| 9 | `_execute` (`S:2276-2366`): each effect in its own transaction, marked with its turn; a `turn_executed` marker last | a visual or a read may | effects |
| 10 | a `usage` row (`S:1641-1644`), then `view(...)` | no | `usage` |

Other actions: `answer_prediction` and `stop` journal their step first, as a reply does. `answer_check`
(`S:1429-1547`) saves the answer as a submission checkpoint (`lesson_answer_submission`, `S:739-770`) under an attempt
id bound to its exact text, calls the blind grader, then in one transaction journals the answer, the check's
application and its `check_result` (with its display accounting at TE8a), then teaches. `answer_probe` is the same
shape. An opening writes the lesson row and its `open` turn in one transaction before the first teacher call
(`S:961-984`); a failure after that carries the lesson id.

**What waits is durable.** A learner's step with no accepted teacher turn after it is the lesson's pending call
(`_pending_call`, `S:1079-1110`), read from the ledger, so it survives a restart; `resume` answers it, and
`retry_kind` (`S:1217-1227`) tells the screen whether *Try again* resumes or repeats. This is the property the design
below builds on: **main already keeps a durable "pending turn" per lesson; it is the lesson ledger itself.**

### 1.3 The spend limit

`LessonSpendGate` (`S:611-671`) admits every physical metered request of a lesson action (teacher, grader, a retrieval,
a figure author) against the lesson's durable total: before sending it commits a `spend_reserved` row (`S:645-656`);
the settlement writes a `spend` row that replaces it. `_spent_usd` (`S:581-595`) counts settled rows plus every
reservation no settlement replaced, at its whole estimate (a request sent before a crash may have been charged). A
subscription route is free here. A refusal closes the lesson with `budget`. Because the lesson's gate is installed with
`gate_model_requests`, it **replaces** any outer gate in force (UX-99): a job's cancel gate or the context's closing gate
does not reach a lesson's requests unless the lesson gate consults them.

### 1.4 Reveals and exposure during a turn

Every displayed field of an accepted turn is accounted (`_record_reveals`, `S:2216-2249`, through
`source_retrieval.display_accounting.record_lesson_display`): `tutor_answer` and `source_review` reveal rows by word
overlap, for items on the lesson's topics, written by the strict writer inside the accepted turn's transaction, and the
frozen identities stored on the turn. A figure's words are accounted with its `visual` row (`S:2585-2592`); at TE8a a
check's grader feedback and a served probe's question are accounted as they are journaled (`_display_account`,
`S:2192-2213`). **Reveal adjudication 1a (mvp-0.86)** judges tutor replies only
(`src/learnloop/attempts/reveal_verdict_job.py:1-20`), off the request path; no lesson display is judged by the Decider
at this tag.

### 1.5 Delayed checks during a turn (TE8a, mvp-0.87)

Partial receipts are written at four desktop boundaries (session end and start, vault open, the day's first plan), on
the loop, after the boundary's own response (`src/learnloop_sidecar/lesson_boundaries.py`,
`S:3477-3551`, `src/learnloop/teacher/open_lessons.py:111-132`); each commits the retention checks of nodes landed since
the last one. A generated check is screened when it is served; publication compares its latest passing screen's turn
with the lesson's latest turn, `MAX(seq)` over `lesson_turns`
(`src/learnloop/scheduling/lesson_delayed_serve.py:111-130`, `:184-200`): any later row of that lesson sends it back to
be screened again, or, once claimed, withdraws it as shown before publication. Today a boundary and a turn never
interleave in this process: both run on the loop.

### 1.6 How the desktop screen waits

`run()` (`LV:262-314`) sets `busy`, awaits `lessonTurn`, then sets the view; the waiting line is
*The teacher is writing…* / *Checking your answer…* with *This can take a minute or two.* (`LV:647-654`,
`apps/learnloop-tauri/src/copy/waiting.ts`). The sent words stay shown as *you wrote · Sending…* (`LV:707-713`). On an
outage (`plan_unavailable`, `teacher_unavailable`, `provider_unavailable`) *Try again* resumes or repeats as
`retry_kind` says; any other error restores the words to the box (`LV:326-330`). Opening a lesson by *Continue*
auto-resumes a step that waits for the teacher (`LV:337-343`). The view's `openCheck.submitted` (a saved, ungraded
answer, `S:3393-3394`) is not used by the screen: its fields come back empty after an interruption.

### 1.7 Leaving, closing, restarting mid-turn (main)

- **Navigating away** (*← Today*): the promise keeps running; the Tauri thread keeps the mutex; Today's reads wait
  until the turn ends. The late result calls `setView` on the unmounted view (its state update is dropped; the parent's
  `onView` callback is still called).
- **A request past 16 min, or a sidecar crash**: Rust returns `sidecar_timeout` or `outcome_unknown` and reaps the
  process (`errors.rs:148-153`); the next command starts a new one. The screen treats it as an error and **puts the
  words back in the box although the ledger may already hold them** (step 6 above ran before the call): sending them
  again journals a second identical reply. Rare on main (it needs a crash or a 16-min call), but it is the N3 class.
- **App close**: `main.rs` has no exit hook. The child is killed when its `SidecarClient` is dropped
  (`R:480-484`); if it is not dropped, the sidecar sees EOF only after the handler in progress returns. Which happens at
  app close I could not determine without running the app.
- **Sidecar restart mid-turn** (either way): the learner's step is journaled; a reservation with no settlement stands
  at its estimate; if the answer had passed its contract, the turn checkpoint is reused on resume (one turn bought
  once); otherwise *Continue* pays for the call again.
- **Vault switch**: Tauri replaces the process (`R:96-110`), after waiting for the mutex the turn holds.

### 1.8 Concurrency the lesson ledger already has

The post-attempt worker appends a probe's `READY`/`REFUSED` rows to `lesson_turns` from its own thread
(`src/learnloop/teacher/probes.py:255-293`), and `lesson.view` appends `SERVED` when it serves a probe. Every lesson
write is its own transaction, `seq` is assigned inside it, and each effect is marked with its turn so recovery is
idempotent after a crash at any transaction boundary. **Every state a concurrent reader can see is a state a crash
could leave.** What the ledger cannot tolerate is two writers driving the same lesson's turn at once (two recoveries,
two teacher calls): that is the only thing the design must exclude.

## 2. Why the withdrawn design failed

The withdrawn B2/L4 (reverted in `26670d079d`, with the fixes of `694e04bef2`, `7486b4a1c0`, `e4cfafd149`,
`f967e96fbe`) ran **all** of `lesson.turn` (recovery, journaling, the calls) on a polled job. Each review finding then
needed new state, and the new state drew the next finding.

| Finding | What went wrong | Its cause | In this design |
|---|---|---|---|
| R1 blocker 1, UX-100: two paid turns | an opening's job named no lesson; *Continue* during its first call passed the busy check and resumed beside it | exclusivity keyed on a lesson id that did not exist yet | the lesson id is minted on the accepting request and reserved before the job starts (§4.2) |
| R1 blocker 2, UX-101: a lost reply | `take_turn` ran model-capable recovery before journaling the reply; a cancel there left no trace | the whole step on the job, so the input had to be kept outside the ledger first | the step is journaled on the loop, before the job exists, by main's own writes in main's order (§4.1); no kept-input store |
| R1 blocker 3, UX-102: router evidence changed | the Teach-me request row | (not a lesson-step problem) | out of scope: Teach me writes no router row (landed); UX-97's fix writes none (§6) |
| R1 blocker 4, UX-103: held names | `lesson.open_lessons` unprotected | — | fixed and landed |
| R1 major, UX-104: a view duplicated effects | a view during a worker's turn ran recovery and applied a pending plan update twice | views were writers | a view of a lesson whose step runs is strictly read-only (§4.5) |
| R1 major, UX-105: a cancelled opening | "nothing was saved" over a saved lesson | the cancelled payload lost the id | the id is known before the job; an opening cancelled before its lesson is written writes nothing; after, it is a saved lesson waiting for its first turn; the screen asks the ledger only after the job has settled (§4.4) |
| R1 major, UX-106: a cancelled grade | polling stopped; the paid grade closed the check unseen | the screen stopped reading at Cancel | the screen reads until the job settles, then re-reads the lesson (§7) |
| R1 major, UX-107: saved answers | a saved answer was not shown back; another resubmission replaced it | the screen ignored `submitted` | main's submission checkpoint and `submitted` are used: the screen fills empty fields from it, and the same text grades under the same attempt (§7) |
| R1 major, UX-108: the outage relay | a poll did not relay the failed job's fallback offer | the offer is minted per response | `lesson.step_state` relays it through the response wrapper, once, under `lesson.turn`'s action so one grant covers the lesson (§4.4) |
| UX-99: the lesson gate replaced the job's gates | a cancelled or closed step still sent its request | `gate_model_requests` sets, it does not compose | the lesson gate consults the step's control before every request, before any reservation (§4.3) |
| N1: a stale claim stranded a lesson | a durable claim read a foreign live PID as its owner | ownership persisted across processes | no durable claim: the in-memory map dies with the process (§4.2) |
| N2: `lesson_busy` cleared unkept words | the box cleared before the input was acknowledged | — | the box clears only on an acknowledgement that names this step as journaled; every refusal keeps it (§4.4) |
| N3: a transport retry paid twice | text equality was taken for identity | no request id survived consumption | the client's step id is journaled on the step's own ledger row (`refs.step`); a resend finds it and starts nothing (§4.4) |
| N4: commands lost their action | a typed *Add t7* was kept apart from its offer | the kept-input store | a command runs wholly in the job, as main runs it; its words stay in the box until the job settles with its action row (§4.1) |
| N5: the request row reached the LLM policy | — | — | no router row (§6) |
| N6: a working view still served probes | views wrote | — | a busy lesson's view runs under `held_serving(True)` and skips recovery (§4.5) |
| N7: closing stranded saved answers | a close left a saved, ungraded answer nowhere visible | (exists on main too) | a close writes it as an unassessed answer turn, as the budget close already does (§4.6) |
| N8: settlement assumed | an unknown outcome was taken as an outcome | — | step states are read, never assumed; send controls wait for "not running" (§4.4, §7) |
| record item 9: export privacy | kept learner text in `model_work_checkpoints` reaches the dataset export | the kept-input store | no new learner text in any checkpoint; main's existing submission checkpoint is an open question (Q6) |

## 3. The options

What each means for the things the brief names. "Outage state" = what `take_turn` leaves today when the route fails at
that request boundary: the learner's step journaled, `awaiting_teacher` true, `resume` answers it.

| | **A. Synchronous, off the serial path** | **B. A durable pending-turn row, result discarded on cancel** | **C. Cancel only the wait** | **D (recommended). Accept, then resume in a job; cancel stops further requests** |
|---|---|---|---|---|
| How | either a multiplexed transport (Rust routes responses by id; Python runs `lesson.turn` on a thread) or a second, lesson-only sidecar process | a new row per lesson, written before the paid call with the learner's text, completed once; the screen polls it | the turn always runs to the end in the background; Cancel frees the screen | §4 |
| Lesson journal on cancel | (A1) the thread's work as D; (A2) cross-process: a cancel cannot reach a process busy in its handler without a DB flag (a table) or a kill (loses the answer) | the abandoned turn never journaled; the learner's step either not journaled (so kept in the new row) or retracted (a new ledger action the transcript and `_pending_call` must learn) | nothing changes: every turn completes | nothing written for the cancel; the state is an outage state |
| Reveals | as D | none for the discarded turn | as main | as main for what is kept; none for what was never sent |
| Spend | as D | the request is paid (its `spend` row must stand) and its answer thrown away; resending the same words pays again unless the discarded answer is served from its checkpoint, which contradicts "discarded" | every request paid | the in-flight request paid and kept; every later request of the action not sent, so not reserved |
| Learner's text | as D | in the new row (a new store of learner text: export privacy) | journaled as today | journaled as today, before the job |
| Delayed checks (TE8a) | A2: two processes write one lesson; boundaries in the primary race the lesson process | the discarded turn moves nothing; the retraction moves `MAX(seq)` | as D | boundaries skip a lesson whose step runs; a cancel writes nothing; a served generated check of a lesson mid-step is re-screened or withdrawn (fail closed, §9 R4) |
| Reveal adjudication | not affected (lesson displays are not judged at 0.86) | a discarded display must never be judged: one more rule | not affected | not affected |
| Phone | not affected (lessons are desktop only) | idem | idem | idem |
| Crash | A2 needs a durable cross-process claim (N1 again) | the row must be recovered: complete, abandon or retry; one more recovery path | as main | as main (§1.7): exclusivity dies with the process; the ledger is as a crash leaves it |
| Replay/rebuild | — | a new table: classified in `table_roles.py`, maybe a replayer; a migration | — | nothing new |
| Owner's Q2 | — | **contradicts it** ("a turn that finishes after Cancel is shown") | meets it | meets it |
| Cost | A1: a Rust transport rewrite plus D's job semantics; A2: a second process, a secondary load, cross-process cancel | a migration, a new store, a retraction semantics, likely a tag | D without the cancel check | §8 |

**A** buys nothing D does not: the screen still has to reconcile with the ledger after a lost response or a webview
reload, so it needs D's client state machine plus a transport rewrite (A1) or a second process with cross-process
ownership (A2, N1's problem again). **B** pays for a model answer and throws it away, adds a store of learner text and
a migration, and contradicts the owner's Q2; what it would add (the teacher never sees the words) the learner gets by
writing a correction. **C** is D minus one check; D keeps the check because it costs one test and stops real money in
the multi-request actions (a grade then the teacher; a read follow-up; a contract re-ask).

**Recommendation: D.** What it does not give the learner: no unsending of a request in flight; no taking back the words
(write a correction instead); no second step in the same lesson until the one in flight ends; in the common one-call
case no saving at all; no protection from a second paid call when the process dies during a request (as on main).

## 4. The recommended design

### 4.1 Accept on the loop; resume in a job

A new RPC `lesson.step` takes `lesson.turn`'s input plus the client's `step_id` (a ULID minted before dispatch and
reused on every resend). On the request loop it runs exactly the part of `take_turn` (or of the handler, for an
opening) that precedes the first model call:

| Action | On the loop (answered at once) | In the job |
|---|---|---|
| `reply` (words), `answer_prediction`, `stop` | the handler's checks; `load_state`; `protection_changed` (ends the lesson as today, no job); `recover(reads=False, builder=None)` as `lesson.view` runs it; then, **only if** nothing remains that `take_turn` would run before journaling (no unexecuted turn, no unfinished topic request), the step is journaled by the same `_append` (and `_record_help`) with `refs.step = step_id` | `take_turn(action="resume")`: main's resume path, unchanged |
| the same, when something remains (an interrupted turn's reads or visual, an unfinished *Add*) | nothing journaled; the answer is `lesson_finishing` and the words stay in the box | `take_turn(action="resume")` finishes the last step; the learner sends again after it |
| `reply` that parses as a command (*Add t7*, *Library t7*) | the checks | `take_turn(action="reply")` as today; the command's action row carries `refs.step` |
| `answer_check`, `answer_probe` | the checks and the answer's validation; the submission saved (`_save_submission`, the bound attempt id, `step` in its record) | `take_turn(action=...)` as today (the same text binds the same attempt; the save is a no-op) |
| `open` | the handler's checks; the lesson id minted (`les_<ulid>`) and reserved | `open_lesson(lesson_id=reserved)`, the `open` turn carrying `refs.step`; a cancel seen before the lesson row is written writes nothing |
| `teach_anyway` | the checks | `take_turn(action="teach_anyway")` |
| `close` | stays on `lesson.turn` (no model call); refused while the lesson's step runs | — |

`take_turn` itself becomes "accept in place, then resume" for the journal-first actions, so `lesson.turn` and
`lesson.step` share one code path and `lesson.turn`'s writes stay what they are (L1 proves it, §8). The ledger rows and
their order are main's: the step is journaled at the point main journals it, after the same no-model work, and the
`lesson_finishing` case covers exactly the states where main would have run a model call first.

The job runs under `polled_jobs` (its vault, its epoch, its receipts owned as `lesson.step:<step_id>`, foreground kind
`lesson`, the writer fence and trace handed over by `background_jobs.spawn`), with its own `Repository.attach` and its
own vault object (§9 R1), and re-enters `PR.held_serving` (a context variable does not cross threads).

### 4.2 One step per lesson, in memory

The context holds `lesson_steps: dict[lesson_id, PolledJob]` under a lock. The accepting request reserves the lesson's
entry **before** journaling anything or starting the job; the entry is released in the job's `finally`, after its last
write. A second `lesson.step`, a `lesson.turn`, a `resume` or a close of that lesson while it is held gets the running
step (a resume or *Continue* attaches to it; anything else is `lesson_busy`, words kept). Openings reserve their minted
id, so a *Continue* from Today on the lesson an opening has just written attaches instead of paying (UX-100).

Why memory suffices: lesson steps run only in the desktop's primary sidecar. `lesson.*` writers are denied to the phone
(`tests/test_mobile_allowlist.py`; only `lesson.open_lessons` is allowed, a read), the MCP server has no lesson tool,
the CLI's teacher command is a report, and `call_isolated` runs only `run_cli_command`. A lock in the process is
released when the process dies (N1's "a primitive the OS releases on death"). Two desktop app instances on one vault can
each run turns today; that is not made worse here and stays out of scope (§9 R6).

### 4.3 Cancel

`lesson.step_cancel(step_id)` sets the job's `cancelled` flag and answers at once. The lesson gate's `admit`
(`S:626-656`) consults the step's control first, **before** the base gate and before the `spend_reserved` row:

- the learner's cancel refuses a request whose purpose is the teacher's turn or a grader's (`SpendCancelled`);
- the context's close or a vault switch refuses every request (as the job's closing gate would, had the lesson gate not
  replaced it: UX-99).

Requests that execute an already accepted turn's effects (its figure, its reads' retrieval, a topic resolution) are not
refused by the learner's cancel, so an accepted turn always finishes whole and no cancel leaves an unexecuted turn
behind it. `SpendCancelled` is raised through `_teach_loop`/`_answer_check` as its own outcome: it is not a budget
refusal (`state.gate.refusal` stays unset, so `_refused_by_budget` is false) and not an outage (no `plan_unavailable`).
For a `stop`, whose call is the closing recap, a cancel before it is sent closes the lesson without a recap, which is
what an outage does there today (`S:1685-1687`).

What each cancel leaves, all of them states main already produces at an outage:

| Cancelled | Ledger after | The learner sees (§7) |
|---|---|---|
| before the teacher's request (reply, prediction) | the step, waiting for the teacher | Continue answers it |
| during the teacher's request | that turn accepted, journaled, paid, accounted; no follow-up or re-ask sent; a follow-up still owed waits | the turn, then Continue if one is owed |
| before the grader's request | the submission saved, no attempt | the answer back in its fields; Submit grades the same text, same attempt |
| during the grader's request | the grade, the check's application and `check_result` committed as without cancel; the teacher not asked | the result; Continue for the teacher's reply |
| an opening, before its lesson is written | nothing | "The lesson didn't start. Nothing was saved." |
| an opening, after | the lesson and its `open` turn, waiting for its first turn | Continue |
| a stop, before the recap | the lesson closed without a recap | the close card |

### 4.4 Polls, acknowledgements and reconciliation

- `lesson.step` answers `{step_id, lesson_id, kept, status}`: `kept` true once the step's own row (or the submission)
  holds `step_id`; for job-only actions `kept` becomes true only when the job writes its row. A resend with the same
  `step_id` finds the row or the running job and starts nothing; the same id with other input is `request_reused`.
- `lesson.step_state(step_id, lesson_id)` reads the running job if there is one (`running`, `sent` = a request was
  admitted, `cancelled`), else the ledger: whether a row carries `refs.step = step_id`, and the lesson's view. It works
  after a restart, when the registry is empty, because the ledger is the record; an opening is "not saved" only when no
  job runs and no lesson's `open` turn carries the id. A finished job's error is reported once, with the fallback offer
  relayed through the response wrapper (`plan_fallback.relay_job_offer`); the job's offers and grant use the action
  `lesson.turn`, so "Use OpenRouter instead" granted for lessons covers both RPCs (UX-108).
- The screen clears the box only when an answer says `kept`; it keeps reading `step_state` until `running` is false,
  including after Cancel and after a lost response (N8); a lost `lesson.step` response is reconciled by `step_state`,
  never by sending new words.

### 4.5 Views and the other entry points while a step runs

- `lesson.view` of a lesson in `lesson_steps`: no `recover`, `held_serving(True)` (no probe served), the view as stored,
  plus `step: {id, action, sent, cancelled}` and `awaiting_teacher: false` (so no screen auto-resumes beside it).
- `lesson.list`, `lesson.open_lessons` (and so Today, the Lessons tab): unchanged reads, plus `working: true` for a
  held lesson (desktop only; the phone keeps `{title, held}`).
- The TE8a boundaries skip held lessons (`write_at_boundary` gets a predicate from the sidecar); the next boundary
  writes what was skipped.
- `check.begin_inline` while any lesson step runs: refused with words (Q2), mirroring the check hold that already
  refuses a lesson step while a check is open.
- After-hooks (the reload after a vault change or a typed goal, the worker's wake, figure prefetch) are queued by the
  job and run on the loop at the start of the next request of any kind, once, not on the screen's poll: a learner who
  leaves the lesson still gets the reload.

### 4.6 A close keeps a saved answer (N7)

Exists on main too, made more reachable by cancelling a grade: closing a lesson (stop, close, protection, contract
failure) while a submission is saved writes it as the answer turn marked `assessed: false` with
`unassessed_because: "closed"` in the close's transaction, as `_close_for_budget_keeping_answer` (`S:785-808`) already
does for `budget`, then drops the checkpoint.

### 4.7 Crash, app close, replay

A process death during a job is a crash on main (§1.7): the step is journaled, a reservation stands at its estimate, a
contract-passing answer is in its checkpoint, the in-memory entry is gone, and *Continue* resumes. Replay and rebuild
read the same rows main writes; nothing new is derived.

### 4.8 Why no migration and no algorithm tag

No table, no column: the registry is memory, the step id is one more key in a row's `refs` (the transcript reads named
fields only, `S:297-357`, so the teacher's prompt and the turn checkpoint's key do not change). No reading of a row
changes: the rows and their order are main's (§4.1), a cancel writes nothing, and its result is an outage state main
already produces and resumes. N7's close conversion writes a row main writes for `budget`, not evidence. Phase 2 checks
two things first and stops if either fails: that no identity pin hashes a lesson turn's `refs`, and that the N7 row
moves no receipt or derived value under the playbook.

## 5. Invariants, and the tests that prove them on the real path

"Real path" = requests through `learnloop_sidecar.server._handle` (and the stdio `serve()` loop for I7) with the real
handlers and service, a vault from `tests/helpers.py`, and model doubles (`tests/structured_ai.py`) that block on an
event so a test can act while a request is in flight. Tests where a job writes while the loop reads are
`@pytest.mark.durability` (WAL: a reader's snapshot blocks a background commit in the fast lane's rollback journal).
Frontend: the screen with the client module faked at its boundary; the desk harness's `?lessonscreen=1` run.

| # | Invariant | Test |
|---|---|---|
| I1 | A learner's typed step is never lost: it is in the ledger before any model request of its action, and the box is cleared only on `kept` | the teacher double asserts at its first request that the reply row exists; vitest: every refusal (`lesson_busy`, `lesson_finishing`, `check_open`, lessons off, a lost response) keeps the box |
| I2 | One input never causes two paid calls within a process | the same `step_id` sent twice: one row, one request, one receipt; *Continue*, `resume`, `lesson.turn` during a step: no second request; open, list open lessons mid-call, resume the listed id: one request (UX-100); cancel then Continue before settle: no request until settle, none owed after a kept turn |
| I3 | A request refused by cancel leaves no trace | cancel before send: no model-call receipt, no `spend_reserved`, no `teacher_turn`, no reveal, no check commitment, no partial receipt; every table equal to the state right after accept |
| I4 | What was received is kept | cancel during the teacher's request: the turn, its `spend` and its reveal rows equal an uncancelled run's (ids and times aside); no follow-up or re-ask request sent |
| I5 | Cancel never changes evidence about the learner | cancel during the grade: attempt, application, `check_result` and weight tables equal the uncancelled run's; before the grade: no attempt, the submission returned as `submitted`, the regrade under the same attempt id |
| I6 | A view of a lesson whose step runs writes nothing | with the job blocked mid-request: every table's row count and the lesson's `MAX(seq)` unchanged across `lesson.view`, `lesson.list`, `lesson.open_lessons`; no probe served |
| I7 | Other reads are answered during a step | through `serve()` with the teacher blocked: `rpc.ping`, `lesson.list` and a Today read get their responses before the step finishes; Rust unit test: the mutex is not held between polls |
| I8 | Exclusivity dies with the process | a context dropped with a step held; a new context's resume is admitted |
| I9 | Settlement is read, never assumed | `step_state` of a known id after restart answers from the ledger (kept / not kept / opening saved / not saved); vitest: a lost cancel response keeps the controls disabled until `running` is false |
| I10 | After-hooks run once, on the loop | a typed-goal opening finished in the background: the context reloads once before the next request, with no poll from the screen |
| I11 | Boundaries skip a lesson whose step runs | a boundary during a step writes no partial receipt for it; the next boundary does |
| I12 | A close never strands a saved answer | close with a saved submission: an unassessed answer turn in the close's transaction; no checkpoint left |
| I13 | The fallback offer reaches the learner once | a job failing with the plan down and a metered fallback configured: the `step_state` that reports it carries the offer through `_handle`, the next does not, and the grant covers the resumed step |
| I14 | No new learner text in a checkpoint | static: the design adds no checkpoint purpose (the existing submission purpose is Q6) |
| I15 | `lesson.turn` writes what it wrote | L1: the lesson test suite unchanged, and a ledger comparison of a scripted lesson before and after the refactor |

## 6. UX-97: a stale lesson ref

`learner_action.choose` (`src/learnloop/daily_plan/learner_action.py:446-447`) takes the option whose ref matches and,
failing that, **any option of the same kind**. The desktop panel always sends the ref it showed
(`apps/learnloop-tauri/src/screens/today/SomethingElse.tsx:100-118`), so after the router's lesson candidate changes, a
lesson the learner picked opens on another topic, silently.

Smallest fix, writing nothing for the router: for `kind == "lesson"` with a ref, compare the lesson's topic (the ref
without `plan_refs.LESSON_OFFER_PREFIX`) with the live option's; if it is not offered, raise `no_longer_available`
before any write (the existing message: *That is no longer something the plan can do. Here is what it can do now.*).
A request with no ref keeps today's behaviour. Both clients answer `no_longer_available` by reading the options again
and keeping the panel open with the line above, instead of a generic error. Tests: through the handler, a stale lesson
ref is refused and every `router_*`, `attention_*` and `daily_plan*` table is unchanged (the pattern of
`tests/test_lessons_teach_me_and_reason.py`); a current ref still opens its topic; vitest for both panels. Other kinds
keep substituting (Q7).

## 7. The screen

The remade screen's look (`styles/lessonScreen.css`, the mockup's 3b to 3d and 3f), no new visual language: the waiting
line is the app's `Waiting`, Cancel is the mockup's quiet link on the same line, one primary at a time.

| State | Words | Controls |
|---|---|---|
| opening | *◐ The teacher is planning your lesson… · Cancel* / *This can take a minute or two.* | Cancel |
| waiting for the teacher | *you wrote* panel (*sent*); *◐ The teacher is writing… · Cancel* / *This can take a minute or two.* | Cancel; the box and Send disabled |
| checking an answer | *◐ Checking your answer… · Cancel* | Cancel |
| cancelling, a request already sent | *Stopping… The teacher was already writing, so that reply will be kept and shown here.* | none until it lands; then the turn appears and the controls return |
| cancelled, nothing sent | *You stopped waiting. Your reply is kept; the teacher answers it when you continue.* (mockup 3d) | **Continue** (primary) |
| cancelled before the grade | *You stopped before your answer was checked. It's kept: submit it when you're ready.* | fields filled from `submitted` (empty fields only); **Submit answer** |
| cancelled after the grade | the result as usual; *The teacher hasn't replied to this yet.* | **Continue** |
| opening cancelled, nothing written | *The lesson didn't start. Nothing was saved.* | **Start it again**, ← back |
| opening cancelled, lesson saved | *Your lesson is saved. The teacher hasn't started it yet.* | **Continue** |
| failed (outage) | as today (mockup 3h), with *Use OpenRouter instead* when offered | **Try again** |
| busy refusal | *The teacher is finishing this lesson's last step. Send this when it's done.* (the words stay in the box) | Send returns when the step ends |
| returning to a step still running | the lesson as stored, then the waiting line with Cancel (attached; no new request) | Cancel |
| returning to a step finished meanwhile | the lesson with the new turn in place; nothing extra | as usual |

Keyboard: Cancel is a button in the tab order right after the waiting line; after a cancel settles, focus goes to the
state's primary (Continue, Submit answer) or back to the box. No new shortcut (Q3). A desk lesson window behaves the
same and, while paused, polls nothing (§3.6 of the workbench spec), attaching again when live.

Today: *Continue your lesson on Dot product · step 2 of 3 · the teacher is writing* with *Continue* (opens the screen
attached); *Close it* is not shown while the step runs. The Lessons tab's open row: *step 2 of 3 · the teacher is
writing…* · *Continue*. When the step ends the rows read as today (Q4 for a "reply ready" marker). The phone is
unchanged.

## 8. Steps, gates, and what each needs

Each landing stands alone and goes from a clean worktree; per step the gate is `scripts/affected_tests.py`'s files,
`ruff check`, `lint-imports`, identity pins, structure ratchets, references regenerated; the landing gate before each
push; an adversarial review after the stage (the per-phase rule).

| Step | What | Gate beyond the per-step one |
|---|---|---|
| **K0** (independent; can go first) | UX-97 (§6), server and both panels | the router-table identity test; vitest both apps |
| **K1** | service seams, no behaviour change: `accept` extracted from `take_turn` (journal-first actions) with `refs.step`; the lesson gate's control hook (absent = today); `view_lesson(read_only=...)`; `write_at_boundary` predicate; `open_lesson(lesson_id=...)` for a learner pick | I15; the identity-pin and refs checks of §4.8 |
| **K2** | N7: the close keeps a saved answer (§4.6) | I12; the playbook check for that row |
| **K3** | sidecar: `lesson.step`, `lesson.step_state`, `lesson.step_cancel`; the in-memory map; `lesson.turn`, view, boundaries and `check.begin_inline` honouring it; after-hooks on the loop; the offer relay under `lesson.turn`; desktop-only pins (`tests/test_mobile_allowlist.py`), the door census (`check_door_open.py`) | I1 to I11, I13 (durability lane for the concurrent ones); `check_gate_partition.py` |
| **K4** | Tauri passthroughs, client, DTOs; the screen on `lesson.step` with polling, Cancel, the states of §7, `submitted` filled; the desk window; the harness run with a blocked fake | vitest, typecheck, `cargo check`, frontend build, the harness's lesson run |
| **K5** | Today and the Lessons tab's *the teacher is writing* (`working`) | vitest; B1's no-write test extended |
| walk | a lesson walk on the real app: send, leave, come back, cancel before and during, a cancelled grade | owner or orchestrator |

No migration. No algorithm tag (§4.8).

## 9. Risks

- **R1. The vault object across threads.** The loop mutates `vault.practice_items` (a published delayed check,
  `lesson_delayed_serve.py:221`) while a job may iterate it (`_record_reveals`, `S:2243-2244`). The job must use its own
  vault load or a snapshot; K3 measures the load's cost on a large fixture.
- **R2. Slower gates.** The concurrency tests need the durability lane.
- **R3. A check begun during a step.** Its reservation can change the protection state (the lesson ends at its next
  call, ruling R1), and the step's reveal rows would be dated after the check began. Q2 recommends refusing the begin
  while a step runs.
- **R4. A generated delayed check of a lesson mid-step** may be sent back to screening or withdrawn when served (the
  step moves `MAX(seq)`): fail closed; it costs that check, never credit.
- **R5. Concurrent writes.** The job's writes and the loop's meet SQLite's lock (`busy_timeout`); production runs WAL
  (ADR-015). A busy error in the job ends it as a failure with the step journaled (an outage state).
- **R6. Two app instances on one vault** can each run turns of one lesson (today too); not addressed.
- **R7. Two RPCs for a step** (`lesson.turn` kept for close and tests): mitigated by one code path (K1).
- **R8. A crash or app close during a request** costs a second call on Continue (as on main).
- **R9. Auto-resume on mount** (a desk window restored at start, a *Continue*) pays for what a cancel skipped; that is
  *Continue*'s meaning, and main does the same after an outage.

## 10. Questions for the owner

1. **Cancel keeps the learner's words in the lesson** (they are not taken back; to change course the learner writes a
   correction). *Recommended: yes* (anything else needs B's retraction and a tag).
2. **An inline check begun while the teacher writes:** refuse it with *This can start when the teacher finishes the
   lesson step.* (and a link to the lesson), or let it begin (the lesson may end at its next call). *Recommended:
   refuse* (today the begin simply waits behind the turn).
3. **A keyboard shortcut for Cancel** (Escape): *Recommended: none*; Escape leaves screens elsewhere (the exam screen),
   and an accidental cancel costs a Continue.
4. **A "reply ready" mark** on Today or the Lessons tab for a step finished while away: *Recommended: no stored mark*;
   if wanted, in memory only until restart.
5. **A close keeps a saved, ungraded answer** as an unassessed answer (N7, §4.6), in this stage. *Recommended: yes.*
6. **Export privacy of main's submission checkpoint:** a submitted lesson answer waits in `model_work_checkpoints`
   until graded, and the record says such text reaches the dataset export verbatim. *Recommended: a separate small
   step that excludes `lesson_answer_submission` from the export*; this design adds no new checkpoint.
7. **UX-97's scope:** lesson refs only (*recommended*, the ticket), or every kind (a question option would be refused
   too when its candidate changed).
8. **Cancel on Stop's wait** closes the lesson without the recap (what an outage does). *Recommended: yes.*

## 11. What I could not determine

- What app close does to a sidecar in the middle of a handler (§1.7): no exit hook is visible; it depends on whether
  the managed `SidecarManager` is dropped at exit.
- Whether any identity pin or rebuild replayer reads a lesson turn's `refs` (§4.8): to check first in K1.
- How long a large vault takes to load in a job (R1).
- The withdrawn reviews themselves (outside the repo): this note relies on the record and the ledger rows.
