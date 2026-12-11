# LS6a follow-up: the read-it-first prompt, the primed-practice line and the two attribution counters (design)

Branch `lessons/ls6a-followup`, from `origin/main` at `8b4c53140f`. **Design only**: no source, test, migration, tag,
identity pin or golden changes. The spec is [spec_lesson_steps_background_v1.md](../specs/spec_lesson_steps_background_v1.md)
(§6.1.8, §6.4, §13.8 "LS6a scope"); the record is [lessons-ls6.md](lessons-ls6.md) ("Not covered (stated)" and "The
named follow-up (LS6a is not complete without it)", whose five requirements §6.3 below answers one by one).

## 0. In half a page

LS6a lets a lesson reply be committed while the learner is not looking at it, and a reply counts as exposure from the
moment it is committed. So a reply the learner has not opened can make their next answer on a topic count as practice,
or end a check on their own before they ever see it. LS6a left three pieces for this follow-up. The design:

- **One derived read, "opened through".** For a lesson and an instant M, the latest moment up to M at which the lesson
  screen was in the foreground with input, from the intervals the screen already records (`lesson_activity_intervals`).
  A lesson display is **not opened as of M** when it was saved after that moment, compared as instants at the
  intervals' millisecond precision, with a tie inside the display's own second counted as opened. Only the desktop
  lesson screen writes intervals; the phone serves no lesson and never opens one. A lesson whose intervals are not
  recorded (opened while the episode log was off, or before it existed) is **not judged**: nothing is shown for it and
  the counters list it apart.
- **One attribution rule, "decided by an unopened reply".** Something counts as the unopened reply's doing only when
  the rule that decided it, evaluated again on the same rows **without** the unopened lesson rows, would not have
  decided it. A priming the learner chose (help, a hint, the source-review retry) is never a lesson's. The practice
  line, the feedback line, the refusal words and both counters use this one rule.
- **Surfaces.** Desktop Today: the existing lesson card says *Your lesson on X has a new reply* with **Read it** in
  place of **Continue**. Practice screen (desktop and phone): when the question in front of the learner already counts
  as practice because of an unopened reply, one line says so, with **Read it first** on the desktop; where today's
  banner says *you've seen this answer*, its cause is reworded. Feedback (desktop and phone): *A new reply in your lesson
  covered this answer, so it counts as practice.* in place of today's *the tutor had already shown part of this
  answer*. No dialog, no skip button, no stored dismissal: each line ends by itself when the lesson is opened or the
  question is answered.
- **Counters** in `learnloop teacher report`, from stored rows only, with the cases that cannot be attributed counted
  as such rather than guessed. **No migration, no tag, no config key, no kill switch.** The submission records that
  landed after LS6a are not read.
- **Four stages**: the read and the RPC fields; desktop; phone; counters. Five owner questions (§11), each with a
  default.

## 1. What exists today (read at `8b4c53140f`)

### 1.1 How a lesson display primes an answer

- Every accepted lesson turn, and from the open-lessons tag a check's grader feedback and a served quick question,
  writes `reveal_events` rows of source kind `tutor_answer` with basis `lesson:<lesson id>`, one per item on the
  lesson's topics, in the turn's own transaction (`teacher.service._record_reveals` through
  `source_retrieval.display_accounting.record_lesson_display`). These rows are **not** routine displays
  (`reveal_coverage.is_routine_display` requires source kind `answer_display`), so they never lapse with time: they
  count until the item's next attempt. I found no writer of reveal judgment inputs in the teacher package, so lesson
  displays are counted by their amounts, not by the Decider's verdicts (only tutor replies are judged:
  `attempts.reveal_verdict_job.DISPLAY_KIND = "tutor_answer"` on question events).
- **Submit's rule** (`serve_eligibility.submit_exposure`, pure): the item's rows after its last attempt (plus routine
  rows by coverage), minus the submission's own self-grade disclosure; the attempt is primed when their summed amount
  reaches `AUTO_PRIME_REVEAL_THRESHOLD` or an applied verdict gave the answer away. The door applies it in
  `attempts.attempts.auto_primed_draft` (which records the total on the draft as `auto_primed_reveal_total`, and only
  when the draft was not already primed by the learner) and again inside the application's transaction. The attempt's
  debug payload keeps `auto_primed_reveal_total`, `primed`, and where verdicts were in force `reveal_verdict_ids` and
  `reveal_primed_by` (`attempts.reveal_decisions.payload_reveal_facts`); the watermark of verdicts the attempt knew is
  in `reveal_watermarks` (`record_attempt_knowledge`). **The ids of the rows that were counted are not stored.**
- **The cold decision** (`serve_eligibility.decide`, pure): on a due cold follow-up, a primed draft is refused before
  grading (`_decide_submit`, reason `cold_check_primed`, `reveal_event_ids` = the counted rows, message
  `COLD_CHECK_REFUSAL` plus `_shown(...)`: *a cold retry must be unassisted and unprimed: its answer was shown (tutor
  answer at …)*); a serve withdraws a cold task on standing exposure (`_decide_cold_check`, `cold_check_answer_shown`,
  message *Practice: you've seen this answer, so this question no longer counts as a check.*) and makes a Check once
  practice (`_decide_check_once`, *Practice: you've seen this answer, so this one is practice, not your check on your
  own.*). A withdrawn repair cold retry records its outcome with `detail.stage`, `detail.reason`,
  `detail.reveal_event_ids` and the decision record (`diagnosis.remediation.withdraw_cold_measurement`); a withdrawn
  certification probe only expires and records no rows.
- **A generated delayed check** has its own rule (`attempts.delayed_check_exposure.topic_exposure`; its provenance
  twin `answer_provenance` returns the rows and other lessons' checks it counted): any row on the check's own item
  since its commitment; rows on the item or its topic summed against the threshold, **leaving out the committing
  lesson's own displays while it is open** (those are its screen's to judge); after the close, the reveal ledger's
  admissibility; and another lesson checking the topic (re-teaching). An answer that finds the check exposed is primed
  (`primed_if_exposed`) and the exposure is recorded with the attempt (`detail.at = "answer"`). The check can also end
  before any answer: the delayed checks' worker (`scheduling.lesson_delayed.record_exposures`, `detail.at =
  "worker"`), a door (`serve_refusal`, no `at`), the serving build (`scheduling.lesson_delayed_serve._publish`,
  `detail.at = "serve"`, with the reason `lesson_went_on_before_publication` when the lesson's latest turn is not the
  one its claim recorded in `served.detail.screened_at_turn`), and a screen at serve
  (`teacher.delayed_generated._screen_and_commit`: an `exposed` event whose reason is the failing gate and whose detail
  holds the screen's receipt, with a `lesson_delayed_screens` row naming the lesson turn it read). A screen at a
  lesson's close records `missing`, not `exposed`, and writes no screens row.

### 1.2 What "opened" can be read from

- `lesson_activity_intervals` (migration 247, `RECEIPT`, append-only): one row per (lesson, screen session, seq), with
  `started_at` and `ended_at` on the client's clock stored at millisecond precision in one text form
  (`teacher.episodes.record_intervals`), `foreground` (1: the window visible and focused with input at gaps shorter
  than the Reader's idle gap; 0: open but idle **or** hidden, which the column does not tell apart), and `received_at`.
  Indexed on (`lesson_id`, `started_at`).
- Written only by the desktop lesson screen (`screens/LessonView.tsx`, `createLessonActivity` in
  `screens/lessonActivity.ts`), and only for a lesson whose capabilities include `episodes`
  (`teacher.contracts.lesson_capabilities`; the screen's `view.activityLog`), which a lesson gets when it is opened
  with `[teacher] episode_log` on (the default). A finished lesson reopened is its review and records nothing. The
  screen sends its intervals before every lesson step, when the window hides or loses focus, and when the screen
  closes; a failed send is kept and sent with the next batch. The idle gap is `VISIT_IDLE_MS` (two minutes), reused.
- Lesson turns and reveal rows are stamped by `clock.utc_now_iso`, **truncated to the second**. The two stamp forms
  do not sort correctly as text: `…:05.300Z` sorts before `…:05Z`. `teacher.open_lessons.last_activity` truncates the
  interval ends to the second to compare them; that is fine for dating a receipt and wrong for this read (requirement
  3).

### 1.3 The surfaces today

- **Desktop Today**: `screens/today/ContinueLessonCard.tsx` lists `lesson.open_lessons`
  (`learnloop_sidecar/handlers/lesson.lesson_open_lessons`) as *Continue your lesson on X* with **Continue** and
  **Close it**. A lesson on a topic a begun check covers is protected (`_protected`, `curriculum.goal_lens.protect_lessons`:
  neutral title, `held`).
- **Practice screen**: `get_practice_item` (`handlers/practice.py`) returns, on a session serve, `intentCheck` (the
  banners of `intent/checks.py`, among them `PRACTICE_BANNER`, *Practice: you've seen this answer, so this one is
  practice, not your check on your own. Your check comes back later.*) and `eligibility` (the serve's decision with its
  message). The desktop shows the intent banner (`PracticeScreen.tsx`, `data-testid="intent-check-banner"`); the phone
  shows the banner and the eligibility message (`learnloop-mobile/src/practice/QuestionScreen.tsx`).
- **Feedback**: `feedback_bundle` (`handlers/serializers.py`) sends `primed`, `auto_primed` and
  `auto_primed_reveal_total`; the top lines come from `helpCountLines` in `app/helpReveals.ts`, shared by the desktop
  (`screens/feedback/FeedbackSurface.tsx`) and the phone (`learnloop-mobile/src/practice/FeedbackScreen.tsx`). An
  answer primed by a lesson row today reads *Counted as practice with help: the tutor had already shown part of this
  answer.* (`COUNTED_BY_WORDS_LINE`), which says "shown" and "tutor" of a lesson reply the learner may never have
  opened. 6.1.8 forbids exactly that.
- **Refusals**: a refusal after admission decided by a lesson display committed during grading already has its own
  words (`attempts.cold_outcomes.LATE_LESSON_REFUSAL`, chosen by `late_refusal_words`). A refusal **before** grading on
  lesson rows still carries `COLD_CHECK_REFUSAL` and `_shown(...)`: jargon, a timestamp, and "shown".
- **Phone Today**: `learnloop-mobile/src/today/OpenLessons.tsx` says *Your lesson on X is open · continue it on your
  desktop.*, or the neutral `HELD_LESSON_LINE` when held or while it is read again. The phone opens no lesson.
- **Copy rules**: `apps/learnloop-tauri/src/copy/denyList.ts` (a test renders every learner surface and fails on
  "primed", "cold check", "probe", "learning object" and the rest); copy modules in `src/copy/` that the phone reads
  through `@desktop`; server-made sentences for decisions (banners, refusals, eligibility messages) live beside their
  decisions in Python.

### 1.4 The teacher report, and the counters that were removed

`teacher/cold_report.report` (in `learnloop teacher report` through `teacher/report.lesson_report`) counts what the
stored admissions and dispositions say and, apart, refusals before grading on a row the refusal named. Its docstring
already says attribution to unopened replies "needs its own design". The two attribution counters built in the first
fix round (`git show b23e5fded0:src/learnloop/teacher/cold_report.py`) were removed in the second because they
overcount and miss cases. Reading that code against the review's five points:

1. **Any** counted lesson row of an unopened reply counted the attempt, even when the attempt was primed by help, or
   when the lesson rows alone were below the threshold and something else made it primed. A delayed check's priming
   was not followed (its rule reads the topic, not only the item).
2. A generated check's end was explained by today's reconstruction of the answer rule, not by the event that ended it:
   a screen's `exposed` (often before any `ready`, judging the lesson's own displays, which the answer rule leaves out)
   was attributed to rows the screen never read.
3. Interval ends were truncated to the second, so an interval ending in the reply's own second read as "not opened".
4. Every primed attempt called `serve_eligibility.gather`, and every check end a provenance read: cost grew with
   attempts times rows.
5. The report did not say what "not opened" can and cannot show.

### 1.5 The submission records (migration 285)

`evidence_submissions` (with `evidence_submission_help` and `evidence_submission_applications`) records what a
submission was when it became final: payload, help, measurement, the evidence order's maximum at capture
(`exposure_cutoff`, comparable with the new `evidence_seq` on `reveal_events`), the verdict watermark, anchors. Every
record is read `legacy`, and "nothing that decides reads a record" (`attempts/evidence_capture.py`). Capture is best
effort and skipped on a connection already in a transaction; since revision 9.2 no application links are written
until LS6b-2. §6.5 says whether this follow-up should read them (it should not).

## 2. Terms

- **Lesson display**: anything a lesson publishes for the learner to read: an accepted teacher turn, a check's grader
  feedback, a served quick question, a figure. Its reveal rows carry basis `lesson:<id>`.
- **Opened through (L, M)**: the latest instant up to M at which lesson L's screen was in the foreground with input
  (§3.1).
- **Not opened as of M**: a lesson display saved after opened-through (L, M), by the rule in §3.1.
- **New reply**: the learner-facing name for a lesson display not opened as of now. It claims only that the reply
  arrived after the learner last had the lesson in front of them, never whether they read it.
- **Judged lesson**: a lesson whose screen records intervals (§3.2). Every other lesson is **not judged**.
- **Decided by an unopened reply**: §4's rule.

## 3. The derived "not opened" read

### 3.1 Definition

For lesson L and instant M (both read as instants, never compared as text):

```
opened_through(L, M) = max over L's intervals with foreground = 1 and started_at <= M of min(ended_at, M)
                       (none when there is no such interval)
not_opened(display stamped s, L, M) = L is judged and s <= M and
                                      (opened_through(L, M) is none or opened_through(L, M) < s)
```

`s` is the display's stored stamp, a whole second, read as the start of that second. An interval ending anywhere in
`[s, s + 1 s)` therefore counts as opened, although the display's true commit may lie later in that second. This is
requirement 3, and it errs toward "opened": fewer prompts, fewer attributions. The intervals' own stamps keep their
milliseconds. `started_at <= M` keeps an interval that began after M from proving anything about M; `min(ended_at, M)`
keeps an interval still open at M from reaching past it.

Why foreground only: an interval with `foreground = 0` is either hidden or idle, and the column cannot say which; only
foreground shows the lesson was in front of the learner. A learner who waits without touching anything for more than
the idle gap and then reads without input still ends up "opened" in the common case, because the click or key that
takes them off the lesson screen is input and closes a short foreground interval after the reply. Leaving by hiding
the window (another application) is not input; returning to the window with the lesson screen still mounted is.

### 3.2 Which lessons are judged

A lesson is **judged** when its capabilities include `episodes` (the predicate the screen and `record_intervals`
already use, `lesson_capabilities`), so its screen writes intervals. A lesson opened with the episode log off, or
before it existed, writes none; its displays are never "not opened". The read says *not judged*, the surfaces show
nothing for it, and the counters list its cases apart. Turning `episode_log` off silences the prompt and the lines
for lessons opened afterwards: that is not a kill switch added here, it is the absence of the data the read needs.

### 3.3 Desktop and phone

Only the desktop lesson screen (`LessonView`, in the lesson place and in desk windows) can open a lesson: a desk
window that is not the active one is not in the foreground. The phone serves no lesson and writes no interval; the
phone's Today line naming a lesson is not an opening. The TUI and the CLI have no lesson screen. A lesson display
saved while the learner was on the phone is therefore not opened until they open the lesson on the desktop.

### 3.4 Where it is computed

One new top-level module, `learnloop/lesson_replies.py`, importing only `clock`:

- `opened_through(intervals, at)` and `not_opened(stamp, opened, at)`: pure functions over plain rows, holding the
  whole definition above (stamp normalisation included).
- `opening(connection, lesson_ids, at) -> {lesson_id: Opening(judged, opened_through)}`: the one reader. Per lesson:
  the capability (read from the lesson row as `lesson_capabilities` reads it), and
  `SELECT started_at, ended_at FROM lesson_activity_intervals WHERE lesson_id = ? AND foreground = 1` filtered and
  folded in Python by the pure functions.
- `new_reply(connection, lesson_id, at) -> bool | None`: Today's question. The lesson's latest display (the latest
  lesson turn whose action is in `DISPLAY_ACTIONS`, a constant beside the read) is not opened as of `at`; None when
  not judged. `DISPLAY_ACTIONS` is filled at step 0 from every lesson-turn writer that publishes text to the learner
  (`teacher_turn`, `pose_check`, `pose_prediction`, a check's result, a figure, a served quick question, and whatever
  else the census finds), with a static test that fails on a new turn action left unclassified.

The capability predicate must be importable from here and from `teacher.contracts`. I did not check whether importing
`teacher.contracts` from a top-level module creates a cycle; if it does, the predicate moves into the new module and
`teacher.contracts.lesson_capabilities` calls it (one policy, one place).

### 3.5 Cost per call

- `opening` for one lesson: one indexed range read of that lesson's foreground intervals (the index leads with
  `lesson_id`), linear in that lesson's interval count (a few per minute of screen time), folded in Python. No scan of
  other lessons.
- `new_reply`: the same, plus one read of the lesson's turns from the end through the `(lesson_id, seq)` unique index
  until the first display action (normally the last turn or the one before).
- Today: one `new_reply` per open lesson (usually one or two). A practice serve: `opening` only for lessons that have
  a lesson row in the item's current window (usually none, at most one or two). The batch form for the report is in
  §6.3 (4).

### 3.6 What it cannot show (said wherever it is used)

It shows the lesson screen was in the foreground with input after the reply was saved, not that the reply was read.
It misses: a reply read before the application was killed without the screen's last interval being sent; a reply read
only in a finished lesson's review (reviews record nothing); a reply read in a window the learner never touched. It
can say "opened" for a reply the learner scrolled past. An interval still buffered in the screen is not yet stored:
the screen sends it when it closes or loses focus, before Today's read in the normal order of requests (§12 lists this
as not verified).

## 4. Attribution: "decided by an unopened reply"

One module, `learnloop/attempts/lesson_priming.py` (inside the attempts package, which may import
`serve_eligibility`, `delayed_check_exposure` and the new read), used by every surface and both counters.

### 4.1 Submit's rule

```
decided_by(inputs, unopened_ids) = primed(inputs) and not primed(inputs without the rows in unopened_ids)
primed(inputs) = serve_eligibility.submit_exposure(inputs).primed_by_ledger
```

`unopened_ids` are the ids of rows with basis `lesson:<L>`, L judged, not opened as of the moment in question. The
restriction drops exactly those ledger rows; lesson rows have no verdict stand-ins today, and if a later change adds
verdicts on lesson displays, a stand-in whose display is an unopened row is dropped with it. The core is pure
(`submit_exposure` is), so it is tested on hand-built inputs.

**A priming the learner chose is never a lesson's** (requirement 1): when the draft was primed before the ledger was
read (the source-review retry; `auto_primed_draft` then records no total), when hints were used, when the attempt type
is `hinted_attempt`, or when worked help was taken, the answer would count as practice anyway, and nothing is
attributed. A lesson row below the threshold that did not tip the total is not decisive by construction.

### 4.2 A generated delayed check's rule

`answer_provenance` gains one optional argument, `excluding` (row ids and other lessons' check ids), applied inside
each of its three reads' own rules (the item read, the topic read during the lesson, the admissibility read after the
close) and to the re-teaching checks. Its default is empty, so no decision changes. Then

```
delayed_decided_by(item, at, unopened) = provenance(at).why is set and provenance(at, excluding=unopened).why is None
```

where `unopened` adds to the unopened lesson rows the other lessons' checks (`lesson_checks` rows) saved after their
own lesson's opened-through. The committing lesson's own displays never appear, because the rule leaves them out
while the lesson is open (requirement 1's "learning-object-wide exposure", and the exemption requirement 2 names). For
a terminal exposure already recorded, `answer_provenance` reads the rows as the rule read them at the event's instant
(requirement 1's "terminal provenance").

**An attempt primed by both routes** (its draft auto-primed by the ledger and its delayed check exposed) is attributed
only when each route is decided by the unopened reply.

### 4.3 Prospective and retrospective

- **Prospective** (the practice line, the refusal words): the inputs are live (`submit_eligibility_inputs` at now for
  the served item, with the session's draft; at the door, the refusal's own inputs) and M is now.
- **Retrospective** (the feedback line, counter A): M is the attempt's `created_at`, an upper bound of the door's
  instant, which errs toward "opened". The counted rows are rebuilt as §4.4 says.

The feedback line and counter A call the same function on the same rows, so they cannot disagree about one attempt.
The prospective line can differ from the later feedback: a reply opened between the serve and the submit, or rows
that arrived during grading.

### 4.4 Rebuilding an attempt's counted rows, and checking the rebuild

The attempt does not store which rows its priming counted (§1.1), and the door's instant is not stored either. The
rebuild uses only stored rows and checks itself against the stored result:

1. The item's rows in submit's window for that attempt: after the item's previous attempt (the indexed
   `(practice_item_id, created_at)` read, ties broken by `rowid` as the removed code did), routine rows by coverage at
   the attempt, the attempt's own disclosure exempt (`attributable_disclosure_ids` with the attempt's submission id and
   trace), verdicts limited to the attempt's recorded watermark.
2. In commit order: `evidence_seq` where present (it follows commit order across processes), else the stamp, then the
   row id. Rows committed by the door's instant are a prefix of that order: rows only join the window as time passes
   (a routine row dropping out of coverage within the seconds of one grading is the one exception, and it makes the
   check below fail rather than mislead).
3. **The check**: the prefix whose `math.fsum` total equals the stored `auto_primed_reveal_total` exactly (fsum is
   correctly rounded, so the same amounts give the same float in any order) and whose applied verdicts equal the stored
   `reveal_verdict_ids`. If no prefix matches, or two matching prefixes disagree about the attribution, the attempt is
   **not attributed** and is counted as "could not be rebuilt". Nothing is approximated.

When LS6b-2 makes the submission record authoritative (decisions read its window under `submit_order`), an attempt
decided under it has an exact window (rows at or below its record's cutoff, found through its application link), and
the rebuild can read that instead for those attempts; at that point the record is no longer shadow, by LS6b-2's own
change, not this one's.

## 5. Surfaces

All learner-facing words below are proposals; §11 Q1 asks the owner about them as one set. The vocabulary is one
phrase, **a new reply**, used everywhere, and the verb the spec chose, **covered**. Nothing says "shown", "seen",
"read" or "opened" about the learner.

### 5.1 Desktop Today

`lesson.open_lessons` gains `new_reply` (true, false, or null when not judged; always false for a held lesson). The
card's row for that lesson becomes:

> Your lesson on **X** has a new reply   [Read it]  [Close it]

**Read it** is today's **Continue** (`onStartLesson({kind: "resume", lessonId})`) under a truer name. Without a new
reply the row stays *Continue your lesson on X* with **Continue**. It appears whenever a judged lesson's latest display
is not opened, whatever practice comes next (§11 Q4), because the card is already there: this changes its words and
adds nothing. It goes away as soon as the lesson is opened (its interval is stored), with no dismissal to store. LS8's
"a finished reply is waiting" line on Today is this line.

**Never:** for a held lesson (the goal lens protects a begun check on its topic: inviting the learner to read a reply
on that topic mid-check would turn the check into practice by our own prompt, the one thing the prompt must not do);
for a lesson not judged.

### 5.2 Desktop practice screen

`get_practice_item` gains, on a session serve only, `lessonReply`: `{lessonId, title}` (title null when held) when
the served item's next answer would be **decided by an unopened reply** (§4.1 prospectively; §4.2 when the item is a
ready generated check), else null. Then exactly one line, in this order of precedence:

1. The item is a Check once that serves as practice because of that reply (the place `PRACTICE_BANNER` is used): the
   server rewords the banner's cause and keeps its consequence:
   > Practice: a new reply in your lesson covers this, so this one is practice, not your check on your own. Your check
   > comes back later.   [Read it first]
2. The item is a cold follow-up served as ordinary practice because of it (`cold_check_answer_shown`): the server
   rewords the eligibility message:
   > Practice: a new reply in your lesson covers this, so this question no longer counts as a check.   [Read it first]

   The desktop does not show the eligibility message today (the phone does), so on the desktop this case shows line 3.
3. Otherwise, a quiet line above the question (the hint-banner style, not amber):
   > A new reply in your lesson on **X** covers this, so this answer will count as practice.   [Read it first]

**Read it first** opens the lesson (an `onOpenLesson(lessonId)` prop from the app shell). The question stays in
progress (the session checkpoint and Today's "question in progress" resume; I did not verify every exit keeps it, see
§12). Opening the lesson adds no exposure: a redisplay accounts nothing (6.1.2), so reading first cannot turn anything
into practice that was not already practice.

There is no **Practise anyway**: answering the question is that choice. When more than one lesson's unopened rows
are in the window, the line names the lesson with the latest decisive row and **Read it first** opens it. When the
lesson is held, the line names no lesson and has no button: *A new reply in your lesson covers this, so this answer
will count as practice.*

**Never:** on an item whose answer would still count on its own (the line is shown only when the reply has already
decided the item is practice, so it cannot by itself turn a check into practice); in an exam sitting, a diagnostic
short check, teach-back, placement, a lesson's own check, the inline check, pads or the workbench (this follow-up adds
the line only to the practice screen); for a lesson not judged.

### 5.3 A refusal before grading on an unopened reply (decided here; §11 Q5)

When a cold check's answer is refused before grading and the refusal is decided by an unopened reply (§4.1 on the
refusal's own inputs, at the door), the refusal's words become:

> A new reply in your lesson covered this answer, so it can't count as your check on your own.

in place of *a cold retry must be unassisted and unprimed: its answer was shown (tutor answer at …)*. Words only: the
decision, its record and the admission are unchanged (`EligibilityDecision.record` holds no message). The choice sits
where LS6a chose the late refusal's words (`cold_outcomes`), and a resend refused at its door keeps the door's
ordinary words, as LS6a decided for the late refusal. This is the path an unopened reply most often meets a check on:
a check served before the reply, answered after it (the phone while the desktop's lesson step runs today; any surface
once LS7 lands). The text stays in the answer field, as for any refusal (LS6a's step-0 table). I did not check what
the learner can do next after this refusal; that is pre-existing and not changed here.

### 5.4 Feedback (desktop and phone)

`feedback_bundle` gains `lesson_reply_primed` (bool), §4's retrospective rule for this attempt. `helpCountLines` puts,
in place of `COUNTED_BY_WORDS_LINE` or `COUNTED_BY_CHECK_LINE`:

> A new reply in your lesson covered this answer, so it counts as practice.

The desktop and the phone get it from the shared module. The line appears only when the reply decided the priming
(§4.1); an answer that is practice for another reason keeps today's line. The `AutoPrimedNote` of the older
`FeedbackScreen.tsx` takes the same condition and words wherever it still renders. A late interval can change the
answer on a later reload (an interval ending before the attempt but stored after it); the first render is what the
learner normally sees.

### 5.5 Phone

- **Today** (`OpenLessons.tsx`): the phone's `lesson.open_lessons` gains `newReply` (false when held, as the title is
  null then). The line becomes
  > Your lesson on **X** has a new reply · read it on your desktop.
  No button: the phone opens no lesson. Held or being read again: the neutral line, as today.
- **Question screen** (`QuestionScreen.tsx`, §11 Q3): the same reworded banner or eligibility message as 5.2 (they are
  server sentences, so the phone gets them anyway), and otherwise the line
  > A new reply in your lesson covers this, so this answer will count as practice.
  without a lesson name and without a button.
- **Feedback**: 5.4.

### 5.6 Where nothing appears

| Case | Why |
|---|---|
| Lesson not judged | Nothing can be known; a guess would nag or mislead |
| Lesson held by the goal lens | A prompt could turn a begun check into practice |
| Item still counts on its own | Only a reply that already decided the item may be mentioned |
| Exam, diagnostic short check, teach-back, placement, lesson's own check, inline check, pads, workbench | Not practice entry points; out of this follow-up |
| After the item's next attempt | The window starts again; the reply no longer counts against it |
| After the lesson is opened | Opened through moves past the reply |
| Priming the learner chose (help, hints, source review) | Not the lesson's doing |

### 5.7 Copy placement and lints

- Server sentences (the reworded `PRACTICE_BANNER` and eligibility messages, the refusal words) live in Python beside
  their originals: `intent/checks.py` gains `LESSON_PRACTICE_BANNER`; the eligibility message is reworded in the shell
  that builds `eligibility_dto` (the pure `decide` keeps its words); the refusal words sit beside
  `LATE_LESSON_REFUSAL`.
- Client lines live in a new copy module, `apps/learnloop-tauri/src/copy/lessonReplies.ts` (Today's row, the practice
  line, its button labels, the phone's Today line), read by the phone through `@desktop`; the feedback line goes into
  `app/helpReveals.ts` beside the lines it replaces.
- Every string passes `findJargon` (no "primed", "cold check", "probe", "learning object"); the surfaces' existing
  deny-list renders are extended to the new states.

## 6. The counters

A new module, `teacher/lesson_reply_report.py`, read-only, wired into `teacher/report.lesson_report` beside
`cold_submissions` (so `learnloop teacher report` shows it). `cold_report.py` keeps its own scope.

### 6.1 Counter A: attempts primed by a lesson reply the learner had not opened

Per month of the attempt's `created_at`. Population: attempts a live door wrote (`evidence_origin` names a learner,
not a simulator or an import; the exact values are read at step 0 from the census of LS6a's doors), `primed = 1`, not
exam attempts. For each:

- **Excluded as chosen help** (requirement 1): primed by the learner (no `auto_primed_reveal_total` and no delayed
  exposure with this attempt), hints used, `hinted_attempt`, or worked help.
- **Ledger route**: counted rows rebuilt and checked (§4.4); unopened = lesson rows not opened as of `created_at`;
  decided by them (§4.1).
- **Delayed route**: the item's generated check has an `exposed` event with `detail.attempt_id` = this attempt
  (`at = "answer"`), or an earlier `exposed` event (terminal) and no answer before this attempt; decided by unopened
  rows or checks (§4.2), unopened as of `created_at`.
- **Counted** when every route that primed it is decided by unopened replies; the report names the lessons.

Beside it, so the figure can be read: primed attempts with any lesson row among their counted rows; attempts that
could not be rebuilt; attempts whose deciding lesson rows belong to lessons not judged.

### 6.2 Counter B: cold or generated checks ended on such a row before any attempt

Per month of the end event. "Before any attempt" means no attempt on the check's item between the check's start (the
task's creation; the generated check's `ready`) and its end; a generated check ended before `ready` has no item to
attempt. Unopened is judged as of the end event. By end event:

| End event (stored) | Its cause, from stored rows | Attributed when |
|---|---|---|
| Repair cold retry withdrawn: outcome `withdrawn…` with `detail.stage = "serve"`, `detail.reason = cold_check_answer_shown` | `detail.reveal_event_ids` (the decision's counted rows) | `submit_exposure` over those rows without the unopened ones is no longer standing exposure (primed and never lapsing) |
| Generated check `exposed` by the worker, a door or the serving build with reason `answer_shown_since` or `retaught_since` | `answer_provenance` at the event (its rows and re-teaching checks) | §4.2's restriction removes the reason |
| Generated check `exposed` with reason `lesson_went_on_before_publication` | the lesson's display turns after `served.detail.screened_at_turn`, up to the event | at least one exists and every one is not opened at the event (the step-0 census confirms that the non-display turns between them belong to those same steps; where one need not, that case is not attributed) |
| Generated check `exposed` by a screen at serve (`detail.screen` present) | the lesson turns the failing screen read beyond its latest earlier **passing** screen of the same `SCREEN_VERSION` (`lesson_delayed_screens`) | a passing screen exists at a turn at or after the last turn opened at the event: the screen's gates only grow stricter as the lesson shows more (word-pair overlap, lineage, the lesson's checks, the answer judge and the shared-object test are each monotone in the displayed text), so content through the passing turn passes and the failure comes from later, unopened turns |
| Generated check `exposed` at an answer | an attempt existed | never (it is counter A's) |

### 6.3 The review's five requirements

1. **Attribute only where the counted rows support it.** §4.1's restriction on the rows the rule counted; chosen help
   excluded; the delayed check's topic-wide rows and terminal provenance through `answer_provenance` and its new
   `excluding`; both routes required when both primed. The rebuild is checked against the stored total and verdicts
   (§4.4) and refuses rather than approximates.
2. **Explain a generated check's end by the event that ended it.** §6.2's table: each event kind by its own stored
   cause; a screen's exposure by the screens it recorded, never by the answer rule; the committing lesson's own
   displays reach counter B only through its screens, as the answer rule leaves them out; "before any attempt" applied
   to generated checks.
3. **Compare intervals at their own precision.** §3.1: instants, milliseconds kept, a tie in the display's second
   counts as opened, no text comparison between the two stamp forms. A test pins an interval ending 300 ms into the
   reply's second as opened, and one ending 1 ms before it as not.
4. **Bounded cost.** One pass per report: candidate attempts in one ordered query (`primed = 1` in the window, through
   the `created_at` index); their items' rows read once per item in chunks (`practice_item_id IN (…)`, through
   `(practice_item_id, created_at)`); each item's attempts walked in order so the previous attempt is the one before
   (no per-attempt lookup); intervals read once per lesson that appears among candidate rows and folded into a sorted
   array with a running maximum, so `opened_through` is a binary search; lesson turns and screens read once per lesson;
   delayed events once per item through `lesson_delayed_checks_item`. An item whose rows hold no `lesson:` basis is
   dropped as soon as its rows are read, before any interval or rebuild work (filtering by basis in SQL would scan
   `reveal_events`, which has no index on it). **Scaling check**: a test counts the statements the report executes
   (`set_trace_callback`) on fixtures of 10 and 200 attempts over the same items and lessons and asserts the count
   depends on the number of items and lessons, not attempts. No time threshold.
5. **The proxy's limits in the report's words** (§6.6).

### 6.4 What cannot be attributed, and the smallest stored fact that would fix it

| Case | Why not | Smallest stored fact | Carried by the submission records? |
|---|---|---|---|
| Certification probe withdrawn for exposure | its withdrawal only expires the task: no reason, no rows | the withdrawal's reason and counted row ids with the expiry (as a cold retry's outcome already stores them) | No: they record submissions, not withdrawals |
| Generated check `missing` from the screen at a lesson's close | no screens row at close, so no turn to compare | the close's screen recorded with the turn it read, as the screen at serve is | No |
| Generated check ended by its first screen (no earlier passing screen) | the failing content may include opened turns | a screen per display turn (costly; not proposed) | No |
| Attempt whose rebuild does not match its stored total | the counted rows are not stored | the counted row ids on the attempt's debug payload | Partly: a practice door's record has `exposure_cutoff` (rows at or below it were counted at the door), but capture is best effort, priming at application is after the cutoff, and no link to the attempt exists until LS6b-2 |
| Reply read only in a finished lesson's review | reviews record no interval | a review's foreground intervals (changes the episode log's minutes, so not proposed) | No |
| Vault-picked delayed checks and Check once | no stored end event: a Check once that serves as practice is not lost, it comes back | none needed | n/a |

The report counts each case it can identify ("could not be rebuilt", "first screen failed", "not judged") rather than
folding it into either side. Certification probes ended by exposure cannot even be told apart from other expiries,
so the report says they are not counted. None of these stored facts is proposed now.

### 6.5 The submission records: not read

Reading `evidence_submissions` from a report decides nothing, so in the narrow sense the records would stay shadow.
But it would make a landed counter's correctness depend on a record whose contract is still being changed for LS6b-2,
whose capture is best effort (a missing record would quietly drop an attempt from the figure), and which before LS6b-2
holds the door's cutoff, not the application's. The rebuild of §4.4 is exact where it matches and says so where it
does not, so it is the better choice now. After LS6b-2 the records are authoritative for `submit_order` attempts and
the counter may read them there.

### 6.6 The report's words

One line per month, then the limits once:

> lesson replies not opened, 2027-01: 3 attempts counted as practice because of a lesson reply not opened before them
> (lessons: …); 1 check ended by such a reply before it was answered (1 cold retry, 0 generated); not attributed: 2
> primed attempts whose counted rows could not be rebuilt, 0 on lessons whose opening is not recorded, 1 generated check
> whose first screen failed.
>
> "Not opened" means the lesson screen was not in the foreground, with input, after the reply was saved. It does not
> show whether the reply was read: a reply read in a finished lesson's review, or just before LearnLoop was closed,
> counts as not opened, and one scrolled past counts as opened. Lessons opened while the episode log was off are not
> judged. Checks on your own the quick-question lane withdraws record no rows and are not counted. No acceptable rate
> has been set.

(The month and numbers above are an illustration, not data.)

## 7. Persisted changes: none

No migration, no new table or column, no algorithm tag, no config key, no kill switch. The read and the attribution
read existing rows; the new fields are response fields; the reworded sentences change no decision (the decision record
carries no message), no admission and no disposition. `answer_provenance`'s new argument defaults to empty and leaves
every existing caller's result byte for byte unchanged (a test pins it, with `tests/test_reveal_read_identity.py`'s
style). No identity pin should move; `tests/test_identity_pins.py` is in each stage's run. The phone's contract
(`apps/learnloop-mobile/contract`) gains two optional fields; `tests/cli_surface.json` is untouched (no CLI parameter
changes).

## 8. The project's constraints, checked

- **No hand-set constants.** None added: the threshold, the idle gap and the routine coverage are existing ones; no
  "recent" window, no nag count. Lines end by stored facts (an opening, an attempt).
- **No kill switch.** None. The episode log's existing switch silences the read only because it removes the data.
- **Proportionate protection, and no starving of checks.** No line blocks anything; nothing is a dialog. The practice
  line appears only where the reply has already decided the item; the Today label is never shown for a held lesson;
  reading first adds no exposure. So no surface here can turn a still-cold check into practice.
- **No nagging, no skip buttons, no clutter.** Today changes the words of a row that is already there; the practice
  line is one line, only on the decided item, gone after one answer; no "Practise anyway", no dismissal.
- **Comments** in the build explain why and carry no stage ids; no test file is named for a stage or a fix round.

## 9. Build plan

Each stage: its affected tests (`scripts/affected_tests.py`), `ruff check`, `lint-imports --no-cache`, identity
pins, inside a memory-capped scope. Test names are by behaviour; files are named for their subject.

### Stage 1: the read, the attribution and the RPC fields (backend)

Step 0, recorded in the stage record: the census of lesson-turn actions that publish to the learner
(`DISPLAY_ACTIONS`); the `evidence_origin` values live doors write; whether non-display turns are always written in
the same step as a display (for §6.2's third row); whether `teacher.contracts` can be imported by the new module.

Build: `learnloop/lesson_replies.py`; `learnloop/attempts/lesson_priming.py` (`decided_by`, `delayed_decided_by`, the
rebuild of §4.4 with a batch context shared by one attempt and the report); `answer_provenance(excluding=…)`;
`lesson.open_lessons.new_reply` (desktop and phone shapes); `get_practice_item.lessonReply` and the reworded banner
and eligibility message; `feedback_bundle.lesson_reply_primed`; the refusal words at the door.

Tests (`tests/test_lesson_replies.py`, `tests/test_lesson_reply_priming.py`, and the sidecar's):
- `test_an_interval_ending_inside_the_replys_second_counts_as_opened`
- `test_an_interval_ending_just_before_the_replys_second_does_not`
- `test_an_idle_or_hidden_interval_never_opens_a_lesson`
- `test_an_interval_that_starts_after_the_moment_proves_nothing_about_it`
- `test_a_lesson_without_the_episode_capability_is_not_judged`
- `test_stamps_are_compared_as_instants_not_as_text`
- `test_a_reply_saved_after_the_last_foreground_interval_is_a_new_reply_and_opening_the_lesson_ends_it`
- `test_a_held_lesson_never_reports_a_new_reply_to_the_desktop_or_the_phone`
- `test_priming_that_unopened_rows_alone_tipped_is_decided_by_them`
- `test_priming_that_holds_without_the_unopened_rows_is_not_decided_by_them`
- `test_a_draft_primed_by_the_learner_or_by_help_is_never_a_lessons`
- `test_a_delayed_checks_exposure_by_an_unopened_reply_on_its_topic_is_decided_by_it`
- `test_the_committing_lessons_own_displays_never_decide_its_check_while_it_is_open`
- `test_an_attempt_primed_by_both_routes_needs_both_decided`
- `test_answer_provenance_without_exclusions_is_unchanged_for_every_existing_caller`
- `test_the_rebuild_matches_the_stored_total_and_verdicts_or_refuses`
- `test_rows_committed_during_grading_are_found_by_the_prefix_the_stored_total_names`
- `test_the_practice_serve_names_the_lesson_only_when_its_reply_decides_the_item`
- `test_a_still_cold_item_gets_no_lesson_line`
- `test_the_check_once_banner_and_the_withdrawal_message_name_the_lesson_reply_not_seeing`
- `test_a_refusal_before_grading_on_an_unopened_reply_says_so_and_its_decision_record_is_unchanged`
- `test_a_resend_refused_at_its_door_keeps_the_doors_words`
- `test_feedback_says_a_new_reply_covered_the_answer_only_when_it_decided_the_priming`

Reviewers attack: the precision rule and the text comparison trap; the restriction against the real rules (routine
coverage, verdict stand-ins, the delayed rule's three reads and re-teaching); the rebuild's prefix (could a wrong
prefix match the total?); the held protection on both shapes; that no decision, admission or disposition changed
(compare with `origin/main` on the LS6a measurement suite); import cycles.

### Stage 2: desktop

`ContinueLessonCard` (the row, **Read it**); `PracticeScreen` (the line, **Read it first**, `onOpenLesson` wiring
through the app shell); `helpCountLines` and the older `AutoPrimedNote`; `copy/lessonReplies.ts`; deny-list renders.

Tests (vitest): `ContinueLessonCard.newReply.test.tsx`: *a new reply turns Continue into Read it*, *a held lesson
keeps Continue and names nothing*, *no new reply keeps today's row*; `PracticeScreen.lessonReply.test.tsx`: *the line
shows with Read it first only when the serve says the reply decided the item*, *Read it first opens the lesson and the
question stays in progress*, *a held lesson's line names no lesson and has no button*, *the line never shows in an exam
sitting or a short check*; `helpReveals.lessonReply.test.ts`: *the lesson line replaces the tutor line only when the
reply decided it*; the deny-list render for each new state. Also: *the lesson screen sends its last interval before
Today reads the open lessons* (a frontend ordering test).

Reviewers attack: the words on every state; whether anything nags; focus and keyboard reach of the new buttons;
whether leaving practice for the lesson records a skip or loses the draft.

### Stage 3: phone

`OpenLessons.tsx` (the new-reply line, held unchanged); `QuestionScreen.tsx` (the line, if §11 Q3 is yes; the server
sentences arrive anyway); the feedback line through the shared module; the phone contract.

Tests: `OpenLessons.newReply.test.tsx`: *a new reply says read it on your desktop*, *held or being read again keeps
the neutral line*; `Question.lessonReply.test.tsx`: *the line shows without a name or button*; the phone host's
open-lessons shape test: *the phone never receives a new-reply flag for a held lesson*.

Reviewers attack: the held protection over the phone's cached read (a reply flag shown from a stale read while a
check has begun since: the read is invalidated with the queue, as the title already is).

### Stage 4: the counters

`teacher/lesson_reply_report.py`, its lines in `learnloop teacher report`.

Tests (`tests/test_lesson_reply_report.py`): *an attempt primed only because of an unopened reply is counted and names
its lesson*; *one primed by another display, by help, or below the threshold on lesson rows is not*; *an interval
ending in the reply's second makes it not counted*; *a delayed check primed through its topic by an unopened reply is
counted*; *a cold retry withdrawn on an unopened reply before any attempt is counted, and one attempted first is not*;
*a generated check ended by the worker on an unopened reply is counted*; *one ended by a screen after an earlier pass at
a turn the learner had opened is counted, and one whose first screen failed is listed as not attributable*; *one ended
because the lesson went on after its claim, with every later display unopened, is counted*; *an attempt whose rebuild
does not match is listed, not counted*; *a lesson not judged is listed apart*; *the statement count grows with items
and lessons, not attempts*; *the report's words state the proxy's limits*.

Reviewers attack: each row of §6.2 against its writer; the monotonicity argument for the screen (a property test
that adds displayed text never turns a failing screen into a pass); the "before any attempt" boundaries; the cost
test's fixture.

## 10. Decisions I made (not owner questions)

1. "Opened" is the desktop lesson screen's foreground intervals only; idle and hidden do not count; the phone never
   opens a lesson.
2. Ties within the display's second count as opened (the review's requirement), and every stamp is compared as an
   instant.
3. A lesson without recorded intervals is not judged: no prompt, no line, listed apart in the counters.
4. Attribution is "decided by": the rule re-run without the unopened rows must change its outcome. Chosen help is
   never a lesson's. Both routes must be decided when both primed.
5. The counted rows are rebuilt from stored rows and checked against the stored total and verdicts; a mismatch is
   reported, never guessed.
6. The submission records are not read (§6.5).
7. No persisted change, no dismissal state: lines end by stored facts.
8. Never shown for a held lesson; the practice line only on items already decided; not on exams, short checks,
   teach-back, placement, a lesson's own check, the inline check, pads or the workbench.
9. One line, never a dialog; no **Practise anyway**.
10. Several lessons in one window: name the one with the latest decisive row.
11. Server sentences in Python beside their originals; client lines in one new copy module the phone shares.
12. The counters get their own report module; `cold_report.py` keeps its scope.

## 11. Open questions for the owner

Each question can be answered without reading the spec. "A new reply" means: the teacher answered in a lesson after
the last time you had that lesson on screen.

**Q1. The words.** The proposed set is:
- Today, desktop: *Your lesson on X has a new reply* with **Read it** (instead of **Continue**).
- Today, phone: *Your lesson on X has a new reply · read it on your desktop.*
- Practice: *A new reply in your lesson on X covers this, so this answer will count as practice.* with **Read it
  first**; and the existing *Practice: you've seen this answer, …* banners say *a new reply in your lesson covers
  this* instead of *you've seen this answer*.
- Feedback: *A new reply in your lesson covered this answer, so it counts as practice.*
- A refused check: *A new reply in your lesson covered this answer, so it can't count as your check on your own.*

**Default: this set.** The spec's draft was *The teacher replied in your lesson on X. Read it first?* (Today) and
*Your lesson's last reply covered this answer, so it counts as practice* (feedback). Cost of the spec's words: "last
reply" is wrong when two replies arrived unopened and the earlier one covered the answer, and "Read it first?" asks a
question on a screen where the learner may not be about to practise. Cost of the proposed words: "new reply" is a new
phrase the app has not used before.

**Q2. The form of the practice prompt.** (a) One line on the question with **Read it first** (default); (b) a step
between pressing Start and seeing the question, with **Read it** and **Practise anyway** (the spec's draft). Cost of
(a): a learner who does not notice the line answers as practice anyway, and feedback tells them afterwards. Cost of
(b): an extra screen and a skip-style button every time it applies, and it shows before the learner knows which
question it is about.

**Q3. The phone's question screen.** (a) Show the one line, without a lesson name or a button, since the phone cannot
open lessons (default); (b) show nothing before the answer, only the feedback line after. Cost of (a): one more line
on a small screen that the learner cannot act on except by stopping. Cost of (b): the learner on the phone learns only
after answering that it counted as practice.

**Q4. When Today says "new reply".** (a) Whenever a lesson has a reply you have not had on screen (default); (b) only
when that reply would make something in today's practice count as practice. Cost of (a): the label also appears when
the reply touches nothing you are about to practise. Cost of (b): one extra read per question in today's queue on every
Today load, and a label that appears and disappears for reasons the learner cannot see. (a) is also the line LS8 needs
for a reply that finished while you were elsewhere.

**Q5. The refusal words.** When a check on your own is refused before grading because of a new reply, (a) say *A new
reply in your lesson covered this answer, so it can't count as your check on your own.* (default); (b) keep today's
words, *a cold retry must be unassisted and unprimed: its answer was shown (tutor answer at …)*, and leave this to a
later copy pass. Cost of (a): one more sentence to maintain beside the late refusal's. Cost of (b): the learner is told
an answer was shown that they never saw, in words the app's own jargon list forbids.

## 12. Not verified

- That the sidecar answers the lesson screen's last interval before Today's open-lessons read in every navigation
  (requests are serial on the desktop today; LS7 may change the path). Stage 2's ordering test is the check.
- That importing the capability predicate from a top-level module creates no cycle (§3.4).
- The full list of lesson-turn actions that publish to the learner, and whether non-display turns are always written
  in the same step as a display (step 0).
- The exact column or row where worked help taken on an attempt is stored (I relied on the eligibility inputs'
  `worked_help_taken` and the server hint fold; step 0 names the stored fact the report reads).
- The `evidence_origin` values written by live doors.
- That every way out of the practice screen keeps the question in progress, and that leaving for the lesson records
  no skip.
- What the learner can do after a refusal before grading (pre-existing; §5.3).
- Whether the TUI shows the reworded server banners (it reads the same `intent/checks.py` views; not checked).
- The screen's monotonicity is argued from reading `teacher.delayed_generated.screen` at this tip; Stage 4's property
  test is the proof, and a future gate that is not monotone would make §6.2's fourth row unsound.
- Nothing was run: no test, no sidecar, no frontend.
