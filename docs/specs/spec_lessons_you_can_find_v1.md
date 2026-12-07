# Lessons you can find v1: come back to a lesson, be taught what you just missed, and the Teacher screens remade

**Status:** answered by the owner on 2026-12-06 (§7) and built on `ux/lessons-you-can-find` (L0 to L5), not landed; what was built and where it departs from this text is in [`docs/reviews/ux-lessons-you-can-find.md`](../reviews/ux-lessons-you-can-find.md). Written 2026-12-05 at `9933a435f9` (branch `ux/lessons-you-can-find-spec`). Mockup: [`docs/ux/lessons-you-can-find.html`](../ux/lessons-you-can-find.html) (open it in a browser; it follows the system's light or dark setting), updated for Q3's tab.

**What this is.** The UX stage "Lessons you can find, with the Teacher screens remade" (`docs/reviews/refactor-status.md`, the row of that name): F21 and P12 of `docs/reviews/ux-journey-audit-2.md` (walk lesson-1), stage row 6 of parts 2 and 3, and the owner's Nov 8 item (the Teacher screens in the app's own design language). Already fixed and not redone here: UX-14 (an open lesson waits on Today; Close says it was kept), UX-21 (Begin opens a lesson offer), UX-22 (a sent reply stays on screen), all on main `9a91561184`.

**Sources.** `ux-journey-audit-2.md` (§2.2 lesson-1, F21, F25, F31, F33, F38, P12, §8 row 6), `ux-journey-audit-3.md` (row 6; no third-wave walk reached a lesson), `ux-journey-audit-criteria.md` (N-D, N-F, J10, O3, O7, M7, H1, H3), the ledger rows UX-14, UX-21, UX-22 and UX-92, `ux-fix-round-2a.md`, `spec_teacher_v1.md` / `spec_teacher_v2.md` (what a lesson is; TE6 delayed checks; TE8a resume candidates), `spec_instruct_handoff_v1.md` (IH1 to IH7), and the code cited below. Paths: `D/` is `apps/learnloop-tauri/src/`, `M/` is `apps/learnloop-mobile/src/`, `S/` is `src/learnloop/`, `SC/` is `src/learnloop_sidecar/`.

---

## 0. The design on one page

1. **Every lesson can be found.** Today keeps its line per open lesson; the lessons list is a fifth tab in the top navigation, **Lessons** (Alt+5; the owner's Q3), listing open lessons first, then finished ones, newest first. Each row has one action: *Continue* (open) or *Look back* (finished: the lesson's replay, no model call). (Drafted as a page behind a quiet *Your lessons ▸* on Today; with the tab that link is dropped.)
2. **An offer says why in one line, from the stored reason.** *Learn Eigenvalues now? · about 15 min* over *On Dec 3, a check on it wasn't fully right.* Nothing is said that the record does not hold.
3. **"Teach me this ▸" after a miss** sits beside the feedback's one step and opens a lesson on the topic just missed, as the learner's own request. It never replaces the one step and is never chosen for the learner.
4. **"I'm stuck" leads to teaching through the feedback**, not around the learner's words: the stuck line says that the feedback offers to teach. Stuckness stays evidence only.
5. **The lesson screen is remade in the app's flat language**: the three voices (› you, ◇ the teacher, § your book), one amber primary action, the app's waiting line, *details ▸* for how the lesson was made.
6. **A lesson's wait can be cancelled.** Cancel stops waiting at once; the learner's words are kept and the teacher answers them on *Continue*.
7. **Leaving says where the lesson went** (already true: *Your lesson is kept. It's on Today when you want it.*), and the page and Today show it.

## 1. What exists today

| Area | Exists (file:line) | Missing |
|---|---|---|
| The way back | Today (simple) lists open lessons, one *Continue* each: `D/screens/today/TodayPlace.tsx:1491-1515`, read with `lesson.open_lessons` (`SC/handlers/lesson.py:354-359`, `S/teacher/service.py:3361-3384`). Classic shell: `ContinueLessonCard` with *Close it* and *Learn something new* (`D/screens/today/ContinueLessonCard.tsx:45-63`, mounted at `D/screens/TodayScreen.tsx:864`). | A list of lessons taken. Finished lessons are unreachable from Today. *Learn something new* (the typed start) is classic-only (F23). |
| A list of lessons | `lesson.list` (`SC/handlers/lesson.py:362-386`, `S/teacher/summaries.py:37-71`): title, goal, opened, closed, close reason, where it came from, and a `held` flag that hides a topic a begun check covers (`GL.protect_lessons`). Used by the desk windows and the path's lesson row (`D/screens/desks/lesson/PathLessonRow.tsx`). Empty with lessons off. | Where the lesson is (step k of n), when it was last used, and a finished lesson's later checks. |
| Resume | `{ kind: "resume" }` reads `lesson.view` and, if a step waits for the teacher, sends `resume` (`D/screens/LessonView.tsx:316-322`; `S/teacher/service.py:1189-1208`). | Nothing. |
| Close | Close leaves the lesson open (`D/screens/LessonView.tsx:500`); the shell's notice says *Your lesson is kept. It's on Today when you want it.* (`D/app/App.tsx:2634-2640`, `D/app/todayCause.ts:789`). | Done (UX-14). The remake keeps it. |
| Offer reasons | Stored per candidate: `reason` (`new_goal`, `cold_missed`, `below_band`, `cold_failing`) and, for `cold_missed`, `missed_at` (`S/daily_plan/lesson_suggestion.py:209-283`). Words: `REASON_WORDS` and `reason_words` (`:67-96`). Shown with the tail *· Suggested by LearnLoop's planner* (`WHY_LABEL`, `:76`) on the Today card (`D/screens/today/LessonSuggestionCard.tsx:160-165`), the plan's offer block (`LessonOfferBlock.tsx:113-118`) and the offer page, where a model's rationale that passed its guard replaces the reason (`LessonOfferPage.tsx:178-188`). | *Something else would help*'s *Learn X* shows no reason (`D/screens/today/SomethingElse.tsx:139-145`; the option DTO has none, `D/api/dto.ts:8652-8664`): that is the "no reason shown" of lesson-1 #13 and #68. |
| Which topic is offered | The router's top-scored candidate across all topics (`S/daily_plan/lesson_offer.py:344-345`), also after a miss (`S/daily_plan/policy.py:142-175`) and as *Something else*'s lesson option (`S/daily_plan/learner_action.py:176-193`). | Nothing offers the topic just missed: hence "Learn Dot product" after an eigenvalue miss. |
| Teach after a miss | *Teach me this* exists after a diagnostic check (`D/app/checkHandoff.ts:19-21`, `DiagnosticReviewScreen.tsx:118`). Feedback offers one step: *Fix this mix-up*, *Redo the part you missed* or *Try a similar one* (`D/screens/FeedbackScreen.tsx:2536-2553`, row at `D/screens/feedback/FeedbackSurface.tsx:493-505`). | *Teach me this* on feedback. |
| "I'm stuck" | Opens the answer box with *Write what you can, or what's confusing you* (`D/app/algoConfig.ts:210`, `D/screens/PracticeScreen.tsx:1388-1394`, banner `:2203-2215`). The answer is graded; stuck reaches the router only as evidence (IH spec line 11). | A way from there to being taught. |
| The lesson screen | `LessonView` in `frame="screen"`: inline styles, mono, a 260 px outline rail (`D/screens/LessonView.tsx:739-746`, `:700-722`), *Lesson · X* header, *Stop the lesson*, *Close*; the window frame has its own paper look (`D/styles/lesson.css:46-65`). | The app's design language (the owner, Nov 8). |
| The wait | `Waiting` with *The teacher is writing…* / *This can take a minute or two.* (`D/screens/LessonView.tsx:633-640`, `D/copy/waiting.ts:28-30`). `lesson.turn` is one synchronous request, and the sidecar answers one request at a time (`SC/server.py:37-53`), so every other read waits behind a 30 to 83 s turn. | A cancel. None is possible on the current call: the sidecar cannot read a cancel while the turn holds it. |
| The phone | No lessons (lesson RPCs are desktop-only, `SC/handlers/lesson.py:69-79`). *Something else*'s lesson choice is logged and says *… is a lesson, and lessons wait on the desktop. Your choice is saved.* (`M/practice/SomethingElse.tsx:21-23`). | A way to know an open lesson waits on the desktop. |

**G2 and "Teach me this".** Parts 2 and 3 held the feedback control back for arc G's G2. G2 has landed (`refactor-status.md:141`, with its fix rounds at `mvp-0.70` and migration 273): the router now decides the follow-up after a miss on both lanes. *Teach me this* is a learner request beside that decision and changes nothing in it, so it is **unblocked**. The status row's "waits for G2" and line 3 of the status file ("G2's behaviour step … waits") are stale; this commit updates the row only.

## 2. Screens, states and words (desktop)

All words are proposals for the owner. Each is checked by the deny-list (`D/copy/denyList.test.tsx`).

### 2.1 Today
- Open lessons as today: *Continue your lesson on Dot product · step 2 of 3* · **Continue**. The step is a position, never a completion (the outline's own rule, `LessonView.tsx:13-15`); with no plan yet the tail is left off.
- ~~Under them, one quiet link: **Your lessons ▸**~~ Dropped for Q3's tab: the nav's **Lessons** is always in view, so the link would repeat it. The palette gets *Go to Lessons* (Alt+5).
- A plan's lesson offer (block, card and page): *Learn Eigenvalues now? · about 15 min*, then one line of the router's own words, then **Start**, *Or: Linear maps*, **Not right now**. On the card and the block (whose DTO carries no rationale) the line is the stored reason's words; on the offer page it stays IH1's choice (§4 item 2): the model's rationale when its guard passed, else the stored reason. The tail *· Suggested by LearnLoop's planner* moves under *why? ▸*, with the stored reason there when a rationale took the line.

**The reason line, per stored reason.** `cold_missed`: *On Dec 3, a check on it wasn't fully right.* (today's words). `new_goal`: *It's on your goal and you haven't started it yet.* `cold_failing`: *Your last two checks on it didn't come out right.* `below_band`: today's *LearnLoop expects it to be hard for you right now.* reads as a deficit (M7); proposed, on the learner's screens only: *Questions on it are likely to be hard right now.* The server's `REASON_WORDS` stay as they are, because the router's LLM card reads the reason's words (IH spec line 303) and a change there is a prompt change; the desktop picks the display words by the reason code, which every offer DTO carries (`D/api/dto.ts:10496-10503`). A record with no reason (none is written without one) shows no line. **P12's example** (*your last two answers on eigenvalues missed the same step*) cannot be said: the record holds the reason code and the latest miss's date, not a count or the step missed, and candidacy deliberately reads neither (IH §7d, the owner's decision 4).

### 2.2 Your lessons (the Lessons tab)
The fifth place in the simple shell's nav: *Today Library Reader Progress Lessons*, key Alt+5 (the old Alt+5, Study-map changes, stays one step away under the hood and in the palette). The classic shell reaches it from the palette only. The page is the one sketched here.
```
Your lessons
  Open
    Dot product                 step 2 of 3 · used yesterday       [ Continue ]
    Eigenvalues                 started today, not yet planned     [ Continue ]
  Finished
    Linear maps                 finished Dec 1 · a cold check comes in about 3 days    Look back ▸
    Change of basis             stopped Nov 28 · you answered the cold check            Look back ▸
    A lesson on a topic a check is waiting on · shown after the check
  Learn something new ▸
```
- **Continue** resumes (`{ kind: "resume" }`). **Look back ▸** opens the finished lesson's replay (`lesson.view`, no model call, no new turn: `LessonView.tsx:8-9`).
- The finished row's second part is the close card's own sentence for its later check (`delayedCheckWords`, `LessonView.tsx:117-136`): every state, never a promise.
- A held row (`held`) names no topic and has no action until the check is done.
- *Stop it* is inside the lesson, not on the row (one action per row, as UX-14 chose).
- Empty: *No lessons yet. Press "Teach me this" after a miss, or learn something new.* Lessons off: open lessons still list (read with `lesson.open_lessons`), with *Lessons are switched off. You can still read or close a lesson.*

### 2.3 Feedback after a miss
On *Partly right* or *Not yet*, not held for review: the row stays **Next ↵** · *the one step* (for example *Fix this mix-up · about 4 min*) and gains, after it, a quiet **Teach me this ▸**. It opens a lesson on the attempt's own topic (§3, B3), so the lesson's brief reads this miss (IH7). Not shown where help is refused: while a check is open (the sidecar refuses lesson steps then, `SC/handlers/lesson.py:241-245`), on a held answer, or when lessons cannot open (no `onStartLesson`).

*Something else would help*'s lesson option gains its reason: *Learn Dot product (about 15 min) · On Dec 2, a check on it wasn't fully right.*

### 2.4 "I'm stuck"
The banner keeps the learner's text first: *I'm stuck · Write what you can, or what's confusing you. An empty answer is fine: Submit takes you to the feedback, where you can ask to be taught.* No button on the question replaces the answer (the standing rule against skip buttons). The feedback then offers *Teach me this ▸* as on any miss: shown for a stuck answer because it missed, never because it was stuck.

### 2.5 The lesson screen (remade)
Layout: one reading column (max 760 px) under a top bar; the outline is a strip under the bar, its full list behind *outline ▸*; on windows wider than 1180 px the outline sits in a right rail as now. Top bar: **← Today** (leaves the lesson open; the notice says where it went), *Lesson · Dot product*, *step 2 of 3*, and at the right *Stop the lesson*. The window frame inside the desks keeps its paper look (`lesson.css`) and its tests; only `frame="screen"` changes.

| State | What it shows |
|---|---|
| Opening | *◐ The teacher is planning your lesson…* (the app's `Waiting`), **Cancel** on the same line. |
| Teaching | The teacher's prose in the reading face (Q4), marked *◇ the teacher* once per turn; quotes from the learner's books as *§ your book* panels; figures inline as now; the learner's words in a *› you wrote* panel. |
| A prediction | *Predict* panel, amber rule at its left; a one-line box and **Say it** (the screen's one primary while open). |
| A check | Collapsed: *▸ A check on this step · open it when you're ready*. Open: the question, the answer box, *Your thinking (optional): the teacher can use it; only your answer is graded*, *How sure are you? 1 2 3 4 5* once something is written, **Submit answer**. |
| A quick question | *On your own: no notes or help for this one.* The reply box is away until it is answered (as now). |
| Waiting for the teacher | *◐ The teacher is writing…* then *This can take a minute or two.*, with **Cancel** on the line; the learner's sent words stay shown (*sent*, UX-22). |
| Cancelled | *You stopped waiting. Your reply is kept; the teacher answers it when you continue.* **Continue** (sends `resume`). |
| Teacher unavailable | The sidecar's line (*… is unavailable. Your lesson is saved. Select Try again to continue.*) and **Try again**. |
| Finished | The close card: *Lesson finished.* (or the stopped/spending/protection words, `LessonView.tsx:82-89`), the recap, the later check's sentence, **Back to Today**. |
| Details | *details ▸* at the foot: *How this lesson was made*: teaching rules, AI service and model, learning estimates (today's words, UX-92). |

### 2.6 What the phone needs
The phone serves no lesson until mobile V6 (IH §6 item 5; `SC/handlers/lesson.py:69-79`). It needs two things: (1) on its Today, a read-only line per open lesson, *Your lesson on Dot product is open · continue it on your desktop* (Q5); (2) on its feedback after a miss, *Teach me this ▸* that logs the request (B3 on `phone_feedback`) and says *Dot product is a lesson, and lessons wait on the desktop. Your choice is saved.* (today's sentence). No lesson list, no cancel.

## 3. Controls and their calls

| Control | Call | New? | Changes persisted meaning? |
|---|---|---|---|
| Continue (Today, the page) | `lesson.view` then `lesson.turn resume` | exists | no |
| Your lessons ▸, the page | `lesson.list` (+ B1 fields) | B1 | no |
| Look back ▸ | `lesson.view` (replay) | exists | no |
| Offer Start / Or / Not right now | `lesson.suggestion_respond` | exists (words only) | no |
| Teach me this ▸ (desktop, plan open) | `plan_something_else_options` with `attemptId`, then `plan_something_else` kind `lesson`, then `lesson.turn open` with `preferenceId` | B3 | no (see B3) |
| Teach me this ▸ (no plan session) | `lesson.turn open`, entry `learning_object`, origin `learner_pick` (as `checkHandoff` does) | exists | no |
| Cancel (a lesson wait) | `lesson.step_cancel` on a step started with `lesson.step` | B2 | no |
| ← Today / Stop the lesson | none / `lesson.turn stop` | exists | no |

## 4. Backend additions

- **B1. `lesson.list` says where a lesson is.** Per lesson: `lastActiveAt` (its newest turn's time), `step` (`{ at, of }` from the plan's positions `lesson.view` already computes; null before a plan), and for a closed lesson `laterChecks` (the close entry's delayed-check states, read as the view reads them). Read only, no model call, no write. No tag.
- **B2. A lesson step as a polled job, with cancel.** `lesson.step` runs exactly `lesson.turn`'s work on the context's polled-job registry (`SC/polled_jobs.py`, as `companion.ask` does) keyed by a client `request_id`; `lesson.step_job` polls; `lesson.step_cancel` cancels. `lesson.turn` stays for its current callers. One running step per lesson (a second is refused `lesson_busy`); the check-open refusal and the protection check run as now. **What cancel does.** To the turn: the learner's step is journalled before any model call (a reply at `S/teacher/service.py:1250-1256`, a prediction and a stop likewise), so after a cancel the lesson waits with `awaiting_teacher` true, exactly the state an outage leaves, and *Continue*'s `resume` answers it. To the paid call: a call not yet sent is refused before it is sent (`SpendCancelled`), so nothing is paid; a call already sent finishes, is paid inside the lesson's spend envelope, and its turn is recorded as any turn (Q2). To the lesson: it stays open; nothing closes, no row is added for the cancel. An opening cancelled before its lesson row exists saves nothing; after, the lesson is listed and *Continue* resumes it. **To verify in L4:** an `answer_check` records the answer before its grading call; if not, *Checking your answer…* gets no Cancel. No tag: no new state, row or reading of a row. Side gain: the sidecar answers other requests during a turn.
- **B3. "Teach me this" as a request on the attempt's own topic.** `plan_something_else_options` (`SC/handlers/daily_plan.py:616`, input `:101-102`) and `learner_action.options` (`S/daily_plan/learner_action.py:268`) take an optional `attempt_id`. On feedback the lesson option is then on that attempt's topic (`ref = lesson_offer:<LO>`, *Learn Eigenvalues*), keeping one option per kind; Today and the offer page keep the router's candidate. This also fixes lesson-1 #13 and #68 in the panel itself. `plan_something_else` already carries `attempt_id` and checks the choice against the live options (`:390-443`), so it must read the same list, or it falls back to the router's lesson by kind (`:410-411`). The preference row is written as now (`attempt_id` set) and the desktop opens the lesson with `preferenceId`, so IH7's brief reads this miss. The row's frozen acceptance inputs are written only when the topic is one of `build_candidates`' candidates; otherwise the row is not an acceptance observation, as rows with no frozen inputs already are not (`S/router/lesson_suggestions.py:461-463`). No column, table or reading changes and stored decisions replay as before, so no tag; the reviewer checks this with a replay test. It departs from IH3 §6 item 2 ("the router's own candidates") by one option the learner's attempt names: Q1.
- **B4. A reason on the lesson option.** The lesson option carries `why`: the candidate's own `reason` words (`S/daily_plan/lesson_offer.py:388`), or for B3's topic its `reason_words` when it is a candidate and nothing when it is not. Read only; no tag.
- **B5 (only if Q5 is yes). The phone reads open lessons.** `lesson.open_lessons` joins the phone allowlist (read only, no model call); `tests/test_mobile_allowlist.py` changes on purpose.

**A pre-existing gap to verify, not to design here.** A follow-up question already written for the missed topic may still be served after a lesson the learner asked for on that topic. IH3's *Learn this* can do this today; *Teach me this* makes it more reachable. L2b tests it; if that answer would count as independent, it gets a ledger row with its own fix, not a silent change here.

## 5. Out of scope
- The router offering the topic just missed by itself (a change to which candidate wins: `OFFER_VERSION`, the acceptance model's context; an algorithm tag). Q6.
- TE8a's resume candidates, partial receipts and multi-session lessons (`spec_teacher_v2.md` §8.3 D); TE6's generated checks; the selective veil (undecided; nothing here presumes it).
- Lessons on the phone (mobile V6); the desk lesson windows' look; the notebook medium (RD9b).
- F31's mismatched sizes on an offer's block row (*about 1 min* under *about 15 min*), F33's router line, F23's typed start in the simple shell (the page offers *Learn something new ▸*, which is all this stage adds).
- Any change to what a lesson records, grades or certifies.

## 6. Build stages

Each lands alone; frontend first where it can. Every stage: the deny-list over its new sentences, `npm run typecheck`, the targeted vitest files at `--maxWorkers=4`, and for backend stages `tests/test_identity_pins.py` and `tests/test_cli_help_snapshot.py` beside its own tests.

| Stage | What | Tests |
|---|---|---|
| **L0** (frontend) | The offer's reason line and *why? ▸* on the card, block and page; *Not right now*; the `below_band` display words by code | `LessonOfferBlock.test.tsx`, `LessonOfferPage.test.tsx` (its sentence pin stays), `LessonSuggestionCard.test.tsx` |
| **L1** (frontend, then B1) | *Your lessons ▸* on Today, the palette's *Lessons*, the page with open, finished, held, empty and lessons-off states; *step k of n* when B1 is there, nothing when not | new `screens/lessons/LessonsPage.test.tsx`; `TodayPlace.test.tsx` (the link, the step tail); B1: a new `tests/test_lesson_list_positions.py` (step, last use, later checks, held rows untouched) |
| **L2a** (frontend) | *Teach me this ▸* on feedback (no session: the direct open); the stuck banner's words | `FeedbackScreen.teachMe.test.tsx` (shown on partly / not yet, absent on right, held, check open, no lessons); `PracticeScreen.test.tsx` (stuck words) |
| **L2b** (B3, B4, then frontend) | The request on the attempt's topic through the plan; the option's reason | `tests/test_ih3_teach_me_this.py`: the option on the attempt's topic, the preference row, IH7 reads this miss, frozen inputs only for a candidate, a replay of stored decisions unchanged, the follow-up gap above; `SomethingElse.test.tsx` |
| **L3** (frontend) | The lesson screen remade (`frame="screen"` only), every state of §2.5 | `LessonScreen*.test.tsx` and `LessonView.delayedChecks.test.tsx` keep their test ids; a new `LessonScreen.look.test.tsx` for the words; `lessonWindows.test.tsx` and `deskLessons.test.tsx` unchanged (the window look) |
| **L4** (B2, then frontend) | Cancel on every lesson wait, on the screen and in a desk window | `tests/test_lesson_step_jobs.py`: start answers at once, another request answered meanwhile, cancel before send (no receipt, `awaiting_teacher`, resume answers), cancel after send (receipt and turn kept), one step per lesson, check-open refusal, a vault switch interrupts; `LessonScreen.cancel.test.tsx` |
| **L5** (phone, if Q5) | The open-lesson line on phone Today; *Teach me this ▸* on phone feedback | `M/today/Today.plan.test.tsx`, `M/practice/SomethingElse.test.tsx`; `tests/test_mobile_allowlist.py` |

After L3, a lesson walk (lesson-1 again) on the real route: leave and come back, be taught after a miss, cancel a turn.

## 7. Owner questions

1. **"Teach me this" through the request ledger?** It adds one option the learner names (the attempt's topic) to IH3's list, so the request is logged and the lesson's brief reads the miss. **Recommended: yes** (B3); without a plan session it opens directly, as the check's *Teach me this* does.
2. **A teacher turn finished after Cancel:** shown when the learner continues, or dropped? It was paid for, and the lesson's record is append-only. **Recommended: shown** (dropping it would need a new state, and so a tag).
3. **Where the list lives:** a page reached from Today's *Your lessons ▸* and the palette, a fifth place tab, or a section of Progress. **Recommended: the page from Today**; Progress is about evidence, and a fifth tab is heavy for an occasional look.
4. **The teacher's prose in the Reader's reading face** (Literata, as the desk's lesson window already uses), the interface in mono as everywhere else, or all mono as now. **Recommended: the reading face** for the teacher's prose only.
5. **The phone:** a read-only line for an open lesson (*continue it on your desktop*) and *Teach me this* logged as a request, or nothing until mobile V6. **Recommended: both** (B5; one read on the allowlist).
6. **The router's own offer after a miss** on the topic just missed: an algorithm change (which candidate wins), outside this stage. **Recommended: leave it to the router** and revisit with TE8a's resume candidates; *Teach me this* covers lesson-1's need.

**The owner's answers (2026-12-06).** Q1 yes: through the request ledger, the attempt's own topic as the lesson option; without a plan session it opens directly. Q2 yes: a turn that finishes after Cancel is shown when the learner continues (no new state, no tag). Q3: **an additional tab in the top navigation** ("we can have it as an additional tab and see how it feels"), not the page behind a Today link; built as *Lessons*, Alt+5, after Progress; Today keeps its "Continue your lesson …" line and the *Your lessons ▸* link is dropped. Q4: Literata for the teacher's prose; the interface stays mono. Q5 both: the phone's read-only line and its logged *Teach me this*. Q6 undecided ("im not sure"): left to the router; nothing built for it.

**As built (Dec 6), where it departs from the text above** (the record has the detail):
- B3 (after the review, Dec 7): choosing the lesson on the answer's topic records a request no model reads: one preference row with `offered_json.request = "teach_me"` and the router's draw as drawn, no options, no frozen inputs, no `learner_pick` decision, and a waiting offer on another topic left as it was; IH7 still reads it. Every other choice from the panel logs the router's own options. No tag; the identity proof is in the record.
- Every model-capable lesson execution holds the lesson's one worker claim (reserved on `lesson.step`'s request, before an opening writes its lesson); a view of an owned lesson only reads. The learner's input is kept before any recovery or model call and journaled once; the screen says it is kept only on the sidecar's acknowledgement.
- `lesson.open_lessons` is protected as `lesson.list` is; the phone gets `{title, held}` only. The phone's *Teach me this* shows only where the plan offers a lesson on this topic; neither desktop nor phone offers it on an exam answer held until release.
- B2: the lesson's own spend gate replaces the job's gates, so the cancel reaches the lesson through `teacher.service.StepControl`, which the lesson gate consults (cancel, vault switch, close; UX-99). `answer_check` saves the answer before its grading request (verified), so *Checking your answer…* has Cancel; after it the answer is kept to submit again.
- The finished row's later-check sentence stays the close card's own, which says "cold check" (the owner's naming decision of 2026-11-23 for the lesson view); the deny-list exemption is named in the tests.
- The lesson screen's way back names the place it was opened over (*← Today*, *← Lessons*, …), and its close card's primary is *Back to <place>*.

## 8. Not verified
The mockup is static: no wait was timed and no state was reached in the app. Not read: the `answer_check` journalling order (L4 verifies it), the desk harness's lesson fixtures beyond their file names, the phone's feedback layout in full, and the follow-up workflow's handling of a learner-picked lesson (§4's gap).
