# LS6a follow-up: the read-it-first prompt, the primed-practice line and the two attribution counters (design)

Branch `lessons/ls6a-followup`, from `origin/main` at `8b4c53140f`. **Design only**: no source, test, migration, tag,
identity pin or golden changes. The spec is [spec_lesson_steps_background_v1.md](../specs/spec_lesson_steps_background_v1.md)
(§6.1.8, §6.4, §13.8 "LS6a scope"); the record is [lessons-ls6.md](lessons-ls6.md) ("Not covered (stated)" and "The
named follow-up (LS6a is not complete without it)", whose five requirements §6.4 below answers one by one). This is
revision 2, after a design review ("build after changes"); §13 says what the review changed and where I depart from it.

## 0. In half a page

LS6a lets a lesson reply be committed while the learner is not looking at it, and a reply counts as exposure from the
moment it is committed. So a reply the learner has not opened can make their next answer on a topic count as practice,
or end a check on their own before they see it. The design:

- **One derived read, "opened through".** For a lesson and an instant M: the latest moment up to M at which the
  desktop lesson screen was in the foreground with input, from the intervals the screen already records
  (`lesson_activity_intervals`). A lesson display saved after that moment is **not opened as of M**; stamps are
  compared as instants at the intervals' millisecond precision, a tie inside the display's own second counting as
  opened. The phone never opens a lesson. A lesson whose intervals are not recorded is **not judged**.
- **Attribution is recorded when it happens, not rebuilt from history.** An attempt's priming is decided at its door
  (or in its application). From this follow-up on, that moment also records, on the attempt's existing debug payload,
  the ids of the rows it counted and whether unopened lesson replies decided it (the decision taken again without
  those rows would not prime). Attempts before that record are reported as **cannot be attributed**, with their count.
  No reconstruction of old windows.
- **Surfaces, shrunk.** Desktop Today: the lesson card says *Your lesson on X has a new reply* with **Read it** (the
  ordinary **Continue**, with its ordinary effects). Phone Today: the same words, *· read it on your desktop*. The
  practice screen offers **no navigation**: at most one line, *A new lesson reply covers this, so this answer will count
  as practice.*, and only when the unopened lesson rows alone are enough to make the answer practice (so nothing the
  Decider or time does can reverse it before Submit). Feedback: *A new lesson reply covered this answer, so it counts as
  practice.* when the recorded fact says so. Nothing appears for a held lesson.
- **Counters** in `learnloop teacher report`, from stored facts only. Counter A (attempts) reads the recorded fact.
  Counter B (checks ended before any attempt) attributes only the two kinds of end whose causes are stored (a repair
  cold retry's withdrawal; a generated check withdrawn because its lesson went on before publication); every other end
  is shown as **cannot be attributed**, with the smallest stored fact that would fix it named. A and B may overlap and
  are never summed.
- **Persisted changes:** no migration, no tag, no config key, no kill switch. One new key family in an existing JSON
  field (the attempt's debug payload), carried verbatim by replay (§7).
- **An existing defect found on the way**: the lesson screen's activity tracker can lose its last batch of intervals
  when the screen closes while an earlier send is pending (§3.6). It is fixed in Stage 0 here, and can be fixed on its
  own first.

## 1. What exists today (read at `8b4c53140f`)

### 1.1 How a lesson display primes an answer

- Every accepted lesson turn, and from the open-lessons tag a check's grader feedback and a served quick question,
  writes reveal rows with basis `lesson:<lesson id>` in the turn's own transaction
  (`source_retrieval.display_accounting.record_lesson_display`): one `tutor_answer` row per item on the lesson's topics,
  and, when the display cites passages, one `source_review` row per item. A row with zero overlap is not written
  (`reveal_ledger`'s strict writer). Neither kind is a routine display (`reveal_coverage.is_routine_display` requires
  `answer_display`), so they never lapse with time: they count until the item's next attempt. A row can be linked to
  the attempt the displayed text belongs to (a served question's own attempt). I found no writer of reveal judgment
  inputs in the teacher package: lesson displays are counted by their amounts, never replaced by the Decider's verdicts
  (only tutor replies are judged, `attempts.reveal_verdict_job.DISPLAY_KIND = "tutor_answer"` on question events).
- **Submit's rule** (`serve_eligibility.submit_exposure`, pure): the item's rows after its last attempt plus routine
  rows by coverage at the evaluation instant, minus the submission's own disclosure, with verdicts applied as the
  submission's watermark admits (`resolve_verdicts` can drop a tutor display's rows or stand a verdict in for them); the
  answer is primed when the summed amount reaches `AUTO_PRIME_REVEAL_THRESHOLD` or an applied verdict gave the answer
  away. The door applies it in `attempts.attempts.auto_primed_draft`, which returns at once when the draft is already
  primed (the learner's own priming, or the door's), so the application's second call keeps the door's total rather
  than recounting. The attempt's debug payload keeps `auto_primed_reveal_total`, `primed`, and where verdicts were in
  force `reveal_verdict_ids` and `reveal_primed_by` (`attempts.reveal_decisions.payload_reveal_facts`); a replay reads
  them back into its draft (`auto_primed_reveal_total=…` and `replayed_reveal_facts` in `attempts.py`). **The ids of the
  counted rows and the evaluation instant are not stored.**
- **The cold decision** (`serve_eligibility.decide`, pure): a primed draft on a due cold follow-up is refused before
  grading (`_decide_submit`, `cold_check_primed`, message `COLD_CHECK_REFUSAL` + `_shown(...)`: *a cold retry must be
  unassisted and unprimed: its answer was shown (tutor answer at …)*); a serve withdraws a cold task on standing exposure
  (`_decide_cold_check`, *Practice: you've seen this answer, so this question no longer counts as a check.*) and makes a
  Check once practice (`_decide_check_once`). A withdrawn repair cold retry records its outcome with `detail.stage`,
  `detail.reason`, `detail.reveal_event_ids` and the decision record, which holds `at`
  (`diagnosis.remediation.withdraw_cold_measurement`). A withdrawn certification probe only expires: no reason, no rows.
- **A generated delayed check's rule** (`attempts.delayed_check_exposure.topic_exposure`; `answer_provenance` returns
  what it counted): (1) any row on the check's **own item** since its commitment, the committing lesson's displays
  included; (2) rows on the item or its topic summed against the threshold, **leaving out the committing lesson's own
  displays** for the time it was open; (3) after the close, the reveal ledger's admissibility; (4) another lesson's
  check on the topic (re-teaching). For a check already recorded `exposed`, `answer_provenance` restores that recorded
  reason whatever its reads find (the terminal branch). An answer that finds the check exposed is primed
  (`primed_if_exposed`) and the exposure is recorded with `detail = {attempt_id, at: "answer"}`. A check can end before
  any answer: the worker (`scheduling.lesson_delayed.record_exposures`, `{at: "worker"}`), a door (`serve_refusal`, no
  detail), the serving build (`scheduling.lesson_delayed_serve._publish`, `{at: "serve"}`, with reason
  `lesson_went_on_before_publication` when the lesson's latest turn is not the one the claim recorded in
  `served.detail.screened_at_turn`), a screen at serve (`teacher.delayed_generated._screen_and_commit`: `exposed` with
  the failing gate and the screen's receipt, plus a `lesson_delayed_screens` row with the turn it read). None of these
  events stores the rows or the verdict knowledge that decided it. A screen at a lesson's close records `missing` and
  writes no screens row. A screen's inputs include current vault items (lineage, the lesson's check prompts and
  solutions, `delayed_generated.exposure_of`, built by `teacher.displays.screen_exposure` from the caller's item view),
  which the screen version does not identify.

### 1.2 What "opened" can be read from

- `lesson_activity_intervals` (migration 247, `RECEIPT`, append-only): one row per (lesson, screen session, seq), with
  `started_at` and `ended_at` on the client's clock normalised to millisecond UTC text (`teacher.episodes.record_intervals`),
  `foreground` (1: visible and focused, with input at gaps shorter than the Reader's idle gap; 0: idle **or** hidden,
  not told apart), and `received_at`. Indexed on (`lesson_id`, `started_at`).
- Written only by the desktop lesson screen (`screens/LessonView.tsx`, `createLessonActivity` in
  `screens/lessonActivity.ts`), and only for a lesson whose capabilities include `episodes`
  (`teacher.contracts.lesson_capabilities`: the capabilities saved on the lesson, or for an older lesson the accepted
  teacher turn's payload; the screen's `view.activityLog`). A finished lesson reopened is its review and records
  nothing. The idle gap is `VISIT_IDLE_MS` (two minutes), reused.
- Lesson turns and reveal rows are stamped by `clock.utc_now_iso`, truncated to the second. The two stamp forms do not
  sort as text: `…:05.300Z` sorts before `…:05Z`.

### 1.3 The surfaces today

- **Desktop Today**: `screens/today/ContinueLessonCard.tsx` reads `lesson.open_lessons` once, on mount, and lists
  *Continue your lesson on X* with **Continue** and **Close it**. The lesson opens as an overlay over Today
  (`app/App.tsx`), so Today stays mounted and is not read again when the lesson closes. The read passes two protection
  layers: `teacher.service.open_lessons` withholds goal words that quote reserved material, and the handler's
  `_protected` (`curriculum.goal_lens.protect_lessons`) gives a lesson on a topic a begun check covers a neutral title
  and `held`.
- **Opening a lesson writes.** `teacher.service.view_lesson` takes the lesson lock and, with it, recovers an interrupted
  action's effects, delivers a recorded answer's owed result and first-serves a ready quick question (`_view_te2` →
  `probes.serve`, which accounts the question's text against other items and appends `probe_served`). Without the lock
  it returns the read-only view (`view(..., writes=False)`), which writes nothing and shows the question as waiting.
- **Practice screen**: `get_practice_item` (`handlers/practice.py`) returns on a session serve `intentCheck` (banners of
  `intent/checks.py`, among them `PRACTICE_BANNER`, *Practice: you've seen this answer, so this one is practice, not
  your check on your own. Your check comes back later.*), `eligibility` (the serve's decision and message), and on the
  phone `noHelp` for the day's randomized check. The desktop shows the intent banner; the phone shows the banner and the
  eligibility message (`learnloop-mobile/src/practice/QuestionScreen.tsx`).
- **Feedback**: `feedback_bundle` (`handlers/serializers.py`) sends `primed`, `auto_primed`, `auto_primed_reveal_total`;
  the top lines come from `helpCountLines` (`app/helpReveals.ts`), shared by the desktop's `FeedbackSurface.tsx` and the
  phone's `FeedbackScreen.tsx`. A lesson-primed answer reads *Counted as practice with help: the tutor had already shown
  part of this answer.*; a delayed-only priming (`autoPrimed` false) reads *◌ Practice with help.* The older
  `FeedbackScreen.tsx`'s `AutoPrimedNote` adds a percentage "already shown" and *An unassisted check will confirm the
  repair.* 6.1.8 forbids saying "shown" of a reply the learner may never have opened.
- **Refusals**: the late refusal has its lesson words (`cold_outcomes.LATE_LESSON_REFUSAL`). A refusal before grading
  on lesson rows still says *its answer was shown (tutor answer at …)*.
- **Phone Today**: `learnloop-mobile/src/today/OpenLessons.tsx`: *Your lesson on X is open · continue it on your
  desktop.*, or the neutral line when held or while it is read again (re-read on queue invalidation and on returning to
  the foreground).
- **Copy rules**: `src/copy/denyList.ts` (every learner surface is rendered and checked for "primed", "cold check",
  "probe", "learning object" and the rest); client copy modules in `src/copy/`, read by the phone through `@desktop`;
  server sentences for decisions live beside their decisions in Python.

### 1.4 The teacher report, and the counters that were removed

`teacher/cold_report.report` counts what the stored admissions and dispositions say. The two attribution counters built
in LS6a's first fix round (`git show b23e5fded0:src/learnloop/teacher/cold_report.py`) were removed because they
overcount and miss cases: any counted lesson row counted the attempt, whatever primed it; a screen's exposure was
blamed on rows it never read; interval ends were truncated to the second; cost grew with attempts times rows; and the
report did not say what "not opened" cannot show.

### 1.5 The submission records (migration 285)

`evidence_submissions` and its two companions record what a submission was when it became final, with the evidence
order's maximum at capture (`exposure_cutoff`). They are read `legacy` and nothing that decides reads them; capture is
best effort; no application links are written before LS6b-2 (`attempts/evidence_capture.py`). §6.6 says why this design
does not read them.

## 2. Terms

- **Lesson display**: anything a lesson publishes for the learner to read (an accepted teacher turn, a posed check or
  prediction, a check's result, a figure, a served quick question). Its reveal rows carry basis `lesson:<id>`.
- **Opened through (L, M)**: §3.1. **Not opened as of M**: a display of L saved after it.
- **New reply**: the learner-facing name for a display not opened as of now. It claims only that the reply arrived
  after the learner last had the lesson in front of them, never that they did or did not read it.
- **Judged lesson**: a lesson whose screen records intervals (§3.2).
- **Decided by unopened replies**: the decision taken again on the same inputs without the unopened lesson rows would
  not have primed (collectively: it says nothing about which lesson).
- **Sufficient alone**: the unopened lesson rows' summed amount alone reaches the threshold.

## 3. The derived "not opened" read

### 3.1 Definition

For lesson L and instant M, both read as instants (never compared as text):

```
opened_through(L, M) = max over L's intervals with foreground = 1 and started_at <= M of min(ended_at, M)
                       (none when there is no such interval)
not_opened(display stamped s, L, M) = L is judged and s <= M and (opened_through(L, M) is none or opened_through(L, M) < s)
```

`s` is the stored whole second, read as the start of that second, so an interval ending anywhere in `[s, s + 1 s)`
counts as opened although the display may have committed later in that second (requirement 3; it errs toward
"opened"). Only foreground intervals count, because 0 means idle or hidden and the column cannot say which. In the
common case a learner who reads without input still ends "opened": the click or key that takes them off the lesson
screen is input and closes a short foreground interval after the reply.

### 3.2 Which lessons are judged

A lesson is judged when `lesson_capabilities(lesson, turns)` includes `episodes`, the predicate the screen and
`record_intervals` use, including its fallback to the accepted teacher turn's payload for older lessons (so the reader
needs the lesson's turns, not only its row). Any other lesson is **not judged**: nothing is shown for it and the
counters show its cases apart. With `episode_log` off, lessons opened afterwards are not judged; that is the absence of
the data, not a switch added here.

### 3.3 Desktop and phone

Only the desktop lesson screen opens a lesson (in the lesson place or a desk window, the active one only). The phone
serves no lesson and writes no interval. A second desktop's intervals count only if they reach the same database; I
did not establish how databases are shared across devices.

### 3.4 Where it is computed

One new top-level module, `learnloop/lesson_replies.py` (as built: `learnloop/db/lesson_replies.py`, since a new
root module raises the structure ratchet):

- `opened_through(intervals, at)` and `not_opened(stamp, opened, at)`: pure, holding the whole definition (stamp
  normalisation included).
- `opening(connection, lesson_ids, at) -> {lesson_id: Opening(judged, opened_through)}`: the one reader (the capability
  through `lesson_capabilities`, then that lesson's foreground intervals, folded by the pure functions).
- `new_reply(connection, lesson_id, at) -> bool | None`: the lesson's latest display (the latest turn whose action is
  in `DISPLAY_ACTIONS`) is not opened as of `at`; None when not judged. `DISPLAY_ACTIONS` is filled at step 0 from every
  lesson-turn writer that publishes to the learner, with a static test that fails on an unclassified turn action.

I did not check whether a top-level module can import `teacher.contracts` without a cycle; if not, the predicate moves
into the new module and `lesson_capabilities` calls it.

### 3.5 Cost per call

One lesson: one indexed range read of its foreground intervals (linear in that lesson's intervals, a few per minute of
screen time) and one read of its turns from the end through the `(lesson_id, seq)` index. Today: one per open lesson.
A practice serve or a door decision: only for lessons that have a lesson row in the item's window (usually none).

### 3.6 Getting the last interval stored, and reading again (an existing defect, and a missing refresh)

- **Defect, independent of this design.** In `createLessonActivity`, `send()` returns while another send is pending,
  and the pending send's completion clears `sending` without sending what was queued meanwhile; `stop()` sets `stopped`
  before its own `send()`, so a batch queued while a send was pending is never sent, and a batch whose send fails after
  `stop()` is never retried. Closing the lesson screen during a pending send therefore loses its last intervals. This
  already undercounts TE2-log's lesson minutes (episode `active_seconds`, reported as unreported time) whatever this
  follow-up does. Fix: the completion sends again while anything is pending, including after `stop()` (which ends new
  intervals, not sends); a batch whose send fails after `stop()` joins a module-level list that the next send from any
  tracker sends first (the sidecar writes each (screen session, seq) once, so a resend is harmless). It can land on its
  own, ahead of this follow-up.
- **Refresh.** Today's lesson card reads once on mount and stays mounted under the lesson overlay. It must read
  `lesson.open_lessons` again when the lesson overlay closes and when the window returns to the foreground (through
  the desktop's query cache: a lessons tag invalidated by the overlay's close). The practice screen's line is re-read
  the same way through a read-only RPC (`practice.lesson_reply_line`, §5.2), never by calling `get_practice_item`
  again, which would serve. The phone re-reads both on returning to the foreground, as its open-lessons line already
  does.

### 3.7 What it cannot show

It shows the lesson screen was in the foreground with input after the reply was saved, not that the reply was read or
even fetched: a screen showing a stale view while a reply committed elsewhere still counts as opened. It misses a reply
read just before LearnLoop was killed (its last interval unsent), a reply read only in a finished lesson's review, and
a reply on a device whose intervals never reach this database. A clock change on the computer during a session can
misorder intervals against the sidecar's stamps. These limits are stated in the report (§6.7).

## 4. Attribution: recorded when it happens

### 4.1 The rule

```
decided_by(inputs, unopened_ids)  = primed(inputs) and not primed(inputs without the rows in unopened_ids)
sufficient(inputs, unopened_ids)  = the summed amount of the rows in unopened_ids alone reaches the threshold
primed(inputs)                    = serve_eligibility.submit_exposure(inputs).primed_by_ledger
```

`unopened_ids` are the window's rows with basis `lesson:<L>`, L judged, not opened as of the decision's instant. With
the inputs and verdict knowledge held fixed, removing only positive lesson rows is a sound counterfactual: a separately
sufficient verdict stays sufficient. Lesson rows have no verdict stand-ins today; if a later change adds them, a
stand-in whose display is an unopened row is removed with it. Both functions are pure and live in
`learnloop/attempts/lesson_priming.py`. **A priming the learner chose is never a lesson's**: a draft primed before the
ledger was read (the source-review retry), hints used, `hinted_attempt`, or worked help taken, each read from the
draft at the door (step 0 pins the stored predicate the report uses for each).

### 4.2 Recording it at the door (decided)

`auto_primed_draft` is the one place submit's rule primes a draft, at the door and again in the application when the
door did not prime. Where it primes, it now also records, on the draft and then in the attempt's debug payload beside
`auto_primed_reveal_total`:

- `auto_primed_reveal_ids`: the ids of `exposure.counted` (ledger rows and verdict stand-ins), as decided;
- `lesson_reply_priming`: `decided` (with the lessons whose unopened rows were removed, as a set), `not_decided`, or
  `unknown` (a lesson among the counted rows is not judged, or the read failed);
- `lesson_reply_read_at`: the instant whose openings were read.

A failure of the opened-through read never fails the answer: it records `unknown`. Where `auto_primed_draft` does not
run its rule (a draft the learner primed), nothing is recorded and the report classes the attempt as chosen help.

**The delayed route.** When the application's `primed_if_exposed` primes an answer on a generated check, the
application records `delayed_priming`: `decided` or `not_decided` when the check had no earlier recorded exposure and
the answer's own reads found it (the rule evaluated a second time without the unopened rows and other lessons'
unopened checks, through a new event-free evaluation beside `answer_provenance` that never enters its terminal branch;
`answer_provenance` itself is unchanged), and `unknown` when an earlier recorded `exposed` ended the check (that event's
causes are not stored, §6.5). An answer primed by both routes counts as decided only when both are decided.

**What recording changes.** Nothing that decides reads these keys: they feed the feedback line and counter A only. They
are an audit fact about a decision already taken, written by the attempt's own transaction in an existing JSON field,
so no migration; they change no scoring, scheduling, projection or admissibility, so by the playbook's own first line no
algorithm tag. Replay must carry them verbatim (read back from the recorded payload into the replay draft exactly as
`auto_primed_reveal_total` is), otherwise a rebuild would drop them and the rebuild-equivalence checks would differ. The
new draft fields are excluded from the draft's dumps (`AttemptDraft` is dumped whole by the offline review runner, the
text-gaps pipeline and the practice-index dossiers), so no dumped shape moves. **Not verified**: whether a golden or
identity pin covers the debug payload's key set or the draft's dump. Stage 1 runs `tests/test_identity_pins.py`, the
rebuild-equivalence fixture and the replay tests first. If any of them moves, recording is not "just a debug key": the
alternative is to compute the same facts at the door and return them only in the submit response (the feedback line
still works for that render), leaving counter A reporting every attempt as cannot be attributed.

### 4.3 Prospective uses

- **The practice line** (§5.2) uses `sufficient`, evaluated on live inputs for the served item (item rows only), never
  `decided_by`: a decision that depends on a tutor display still awaiting the Decider, or on a routine display about to
  lapse, can reverse before Submit, but lesson rows never lapse and are never judged, so "sufficient alone" holds until
  the item's next attempt.
- **The refusal words** (§5.3) use `decided_by` on the refusal's own inputs at the door: the refusal is already the
  outcome, and the words only name its cause.

### 4.4 History before the record

Attempts written before `lesson_reply_priming` exists are **cannot be attributed (before the record began)**. No
rebuild: a window rebuilt from stamps is not exact (the door's instant is not stored, routine membership changes with
time, rows from before migration 285 have no commit order and ids are monotone only within one process), and a total
that matches proves nothing about which rows it summed.

## 5. Surfaces

The words are proposals (§11 Q1). One phrase everywhere, **a new reply** / **a new lesson reply**, and the spec's verb
**covered**. Nothing says "shown", "seen", "read" or "opened" about the learner. Only Today names a lesson, because
there the destination is that lesson itself.

### 5.1 Desktop Today: the read-it-first prompt

`lesson.open_lessons` gains `new_reply` (true, false, or null when not judged), computed inside the same path that
applies both protection layers and forced false when `held`. The lesson's row becomes:

> Your lesson on **X** has a new reply   [Read it]  [Close it]

**Read it** is **Continue** under a truer name, with exactly Continue's effects (opening may recover an interrupted
action, deliver an owed result, first-serve a ready quick question: the lesson's ordinary flow, which the learner meets
today when they press Continue). Without a new reply the row stays *Continue your lesson on X*. It appears whenever a
judged lesson's latest display is not opened (§11 Q4), and goes once the lesson is opened and the card reads again
(§3.6). LS8's "a reply finished while you were away" line on Today is this line.

**§6.4's intent, honestly.** §6.4 wanted the offer on Today and at every practice entry point. Today keeps it. At the
practice entry points this revision offers no navigation (§5.2): the question is already on screen, the offer would be
made on a classification that a later verdict could reverse, and following it runs the lesson's writing view. What is
lost: a learner who starts practice without noticing Today's line gets no one-tap way to the lesson from the question
(they can go back to Today). §11 Q2 offers the safe alternative and its cost.

**Never:** a held lesson (inviting the learner to read a reply on a topic a begun check covers could turn that check
into practice by our own prompt); a lesson not judged.

### 5.2 Practice screen (desktop and phone)

`get_practice_item` gains `lessonReplyLine` (bool), on a session serve only, and the read-only RPC
`practice.lesson_reply_line(practice_item_id)` gives the same answer for a re-read. True when, on live inputs:

- the unopened lesson rows in the item's window are **sufficient alone** (§4.3), and
- every lesson they belong to is judged and **not held** by the goal lens (if any is held, the answer is false: nothing
  appears), and
- the screen is an ordinary practice serve or a Check once: not an exam sitting or any assessment hold, not a
  diagnostic short check or a quick question, not teach-back, not placement, not the day's randomized check (`noHelp`),
  not a check on your own still taken on your own.

When true, exactly one line, with **no button**:

1. where today's server sentence says *you've seen this answer* (the Check once banner; the withdrawn cold follow-up's
   eligibility message, which only the phone shows), the server rewords its cause and keeps its consequence:
   > Practice: a new lesson reply covers this, so this one is practice, not your check on your own. Your check comes
   > back later.

   > Practice: a new lesson reply covers this, so this question no longer counts as a check.
2. otherwise a quiet line above the question:
   > A new lesson reply covers this, so this answer will count as practice.

When the lesson rows are only part of what makes the item practice (not sufficient alone), today's words stand: the
tutor part of "you've seen this answer" is true, and this revision does not try to split a joint cause on screen. The
line names no lesson, so the reserved-material layer (which protects goal words) has nothing to filter; the goal-lens
layer decides whether it appears at all.

### 5.3 A refusal before grading decided by unopened replies (§11 Q5)

When a check on your own is refused before grading and `decided_by` holds on the refusal's inputs, the words become:

> A new lesson reply covered this answer, so it can't count as your check on your own.

in place of *a cold retry must be unassisted and unprimed: its answer was shown (tutor answer at …)*. Words only: the
decision, its record (which holds no message) and the admission are unchanged; a resend refused at its door keeps the
door's words, as LS6a decided for the late refusal. This is the path where an unopened reply most often meets a check:
a check served before the reply and answered after it (the phone while the desktop's step runs today; any surface once
LS7 lands). I did not check what the learner can do next after this refusal (pre-existing).

### 5.4 Feedback (desktop and phone)

`feedback_bundle` gains `lesson_reply_primed`: true when the recorded `lesson_reply_priming` (and `delayed_priming`, if
present) say `decided`. `helpCountLines` then shows, whether or not `autoPrimed` is set (a delayed-only priming reaches
it too):

> A new lesson reply covered this answer, so it counts as practice.

in place of the tutor line or *◌ Practice with help.*; the older `AutoPrimedNote` is replaced as a whole under the same
condition (its percentage and its promise of a later check go). Every other answer keeps today's lines and constants.
The fact is the door's, so a later reload shows the same words.

### 5.5 Phone

- **Today** (`OpenLessons.tsx`): the phone's `lesson.open_lessons` gains `newReply` (false when held). *Your lesson on
  **X** has a new reply · read it on your desktop.* No button. Held, or being read again: the neutral line, as today.
- **Question screen**: the server sentences of 5.2 arrive anyway; the quiet line 5.2 (2) is §11 Q3.
- **Feedback**: 5.4.

### 5.6 Where nothing appears

| Case | Why |
|---|---|
| Lesson not judged | Nothing can be known |
| Any involved lesson held by the goal lens | A prompt could turn a begun check into practice |
| Unopened lesson rows not sufficient alone (practice line) | The classification could reverse before Submit |
| Exam, assessment hold, short check, quick question, teach-back, placement, randomized check, a check on your own | Not ordinary practice; the line would cue or mislead |
| After the item's next attempt / after the lesson is opened and read again | The reply no longer counts against the item / is no longer new |
| Priming the learner chose | Not a lesson's doing |

### 5.7 Copy placement and lints

Server sentences in Python beside their originals (`intent/checks.py` gains the reworded banner; the eligibility
message is reworded in the shell that builds `eligibility_dto`, never in the pure `decide`; the refusal words beside
`LATE_LESSON_REFUSAL`). Client lines in a new `apps/learnloop-tauri/src/copy/lessonReplies.ts`, read by the phone
through `@desktop`; the feedback line in `app/helpReveals.ts` beside the lines it replaces. Every string passes
`findJargon`, and the surfaces' deny-list renders cover the new states.

## 6. The counters

A new read-only module, `teacher/lesson_reply_report.py`, wired into `teacher/report.lesson_report` beside
`cold_submissions`. Per month. **Counter A is deduplicated by attempt id; counter B by task id or by generated check
(lesson, node, purpose).** A check ended before its answer can later lead to a primed attempt, so the two can overlap:
they are shown side by side and never summed. Every excluded or unknown class is shown with its count.

### 6.1 Counter A: attempts primed by a lesson reply the learner had not opened

Population: attempts with `primed = 1` written by a live door (`evidence_origin` names a learner; step 0 reads the
values), not exam attempts. Classes, each counted:

| Class | From |
|---|---|
| **decided by unopened lesson replies** (lessons named as a set) | `lesson_reply_priming = decided` (and `delayed_priming = decided` where present) |
| primed, not decided by them | either route `not_decided` |
| primed by help or by choice | no route recorded and the draft's help facts say help or a learner's priming |
| unknown: a lesson not judged, a failed read, or a check ended earlier | either route `unknown` |
| cannot be attributed: before the record began | primed, no key at all |

### 6.2 Counter B: checks on your own ended by such a reply before any attempt

"Before any attempt": no attempt on the check's item between the check's start (the task's creation; the generated
check's `ready`) and its end; an attempt in the same second as the end is **unknown**. Unopened is judged as of the end.

| End (stored) | Attributed when | Otherwise |
|---|---|---|
| Repair cold retry withdrawn at serve for standing exposure (`detail.stage = "serve"`, `detail.reason = cold_check_answer_shown`) | every id in `detail.reveal_event_ids` is a readable ledger row, and `submit_exposure` over them, at the decision record's `at`, without the unopened lesson rows, is no longer standing exposure | unknown when a named id is not a ledger row (a verdict stand-in) or the record lacks `at`; not decided otherwise |
| Generated check `exposed` with reason `lesson_went_on_before_publication` | every lesson turn after `screened_at_turn` up to the event was saved after the lesson's opened-through at the event, and at least one is a display | not decided (the lesson went on while open, or only bookkeeping turns followed) |
| Generated check `exposed` by the worker, a door or the serving build (`answer_shown_since`, `retaught_since`) | never, from history | **cannot be attributed**: the rows and the verdict knowledge that decided the event are not stored |
| Generated check `exposed` by a screen at serve | never, from history | **cannot be attributed**: the screen's non-transcript inputs (current items' lineage, check prompts and solutions) are not identified, so an earlier passing screen does not prove that later lesson text caused the failure |
| Generated check `missing` from the screen at a close | never | cannot be attributed (no screens row) |
| Certification probe withdrawn | never | not counted: its withdrawal cannot be told apart from an ordinary expiry (shown as a stated exclusion) |
| Generated check `exposed` at an answer | never | it is counter A's |

### 6.3 Candidates and cost

Counter A reads one ordered query of primed attempts in the window and their debug payloads: no window rebuild, no
reveal reads. Counter B's candidates are the end events themselves (withdrawal outcomes; `exposed` events), never
filtered by whether the item has lesson reveals (a delayed check's cause can be a sibling item's row or another lesson's
check). For the two attributable kinds: the named rows by id in chunks; the lesson's turns once per lesson; intervals
once per lesson, folded into a sorted array with a running maximum so each `opened_through` is a binary search; one
indexed attempt lookup per check for "before any attempt". The cost test counts both the statements executed
(`set_trace_callback`) and the rows the report's folds visit, on fixtures of 10 and 200 attempts and checks over the
same items and lessons, and asserts both grow linearly with events, items and lessons, never with attempts times rows.
No time threshold.

### 6.4 The review's five requirements

1. **Attribute only where the counted rows support it.** Counter A reads the rows counted at the decision and the
   counterfactual taken then (§4.2); chosen help excluded; the delayed route's own counterfactual without its terminal
   branch; both routes required. History is cannot-be-attributed, not rebuilt.
2. **Explain a generated check's end by the event that ended it.** §6.2: each end by its own stored cause; ends whose
   causes are not stored are shown as cannot be attributed; "before any attempt" applied to generated checks, with the
   same-second case unknown.
3. **Intervals at their own precision.** §3.1: instants, milliseconds kept, a tie in the display's second is opened.
4. **Bounded cost.** §6.3.
5. **The proxy's limits in the report's words.** §6.7.

### 6.5 What cannot be attributed, and the smallest stored fact that would fix it going forward

| Case | Smallest stored fact | Where it would go (no migration) |
|---|---|---|
| Attempts before this follow-up | none: history stays unattributable | — |
| Generated check exposed by the worker, a door or the serving build | the rows and other lessons' checks its rule counted, the verdict watermark, and whether unopened replies decided it | the `exposed` event's existing `detail_json` |
| Generated check exposed by a screen at serve | a fingerprint of the screen's non-transcript inputs (lineage, check prompts and solutions), so two screens can be shown to differ only in lesson text | the screen receipt (`screen_json`) |
| Generated check `missing` at a close | the close's screen recorded with its turn, as at serve | a `lesson_delayed_screens` row |
| Certification probe withdrawn | the reason and counted row ids, as a cold retry's outcome stores them | the probe's existing withdrawal path |
| An attempt primed through an earlier ended check | the first fact above, on that earlier event | as above |

None is proposed now (§11 Q6).

### 6.6 The submission records: not read

A report reading `evidence_submissions` decides nothing, so the records would stay shadow in the narrow sense. But a
landed counter would then depend on a contract still being changed for LS6b-2, on best-effort capture (a missing record
would silently drop an attempt), and on the door's cutoff, not the application's. The door-time record of §4.2 is exact
and cheaper. After LS6b-2 makes the records authoritative, nothing here needs them either.

### 6.7 The report's words

> lesson replies not opened, 2027-01: attempts: 3 counted as practice because of lesson replies not opened before them
> (lessons: …), 9 primed for other reasons, 2 primed by help, 1 unknown, 14 from before this was recorded. Checks on
> your own ended before an answer: 1 by such a reply, 0 not, 1 unknown; 4 cannot be attributed (the stored facts don't
> say what ended them); certification checks are not counted. The two lists can include the same check and its later
> answer: don't add them.
>
> "Not opened" means the lesson screen was not in the foreground, with input, after the reply was saved. It does not
> show whether the reply was read or even loaded: a reply read in a finished lesson's review, on a device whose activity
> doesn't reach this library, or just before LearnLoop closed counts as not opened, and one left on screen unread counts
> as opened. A clock change during a session can misplace intervals. Lessons opened while the episode log was off are
> not judged. No acceptable rate has been set.

(The month and numbers are an illustration, not data.)

## 7. Persisted changes

No migration, no new table or column, no algorithm tag, no config key, no kill switch. One new key family in the
attempt's existing debug payload (`auto_primed_reveal_ids`, `lesson_reply_priming`, `lesson_reply_read_at`,
`delayed_priming`), written in the attempt's own transaction, carried verbatim by replay, read by no decision (§4.2,
with its fallback if a pin moves). The read, the RPC fields and the reworded sentences change no decision, admission or
disposition. The phone's contract gains optional fields and one read-only method; `tests/cli_surface.json` is
untouched.

## 8. The project's constraints, checked

- **No hand-set constants**: none added; the threshold and idle gap are existing; lines end by stored facts.
- **No kill switch**: none.
- **Proportionate protection; no starving of checks**: nothing blocks; the practice line appears only when the answer
  is practice whatever happens before Submit; no navigation is offered from a question; nothing appears for a held
  lesson; Today's **Read it** is the existing Continue.
- **No nagging, no skip buttons, no clutter**: Today rewords a row already there; the practice line is one line with no
  button, gone after one answer.
- **Comments** explain why and carry no stage ids; no test file is named for a stage or a review round.

## 9. Build plan

Each stage: affected tests (`scripts/affected_tests.py`), `ruff check`, `lint-imports --no-cache`, identity pins, in a
memory-capped scope. Tests named by behaviour, files by subject.

### Stage 0 (may land first, alone): the tracker's last batch

`createLessonActivity` drains while anything is pending, after `stop()` too; a batch failing after `stop()` is sent
first by the next send. Tests (`lessonActivity.test.ts`): *a batch queued while a send is pending is sent when it
completes*; *stopping during a pending send still delivers the last intervals*; *a batch that fails after stop is sent
with the next tracker's first batch*; *a resent batch writes nothing twice* (sidecar).

**Built** (`apps/learnloop-tauri/src/screens/lessonActivity.ts`, tests beside it). The rule:

- A screen's own intervals go one request at a time, including what is queued while one is on its way, after `stop()`
  too: a close during a pending send sends its last intervals when that send completes. A failure ends the round (the
  later intervals wait behind the failed ones, so a screen's intervals arrive in order) and is not retried until the
  next round, so a sidecar that is down is not hammered; there is no new timer.
- What still fails when a stopped tracker's round ends goes, as one batch under its own lesson and its vault, to a
  module-level list. The next tracker of the app session in that vault takes it over (on creation, at the next send of
  a screen already open, or at its own close, before it stops: a screen opened before the earlier send failed still
  takes it; a stopped tracker's later continuations take nothing), and sends it as its own request in a separate lane,
  retrying it with its own sends while open. A leftover that fails never blocks the others or this screen's own.
- **Ordering before a step.** Before this change, `flush()` issued the screen's own request synchronously whenever no
  send was pending (when one was, the new intervals waited for the next flush, after the step). Now the own lane is
  started first and its first request is issued synchronously, whether or not a leftover is on its way; when an own
  request is pending, the new intervals go as soon as it completes. So the step that closes a lesson is issued after
  its intervals at least whenever it was before, and the leftovers never delay them.
- **Vaults.** Each tracker and each held batch records `vaultKey()` (`app/vaultTransition.ts`) from when the screen
  opened. Every delivery checks the selected vault is that one (never while a selection is on its way); a leftover of
  another vault is dropped when a tracker of the new vault would take it over, and a carried batch whose vault was left
  is dropped before sending. A copied vault holds the same lesson ids, so a batch sent into it would count there.
  Dropping, not keeping it for a return, keeps the bound below.
- A leftover is handed over once: if it is still undelivered when its new tracker stops, it is dropped. That keeps the
  list to the leftovers of screens closed since the last live send, without a retry count.
- Idempotency (checked, no backend change): `lesson_activity_intervals` has `UNIQUE (lesson_id, screen_session, seq)`
  and `insert_interval` is `INSERT OR IGNORE`, so a batch the sidecar took whose answer was lost writes nothing when
  resent (the existing `test_intervals_are_appended_once_each_with_both_times` covers the resend). The tracker still
  re-queues only requests that failed, never one that was accepted.

Still a limit: intervals unsent when the app closes or crashes are lost (nothing goes to disk); a leftover undelivered
through two screens (the sidecar down or refusing that lesson for both) is dropped, as is one whose vault the app left
before it was sent; a batch refused for good (an unknown lesson) is retried until then. "Issued first" is an order of
requests, not of the sidecar's processing. The sidecar refuses a batch over 500 intervals, and a screen whose sends
keep failing merges its failed intervals into one batch, so a very long failing stretch could exceed it (as before).

### Stage 1: the read, the recorded fact, the RPC fields (backend)

Step 0, recorded in the stage record: `DISPLAY_ACTIONS`; the live doors' `evidence_origin` values; the stored predicates
for chosen help (learner priming, hints, worked help); whether `teacher.contracts` imports cleanly from a top-level
module; and, first, whether any identity pin, golden, replay or rebuild-equivalence check covers the debug payload's
keys or the draft's dump (§4.2's fallback if so).

Build: `learnloop/lesson_replies.py`; `learnloop/attempts/lesson_priming.py`; the recording in `auto_primed_draft` and
beside `primed_if_exposed`, and its replay carry; the event-free delayed evaluation; `lesson.open_lessons.new_reply`
(desktop and phone shapes, inside both protection layers); `get_practice_item.lessonReplyLine`,
`practice.lesson_reply_line` and the reworded server sentences; `feedback_bundle.lesson_reply_primed`; the refusal words.

Tests (`tests/test_lesson_replies.py`, `tests/test_lesson_reply_priming.py`, sidecar):
- `test_an_interval_ending_inside_the_replys_second_counts_as_opened`, `…_just_before_the_replys_second_does_not`
- `test_an_idle_or_hidden_interval_never_opens_a_lesson`, `test_an_interval_starting_after_the_moment_proves_nothing`
- `test_stamps_are_compared_as_instants_not_as_text`
- `test_an_older_lesson_is_judged_through_its_accepted_turns_capabilities`, `test_a_lesson_without_episodes_is_not_judged`
- `test_priming_that_unopened_rows_alone_tipped_is_recorded_decided`, `test_priming_that_holds_without_them_is_recorded_not_decided`
- `test_a_draft_the_learner_primed_records_nothing`
- `test_the_door_records_the_counted_ids_and_the_application_keeps_them_when_the_door_primed`
- `test_rows_arriving_during_grading_never_change_what_the_door_recorded`
- `test_a_failed_opening_read_records_unknown_and_the_answer_is_still_recorded`
- `test_a_delayed_answer_found_exposed_by_an_unopened_reply_on_a_sibling_item_is_recorded_decided`
- `test_the_committing_lessons_display_on_the_checks_own_item_counts_and_its_topic_displays_do_not`
- `test_an_answer_on_a_check_an_earlier_event_ended_records_unknown`
- `test_answer_provenance_is_unchanged_for_every_existing_caller`
- `test_replay_carries_the_recorded_priming_facts_verbatim` and the rebuild-equivalence fixture unchanged
- `test_a_held_lesson_never_reports_a_new_reply_to_the_desktop_or_the_phone`
- `test_the_practice_line_needs_unopened_rows_sufficient_alone`
- `test_a_pending_tutor_verdict_cannot_make_the_practice_line_appear` (lesson rows 0.2 + tutor rows 0.2: no line)
- `test_no_practice_line_for_a_held_lesson_an_exam_a_short_check_or_the_randomized_check`
- `test_the_line_read_serves_nothing` (no claim, no administration)
- `test_the_check_once_banner_and_the_withdrawal_message_name_a_lesson_reply_only_when_sufficient_alone`
- `test_a_refusal_before_grading_decided_by_unopened_replies_says_so_and_its_decision_record_is_unchanged`
- `test_a_resend_refused_at_its_door_keeps_the_doors_words`
- `test_feedback_uses_the_recorded_fact_including_a_delayed_only_priming`

Reviewers attack: the precision rule; the counterfactual against the real rule (verdict stand-ins, routine coverage,
the delayed rule's own-item branch and re-teaching); that the recording cannot fail an answer and is reproduced by
replay; the protection layers on both shapes; that no decision, admission or disposition changed (the LS6a measurement
suite against `origin/main`).

### Stage 2: desktop

`ContinueLessonCard` (the row, **Read it**, the re-read on overlay close and on returning to the foreground);
`PracticeScreen` (the line, its re-read through `practice.lesson_reply_line`); `helpCountLines` and the
`AutoPrimedNote` replacement; `copy/lessonReplies.ts`; deny-list renders.

Tests (vitest): `ContinueLessonCard.newReply.test.tsx`: *a new reply turns Continue into Read it*; *a held lesson keeps
Continue and says nothing new*; *closing the lesson overlay reads the lessons again and the label goes*; *returning to
the window reads them again*. `PracticeScreen.lessonReply.test.tsx`: *the line shows without any button when the serve
says so*; *it is read again on returning from the lesson and goes*; *no line in an exam sitting or a short check*.
`helpReveals.lessonReply.test.ts`: *the lesson line replaces the tutor line and the help line, also when autoPrimed is
false*; *other answers keep today's constants*. Deny-list renders of each new state.

Reviewers attack: the words; nagging; that **Read it** behaves exactly as Continue; stale labels.

### Stage 3: phone

`OpenLessons.tsx` (the new-reply line); `QuestionScreen.tsx` (the quiet line if §11 Q3 is yes, re-read on returning to
the foreground; the server sentences arrive anyway); feedback through the shared module; the phone contract and
`phoneMethods.ts` (the read-only method).

Tests: *a new reply says read it on your desktop*; *held or being read again keeps the neutral line*; *the question
line has no name and no button and is read again on foreground*; the phone host's shape test: *no new-reply flag for a
held lesson*.

### Stage 4: the counters

`teacher/lesson_reply_report.py` and its lines. Tests (`tests/test_lesson_reply_report.py`): *an attempt recorded
decided is counted once, however many lessons and rows*; *recorded not decided, help, unknown and before-the-record are
each shown with their count*; *a cold retry withdrawn on unopened replies before any attempt is counted once, and one
attempted first is not*; *a withdrawal naming a verdict stand-in is unknown*; *an attempt in the same second as the end
makes it unknown*; *a generated check withdrawn because its lesson went on while unopened is counted, and one that went
on while open is not*; *worker, door, serve and screen exposures are shown as cannot be attributed*; *a check and its
later primed answer appear in both lists and the words say not to add them*; *statements and folded rows grow linearly
with events*; *the words state the proxy's limits*.

Reviewers attack: each row of §6.2 against its writer; the dedup keys; the same-second boundaries.

## 10. Decisions I made (not owner questions)

1. "Opened" is the desktop lesson screen's foreground intervals; ties in the display's second are opened; stamps are
   compared as instants.
2. Lessons without recorded intervals are not judged.
3. Attempt attribution is recorded at the decision (§4.2), not rebuilt; history is cannot-be-attributed.
4. "Decided by" for records and refusal words; "sufficient alone" for anything shown before Submit.
5. The delayed route's counterfactual is a separate event-free evaluation; `answer_provenance` is unchanged; an answer
   on a check ended earlier is unknown.
6. Counter B attributes only the two ends whose causes are stored; everything else is shown as cannot be attributed.
7. Counts deduplicated by attempt and by check; A and B never summed; every class shown.
8. The submission records are not read.
9. Nothing appears for a held lesson; the practice line names no lesson and has no button; Today names the lesson.
10. The tracker defect is fixed first and can land alone.
11. Server sentences in Python beside their originals; client lines in one new copy module the phone shares.

## 11. Open questions for the owner

Each can be answered without reading the spec. "A new reply" means the teacher answered in a lesson after you last had
that lesson on screen.

**Q1. The words.** Today (desktop): *Your lesson on X has a new reply* with **Read it** instead of **Continue**. Today
(phone): *Your lesson on X has a new reply · read it on your desktop.* Practice: *A new lesson reply covers this, so
this answer will count as practice.* (and *a new lesson reply covers this* in place of *you've seen this answer* in the
two existing banners). Feedback: *A new lesson reply covered this answer, so it counts as practice.* A refused check:
*A new lesson reply covered this answer, so it can't count as your check on your own.* **Default: this set.** The spec
drafted *The teacher replied in your lesson on X. Read it first?* and *Your lesson's last reply covered this answer, so
it counts as practice*. Cost of the spec's words: "last reply" is wrong when two replies went unopened and the earlier
one covered the answer, and naming one lesson can point at the wrong one when two contributed. Cost of the proposed
words: "a new lesson reply" does not say which lesson; Today's line is where the learner finds it.

**Q2. A way to the lesson from the practice screen.** (a) None: the practice screen only labels the answer, and the way
to read first is Today's **Read it** (default). (b) A **Read it first** link that opens the lesson in a look-only mode
(the existing read-only view: nothing recovered, no owed result delivered, no quick question served until the learner
continues the lesson normally), shown only when the label is shown. Cost of (a): a learner who missed Today's line has
to go back to Today to read first. Cost of (b): a third way of showing a lesson, with its own screen state (a quick
question shown as waiting, needing new words) and its own tests, and a lesson that looks paused until continued.

**Q3. The phone's question screen.** (a) Show the quiet line (no name, no button) (default); (b) show nothing before the
answer, only the feedback line after. Cost of (a): a line the learner cannot act on except by stopping. Cost of (b): on
the phone the learner learns only afterwards that the answer counted as practice.

**Q4. When Today says "new reply".** (a) Whenever a lesson has a reply you have not had on screen (default); (b) only
when that reply would make something in today's practice count as practice. Cost of (a): it also appears when the reply
touches nothing you are about to practise. Cost of (b): an extra read per queued question on every Today load, and a
label that comes and goes for reasons you cannot see. (a) is also the line needed later for a reply that finished while
you were elsewhere.

**Q5. The refusal words.** When a check on your own is refused before grading because of new lesson replies: (a) say *A
new lesson reply covered this answer, so it can't count as your check on your own.* (default); (b) keep today's *a cold
retry must be unassisted and unprimed: its answer was shown (tutor answer at …)* for a later copy pass. Cost of (a): one
more sentence beside the existing late-refusal sentence. Cost of (b): the learner is told an answer was shown that they
never saw, in words the app's jargon list forbids.

**Q6. Recording the missing causes of checks ended early.** Most checks on your own that end before an answer cannot be
attributed from history (§6.5). (a) Not now: the report shows them as cannot be attributed, and this is revisited if
counter A shows unopened replies matter (default); (b) also record, from now on, what decided each such end (rows and
knowledge in the event's existing details; a fingerprint of the screen's inputs). Cost of (a): that part of the
picture stays unknown. Cost of (b): changes at four writers of check ends and at the screen, each with tests, for a
report figure only.

## 12. Not verified

- Whether an identity pin, golden, replay or rebuild-equivalence check covers the debug payload's keys or the draft's
  dump (Stage 1 step 0; §4.2 has the fallback).
- That a top-level module can import `teacher.contracts` without a cycle.
- The full `DISPLAY_ACTIONS`; the live doors' `evidence_origin` values; the stored predicate for worked help.
- How databases and clocks are shared across devices.
- What the learner can do after a refusal before grading (pre-existing).
- Whether the TUI shows the reworded server banners (it reads the same `intent/checks.py` views).
- Runtime query plans. Nothing was run: no test, no sidecar, no frontend.

## 13. What the review changed

The design review (of `ec0d0a0ca9`) gave nine findings. Each was checked in the code at this tip.

1. **A matching prefix can attribute the wrong exposure.** Accepted (confirmed: `auto_primed_draft` returns at once on a
   primed draft, so the stored total is the door's; routine membership moves with time). The rebuild is gone; attempt
   attribution is recorded at the decision (§4.2); history is cannot-be-attributed (§4.4).
2. **A "practice" preview can reverse before Submit.** Accepted (confirmed: `resolve_verdicts` can drop a tutor display's
   rows when an asynchronous verdict lands). The practice line now needs the unopened lesson rows to be sufficient
   alone, which nothing can reverse before the item's next attempt, and it offers no navigation (§4.3, §5.2).
3. **Opening a lesson can publish and affect other checks.** Accepted (confirmed: `view_lesson` recovers effects, delivers
   owed results and first-serves a ready quick question). No navigation from the practice screen; Today's **Read it** is
   the existing Continue with its ordinary effects; the look-only link is Q2's alternative.
4. **The delayed counterfactual keeps the terminal decision.** Accepted (confirmed: `answer_provenance`'s recorded-event
   branch restores the reason; events store no knowledge). A separate event-free evaluation at the answer; an answer on
   a check ended earlier, and every historical non-answer exposure, is unknown or cannot be attributed (§4.2, §6.2).
5. **The candidate filter drops topic-wide cases; the exemption was misstated.** Accepted (confirmed: the own-item read
   does not leave out the committing lesson; the topic read does). Corrected in §1.1 and §4.2; counter B's candidates are
   end events (§6.3); counter A needs no filter.
6. **The last interval can stay buffered; Today does not re-read.** Accepted (confirmed in `lessonActivity.ts` and
   `ContinueLessonCard.tsx`). The tracker loss is an existing defect, stated apart and fixed in Stage 0; the re-reads are
   in Stages 2 and 3 (§3.6).
7. **Legacy order is not commit order.** Accepted; moot now that history is not rebuilt (§4.4).
8. **A passing screen does not prove later text caused a failure.** Accepted (confirmed: `exposure_of` reads current vault
   items). Screen-ended checks cannot be attributed; the smallest fact is a fingerprint of the screen's non-transcript
   inputs (§6.2, §6.5).
9. **Held lessons, destinations, protection, randomized checks.** Accepted: nothing appears for a held lesson; the
   practice, feedback and refusal words name no lesson ("a new lesson reply"); Today, whose destination is the lesson
   itself, names it inside both existing protection layers; the randomized check (`noHelp`) and assessment holds are
   excluded (§5).

Also applied: `source_review` rows for cited passages and no row at zero overlap (§1.1); the accepted-turn fallback of
`lesson_capabilities` (§1.2, §3.2); the delayed-only priming reaching the feedback line and the whole `AutoPrimedNote`
replaced (§5.4); counters deduplicated, never summed, every class shown (§6); the cost test counting rows as well as
statements (§6.3); the added proxy limits (§3.7, §6.7).

**Where I depart from the review.** None of its findings is wrong. Two of its suggestions I did not take as written:
(a) of "record the counted row ids and evaluation context", I record the counted ids, the decision and the instant
whose openings were read, not a fuller context, because nothing reads more; (b) for the practice screen it offered
making a followed link "an explicit, preserved assistance action through an existing help path": I chose no link,
since a label needs no assistance record, and kept a look-only link as the owner's alternative (Q2).
