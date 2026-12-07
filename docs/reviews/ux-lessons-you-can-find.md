# UX stage: Lessons you can find, with the Teacher screens remade

The row "Lessons you can find, with the Teacher screens remade" of the UX stages (`refactor-status.md`), built from
[`spec_lessons_you_can_find_v1.md`](../specs/spec_lessons_you_can_find_v1.md) and its mockup
[`docs/ux/lessons-you-can-find.html`](../ux/lessons-you-can-find.html), after the owner's answers of 2026-12-06 (Q1 to
Q5 answered, Q6 left to the router; the answers are in the spec's §7).

Branch `ux/lessons-you-can-find`, cut from main `cf8a42b4a1` (head tag `mvp-0.85`, migration head 280). No algorithm
tag and no migration. Two adversarial reviews (Dec 7) found the cancellable lesson step and the "Teach me this"
request row unsafe; by the orchestrator's ruling this stage lands only what does not change how a lesson step runs or
what the router records. The rest was withdrawn to a later stage (the last section).

## What lands, per stage

| Stage | Commits | What |
|---|---|---|
| L0 | `a0f12861b7` | The offer's headline, one reason line from the stored reason, *why? ▸* (the planner's line under it), *Not right now* (card, block, page) |
| B1, L1 | `33ca0d87d9`, `3320c66688`, `4031cf6a92` | `lesson.list` and `lesson.open_lessons` say each lesson's last use, its step and a finished lesson's later checks; the Lessons tab (Alt+5); Today's *· step k of n* |
| B4 | `620b14ee9b` (the rest of `9c5085794c` withdrawn) | A lesson option's stored reason in words and code, display only; *Something else*'s lesson says why |
| L2a | `d0f0793f9d`, `85fb2eadc8` | *Teach me this ▸* on feedback after a miss, opening the lesson directly; its visibility rules and their assessment tests (UX-109); the stuck banner's words |
| L3 | `be1737bbda`, `ef28c3a3e7` (Cancel parts withdrawn) | The lesson screen remade, driven by main's synchronous `lesson.turn` |
| B5, L5 | `2e04249224`, `cdb1b9b326` (the phone's Teach me withdrawn), `87db72540e` | `lesson.open_lessons` on the phone's allowlist, protected (UX-103); the phone's one open-lesson line |
| harness | `5567722d0e` (step jobs withdrawn) | The desk harness's `?lessonscreen=1` run |

Each stage stands alone: every frontend stage reads the sidecar's new fields as optional (L1 shows no step from an older
sidecar; B4's line is absent without `why`), and each backend addition is a read.

## What each stage delivers, and the words

**L0.** Card, block and page: *Learn **X** now? · about 15 min*, then one line of the stored reason, then *why? ▸*
(holding *Suggested by LearnLoop's planner.*), then *Start*, *Or: Y*, *Not right now*. The reason line is the
server's sentence for `new_goal`, `cold_failing` and the dated `cold_missed`; for `below_band` the learner's screens say
*Questions on it are likely to be hard right now.* (picked by the code, `screens/today/offerWords.tsx`; the server's
words stay because the planner model's prompt reads them). Start is the page's one primary; on Today, where *Begin* is
the primary, Start is a plain action.

**B1, L1.** The fifth tab, **Lessons** (Q3; Alt+5; *Go to Lessons* in the palette): *Your lessons*, *OPEN* rows first
(*step 2 of 3 · used yesterday · from a topic you picked*, or *started today · not planned yet*; *Continue*), then
*FINISHED* rows (*finished Dec 1 · A cold check comes in about 3 days. Answer it on your own.*; *Look back ▸*), a held
row (*A lesson on a topic a check is waiting on* · *shown after the check*, no action), *Learn something new ▸*. Empty:
*No lessons yet. Press “Teach me this” after a miss, or learn something new.* Lessons off: *Lessons are switched off.
You can still read or close a lesson.* with the open lessons only, read through the protected `lesson.open_lessons`.
Today's line gains *· step 2 of 3*. The old Alt+5 (Study-map changes) is under ⋯ → Under the hood and the palette.
With lessons off, a lesson opened from the place is read only (UX-112): *Lessons are switched off: you can read this
lesson or close it.*, no resume, no reply or answer controls, and *Close the lesson* (the lesson's own close, as
Today's *Close it*) where *Stop the lesson* would be. A failed read says *Your lessons couldn't be read just now.* with
*Retry* (UX-114), never the empty page's words.

**B4.** The *Something else would help* panel's lesson option carries its candidate's stored reason (`why`, `reason`),
shown as *Learn X · On Dec 2, a check on it wasn't fully right.*; `offered_json` never keeps it (IH3's key set pinned).
The panel's options and choice are otherwise main's.

**L2a.** After *Partly right* or *Not yet*, wherever the one step shows: **Next ↵** · *the one step* · *Teach me this ▸*.
It opens a learner-picked lesson on the answer's topic through the existing open path, in every case, plan or no plan:
nothing is written for the router. Not shown on a right answer, an answer held for review, an exam answer held until
its release (UX-109), while a follow-up question of this miss waits, while a check is open, or with lessons off. A
lesson's later check, once answered, shows it (help comes back with the answer, as today). The stuck banner, with
lessons on and no assessment holding the item: *An empty answer is fine: Submit takes you to the feedback, where you
can ask to be taught.*

**L3.** The lesson screen in the app's look (`styles/lessonScreen.css`): *← Today* (or the place it was opened over) ·
*Lesson · Dot product* · *step 2 of 3* · *Stop the lesson*; the strip with *outline ▸* up to 1180 px, a right rail
above; a 760 px reading column; *◇ the teacher* over prose in Literata (Q4); *› you wrote* panels; *Predict* with
*Say it*; the check; the close card with *Back to Today*; *details ▸*. One primary at a time: *Try again* after an
outage, *Submit answer*, *Say it*, else *Send*. Every step is main's `lesson.turn` with main's waiting line; nothing of
step execution, recovery or journaling changes. Typed text is component state no re-render resets.

**B5, L5.** The phone's Today: *Your lesson on **Dot product** is open · continue it on your desktop.* (read only); a
held lesson: *A lesson is open · continue it on your desktop.* The phone gets `{title, held}` only (title null when
held). The line is read again on the queue's invalidation and whenever the page returns to the foreground, and is
neutral while that read is pending, so no title is shown from before a check began (UX-113). The phone's *Teach me
this* is not in this stage: on the phone it could only log a router row (withdrawn) or say
where lessons are, which its Today already does.

## Backend additions, and why none changes persisted meaning

- **B1** reads (`teacher.service.whereabouts`, `lesson_step`, `_plan_positions`): no write; a test compares every
  table's row count before and after.
- **B4** is display only.
- **B5, UX-103**: `lesson.open_lessons` applies `lesson.list`'s live protection; a phone origin gets `{title, held}`.
- **"Teach me this" writes no router row**: `tests/test_lessons_teach_me_and_reason.py` opens the learner-picked
  lesson with an offer on another topic waiting and a scored topic missed; every `router_*`, `attention_*` and
  `daily_plan*` table and the acceptance and choice models' inputs are identical before and after, and the offer
  still waits.

## Where this departs from the spec, and why

- Q3 overrides §2.1/§2.2: a tab, not a page behind a Today link.
- B2, B3, L2b and L4 are withdrawn (below); Q1's "through the request ledger" and Q2's "a turn finishing after Cancel
  is shown on continue" wait for the later stage.
- A finished row repeats the close card's sentence, which says "cold check" (the owner's naming decision of
  2026-11-23); the tests name that exemption.

## Tried and withdrawn: cancellable lesson steps

Withdrawn to a later stage, with every test of it: B2 (`lesson.step`, `lesson.step_job`, `lesson.step_cancel`), L4
(polled steps, Cancel on waits, the cancelled state), `teacher/worker.py` (the lesson claim), `teacher/incoming.py`
(kept input, hydration of saved answers, *Grade my saved answer*), `StepControl`, the outage-offer relay for polled
steps, the B3 attempt-aware option list and the Teach-me request row (UX-97's choose() fix went with it), and the
phone's *Teach me this*. Making a lesson step a cancellable polled job needs its own design. Both reviews' findings
(first review: two paid turns, words lost before recovery, router evidence changed, held names, recovery reads
duplicating effects, cancelled openings, cancelled grades, saved answers, the outage offer; second review N1 to N8)
are its requirements:

1. **A durable request id, reused on retry.** The client keeps the step's id before dispatch, reconciles an unknown
   outcome, and sends the same id again; input identity outlives its consumption (text equality among pending entries
   is not identity), so a transport retry never journals words twice or pays twice (N3).
2. **Ownership released on process death and verified by start identity.** One worker per lesson, reserved before an
   opening writes its lesson; a claim names host, boot and the owning process's start identity, or uses a primitive the
   OS releases on death; a foreign live PID is never proof of ownership (first review blocker 1; N1).
3. **Commands kept with their action.** A typed command (*Add t7*, *Library t7*) is kept parsed with the offer it names
   and consumed only with its durable action record; recovery dispatches it or says it cannot (N4).
4. **A busy refusal never clears the box.** The box clears only on acknowledgement of this input; `lesson_busy` keeps
   the words and never becomes a resume (N2).
5. **Request rows inert to every router reader, or tagged.** A Teach-me row must be invisible to the numeric replays,
   the LLM policy's learner statements (`objective_card`), the preference report's override accounting, and keep its
   shape when the asked topic equals the router's; otherwise it is a tagged semantic change (first review blocker 3;
   N5).
6. **Views strictly read-only.** While a worker owns a lesson a view writes nothing: no recovery, no probe serving, no
   claim inserts on idle reads; a read-only repository can read it (first review major; N6).
7. **Pending answers preserved at close.** A kept, ungraded answer becomes a visible, unassessed learner turn (with its
   question and thinking) before a close (N7).
8. **Settlement never assumed.** An unknown settlement stays unknown and is retried; sending controls wait on both the
   worker and an unresolved cancel; an opening is declared absent only after its job is confirmed finished and its
   lesson missing (first review majors; N8).
9. **Export privacy.** Kept learner text in `model_work_checkpoints` reaches the dataset export verbatim; a sanitizing
   contract is needed before any such checkpoint (second review, not checked).

The ledger's UX-110 (open: no Cancel on a lesson wait) points to this stage.

## Verification

The counts are in the shrink round's final report: the targeted pytest set against `cf8a42b4a1`, identity pins
(B10.digest moves because `lesson.open_lessons` stays on the allowlist), structure ratchets, architecture, mobile
tests, vitest for both apps' touched areas, typecheck, builds, the harness's lesson runs, ruff, lint-imports, the gate
partition, references regenerated with a clean second run, and the validators.

## Screens left for later

Cancellable lesson steps (above); the lesson walk (lesson-1 again) on the real app; the router's own offer after a
miss (Q6); the phone's lessons (V6); the typed start in the simple shell beyond *Learn something new ▸*. UX-98 needs
its own tagged step.
