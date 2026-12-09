# UX journey audit, fourth part

The fourth part of the UX journey audit. The first three parts are `docs/reviews/ux-journey-audit.md`, `-2.md` and `-3.md`; the criteria ids are in `docs/reviews/ux-journey-audit-criteria.md`; the harness and its fidelity table are in `docs/reviews/ux-walk-harness.md`. Since the third part, the Lessons tab and lesson steps LS0 to LS5, the feedback lines that show what the tutor's help gave away (reveal adjudication stage 1b), append auto-apply (KX4), the Reader workbench, the phone redesign and the floor at mvp-0.84 landed, and none of them had been walked. Written 2026-12-09 on branch `ux/walks-round-4` (main `e286f8248b` merged in).

This round is the first on the owner's own material: backup copies of three of the owner's vaults and chapters from the owner's textbooks, on the live model routes (the phone on the fake model). It answers the owner's question that started it: "Should we run any additional UX personas with live ingestion samples from real vaults, or has this already been handled end to end?" The answer is in section 4.

## 1. How to read this

**The walks.** As before: an agent playing one person, given only that person's goals and the screen. They are private, under the gitignored `fixtures-local/ux-walks/round4/`, cited as "walk #step". The material is named by the round's neutral labels only: vault-X, vault-L and vault-P are the owner's three vaults (at mvp-0.87, migration 282; the code's head was 283, so each copy migrated when it first opened); book-A, book-C and paper-A are a textbook chapter of 24 pages, a textbook chapter of 14 pages and an 11-page paper; exam-A and exam-A-sol a past midterm of 4 pages and its solutions; notes-A three LaTeX files of worked solutions and their compiled PDF (23 pages). Times written "m:ss" are from the moment the source was added, read from each walk vault's `ingest_jobs`, `model_call_receipts`, `practice_attempts` and `lesson_turns` with read-only connections: counts and times only.

| Walk | Person | Start | Models | Steps | How it ended |
|---|---|---|---|---|---|
| exam-r4 | exam student, midterm in two weeks, one evening | empty install; adds book-A §5.1–5.3, exam-A, exam-A-sol | live | 308 | four goals done, three partly, two given up (the exam date, sitting the past midterm). The chapter's first build was refused at 14:06 and got ready at 28:59 only through "Under the hood"; the only practice came from a lesson (first answer at 37:22) |
| beginner-r4 | career changer with no statistics, a wish in their own words | empty install; adds book-C §2.1–2.3 | live | 199 | the wish was never saved; Today asked to read three sections further; practice only from a lesson (first answer at 18:48); "the best part of the evening" was the teacher's correction |
| retainer-r4 | open-ended reader, ten minutes a day | copy of vault-X; adds paper-A | live | 146 | one answer graded, one grade never shown; no highlight found; the paper added, its questions undone, the paper still there |
| returner-r4 | back after 126 days, wants chapter 2 by January | copy of vault-L (migration 283 at open) | live | 119 | three right answers; the old goal never found; "192855 minutes this session" on the last screen |
| expert-r4 | quant researcher before interviews | copy of vault-P | live | 162 | "I know this" understood; "↑ harder" ended in "needs review"; the problem set and recitation notes unusable |
| notes-r4 | maths student with own LaTeX solutions | empty install; adds one .tex file, then notes-A's PDF | live | 139 | no question in the walk; "ready for questions in about 249 min" |
| phone-r4 | daily user on a train, ten minutes | copy of vault-X, the phone | **fake** | 67 | no answer graded ("waiting for your OK"); locked out at #50 by the phone's Back |
| lesson-r4-base | learns best when taught; five unfinished lessons | copy of vault-X | live | 121 | finished a lesson for the first time; "Teach me this" taught another topic |

"Live" means the owner's ChatGPT plan for serving, the owner's Perplexity profile for the eight Decider tasks and OpenRouter for embeddings: every route but the opt-in question classifier `ready` in each live walk's `routes.json`. This is the first round in which the Decider and the embedding routes were reachable (the third part had them unreachable throughout). The PDFs were read by the hosted text recognition (`zai-glm-ocr` receipts in exam-r4, beginner-r4, retainer-r4 and notes-r4, after the one-time OK on the book's card), not by Marker.

**The round's limits.**

- The phone ran on the fake model (the harness refuses a live phone walk): its grades and words are faked; its screens and journeys are real.
- No EPUB (the books directory has none). No owner's own notes: notes-A is a third-party solutions repository standing in for them.
- Not reached: **append auto-apply of new questions** (retainer-r4's paper went in through "+ Add", which makes a new subject per source, so no append ran; its build was then cancelled by "Undo this paper's questions" at 4 of 31 windows); **the lesson recovery states** (the busy refusal, the recovery panel, "A lesson you started didn't open": lesson-r4-base typed during "The teacher is writing…" and left mid-reply, and nothing refused or needed recovery; the provoked case is wave 2's); **the phone's Read, Capture and Progress** (the Back lock-out at #50, and `scroll` failing before that).
- The walkers' clock is the walk's: every walk ran in the evening, west of UTC, which matters for one finding (UX-151).

**What is the harness, not LearnLoop.** Each suspected artifact was checked against the code and the walk logs.

| Suspect | Verdict | Evidence |
|---|---|---|
| (a) The Reader "would not scroll" (exam-r4 #49-68, notes-r4 #53-61; beginner-r4 #78-94 "a few lines and then stopped") versus "the Reader shows one section at a time" (beginner-r4 #110) | **The harness**, with one LearnLoop defect underneath (UX-147). The desktop `scroll` turns the wheel at the centre of the viewport (`driver.py` `scroll`); on a desk the book window fills the left half, and the centre (690, 440) falls on the window's frame just right of its text column (exam-r4 #67's screenshot: the column ends at about x 688), where no scroll container is. `--in` needs a numbered element, and the walkers aimed it at a control in the window's header (exam-r4 #68, beginner-r4 #78) or at the window's name (notes-r4 #59); the observation announces "More below in “…, <section>” (scroll down)" for a region it gives no number. The plain wheel is the window's own (`DeskShell.tsx` `onWheel` returns without `preventDefault` for a plain scroll), so a person's wheel over the text scrolls it. **Not one section at a time**: one scroll region held the chapter opener and §5.1 (exam-r4 #67) and the region's name follows the reading marker (`ScopedSource.tsx`, the body's `aria-label`). PageDown after clicking in the text did nothing in both walks (beginner-r4 #90-94): that part is LearnLoop's (UX-147) |
| The consequence of (a) | **Changes three findings.** The first questions of a part-read section need passages the learner's own scrolling has seen (`useReadingProgress.ts`: a jump "keeps nothing"; `reader/part_read.py`: a topic qualifies when every passage it cites is seen). exam-r4 and notes-r4 recorded **0** seen passages, beginner-r4 **4** (`reader_seen_spans`). So "Read … for your first questions" and "Read as far as …" (UX-131) are mostly the harness's in this round; no section question was written in any of the three new-book walks |
| (b) The phone: Back to the pairing page and "Pairing failed" (phone-r4 #49-67) | **LearnLoop's**; the harness made it a lock-out. The pairing page removes its secret from the address as it loads (`static/pair.js`: `history.replaceState(null, "", "/pair")`), and the app never adds a history entry ("Mirror the view without adding history: the app has no browser chrome to go back with", `shell/navigation.ts`), so the browser's Back returns to `/pair`, where Pair without a code fails with "Pairing failed. Run pair again on the desktop." The device stays paired (its token is in IndexedDB, `store/credential.ts`), but nothing on `/pair` leads back to `/app/`. A person could type the address or use a home-screen icon; the walker had neither. UX-161 |
| (b) Submit answering "LearnLoop is waiting for your OK before it uses AI." with no OK control (phone-r4 #20-41) | **The waiting is the harness's; the dead end is LearnLoop's.** The OK is `[ai.consent.model_use]` in the library's `learnloop.toml` or this machine's `ai_defaults.toml` (`ai/model_use.py`). vault-X's copy holds only the two whole-file OKs, and the walk's own machine config (fake route) holds none, so every model request waited. Whether the owner's real machine config holds the OK was not checked (the rules forbid reading it). Any phone on a library and machine without the OK gets the same screen: the question screen prints the host's message (`practice/QuestionScreen.tsx`, `setFailure(command)` then `failure.message`), while the Reader's selection sheet already says "…Say OK on your desktop. Nothing was sent." (`WAITING_COPY.aiOkOnDesktop`). UX-162 |
| (c) The phone host refusing an unmigrated vault (seen while preparing the phone walk) | **LearnLoop's, by design, and not learner-visible in the walk.** `learnloop_mobile/host.py` `attach` raises `SchemaMismatch` ("open the desktop app or run learnloop doctor --fix-state … once to migrate") unless the database holds exactly the code's migrations; the host never migrates. A harness gap: `start.py --phone --from copy` does not migrate the copy first. Worth knowing outside the harness: after an update that adds a migration, a phone host left running stays down until the desktop opens the vault |
| (d) "192855 minutes this session · 5 questions" (returner-r4 #115) | **LearnLoop's.** The session row the walk ended was started in July and resumed after 126 days (vault-L copy: `sessions.started_at` in July, `ended_at` the walk's); `SessionFinishHud.sessionLengthLine` subtracts the two. UX-146 |
| (e) Misclicks from layout shift (beginner-r4 #127, #166; lesson-r4-base #87) | **The harness**, over a real shift. The click is by element reference from the latest observation (`driver.py` `click`); the walkers clicked a number read before the screen changed: at #126 a "skip" was inserted before "Begin ↵" ([25] was Begin at #125, skip at #126), and after typing, "How sure are you?" took the number Submit had. The shift itself is LearnLoop's in the lesson (UX-138) |
| "Something else is covering that spot" (exam-r4 #95, beginner-r4 #21, #67, #75, #189, #193, expert-r4 #126) | **Undetermined.** chromedriver's "element click intercepted": something overlapped the target at click time (the key bar or the companion chip are candidates). Check in the real window |
| The walkers' `report.md` writes "refused" | The harness's instruction to return findings as text; the reports in the walk folders are that returned text |

The harness's phone `scroll` is fixed in this branch (`361162a1ed`: a one-finger swipe on the phone, since chromedriver answers "invalid argument" to wheel input under touch emulation; a test in `tests/test_ux_walk_harness.py`). The desktop's scroll target (a) is not: it is the first thing to fix before a re-walk (section 5, stage 0).

---

## 2. Findings

Severity as before: **S1** the journey cannot be finished, or the screen misleads about evidence; **S2** it finishes only after a long detour or a guess; **S3** friction. Kind: **defect** (works against its own design), **missing capability**, **wording**, or **design question** for the owner. Each was checked against the existing ledger rows and audit findings first; where one covers it, it is cited and updated instead of a new id. Causes were read on this branch (main `e286f8248b`).

### 2.1 First build and first questions on real material

**UX-128 (S1, defect). A 24-page chapter cannot get ready for questions with the default budget.** exam-r4: the build ran for 14 minutes with honest progress ("11 of 36 parts read", #87), then "Couldn't get “…” ready for questions, after trying twice. Try again, or keep reading: nothing is lost." (#116). "Try again" on Today showed no change (#118-119); "Retry" in the Library failed within seconds (#124); the reason was only on "Under the hood": "…needs about 84778 input tokens, over the total-input ceiling of 48000" (#130). A "retry synthesis" control with 100000 already filled in worked, about twelve minutes later (#133-151). Expected: the book gets ready, or a plain reason and one button. Cause: section 3.2. notes-r4's 23-page PDF (49 windows) was on the same path when the walk ended (28 of 49 windows read). The owner's own vaults use 12 to 15 pages per source, which is why this was never met there.

**UX-129 (S2, defect). The build's estimate multiplies a whole build by the section count.** notes-r4: "1 of 50 steps done · usually about 249 min" (#68) and, at the end, "ready for questions in about 249 min" (#139), for 23 pages; the person had forty minutes. Cause: `content/pipeline/add_source.py` `build_minutes_measured` takes each past build's time per section in its scope; the library's only finished build was the one-file .tex source (one section, 5.1 minutes, most of it the synthesis call that does not grow with sections), so the rate was 5.1 minutes per section, times the PDF's 49 sections (units in the build's scope). Verified: 5.08 × 49 = 249.

**UX-130 (S2, wording). "Check what I already know" says the learner has seen every question when none exists.** "Nothing to ask yet on “…”: it has no question you haven't already seen. Nothing was changed." (exam-r4 #165, beginner-r4 #135, where it showed under the inspector dialog and the person read it as "nothing happened"). Both vaults held **no question at all** at that moment: their first question files were written three and five minutes later, by lessons (exam-r4's at 04:10 after #165 at 04:06; beginner-r4's at 05:14 after #135 at 05:09, walk clock in UTC), and every question either vault ever held was a lesson's. Cause: `copy/refusals.ts` `quickCheckNothingToAsk` gives one sentence for "none written yet" and "all answered before" (its comment names both). UX-18's sentence, now met in its other case.

**UX-131 (S2, design question; mostly the harness in this round). The first questions wait for passages the person has not been seen reading.** beginner-r4: "still writing… 9 of 10 steps done" (#116), then "Read as far as …" a heading three sections past the one read (#123); "Keep going" offered the section already read (#125). exam-r4, after its build: "Read “…” for your first questions" (#151) to someone who had read most of §5.1 by search. notes-r4: "Questions are written from the parts you read" and, from "Get the whole book ready for questions", "All of this book is already being got ready for questions. Questions are written from the parts you read." (#36, #41, #68). Causes: (1) the harness (section 1: 0, 0 and 4 seen passages); (2) by design, a jump keeps nothing, so reading by search or by clicking through counts as no reading (`useReadingProgress.ts`); (3) by design, a topic qualifies only when every passage it cites is seen, its facets' citations included, across sections (`reader/part_read.py` `TopicCoverage.qualifies`), so a topic that cites the third section holds the first section's questions back. Not settled: how often (3) holds back a fully read section with real scrolling. Owner decision: whether a topic's own references (priority 0) suffice for its first set (section 5). Strengthens F44.

**UX-54, updated (the queue).** A short step still waits behind a long model step on real material: exam-r4's past exam and its solutions (imports of about three seconds each) were queued from 1:17 and 1:34 to 14:06, behind the chapter's inventory; notes-r4's "add this exercise to practice" (#120) queued a `reader_exercise_import` behind a running 49-window inventory, never ran, and the screen said nothing. The words were fixed in the third part's round; the queue is still open.

### 2.2 The lesson

Practice on a new book came only from lessons in this round (exam-r4, beginner-r4); lessons carried the round. Their teaching was the best-rated thing in four walks (section 2.10).

**UX-132 (S2, defect). After "I couldn't prepare that question, so the lesson goes on without it." the lesson waits for the learner, and nothing says so.** exam-r4 #174 and #188, beginner-r4 #146-151 (50 seconds of nothing until the person typed), lesson-r4-base #5 ("It wasn't clear whose turn it was"). lesson-r4-base's lesson had stopped at the same line in the owner's own session the day before the copy was made: the refusal, then no turn until the walk's reply. Cause: section 3.3.

**UX-133 (S2, design question). "Teach me this" on feedback teaches the answer's topic as filed, not what was missed.** lesson-r4-base: after a wrong answer on one idea, "Teach me this ▸" waited about 80 seconds and opened a lesson on the topic the question is filed under (#57-60), whose name does not describe the question (the same mismatch shows on the question screen: #48; phone-r4 #16). The person typed what they wanted and the teacher switched (#64), but the lesson keeps the first title and "from a topic you picked" on Today and in Lessons (#68, #116). Cause: `screens/FeedbackScreen.tsx` `teachMe` opens `{ entry: "learning_object", learningObjectIds: [bundle.learningObjectId] }`; the missed rubric lines are not passed. Why a question is filed under a topic whose name does not fit it (a vault-X question) was not established. Owner decision: section 5.

**UX-134 (S2, defect). The step counter stays at "step 1".** lesson-r4-base: Lessons said "step 1 of 4" while on step 2 (#15); the header went back to "step 1 of 4" after a return (#17); "Step 1 of 4" on the last step and on the finished screen (#92-114); four of Today's five lesson lines read "step 1 of …" (retainer-r4 #33). Cause, verified in the lesson's turns: `teacher/service.py` `lesson_step` returns the first node that is `upcoming`, and a node is `visited` only through a check or a landing (`_plan_positions`). The lesson's first node was taught by a reply, never by a check, so it stays upcoming and pins the counter at 1 through the close.

**UX-135 (S2, wording). A finished lesson's "what next" is one unlabelled sentence per later check.** lesson-r4-base #114: "No cold check this time: a lesson reply covered the answer to this question.", "A cold check comes in about 9 days. …", "A cold check is being written. It comes in about 9 days; …" and "No cold check this time: it couldn’t be set." — "I can't tell whether something is coming in 9 days". exam-r4 #254 the same kind; the Lessons tab's finished rows repeat them (#3). Cause: `screens/LessonView.tsx` `delayedCheckWords` is right for each check, but the list names neither the step nor the topic each one is for.

**UX-136 (S3, design question). "I already know this part" in a lesson costs two more checks.** lesson-r4-base #39-85: the teacher agreed and still posed the check; the answer was "partly right" for leaving out a word the person had written one message earlier (#81), then a second check on the same step (#85). Owner decision: section 5.

**UX-137 (S3, wording). A check withdrawn by the teacher's own reply reads as the learner's fault.** "That reply gave the check's answer away, so the check was withdrawn; it doesn't count either way" (exam-r4 #229-232, after asking for a hint; lesson-r4-base #20, after asking a question). Both persons thought their question had done it; the teacher's reply had. Nothing said beforehand that asking could withdraw the check.

**UX-138 (S3, defect). In a lesson, the confidence row appears above Submit once the answer has text.** beginner-r4 #166, lesson-r4-base #87 (the walkers' clicks landed on "1"). Cause: `screens/LessonView.tsx` renders "How sure are you?" between the answer and Submit in its three answer forms (the check, the quick question, the windowed form). UX-67 placed the control under Submit on the practice screen ("nothing that appears while the learner types appears above Submit"); the lesson did not get the rule.

**UX-139 (S3, wording). Enter does not send a lesson reply.** exam-r4 #170-171, beginner-r4 #151, lesson-r4-base #7: each person pressed Enter, waited, and found Send. Nothing on the reply box says how to send from the keyboard.

### 2.3 Grading and feedback

**UX-140 (S1, defect). A half point is rounded into a whole one: 3.5 of 4 is stored and shown as 4 of 4, "Right".** returner-r4 #81-82: "4 / 4" at the top, one line "0.5 / 1.0" below it; expert-r4 #96-103: "Right" above half-credit criteria. Both attempts are stored with `rubric_score` 4 and correctness 1.0 while their criteria sum to 3.5. Cause, verified: `attempts/grading.py` line 893, `derived_score = int(round(sum(evidence.points_awarded …)))`. Python rounds halves to even, so 3.5 becomes 4 and 2.5 becomes 2. In vault-X's history 3 of 26 blind grades were rounded (1 up, 2 down). This changes persisted evidence (correctness, the scheduler's input), so its fix follows `docs/algorithm-change-playbook.md`.

**UX-141 (S2, defect). A grader's one-character copying slip reaches the learner as an error.** returner-r4 #70: the first Submit returned "Grading practice_item_id … does not match …" (two identifiers differing by one character); the person dismissed it and submitted again, which worked (#71). Cause: section 3.1.

**UX-142 (S2, defect). An answer in a diagnostic block whose feedback is deferred can end on Today with no grade and no word.** retainer-r4 #32-34: "◐ Checking your answer…", then Today; "Active Recall 2 / 3" moved; the grade was never shown. Cause: section 3.4.

**UX-143 (S2, design question). The help lines say "with help" about help that decided nothing, credit a "free" question, and leave out the hint taken.** expert-r4: before submitting, the help line read "a clarification (free) · a question (counts as a hint) · a hint (L3)" (#90-95); the feedback then said "◌ with some help: the tutor's whole reply at 10:06 PM showed you part of this step", quoting the reply to the free question, which repeated an edge case the person had raised, and "The tutor's reply at 10:07 PM didn't give any of this answer away." about the counted one; the hint actually used was not mentioned (#103). retainer-r4: "Counted as practice with help: the tutor had already shown part of this answer." with "help used: nothing yet" above it (#14, #18); the reason came later: "LearnLoop couldn't tell what the tutor's reply at Dec 7, 07:38 PM gave away (what it showed wasn't kept), so that reply was read by the words it shares with the full answer." (#23). returner-r4: a hint used and the feedback silent about it (#81); only the session end said "(with help)" (#115). Cause: section 3.6. Strengthens O6 and O11; the owner's choice 1 in the stage 1b record is the decision.

### 2.4 Goals and time

**UX-144 (S1, missing capability, with a false pointer). There is no way to set a goal, and the app says "set one in Goals".** The workbench's "◎ set a goal" says only "no active goal yet · set one in Goals" (exam-r4 #18, beginner-r4 #30, retainer-r4 #135). exam-r4 searched Today, the ⋯ menu, Progress, "+ Add", Lessons, ^K ("goal", "exam"), Settings and Progress's details (#3-28, #107-109); returner-r4 the same eight places (#19-41; ^K: "No command matches … start with >", #33); beginner-r4's wish became two topics through Lessons' "Learn something new" and no goal (#12-22). exam-r4 typed the date into the companion chat in the end (#272), and nothing kept it. Cause: section 3.5. The Goals place is a written spec (`spec_goals_place_v1.md`), not built. Supersedes, for the default shell, part 3's F46 and the earlier P2 evidence.

**UX-145 (S2, missing capability). The minutes chooser is tonight's session, not a daily amount, and the plan does not keep to it.** "Tuesday night: 10 m / 15 m / 25 m / 40 m / 60 m" (returner-r4 #98-104: 10 m gave 20, then 24 minutes; 15 m gave 14; nothing says whether it holds tomorrow). retainer-r4 chose 10 m: no response for seconds, then "Nothing planned for today" with the chooser gone (#3-6), then one 10-minute item (#9); after about three minutes "About 17 minutes planned past today's suggested time" (#24, #143). Load steering is a written spec (`spec_load_steering_v1.md`), not built. The loading state that reads "Nothing planned for today" is a defect inside it, fixed with UX-164's words. F4 and F40 strengthened: "what comes tomorrow" is now one line in some walks ("1 more question you answered comes back on 17 December", returner-r4 #115; "…comes back Thursday", retainer-r4 #6) and absent in exam-r4, beginner-r4 and notes-r4.

**UX-146 (S2, defect). A session left open months ago is resumed as the current one.** returner-r4 opened straight onto a question left open in July, before any word about the time away (#1-5); the session end said "192855 minutes this session · 5 questions" for three answers in about fifteen minutes (#115). Cause, verified in the vault copy: the July session row had no end and was continued; the session end's minutes are its `ended_at − started_at` and its questions every answer in that window (`SessionFinishHud.sessionLengthLine`). Where a stale open session should be closed (at open, or by an idle limit) was not traced.

### 2.5 The Reader

**UX-147 (S3, defect; confirm in the real window). Clicking in a book's text puts focus on the window's frame, so the keyboard cannot scroll the book.** beginner-r4 #90-94 (PageDown four times after clicking a sentence; "Focus: div"), exam-r4 #54. Cause: `screens/desks/DeskShell.tsx` gives each window pane `tabIndex={-1}`, so a click inside it focuses the pane, an ancestor of the text's scroll container; keyboard scrolling starts at the focused element and goes up, never down. WebKitGTK follows the same focus rules, but this was seen only in Chromium.

**UX-148 (S2, defect). "Highlight" is the last of about twenty actions, below the strip's fold.** retainer-r4 #50-91: the selection box "What do you want to do with this?" lists Understand, Apply, Consolidate, Transfer and Orient, in a strip "a few lines tall"; typing "highlight" did not bring it up (#55); a wrong click opened an illustration (#67). beginner-r4 #43-58 the same; both gave up marking. The "Mark" group exists, after Orient (`fixtures/readerIntentContract.ts`). In the PDF view a selection offers nothing (retainer-r4 #46, beginner-r4 #40). Strengthens F34 and F47.

**UX-149 (S2, defect). Escape in a pad throws away the line being written.** beginner-r4 #70-71: "esc puts it back" under the line; the person pressed Escape to finish and the note vanished; retainer-r4 #99 did not dare press it. Cause: `screens/desks/pads/PadStackWindow.tsx` `onEditorKey`: Escape restores the block as it was, and a new block (empty before) is removed. Words typed are lost by the key most people press to leave a box.

**UX-150 (S2, missing capability). What the learner wrote cannot be found again outside the book.** retainer-r4 looked in Library → "Notes & files" and found the vault's file tree ("vault.lock", "AGENTS.md", "proposals/") (#103); notes-r4 #3 the same when looking for a place for its own notes; older pad days show only "lift out" with no text (retainer-r4, report). Strengthens F47 and the Reader redo's search (P8).

**UX-151 (S3, defect). The running pad shows tomorrow's date in the evening.** retainer-r4 #98: "running · 9 Dec" under "TUE 8 DEC · TODAY". Cause: `PadStackWindow.tsx` `tabMeta` compares `pad.updatedAt.slice(0, 10)`, the UTC date, with the local day; west of UTC, after the evening's UTC midnight, the pad reads as from tomorrow.

**UX-152 (S3, defect; cause not traced). The book reopens at the PDF's first page.** exam-r4 #90 ("Continue reading" opened page 1 of the PDF; "the text" view was where the person had been), #273 (jumped to page 1 while the companion answered); notes-r4 #75 (the title named one exercise, the page showed the preface), #106-110.

**UX-153 (S3, defect; not traced). "Show suggestion" beside a note opens an empty quote and leaves a black bar.** beginner-r4 #83-88: "found by search, not checked" above two empty quote marks; after dismissing, a dark bar stayed over the note (screenshot #94).

**UX-154 (S3, wording). The companion's "accept" files the answer in a pad.** exam-r4 #277 ("Reply queued for running pad", for a two-week plan the person meant to adopt), notes-r4 #102 (meant as "keep my correction"); beginner-r4 #102 liked it once it saw what it did. The word promises more than the action.

Also strengthened: F26 (an answer out of view): expert-r4's tutor reply opened scrolled to its middle (#68-73).

### 2.6 Library and material

**UX-155 (S2, missing capability). A past exam, its solutions, a problem set and recitation notes can only be stored.** "A past exam or problem set, kept in your Library. It doesn't open in the Reader, and LearnLoop doesn't write questions from it." (exam-r4 #286, expert-r4 #110). exam-r4 could not sit exam-A or link exam-A-sol to it (#284-301; the companion answered "couldn't answer · Choose another passage and ask again", #301); expert-r4's recitation notes are filed the same way and cannot be read (#108-121). The checkbox "This is a past exam or problem set (no reading questions)" was "exactly what I wanted" (exam-r4 #10). The practice exam is in the course setup spec (`spec_course_setup_v1.md`), not built. SJ-4 open.

**UX-156 (S2, defect). "Undo this …'s questions" is the only way to remove a source, and it shows on sources that have none.** retainer-r4: Undo took the paper's questions back and left the paper at the top of the library (#116-124; the only "× delete" was on "Under the hood", inside a clickable row beside another book, #119-120); notes-r4 could not remove a stray one-file source (#17-42); expert-r4 found it beside "doesn't write questions from it" (#110). Cause: `components/BookCard.tsx` shows the button for every card with a subject, past exams included; the Library has no "Remove from library".

**UX-157 (S2, missing capability). A new source does not say what it added, and "+ Add" always makes a new subject.** retainer-r4: paper-A became its own subject, apart from the reading it belongs with (#111-118); nothing said what it added; "See how it was added and built" opened "Under the hood" (units, blocks, "bootstrap_synthesis", token bars; #118; also exam-r4 #127-133, notes-r4 #19-23). Because "+ Add" makes a subject per source (SJ-6), the append into an existing subject, and KX4's auto-apply with it, is not reachable from the ordinary add.

**UX-158 (S2, missing capability). LaTeX files go in as text, one file per source, with no word.** notes-r4: the chooser's "All files" let a .tex file through (#11-13); it opened with `\section`, `\begin{sol}` and the like as literal text and the author's own macros in red (#13-18); "Subject: …" named after the file (#17): three files would have been three subjects; the chooser takes one file, never a folder (#11). The own-notes spec (`spec_own_notes_sources_v1.md`) covers folders and the learner's wording; it is not built. A plain "LaTeX isn't read as LaTeX; add the compiled PDF" would have saved the detour.

**UX-159 (S3, missing capability). Own work is filed as a book, and nothing exports.** notes-r4 #131: "These pads have no writing that counts as your own words yet" while the whole PDF was the person's own write-up; no export in the ⋯ menu or Settings (#134-136). Part of the own-notes spec.

**UX-160 (S3, defect). A source card asks for an OK that has been given.** retainer-r4 #35, #114: "Questions wait for your OK · Give your OK" on a vault-X source while grading, the tutor and question writing worked in the same walk. Cause: the card reads the source's last build outcome (`waiting` / `needs_consent`, `content/pipeline/add_source.py` near line 3286) rather than the OK as it stands; whether giving the one OK plans such a build again was not established.

### 2.7 The phone

**UX-161 (S1, defect). The phone's Back leaves LearnLoop for the pairing page, which cannot get back in.** phone-r4 #49-67: Back went to "Pair this device"; Pair gave "Pairing failed. Run pair again on the desktop." (#53); Forward did nothing (#56); Back again reached the browser's new tab with a "Pair LearnLoop" tile leading to the same page (#59-65). The person concluded they were locked out until home. Cause: section 1 (b). Part 1's F11 (the pairing page after the scan) is the same page; this is its second failure.

**UX-162 (S2, defect). The phone's Submit can wait for an OK it gives no way to give.** phone-r4 #20-41: "LearnLoop is waiting for your OK before it uses AI." in red under the answer, four times; no control; Skip went to Today without a word (#42). Cause: section 1 (b). The answer was kept ("Resume your answer ▸", #27, #36), which is right.

**UX-163 (S3, design question). Phone Today on a lived-in vault.** Five full-width "Your lesson on … is open · continue it on your desktop" boxes fill the first screen (#5-6; the desktop's Today lists the same five as "Continue your lesson" rows, retainer-r4 #1, lesson-r4-base #1); the question served on the train asked for a whole code workflow (#45); "Continue it here" moved a desktop session to the phone while lessons cannot move (#11-13). Owner decision: one line for open lessons on the phone, and whether the phone's picks should prefer short answers.

### 2.8 Today's numbers that contradict each other

**UX-164 (S2, defect; causes not traced one by one).** One finding, the full list:

| Walk and step | What the screen said |
|---|---|
| returner-r4 #5-9, #98-115 | "8 minutes of the most useful questions", its split "about 3 + 7 min", "about 7 min … capped at 60% of today (6 min)" (#7); later 9, 20, 14, 9 and 24 minutes |
| returner-r4 #115 | "Catch-up done." and "Still due today: 21 questions." one after the other |
| returner-r4 #7, #12 | Progress: "Next to fade: <topic>, in about 59 days" (#12); Today: "starts with what faded most: <the same topic>" (#7) |
| returner-r4 #112 | "Across your active library, ~12% of concepts remain solid" after three right answers |
| beginner-r4 #195 | "~100% of concepts remain solid" after three answers, one partly right |
| retainer-r4 #24; lesson-r4-base #44 | "3-day streak" in the rings, "2 days in a row" (retainer-r4) and "1 day in a row · best 2" (lesson-r4-base) at the bottom |
| expert-r4 #49 | "Fading: <topic> … below what LearnLoop aims for you to recall" minutes after a 4 of 4 check on it |
| expert-r4 #124 | "Lately shown on your own: none yet" after four answers on its own |
| exam-r4 #256 | Progress "Not enough answers yet" after four answers (all in a lesson) |
| retainer-r4 #3-6 | "Nothing planned for today" while the plan was being redone after "10 m" |

Each is a different reader of a different number; together they are the returner's last screen, "the one I'd remember when deciding about tomorrow". The streak pair and "Nothing planned" while loading are small fixes; the catch-up figures need one source of minutes (load steering).

**UX-165 (S3, defect). "rest" looks switched on under "Pause / Rest Day".** Every Today in every desktop walk shows "rest" pressed (exam-r4 #3); four persons read it as being on a rest day (exam-r4, beginner-r4, retainer-r4 and returner-r4 reports). Cause: `screens/today/CalmDailyRings.tsx` pre-selects the pause reason "rest" with `aria-pressed` and an amber underline before any pause; the reason is a choice for a pause not yet taken.

### 2.9 Leaked internals

**UX-166 (S2, wording). One consolidated list.** O3 and H2; part 3's F38 and the "Progress in words" stage cleared many, and these remain or are new:

| Surface | Words (walk and step) | Where it comes from |
|---|---|---|
| Today's "why? → more ▸" | "This pick had a 18% chance. Receipt: learnloop router log --decision <id>" (returner-r4 #97) | `router/why.py` `mixture_workings`: UX-88's fix covered another path; this one still prints the chance, the CLI and an id |
| Feedback, lesson feedback, phone | "Router: no question · drawn by LLM · no question 77%, lesson 18%, ask now 5% · floor 2%" (retainer-r4 #23), "Router: can't ask · by the rules · can't ask 100%" (returner-r4 #75), lesson-r4-base #55, phone-r4 #13 | `followup_run/decision_view.py` (the line's own words) |
| Today's "Pick up a thread" | a `file:///…` address of the owner's machine as a question's place (retainer-r4 #33, lesson-r4-base #46) | `app/todayPlan.ts`: the place is `sourceCitation.label`, which for that source is its file address |
| Thread and source names | "primary:src…" (returner-r4 #5, expert-r4 #59, retainer-r4 #4) | not traced |
| The topic inspector | "Inspect lo_…", "CLI mirror", "knowledge_type conceptual_and_procedural", and the eight goal words Master / Learn / Keep / Light touch / Check once / Reference / Pause / Let go (exam-r4 #163, beginner-r4 #133, expert-r4 #9) | the inspector is where "I know this" and "Check what I already know" live |
| Grading error | "Grading practice_item_id … does not match …" (returner-r4 #70) | UX-141 |
| Teacher and lesson text | "[S8]", "[S66] [S67]" citation markers (exam-r4 #211, beginner-r4 #158, lesson-r4-base #5) | the teacher's source markers, unrendered |
| Feedback in the third person | "The learner …", "an earlier assisted attempt", "completion lapse", "divergences", "help used: a hint (L3)", "Failure of facet_… at procedure_execution" (returner-r4 #65-81, expert-r4 #103, retainer-r4 #23, lesson-r4-base #55) | model-written; the owner's open call from "Progress in words" |
| Progress, knowledge field | "facet_…", "stress 0.68", "Ready variance", "evidence mass", "Capability rim", "Recipe topology does not support an honest 3D field yet" (returner-r4 #16, expert-r4 #124) | the field view |
| "Changes to LearnLoop's picture of you" | "recalibration mvp-0.86 → mvp-0.87" lines (expert-r4 #138) | the changes log |
| Steering | "authoring an harder variant (interpret → execute)…", "variant needs review — see the Proposals screen" (expert-r4 #154-159) | UX-167 |
| "Under the hood" | "bootstrap_synthesis", "total-input ceiling", "synthesis shard", "canonical source", "exam seeding", "outline & select", "inventory window 2/31", "units · blocks" (exam-r4 #127-133, retainer-r4 #118, notes-r4 #19) | the only place a failed build says why (UX-128) |
| Library | "Notes & files": the vault's file tree (UX-150) | |
| The day's wrap-up | "Handle for tomorrow?" with the example "e.g., Check why the KL term drops in §10.1.2" (returner-r4 #112, beginner-r4 #127) | `screens/today/ZeroSighWrapUp.tsx` placeholder: a book the learner does not have |
| Today and the workbench | "Show Up: 60s to close", "Start 60s Ignition, pen-free", "2-Min Waiting Room" (phone), "28d · Gathering baseline", "rhythm rising", "crunch", "cold check", "desk", "new desk", "strip", "companion", "pads", "lift out", "open beside", "personalized ●", "z.ai (GLM-OCR)" (every walk's "words I did not understand") | the vocabulary, for the owner's naming pass |

**UX-167 (S2, defect). "↑ harder" runs for three minutes and ends on a screen the default shell does not show.** expert-r4 #152-162: the ⋯ on the card ("more for this question") offers reword, retire, easier, harder, I know this; "↑ harder" showed "authoring an harder variant (interpret → execute)…" for about three minutes, then "variant needs review — see the Proposals screen"; no harder question came, and the next one served was a special case of the exercise just solved in general. "Felt: easy" changed nothing visible. M5. The review route for a variant (why it was held) was not traced.

### 2.10 Design questions from the expert and the returner

**UX-168 (S3, design question). A perfect quick check does not let a topic be skipped; an untested "I know this" does.** expert-r4: 4 of 4 at 100 %, "not enough answers to skip it, so it starts as learning" (#45); one click on "I know this" for another topic: "assumed (not tested), first review 2026-12-23 is the check" (#51, #56). There is no "I know all of this" for a subject (#4-13); "Check once" checks "in 7 days" (#13). F28 and P14.

**UX-169 (S3, design question). The tutor keeps asking questions back when asked for a direct answer.** expert-r4 #64-81: "no Socratic questions, just state the proof route in 4-5 lines"; the reply was correct and still ended with a question. Honest about the books: "Your books don't cover this directly — this is LearnLoop's model's explanation".

**UX-170 (S3, design question). "Anything you'd like us to know?" goes nowhere the learner sees again.** returner-r4 #45-50, #104: the person wrote their aim and their ten minutes a day there; "This is only what you'd like to do next"; nothing referred to it later. `screens/today/SomethingElse.tsx` records it with the choice. With no goal entry (UX-144) it was the only box that took the person's words.

### 2.11 What worked (do not break)

- **Adding a real PDF.** One chooser; the chapter opened in the Reader in seconds with "Getting this PDF ready… available in a minute or two" (beginner-r4 #28, exam-r4 #15-16, notes-r4 #24); the hosted reading drew the chapter's matrices and displays properly (exam-r4 #67, notes-r4 #65) and kept the author's section and exercise labels (notes-r4 #64-77). The window title follows the exercise being read (notes-r4 #65, #77).
- **"/ find"** found definitions, theorems and exercises at once (exam-r4 #62-84, notes-r4 #62-64).
- **The past-exam checkbox** at "+ Add → More options" (exam-r4 #10).
- **Build progress you can follow**: "11 of 36 parts read", "Started 10 minutes ago · still writing" (exam-r4 #87).
- **The teacher.** In four walks the best moment: the exact first wrong line found and a fresh case to repair it (exam-r4 #209-218), a wrong denominator named for what it answers instead, then a new question (beginner-r4 #181-191), answers to the person's own questions tied back to earlier steps (lesson-r4-base #20, #104), a recap and a map at the start (#5), a clear summary at the close (#114).
- **The Lessons tab**: open lessons with "used yesterday" and where each came from (lesson-r4-base #3); "Your lesson is kept. It's on Today when you want it." and the return to the same place (#43, #73); "Look back ▸" (#119). Leaving while the teacher writes keeps the reply for the return (#15-20).
- **Hints** that ask back instead of telling (exam-r4 #227), a one-line first step (returner-r4 #65), a slip in an old draft caught in two sentences (expert-r4 #86), the "Writing a hint for your work… This can take up to half a minute" line with "use the item's hint instead", and the bigger-help buttons marked "Counts as worked help".
- **The grader** on real problems: the sign error and the "roughly equal" check (exam-r4 #209-211), the unshown support bound in a minimiser argument (expert-r4 #103), criteria with ticks and a full model answer.
- **Re-entry**: "Welcome back. A short catch-up today: 8 minutes of the most useful questions. Nothing else is waiting on you." and "You were away 126 days … The rest comes back over the next days, a little at a time." (returner-r4 #5-9); the pile behind "Open full plan". The upgraded vault (migration 283 at open) showed no sign of the upgrade, which is right.
- **"I know this"**: "assumed (not tested), first review 2026-12-23 is the check" (expert-r4 #51).
- **Ask and the companion**: a beginner's notation question answered plainly in 45 seconds (beginner-r4 #97-100); the paper connected to the earlier reading in 40 seconds (retainer-r4 #133); the thread kept under "Pick up a thread"; honest when the books do not cover it (expert-r4 #64).
- **The reader's "Last time here · Mon 7 Dec · about 10 min · continue at …"** (retainer-r4 #39).
- **The phone**: "A session is open elsewhere … Continue it here" (#11-13), "Resume your answer ▸" with the text kept word for word (#27, #36), the math keys above the keyboard, the Display sheet (#29-35), and the honest "continue it on your desktop" for lessons.
- **Waiting lines** everywhere the walkers waited ("◐ Checking your answer… This can take a minute.", "The teacher is writing… This can take a minute or two", "◐ Working on an answer…").

---

## 3. Root causes of the most harmful findings

Read-only; "verified" means seen in the code and in the walk's data, "inferred" means read from the code without a walk record that proves it.

### 3.1 The grading identifier mismatch (UX-141)

The blind grader's answer must echo `attempt_id` and `practice_item_id` (`attempts/blind_grading.py` `validate_blind_grading_proposal` → `attempts/grading.py` `validate_codex_grading_proposal`, lines 850-853), and a mismatch raises `GradingValidationError`. `attempts/attempts.py` `_complete_blind_graded_attempt` turns it into `AttemptValidationError(str(exc))`, rejects the paid result and does not ask again, so the learner sees the raw message with both identifiers. **Verified** in returner-r4's receipts: two `blind_grading` calls, both completed by the provider; the first answer's `practice_item_id` has the right length and differs from the item's in exactly one character (that string does not occur in its input); the second answer copied it right and was kept. The hint before it was not a cause (the persona's guess). The service already knows both identifiers; echoing them only tests the model's copying of a 26-character identifier.

### 3.2 The synthesis input ceiling (UX-128)

`config/schema.py`: `synthesis_shard_input_tokens = 40000`, `synthesis_total_input_ceiling = 48000`, `synthesis_output_tokens = 16000`. The ceiling is one shard plus 8,000 of fixed room (the comment on `append_input_ceiling` says so), so a first build has room for one base pass. `content/synthesis/source_set_synthesis.py` `_SynthesisBudget.check_base_passes` sums the input of every base pass no checkpoint answers, each counted as a full request (instructions, schema, brief, registry index and its shard's inventories), and refuses before any call when the sum is over the ceiling. **Verified** in exam-r4: 36 inventory windows (14 minutes); the refusal at about 84,778 input tokens, i.e. two base passes; no synthesis receipt before the retry; the job's `attempt_count` 4 (the automatic retry and the Library's Retry repeat a refusal that no retry can pass, since nothing about the budget changes; "after trying twice" is honest and useless). The retry that worked is "Under the hood"'s: `components/IngestActivity.tsx` suggests `max(100_000, 2 × the inventories' output estimate rounded up to 10,000)` and also raises the shard output to 32,000 and the total output to 96,000. It then ran two passes (6.8 and 4.7 minutes). **What a chapter needs**, from this round: 14 pages (9 windows, beginner-r4) fit; 24 pages (36 windows) need about 85,000 input over two passes, and more than 16,000 output; 23 dense pages of solutions (49 windows, notes-r4) would need more. The ceiling is a spend guard on a subscription route (cost recorded as 0); whether it should scale with the scope or ask is the owner's decision (section 5).

### 3.3 The lesson's "couldn't prepare that question" stall (UX-132)

The teacher serves a quick question (`serve_probe`); a background job authors it (`followup_run/lesson_probe.py` `run`); if no question passes, `teacher/probes.py` `record_refused` writes a `probe_refused` turn, and the screen shows "I couldn't prepare that question, so the lesson goes on without it." (`teacher/service.py` `_te2_feed_entry`). "The teacher is told" means the refusal is in the transcript at the teacher's next turn; nothing asks for that turn. **Verified** in the turns of exam-r4 (twice) and beginner-r4: `serve_probe`, `probe_refused` 13 to 22 seconds later, then nothing until the next `learner_reply`, 36 seconds to 2 minutes later; in lesson-r4-base's copy the same pair (18 seconds apart) from the owner's session the day before, then nothing until the walk's reply 27 hours later. The refusals' reason is `not_admitted` each time (four of four), after an authoring call that completed; `not_admitted` covers four different checks in `run` (topic missing, template or card, `check_output`, `persist_item`), and which one refused is not recorded, so **why** the first question failed in each of these lessons was not established. Inferred: on a new library the topic's card or template is thin, or the screening rejects questions that repeat the lesson's own words.

### 3.4 The grade never shown (UX-142)

`screens/PracticeScreen.tsx`, after a submit: if the result reports `probeEpisode.feedbackDeferred` (a diagnostic block still measuring), it asks for the block's next question (`app/routerDecisionPoll.ts` `nextDiagnosticItem`); when there is none active, it calls `onBack()`. The grade waits for the block's end (`probeBlockEnd` → the unified review), which this answer did not bring. **Verified** in retainer-r4: the attempt stored at 04:40:54, correct; the bridge log shows `submit_attempt`, then at once `get_next_probe_item` (called only on this path; after the first answer the app called `get_feedback` instead), then Today's reads, and no feedback read. The screen said nothing about a withheld grade.

### 3.5 "Set one in Goals" (UX-144)

`screens/desks/goal/GoalBand.tsx` renders "no active goal yet · set one in Goals" as plain text. No place named Goals exists (`spec_goals_place_v1.md` is a draft). The goal wizard (`components/GoalWizard.tsx`) opens from three places only: the classic Today (`screens/TodayScreen.tsx`), "New library…" (`NewVaultWizard`), and, on the default Today, an existing goal's card (`screens/today/TodayPlace.tsx`, `GoalCard … onNewGoal`), which renders only when a primary goal exists. The palette has no goal command. **Verified** by reading; the walks agree (exam-r4, returner-r4, retainer-r4, beginner-r4). So in the default shell a library with no active goal has no way to make one, three walks were told to go somewhere that is not there, and a fourth (returner-r4) searched eight places for its old goal. The Reader that preceded the workbench had "learning this for something?" (part 3's student-3 used it); the workbench's band kept the wording and lost the control.

### 3.6 The reveal attribution (UX-143)

Two independent judgments meet on the feedback screen. Before submit, the learner's question to the tutor is classified as "a clarification (free)" or "a question (counts as a hint)" (`PracticeScreen.tsx`, the help line from `hintEquivalent`). After each reply is shown, stage 1a's Decider judges the reply's text against each rubric criterion (`reveal_verdicts`), and stage 1b prints what it judged (`app/helpReveals.ts`). **Verified** in expert-r4's `reveal_verdicts`: the reply at 10:06 PM was judged `partial` on one criterion with a quote spanning its whole text (offsets 0 to 546 of 546), hence "the tutor's whole reply … showed you part of this step"; the reply at 10:07 PM was judged to show nothing. The attempt is not primed (`primed` 0): a partial verdict decides nothing (owner, Dec 6), yet the line begins "◌ with some help", which the person read as being charged with help. Inferred: the judged criterion is the edge case the person raised; the judge sees the reply, not who raised the point. The hint is not in the lines because stage 1b covers tutor replies only (hints are a later stage of the design). retainer-r4's "Counted as practice with help" came from the count, not a verdict: replies shown on Dec 7, before their judgment input was recorded ("what it showed wasn't kept"), on the same question, in the attempt's window across days, while the pre-submit line counts only this visit's help ("help used: nothing yet").

### 3.7 And one more: the rounding (UX-140)

Not on the list asked for, and the most consequential new defect: `attempts/grading.py` line 893 rounds the criteria's sum to an integer with Python's round-half-to-even, and `rubric_score` is an integer. **Verified** in two of this round's grades and three of vault-X's 26 earlier blind grades.

---

## 4. The owner's question: real material end to end

"Should we run any additional UX personas with live ingestion samples from real vaults, or has this already been handled end to end?" **It had not been handled end to end, and it is not yet: this round is the first that did it, and it found the biggest real-material failure so far (UX-128).** Per journey, on real material today:

| Journey | End to end today? | What holds it |
|---|---|---|
| Add a real PDF chapter and read it | **Yes** (hosted text recognition: math drawn, labels kept, open in seconds) | Marker inside a walk was not tried; the desktop scroll was not exercised by the harness |
| A chapter of up to about 15 pages gets ready for questions | **Yes** (beginner-r4: 10:29) | the build's minutes (UX-129) |
| A chapter of 20 to 30 pages gets ready | **No** by default (UX-128); yes through "Under the hood" | the input ceiling |
| First questions from what was read | **Not shown** on real material: 0 section questions in three new-book walks | the harness's scroll (section 1), then UX-131's rule |
| Practice on a lived-in vault's own questions (graded on the live route) | **Yes**, and well (returner-r4, expert-r4, retainer-r4) | UX-140 rounding, UX-141 identifier echo, UX-142 a lost grade |
| Lessons on real material (from a miss, from a topic, continuing an old one) | **Yes**: a lesson finished for the first time (lesson-r4-base); lessons were the only practice on new books | UX-132 to UX-135 |
| Help before submit and what feedback says about it | **Partly**: the lines appear on the live Decider; their attribution misleads (UX-143) | owner's wording decision |
| Re-entry on an upgraded vault | **Yes** (migration at open unseen, the welcome back) | UX-146, UX-164 |
| Say a goal or an exam date | **No** (UX-144) | |
| A daily amount; what comes tomorrow | **Partly** (one line sometimes) | UX-145, F40 |
| Use a past exam and its solutions | **No** (UX-155) | course setup spec |
| Own notes (LaTeX, a folder, own words, export) | **No** (UX-158, UX-159) | own-notes spec |
| Add a paper into an existing subject; auto-apply; Undo | **Not reached**: "+ Add" makes a new subject (UX-157) | |
| The phone on a lived-in vault | **Partly**, on the fake model: Today, a question, a kept answer; no grade (UX-162); Back locks out (UX-161); Read, Capture, Progress not reached | |

**Recommendation: yes, run more real-material walks, after stage 0 and stages 1 to 3 of section 5,** and make them the standing check for anything that touches ingestion or the first evening: the sample web chapter of the earlier rounds is about one shard and hides the ceiling. Specifically: a 20 to 30-page chapter (book-A again) after UX-128; an append of paper-A into vault-X's own subject (the KX4 journey this round could not reach); the phone on the live route once UX-161 and UX-162 are fixed; an EPUB when one exists; the owner's own notes when the owner agrees.

---

## 5. Fix stages

Ranked by harm per effort. Sizes: S about a day, M two to four days, L a week or more.

### 5.1 Defects to fix now

| # | Stage | Closes | Size | Owner decision first |
|---|---|---|---|---|
| 0 | **The harness's desktop scroll** (before any re-walk): `scroll` without `--in` turns the wheel over the region the observation names, or `--in` takes a region's name; a test | section 1 (a) | S | no |
| 1 | **Real-material defects, round 4** (frontend, small sidecar reads): the goal band opens the existing goal wizard and Today offers "Set a goal" with none (UX-144's first half); the stall after a refused question (UX-132: start the teacher's turn, or a "Go on" control); the lost grade (UX-142: show the grade, or say it comes at the block's end); the identifier echo (UX-141: fill the identifiers from the request, or re-ask once, never show them); the step counter (UX-134); the labelled "what next" (UX-135); the estimate (UX-129: a per-window rate, the synthesis as a fixed part); "nothing to ask" in its two cases (UX-130); the resumed session (UX-146); Escape in a pad (UX-149); the pad's date (UX-151); Undo on cards with no questions and a "Remove from library" (UX-156); the phone's OK words (UX-162: `WAITING_COPY.aiOkOnDesktop` on the question screen); "rest" not pre-pressed (UX-165); the lesson's confidence row under Submit (UX-138); the stale OK card (UX-160); the streak pair and "Nothing planned" while loading (UX-164's two small rows); the withdrawn check's words (UX-137); Enter in a lesson (UX-139: say the key); the companion's "accept" label (UX-154); the leaked internals that are bugs, not names (UX-166: the router receipt, the `file:///` place, "primary:src…", the "[S8]" markers, the placeholder about a book the learner lacks, the inspector's ids) | M (about twenty small fixes) | no |
| 2 | **Scores that add up** (UX-140): the grade from the exact sum; a tag under the playbook, with the upgrade row and its test | UX-140 | S-M | **yes**: how a half point is stored and read. Recommended: keep the exact sum (a real-valued score), correctness its fraction; read stored integer scores as they are, and say so in the landing note |
| 3 | **A real chapter gets ready** (UX-128, with UX-54's queue): the ceiling scales with the scope's base passes on the subscription route; Retry uses what the refusal says is needed; the refusal in plain words with one button; a short step ahead of a long one | UX-128, UX-54 | M | **yes**: the spend guard. Recommended: on the subscription plan, admit the base passes a scope needs up to a hard cap of about 200,000 input tokens per build, and ask once (in words, with the size) above it or on a metered route |
| 4 | **The phone gets back in** (UX-161): the pairing page offers "Open LearnLoop" to a device that is already paired, and says what to do when its link was used; the app keeps one history entry so the browser's Back stays inside it | UX-161, F11's second half | S | no (the host-side change the earlier stage 4b waited for) |
| 5 | **Keyboard scrolling in the workbench** (UX-147): focus the text's scroll container on a click in it; confirm in the real window with UX-152's lost place | UX-147, UX-152 | S | no |
| 6 | **The highlight within reach** (UX-148): "highlight" and "note" first in the selection box, the list filtered by what is typed, a selection in the PDF view offering the same | UX-148, UX-153 | S-M | no (the Reader workbench's own spec decides the order; this is its default) |

### 5.2 Capabilities to design

Each needs the owner first; the recommended default is given.

| Capability | Findings | Decision and recommended default |
|---|---|---|
| A Goals place | UX-144 (second half), UX-170 | Build `spec_goals_place_v1.md`'s GP0 to GP6 next among the specs: it is the only S1 that stage 1 cannot close. Default: the goal box accepts a sentence with a date ("a midterm on <date> covering <chapter>") and shows the goal on Today |
| A daily amount and tomorrow | UX-145, UX-164 (the catch-up figures), F40 | Build `spec_load_steering_v1.md`. Default: the minutes chooser becomes "each day" with tonight as an override; one source of minutes for every line |
| The practice exam and its solutions | UX-155 | Build `spec_course_setup_v1.md`'s sitting of a stored exam; default: a past exam can be opened and sat timed, graded against a linked solutions file |
| Own notes as sources | UX-158, UX-159 | Build `spec_own_notes_sources_v1.md`; until then, the plain sentence for .tex (stage 1 can carry it) |
| What a new source added; adding into a subject | UX-157 | Default: a one-line report after a build ("12 topics, 3 join your existing <subject>"), and "+ Add" offering the current subject, which makes the append (and KX4's auto-apply) reachable |
| "Teach me this" aimed at the miss | UX-133 | Default: the lesson opens on the missed rubric lines' facets, titled by them |
| Help lines | UX-143 | Default: a partial verdict that decided nothing shows in details only, worded "touched on this step", never "with help"; a "free" question's reply is never quoted as help on the main screen; earlier days' replies counted by words say their day in the top line |
| First questions for topics across sections | UX-131 | Default: a topic's first set needs its own references (priority 0) seen; facets' citations widen grounding but do not hold it back |
| "I already know this" in a lesson; a perfect quick check | UX-136, UX-168 | Default: in a lesson, one check then move on; a perfect quick check of three or more questions sets the topic as assumed, like "I know this", with its first review as the check |
| A tutor that answers directly when asked | UX-169 | Default: an explicit "just tell me" turns the Socratic close off for that reply |
| Phone Today and phone picks | UX-163 | Default: one line "3 lessons open · continue on your desktop"; the phone prefers questions with short answers |
| Naming | UX-166's last row | The owner's naming pass over the workbench and Today vocabulary |

---

## 6. What a re-walk must check

After stages 0 to 4, re-walk exam-r4, beginner-r4, returner-r4, retainer-r4 and phone-r4 from the same copies (`start.py --from copy`), notes-r4 from empty:

1. **exam-r4**: book-A's 24 pages ready for questions with no visit to "Under the hood", in less than the 29 minutes of this round; the refusal, if it comes, in words with one button that works. With the desktop scroll fixed, the person scrolls §5.1 and gets first questions from it on Today; "Check what I already know" before any question says that none is written yet. A goal with the date set from the band or Today, and shown afterwards.
2. **beginner-r4**: reading §2.1 by scrolling records it; Today offers questions on §2.1 or says plainly which passages a topic still needs; a lesson's refused question is followed by the teacher without a reply from the learner.
3. **returner-r4**: opens on Today, not on July's question; the session end's minutes are tonight's; the catch-up's minutes agree between the headline and "why?"; "Catch-up done." never beside "Still due today: 21 questions".
4. **expert-r4 and returner-r4**: a half-point answer reads "3.5 / 4" and is not "Right"; the help lines for a free question and a partial verdict follow the owner's wording.
5. **retainer-r4**: every graded answer shows its grade (or says when it will); "highlight" within the first screen of the selection box; a note kept with Escape or said to be discarded; the pad's date right in the evening; "Remove from library" removes paper-A.
6. **lesson-r4-base**: the step counter moves with the lesson and reads the last step at the close; "what next" names each check's step; the confidence row under Submit.
7. **phone-r4**: Back stays in the app; a submit without the OK says where to give it; then Read, Capture and Progress, which this round never reached.
8. **notes-r4**: no 249-minute estimate; a .tex file says what LearnLoop does with it.
9. Real window (WebKitGTK), a short check: UX-147, UX-152 and the "Something else is covering that spot" cases.

**Wave 2, after lesson stage LS8**, as planned (lesson-r4 on vault-L, project-r4 with book-E, lesson-r4-base-2 on the same copy as lesson-r4-base), adding:

- The provoked "A lesson you started didn't open" (the plan's f.6), the busy refusal (press while the teacher writes) and the recovery panel (kill the sidecar mid-step).
- "Teach me this" from a miss whose question is filed under a fitting topic, and one whose topic does not fit (UX-133), against the owner's decision.
- The append journey: paper-A added into vault-X's own subject, with KX4's auto-apply and its Undo (and KX4-2's dormant topics after Undo).
- The phone on the live route after a desktop evening, once stage 4 has landed.
- A 20 to 30-page chapter in project-r4 (book-E is 18 pages: add the neighbouring section to pass one shard).
- Before/after on identical state: lesson-r4-base-2 against this part's lesson-r4-base table (UX-132, UX-134, UX-135, UX-137, UX-138).

---

## 7. Fixes, batch A

Branch `ux/round4-defects-a`, from `origin/main` at `5d2c5d912a`. The highest-harm defects that needed no owner decision, no algorithm tag and no migration. Each fix's test was seen failing on the base first (or by mutation where said); identity pins, goldens and structure ratchets did not move.

| Finding | Commit | What changed | What the learner now sees | Test |
|---|---|---|---|---|
| §1 (a), stage 0: the harness's desktop scroll | `3bf228e719` | `walk scroll` turns the wheel at a point inside the scrolling region holding the element `--in` names (a number, a label, or the name a "More below in “…”" line gives a region), else the nearest region beside it, the larger first; without `--in`, the same from the middle of the screen. The phone keeps its swipe. Checked once by hand in headless Chromium on a page shaped like exam-r4 #67 (the middle on a window's frame): the text column scrolled, from a header button too, and a region by its name | (harness) the step says which region moved | `test_ux_walk_harness.py`: two tests (on the base the wheel went to (690, 440), the frame) |
| UX-141 | `4a6036fabf` | A grade refused only because its echoed attempt or question id differs is asked for once more in both grading doors, as a new request, exactly as the learner's own second Submit was (new attempt id, run and paid record; the refused grade stays as evidence, never restored). A second refusal is not asked again. The protection stays: a grade naming something else is never applied | on a second refusal, or any grade whose content cannot be used: "The grade for this answer couldn't be read, so nothing was recorded. Your answer is kept: try again." (retryable, code `grade_not_usable`) | `test_grading_echo.py` (four; the sidecar mapping also by mutation) |
| UX-132 | `1875dd411b` | A refused question waits for the teacher, as a question's result does, so the lesson's view says a turn is owed and names the refused question (`goes_on_after_refused_question`); the screen that watched that question being prepared asks for the turn once by itself (`resume`, the existing step under the lesson lock, outbox and spend envelope). A lesson opened later on such a refusal waits for Continue. The refusal's entry also records which check refused (`topic_missing`, `template_or_card:<reason>`, `output_check:<reason>`, `persist_item:<reason>`); the teacher never reads it | the teacher's next turn follows "I couldn't prepare that question, so the lesson goes on without it."; reopened later: "The question couldn’t be prepared. Continue, and the teacher goes on without it." | `test_teacher_te2_probes.py` (three), `LessonScreen.te2.test.tsx` (three; "asked for once" also by mutation) |
| UX-142 | `a61a2fa32f` | A deferred-feedback answer whose diagnostic block serves no next question opens its feedback instead of Today | the grade and feedback of that answer | `PracticeScreen.test.tsx` (one) |
| UX-144, first half | `caccec8621` | The existing goal wizard opens from the goal band's menus, from Today while no goal is active, and from the palette; the lines that named a Goals place say what to do instead | the chip's menu: "no goal set yet" and "a new goal…"; Today: "Working toward an exam or a date? Set a goal"; the palette: "Set a goal" (found by "goal", "exam", "date", "deadline"); "Choose a goal you set, or set a new one."; "Couldn’t find reading for this goal. Try again." | `GoalDesk.test.tsx`, `TodayPlace.test.tsx` (two), `App.shell.test.tsx` (one) |
| UX-161 | `574b8706d9` | The pairing page reads the app's stored token (same origin; opened without a version so it never creates or upgrades the app's database, and closed at once); opening the app replaces the pairing page in the history; Pair with no code says what to do instead of failing | a paired phone on the pairing page: "This phone is already paired." and "Open LearnLoop"; Pair with no code: "Enter the code your desktop shows, or scan its QR code again." | `apps/learnloop-mobile/src/pair/pairPage.test.ts` (two, run against the app's own credential store) |
| UX-162, the words | `574b8706d9` | The phone's question screen maps `waiting_for_ok` to the Reader's words | "LearnLoop asks for your OK before it uses AI: … Say OK on your desktop. Nothing was sent. Your answer stays here." | `Question.test.tsx` (one) |

**Left out, and why.**

- The phone app keeping a history entry of its own (the brief's second suggestion for UX-161): browsers skip a history entry a page adds without a tap when Back is pressed, so it would not hold where it matters; replacing the pairing page in the history when the app opens, and the pairing page recognizing a paired phone, close the walk's dead end without it.
- UX-142's measurement: an answer whose block is still `in_progress` now shows its grade when nothing in the block asks next. If the block later serves another question, that question comes after a shown grade. Whether such a block should then close (or say its grade waits) is the diagnostic's design, not decided here.
- UX-141's other doors (the joint door, regrade, lesson checks) keep their strict echo; only the practice submit, the learner-visible case, asks again.

**Not verified.** A real phone (the pairing page and Back were run in jsdom against the app's store, not in Safari or a home-screen app); the real window (WebKitGTK) for the desktop scroll and the goal wizard over the desks; a live model (every grader, teacher and author was a house fake).

**What a re-walk checks for these (section 6, items 1, 2, 5 and 7):** exam-r4, beginner-r4 and notes-r4 scroll the Reader and record seen passages; a refused lesson question is followed by the teacher without a reply; a goal set from the band, Today or the palette; every graded answer shows its grade; phone-r4's Back stays recoverable and a submit without the OK says where to give it.
