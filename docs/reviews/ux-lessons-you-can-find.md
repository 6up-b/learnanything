# UX stage: Lessons you can find, with the Teacher screens remade

The row "Lessons you can find, with the Teacher screens remade" of the UX stages (`refactor-status.md`), built from
[`spec_lessons_you_can_find_v1.md`](../specs/spec_lessons_you_can_find_v1.md) and its mockup
[`docs/ux/lessons-you-can-find.html`](../ux/lessons-you-can-find.html), after the owner's answers of 2026-12-06 (Q1 to
Q5 answered, Q6 left to the router; the answers are in the spec's §7).

Branch `ux/lessons-you-can-find`, cut from main `cf8a42b4a1` (head tag `mvp-0.85`, migration head 280). No algorithm
tag and no migration: nothing stored is read differently (below).

## Commits, per stage

| Stage | Commit | What |
|---|---|---|
| L0 | `a0f12861b7` | The offer's headline, one reason line from the stored reason, *why? ▸*, *Not right now* (card, block, page) |
| B1 | `33ca0d87d9` | `lesson.list` and `lesson.open_lessons` say each lesson's last use, its step and a finished lesson's later checks |
| L1 | `3320c66688` | The Lessons tab (fifth place, Alt+5) and Today's *· step k of n* |
| L2a | `d0f0793f9d` | *Teach me this ▸* on feedback after a miss (direct open); the stuck banner's words |
| B3, B4 | `9c5085794c`, `620b14ee9b` | The options and the choice on the answer's own topic; a lesson option's reason in words and code |
| L2b | `465143c7b8` | *Teach me this ▸* through the request ledger while the plan serves; *Something else*'s lesson says why |
| L3 | `be1737bbda`, `ef28c3a3e7` | The lesson screen remade (`frame="screen"` only); one primary by priority |
| B2 | `e08776fde4`, `e9ca46a381` | `lesson.step`, `lesson.step_job`, `lesson.step_cancel`; the step's control in the lesson gate (UX-99) |
| L4 | `0826f26ffd` | Every step a polled job on the screen and in a desk window, with Cancel on its wait |
| B5 | `2e04249224` | `lesson.open_lessons` on the phone's allowlist (read only) |
| L5 | `cdb1b9b326` | The phone's open-lesson line on Today and its logged *Teach me this* |
| harness | `5567722d0e` | The desk harness's `?lessonscreen=1` run and lesson steps in its fixture |
| records | (this commit) | This record, the spec's status and answers, the mockup's tab, the status row, ledger rows UX-97 to UX-99 |

Each stage can land alone in the order above: every frontend stage reads the sidecar's new fields as optional and
falls back to what was there (L1 shows no step from an older sidecar; L2b opens directly when the options carry no
lesson on this topic; L4 takes the step as one request when `lesson.step` is unknown). B2 lands before L4, B3 before
L2b, B5 before L5; each backend stage is additive and leaves every existing caller as it was.

## What each stage delivers, and the words

**L0.** Card, block and page: *Learn **X** now? · about 15 min*, then one line of the stored reason, then *why? ▸*
(holding *Suggested by LearnLoop's planner.*), then *Start*, *Or: Y*, *Not right now*. The reason line is the
server's sentence for `new_goal`, `cold_failing` and the dated `cold_missed`; for `below_band` the learner's screens say
*Questions on it are likely to be hard right now.* (picked by the code, `screens/today/offerWords.tsx`; the server's
words stay because the planner model's prompt reads them). The offer page keeps IH1's choice of line (a guarded model
rationale, else the stored reason) and, when a rationale took it, shows the stored reason under *why? ▸*. Its sentence
pin is unchanged. Start is the page's one primary; on Today, where *Begin* is the primary, Start is a plain action (the
mockup showed both amber).

**B1, L1.** The fifth tab, **Lessons** (Q3; Alt+5; *Go to Lessons* in the palette): *Your lessons*, *OPEN* rows first
(*step 2 of 3 · used yesterday · from a topic you picked*, or *started today · not planned yet*; *Continue*, the first
one the page's primary), then *FINISHED* rows (*finished Dec 1 · A cold check comes in about 3 days. Answer it on your
own.*, *stopped Nov 28 · You answered the cold check.*; *Look back ▸*, the replay), a held row (*A lesson on a topic a
check is waiting on* · *shown after the check*, no action), *Learn something new ▸* (the typed start). Empty: *No
lessons yet. Press “Teach me this” after a miss, or learn something new.* Lessons off: *Lessons are switched off. You
can still read or close a lesson.* with the open lessons only (each *Open*). Today's line gains *· step 2 of 3*; the
spec's quiet *Your lessons ▸* is dropped because the tab is always in view (the owner allowed either).
The old Alt+5 (Study-map changes) is reachable from ⋯ → Under the hood and the palette; `CLASSIC_REPLACEMENTS` says so.

**L2a.** After *Partly right* or *Not yet*, wherever the one step shows: **Next ↵** · *the one step* · *Teach me this ▸*
(quiet, amber). Not shown on a right answer, an answer held for review, while a follow-up question of this miss waits,
while a check is open (`lessonsRefused`, from the app's check hold) or where lessons can't open. The stuck banner, with
lessons on: *I'm stuck* · *Write what you can, or what's confusing you.* *An empty answer is fine: Submit takes you to
the feedback, where you can ask to be taught.* No control on the question replaces the answer.

**B3, B4, L2b.** While the plan serves, *Teach me this ▸* reads `plan_something_else_options` with the attempt, chooses
the lesson option on that topic (`lesson_offer:<LO>`) and opens the lesson with the preference (IH7's brief reads this
miss). *Something else would help* on feedback names the answer too, and shows *Learn X · On Dec 2, a check on it
wasn't fully right.* under its options.

**L3.** The lesson screen in the app's look (`styles/lessonScreen.css`): *← Today* (or *← Lessons*, the place it was
opened over) · *Lesson · Dot product* · *step 2 of 3* · *Stop the lesson*; the strip *Step 2 of 3: Projection onto a
line* with *outline ▸* on windows up to 1180 px, a right rail (*LESSON OUTLINE*, *Where the lesson is, not what you've
finished.*) above that; a 760 px reading column; *◇ the teacher* once per turn over prose in Literata (Q4); *› you
wrote* panels (*sent* under a sent reply); *Predict* with an amber rule and *Say it*; *▸ A check on this step · open it
when you're ready*; *Your thinking (optional): the teacher can use it; only your answer is graded.*; *How sure are you?
1 2 3 4 5* once something is written; the close card with *Back to Today*; *details ▸* with *How this lesson was made*.
One primary at a time: *Continue* after a Cancel, *Try again* after an outage, *Submit answer*, *Say it*, else *Send*.
Typed text is component state that no re-render resets (a test types, opens the outline and details, re-renders with a
new prop and reads the text back).

**B2, L4.** Every step goes through `lesson.step` and is polled once a second; the wait's line carries *Cancel*
(*The teacher is writing…*, *Checking your answer…*; never *Looking in your books…*). Cancel stops waiting at once and
says: *You stopped waiting. Your reply is kept; the teacher answers it when you continue.* (*Your prediction is kept…*;
for an answer *Your answer is kept; submit it again when you're ready.*; for an opening, once its step has ended, *Your
lesson is kept; the teacher starts it when you continue.* or *The lesson didn't start, and nothing was saved.* with
*Start it again*), with *Continue* (resume). A turn whose request was already sent finishes and is shown on Continue
(Q2). A second step while the first still runs reads the sidecar's *The teacher is still finishing this lesson's last
step. Try again in a moment.* with *Try again*. A desk's lesson window has the same Cancel.

**B5, L5.** The phone's Today: *Your lesson on **Dot product** is open · continue it on your desktop.* (read only). Its
feedback after a miss, while the plan serves: *Teach me this*, which logs the request on `phone_feedback` and says
*Dot product is a lesson, and lessons wait on the desktop. Your choice is saved.*. It shows only where the plan offers a
lesson on this topic (read when the feedback opens), never on a held exam answer.

## Backend additions, and why none changes persisted meaning

- **B1** reads (`teacher.service.whereabouts`, `lesson_step`): the newest turn's time, the plan positions the view
  already computes (one shared `_plan_positions`), the close's delayed checks as the view reads them. No write; a test
  compares every table's row count before and after.
- **B2** runs `lesson.turn`'s unchanged work on a polled-job thread. A cancel writes nothing: the learner's input was
  kept before any call, a refused request leaves the lesson as an outage does (`awaiting_teacher`), and a sent
  request records its turn as any turn. `StepControl` is consulted only when set; `lesson.turn` sets none. One worker
  per lesson and the kept input (below, the fix round) write only `model_work_checkpoints` rows (a claim, the kept
  entries), never a learner-state table.
- **B3** writes one `router_learner_preferences` row and nothing else: `chosen_kind` `lesson`, `chosen_ref`
  `lesson_offer:<the answer's topic>`, `attempt_id` the answer, `decision_id` the router's waiting draw (or none),
  `served_decision_id` none, and `offered_json` `{"version", "request": "teach_me", "drawn", "no_draw"?, "device",
  "router_pick"}` (the router's drawn ref and propensity exactly as drawn). No options and no frozen inputs, so neither
  the acceptance fold (`lesson_suggestions.unprompted_observations`, which reads frozen inputs) nor the choice model's
  replay (`router_objective.preferences.replay`, which reads frozen features) reads it; no `learner_pick` decision; the
  waiting offer is untouched. IH7 still reads it (kind `lesson`, the topic's ref, the answer). Every other choice from
  a panel named with the answer logs the router's own options, byte for byte as without the answer. The identity
  proof, for a *scored* missed topic with an offer on another topic waiting: the acceptance and choice models' inputs,
  the offer's block events, the `router_decisions` rows, the derived router outcomes and a shadow rebuild's
  learner-state diff are identical before and after the request
  (`tests/test_ih3_teach_me_this.py::test_with_an_offer_waiting_on_another_topic_the_request_leaves_the_offer_and_the_draw_as_they_were`).
  No tag.
- **B4** is display only. **B5** is an allowlist entry for an existing read.

## Where this departs from the spec, and why

- Q3 overrides §2.1/§2.2: a tab, not a page behind a Today link; the link is dropped (the owner allowed it).
- B3 is a request no model reads (the fix round, ruling 3): no frozen inputs at all, no decision, no offer change,
  where §4 had the row written "as now" with frozen inputs for a candidate.
- B2: the spec expected the job's cancel to reach the lesson; the lesson's spend gate replaces the job's gates, so the
  cancel goes through `StepControl` (UX-99).
- `answer_check` saves the answer before grading (verified), so *Checking your answer…* has Cancel.
- A finished row repeats the close card's sentence, which says "cold check": the deny-list flags it, and the owner's
  naming decision of 2026-11-23 allows it in the lesson view; the tests name that exemption.
- No *§ your book* panel: the lesson's record has no quotation entry (book passages reach the teacher's prose, cited
  in it); nothing is invented for it.
- The phone's *Teach me this* shows only while the plan serves and offers a lesson on this topic (the request needs a
  plan session to be logged; lessons off offer none).
- `lesson.open_lessons` is protected as `lesson.list` is, and the phone gets only its line's `{title, held}`.

## Verification

- pytest: the new files (`test_lesson_list_positions.py` 4, `test_ih3_teach_me_this.py` 8, `test_lesson_step_jobs.py`
  11) and the targeted gate: the 801 test files `scripts/affected_tests.py` names against `cf8a42b4a1` with the named
  extras (identity pins, retired config identities, architecture, test layout, effective defaults, CLI help, structure
  ratchets, the phone contract, allowlist, door census, desktop RPC contract), 806 files in nine chunks at -n 4,
  `-m "not arc_close"`, behind the suite lock: 15,570 passed, 3 failed, 46 skipped, 3 xfailed. The three failures were
  this branch's and are fixed: the phone allowlist digest pin (B10.digest, bumped on purpose for B5), the notes' import
  fence (the summaries had come to import the teacher service; the merge moved into the `lesson.list` handler), and the
  mobile RPC test's milestone set (LF named). Rerun after the fixes with the lesson-list and RD9a files: 487 passed.
- ruff, lint-imports (56 contracts kept), the gate partition, and the four vault validators pass; the references are
  regenerated and a second run changes nothing (the desktop validator's counts name the five new modules).
- vitest (desktop): 102 files over the touched areas, 1,548 tests; (phone): all 46 files, 483 tests. Typecheck and both
  frontend builds pass. `app/classicIsBase.test.ts`'s TopTab evidence allows the Lessons place's own type member.
- The desk harness (headless Chromium, 127.0.0.1, private HOME): `--only lessonscreen,lesson`, 19 checks pass.
  Screenshots (invented content, under the implementer's cache): *lessonscreen-wide* (1600 px: bar, strip, two teacher
  turns in Literata with display math, a *› you wrote* panel, the amber *Predict* with *Say it* the one primary, the
  right rail with the current step bold), *lessonscreen-narrow* (900 px: no rail, the outline listed under the strip),
  *lessonscreen-cancelled* (the sent words marked *sent*, the stopped line and *Continue* the one primary).
- Mechanical edits by script, each an exact old/new pair: the offer words across six test files (L0), the delayed-check
  word pins tried and reverted, two `daily_plan.py` handler edits, the phone feedback test's helper, the harness's run
  list, the mockup's nav (Edit's replace-all), the phone Today insertions (`sed` by line).

## The review fix round (Dec 7)

The adversarial review of `11f90ffb76` said "do not land" (four blockers, five majors); the orchestrator's rulings
1 to 7 were applied. Each finding has a ledger row (UX-100 to UX-108; UX-109 was found while writing the
assessment-specific tests) and a test that fails on the code before its fix.

- **One worker per lesson** (`teacher/worker.py`, UX-100, UX-104): a durable claim in `model_work_checkpoints` (the
  process id, its start token and a live token; a row whose process is gone, or which this process no longer holds,
  is stale and taken over). `lesson.step` reserves it on the request, before the job starts; an opening reserves the
  id it then writes its lesson under, published at once. `open_lesson`, `take_turn` (resume and recovery included)
  take the same claim, reentrant in the context that holds it; a second worker is refused `lesson_busy`. While the
  lesson is owned `lesson.view` only reads (`working: true`; no recovery, no probe delivery). An effect's marker is
  rechecked inside the transaction that writes it, and `_execute` reads what is recorded before it runs.
- **Words first** (`teacher/incoming.py`, UX-101, UX-107): a reply, prediction, check or question answer is kept
  before any recovery or model call (on `lesson.step`'s request, acknowledged as `keptInput`, and again by the action
  itself), journaled once (the learner turn names the entry's token, rechecked in its transaction), shown on return
  (a kept reply in the feed; a kept answer in `openCheck.submitted`/`probe.submitted`, with earlier different ones
  until the check is graded). The screen clears the box only on the acknowledgement; without it the words stay typed.
  A saved, ungraded answer fills empty fields only, and its button reads *Grade my saved answer* while the field
  holds it. Kept replies journaled by a later action go in as plain replies (a topic command typed then cancelled is
  no longer read as one).
- **B3** is now a request no model reads (UX-102; above).
- **Held names** (UX-103): `lesson.open_lessons` applies `lesson.list`'s protection; the phone gets `{title, held}`
  (title null when held) and its line names nothing for a held lesson. Tested with a real check begun inline.
- **Cancel** (UX-105, UX-106): a stopped step is read until it ends, then the lesson is read again: *Continue* for a
  turn still owed the teacher, the saved answer's button only while its check is open, nothing for a step whose
  request finished; an opening's reserved lesson is continued unless its own record says it was never written.
- **Outage** (UX-108): a finished step's fallback offer is relayed (`plan_fallback.relay_job_offer`), tested through
  `server._handle`.
- **Tests' honesty**: the close and vault-switch tests run the real lifecycle (`ctx.close()` on a thread, `ctx.load`
  of another vault) and fail with the step's liveness predicate removed. "Teach me this" visibility has
  assessment-specific tests: an exam answer held until release (UX-109: it was offered), a lesson's answered later
  check (offered: help comes back with the answer, as today), an answer held for review, a check open, lessons off, and
  the phone's no-lesson-on-this-topic, lessons-off and held-exam cases.

## Screens left for later

The lesson walk (lesson-1 again) on the real app; the router's own offer after a miss (Q6); the desk lesson window's
look beyond its Cancel; the phone's lessons (V6); F31's mismatched sizes and F33's router line; the typed start in the
simple shell beyond *Learn something new ▸*. UX-98 needs its own tagged step.
