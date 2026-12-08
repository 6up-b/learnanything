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
| Its text had the key word for word (`keyStated`) | `The tutor's reply at 18:04 had the full answer in it, word for word.` | below the criteria |
| Not judged yet (`pending`) | `LearnLoop hasn't yet read what the tutor's reply at 18:04 gave away, so this answer was counted by the words that reply shares with the full answer.` | below the criteria |
| No answer (each status) | `LearnLoop couldn't tell what the tutor's reply at 18:04 gave away (<reason>), so this answer was counted by the words that reply shares with the full answer.` Reasons: unavailable "the model that reads it wasn't available"; refused "today's spending limit was reached"; failed "the model that reads it failed"; invalid "the model's answer wasn't clear"; no_rubric "this question has nothing to compare it against"; too_many_criteria "this question has too many parts"; no_input "what it showed wasn't kept"; budget_spent "it ran out of tries" | below the criteria |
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
3. **Pending and "no answer" each get one line** saying the word count decided (the design's table gives feedback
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
