# Reveal adjudication, stage 1b: the feedback screens

Branch `reveal/stage-1b`, from `origin/main` `d1725e2642` (`mvp-0.86` and later, migration head 282). Stage 1b of the
[design](reveal-adjudication-design.md): what a tutor reply was judged to give away, shown in feedback on the desktop
and the phone (P6 of the [UX audit](ux-journey-audit.md), criterion O11), from stage 1a's `helpReveals`
([algorithm-mvp-0.86.md](algorithm-mvp-0.86.md), "What stage 1b (the screens) needs"). No tag, no migration, no config
key, no constant, no kill switch: display only, and the sidecar's additions are reads of rows stage 1a already writes.
No model is called.

## What the sidecar adds to feedback

`feedback_bundle` already carried `helpReveals` at the tag (a list per judged reply in the attempt's window). Three
reads are added (`attempts/reveal_verdict_job.help_reveals`, `attempts/reveal_decisions.recorded_primed_by`):

- **`pending` entries.** A reply in the window whose judgment input was recorded at display time and that has no
  verdict yet is listed with `status: "pending"`, no criteria, `gaveAwayAnswer: null`, neither in force nor late. A
  reply with no recorded input (shown before the tag) is not listed: it is never judged, and the count decided it.
  Stage 1a listed no pending display. The list is now ordered by when each reply was shown (it was the verdicts'
  sequence; the record already said "oldest first").
- **`keyStated`** per entry: the reply's shown text states the key exactly (twelve characters or more), so its own rows
  decide whatever the verdict says (the floor of §2.4). Without it, a floored reply judged "showed nothing" would read
  as nothing shown beside an answer counted as practice with help.
- **`shownLength`** per entry: the length of the shown text the quotes' offsets index, so the screen can tell a quote
  that is the whole reply (§2.1: "shown as 'the whole reply'"). Null when no input was recorded.
- **`revealPrimedBy`** on the bundle (at the tag only): `verdict` when a verdict in force at submit made the answer
  practice with help, `count` when the ledger's rows did (no verdict in force, or none decided it), null when help did
  not. Read from the attempt's debug payload (`reveal_primed_by`, else the count's `auto_primed_reveal_total`); nothing
  is re-derived. Blanked, like every field outside the held set, while the item is held for an assessment.

## What the screens show

The words live in one module both apps read, `apps/learnloop-tauri/src/app/helpReveals.ts` (the phone imports it
through `@desktop`); the desktop renders them in `screens/feedback/HelpReveals.tsx` inside the feedback surface, the
phone in `practice/FeedbackParts.tsx` inside its feedback screen. P6's layout: under each criterion line the help
covered, one line with the time the reply was shown, then the reply's own words in quotes. The UX audit owns the
words; each choice below is the simplest reading of P6 and the design, listed so the owner can change it.

| Case | Words (the time is the reply's, e.g. "18:04", or "Dec 3, 18:04" before today) | Where |
|---|---|---|
| A criterion the reply showed | `◌ with help: the tutor showed you this step at 18:04 —` then `“<quote>”` | under that criterion |
| A criterion it showed part of | `◌ with some help: the tutor showed you part of this step at 18:04 —` then `“<quote>”` | under that criterion |
| The quote is the whole reply | `◌ with help: the tutor's whole reply at 18:04 showed you this step` `the whole reply ▸` (the quote opens on a click or tap) | under that criterion |
| A quote whose criterion the screen doesn't show (a grade held for review, an unrecorded version, an id not on screen) | `◌ with help: the tutor showed you a step of the answer at 18:04 —` (`part of a step of the answer` when partly) then the quote | below the criteria |
| A judged reply that showed nothing | `The tutor's reply at 18:04 didn't give any of this answer away.` | below the criteria |
| It gave the answer away, with no criterion quoted | `The tutor's reply at 18:04 gave the answer away.` | below the criteria |
| Help judged against an earlier version of a criterion (fix round) | `◌ with help on an earlier version of this question: the tutor showed you a step at 18:04 —` (`with some help …: … part of a step` when partly) then the quote | below the criteria |
| Its text was counted as stating the key (`keyStated`; fix round) | `The tutor's reply at 18:04 was counted as containing the full answer.` | below the criteria |
| Not judged yet (`pending`; fix round) | `LearnLoop hasn't yet read what the tutor's reply at 18:04 gave away, so that reply was read by the words it shares with the full answer.` | below the criteria |
| No answer (each status; fix round) | `LearnLoop couldn't tell what the tutor's reply at 18:04 gave away (<reason>), so that reply was read by the words it shares with the full answer.` Reasons: unavailable "the model that reads it wasn't available"; refused "today's spending limit was reached"; failed "the model that reads it failed"; invalid "the model's answer wasn't clear"; no_rubric "this question has nothing to compare it against"; too_many_criteria "this question has too many parts"; no_input "what it showed wasn't kept"; budget_spent "it ran out of tries" | below the criteria |
| A verdict that came after the submit | every line it makes ends `· found after you submitted`, and one line at the top: `Anything marked “found after you submitted” didn't change how this answer was counted.` | as above, and the top |
| Practice with help, by a verdict | `Counted as practice with help: the tutor had already shown you the answer.` | the top (the line that was there) |
| Practice with help, by the count, and every attempt below the tag | unchanged: `Counted as practice with help: the tutor had already shown part of this answer.` | the top |
| Below the tag (no `helpReveals`), or no reply in the window | nothing new | — |

The choices, for the owner:

1. **"◌ with help" on every quoted criterion**, as P6 draws it, including a criterion quoted when the answer did not
   count as practice with help (one criterion of several fully shown does not prime, owner Q1). The line describes the
   step, the top line says how the answer counted. A partly shown criterion says "with some help" though it decides
   nothing (it is "recorded and quoted", design §2.4).
2. **P6's "▸ the whole answer" is read as the design's "the whole reply"**: only a quote that is the whole reply folds
   behind it. The bundle does not carry the reply's text, so a quote cannot be opened to the surrounding reply; the
   tutor's thread still has it.
3. **Pending and "no answer" each get one line** saying the word count read that reply (fix round: never what decided the whole answer; the design's table gives feedback
   "today's 'with help' line" there; the brief asked each state to render). A display that is never judged after the
   submit (its job lost; the sweep judges open windows only, design §2.6) stays "hasn't yet read", which stays true.
   Feedback does not poll for a pending reply: a reopened feedback shows the verdict, marked if it came late.
4. **The reasons are said in the line itself**, in parentheses, not behind details.
5. **The phone gains the top "practice with help" lines** (P6: "the phone's feedback, which today has no with-help
   line at all"), the same words as the desktop's, including `◌ Practice with help.` for an answer taken as practice.
6. **Details on the desktop** (and the classic screen, which shares the note): when a verdict decided, the note reads
   "Counted as assisted — tutor answers before this attempt had already shown the answer." and the count's percentage
   is not shown (it is 0% when the verdict alone decided). When the count decided, the note and its percentage are as
   before.
7. Learner-visible words avoid "verdict", "Decider", "adjudication" and "rubric"; the tests assert it, and the
   glossary deny-list scans pass on both apps.

## Tests

Fail-first, each seen failing on the base before the change:

- `tests/test_reveal_feedback.py` (16): pending listed; a pending reply judged later listed once, marked late; each of
  the eight "no answer" statuses listed without criteria; a whole-reply quote ends at `shownLength`; judged and pending
  replies oldest first; a reply before the previous attempt not listed; `keyStated`; `revealPrimedBy` verdict, count
  and none; nothing below the tag. Five failed on the base (pending, `shownLength`, order, `keyStated`,
  `revealPrimedBy`); the other eleven pin stage 1a's existing behaviour.
- `apps/learnloop-tauri/src/screens/FeedbackScreen.helpReveals.test.tsx` (17, through the real client and query cache):
  15 failed with the base's two screen files; the two that passed are the cases that keep today's screen (below the
  tag; the count's percentage when the count decided).
- `apps/learnloop-tauri/src/app/helpReveals.test.ts` (19): every state's words, the late mark, the off-screen
  criterion, the time format, the top lines; written with the module (no base to fail on).
- `apps/learnloop-mobile/src/practice/Feedback.helpReveals.test.tsx` (14, through the fake host): 13 failed with the
  base's feedback screen; the one that passed is "no help says nothing".

Not verified: the rendered screens were not looked at (no app was started; component tests in jsdom only); the
phone's layout at phone width was not seen.

## Review and fix round (2026-12-08)

The adversarial review of `a9b9d9bb0f` found two blockers, five should-fix defects and a testing gap (verdict: land
after fixes). Each is fixed below, with a test seen failing on `a9b9d9bb0f` first. No tag, no migration, no new
persisted exposure meaning; the matching rule for an exact key is unchanged.

1. **Quotes bypassed the follow-up feedback hold (blocker).** The hold's projection
   (`followup_run/serving.HELD_KEYS`) now blanks `helpReveals` (to `[]`) and `revealPrimedBy` (to null) where the bundle
   has them (below the tag nothing is added), and both screens read nothing of either while the hold is on
   (`app/helpReveals.withoutHelp`; the desktop surface's new `followupHeld`, the phone's `followup.held`), writing no
   display for them. Tests: `tests/test_reveal_feedback_review.py` (the projection, and a held response through the
   `get_feedback` handler), `tests/test_reveal_feedback_phone_host.py` (a held response through the mobile host), and
   one held case in each app's screen test.
2. **Quotes bypassed the answer's display coverage (blocker).** A quote, and the whole-reply fold, now shows only while
   the full answer's acknowledged display covers the screen, with its renewal and hiding: on the desktop the same
   `useAnswerExposure` gate (on when a full answer or a quote is on screen and nothing covers it), on the phone the same
   recorded display the full answer uses, asked on a tap ("Show the full answer" covers both; with no full answer,
   "Show the tutor's words"). Without coverage the line still says help was shown, with no quote and no " —". With no
   full answer on the desktop the quotes get their own way back after "away" (the full-answer panel's own words: "One
   moment…", "Hidden while you were away. Show it ▸", "It can't be shown right now. Try again ▸"); the phone says
   "Opening the tutor's words…" or "The tutor's words can't be shown right now.". Lines with no answer text (nothing
   shown, gave it away, pending, no answer, counted as containing it) stay visible. The display written is the
   existing answer display of the attempt (no new meaning). Tests: the desktop screen test (a display never
   acknowledged, a refused one, the quote appearing once acknowledged), the phone's (the tap, the shared tap with a
   full answer, a refused display, the fold).
3. **A quote could attach to another criterion that reused the id.** Each entry now carries `matchingCriteria`: the
   ids of its judged criteria whose id and wording in the judgment's recorded input equal the graded contract's
   (`grading_record["criteria"]`); null when the grade's version is unrecorded. A quote goes under a criterion's line
   only when its id is matching and on screen; a judged criterion that does not match is said apart as help on an
   earlier version of the question. Tests: `test_a_criterion_judged_against_an_earlier_wording_does_not_match_the_graded_one`
   and its matching twin (serializer), the unit and screen tests (both apps).
4. **Pending and no-answer lines claimed what decided the whole answer.** They now say what read that reply only ("so
   that reply was read by the words it shares with the full answer"); how the answer counted stays the top line's
   (`revealPrimedBy`). Tests: the unit test ("never says how the whole answer was counted") and both screen tests.
5. **`keyStated` is not "word for word".** The key matcher normalizes punctuation and signs, so the line says what was
   recorded: "The tutor's reply at 18:04 was counted as containing the full answer." The rule is unchanged. Tests: unit
   and both screen tests assert the words and the absence of "word for word".
6. **The pending read scanned unrelated history.** It now takes candidates from the item's own question rows and looks
   each candidate's input and verdict up by full identity, and its shown instant by item and a bounded time range
   (`reveal_verdict_job.pending_read_statements`). Every statement's plan is a `SEARCH` on an index, checked in
   `test_the_pending_read_uses_indexes_and_full_identities`:
   - `SEARCH question_events USING INDEX idx_question_events_item_session (practice_item_id=?)`
   - `SEARCH reveal_judgment_inputs USING INDEX sqlite_autoindex_reveal_judgment_inputs_2 (display_kind=? AND display_id=? AND practice_item_id=?)`
   - `SEARCH reveal_verdicts USING COVERING INDEX sqlite_autoindex_reveal_verdicts_3 (display_kind=? AND display_id=? AND practice_item_id=?)`
   - `SEARCH reveal_events USING INDEX idx_reveal_events_item_created (practice_item_id=? AND created_at>? AND created_at<?)`

   The candidates still span the item's own question history (no index on `question_events` bounds them by time
   without a migration); the review's concern, every recorded input in the vault and every reveal row of the item,
   is gone.
7. **An attempt with no judgment input changed shape.** `feedback_fields` adds `revealPrimedBy`, and the entries'
   `keyStated`, `shownLength` and `matchingCriteria`, only when the window holds a judgment input; with none the
   entries are stage 1a's, keys and order. Tests compare the whole bundle with one built by stage 1a's read
   (`tests/reveal_feedback_helpers.stage_1a_fields`, kept verbatim) for an attempt with no help and for a lexical-only
   priming whose reply has no recorded input, and below the tag check that nothing about help is computed. An
   existing assertion changed with it: `test_what_made_the_attempt_practice_with_help_is_named` now expects no
   `revealPrimedBy` key for an attempt with no help (it expected null).
8. **The phone contract did not exercise the additions.** `tests/test_reveal_feedback_phone_host.py` calls
   `get_feedback` through the real mobile host at the tag with a recorded input and a stored verdict and asserts every
   nested field and `revealPrimedBy`, then the held response; the phone's `get_feedback` reads now include
   `helpReveals` (`contract/get_feedback.json`, regenerated from `src/api/contract.test.ts`).

Fail-first, on `a9b9d9bb0f`: the serializer and host tests 10 failed, 1 passed (the below-tag hold, which already
held); the desktop unit and screen tests 30 failed, 16 passed; the phone screen test 15 failed, 4 passed (among them
the shared tap with a full answer, which the tip already showed, ungated).

Not changed: what a hold says at the top. While held, `revealPrimedBy` is blank, so an answer a verdict made practice
with help reads the count's line ("…shown part of this answer.") until the hold is released, as before stage 1b.
